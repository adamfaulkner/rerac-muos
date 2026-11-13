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

Focused prop tests9/9, vertex-data CPU tests10/10 and both exact native GLES
GPU readbacks1/1 passed. Evidence: work/handheld/graphics-followups/props-tests.log,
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
