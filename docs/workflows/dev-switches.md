# Workflow: engine switches (command line, settings file, environment)

How to steer a `rerac` run: its two command-line options, the settings file, and the `RC_*` environment switches.
All of them work the same under `cargo dev` (`cargo dev -- <options>`) and on a built `rerac`.

The experimental `vertex-data-textures` build also reads `assets/handheld-render.cfg`
before starting Bevy threads. Schema 23 requires all thirty profile keys. This immutable candidate asset pins the listed
renderer switches; explicit environment overrides take precedence. Edit the
source asset and freeze a new candidate for each experiment. Asset-only changes
reuse the compiled renderer while retaining matching assets/manifests; never
edit a frozen candidate. Ordinary storage builds do not read this profile.
Benchmark resolution, AA, shadows, threads and duration keep their separate
runtime protocol and are not overridden by this file.

## Command line

| Option | Effect |
|---|---|
| `--data-dir <folder>` (also `--data-dir=<folder>`) | The game data folder; how the launcher starts the game. Selection order and exit codes: `docs/workflows/game-data.md` "How the engine finds its data" |
| `--version-json` | Prints the launcher contract line (`{"name":"rerac","version":"0.2.0","game":"rac1","data_format":1}`) and exits without touching any data |

## Settings file

Port settings (MSAA, the "Port Options" page) live in `~/Library/Application Support/rerac/settings.toml` (macOS),
`$XDG_CONFIG_HOME/rerac/settings.toml` (else `~/.config/rerac/`, Linux) or `%APPDATA%\rerac\settings.toml`
(Windows). When that file is missing, a pre-rename `randcrw/settings.toml` there is copied over once on the first start
(the old one is kept). `RC_SETTINGS_FILE=<path>`
picks another file; `RC_SETTINGS_FILE=0` (or empty) disables it. Frame-exact runs (`RC_DETERMINISTIC=1`,
`RC_SCREENSHOT_FRAME`, `RC_DUMP_FRAMES`) neither read nor write the default file; an explicit `RC_SETTINGS_FILE` still
applies to them (`crates/rc-engine/src/render_settings.rs`).

## Environment switches

Boolean switches are on with `1` (or off with `0` where the default is on).

This table lists the switches for everyday development. The engine reads more (trace, dump and survey switches added
by individual ports, e.g. `RC_AUDIO_TRACE`, `RC_MOVIE_TRACE`, `RC_SCREENSHOT_FRAME`); each is documented in the
module that reads it: `grep -rn '"RC_' crates/` lists them all.

