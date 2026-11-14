# Handheld larger prop-cell comparison

The user authorized console testing after the local-only screen. Test the
leading retained idea, larger fixed-prop spatial batches, without changing the
installed Ports selection. Source remains the locally tested implementation;
no new renderer code or local regression rerun is needed for this screen.

## Protocol

One ARM PGO/ThinLTO candidate; compare `RC_PROP_CELL_SIZE=64` and `128` on
Gaspar9, Novalis1, Pokitaru11 and Veldin0. Alternate arm order by planet. Native
640×480, audio on, Reduced detail, original textures, existing terrain LOD0 on
Veldin/Novalis and LOD1 on Gaspar/Pokitaru. Explicit world spatial batching on,
opaque prop split auto, opaque group ordering off. Existing scripted camera
route and normal30-second measurement window, with game ticks and frame tails.
Use primary-window captures. Same runtime, dataset and settings in each pair.

Root owns helper/code/interpretation; Luna builds and executes; Astra advises.
No full suite or data verification. Reuse runtime and delta deployment. SD2 only,
active candidate plus at most two backups. Preserve installed51eb7 and recent
8b0; exact-retain helper may remove older d5420 before new candidate publication.
Every disposable run is collected and exact-cleaned before the next run.

## Reproduction

`work/handheld/native-pipeline-experiments/queue_cells.py CANDIDATE_JSON LEVEL CELL [REPEAT]`
wraps the established native queue helper. Repeat defaults0; one optional repeat
is reserved for a result whose uncertainty affects the decision. Existing
`collect_run.py NAME` / `cleanup_run.py NAME` retrieve six artifacts and remove
only the owned run. Names:
`native-pipeline-20261111-levelXX-reduced-lodY-both-cells20261114-CELL-rR`.
Both host and device cleanup allowlists accept this bounded set.

## Interpretation

Report each planet separately: mean FPS, p95, game Hz, captures and runtime
outcome. Do not average away regressions. Fewer batches may reduce submission
cost but larger meshes can increase index traffic or change U16 eligibility.
Moving-camera workload is important because visibility changes drive uploads.
The local larger-cell captures differed by16 pixels on Gaspar and138 on Pokitaru;
inspect native scenes for missing structures or conspicuous foliage changes,
not merely file sizes or a pixel percentage. Local desktop gains are not a
prediction of Mali performance. Small single-pair differences remain uncertain.

Status: complete; rejected. No candidate was promoted to Ports.

Preparation: pinned SSH succeeded at192.0.2.6; native launcher idle,
no owned game/loop, SD2 `/dev/mmcblk1p1` rw. ARM build:
`work/handheld/20261114T162424Z-build-bced7353c5e4`.
The first helper invocation stopped before compilation because image-ID metadata
was not supplied; the retry uses the actual container image ID. No game-data
verification was involved. Existing local21-test result is reused.

ARM build passed. Executable SHA256:
`08948791791eb81a9ecdb89b3bedd14344eb1e6aae58ec9a95472fd2998ab440`.
Guarded retention removed only old d5420 game release; receipt:
`work/handheld/20261114T163106Z-guarded-retention-c23c87a75236/cleanup-receipt.json`.
Small installation-record read confirmed Ports still selects51eb7. This read
occurred after the deletion; future retention selection should read current
installed references before issuing the deletion (the existing guard checks
idle/mounts, not installation references). No installed dependency was removed.

Delta deployment passed: `work/handheld/20261114T163200Z-deploy-71965b813634`.
Archive11,690,410bytes from installed51eb7; runtime reused. Test release:
`5930fc97a7764d2b60ef092f1ac27b76a5baf743558c6913f83d0df761aab6ca`.
Candidate selector: `work/handheld/native-pipeline-experiments/cell-size-candidate-20261114.json`.
Retained game versions: test5930fc, installed51eb7, backup8b0.

