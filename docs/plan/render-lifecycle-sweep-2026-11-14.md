# Render/entity lifecycle audit — 2026-11-14

Read-only source audit by the ideas agent. Baseline `e1ffd9c`; root's concurrent
Last-retirement, scene-owner and actor-upload ordering fixes were inspected in the working tree. No
builds, tests, captures, game-data checks or device actions were run by this agent.
Line references below identify the inspected source; later edits may shift them.

## Findings and disposition

| ID | Finding | Evidence and exact owner | Disposition |
| --- | --- | --- | --- |
| L1 | Retained gameplay/afterimage caches write dead outgoing moby entities during the blank flight interval. | `moby_render.rs:2747,2755,2768,2785` (`ExtraMobys::show_slot`); only callers `gameplay.rs:3238` and `afterimage_render.rs:120,127`. `title_world.rs:238–245` removes default-layer moby/metal entities while retaining `Play`. Actual Nov12/Nov14 panic is the `(Visibility, Transform)` insertion. | `e1ffd9c` guards gameplay upload and afterimage draw with `world_uploads_enabled`. Correct lifecycle boundary; do not globally replace inserts with `try_insert`. |
| L2 | Update retirement can race another Update writer which queried the same entity before despawn applied. Queries alone are not protection when commands are deferred. | Old `title_world` Update chain; e.g. `moby_prewarm.rs:196–205,283–294` removes components using live query IDs, while retirement independently queues despawn. Cross-schedule ownership also affects attachment/occlusion and hidden-world work. | Root's working change moves retirement to `Last`, with `LevelEndFrame::Retire -> Switch` chained in `level_switch.rs:51–54,174–176`, title registration `title_world.rs:195`. This drains Update/PostUpdate work first and applies retirement commands before destination startup. Three-frame delayed loading remains intact. |
| L3 | Scene completion leaked every actor's simulation moby: it drained `rt.actors` before `leave_mode2` tried to delete those IDs. It also blindly queued despawn for actor draws potentially retired already. | Baseline `scene_render.rs:444` drained actors, then `454` called `leave_mode2`; old `763–765` iterated the now-empty vector. Ownership is `SceneRuntime::actors`, containing render entity IDs plus game moby IDs. | Root's working `retire_scene_actors` at `scene_render.rs:756–770` deletes each simulation slot before dropping its owner and defers guarded destruction of the exact owned render IDs. Call at `444–445`; reviewed sound. |
| L4 | Travel scene replacement has a separate same-PostUpdate race with hidden-world membership; Last retirement does not solve it. | Baseline `travel_render.rs:232` registers unordered `upload_actors`; baseline `1039–1045` queues destruction on lump removal/change. `hidden_world.rs:20–22,33–47` can query the actor before destruction and queue `DormantMesh` / `ViewVisibility` insertions that apply after destruction. | Root added `upload_actors.before(VisibilitySystems::VisibilityPropagate)` at `232`; reviewed in refreshed diff. That establishes a flush before propagation and its downstream membership writer and makes actor creation/current visibility visible to culling. |
| L5 | Scene upload had no explicit ordering before visibility propagation, so a changed actor visibility could reach culling a frame late. | Baseline `scene_render.rs:260` registered upload unordered; direct visibility mutation at current `923–926` (baseline `907–910`). | Root added scene `upload.before(VisibilitySystems::VisibilityPropagate)` at `260`; reviewed. Adjacent scheduling correctness issue, not a demonstrated invalid-entity panic. |

The root's Last-retirement regression asserts prior PostUpdate deferred writes
are already applied when retirement runs, and that retirement is applied before
destination spawn. The existing `e1ffd9c` synthetic guard regression proves the
blanked upload is skipped and independent flight work continues. Root also added
`skipped_upload_observes_generation_change_on_resume` in `travel_render.rs:586`,
which destroys the old entity, changes generation and destination while skipped
for two updates, then asserts the resumed Local cache writes to the destination.

The two new upload edges introduce no source-level schedule cycle: neither
upload has an existing dependency on a downstream visibility system. Cached
Bevy camera 0.19.1 `visibility/mod.rs:504–519` puts VisibilityPropagate after
TransformSystems::Propagate and before CheckVisibility; hidden-world membership
is strictly between VisibilityPropagate and CheckVisibility. The new edges
enter that existing forward sequence. Schedule construction/runtime testing
remains the tester's responsibility.

