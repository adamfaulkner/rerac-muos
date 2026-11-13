# Native graphics follow-ups — November 13

User requests completing the remaining proposed graphics experiments and installing
the final selected build. Keep native 640×480, audio, saves/settings and structural
geometry fixes. Root codes, Astra advises, Luna builds/tests; workflow-only Astra
every 30 active minutes. No data verification or full test sweeps. SD2 only,
current plus two backups, shared runtime reuse and delta deployment.

## Bounded scope

1. Attribute dynamic vertex-data texture update stalls, then test bounded resource
   rotation if justified. Preserve per-slot snapshots and refresh material bindings.
2. Test exact-opaque baked prop classification; mixed textures and non-128 vertex
   alpha retain existing passes. Experimental switch RC_TIE_OPAQUE_SPLIT=1,
   fixed baked geometry only. Original morphing path remains unchanged.
3. Audit actor opacity/overdraw for opportunities not already implemented; test
   justified candidates. Ordinary actors already call gs_state::draws.
4. Compare selected changes on Gaspar, Novalis, Veldin and Pokitaru, review captures
   and game tick rates, then install the selected playable build.

Async framebuffer flipping was already tested on four planets and rejected as a
universal optimization. Do not repeat it or increase presentation queue depth.
Existing polynomial color conversion, upload granularity and minor shader math
probes were also tested and rejected. They are not new ideas for this batch.

## Candidate design and reproduction

`RC_PALETTE_TEXTURE_SLOTS=3` rotates only the placed-actor animation palette,
with at most three GPU textures and independent immutable CPU snapshots.
Unrelated textures, uniforms and extra actor sets retain their update policy.
Sparse comparisons use the selected slot's snapshot, falling back to full byte
comparison when the producer hint refers to a different frame. Resizes restart
the ring; logical-length changes regenerate the header. Queue ordering still
protects busy resources, so this is not an assumption that three frames imply
GPU completion. Preparation ordering explicitly uploads vertex data before
normal/metal materials bind it. Only materials using that palette are refreshed.
`RC_PALETTE_TEXTURE_SLOTS=1` is the matched material-refresh overhead control;
zero/unset is ordinary rendering. Do not credit a win unless it beats ordinary
rendering as well as the refresh control. Exact GPU readback checks unchanged,
changed, skipped-history and resized payloads and binds through append_binding.

`RC_TIE_OPAQUE_SPLIT=1` partitions fixed baked props by triangle. Every corner
must reference an enabled atlas layer whose entire mip chain is exactly GS alpha
128, and the selected fixed vertex color must also be 128. Other triangles keep
the prior alpha-tested/optional low-alpha passes. Each bucket keeps independent
vertex remaps, instance groups, LOD selections and index widths. Existing Kerwan
hard-coded neighbor pairing is disabled for this experimental partition.
Morphing props are deliberately excluded: their intermediate color arithmetic
needs a separate proof. Review coplanar surfaces, windows and railings because
opaque versus alpha-mask phase order changes even when alpha itself is exact.

Local validation uses `cargo xtask test-quick rc-engine --vertex-data-textures`
with focused filters `tie_render::baked::tests::`, `vertex_data::tests::` and the
exact ignored GPU tests `vertex_data::gpu_tests::integer_vertex_words_and_dynamic_updates_are_exact`
and `vertex_data::gpu_tests::rotating_palette_slots_preserve_exact_gpu_words`.
GPU commands run through the existing container validation display with
`WGPU_BACKEND=gl MESA_GL_VERSION_OVERRIDE=3.2` and native GLES adapter evidence.
The ignored `moby_render::tests::actor_mixed_multiplier_opacity_opportunity`
fixture audit uses `RC_EXTRACTED=/game-data`; its count assumes opaque textures,
so it is an upper bound rather than a promised render reduction.

The host wrapper `work/handheld/native-pipeline-experiments/queue_graphics_followups.py`
takes `CANDIDATE_JSON LEVEL MODE`. Modes: `control`, `props`, `ring1`, `ring3`,
`combined`; levels: 0,1,9,11. It wraps the existing guarded queue_run.py, sets
native 640×480, Reduced, audio on, terrain LOD0 for 0/1 and LOD1 for 9/11, frame
alias + opaque terrain on, isolated settings/card/cache and primary-window
capture. Each 30-second route alternates right-stick camera motion every 75 game
ticks from tick300. Standard collect_run.py and cleanup_run.py take the emitted
run name. Capture target is the window, avoiding the separately reported aliased
image-target capture corruption. No new runtime image is required.

