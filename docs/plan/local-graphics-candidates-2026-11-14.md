# Graphics candidate backlog and local experiments

User request: implement and screen these ideas locally before spending handheld
iteration time. **Do not access the handheld in this task.** Preserve native
640×480, audio, gameplay simulation and user saves. Prototypes remain opt-in;
local GPU results cannot establish Mali-G31 performance.

## Subsequent authorized handheld trial

The later [four-planet native comparison](handheld-larger-prop-cells-2026-11-14.md)
rejected 128-unit cells: all four means and p95 frame times worsened. The runtime
cell-size switch was removed; fixed 64-unit cells remain. Only the disabled
opaque-order experiment remains in source. The following local-screen decisions
and measurements are historical, not an instruction to retry or install128.

## Local-screen decision (historical)

Local screen complete on four planets; the handheld was never accessed. Keep
**only disabled experimental larger prop cells (`RC_PROP_CELL_SIZE=128`) and
opaque group ordering (`RC_OPAQUE_GROUP_ORDER=1`)** in runtime code. Production
cell size remains 64 and ordering remains off. No profile/launcher/save/audio
settings were changed and no device build was installed.

Pruned from runtime: projected-size prop LOD (redundant with cheapest available
coarse geometry), smaller 32-unit cells (slower in all four local scenes), tiny
child-spark filtering (negligible saved work), and the bounded single-triangle
occlusion probe (zero opportunity found in all sampled views). The original
screen-LOD prototype and complete tested patch remain with host evidence; the
historical experiment switches below describe that frozen candidate, not flags
still supported by current source.

Larger cells are the leading candidate for a future **authorized** handheld
comparison. Ordering is inconclusive, not a recommended default. Neither is a
proven Mali-G31 gain. Larger cells change a small number of overlapping/foliage
pixels in two captures; preserve the opt-in gate pending performance/playtesting.

## Candidates, in priority order

1. Front-to-back ordering of proven opaque terrain/props. Reduce hidden fragment
   work without reordering blended/depth-writing alpha-mask passes. Account for
   CPU sorting, index uploads, batching and coplanar ordering.
2. Spatial batching and visibility culling. Explore the tradeoff between draw
   submission cost and invisible geometry. Preserve per-instance LOD/occlusion.
3. Screen-size geometry detail. Use lower existing LODs for small projected props;
   preserve native pixels, nearby objects and structural silhouettes. Check
   missing LODs, narrow structures, camera motion and popping.
4. Selective effects reduction. Reduce decorative overdraw without changing
   simulation, RNG, combat cues, audio or HUD. Reduced-resolution soft effects
   are a later possibility only if savings justify compositing complexity.
5. Conservative occlusion. Start with static scenery; never hide from an
   unproven bounding-box occluder. Compare against existing retail visibility
   before adding a second system.

## Evaluation rules

Root implements; Astra advises on program ideas; Luna owns local builds/tests.
Separate workflow advice concerns iteration process only. Use existing dev
containers and unattended GLES display; no data re-verification or full suite.
Freeze one candidate with runtime switches; use four local scenes (Veldin,
Novalis, Gaspar, Pokitaru), matching route/resolution/settings. Keep host logs
and captures. Reject correctness failures and demonstrably redundant work;
report inconclusive performance honestly. No console deployment is authorized.

## Initial code findings

The renderer already applies retail occlusion masks, per-instance frustum/LOD
selection and CPU compaction of visible world indices before submitting batches.
A large batch therefore does not automatically submit all its hidden triangles.
Selective distant child-spark reduction also already exists. Experiments must
measure incremental changes rather than claim these mechanisms as new work.

## Implemented local screens

- `RC_OPAQUE_GROUP_ORDER=1`: sort selected groups within proven opaque world
  streams front-to-back by geometry-bound center; preserve triangle membership,
  winding, per-group order and alpha-mask passes. Camera participates in cache
  invalidation; unchanged order reuses published indices. This does not sort
  whole draw bins. Coplanar overlaps can change equal-depth winners despite
  stable equal-center ordering, so image review is required.
