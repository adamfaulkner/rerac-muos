# Handheld upstream-merge performance comparison

User authorized the handheld comparison after the local four-planet release
benchmark showed a 4.9–7.0% slowdown. This task measures impact, without changing
the installed Ports release or implementing optimizations.

## Protocol

Compare pre-merge72a4ab9 and merged3a1f22b with matched ARM PGO/ThinLTO build
settings and each executable’s matching assets. Reuse the installed shared
runtime and data; no data verification. Native640×480, audio enabled, Reduced
quality, existing planetary prop/simplification policies, terrain LOD0 for
Veldin/Novalis and LOD1 for Gaspar/Pokitaru. World spatial batching on, opaque
prop split auto, experimental opaque group ordering off. Retain the same native
recovery/audio policy in both arms, with frame cap disabled.

Use existing normal-clock30-second camera routes. One paired run per planet,
alternating arm order; repeat only if ambiguity affects the conclusion. Measure
FPS, mean/p95 frame intervals, fixed-step frequency, separately logged actual
Game::counter frequency and completed presents. Inspect all eight captures.
This is four sampled routes, not whole-planet minima or a full-game regression
qualification. Desktop percentages do not predict Mali percentages. World-alpha
blending/full-screen tint remain hypotheses rather than isolated causes.

## Workflow and retention

Root owns helper changes/interpretation, Luna builds/runs tests, Astra advises
on interpretation. Separate Astra workflow review is due after30active minutes.
Reuse the existing queue/collection/cleanup helpers; wrapper:
`work/handheld/native-pipeline-experiments/queue_upstream.py CANDIDATE LEVEL ARM`.
ARM is baseline or merged; levels0,1,9,11. Optional final repeat argument0or1.
Exact names end`both-upstream20261114-ARM-rREPEAT`; the guarded cleanup allowlist
includes only these bounded slots. Collect each completed run before exact
cleanup. Preserve terminal artifacts and do not replay successful runs after
transport interruptions.

Use SD2 only after the existing mount/idle guards. Protect installed release124a0,
saves/settings and shared runtime/data. Limit device game candidates to three;
use delta transfer and remove obsolete backed-up lab candidates as needed.

## Preparation record

Pinned SSH succeeded at192.0.2.6; native frontend idle, SD2mmcblk1p1 rw,
no owned game/loop. Initial free space21,014,839,296bytes. Small installation
record confirms installed124a0 and runtime5badaa. The initial six-directory
release listing contained four games and two runtimes (not five games).
Guarded retention removed unselected games1c519/51eb/8b0 only; receipt
`work/handheld/20261114T235750Z-guarded-retention-7603c748797a/cleanup-receipt.json`.
Installed124a0, both existing runtimes, shared data and user content are preserved.

Baseline uses a detached72a4ab9 worktree under
`work/handheld/upstream-performance-20261114/baseline-src`, relative Git links,
and a work symlink to existing evidence. Initial helper attempts stopped before
compilation: the PGO path resolved outside the worktree, then Cargo output pointed
to a read-only source mount. An identical profile copy inside baseline target
and explicit writable `/home/dev/target-handheld` resolved these setup failures.
Both arms use the same copied PGO path to share the new cache identity. Actual
baseline compilation started23:55:21UTC, run20261114T235521Z-build-a85ef12a5a8e.
No failed setup attempt ran the device. No dataset provenance checks occurred.

Workflow-only Astra review recommended freezing this environment, supplying
exact commands and milestone handoffs, and stopping further historical searches.
Approximately16minutes elapsed before actual compilation; this includes reading,
coordination and failed setup, not a measurement of thinking/idle time. Avoid
another cache-path change; overlap deployment/device execution with the second
host build. No additional validation suite or harness expansion is needed.

Run order: Gaspar baseline→merged, Novalis merged→baseline, Pokitaru
baseline→merged, Veldin merged→baseline. All eight planned samples completed; results below.


## Results

One30-second normal-clock sample per arm per planet, with audio enabled and
640×480 primary-window captures. All eight controller results pass with exit0,
no forced termination and clean runtime/memory teardown. All eight exact device
run directories were removed after collection (cleanup-status exit0). Root
visually reviewed every capture: expected scenes/actors intact, no conspicuous
corruption. Different normal-clock animation states are expected; this is not
pixel-equality validation or complete visual correctness coverage.

| Planet | Baseline FPS | Merged FPS | Change | Mean ms before→after | p95 ms before→after | Actual game Hz before→after | Fixed Hz before→after |
|---|---:|---:|---:|---|---|---|---|
| Veldin | 32.154 | 23.314 | -27.49% | 31.101→42.893 | 47.212→62.615 | 58.443→57.551 | 59.543→59.217 |
| Novalis | 28.415 | 22.474 | -20.91% | 35.193→44.495 | 47.468→63.270 | 59.961→57.934 | 59.994→59.998 |
| Gaspar | 26.830 | 22.589 | -15.81% | 37.272→44.270 | 47.119→55.180 | 60.026→59.503 | 60.026→60.003 |
| Pokitaru | 30.445 | 23.769 | -21.93% | 32.846→42.072 | 43.070→55.023 | 59.625→59.222 | 59.658→59.622 |

