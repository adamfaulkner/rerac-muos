# ReRAC on muOS

Launch **ReRAC** from Ports. Use the handheld controls as a PS2 controller;
press M and Start together to exit to muOS. Holding Start and Select for two
seconds also exits. ReRAC waits for an in-progress memory card operation to
finish before closing; wait for saves before switching off or removing SD2.

The face buttons follow PlayStation positions: handheld X is Triangle, A is
Circle, B is Cross, and Y is Square.

The memory card is in `/mnt/sdcard/rerac/port/memcard/`. While Ratchet is on
solid ground, hold **Select** and press **Up** to save a state. Hold **Select**
and press **Down** to load or **Left/Right** to choose one of three slots.
Ports play uses a fixed
fullscreen 640×480 profile with a 4:3 frame, anti-aliasing off, Far detail, Smooth textures,
the Original HUD, shadows off, audio on and display lift 2. The launcher
temporarily raises a low screen backlight and restores the muOS setting on exit.

This is a private playtest installation using the player's existing extracted
game data and the shared Weston runtime. It is not a PortMaster catalog release.

## Build the RG35XX H Andromeda package

Build from the port checkout in the handheld container. Use the approved
production profile and a frozen private seatd candidate from the handheld
workflow. The new engine and bridge candidates declare RG35XX H support.

```sh
cargo xtask build-handheld --vertex-data-textures --native-math --thin-lto \
  --pgo-profile "$profile"
cargo xtask test-handheld abi --candidate "$engine_candidate"
cargo xtask test-handheld build-bridge-runtime --seatd-candidate "$seatd_candidate"
python3 -B packaging/portmaster/package_andromeda.py \
  "$engine_candidate" "$runtime_candidate" "$weston_image" dist/rg35xxh-andromeda/rerac.zip \
  --abi "$engine_abi_run"
```

Use the candidate paths printed by the build commands and the pinned
`weston_pkg_0.2.squashfs` from the handheld runtime fetch. Pass a fresh output
directory for another package. The assembler checks both candidate manifests,
requires the Andromeda capability, production PGO, and a passing startup receipt
for both SD paths, and writes the archive's file hashes to
`rerac/package-info.json`. Supply the game's disc extraction
separately using the [SD1 installation instructions](README.andromeda.md).

Run `cargo xtask test-handheld harness` before packaging. On the actual handheld,
check that the startup log reports `Ports play preset` and `compiled Ports profile`.
Verify the face buttons and both exit shortcuts at the title screen, and confirm
that each shortcut returns to the muOS menu. The ARM ABI check covers startup
and library compatibility in the lab runtime. Physical input and menu recovery
require the handheld.
