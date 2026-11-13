# Structural shrub audit across the game

User requests a sweep for invisible but walkable surfaces caused by graphical
tradeoffs, after confirming the Metropolis grate reproduction. The console is
available again; after the surface/general fixes and departure-crash fix, build
and install a production version for play. Do not claim the departure crash is
fixed solely because the independent actor-ownership leak was corrected.

## Established result

`RC_NO_SHRUBS=1` omitted structural geometry as well as foliage. Kerwan/Metropolis
(level03) class218 contains 15 walkable grates, extending along the train
approach. Matched captures show the missing/restored lattice and the user
confirmed the location. The current narrow fix preserves these grates in both
mesh paths while retaining foliage omission. Corrected capture:
`work/metropolis-grate-fixed-20261112/frame-120.png`; 15 instances, one class,
three draws, 150 raw triangles (120 nondegenerate). The focused actor lifetime
test and local build also pass. No device installation of these changes yet.

## Current work

- Inspect omitted shrub geometry on all19 levels using one persistent probe
  and a per-level evidence ledger. This is a targeted bug audit, not repeated
  data provenance verification. Reuse the established dataset.
- Identify broad walkable/structural candidates from actual geometry, placement
  and material evidence. Compare an audited preservation policy with a broader
  conservative rigid-prop rule; do not restore all foliage blindly.
- Use identical installed-profile flags and geometry-derived poses for focused
  captures. Avoid guessed cameras, repeated baselines and full verification.
- Retrieve the handheld's recent interactive crash/exit/kernel logs read-only
  to diagnose Metropolis→Aridia departure. Preserve active play and saves.
- Root implements; Astra advises/inspects; Luna owns builds/tests/device runs.
  Workflow-only review completed around05:24UTC; next after another30 active
  minutes. Its recommendations are saved under `work/process-audit/`.

## Production handoff constraints

Install only after fixes and focused validation. Use SD2 `/mnt/sdcard`, preserve
saves/settings and shared runtime, delta-transfer the changed candidate, retain
current plus at most two older versions. No data re-verification or unnecessary
runtime-image copy. Record production build, install receipt and exact paths.

## Sweep results

All 19 levels were inspected: 551 level/class entries and 25,572 instances.
The persistent probe and per-level ledger are in
`work/structural-shrub-audit-20261112/`; do not repeat this audit as verification.
Geometry and collision alone also select decals, shadows and decorative overlays.
Restoring every rigid prop would add 3.69 million raw placed triangles, so the
renderer uses an explicit audited structural-class policy instead.

Preserved with foliage omitted:

| Level | Class | Instances | Raw placed triangles | Evidence |
| --- | --- | --- | --- | --- |
| Metropolis (03) | 218 | 15 | 150 | User-confirmed missing train-approach grates; corrected local capture |
| Orxon (10) | 554 | 13 | 1,053 | Matched captures expose/restore circular platform lattice |

Both baked and fallback mesh paths apply this policy; the atlas includes only
selected classes' textures. Ordinary class mode-bit suppression remains intact.
The policy adds 1,203 raw placed triangles across the two levels, not per frame.
This is a content audit with sampled visual validation, not a full playthrough
or proof that every collision surface is visible.

Five planets have focused visual evidence: Metropolis, Orxon, Novalis, Rilgar
and Gemlik Base. Novalis/class165 and Rilgar/class268 leave visible floors under
omitted panels; keep those detail reductions. Gemlik/class412's sampled pose
snaps to a higher visible platform in both arms and does not prove an invisible
box top; do not expand the policy based on that sample.

Captures: `captures/level01-{omit,all}`, `level06-{omit,all}`,
`level10-o2-{omit,all}`, `level13-box-{omit,all}` under the audit directory.
The initial Orxon pair is invalid because Clank's sequence moved the hero;
valid Orxon views use `RC_GIVE_ITEMS=6` (O2 mask) and
`RC_HERO_AT=235.846,215.598,50.250,0`. Corrected policy capture `captures/level10-o2-fixed/frame-120.png` passes:
13 instances, one class, 1,053 raw triangles, lattice visible with foliage omitted.
Local dev+vertex-data-textures build passed in 49.57 seconds.

## Departure reproduction after device return

Device 192.0.2.6 is reachable. Relevant interactive crash logs were no longer
retained; do not continue retrieving unrelated old sessions. Evidence:
`work/metropolis-departure-device-20261113/`.

Actual input reproduction (no travel hook), with isolated saves/settings/cache:

```
RC_LEVEL=3 RC_LANDING=1 RC_UNLOCK_PLANETS=2
RC_HERO_AT=249.23,98.28,56,-0.6923
RC_PLAY_SCRIPT=900-902:press TRIANGLE,1600-1602:press DOWN,1640-1642:press CROSS,1680-1682:press CROSS
RC_SCREENSHOT_FRAME=2100 RC_MENU_TRACE=1 RC_TRAVEL_TRACE=1
```

The local run and installed e4 physical run both completed boarding, planet
selection, fly-away and entered Aridia flight. The physical screenshot was
corrupted despite a clean exit; visual acceptance did not pass. It ended before
Aridia landing. The original reported crash remains unconfirmed, separately
from the proven actor-ownership leak fixed in this patch.

Physical evidence: `work/handheld/native-pipeline-experiments/
departure-20261113-baseline-clockfix/`. The earlier `baseline` run failed before
gameplay because the harness mixed performance timing with deterministic
capture; this is not the reported crash. Both exact SD2 runs were collected and
cleaned. Never combine RC_PERF_SECONDS with frame-exact capture.

Helpers `queue_departure.py` and `departure_artifacts.py` reuse the installed
binary and shared runtime, with only small controller copies. Production
installer `install_structural_travel_fix.py` preserves settings and saves and
expects installed e4. Reuse prior ARM flags: vertex-data-textures, thin-LTO,
combined PGO profile from `20261105T201720Z-pgo-merge-three-scene`.
Delta base is `20261112T061734Z-build-d2665936b80d`; runtime 5badaa is unchanged.
Build, device acceptance and installation receipts will be recorded here.