## Skipped-system generation reset: verified safe

`afterimage_render::draw` starts with
`if generation.is_changed() { *state = None; }` at `afterimage_render.rs:92`.
The run condition is on draw itself, so skipping draw cannot consume its change
tick. Inspected the existing container's cached **Bevy ECS 0.19.1** implementation:

- `schedule/executor/single_threaded.rs:125–126`: false `should_run` immediately
  continues, without running the system.
- `system/function_system.rs:670,681,696–698`: the function receives parameters
  using its previous system metadata; `last_run` advances only after actual run.
- `schedule/executor/multi_threaded.rs:584–642`: condition evaluation reports
  skip; the target function is not spawned/run on that path.

Thus a level generation changed during a multi-frame blank interval is still
changed when draw resumes, and the old ghost owner is discarded before any
`show_slot` call. An explicit regression is useful to preserve this contract,
but no extra generation field or always-running cleanup system is required to
fix an existing defect. Root's new focused regression now covers this contract.

## Owner and writer ledger

The search covered all `crates/rc-engine/src` Rust sources for `Entity` caches,
`commands.entity`, queued world closures, entity destruction, `Local` state,
generation checks and unload registration. The following groups account for the
render lifecycle paths; “safe” means safe for these retirement/swap/scene
boundaries by source inspection, not exhaustive gameplay validation.

