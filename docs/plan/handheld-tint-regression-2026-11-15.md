# Isolating the upstream tint regression

User requested identifying and disabling the cause of the16–27%handheld FPS
regression after merging72a4ab9→3a1f22b. Preserve upstream gameplay fixes and the
installed playable124a0 during experiments. This is targeted performance work,
not another full suite/data verification cycle.

## Hypothesis and implementation

The upstream world-only screen tint change adds destination-alpha coverage to
all world draws, including otherwise RGB-opaque terrain/props, then always runs
a full-screen tint/copy pass even when no tint exists. The pass normalizes alpha
for presentation. It also flips the render target via post_process_write, which
can defeat native-frame-alias copy skipping; its cost includes that topology,
not just shader arithmetic. These are hypotheses until the three-mode comparison.

One binary supports startup-only`RC_WORLD_TINT_MODE`:

| Mode | World coverage blending | Tint pass |
|---|---|---|
| coverage | Enabled, upstream behavior | Every frame |
| copy | Disabled | Every frame |
| legacy (default) | Disabled | Only with actual tints |

Coverage→copy isolates world blending while retaining the pass topology.
Copy→legacy isolates idle-pass/topology work. Do not test mask-on/pass-off:
direct presentation, fallback sprites and menu snapshots consume frame alpha.

Default legacy restores pre-merge tint coverage: alarms/flashes can tint actors
and effects as well as the world. It preserves actual callbacks, tint ordering,
GS integer blending and HUD ordering. No geometry/audio/gameplay feature is
removed. count.y carries the coverage choice into the same shader; count.x
still holds the bounded tint count. Mode is cached at startup so specialized
pipelines and uniforms cannot disagree after an environment change.

## Targeted validation and device queue

Root codes/interprets; Astra reviews program ideas; Luna builds/runs tests;
separate Astra reviews workflow only every30active minutes. Focused container
commands`cargo xtask test-quick rc-engine --vertex-data-textures --filter screen_tint::tests::`
and`--filter gs_state::tests::` passed2and3tests respectively. They cover absent
idle passes, active tint preservation/four-entry limit and alpha-only pipeline
changes while retaining original RGB blending. No full suite repeated.

Reuse the exact successful merged ARM PGO/ThinLTO settings, writable shared
/home/dev/target-handheld cache and existing copied profile path; one new build.
Prune only host-backed premerge lab7a295, preserve installed124a0 and merged e1de,
then delta-deploy new candidate from merged. Shared runtime/data reused, SD2 only,
no game-data checks. Keep at most3game versions; collect/exact-clean every run.

Native protocol matches prior640×480/audio-on/Reduced30-second camera routes.
Gaspar9:coverage,copy,legacy, all in one frozen executable. Then default mode
(no environment override) on Novalis1,Pokitaru11,Veldin0. This is six samples,
four planets, no redundant old-release/control build. Short final Novalis
forced tint check uses`400000ff:44` (half-strength red), same executable and a
2-second measurement/capture after warmup, solely for shader correctness.

Queue wrapper:`work/handheld/native-pipeline-experiments/queue_tint.py CANDIDATE LEVEL MODE`.
Names end`both-tint20261115-MODE-r0`; bounded cleanup allowlist extended.
Repeated artifacts must be reconciled before queueing; never replay completed slots.
Root reviews all captures and actual game ticks separately from fixed-step ticks.

## Build and retention

Focused tests passed2+3. Build20261115T010432Z-build-22edfbdea8f3 passed in
337.889seconds using the unchanged merged-build cache/profile configuration.
Executable`a8da1745345f2451201c9fe11a0fb23f97f00a77e2812fc033ee955342089a21`.
Deployed release8896917ad2f58d36be16806c893e0b3cc7a032b56fe70684b069616f7f34d69c;
archive7,989,890bytes, reconstructed from merged control with shared runtime/data.
Candidate selector:`work/handheld/upstream-gpu-regression-20261115/tint-candidate.json`.
Guarded cleanup20261115T010455Z-guarded-retention-721bdf42bb5c removed only old
premerge7a295. Installed124a0 and merged e1de remain protected,3games total.

