# Local performance comparison after upstream merge

User requested local performance regression tests and a summary of the merge's
benefits. No console access, deployment, code optimization or data provenance
verification is part of this task.

## Matched protocol

Baseline: `72a4ab9` (`pre-upstream-merge-2026-11-14`). Merged: `3a1f22b`.
Both native x86 release builds use `cargo build --release -p rc-engine --features
vertex-data-textures` in `rerac-dev`, sharing the existing Cargo target cache.
Each binary is frozen once with its own matching assets. No dev/release comparison.

Host evidence: `work/upstream-performance-20261114/`. The runner `benchmark.py`
reuses the existing private Weston/GLES helper. Four starting scenes: Veldin,
Novalis, Gaspar, Pokitaru. Two runs per arm per scene; order ABBA/BAAB alternates
between scenes. Each run warms up five seconds after pipeline readiness, then
measures30seconds on the normal clock using the same scripted camera pans.
Native640×480, reduced detail, fixed baked props, shrubs off, original textures,
AA/shadows off, audio mixing enabled. Explicit planetary policy and prop
simplification match between arms; opaque ordering remains off. No frame cap,
vsync or debt-recovery mode limits the throughput comparison. Existing LOD,
index-allocation and pose policies are identical; no fidelity setting differs.

Report mean FPS and p95 frame time, raw repeat ranges, fixed-step frequency,
actual Game::counter frequency and independent completed-present diagnostics.
Do not infer a Mali-G31 speedup/slowdown from AMD desktop results. The existing
local adapter is AMD Radeon760M, genuine GLES3.2/Mesa25.3.6. Audio output is
unavailable locally; mixing cost is included, speaker quality/output is not.
Four startup routes do not cover vendors, later owned equipment or all scenes.

Root owns orchestration/interpretation, Luna executes builds/benchmarks, Astra
advises on code-level risks/benefits. No repeated regression suite is needed.

## What upstream adds

The useful additions are primarily correctness and progression improvements:

- Quartu Codebot door no longer softlocks; Gemlik has a ship on return after
  the escape; Oltanis death cleanup removes stale draw callbacks that crashed.
- Batalia turret is reusable after winning; Oltanis PDA course lift returns;
  accidental cheat activation and several weapon/mission interactions are fixed.
- Wrench aim/lunge, Swingshot release, Morph-o-Ray while moving, grind-rail aim,
  Bomb Glove target visibility/lead/reach, and moving-platform throws improve.
- Scene/movie handovers, vendor/music pause, camera-cut audio clicks, credits
  and Clank music, and death-reload sound cleanup receive fixes.
- Controller compatibility, language persistence, HUD/effect visibility and
  equipment attachment/lighting improve. R&C2 is early groundwork, not a second
  complete playable game.

These are actual additions in the upstream commit range, not a claim that all
191 commits are player fixes or every release-note bullet was absent locally.
Our earlier first-start, save/timezone and lifecycle work was already present.

## Performance risks to interpret

Upstream changes world alpha coverage to keep screen tints off actors/effects.
That enables alpha blending even for RGB-opaque world draws and runs a full-screen
tint/copy pass every frame. This is a plausible GPU cost, not a measured causal
attribution. Prop records also grow from4to8words; fixed baked props freeze wind
and retain the compact uniform shader path. Richer attachments, texture scroll
and restored effects can add intended work. New unpaced-display correction must
not be mistaken for a throughput regression; these tests explicitly uncap FPS.

## Results

Complete:16 accepted runs, two per arm per scene. All accepted runs exited0,
produced640×480 captures and selected actual GLES3.2/backendGl. Root inspected
one capture per arm per scene (eight total); no conspicuous corruption observed.
No engine code or device installation changed during this comparison.

| Planet | Baseline FPS | Merged FPS | FPS change | Pooled p95 ms, baseline → merged |
|---|---:|---:|---:|---|
| Veldin | 359.97 | 340.46 | −5.42% | 4.359 → 4.663 |
| Novalis | 289.86 | 275.75 | −4.87% | 5.354 → 5.641 |
| Gaspar | 275.61 | 256.44 | −6.96% | 5.970 → 6.447 |
| Pokitaru | 308.39 | 290.35 | −5.85% | 5.110 → 5.357 |

