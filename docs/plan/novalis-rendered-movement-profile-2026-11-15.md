# Rendered Novalis movement profile — 2026-11-15

Completed user request: run the ready-made Novalis movement sequence with rendering,
profile it on the RG40XX H, and identify further optimization targets. No engine
changes, build, release deployment, or installed Ports selection change in this task.

## Protocol and results

Reused deployed fixed candidate37e7e2241c67de11d436ef28fee7f8f06082dd318b5550b557795a6b1ceb0d23
(executable520d19ebfb24839ac98c2d978dcd61694f8060188ed949fe30bd389e814de45a).
Mali-G31, OpenGL ES3.2, native640×480, audio enabled, reduced detail, terrainLOD0,
existing opaque terrain/prop paths and native frame alias enabled. Normal game
clock, no frame cap, isolated settings/card/cache. Native SD2 application handoff.

Adapted `MOVES` from `crates/rc-game/tests/hero/hero_novalis.rs`:
shift every input range by600 game-loop ticks, leaving a neutral lead-in. The
30-second measurement starts after pipeline readiness and5-second warmup.
This runs the full world, NPCs, particles and audio; it is not the isolated
headless test's digest or identical world state. Neutral lead/tail are included.

| Run | FPS | Mean frame ms | p95 ms | Actual game-counter Hz |
|---|---:|---:|---:|---:|
| Clean |31.050|32.206|40.770|60.002|
| Diagnostic r1 |30.128|33.192|41.065|59.956|

Clean five-second bins, using cumulative interval endtime:30.13,30.11,28.42,
29.64,32.89,35.08FPS. These are measured-window bins, not exact movement phases.
The average exceeds30 but this is not a locked30FPS result or all-area guarantee.
The diagnostic run is about3%slower; it includes timer and per-tick trace overhead,
and run-to-run variation cannot be separated from that overhead in this pair.

Profile flags: `RC_CPU_DIAGNOSTICS=1 RC_PLAY_TRACE=1 RC_DRAW_FINISH_PROFILE=1`;
whole-system wrappers and per-command GL timing disabled. The blocking draw
sample executes only after the ordinary FPS window.

Full r1 trace: measurement spans tick262 through2060. Jump630/double650,
running jump750/double768,crouch840/flip856, further run/jump/fall/landing,
look1580–1590 and return to idle1591 all fall inside it. No death, frozen-state,
shader/device/readback failure found; all three captures inspected at640×480.
Final position approximately[170.5792,164.0745,40], health4, bolts4.

## Moving profile

Means from six complete60-frame blocks inside the movement sequence, bounded
by trace ticks724→851→980→1108→1225→1359→1483. The preceding block crosses
the first action, so is excluded. This samples movement rather than only the
later idle view; it is not a profile of every individual action.

| Scope | Wall ms/rendered frame | Marker-thread CPU ms |
|---|---:|---:|
| Graphics-driver submission |13.815|12.934|
| Render command encoding |4.920|4.707|
| Render asset preparation |3.596|3.544|
| Gameplay tick, inclusive |12.775|12.425|
| Actor render-state publication |1.661|1.649|
| Actor visibility/LOD |1.442|1.428|
| World index selection/compaction |0.792|0.786|
| Prop LOD selection |0.590|0.584|

Main fixed stage14.501wall/14.133CPU; PostUpdate11.788/11.659;
render-submit parent19.947/18.842. These scopes overlap or nest across pipelined
main/render work: **do not add this table into a frame-time pie**. Marker CPU
excludes other workers. Gameplay tick is about6.043wall ms/call; its nested
game/scheduler scopes are not additional costs. Tick timing includes trace formatting.
The large submission CPU cost is evidence against treating all submission time
as a GPU wait, but is not a precise hardware GPU profile.

The final diagnostic frame uses glFinish after each draw. It forces serialization
and tile completion, and includes intervening work: its waits cannot be summed
as normal-frame GPU time. Shader labels are blank. Two six-element stride60 draws
have approximately4.41/4.36ms completion waits, consistent with HUD composites
but not sufficient to prove program identity. This is the final view, not an
average across moving scenes. Existing sky batching and framebuffer reuse are active.

## Next experiments, ranked

1. **Break down driver submission with existing command timing buckets.** It is
   the largest measured graphics CPU target. Separate uploads, draw calls,
   bindings/state and render-pass work, then eliminate demonstrated redundant
   operations. Detailed buckets overlap their parent buckets. Do not repeat
   async flip, attachment caching or palette rotation without new causal evidence.
2. **Skip the empty HUD static-effect composite.** Offscreen target retention
   already avoids rebuilds, but the full-screen composite remains. Use actual
   static-layer emptiness while preserving active menu/noise effects and clearing
   semantics. Compare images and time; the serialized draw sample is a clue,
   not a promised4ms saving.
3. **Reject black HUD samples before expensive color conversion**, in both main
   and static composition. Preserve colored alpha-zero additive pixels. This is
   a source-equivalent control-flow candidate, not the previously rejected
   approximate color-conversion math. Expected benefit remains unmeasured.
4. **Reduce actor render-state publication and visibility work.** Together these
   consume about3.1CPU ms/frame. Profile animation driving, sphere/LOD calculation
   and temporary allocation before adding revision-based reuse. Existing upload
   dirty ranges and once-per-render publication already exist. Preserve camera,
   animation, lighting and visibility dependencies; do not skip gameplay updates.

World selection is smaller here and already caches idle decisions. Larger prop
cells were rejected on four planets; sky batching, baked geometry, actor opacity
classification and framebuffer reuse are already implemented. No new optimization
was implemented or claimed successful by this measurement task.

## Reproduction, evidence and cleanup

Host helper directory: `work/handheld/native-pipeline-experiments/`.
`queue_moves.py CANDIDATE_JSON clean|profile [REPEAT]` reads MOVES from source,
shifts ranges600ticks and adapts the existing native queue. Candidate selector:
`work/handheld/upstream-gpu-regression-20261115/hud-candidate.json`.
`run_moves.py` owns the clean/profile-r0 pair; `run_moves_profile1.py` owns only
profile-r1. These are resume-aware, unique-path batches; do not replay completed slots.

Evidence directories share prefix:
`native-pipeline-20261111-level01-reduced-lod0-both-moves20261115-`
with suffixes`clean-r0`,`profile-r0`,`profile-r1`. Each contains raw metrics,
log, screenshot, controller result, manifest and cleanup receipts.

The initial profile-r0 completed29.955FPS but the launcher retained only512KiB
of its log, starting mid-line near tick1475. It cannot certify the full route or
attribute earlier movement. Corrected only the copied temporary launcher to an
8MiB log cap and repeated only the diagnostic slot. r1 retained1,827,921bytes.
No clean benchmark rerun, binary transfer, build, or dataset re-verification.

All three controllers passed, exited unforced with clean runtime, and exact-path
SD2 lab-run cleanup succeeded after collecting host evidence. Installed124a0,
user saves/settings and the existing three game releases remain unchanged.
