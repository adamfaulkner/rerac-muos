# HUD graphics optimization results — 2026-11-15 UTC

## Decision

Research and local/native experiments are complete. Retain the combined HUD
candidate for future playable enablement. It improves sampled mean FPS on three
planets; Gaspar is essentially flat. Pokitaru has a small p95 tradeoff. This is
not a locked 30 FPS result or a full-game performance guarantee.

Both runtime switches remain **off by default**. Ports still selects the tested
37e7 playable release. The experimental b5741 release is retained on SD2, but was
not promoted. Saves, settings, launcher and runtime are unchanged by this research.
The handheld is back at the muOS menu with no owned lab processes or loops.

## Native results

Same frozen ARM executable for each control/combined pair, native 640×480,
audio enabled, reduced graphics, no shrubs, existing production world settings.
Each sample measures 30 seconds of normal game time after pipeline readiness
and a five-second warmup. These are individual samples, not confidence intervals.
Novalis uses the ready-made MOVES sequence shifted 600 ticks in the full world;
the other three planets use the established alternating camera-pan route.
Terrain LOD0 for Veldin/Novalis, LOD1 for Gaspar/Pokitaru, identical within each pair.
Gaspar order was combined/control; other pairs were control/combined.

| Planet | Control FPS | Combined FPS | Change | p95 frame ms, control → combined |
|---|---:|---:|---:|---:|
| Veldin | 32.21 | 35.45 | +10.08% | 49.71 → 42.82 |
| Novalis | 29.21 | 30.82 | +5.50% | 46.52 → 43.91 |
| Gaspar | 26.19 | 26.42 | +0.85% | 49.04 → 47.92 |
| Pokitaru | 29.31 | 30.47 | +3.94% | 43.35 → 44.88 |

Gaspar's +0.85% mean change is inconclusive and remains below 30 FPS. Pokitaru's
p95 worsens 1.53 ms (3.52%) despite better mean throughput. Veldin and Novalis
show clearer improvements. Actual game-counter rates were preserved:

Veldin 58.484 → 58.641 Hz; Novalis 59.990 → 60.002 Hz; Gaspar 59.987 → 59.994 Hz; Pokitaru 59.589 → 59.637 Hz.

These are actual Game::counter rates, not the fixed-schedule rate. Veldin's
fixed counts were 1790/1792 versus game counts 1756/1760; world-pause ticks are
excluded from Game::counter. Do not describe all four samples as locked 60 Hz.

Novalis isolated arms, same new binary:

| Arm | FPS | p95 ms |
|---|---:|---:|
| Control | 29.212 | 46.517 |
| Skip empty static layer | 30.216 | 42.972 |
| Early black rejection | 29.897 | 44.273 |
| Combined | 30.817 | 43.908 |
| Installed 37e7 reference, same session | 29.550 | 46.184 |

Combined improves 4.29% over the current-session installed reference, with p95
improving 4.93%. Static alone had Novalis's lowest p95. Do not add individual
percentage gains, or substitute the historical 31.05 FPS sample for today's
matched reference. All eleven native captures were inspected and looked intact;
all controllers exited cleanly and each owned run was collected and removed.

## Implementation and local pruning

- `RC_HUD_SKIP_EMPTY_STATIC=1`: hide only the static-effect composite child when
  all three current-frame primitive lists are empty. Offscreen clearing/retention
  remains active; restore visibility before propagation when effects reappear.
- `RC_HUD_EARLY_BLACK=1`: reject nonpositive RGB before expensive color conversion
  only with nonpositive coverage. Preserve colored additive pixels and existing
  covered/overflow-alpha behavior. No resolution or image-detail reduction.
- Actor hidden-record deferral was implemented, tested locally, then removed
  from runtime source: it skipped small post-cull bookkeeping without demonstrated
  benefit. The frozen local artifact preserves the experiment for reference.
- A speculative GL binding/state cache was pruned without implementation. Local
  command attribution found only about 0.072 ms/frame in all binding categories
  combined; synchronization cost was larger but not proven safely redundant.
  This desktop attribution does not establish Mali's category shares.