| Owner / modules | Retirement and swap contract | Result |
| --- | --- | --- |
| `Play::extra`, `Play::dynamic`, Ratchet draw entities / `gameplay`, `moby_render` | `Play` survives early retirement, removed by LevelUnload (`gameplay.rs:257–266`), recreated by generation-aware PreUpdate setup (`1492`). The retained entity writers are all inside guarded upload. Ratchet visibility (`2343`) uses live queries; static publication / caster ordering / visible feedback require `MobyOcclusion` (`1969,2033,3341`), removed on early retirement. | L1 fixed by `e1ffd9c`. Ratchet LOD parents are also explicitly destroyed at LevelUnload (`307`); no other blind cached-entity writer found. |
| `Ghosts::extra` / `afterimage_render` | Local owner survives retirement, draw suppressed while blank; generation reset precedes owner use (`92`). | L1 fixed, skipped reset verified safe above. |
| Placed moby groups / `MobyOcclusion`, `moby_anim`, `moby_render`, `moby_spawn` | Retirement removes both MobyOcclusion and MobyAnim; startup alone recreates placed render owners. Occlusion requires owner (`1757`); its missing-query insert (`1917`) is valid only for its just-spawned group and is not used after owner removal. Spawn-hidden pass is live-query based (`moby_spawn.rs:330–338`). | Safe with Last retirement. Avoid broadly suppressing `1917`: it intentionally handles reserved, not-yet-applied new entities. |
| `MobyAttach` and `RopeGfx` / `moby_attach` | Item owner removed on early retirement (`title_world.rs:262`), upload returns if absent (`moby_attach.rs:723`). Once-per-generation setup does not rebuild merely because owner was removed (`276`). Rope has its own RopeMaterial, excluded by early-retirement predicate; its local entity resets on generation (`892`). | Safe with Last retirement. Rope's cached visibility commands (`923,927`) do not target a retired material category. |
| `TitleWorldRt` / `title_world` | Title render entities retired together with reset owner (`251`); upload exits if no spawned owner (`520`). Startup needs a live front end (`337`). Full swap unload resets owner/camera layers before broad despawn (`287–300`). | Safe after L2. Title assets do not respawn just because resources were removed during flight. |
| `Travel::gfx` / `travel_render` | Owned actor list is preserved across start/restart until exact-ID cleanup. `despawn_gfx` (baseline `1169–1178`) drains ownership and checks existence at command application. Upload transforms uses live query lookup; material/glow closures check live handles. Flight uses TRAVEL_LAYER, excluded from early retirement; takeoff/landing default-layer actors can already have been retired. LevelUnload clears old owner before global entity destruction. | Cross-frame ownership sound; L4 ordering added and reviewed for same-schedule writers. |
| `SceneRuntime::actors` / `scene_render` | LevelUnload resets actor arrays (`270–285`); actor upload uses `q.get_mut` (`907` before helper insertion). Regular scene completion runs FixedUpdate, before PostUpdate render consumers. Its actor simulation slots require explicit release. | L3 and L5 fixed in working tree; reviewed. |
| `FlightRender::sky` / `flight_render` | Flight shells use FLIGHT_SKY_LAYER (`181`) and do not match retired boot/title layers. `unload` empties owned entities before full swap destruction (`148–150`). Normal end drains sky list once (`193`); shell transforms use live queries. Flight FX owner resets at unload. | Safe. Do not gate flight with outgoing-world condition. |
| `TieLodState` / `tie_render`, `tie_render/baked`, `tie_lod` | State and entities share early retirement; optional owner guard (`tie_lod.rs:421`), all cached-entity visibility changes use query get_mut (`494–495`). LevelUnload removes owner; LevelStartup rebuilds it. | Safe with Last retirement. |
| `TfragLodState` / `tfrag_render`, `tfrag_lod` | State removed together with outgoing scenery; update takes optional state. Startup rebuilds from destination data. | Safe with Last retirement. |
| Shrub geometry / `shrub_render`, `shrub_render/baked`, `shrub_billboard`, `shrub_billboard/cpu_cull` | Geometry spawned at LevelStartup; culling mutates live query components; ShrubSway removed on retirement/unload. | Safe; no surviving cached entity writer. |
| Sky and stars / `sky_render`, `sky_stars` | StarSim removed on retirement; sky shell transforms are live queries (`549–555`) and do not index cleared source sky. SkyAnim survives until full unload but has no cached entity IDs. Sky-camera clearing counter resets on generation (`538`). | Safe. Retained SkyAnim is not a stale entity owner. |
| `WorldLights` / `world_lights` | Local cached light data resets on generation (`120`); updates only optional currently owned Tfrag/Tie/Shrub resources (`132–134`). No entity IDs. | Safe during early retirement and swap. |
| `Source`, `VisibleIndices`, render `UploadCache` / `world_indices`, `world_lod_cache` | Entity component owns mesh stream; active LOD resource identity is checked (`world_indices.rs:305–317`), preventing title/planet state mixing. Stale visible mesh entries pruned (`273`), render upload cache retained only for active IDs (`348`). No deferred entity commands. | Safe for entity lifetime. Unrelated graphics changes preserved. |
| Water, fire fields, sea / `water_render`, `sea_render` | Cached entities use WaterMaterial/FxPrimMaterial, excluded from early retirement. WaterState/FireFieldDraw removed at unload (`307`); SeaDraw reset (`534`). Sea's cached DisplayEffect mutation (`914–915`) remains valid until unload boundary. Water visibility uses query get_mut. | Safe; gating these on moby retirement would change unrelated surviving FX behavior. |
| `FxSlots` / `fx_draw`, `reactive_render`, `reticle_render`, `tesla_render`, `walloper_render` | Shared slots use FxPrimMaterial; cached visibility is live get_mut (`fx_draw.rs:564–568`), deferred layer insertion only targets a just-spawned slot (`547`). Each owning draw resource resets at LevelUnload. | Safe. |
| Particle owners / `particle_render` | ParticleMesh and ParticleSim removed at LevelUnload (`443`), recreated at LevelStartup; early-retirement predicate excludes particle material. Mesh handle updates, not cached entity inserts. | Safe. |
| `thruster_render`, `marker_render`, `text_render`, `media_render` | Geometry/HUD/model helpers; no standalone retained entity-write lifecycle found. Their owning FX/HUD/menu resource is covered here. | No extra cache owner to reset. |
| `MenuRt` / `menu_render` | Removed at LevelUnload (`228`), generation-aware setup (`270`); frame models use MENU_3D_LAYER (`484`) excluded from retirement. Cached menu camera is destroyed and cleared by sole owner (`1604–1605`); frame updates check queries. | Safe. |
| `VendorGfx` / `vendor_render`; `PreviewRt`, `GadgetsPreview` / `menu_models` | Owners removed/reset at LevelUnload; setup resets on generation. Models get private canvas layers on same spawn command stream (`vendor_render.rs:354–367`, `menu_models.rs:314`); retained updates use query checks (`vendor_render.rs:381–393`, `menu_models.rs:740`). | Safe with Last retirement, including world-layer vendor extras whose later access is guarded. |
| `Canvases` / `screen_canvas` | Reset at LevelUnload (`152`). Cameras/Node components excluded by early retirement; sole owner clears camera ID on despawn/replacement (`186,195`). Child attachment command uses current HUD parent and an owner whose node has not been retired. | Safe. |
| `HudRuntime`, HUD targets / `hud_render`, `hud_render/retained` | Runtime removed at unload (`656`), startup recreates; HUD materials/nodes/cameras excluded by early retirement. Update camera target commands query current entities. Last retained synchronize changes live camera components, queues no entity writes. | Safe; no new Last race with retirement. |
| `MovieState` / `movie_render` | Movie root is KeepAcrossLevels (`228`), children preserved by ancestor walk (`level_switch.rs:278–288`); cached visibility updates use get_mut (`441`). | Safe, intentionally outlives level. |
| Main/present cameras / `display`, `game_camera`, `play_camera`, `fly_cam`; `mirror_render`, `aa_blit`, `screen_tint`, `fog_state`, `visibomb_view`, `render_settings` | Main and presentation roots are kept across levels; camera effects query current camera IDs, mostly FlyCam only. Temporary menu/canvas cameras are not mistaken for these targets. Observer insertions target newly added components. | Safe; no retained outgoing moby IDs. |
| `MobyPrewarm` proxies / `moby_prewarm` | Finish systems run Update and query live proxies (`135,142`), retire material/components with commands. Unload clears request owner and despawns any remaining proxy entities. Late render flags are per-level Arcs (`190–192`); render observer handles absent proxy material. | L2 resolved by moving retirement to Last. No independent cross-frame insertion after retirement found. |
| Hidden mesh membership / `hidden_world` | Queries live visible/dormant moby/world components after visibility propagation, but queues commands (`33–47`). Render extraction sweeps removed ViewVisibility with current-presence check (`55–61`). | Safe against Last world retirement; L4 ordering added against PostUpdate travel actor destruction. |
| World draw tagging / `pre_shadow` | Added-material tags are query-based deferred writes in PostUpdate (`59–65`). Render main-entity map clears/rebuilds on extraction; phase stashes belong to render-frame pass sequencing. | Safe against Last retirement; tags target tfrag/tie/shrub/billboard, not travel moby actors. |
| `shadow_render` | Main shadow volumes have no owned mesh entity cache; Last collector works from current resources. Camera tag runs Update, targets cameras excluded from early retirement. Render ShadowCount insertions use current render-world view queries (`459,488`). | Safe for main-world retirement/swap boundary. |
| `display_blend`, `gs_post`, `render_compat/view_bindings` | Deferred writes target current render-world views in preparation schedules, after main-world extraction/synchronization. No direct commands through retired main-world entity cache. `EffectEntities` and tagged entity maps rebuild on extraction. | Safe for audited main-world lifetime. |
| `render_data`, `render_compat`, `world_atlas`, materials/mesh factories | Asset owners and setup helpers; no additional persistent entity command producer found. | Outside stale Entity risk, no modification recommended. |