Initial Gaspar control coverage23.526FPS,p9551.628ms,actual59.647Hz; copy-only
25.277FPS,p9551.183ms,actual60.013Hz. Removing world coverage improves mean
throughput7.4%in this same-binary comparison, while keeping the full-screen pass.
Both captures visually intact, both controllers/cleanup pass. Remaining modes
and planet validation are in progress; no final attribution yet.

## Workflow review

Astra workflow-only review advised retaining the one build, separating the short
forced-tint correctness sample from performance data, and stopping after the
planned queue. Root batched the remaining five authorized slots in
`work/handheld/upstream-gpu-regression-20261115/run_remaining.py`: sequential
queue/collect/controller check/exact cleanup, per-run output, and resume of
existing queued/completed artifacts without replay. This adds no tests or scope.



## Residual regression: HUD overflow composition

Gaspar legacy reached25.397FPS/p9550.940ms/actual59.693Hz. Coverage→copy gains
7.4%FPS; copy→legacy gains only0.47%, not a convincing idle-copy win in this
single pair. Do not claim the empty tint pass explains all regression.
Novalis tint-only default26.436FPS vs premerge28.415; Pokitaru26.198 vs30.445.
Thus the initial change is partial recovery and further causal work is justified.

Astra identified two unconditional full-frame HudCompositeOver nodes introduced
upstream. Original HUD filtering performs four texture loads per node before
rejecting alpha≤1, so eight additional logical layer samples per output pixel,
even without a reticle. The float HUD target itself predates the merge. Retained
HUD caching gates offscreen redraws, not these output composites.

Second minimal switch`RC_HUD_EXACT_ALPHA=1` retains the exact two-pass overflow
blend. Default disables both nodes and removes the main composite's alpha>1
discard, restoring the prior opaque color approximation for those reticle pixels.
It preserves premultiplied ordinary HUD and additive vehicle HUD fixes. The
tradeoff is loss of glassy/background subtraction for special high-alpha reticles,
not loss of reticle visibility. Startup-cached flag selects nodes and shader define
consistently; RGB normalizes by original alpha before clamping output alpha.

Four existing hud_render focused tests passed; no repetition of earlier five tests.
Second ARM build20261115T012347Z-build-28c1d625fbad uses identical cache/settings,
overlapping the tail of the first device batch. One further candidate needed.
After first batch, exact-clean merged e1de (host-backed), preserve installed124a0
and tint-only889 as delta/control. Keep3games max.

Second queue`queue_hud.py` / batch`run_hud.py`: Gaspar exact→default isolates HUD
cost with tint fixed to legacy; defaultsNovalis/Pokitaru/Veldin give four planets.
Last2-second Novalis correctness capture holdsL1 thenL1+R2 with wrench to show
an affected alpha0xff917267 centre reticle. Exclude short capture from performance.
The original tint forced-red check still completes; no redundant build of it.


## First batch complete and interruptions

Tint-only default results: Gaspar25.397FPS/p9550.940ms/actual59.693Hz;
Novalis26.436/52.321/59.929; Pokitaru26.198/53.172/59.429;
Veldin26.571/55.906/58.203. Four captures intact, controller/cleanup passed.
These remain partial recovery relative to premerge, not the final fix results.

The first short forced-tint attempt erroneously used2seconds; engine requires
10..1800 and exited101 before rendering. This was root's wrapper configuration
mistake, not a shader regression. Partial logs/controller/namespace/manifest
were preserved; exact failed path cleaned without fabricating missing artifacts.
Only that failed slot was retried asforced-r1 at10seconds; it passed with a
visibly red-tinted scene and Ratchet, showing the expected legacy behavior.
All six performance samples remain unrepeated. Short tint/reticle correctness
checks use10seconds from now on and are excluded from performance comparisons.

Second HUD build's host command session returned143 while exact helper/Cargo/
rustc remained alive in the container. No restart occurred. Existing run finished
successfully, result and child timing exit0,339.641seconds. No source/build/test
failure is inferred from that transport interruption. First device batch was
independent and remained collectible. Both frozen candidates retain evidence.


## Final combined default results

All five performance slots in the second batch passed, followed by the reticle
correctness slot. Source defaults now disable both world-coverage tint machinery
and exact high-alpha HUD overflow composition. Other upstream gameplay, audio,
additive HUD, texture/geometry and resolution policies are retained.