| Variable | Effect |
|---|---|
| `RC_DATA_DIR` | Game data folder when `--data-dir` is not given (see "Command line") |
| `RC_EXTRACTED` | Development data tree (default `<repo>/extracted`); the engine's fallback when neither `--data-dir` nor `RC_DATA_DIR` is set, and the tests' root |
| `RC_CACHE` | `0`: do not use or write the engine cache `<data>/cache/v1` (decompress in memory, once per process) |
| `WGPU_BACKEND` | `gl`: native OpenGL ES 3.2 / GL; `vulkan`: Vulkan; unset: normal automatic selection. The default GL renderer requires eight storage buffers per stage; experimental `vertex-data-textures` uses integer textures and requests zero storage ([handheld status](../plan/rg40xxh-muos.md), [backend guide](render-backends.md)) |
| `RC_PERF_LOG` | `1`: print one line per game-data lump request (engine cache, memory or decompressed; MiB, ms) |
| `RC_CPU_DIAGNOSTICS` | `0`: omit detailed performance CPU clocks, marker schedules and automatic draw-stat collection. Explicit `RC_DRAW_STATS=1` still enables those statistics. Raw FPS intervals, actual game ticks and successful-presentation checks remain enabled. Default is on for performance runs; the handheld profile selects off to measure closer to normal play. `RC_WHOLE_SYSTEM_TIMINGS=1` implies diagnostics. Ordinary play never installs this instrumentation. |
| `RC_AUDIO` | `0`: no audio (no output-device initialization, sound bank or music loading); the `cargo xtask test-*` commands set it |
| `RC_HANDHELD_REDUCED_DETAIL` | `1`: choose Reduced drawing detail (half the original LOD distances) as the handheld default before saved settings and explicit `RC_GFX` overrides. Does not change game ticks or draw-distance caps. The frozen handheld profile pins this switch. |
| `RC_HANDHELD_MINIMAL_DETAIL` | `1`: choose Minimal drawing detail (quarter the original LOD distances) as the handheld default, after the Reduced default and before saved settings or explicit `RC_GFX` overrides. The frozen profile pins this optional switch. Detailed scenery can switch or fade sooner; game logic distances stay unchanged. The saved option is appended after Reduced. |
| `RC_HALF_EMITTER_DENSITY` | `1`: keep alternate cosmetic sprites from class-27 ambient emitters while preserving the 60 Hz game tick, emitter timers and shared random-number stream. The handheld profile pins this visual-quality tradeoff; other particle effects are unchanged. |
| `RC_LEVEL` | Start straight in this level (skips the front end unless `RC_FRONTEND=1`). Without it the game boots into the front end; the level loaded behind it is Novalis (1) |
| `RC_LANDING` | `1`: the boot's level enters as after a level change (`entry`: the music pause / unpause and `ShipLandingStart`'s landing scene); default: the level's start in mode 0 (or `RC_HERO_AT`) |
| `RC_FRONTEND` | The front end (the card check, the logos, the title world, PRESS START, the main menu) is the default start. `0`: skip it and start in the level; `1`: keep it even with `RC_LEVEL` |
| `RC_UNPORTED` | `1`: every 600 ticks, print the calls the moby loop met without a port so far (`Services::unported`, by name and count) |
| `RC_SKIP_LOGOS` | `1`: in the front end, skip the publisher logos movie and go straight to the title |
| `RC_SAVE_DIR` | the memory-card folder (`0` or empty: no card); default `<config>/rerac/memcard`. `RC_SAVE_TRACE=1` logs every card state change |
| `RC_CAM` | Starting camera `ex,ey,ez,tx,ty,tz` (eye and target, game units) |
| `RC_PLAY_SCRIPT` | Scripted pad actions by gameplay tick, such as `0-179:stick 0 -1`; used for reproducible moving-scene experiments. Native handheld render runs accept `RERAC_NATIVE_PLAY_SCRIPT`; exploratory device benchmarks accept `benchmark_command.py --play-script`. |
| `RC_SCREENSHOT` | Save a screenshot to this path, then exit |
| `RC_SCREENSHOT_DELAY` | Seconds before the screenshot (default 3) |
| `RC_DUMP_FRAMES` | `start..end`: save every frame from update `start` to `end` (inclusive) as `frame_NNNNN.png` into `RC_DUMP_DIR` (default `frames`), then exit (dev only; frame-exact, offscreen like `RC_SCREENSHOT_FRAME`) |
| `RC_DUMP_DIR` | Folder for `RC_DUMP_FRAMES` |
| `RC_DUMP_REALTIME` | `1`: `RC_DUMP_FRAMES` in real-time mode (wall-clock ticks as in play, not frame-exact; dev only) |
| `RC_DUMP_TICKS` | `n,m,…`: in frame-exact mode, update k runs the k-th entry's game ticks, cycled (`1,0` = a 120 Hz display, `2` = 30 Hz; dev only, for real-time pacing repros) |
| `RC_NOVSYNC` | `1`: request presentation without vsync and disable the 60 fps limiter; EGL GL exposes Immediate when the actual config supports interval zero (see [render backends](render-backends.md)) |
| `RC_DRAW_FINISH_PROFILE` | `1`: explicitly request the separate blocking GLES draw profile after a performance window. Normal present-rate counting does not enable it. |
| `RC_FAST_EFFECTS` | Experimental visual tradeoff: `1` blends effects directly into the main linear-light target, avoiding display-space conversions. Glow, translucency and subtraction differ from the original, and alpha behavior on transparent secondary targets can differ. Defaults off; physical performance and quality are not yet established. |
| `RC_DISABLE_GIZMOS` | `1` skips unused Bevy debug-gizmo plugins while retaining the light plugin's required asset resource; `0` restores them. Defaults to `1` for the AArch64 Linux `vertex-data-textures` handheld build and `0` elsewhere. The game does not use Bevy gizmo drawing. |
| `RC_TRIM_UNUSED_POSTPROCESS` | `1` omits unused Bevy AA and post-processing plugins while retaining MSAA writeback and ReRAC's own effects; `0` restores them. Defaults to `1` for the AArch64 Linux `vertex-data-textures` handheld build and `0` elsewhere. |
| `RC_TRIM_UNUSED_SCENE_PLUGINS` | Experimental, default off: `1` omits unused Bevy animation, GLTF, scene and world-serialization plugins while retaining PBR without GLTF integration. Native Kalebo screen only; handheld and broad menu/transition compatibility remain unproven. |
| `RC_SEED_UMBRIS_BOLT_PARTS` | Experimental, default off: `1` lets Umbris dynamic bolts reuse that level's existing static high-detail mesh and texture assets when available. Materials and per-instance buffers remain separate. Handheld pause reduction is not yet established. |
| `RC_DEFER_LATE_PIPELINE_TRIMS` | Experimental, default off: `1` defers further pipeline-batch heap trims after the first fully ready batch for a level. Level-change and early reclamation remain, but later startup batches can also be deferred and retain more memory. Use only with a bounded memory run while evaluating the pause hypothesis. |
| `RC_TIE_MAX_DISTANCE` | Experimental, default off: a positive finite distance omits static props whose entire bounding sphere lies beyond that view depth. `planet-performance` selects 120 units on Eudora, Rilgar, Umbris, Pokitaru and level-18 Veldin, 200 on Kalebo, and no extra cap elsewhere; it resolves again on each level load. It enables medium terrain on Eudora and Nebula, with Gaspar and Kalebo queued in source for the next game build; it also enables Rilgar's uniform-height grid and additive/fade pipeline prewarming on Aridia, Umbris, Batalia, Pokitaru and Kalebo, plus translucent prewarming on Pokitaru. Explicit switches override the preset. Collision and gameplay objects are unchanged, but distant structures can disappear; whole-level visuals are not established. |
| `RC_GRID_HEIGHT_UNIFORM` | Experimental, default off: `1` retains Rilgar liquid-grid geometry when only its height changes, and sends current height to its shader. The `planet-performance` preset enables it on Rilgar unless explicitly set to `0`. Other levels and gameplay water state are unchanged. One audio-on handheld A/B measured 30.593 vs 30.116 FPS; whole-level coverage is not established. |
| `RC_WORLD_INDEX_RELEVANT_KEYS` | Experimental, default off: cache each static-world index selection using only the inputs it consumes, including relevant LOD resource identity. The `planet-performance` preset enables it unless explicitly set to `0`. One Veldin moving handheld pair improved the first two five-second windows from 30.0/30.8 to 30.6/31.7 FPS; the result is route-specific. |
| `RC_FIXED_PROP_U16_INDICES` | Experimental: `1` uses 16-bit indices for fixed baked-prop batches when every index fits, retaining 32-bit indices otherwise; `0` disables it. The `planet-performance` preset enables it on Nebula G34, Quartu and Kalebo unless explicitly overridden; source also queues Pokitaru for the next game build. Geometry and draw order are unchanged. Moving handheld samples improved with audio; whole-level performance is not established. |
| `RC_EXPERIMENTAL_PROP_SIMPLIFY` | Default off. `1` enables lossy fixed-prop simplification on Gaspar, Quartu or Kalebo when `RC_PROP_SIMPLIFY_LIBRARY` points to the pinned optional library; the typed benchmark sets both. Vertices may move up to 0.5 game units and triangles may reorder within compatible groups, so seams and close collision appearance can change. Sampled moving handheld runs improved with audio, and two local views per screened planet retained major structures. Broad and temporal quality remain unproven. |
| `RERAC_HANDHELD_MESHOPT_QUARTER` | Build-time runtime experiment: `1` packages a quarter-target variant of the optional simplifier library. It uses the same error and material safeguards but can change silhouettes and seams more than the standard library. In one matched audio-on Kalebo pan it improved the first-three window mean from 29.67 to 29.97 FPS; sustained >30 and broad visual quality remain unproven. The standard and quarter runtimes can coexist as separate releases. |
| `RERAC_HANDHELD_MESHOPT_QUARTER_ERROR` | Build-time experiment: `1` packages the quarter-target library with a higher simplifier error input while retaining the 0.5-unit vertex-movement rejection. This permits stronger changes to surfaces and texture detail. One audio-on Kalebo pan measured 30.2–31.2 FPS in the sampled moving windows at about 60 ticks/sec; two local views looked coherent, but full-level appearance and performance remain unproven. Keep this variant exploratory. |
| `RC_SEA_SKIP_POOL_L2` | Experimental, default off: omit Pokitaru's pool sea additive L2 visual layer while retaining the other sea layers and water simulation. The 070132 moving handheld run activated it alongside other options; its individual FPS effect has not been isolated. |
| `RC_OCEAN_HOLD` | Experimental, default off: reuse Pokitaru ocean meshes for up to four ticks when camera, geometry inputs and surface visibility agree; only visual bob, scroll and color can lag. Gameplay water updates remain live. |
| `RC_POOL_MOTION_BANK` | Experimental, default off on the vertex-data-texture path: keep Pokitaru pool meshes stable while a shared uniform bank carries their existing four-tick scroll and alpha animation. |
| `RC_MOBY_FADE_PREWARM` | Experimental, default off: with `RC_MOBY_PREWARM=1`, prewarm fade pipelines from already-built Umbris class-13 or Aridia/Batalia/Pokitaru/Kalebo static actor parts using zero-area proxies. Same-build Aridia and Batalia comparisons avoided roughly one-second pauses with it on; a Kalebo moving pair also avoided long stalls. The `planet-performance` preset enables it on those five planets. Whole-level behavior remains unproven. Typed benchmark requests that explicitly enable a child prewarm still require explicitly enabling its parent switches. |
| `RC_MOBY_TRANSLUCENT_PREWARM` | Experimental, default off: with both existing moby prewarm switches on, include translucent static-actor passes on Batalia, Pokitaru or Kalebo. Both Kalebo variants became ready in a local screen; their physical benefit there remains unmeasured. Batalia has not been screened with this switch. |
| `RC_THREE_TICK_BUDGET` | Experimental, default off: allow up to three already-due gameplay ticks on a slow rendered frame; fixed-step time and deterministic mode are unchanged. One moving Pokitaru pair showed 56.37 vs 53.89 actual ticks/s but retained long stalls; different game speeds can change the scripted trajectory. Input and the rendered camera can be shared across three ticks, and responsiveness is not established. |
| `RC_RECOVER_FRAME_DEBT` | Experimental, default off: retain up to one second of eligible gameplay time after a stall and recover it at up to three fixed steps per render. Automatically enables the three-tick budget. One moving Pokitaru pair improved actual game speed but discarded about 2.38 seconds of queued audio; it is not a playable preset. |
| `RC_RECOVER_GENTLE` | Experimental, default off: repay bounded gameplay debt at about 10% extra ticks, and adapt post-mix audio under buffer pressure at up to 1.10× speed. Automatically enables the three-tick budget. One audio-on Pokitaru pair measured 58.98 vs 56.13 ticks/s and zero dropped PCM in both, but ON was 32.59 vs 33.74 FPS; long pauses and sub-30 windows remained. The adapter can raise pitch, and listening/playability review is pending. Do not enable together with `RC_RECOVER_FRAME_DEBT`. |
| `RC_FRAME_CAP` | `0`: no 60 fps limiter (`crate::frame_pace`; also off with `RC_NOVSYNC=1`); ticks then follow the wall clock. `1`: the limiter in frame-exact runs too (`RC_DUMP_FRAMES` / `RC_SCREENSHOT_FRAME` otherwise render as fast as they can) |
| `RC_THREADS` | `n`: cap Bevy's requested total thread count; default and `0`: size by core count. In pinned Bevy 0.19.1, each pool has a minimum of one thread, so requests 1, 2 and 3 each create one I/O, one async-compute and one compute worker. Requests 1 and 2 were confirmed identical in RG40XX H task samples; compare actual pool counts when tuning. (3 was the default in v0.3.1 and showed a black window on a Windows PC on Vulkan.) |
| `RC_PARALLEL_POSES` | `1`: evaluate four or more uncached poses in joined CPU batches on the calling thread and the existing compute pool. Snapshot/modifier inputs are frozen for the batch; palette writes retain instance order. Smaller batches remain serial. Candidate renderer profile controls this experiment; separate output and physical performance evidence are required. |
| `RC_DENSE_DYNAMIC_PALETTE_SCREEN` | `1`: pack visible dynamic actors' full palette slots into a dense GPU prefix; `0`: retain original slots. When unset or `auto`, the opt-in `planet-performance` preset selects it on Rilgar, Umbris, Batalia, Gaspar and Quartu, re-evaluating on level changes. Physical audio-on samples passed over 30 FPS on one route in each level, not whole-level coverage. |
| `RC_DENSE_DYNAMIC_VARIABLE_SCREEN` | With dense packing enabled, `1` packs each visible actor's shader-readable class prefix; `0` retains full blocks. The staged `planet-performance` auto policy selects this on Umbris, Batalia and Gaspar per level; it is not yet in the installed game. Their sampled audio-on device comparisons passed every five-second window with this option, while each matched control had sub-30 windows. This is route evidence, not whole-level coverage. |
| `RERAC_HANDHELD_PARALLEL_POSES` | `1`: select the existing parallel-pose path for an exploratory handheld performance run through its typed launch request; absent/`0` leaves the frozen profile unchanged. Veldin18 showed a small directional gain; Pokitaru's steady scene did not dispatch workers and Umbris still stalled. |
| `RC_SPARSE_PALETTE_UPLOADS` | `1`: the main bone palette shares an immutable source snapshot across extraction and uploads exact changed row spans to the same integer texture. Initialization, resize, odd/dense/oversized updates retain full uploads; snapshots are limited to 1 MiB payload per opted-in palette. Other data assets retain their existing policy. Experimental profile flag; actual GPU row counters and physical FPS remain separate checks. |
| `RC_CACHE_WORLD_LODS` | `1`: reuse exact CPU tie/terrain LOD decisions only when all camera, projection, detail, fog, occlusion and relevant resource inputs are unchanged. Geometry-setting/entity mutations invalidate; light tails still update independently. Separate same-binary image and physical FPS checks are required. |
| `RC_HANDHELD_CONTINUOUS` | `1`: use Bevy continuous window updates for both focus states. This is separate from vsync and keeps the fixed game clock. Performance runs report actual focus and update policy; image and physical speed checks remain separate. |
| `RC_RENDER_DIAG` | `1`: Bevy's per-pass render timings (CPU only on Metal), view/main-update counts, pending capture pipelines, current mesh slab GPU capacity, post-level CPU asset/lump/animation/texture bytes and Linux glibc/scheduler counters. The texture feature also reports current payload/texture allocations. These partial counters exclude opaque driver allocations and are not total RSS/PSS. |
| `RC_VERTEX_DATA_KEEP_STORAGE` | Native diagnosis only, with `vertex-data-textures`: `1` retains the adapter's supported storage limits to separate data-texture decoding from Bevy's uniform-mesh fallback. It never raises capabilities; leave unset/`0` for the handheld path. |
| `RC_MESH_SLAB_DEFAULT_NODES` | Native diagnosis only, with zero-storage `vertex-data-textures`: `1` keeps upstream's 131,072 bookkeeping nodes per mesh slab instead of 16,384. Compare current GPU buffer capacity as well as CPU heap allocation; never a content/quality change. Ordinary storage rendering already retains upstream's default. |
| `RC_MESH_SLAB_SHARED` | Experimental zero-storage `vertex-data-textures` path: `1` restores shared mesh slabs. The default uses dedicated mesh buffers (`large_threshold=0`) to isolate frequent index/vertex updates from static geometry; compare driver waits, memory and images. Ordinary storage rendering retains the upstream allocation threshold. |
| `RC_WORLD_INDEX_FRESH` | Experimental texture path: `1` replaces only changed, nonempty world-index lists with a fresh dedicated allocation through Bevy; unchanged lists reuse their allocation and immutable vertices stay resident. Explicit `0` keeps in-place updates. The opt-in `planet-performance` policy selects fresh allocations on Nebula G34, Quartu and Kalebo, resolving per level and preserving frame ownership across transitions; Nebula's automatic selection is pending a device build. Individual moving handheld pairs improved on these planets, but whole-level speed and memory headroom are unproven. |
| `RC_STABLE_MASK` | Default/unset/`1`: order depth-writing alpha-mask batches by their first scene entity, preserving instancing and blend/depth state across storage/uniform mesh paths. `0`: restore Bevy's GPU resource-ID order for diagnosis. The opt-in indirect path retains GPU instance ordering. |
| `RC_MASK_TRACE` | `1`: log alpha-mask batch keys, shaders and instance order at frame 180; diagnostic only. |
| `RC_GL_SINGLE_THREAD` | GL defaults to serial render schedules for its single context; `0` restores parallel render preparation for comparison. The backend still serializes access to the shared EGL context. The handheld profile pins this independently; validate real thread handoffs, image, memory and cleanup before accepting its performance. Gameplay stays parallel. |
| `RC_MAIN_SINGLE_THREAD` | Experimental texture build: `1` executes existing main/fixed schedules directly on their calling thread, preserving dependencies/ticks. Renderer, asset work and I/O keep their own policies. Default/unset retains Bevy's executor. Measure on the handheld before accepting; the profile pins this separately from GL scheduling. |
| `WGPU_GLES_CPU_STAGING` | Native EGL ES defaults to CPU memory for pure write staging; `0` restores mapped GL staging for comparison. |
| `WGPU_GLES_TIMINGS` | Set to report successful EGL presents/s and mean CPU time inside `eglSwapBuffers` every 5 s; these do not measure physical refreshes or asynchronous GPU completion. |
| `WGPU_GLES_FRAMEBUFFER_CACHE` | Native GLES experiment: `1` enables immutable attachment sets in a bounded cache lasting one queue submission. Default is off: the physical run gave only a small speed gain with a higher observed memory peak. External/default framebuffers retain their existing route. Timings also report framebuffer setup/clear/cleanup CPU categories and cache reuse. |
| `WGPU_GLES_FRAMEBUFFER_REUSE` | Native GLES experiment: `1` preserves the draw-framebuffer binding across command buffers and skips identical attachment sets within one submission. With the full cache off, this creates no extra framebuffer objects. All other state resets remain; external views use the existing path. Separate from the full framebuffer cache. |
| `WGPU_GLES_COMMAND_TIMINGS` | `0` disables detailed per-command CPU clock reads while retaining independent present windows from `WGPU_GLES_TIMINGS=1`. Default is on when those diagnostics are enabled. Use a separate frozen profile for a comparison without command-timing overhead. |
| `RC_ACTOR_ALPHA_SPLIT` | Experimental texture renderer: `0` omits the low-alpha companion pass of ordinary actors with a depth-writing pass. Fades, glow, wholly translucent parts and explicitly ordered draws retain their passes. Can sharpen soft edges/remove faint surface detail. Default/unset retains the original actor passes; candidate profile pins the experiment. |
| `RC_BILLBOARD_CPU_CULL` | Experimental texture renderer: default/on conservatively skips a billboard class/pass when no active matching camera can see any sprite within that pass's fade interval. Uses current transforms/frustums, generous sprite spheres and 2-unit distance slack; the shader retains exact alpha decisions. `0` restores shader-only rejection. |
| `WGPU_GLES_SKIP_EMPTY` | Native GLES defaults to skipping GL state resets for empty/debug-only command buffers; debug markers are retained and buffers with rendering/copy/query commands still reset state. `0` restores unconditional resets. Timings report the skipped count and actual reset CPU time. |
| `RC_DRAW_STATS` | `1`: every 300 frames, per material type the mesh entities, the visible ones and their distinct materials / meshes, and the active cameras (`crate::draw_stats`) |
| `RC_MOBY_DUMP_AT` | `<tick>`: print the **F9** moby dump once at that gameplay tick (headless runs); `RC_MOBY_DUMP_RADIUS` = its distance from the hero (default 12) |
| `RC_RESPAWN_PROBE_AT` | `<tick>`: print the respawn state once at that gameplay tick, as **F10** does in dev builds (the format of `work/scratch/respawn_probe.py`, which reads the same tables from a running PCSX2 over PINE: compare the two line by line) |
| `RC_TRACE_RESPAWN` | `1`: at every death reload, the spawn test's verdict for each Kerwan trooper (574) with the bits that decided it, and a line whenever a trooper blows up or is deleted (`respawn trace:`) |
| `RC_TRACE_BOTS` | `1`: Clank's gadgetbots and their pads (class 857 / 1302) on stderr: each bot merged into a pad with the count left, each knock-back home, each pad trigger with its count, mission and the class and state of each linked door (a door opens only from state 2) |
| `RC_ASPECT` | `4:3` (default: the original TV picture), `16:10` or `16:9` (Hor+: the view widens, the HUD's side elements move to the frame's edges, the menus stay in the centred 4:3 box); overrides the Port Options value at start (crate::display) |
| `RC_RESOLUTION` | `window` (default: the largest frame of the Aspect ratio that fits the window) or `160`, `192`, `240`, `300`, `360`, `416`, `720`, `1080`, `1440`, `2160` (a frame that many lines high at the Aspect ratio, scaled to the window); overrides the Port Options value at start (crate::display) |
| `RC_FULLSCREEN` | `1`: borderless fullscreen on the current monitor; `0`: windowed; overrides the Port Options value at start (F11 toggles in game) |
| `RC_WINDOW_SIZE` | Initial physical window dimensions as `WIDTHxHEIGHT`, each in `1..=8192`; default `1024x768`. The initial game frame fits these dimensions and the selected aspect/resolution. Handheld validation uses `640x480` to avoid a desktop-sized startup allocation. |
| `RC_PIPELINE_SYNC` | `1`: request Bevy's synchronous pipeline compilation to reduce overlapping compiler work; default asynchronous. Bevy ignores this switch on macOS/iOS/Wasm and builds without multithreading. |
| `RC_FOG` | `0`: disable fog |
| `RC_NO_LIGHT` | `1`: skip the load-time lighting passes (tfrag, tie, shrub, moby); stored colours used |
| `RC_WORLD_LIGHTS` | `0`: point lights (explosions) do not relight tfrags, ties and shrubs |
| `RC_MAP_TRACE` | `1`: one line whenever the level's map state moves (into the page menu, back, or lost: a blank map page), with the frame, tick and mode (`menu_render::map_trace`) |
| `RC_WORLD_LIGHTS_TRACE` | `1`: print, every frame, the frame time, the point-light bank and the listed tfrag / tie / shrub counts |
| `RC_LOD` | `0`: force tfrag LOD 0 |
| `RC_LOD_TINT` | `1`: tint tfrag LOD 1 red, LOD 2 blue, clipping path green |
| `RC_TIE_LOD` | `0`: force tie LOD 0 with morph k = 0 (culling unchanged) |
| `RC_TIE_LOD_TINT` | `1`: tint tie LOD 1 red, LOD 2 blue |
| `RC_TIE_BAKED` | Experimental integer-texture graph: `0` disables baking of static props. Default uses retail medium/far meshes, bakes transforms/static colors, retains per-instance occlusion/LOD/fog and omits dynamic prop point lights. Morph colors use a cheaper float blend (200,000 reference samples differ by at most 2/255; fixed colors/endpoints use the original byte values). `RC_TIE_LOD=0` also selects the original class-mesh path. Actors, collision and game logic retain their existing paths. |
| `RC_SHRUB_BAKED` | Experimental integer-texture graph: `0` disables spatial baking of foliage. Default bakes transforms/static colors, preserves wind/distance fading/fog and omits dynamic shrub point lights. Uses CPU-compacted visible indices and a shared AREF12 list in place of separate opaque32/fading12 lists. Requires shrub texture arrays. |
| `RC_WORLD_SPATIAL` | Experimental baked world: `1` restores 64-unit spatial meshes. Default uses one prop mesh and one foliage mesh; per-instance visibility/LOD still selects the submitted indices on the CPU. |
| `RC_WORLD_ALPHA_SPLIT` | Experimental baked props/foliage: `1` restores both GS alpha-test halves. The current handheld profile omits the extra colour-only low-alpha pass, retaining the depth-writing tested pass and its existing threshold (props96, foliage12). This removes faint transparent pixels and can change glass/soft edges/fade tails; actor and terrain passes retain their existing rules. Require image review and device timing. |
| `RC_TFRAG_BAKED` | Experimental integer-texture terrain: `0` restores the GPU's terrain morph/point-light path. Default bakes UV/static colors and uses fixed retail LOD0 geometry for visible fragments, keeping exact fragment culling/fog. Removes morphing and dynamic terrain point lights. Requires the terrain texture array. |
| `RC_TFRAG_FIXED_LOD1` | With baked terrain, `1` selects retail medium-detail strips for visible fragments, falling back to LOD0 when unavailable; `0` keeps high detail. The opt-in `planet-performance` policy chooses per level, re-evaluating on each level load; explicit `0` or `1` overrides it. Quartu LOD1 plus U16 compaction is staged for the next runtime update after one audio-on route improved; this is not whole-level visual or performance coverage. |
| `RC_TIE_ATLAS`, `RC_SHRUB_ATLAS`, `RC_TFRAG_ATLAS` | Experimental `vertex-data-textures` graph: `0` disables that world's 128px texture-array batching. Default on when all required textures fit the initial 256-layer bank; larger/missing-texture sets retain per-texture meshes. Reduces texture detail and changes some blend ordering; geometry, game time and LOD/culling remain. Native/Mali quality and performance must be measured separately. |
| `RC_COARSE_WORLD_PROPS` | Experimental baked prop graph: `1` prefers the coarsest existing retail mesh when nonempty and no more triangles than the current medium/far fallback. Changes static prop detail; retains gameplay/collision/actors and the existing runtime occlusion, culling and fog. Frozen schema-10 profile controls it; initially off for the visual control. Requires reviewed image and separate physical performance evidence. |
| `RC_SEA` | `0`: do not draw the seas and liquid surfaces of the draw callbacks (crate::sea_render) |
| `RC_NO_TIES` | `1`: do not draw ties |
| `RC_NO_SHRUBS` | `1`: do not draw shrubs |
| `RC_SIMPLE_SEA` | `1`: omit secondary pool shimmer and the duplicate scrolling overlay; the base pool and one moving layer remain. Experimental visual tradeoff. |
| `RC_SKIP_HIDDEN_HERO_PALETTE` | `1`: skip the generic gameplay hero's static palette only while its selected base group is fully hidden and no metal pass needs it. Experimental exact-work reduction. |
| `RC_REDUCE_DISTANT_SPARKS` | `1`: omit a stable half of distant translucent additive child sparks; simulation and near/parent effects remain unchanged. Experimental visual tradeoff. |
| `RC_LARGE_RETAINED_FX` | `1`: use a separate 320-vertex uniform bank for eligible larger callback effects. Experimental, default off. |
| `RC_MESH_REUSE_INDEX` | `1`: retain matching dedicated index allocations without rewriting their contents. Experimental GPU path. |
| `RC_MESH_REUSE_VERTEX` | `1`: reuse compatible dedicated vertex allocations for modified meshes, rewriting their full contents; index and shared-slab allocation remain unchanged. Experimental GPU path. |
| `RC_SKY_ROT` | Sky rotation speed in ticks per 60 Hz tick (`0` freezes; default 1) |
| `RC_SKY_BATCH` | `1`: use an atlas to combine textured sky faces within each shell where the textures fit; experimental and default off. |
| `RC_AUDIO_LINEAR` | `1`: use two-tap audio interpolation at 48 kHz; experimental, default off. |
| `RC_AUDIO_PROFILE` | `1`: log coarse sound-control, synthesis and mixing timings; diagnostic, default off. |
| `RC_EXTRACT_PROFILE` | `1`: log aggregate render-world receive and extraction wall times; diagnostic, default off. |
| `RC_EXTRACT_SINGLE_THREAD` | `1`: use a serial executor only for render-world extraction; experimental, default off. |
| `RC_ANIM` | `0`: disable moby animation (bind pose) |
| `RC_MOBY_CPU_LIGHT` | `1`: use the bit-exact CPU moby lighting (bind pose) instead of the GPU path |
| `RC_MOBY_GLOW` | `0`: no moby glow list (glow packets drawn lit instead of in the moby's glow colour +0x90) |
| `RC_MOBY_LIGHT_CHECK` | `1`: compare GPU vs bit-exact CPU moby lighting at load and report |
| `RC_OCCL` | `0`: occlusion off; `1`: freeze the mask built from the starting camera |
| `RC_OCCL_STATS` | `1`: print occlusion cell and cull counts, at most once a second |
| `RC_GIVE_HYDROPACK` | `1`: own the Hydro-Pack (item 4) from the start (debug; the swim code reads it) |
| `RC_GIVE_ITEMS` | `id,id,…` (decimal or `0x` hex): own those items from the start (debug; `rc_game::inventory::debug_grant`, docs/plan/gadgets.md §6); the last back (2 Heli-Pack, 3 Thruster-Pack, 4 Hydro-Pack), feet (28 Magneboots, 29 Grindboots) and head item (5..7) among them are saved as equipped, and the last hand item (e.g. 12, the Swingshot) is requested into the hand. Unset: the game's own starting state |
| `RC_GIVE_ITEMS_EQUIP` | `0`: `RC_GIVE_ITEMS` only owns the items (nothing equipped; equip them in the pause menu's Gadgets page) |
| `RC_HERO_AT` | `x,y,z[,yaw]`: place Ratchet there at the level load, before the hero init's ground snap (debug; e.g. on a grind rail with `RC_GIVE_ITEMS=29`) |
| `RC_SHIP_ADOPTED` | `1`: a placed ship was adopted (0x160540) from the start: level 13 with `RC_SHIP=2` takes Gemlik's placed 533 as the ship at the load, as after the escape (debug) |
| `RC_LEVEL_CAMERAS` | `0`: do not load the level's camera records (no class-17 regions: the follow camera alone, as before `rc_game::follow_camera::level`; for before / after comparisons) |
| `RC_GIVE_BOLTS` | `n`: start with n bolts (debug; e.g. to buy at the Gadgetron vendor) |
| `RC_GIVE_GOLD_BOLTS` | `n`: n gold bolts collected from the start (debug; e.g. to buy a gold weapon on Novalis) |
| `RC_GIVE_GOLD_WEAPONS` | `id,id,...`: those items' gold versions owned from the start (decimal or `0x` hex; debug: the gold look and effects; give the items with `RC_GIVE_ITEMS`) |
| `RC_INTERACT_TRACE` | `1`: log the context prompt's owner changes, the "use" hand-offs (vendor, talkers), vendor purchases and sounds (docs/plan/interaction.md) |

Examples:

```
RC_LEVEL=13 cargo dev                                  # start on Gemlik Base
RC_GIVE_ITEMS=2,12,29 RC_GIVE_BOLTS=5000 cargo dev     # Heli-Pack, Swingshot, Grindboots, 5,000 bolts
RC_DUMP_FRAMES=100..160 RC_DUMP_DIR=work/captures/run1 cargo dev
```