## Local evidence and actor decision

Focused prop tests 9/9, vertex-data CPU tests 10/10 and both exact native GLES
GPU readbacks 1/1 passed. Evidence: work/handheld/graphics-followups/props-tests.log,
vertex-data-cpu.log, integer-vertex-words-gpu.log and rotating-palette-gpu-retry.log.
The first ring test incorrectly required rotation for an intentionally unaligned
payload, where the uploader correctly takes its ordinary full-upload fallback.
The corrected assertion distinguishes that case; additional updates exercise
ring wrap and sparse restoration. The first failed log remains preserved.

Actor fixture audit passed on the four scenes. Across high/low non-glow class
triangles, the recoverable upper bound is zero in every case:

| Level | Non-glow triangles examined | Opaque triangles trapped in mixed-multiplier part |
|---|---:|---:|
| Veldin00 | 74,938 | 0 |
| Novalis01 | 144,156 | 0 |
| Gaspar09 | 101,455 | 0 |
| Pokitaru11 | 102,343 | 0 |

This is a geometry census, not submitted-triangle counts or frame time. Ordinary
actor exact opacity already exists, and atlas grouping preserves the relevant
alpha ranges. No new actor split is justified by these scenes. Arbitrarily
sorting AlphaMask draws front-to-back is not equivalent: those GS passes blend
while writing depth (mask_order.rs). Preserve their visual order. The remaining
safe classification experiment is the fixed baked prop split.

Workflow checkpoint: use one frozen ARM candidate for all screens; keep source
unchanged during Cargo runs, finish exact cleanup before next device ticket,
and expand only a useful Gaspar candidate to four-planet coverage. Do not repeat
passing checks unless relevant code changes. The separate workflow advisor
suggested process changes only, not renderer algorithms.

## First native screen: Gaspar

Frozen candidate: `work/handheld/20261113T153501Z-build-6def782d183f/candidate`,
release 4451df46a9e3981b12ae02e607068f7ed97f7ac78877371e294a66e50f6e7280.
Build passed; deployment 20261113T154218Z-deploy-07dd56a8c0b9 transferred 13,002,415
bytes using d5420 as delta base and reused the runtime. Guarded retention
20261113T154200Z-guarded-retention-e4d989fbcc4d removed only ec53; d5420 and e4
remain as backups. The installed Ports selection remains d5420 during tests.

| Gaspar variant | FPS | p95 ms | Game Hz |
|---|---:|---:|---:|
| Ordinary control | 27.795 | 50.638 | 60.024 |
| Exact opaque props | 28.320 | 47.670 | 60.038 |
| One palette slot + refresh | 28.273 | 52.541 | 60.010 |
| Three palette slots + refresh | 27.916 | 51.023 | 60.030 |

All four completed unforced with clean runtime/memory and intact 640×480 frames.
Each exact SD2 run was removed after collection. First cleanup refused the new
name because the inner allowlist had not been extended with the host wrapper;
root added only the four-level×five-mode explicit names, retaining all guards,
and cleanup was retried without repeating the benchmark.

**Reject palette rotation for this batch.** It does not beat its matched rebind
control and improves ordinary mean by only 0.4%, with worse p95. Do not run a
combined variant or enable rotation in production. This is a negative result
for this implementation/workload, not proof that no texture hazard exists.
The ordinary uploader was subsequently restored to keep its single texture and
snapshot directly, avoiding slot-vector allocation/cloning when rotation is off.
The opt-in prototype and regression remain available for future evidence.

Prop classification moves 185,912 triangles to exact opaque and keeps 19,712 mixed
(all LODs, not per-frame submission counts). Vertices remain 172,751, but spatial
prop draws increase 116→164. The 1.9% mean gain alone is inconclusive, especially
because the refresh-only control shows a similarly small variation. Continue
other three scene pairs before deciding; review p95 and images as well as mean.

## Four-scene prop result and production selection

| Scene | Control FPS | Props FPS | Control p95 ms | Props p95 ms | Control / props Game Hz |
|---|---:|---:|---:|---:|---:|
| Veldin00 (opening + gameplay) | 27.047 | 32.672 | 55.792 | 45.561 | 59.024 / 59.515 |
| Novalis01 | 28.628 | 28.710 | 49.003 | 47.851 | 60.019 / 59.984 |
| Gaspar09 | 27.795 | 28.320 | 50.638 | 47.670 | 60.024 / 60.038 |
| Pokitaru11 | 30.946 | 31.218 | 39.307 | 40.250 | 59.627 / 59.637 |

