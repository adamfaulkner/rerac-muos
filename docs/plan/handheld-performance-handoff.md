# Handheld performance work: approach and handoff

This records the state before the shift from performance experiments to a
user-playable muOS port. See [the detailed handoff](../workflows/codex-handoff.md)
for experiment receipts and [the handheld workflow](../workflows/handheld.md)
for device access, storage and lifecycle procedures.

## Approach

The RG40XX H runs an ARM build on its own GPU and CPU; native desktop runs are
used to screen changes cheaply, not to predict handheld frame rates. The loop
reuses existing extracted game data, uses the shared device runtime image and
delta deployment to reduce large SD2 writes, and measures actual presents,
simulation ticks and audio on representative physical-device scenes. Existing
game-data provenance is sufficient: do not repeat data verification. The goal
is over 30 FPS with appropriate game ticks and audible sound; 60 FPS remains a
longer-term objective. The user accepts reduced detail, disabled shrubs and
some shorter draw distances where the game remains playable and looks good.

The work in this commit includes rendering and geometry optimizations, actor
palette packing, simulation and audio work, per-planet quality policies, and
tools for reproducible native screens, device runs and incremental deployment.
Some options remain experimental and explicitly enabled. Full details and
individual results are in the handoff and switch documentation.

## What the results mean

All 19 level IDs have at least one historical audio-on sampled route exceeding
30 FPS in every measured window with approximately 60 simulation ticks per
second, across different builds and settings. Nine of the earlier samples were
camera-only. These are sampled scenes, not evidence that whole planets or the
full game have been played through or maintain that frame rate everywhere.

Recent audio-on physical runs include Gaspar combat at 31.99 FPS average,
Umbris at 37.45, Batalia at 35.50 and two Quartu samples at 36.22 and 35.83;
each had all sampled five-second windows above 30. Nebula's walking sample
averaged 33.56 FPS but had a 30.0 FPS window and a separate audio buffer error,
so it did not pass the strict target. Audio counters and individual workload
details are recorded in the detailed handoff.

Class-sized actor palette packing is staged for automatic use only on Umbris,
Batalia and Gaspar; this policy change was not yet built or deployed. Nebula
prop simplification is an opt-in experiment: local scenes selected about 41%
less geometry and looked coherent, but it has not been tested on the device.
More aggressive Nebula draw-distance cuts were rejected because they removed
prominent structures. The supervising session for an ARM build of the opt-in
experiment was interrupted, but its recorded result shows the host build
completed successfully. That candidate was not deployed or tested on device.

## Next objective: playable port

The user now wants a launchable entry in muOS Ports, with a normal game menu,
new game, persistent save and load, working controls and audio, and enough
confidence for human playtesting. The user also reports that handheld output is
too dark and asks that this be addressed before handoff. Sampled benchmark
success does not establish complete-game playability; identify and test the
actual launch, persistence and presentation paths, and report remaining gaps.

Keep ReRAC's device data and writes on SD2 at `/mnt/sdcard/rerac/`; confirm the
mount before writing and preserve existing user data. The Ports entry may be
placed where muOS requires it, while its owned payload, configuration and saves
remain organized under SD2. Keep the active lab release and at most two older
backups, and avoid unnecessary large copies. Do not remove unrelated ports,
saves or shared assets. Follow the current user instructions and AGENTS.md.