## Verification rationale

1. Keep the strict `ExtraMobys` entity inserts: a newly spawned/reserved entity
   and an actually stale cached entity must not be conflated.
2. Focused Last ordering, repeated scene-owner release and skipped-generation
   regressions pass (results below).
3. Four full ship runs exercise travel actor replacement and hidden-world
   membership using the production PostUpdate dependency; no queued write
   targets a removed actor. The explicit ordering prevents the audited race.
4. All four successful routes cover outgoing world retirement, flight, level
   swap, lazy destination setup, and resumed uploads. Source inspection alone
   would not establish this runtime evidence.

No recommendation to blanket-add `try_insert`, retain all outgoing render
resources, or disable entity error handling. No production edits were made by
this agent. Further limitations: loader-error recovery after committing early
retirement is pre-existing behavior outside the captured stale-entity fault;
this audit does not claim all gameplay, rendering or driver bugs are eliminated.

## Validation and production candidate

Focused Rust tests passed: Last ordering 2/2, actor lifetimes 3/3 (including
skipped-generation reset), scene retirement 1/1 (ten cycles with one simulation
slot). The actual Ports shell passed one fixture covering eight entry/exit
combinations. No broad suite or game-data re-verification was performed.

Four full ship routes passed on one frozen dev+vertex-data-textures executable:

