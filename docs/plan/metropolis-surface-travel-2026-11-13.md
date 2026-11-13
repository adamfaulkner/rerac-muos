# Metropolis surface and Aridia departure investigation

User reports an invisible but walkable surface on Metropolis (Kerwan, level03),
in the “Explore the Rest of the City” mission before the train, and a crash
immediately after entering the ship to travel to Aridia (level02), before the
flight/loading animation. The handheld has returned; local results and subsequent device results are
recorded below and in the structural shrub audit. Preserve saves/settings;
no dataset verification or full test sweep.

## Reproduction scope

The existing `RERAC_TEST_TRAVEL_DEST=2` shortcut calls `request_leave`, bypassing
ship takeoff. A local GLES baseline from level03 completed the flight, level
swap and Aridia landing. Evidence:
`work/metropolis-surface-travel-20261112-baseline/run.log`.
This does not clear the earlier takeoff/ship-menu path or native memory behavior.

The isolated shortcut now accepts `RERAC_TEST_TRAVEL_SHIP=1` to set the game's
actual takeoff request, play takeoff, select the requested destination at the
planet-page event, and continue through fly-away/flight/landing. Only the map
selection UI is bypassed. These hooks require `RC_SAVE_DIR=0`.
`RERAC_TEST_HANDHELD_LIFECYCLE=1`, likewise with save card disabled and the
vertex-data-textures build, exercises early scenery retirement and delayed
background loading on the local renderer. It does not emulate Mali driver or
physical memory limits.

The train-start cuboid is centered at (198.97,362.34,81). The first guessed
position (199,352,82) was inside its rotated trigger; use the actual mission1
checkpoint below instead. Its mission is class805's instance `unknown_4`.
The initial surface hypothesis is suppression of `ColorOnlyLowAlpha` draws by
`RC_WORLD_ALPHA_SPLIT=0`, potentially hiding translucent structural geometry.
Compare the same camera/scene with that pass enabled before attributing cause.
Kerwan has no planet-performance prop-distance cap; Reduced scales LOD thresholds,
not draw distance. Coarse geometry already falls back when a class has no LOD.

No production bug fix has been established yet. Record actual local failures,
fixes and regression results here; do not describe pending device tests as done.

## Local findings so far

The pre-fix full-ship run with boot landing and native lifecycle ordering reached
real takeoff (tick1038), planet page (1636), fly-away end (1953), committed
transition and rendered flight without a fatal error. Its frame2400 capture
ended before the Aridia landing. Evidence:
`work/metropolis-fullship-lifecycle-20261112/`. This does not reproduce or clear
the reported hardware crash; the map UI selection is bypassed by the hook.

A separate proven leak exists in `start_actors`: assigning a default ActorGfx
loses the previous landing scene's entity IDs before `upload_actors` can remove
those entities. Hidden/dormant entities retain assets. Flight startup had the
same ownership discard. The local fix preserves ownership until deferred
retirement; same-lump restarts invalidate the upload key. Retirement tolerates
entities already removed by native world cleanup. A focused regression checks
ordinary/dormant actor deletion and preservation of unrelated entities.
This is a concrete bug fix, not yet proof of the user's crash cause.

Initial surface A/B at (199,352,82) accidentally entered the train trigger;
both frame120 images show a train cutaway, not a valid standing-surface view.
They show no obvious visible difference with alpha split toggled. Preserve
that evidence under `work/metropolis-surface-ab-20261112/`; locate the actual
approach/checkpoint before drawing conclusions or changing alpha policy.

The static camera (199,330,92)→(199,362,81) also had the train in its foreground;
alpha0/alpha1 screenshots did not isolate the reported patch. Do not rerun those
cameras as a surface regression. Targeted `rc-trace peek inst 3 805 --short` and
`peek cuboid 3 3` are being used to derive the checkpoint/trigger positions.
This reads level contents for debugging, not provenance revalidation.

Workflow review: retain the already-completed journey as a non-reproduction
through flight; the fixed journey's endpoint must be Aridia gameplay after
landing. Avoid repeated direct-leave tests and guessed camera A/B runs. Use
short tool waits and one Cargo/GPU owner. Hardware acceptance stays pending.