All eight runs completed cleanly and each exact disposable SD2 directory was
removed after collection. Captures retain the expected scenes and cutouts. These
are 30-second sampled routes, not whole-planet minima or full-game qualification.
The long tails are not eliminated: Veldin's props run max 115 ms and Pokitaru's
max 256 ms remain despite improved/adequate mean throughput.

**Select only Veldin.** Its 20.8% mean and 18.3% p95 gains are large enough to
justify final-artifact confirmation. Novalis +0.29%, Gaspar +1.9%, and Pokitaru
+0.88% do not establish useful mean gains; Pokitaru's p95 gets worse. Do not
enable globally or add more geometry/neighbor-merging experiments to this batch.
Schema 26 adds opaque_prop_split=true, which resolves to RC_TIE_OPAQUE_SPLIT=auto.
The automatic policy selects level 0 only; explicit 1 retains the all-scene
experiment, while 0 disables it. Fixed baked geometry remains required.

Production candidate differences from measured 4451: selective profile/policy,
and removal of unused slot-vector allocation from ordinary vertex-data uploads.
The latter passed both exact GPU readbacks again (vertex-data-gpu-post-no-slot.log
and rotating-palette-gpu-post-no-slot.log). No palette rotation, extra frame
queue, new visual reduction, control/physics change, or new runtime is selected.
Existing local-only emergency-supervisor work remains outside this installation.
Final acceptance uses same-artifact Veldin finalcontrol (explicit0) versus
production (no prop override, testing actual profile) before updating Ports.

Workflow checkpoint 16:01 UTC: device sequence is the critical path; no extra
coordination or broad tests would shorten it. Host GPU checks overlapped device
runs. Freeze once, make one final build, and use one exact-artifact paired check;
keep cleanup names in both allowlists before queueing new variants.

## Final-artifact acceptance

Final code commit c522752. Focused final policy/profile tests passed 10/10 and 4/4.
Final ARM build 20261113T160823Z-build-1d5425415e72 passed; delta deployment
20261113T161411Z-deploy-05ba1162d687 transferred 7,348,197 bytes from 4451 without
copying the runtime. Guarded retention 20261113T161357Z-guarded-retention-fa9e97546d10
removed only e4 and retained installed d5420 plus experimental 4451. Final release:
8b0f597a3fbb805b0926886db009b1372ee8a2f8d88c33544bbde322fb035a71.

| Final Veldin candidate | FPS | p95 ms | p99 ms | Max ms | Game Hz |
|---|---:|---:|---:|---:|---:|
| Explicit prop split off | 27.318 | 56.253 | 82.377 | 105.999 | 59.601 |
| Automatic production profile | 34.023 | 48.397 | 72.791 | 99.991 | 59.624 |

This confirms 24.5% higher sampled throughput and 14.0% lower p95 on the exact
final artifact, with effectively unchanged game tick rate. Both runs completed
unforced with clean runtime/memory and intact 640×480 primary-window captures;
root reviewed the production image and log confirming opaque_prop_split=auto.
The two exact SD2 run directories were collected and removed. Full evidence:
work/handheld/native-pipeline-experiments/native-pipeline-20261111-level00-reduced-lod0-both-graphics-{finalcontrol,production}/.
This is opening Veldin plus gameplay on the fixed camera route, not a locked
30 FPS guarantee or all-area/full-game qualification.

All proposed investigations are resolved:
palette rotation rejected, actor finer classification ruled out by four-scene
census, fixed-prop opacity measured on four scenes and selected only on Veldin.


## Installed final build

Installation completed November 13 at 16:19 UTC. Ports → ReRAC selects final
release 8b0f597a3fbb805b0926886db009b1372ee8a2f8d88c33544bbde322fb035a71.
Receipt: work/handheld/native-pipeline-experiments/graphics-install-20261113T161928Z/receipt.json.
Saves and settings were preserved, and the shared runtime controller was unchanged.
Final device-status 20261113T162001Z-device-status-e37bfb69ef3b passed with the
native menu ready; device was left at the launcher. SD2 retains the installed
8b0 release plus d5420 and experimental 4451 backups, exactly three game releases.
All disposable experiment run directories were cleaned. No further work remains
in this experiment batch; subsequent optimization should start from these results.