- `RC_PROP_CELL_SIZE=32` or `128`: compare against existing 64-unit baked-prop
  cells, with `RC_WORLD_SPATIAL=1`. Per-instance occlusion and visible-index
  compaction remain active. This explores batch overhead, not newly discovered
  visibility culling.
- **Pruned projected-size prop LOD:** implemented and unit-tested, then removed
  from runtime. `minimum_lod(counts, true)` already selects the cheapest available
  medium/far mesh. A screen threshold cannot choose a cheaper remaining LOD.
  Exhaustive 512 count combinations cover absent/equal/more-expensive geometry.
  Prototype retained in `work/local-graphics-20261114/screen-lod-prototype.rs`.
  This does not rule out creating new simplified meshes; that is different work.
- `RC_TINY_CHILD_SPARKS=1`: omit subpixel additive type-11 child sparks at least
  60 units away, after the existing distant-spark reduction. Preserve root
  particles, depth writers, other types and simulation/RNG. The experiment is
  scoped to 640×480, 4:3. Report actual incremental omissions; zero omissions
  mean no benefit in that route.
- `RC_STATIC_OCCLUSION_PROBE=1`: diagnostic only, every 60 render frames. Select
  up to 32 large projected triangles from currently drawn, owner-matching,
  baked exact-opaque terrain. Count selected prop groups whose entire projected
  bounds lie strictly within a triangle and farther than all its vertices.
  Reject near-plane crossings, invalid coordinates and edge ambiguity. This
  neither hides geometry nor claims a speedup; it measures remaining opportunity
  after retail culling before committing to another visibility system.

All switches default off except existing production settings. No handheld
commands, deployment, storage writes, launch or interruption are part of this
local task. Initial focused tests passed 4/4; final-freeze focused tests also
passed 4/4, with only the two established unrelated compiler warnings. Logs:
`work/local-graphics-20261114/focused-test{,-final}.log`.

## Four-scene local results

Frozen candidate was built from baseline 6d77ae4 plus
`work/local-graphics-20261114/tested-prototypes.patch`, using native x86 release
`--features vertex-data-textures`. Binary SHA256:
`1a127d9c4cd63bc261b7d1dd66c8c7365428d8347fb2901261b9f15c027921fa`.
The actual adapter was Radeon 760M / Mesa 25.3.6 / OpenGL ES 3.2, not the handheld.
**Later native comparison correction:** the installed runtime also enables
fixed-prop simplification, which the local runner did not reproduce. Gaspar's
local64-cell baseline had272,789 vertices versus172,751 in the native baseline,
both with164 batches. The local study is therefore not an exact production
geometry match, in addition to using a different GPU/audio-output path. Keep
native64/128 arms on the same installed simplification policy; do not disable
that optimization to imitate the local screen.

Each timed sample lasted 30 seconds after warmup, at 640×480 with Reduced detail,
Original textures, AA/shadows off, existing production opacity/geometry settings,
scripted camera motion and isolated settings/saves/cache. Audio simulation/mixing
was enabled, but no output device existed and output frames were dropped: this
is not audible-audio validation or equivalent handheld output timing.

| Scene | Baseline FPS | Opaque order | 32-unit cells | 128-unit cells |
|---|---:|---:|---:|---:|
| Veldin | 352.05 | 352.13 (+0.02%) | 342.39 (-2.74%) | 358.19 (+1.74%) |
| Novalis | 296.68 | 287.69 (-3.03%) | 287.07 (-3.24%) | 294.53 (-0.72%) |
| Gaspar | 273.07 | 277.80 (+1.73%) | 261.89 (-4.09%) | 285.60 (+4.59%) |
| Pokitaru | 304.87 | 306.52 (+0.54%) | 299.16 (-1.87%) | 312.19 (+2.40%) |

128-cell p95 frame times, baseline→candidate: Veldin 4.425→4.491ms,
Novalis 5.230→5.259ms, Gaspar 6.063→5.799ms, Pokitaru 5.071→5.038ms.
All measured game clocks remained approximately 60 Hz. These are single local
pairs: small differences are inconclusive and the GPU/CPU balance differs from
Mali. Do not convert these desktop FPS values into handheld predictions.