Local release build passed in 2m17s; four focused HUD tests passed. Sixteen
four-planet gameplay captures and six Novalis pause-open/return captures passed.
Every candidate matched its corresponding control pixel-for-pixel (0 of 307,200
RGB pixels changed). Root inspected the four scenes and visible menu static/noise
and return transitions. Actual audio mixing was enabled locally; speaker output
quality was not assessed on the desktop.

Local Novalis FPS: controls 275.446/276.992, static 275.731, black 272.964,
actor 275.702; actual simulation approximately 60 Hz. No clear local speedup.
Black was 1.18% below the control mean and below both controls, though p95 was
within their bracket. It survived only as an equivalent-output, platform-dependent
fragment-cost probe; native results subsequently supported its inclusion.

## Artifacts and reproduction

Local evidence and helpers: `work/novalis-optimizations-20261115/`.
`source.patch` and `candidate/` preserve initial local candidate 72fdb0d4,
including the subsequently pruned actor experiment. The diagnostic, frames, perf
and menus result indices preserve completed slots; do not replay them.
`native-results.json` contains raw summarized metrics, actual ticks, candidate
identity and cleanup status for all eleven native runs.

Final ARM artifact (actor removed):
`work/handheld/20261115T051443Z-build-cd17b70d08e0/candidate`.
Executable SHA256:
`513e6f434a17863c250236862fd0a3daf56fc8ed8378cf91acf28c2b174a231a`.
Size 86,231,872 bytes; Cortex-A53, vertex-data-textures, ThinLTO and existing
combined PGO profile. Build passed in 340.446 seconds. Exact successful outer
command/environment is in `workbuild-command.json`: existing local
rerac-handheld-device container with /runtime and its actual Podman image ID.
Earlier setup-only failures (wrong container, then missing provenance variable)
performed no compilation/deployment; do not repeat those incomplete commands.
PGO emitted 40,871 missing-function warnings, all with zero discarded counts;
no positive-count hash mismatches were found. Coverage is partial, not universal.

`queue_native.py` selects level/arm/repeat; `run_native.py` executes chosen slots
with queue/collect/exact-cleanup and resumes existing results without replay.
`run_native_stage2.py` ran combined then the installed reference using a scoped
selector override. Native run evidence is under
`work/handheld/native-pipeline-experiments/`, prefix
`native-pipeline-20261111-levelNN-reduced-lodN-both-hudfollow20261115-`.
Novalis control-r1 is the installed reference; control-r0 is the new binary.

## Device storage and final state

User made the console available before native work. Guarded retention
`20261115T060807Z-guarded-retention-320d052c3cef` removed only obsolete tint889.
Deployment `20261115T060834Z-deploy-22e9522639f1` delta-copied 8,788,023 bytes
from installed37e7 and reused runtime/data; no full binary/runtime transfer,
rebuild, game-data audit, or repeated broad test suite was performed.
New lab release:
`b5741dbc5a10f2bb9ae3c9179b623069b480a0e973239af8c12ca0ef8d14d412`.

All eleven benchmark directories were exact-cleaned after collection. Final
receipt `work/handheld/20261115T063350Z-guarded-retention-b2822a574259/cleanup-receipt.json`
removed only deployment metadata and confirmed writable SD2, idle muxfrontend,
no owned workers and no owned loops. Retained game releases are installed37e7,
backup124a0 and experimentalb5741: three total. User data is untouched.

No further experiment is pending. Future playable enablement should use the
existing renderer policy mechanism and preserve immutable releases; the current
profile parser does not yet expose the two new switches. Do not mutate the frozen
b5741 assets in place. Shipping/default changes were not part of this measurement
phase. Gaspar remains a performance target; Pokitaru's p95 tradeoff remains visible.

Workflow-only Astra reviews recommended exact persisted build invocations,
resumable queues across priority changes, separate installation from experiments,
and native batches driven by outstanding decisions. The installed-reference run
answered a specific production comparison; no extra verification matrix followed.