| Planet | Premerge FPS | Merged FPS | Fixed FPS | Fixed vs premerge | p95 ms premerge→fixed | Actual game Hz premerge→fixed |
|---|---:|---:|---:|---:|---|---|
| Veldin | 32.154 | 23.314 | 30.993 | -3.61% | 47.212→51.685 | 58.443→58.387 |
| Novalis | 28.415 | 22.474 | 28.545 | +0.46% | 47.468→43.632 | 59.961→59.989 |
| Gaspar | 26.830 | 22.589 | 25.993 | -3.12% | 47.119→48.239 | 60.026→60.051 |
| Pokitaru | 30.445 | 23.769 | 29.714 | -2.40% | 43.070→44.414 | 59.625→59.594 |

Most of the observed16–27%merge regression is recovered; exact parity is not
established. Final single-sample mean FPS ranges from−3.6%to+0.5%of the premerge
samples. Veldin p95 remains9.5%worse, the clearest remaining limitation. Actual
gameplay rates are essentially back to premerge levels. No whole-game30FPS floor
is claimed, and no repeats were added to chase these small residual means.

Causal evidence: within the same tint candidate, Gaspar coverage→copy gains7.4%,
while copy→legacy gains0.47%(inconclusive). Within the same HUD candidate with
tint fixed, Gaspar exact25.547FPS/p9549.945ms versus default25.993/48.239 gains1.75%.
Other planets improve more between tint-only and combined candidates. These
results support disabling costly world-alpha coverage and exact HUD composition,
not assigning precise additive shares of the entire regression. The no-op tint
pass is also disabled by default, but its independent gain was small here.

Root reviewed all13successful captures (six initial performance+forced tint,
five final performance+reticle). All expected scenes are intact. The forced tint
visibly colors both world and Ratchet; the L1/R2 aiming capture visibly retains
gray center brackets. A magnified center crop is retained asreticle-detail.png
beside its original frame. This verifies the intended approximations, not every
possible alarm/weapon/vehicle appearance. Both correctness samples used10seconds
and are excluded from performance conclusions.

The exact upstream fidelity modes remain opt-ins:`RC_WORLD_TINT_MODE=coverage`
and`RC_HUD_EXACT_ALPHA=1`. Default legacy tints can color actors/effects during
flashes; special alpha-above-one HUD reticles are opaque rather than glassy/
background-subtracting. Resolution, audio and ordinary/additive HUD remain intact.
The safe early-transparent-black HUD shader idea was considered but not implemented:
final recovery does not justify another build/experiment in this task.

## Final candidate and workflow

HUD build20261115T012347Z-build-28c1d625fbad, executable
`520d19ebfb24839ac98c2d978dcd61694f8060188ed949fe30bd389e814de45a`;
release37e7e2241c67de11d436ef28fee7f8f06082dd318b5550b557795a6b1ceb0d23.
Delta from889 used6,840,414bytes, shared runtime/data reused. Guarded receipt
20261115T013213Z-guarded-retention-a833316f6245 removed only obsolete merged e1de.
Installed124a0 and saves/settings were not changed. Retain installed124a0 plus
889/37e7lab candidates, no fourth game release.

HUD batch candidate-selector path initially still named the tint candidate;
Luna caught it before any queue call. Root corrected it before execution; no
wrong-binary device run occurred. Final sequential batch completed exit0 with
all six run cleanups passed. A second workflow-only review recommended closing
with the existing receipts, no new experiments or builds. Both transport and
setup interruptions are distinguished from renderer outcomes above. Nine focused
Rust tests passed total; no full suite or game-data verification occurred.


Final bounded device status20261115T014533Z-device-status-0c94ab9a5060 passed:
native menu ready, installed124a0 unchanged, three game releases124a0/889/37e7,
two existing runtimes, no remaining exact tint/HUD run paths (14attempts total,
13successful plus excluded forced-r0 configuration failure). Small receipt:
`work/handheld/upstream-gpu-regression-20261115/final-device-presence.json`.
Guarded cleanup20261115T014633Z-guarded-retention-fb26440d6f15 removed both known
temporary deployment metadata paths; delta tmpfs staging was already cleaned.
Task complete. Source fixes and documentation are uncommitted; no commit or Ports
promotion was requested. Tested fixed candidate is retained for a future install.