**Novalis128-cell timing caveat:** performance JSON and endpoint PNG completed,
but the outer runner exited 143 and lost the application log tail/exit status.
The owned processes subsequently exited. Retain that timing as provisional;
its separate matched-frame run completed normally. Do not label this timed
sample a fully validated clean run or rerun it merely to fill the receipt.

The fixed-prop batch counts (not total per-frame GPU draw calls) changed:

| Scene | 64-unit baseline | 32-unit | 128-unit |
|---|---:|---:|---:|
| Veldin |69|160|28|
| Novalis |60|140|25|
| Gaspar |164|306|83|
| Pokitaru |135|209|63|

Vertex counts were unchanged within each scene. Existing per-instance visible
index compaction remained active, so smaller cells added batches without adding
that culling capability. Keep the historical Kerwan 64-unit neighbor-pair rule
restricted to 64-unit cells when experimenting with larger batches.

## Images and rejected reduction probes

Root inspected one gameplay baseline on each planet and compared decoded RGB
pixels at matched checkpoints. Veldin uses frame 2400 (frame 600 was a cutscene
close-up); the other three use frame 600. The camera script is stored in each
`command.json`. Capture primary windows (`RC_CAPTURE_WINDOW=1`), not the aliased
intermediate image. No timed sample was repeated because of the Veldin framing
correction.

- Opaque ordering: pixel-identical at all four checkpoints.
- Larger cells: Veldin/Novalis identical; Gaspar 16 changed pixels and Pokitaru 138
  changed pixels out of 307,200. Full scenes remained intact. Gaspar differences
  occupy a distant strip; Pokitaru differences are mainly foliage. Maximum
  channel deltas 55 and 77 respectively; these are real differences, not claimed
  exact equivalence or whole-game visual qualification.
- Smaller cells: identical on the first three scenes; 15 changed pixels on
  Pokitaru. Rejected for slower local throughput, not missing geometry.
- Tiny filter: 0 omitted sprites over 2400 Veldin frames,57/600 Novalis,
  717/600 Gaspar,0/600 Pokitaru. Even the largest average is about 1.2 subpixel
  sprites/frame. Matched captures were unchanged. No additional timed arms were
  justified for the last three scenes after the low opportunity counts.
- Occlusion: 40 sampled Veldin views and 10 each on the other planets, with up to 32
  selected opaque terrain triangles per sample; zero removable prop groups or
  indices throughout. This prunes this bounded single-triangle method, not every
  possible occlusion algorithm. It was diagnostic only and never hid geometry.

## Evidence, reproduction and final cleanup

All local artifacts: `work/local-graphics-20261114/`; compact timing index:
`summary.json`; runner: `run_local.py`; complete tested code:
`tested-prototypes.patch`; rejected LOD source: `screen-lod-prototype.rs`.
The runner invokes only the local Podman container/private Weston display. Reuse
its corrected short runtime directory and container-relative executable path.
Example historical reproduction with the frozen candidate:
`python3 work/local-graphics-20261114/run_local.py --scene gaspar --variants baseline cell128 --kind both`.
For Veldin visual capture add `--capture-tick 2400`. Do not relaunch this completed
matrix automatically; the next useful step depends on user feedback/permission
to use the console again.

The release build passed in 3m 28s with two existing unrelated warnings. Both
pre-pruning focused batches passed 4/4. After pruning, opaque index selection was
simplified to copy ordered ranges directly, avoiding temporary fake selection
objects without changing index output. A final focused CPU regression run covers
that path and the retained baked-prop policy; its result is recorded below.
No release rebuild, broad suite, game-data verification, deployment or handheld
activity is required to close this local screening task.

Workflow-only Astra review and activity trace: `workflow-trace.md`. Adopted
sequential queues, baseline reuse, live logs and visual-checkpoint correction
without repeating valid timed samples. Initial harness-only failure was a
Wayland socket path exceeding 108 bytes; it occurred before game launch.

Final-pruned regression result: **21 passed, 0 failed** — world indices10/10,
baked prop tests11/11. Logs: `final-pruned-world-indices.log` and
`final-pruned-tie-render-baked.log` in the evidence directory. `git diff --check`
also passes. This local task is complete; no additional tests or console use
are queued.
