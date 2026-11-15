# Blackwater City visibility and production update — 2026-11-15

User reports Blackwater City is too dark and they cannot finish the hoverboard
race. The specific race failure is not yet described: the clarification asks
whether poor visibility, controls, crashes, lap counting or finish registration
blocks them. Do not claim a race mechanics fix or completed race without evidence.

## Changes

- Select the existing supported handheld brightness mode 2 for this installation
  (linear RGB exponent 0.60 instead of mode 1's 0.75). Black and white endpoints
  remain unchanged. This is display calibration, not a world-lighting change.
- Final direct presentation replaces the window image and emits opaque alpha.
  GameFrame already contains world, HUD, menus and fades; internal GS alpha must
  not act as display opacity. This correctness change did **not** change the
  sampled Rilgar frame, so it is not evidence of the reported darkness's cause.
- Enable the previously qualified empty-static-HUD and early-black-HUD switches
  in the immutable handheld renderer profile. Their four-planet results are in
  [the optimization report](novalis-optimization-candidates-2026-11-15.md).
- The guarded Ports updater accepts an optional supported brightness value,
  stages it with the small installation files and publishes release selection
  last. Preserve saves, game settings, launcher and runtime.

## Targeted local evidence

Artifacts: `work/blackwater-playability-20261115/`.
The reproduction uses level 5, `RC_HERO_AT=272,333,74`, item 30, audio on,
640×480 Reduced, isolated saves/settings/cache and the production planet policy.
It mounts the nearby board and captures tick 180; it does not drive a full race
or exercise the race host's dialogue handoff.

- Baseline `runs/rilgar-baseline-frame-20261115T072207Z`: mode 1.
- Opaque-alpha isolation `runs/rilgar-opaque-frame-20261115T072354Z`:
  exactly identical pixels to baseline; prunes alpha darkening for this view.
- Mode 2 `runs/rilgar-brighter-frame-20261115T072430Z`: mean absolute RGB
  change 20.18/255, maximum channel change 23. Root reviewed clearer road,
  barriers and HUD; hardware readability still needs the device/user.
- New production local build `production-local/`, executable SHA-256
  `1860a90b19531e108374e28afe579aeb3fedad34b0eff1c6cde6cb6ba01262d2`.
  Its race capture at 072804Z and pause-menu capture at 072816Z both passed
  actual GLES 3.2, 640×480 and log checks, and were visually reviewed.
- Focused profile tests 4/4 and HUD tests 4/4 pass. Updater Python syntax passes.
  No full suite or game-data verification was repeated.

Read-only race review found no quality-policy removal of collision: collision
is parsed independently of render meshes/LOD; the board camera queries full
collision. D-pad fallback exists. Physical B is jump, Y is boost and shoulders
perform tricks. No mechanics changes are justified without the failure symptom.

## Deployment status

ARM build passed in 336.2 seconds at
`work/handheld/20261115T072912Z-build-e028190ba3f6`, reusing the established
ThinLTO/PGO build container/cache. Deployment passed at
`work/handheld/20261115T073747Z-deploy-18095ef3954d`: delta from b5741 transferred
3.82 MB, with shared runtime/data reused. New release:
`bd74a27654bacca9c94e15377c3021a8ccd649ce2b04cf01891c4d8f16e80968`;
executable `2546285a1d8004d82080d8ac15a1c166a810dd144502f78bd67035ad3b2294c6`.

The initial retention request was rejected by automatic approval review for
insufficient explicit authorization. Read-only checks established the user's
standing cleanup/three-release instruction, active37e7, exact old124a0 receipt
and recoverable host candidate. Re-review approved the same disclosed command;
`20261115T073709Z-guarded-retention-3f6c63e39a5a/cleanup-receipt.json` confirms
only obsolete124a0 removed. SD2 retains37e7, b5741 and bd74 (three games).

Native evidence lives in `work/handheld/native-pipeline-experiments/`:
- `blackwater-playability-20261115-production`: clean 30-second lifecycle, but
  the unattended board's camera was obscured by geometry. Its 30.54 FPS is
  **not** accepted as a race performance or visibility benchmark.
- `blackwater-playability-20261115-paused`: short replacement, pause at tick180
  holds the reviewed course view. Actual Mali-G31 GLES3.2, 640×480 frame reviewed;
  race HUD and pause overlay render. Controller exit0, unforced, runtime clean.
  This verifies rendering, not three-lap completion or race-host rewards.
Both exact SD2 run directories were removed after artifacts were collected.
Production Ports promotion succeeded. `work/blackwater-playability-20261115/install-receipt.json`
records selection of bd74 and `brightness.txt=2`; other game settings, launcher,
shared runtime and SD2 memcard are preserved. Deployment staging metadata was
also removed by the guarded helper. Device left at idle muOS with no owned lab
workers/loops; no game auto-launched. All device writes stayed on SD2.

## Workflow review

The workflow-only Astra review recommends using a paused/frame-exact visual
reproduction first for visibility tasks, rather than inheriting a 30-second
performance runner: the unattended board left the useful camera view and cost
one replacement capture. Include the standing retention authorization, exact
obsolete release, protected selections and recoverable host artifact in the
initial cleanup approval request; do not add repeated data verification.
The measured ARM compile took 336.2 seconds. Other activity intervals supplied
to this review were approximate, not a profiler trace.