| Route | Departure, world retirement, flight, swap, landing | Capture |
| --- | --- | --- |
| 04→06: Eudora→Blarg Station | Passed, destination landing ended in mode0 | frame4800, 640×480 |
| 06→04: Blarg Station→Eudora | Passed, including station movie/card step | frame4800, 640×480 |
| 03→02: Metropolis→Aridia | Passed, destination landing ended in mode0 | frame4800, 640×480 |
| 01→03: Novalis→Metropolis | Passed, destination landing ended in mode0 | frame4800, 640×480 |

Root reviewed all four images; Ratchet and destination geometry are visible.
Logs confirm actual destination entry and resumed gameplay; no stale-entity,
shader or fatal GLES failure. Three existing EGL context-probe0x3009 messages
precede the successful ES3.2 adapter selection and are the established baseline.
Local audio mixing was enabled, but no local sound-output device was available.
These are correctness runs, not performance measurements or a full playthrough.
Evidence: `work/transition-exit-20261114/routes/`, with per-route logs/captures;
focused test logs are in its parent directory.

Fix commits: `e1ffd9c` and `5552d65`. Local executable SHA256:
`b2f151424d27906141fe7d75a37da7dc1bcbffbfb32bd488008a4f2fc7626b5d`.
Production PGO/ThinLTO build passed in5m23s:
`work/handheld/20261114T212010Z-build-873af475aedf`.
ARM executable SHA256:
`668c23c5ff7c75a1e40b07c198747aed04866663a9cc98548f213fde55e0362e`.
The build preserves the user's unrelated dirty graphics changes; source archive
SHA256 `43b9732bcb9247068aa5cd4b01e6fa7c14a240a6084388d973ffcb911bb7a968`
records the exact snapshot. Those unrelated edits were not included in this
bug-fix commit.

Installed at21:46UTC on SD2. Selected release:
`124a0a21f37a4f50e0abc1c865e6c5c049445756ccba0423893fa9c810343049`.
Delta publication: `work/handheld/20261114T214513Z-deploy-99c0d59abe5f/`;
12,962,801 transport bytes for85,093,278 candidate bytes. Shared runtime/image
and game data were reused. Delta tmpfs staging reports cleaned.

Installation receipt:
`work/lifecycle-sweep-20261114/install-20261114T214558Z/receipt.json`.
The updater acquired play.lock, required idle muxfrontend/no pending launch,
checked expected old selection and Ports bytes, staged both small files and
published selection last. Readback matches the fixed Ports script and new
executable selection/hash. Comparing parsed configuration before/after confirms
**only** executable and executable_sha256 changed. Saves, settings, brightness,
runtime/controller, dataset and performance configuration are untouched.
No game was launched or force-killed on hardware; muOS remains available for
user playtesting. Current124a0 plus backups51eb7/8b0 meet the retention limit.
Exact deployment run was removed by guarded retention; receipt:
`work/handheld/20261114T214655Z-guarded-retention-19bd75822401/cleanup-receipt.json`.
The guard confirmed idle muxfrontend, writable SD2 and no owned lab processes or
loops. No release, runtime, data or user files were cleanup targets. The three
retained game identities follow the existing ledger plus this deployment; no
new broad inventory was performed.

The separate external SIGKILL runtime patch remains uninstalled pending its own
qualification. The captured incident had already terminated the game; the Ports
return-action repair addresses that observed frozen screen. See
[incident evidence and menu repair](handheld-long-session-exit-2026-11-14.md).

## Excluded synthetic Veldin departure

The forced-fullship 00→01 fixture stalled in fly-away both at frame4800 and
during its longer frame10000 attempt (stopped after approximately7800 ticks).
Neither counts as a successful route. A registered class531 transport exists,
so absence of a ship is **not** the diagnosis. The natural first departure is
`story::level_exit(w, 1)` in `moby_update/classes/units/veldin_story.rs`, after
Clank dialogue; it bypasses the generic ship fly-away forced by this fixture.
A missing fly-away path could explain the synthetic stall, but the actual
settings value was not established. No production workaround was added.
Use Novalis→Metropolis (01→03) as the fourth normal ship lifecycle route.
The source audit and successful routes do not establish first-departure
story-progression acceptance; these unsuitable fixture attempts are retained
under `work/transition-exit-20261114/routes/00-to-01*`.