FPS is total frames divided by total measured seconds across the two runs;
p95 uses the combined raw interval samples. No hitches were filtered out.
The merged FPS ranges are below the baseline ranges in every scene. Tail frame
times worsen4.8–8.0%; the local average frame cost rises approximately0.16–0.27ms.
This is consistent sampled desktop throughput regression, not a confidence
bound for the whole game or a forecast of the handheld's percentage slowdown.

Fixed-step clocks stay approximately60Hz in both builds. Actual Game::counter
is59.50–59.53Hz on Veldin and approximately60Hz elsewhere, effectively unchanged
between arms. Thus lower simulation speed does not explain the FPS comparison.
Uncapped settings also avoid confusing upstream's pacing correction with a
throughput limit. Independent completed-present logs are preserved per run.

### Raw repeats

| Planet | Baseline FPS repeats | Merged FPS repeats | Baseline p95 ms repeats | Merged p95 ms repeats |
|---|---|---|---|---|
| Veldin | 362.233 / 357.700 | 341.083 / 339.840 | 4.375 / 4.344 | 4.619 / 4.714 |
| Novalis | 290.164 / 289.548 | 277.085 / 274.416 | 5.298 / 5.411 | 5.625 / 5.657 |
| Gaspar | 276.587 / 274.624 | 256.413 / 256.457 | 5.944 / 6.013 | 6.441 / 6.455 |
| Pokitaru | 310.588 / 306.201 | 290.454 / 290.250 | 5.109 / 5.113 | 5.408 / 5.294 |

Binary SHA256s:
- baseline: `9135553962efff010c778a056aba348d7941e0b9ffecf6543d1ff8a149bd213c`
- merged: `fd059c3404891dfad61e85b85d427ca9941e3bc7f9a4e90295731ab7c3550bd4`

Build commands, outcomes and asset identities are in each arm's directory;
`results.json` preserves accepted run identities and raw frame intervals;
`summary.json` provides aggregated rates/tails and completed-present ranges.
The renderer profile hash is identical in both arms. Shader assets differ as
expected from upstream changes and are paired with their respective binaries.

### Interrupted attempt

The initial orchestrator disappeared on its12th run. Gaspar baseline attempt
`runs/gaspar-baseline-perf-20261114T231605Z` retained a timing report/image but
lost subprocess exit status and the buffered final simulation log. It is
explicitly excluded from the table (`incomplete.json`). The same Weston SIGTERM
and finalizing-layer teardown warning appeared in successful runs, so that text
alone was not classified as a renderer regression. Its complete timing report
was277.925FPS; including it would not reverse the observed direction.

A resume key of `(scene, position)` kept all11 completed runs. Only the missing
Gaspar baseline and four not-yet-run Pokitaru entries ran afterward. There are
17 attempts,16 accepted measurements; no successful measurement was replayed.
The replacement Gaspar baseline is `gaspar-baseline-perf-20261114T231959Z`.

### Interpretation and next work

The merge adds substantial correctness/progression fixes at a measurable local
cost. World-alpha blending and the always-running tint/copy pass are leading
hypotheses, not an established causal attribution. If optimization is requested,
profile CPU and GPU work separately on a matched scene, then isolate the largest
changed cost while preserving the intended tint behavior. Do not revert all
upstream gameplay fixes merely to remove this rendering cost. Native performance
qualification remains separate and requires authorization to use the console.

### Workflow review

Astra's workflow-only review recommends defining resumable run slots from the
start, persisting terminal status independently of the tool session, and
reconciling artifacts before replaying an interrupted run. Baseline/merged builds
took3m56s and3m57s (7m53s total); worktree source/vendored identities limited cache
reuse despite shared target storage. Do not change layouts mid-run chasing that
cache cost. Root image/source review overlapped Luna's serial benchmarks. No
preparation gap is presented as measured thinking or idle time.