Targeted fixture lookup identified mission1 checkpoint #915 at
(201.58258,343.23138,80.45493), yaw2.3561945, checkpoint cuboid27. Train trigger
cuboid3 has center(198.9722,362.34296,81), horizontal half-axes
(21.213203,21.213203,0) and(−6.363961,6.363961,0), vertical half-axis(0,0,5).
Use the checkpoint's actual pose for the next matched capture, not the previous
nearby guesses. The tracer build took3m06s and is now reusable; evidence is in
`work/metropolis-surface-ab-20261112/tracer/`.

Actual mission1 checkpoint alpha0/alpha1 captures both show a solid dark-red
station platform and no restored floor; this does not identify the reported
surface. The installed receipt also specifies `omit_shrubs=true`, which the
early host captures did not match. The shrub renderer skips all shrub geometry
under `RC_NO_SHRUBS=1` while its baked world collision remains. Compare the
installed profile and inspect nearby shrub classes before blaming alpha or LOD.
Installed policy masks: lod1/terrain_u16=392188, prop_u16=392164.

The focused actor ownership test passed (1 test, no failures) via
`cargo xtask test-quick rc-engine --vertex-data-textures --filter
travel_render::actor_lifetime_tests::restarting_ship_scene_retires_previous_actor_entities
--exact`. Installed-profile checkpoint capture also retains the platform.
The corrected full-ship validation is queued at frame4800 to cover arrival;
no second direct-leave baseline or device run is needed now.

## Targeted shrub geometry findings

Astra's read-only level03 geometry/material inspection distinguishes class215
(narrow curved railing, not a broad floor) from class218 (a full planar metal
grate). The latter has 8 triangles over a 7.1425×6 rectangle, regular lattice
texture42, no billboard or wind, and 15 instances along the station approach. Instance836
is centered at (210.56,339.06,80.85), outside the previous checkpoint capture's
standing position. Its bounds are x205.91–215.21, y334.41–343.70, z80.85.
The targeted before/after diagnostic uses hero (210.56,339.06,82), yaw2.3562,
and changes only `RC_NO_SHRUBS`. No class exemption is claimed fixed until
that comparison and a corrected omission-mode capture show the actual grate.
Evidence: `work/metropolis-20261112-shrub-geometry-probe.txt`.
The planned class215 lift captures were cancelled after geometry ruled them out.

## Fixed ship-path result

`work/metropolis-fullship-postfix-20261112/` records the complete local GLES
landing→takeoff→planet-page shortcut→fly-away→flight→level03→02→Aridia landing
and gameplay journey. Exit0, frame4800 visibly shows Ratchet in Aridia. The
level swap took8.0s and removed194 old-level entities. Nine harmless duplicate
retirement warnings occurred because native lifecycle had already removed those
actors; the deferred cleanup now uses `get_entity_mut` before despawning to
skip them silently. The focused regression includes an already-retired entity.
No shader failure or crash occurred. This supports the ownership fix, but does
not reproduce the reported handheld crash or test the map selection UI. Device
acceptance remains pending; do not claim the crash root cause is established.

## Confirmed grate omission, separate from user's clarified location

Exact matched captures under `work/metropolis-grate-ab-20261112/` prove that
`RC_NO_SHRUBS=1` removes the class218 lattice under Ratchet, who stands at
z80.844; only changing that flag to0 restores it. Root's fix preserves all 15
Kerwan/class218 instances while omitting decorative classes in both baked and
fallback mesh renderers. The atlas uses only selected textures. Final corrected
capture and focused actor regression are pending after a server restart.

The user subsequently clarified that their surface was **farther back along the
city route**, not at the station. This confirmed grate bug must therefore stay
separate from that still-unlocated surface. Continue targeted geometry analysis
on the earlier route, avoiding more guessed checkpoint captures.

## Current conclusion (supersedes earlier location uncertainty)

The user confirmed the class218 missing/restored grate comparison matches their
reported surface. The corrected local capture passed, restoring all 15 grates.
The whole-game sweep additionally preserves Orxon/class554; see
[the audit](structural-shrub-audit-2026-11-13.md).

The final actor lifetime regression passed including already-retired entities.
Actual map-input departure passed locally and on the old installed handheld
build through flight; the physical screenshot is corrupt and landing was not
covered. Thus the ownership leak is fixed, but the user's intermittent crash
is not reproduced and its root cause is not established. Do not conflate these.