First Gaspar64 native control:28.654FPS,p95 44.806ms,60.007gameHz; lifecycle
passed unforced with clean runtime/memory. Root reviewed correct Gaspar capture.
Native runtime retains existing prop simplification, unlike the local runner:
164 batches/172,751 vertices native versus164/272,789 local. Both native arms
inherit the same installed policy. Treat the local geometry match claim as
corrected; no native test needs restarting for this cross-platform difference.

## Mid-run workflow review

Measured ARM build child duration321.896seconds (not CPU or model-thinking
time). Approximate activity:16:19–16:24 preparation;16:24–16:30 build;
16:31 backup retention;16:32 delta deployment;16:33 onward native paired runs.
Two Novalis collector invocations exited143 before artifacts reached
the host. Retrying collection against the same owned run recovered all six
artifacts; no benchmark was replayed. Later collection waits45seconds while the
game is already loading/running, then writes directly to host logs. The cause
of the143 interruptions is unknown; SSH/tee/session duration is not established.

Workflow-only Astra review: reuse the exact successful build command including
image metadata; derive protected releases from current installation references
before deletion; separate collector failure from game outcome; finish the frozen
queue without further orchestration changes. Report launch/load versus30-second
sample versus collection/cleanup durations when available, without claiming
approximate elapsed gaps measure thinking or inactivity.

## Final result: reject larger cells

All eight runs completed cleanly, unforced, at 640×480 with audio enabled.
One moving-camera sample per arm per planet; no benchmark was repeated.

| Planet | 64-cell FPS | 128-cell FPS | Change | p95 ms, 64 → 128 | Game Hz, 64 → 128 | Prop draws, 64 → 128 |
|---|---:|---:|---:|---|---|---|
| Gaspar | 28.654 | 27.888 | −2.67% | 44.806 → 47.139 | 60.007 → 60.008 | 164 → 83 |
| Novalis | 28.648 | 26.461 | −7.63% | 48.660 → 52.747 | 60.028 → 60.021 | 60 → 25 |
| Pokitaru | 31.095 | 30.196 | −2.89% | 41.125 → 42.333 | 59.625 → 59.658 | 135 → 63 |
| Veldin | 32.683 | 32.400 | −0.87% | 47.215 → 51.330 | 59.635 → 59.499 | 69 → 28 |

Vertices stayed unchanged within each pair: Gaspar 172,751; Novalis 204,992;
Pokitaru 290,337; Veldin 199,211. Both Pokitaru arms retained their approximately
262 ms maximum hitch. Root inspected all eight captures; no conspicuous missing
geometry was observed. This is sampled coverage, not an all-area correctness proof.

Fewer submissions did not improve native performance: every mean regressed and
every p95 worsened. Larger upload ranges or index-width changes are plausible
costs, not measured causes. The simplifier still operates within instance/LOD
and material boundaries; changing cell size does not combine simplifier inputs.
Small single-pair deltas remain uncertain, but there is no adoption case here.
Removed the runtime cell-size experiment and restored fixed 64-unit cells;
the independent opaque-order experiment remains disabled and unproven.

## Final cleanup and evidence

All eight exact run directories were collected and removed. Reports, captures,
controller results and cleanup receipts remain under
`work/handheld/native-pipeline-experiments/` using the names above. No data
verification, full suite or extra ARM build was performed.

Deployment metadata cleanup receipt:
`work/handheld/20261114T165229Z-guarded-retention-62239b455ba9/cleanup-receipt.json`.
Rejected test release cleanup receipt:
`work/handheld/20261114T165321Z-guarded-retention-097b9f852405/cleanup-receipt.json`.
The latter read current installation references before removing release5930;
the deployment metadata path was already absent. Installed51eb7, backup8b0,
shared runtime/dataset and all user saves/settings were preserved. Delta tmpfs
staging was also removed. The guarded cleanup observed the idle muOS frontend.

After removing the rejected switch, the focused container command
`cargo xtask test-quick rc-engine --vertex-data-textures --filter tie_render::baked::tests::`
passed 11/11 tests (225 filtered). Only existing deprecated `Atomic::fetch_update`
and unused `VendorRt::layout` warnings remained. Log:
`work/local-graphics-20261114/final-pruned-cell64-tie-render.log`.