This establishes a substantial regression in all four sampled handheld routes,
larger than the4.9–7.0%desktop loss. Mean frame cost rises approximately7–12ms;
p95 worsens17–33%. Actual game counter frequency falls0.4–2.0Hz, despite fixed
updates remaining closer to60Hz. Game::counter excludes world pauses; describe
these as measured route rates rather than attributing every missing tick to one
cause. Reduced simulation work cannot explain away the much larger render loss.
Successful-present diagnostics independently agree with the throughput direction.

These are single paired samples, not confidence bounds, all-area minima or a
full-game qualification. No confirmation repeats are needed to establish the
large losses for this evaluation. Frame tails retain all measured stalls.
Audio was enabled on device; logs were reviewed, but this task did not include
a new human speaker-quality assessment. No engine changes or full suite rerun.

The always-running full-screen tint/copy pass and broader world alpha blending
remain leading rendering-cost hypotheses, particularly for Mali bandwidth;
this comparison does not isolate causation. Correctness/progression fixes from
upstream remain valuable. Next optimization work can isolate those costs while
preserving intended visual behavior; no such experiment was performed here.
Do not promote this merge as a performance-neutral playable update.

## Frozen builds and transfers

Baseline build20261114T235521Z-build-a85ef12a5a8e, source72a4ab9:
`c36ae05b2815f2e818d482581a6f2c84d050bdcbf7304c384eb3ae3b39344c67`.
Merged build20261115T000541Z-build-1adadbd89f5b, source3a1f22b:
`e7eebe5bc1fef8256dcf5df5bf3a8f4800a6c8fd736b7d5be49143f1fab859d0`.
Build child durations573.775s and522.500s (18m16s summed), not CPU time and not
additive task duration because baseline device work overlapped merged compilation.
Both use vertex-data-textures, Cortex-A53, release opt3/ThinLTO/codegen-units1,
and the same existing PGO data. Each frozen executable uses matching assets.

Delta deployments20261115T000613Z-deploy-665587f5f550 and
20261115T001536Z-deploy-a0b571322f91 reused shared runtime/data. Baseline patched
from installed124a0; merged patched from baseline. Delta reconstruction still
writes one immutable executable per candidate to SD2; this is reduced transfer,
not a claim of zero flash writes. Each candidate is reused for all four planets.

Exact host run evidence resides in`work/handheld/native-pipeline-experiments/`
under names`native-pipeline-20261111-levelXX-reduced-lodY-both-upstream20261114-ARM-r0`.
Levels00/01 use lod0,09/11 use lod1; ARMbaseline/merged. Each contains
performance.json, complete game log, frame.png, controller/namespace/manifest
records and exact cleanup receipts. No accepted benchmark was repeated. A
redundant Pokitaru baseline queue attempt stopped at the existing host directory
before remote action; existing completed artifacts were retained.

Second workflow-only review kept the remaining four runs in scope, recommended
combined queue/collect/cleanup orchestration and one consolidated final record,
and rejected extra confirmation suites. Root image review ran alongside Luna's
serial device tests. Inter-run overhead was not measured as model/thinking time.


## Final device state

Bounded final status20261115T003515Z-device-status-c4e62edc4945 passed: idle
native menu, SD2rw,21,014,183,936bytes available, no owned process/loop. Installed
Ports still selects124a0 (executable668c23c5…), user saves/settings unchanged.
Three game candidates remain: installed124a0 and the two frozen test candidates
below; existing runtimes5badaa/b77655 remain. All eight benchmark paths are absent.
Guarded receipt20261115T003659Z-guarded-retention-11287197a094 removed the two
exact temporary deployment metadata runs. Tmpfs delta staging was already removed
by each deployment. Transfer archives were4,614,416bytes baseline and18,649,160bytes
merged; no runtime image or dataset was retransferred. Task complete; no further
benchmark/deployment is running. Source/documentation is uncommitted; no commit
was requested during this evaluation.

baseline: `/mnt/sdcard/rerac/lab/releases/sha256-7a295f6fce96c7d6f389cdf1a4aec1529aebeb4ad588474c7c392ee3e2ecb9c8/rerac.aarch64`

merged: `/mnt/sdcard/rerac/lab/releases/sha256-e1de2d5103478589ab4d2e651a6e460e05f15c40fb78bf8b8845ed4f96d95570/rerac.aarch64`
