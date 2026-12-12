# Build a ReRAC H700 package

Build and run the release checks inside the repository's pinned handheld Podman image. The package build cross-compiles the engine and extractor without disc input or a training profile. It also builds the EGL, pacing and meshoptimizer helpers, using the MIT seatd candidate from the existing handheld build workflow.

From the game repository, use a fresh output directory. Set `SEATD_CANDIDATE` to the candidate's path as seen inside the container. It should contain the executable, license and original source manifest.

```sh
podman exec rerac-handheld-device python3 -B packaging/portmaster/prepare_h700.py \
  work/handheld/h700-rc1/stage --seatd "$SEATD_CANDIDATE"
podman exec rerac-handheld-device python3 -B packaging/portmaster/package_h700.py \
  work/handheld/h700-rc1/stage work/handheld/h700-rc1/rerac_h700.zip --version 0.1.0-rc.1
podman exec rerac-handheld-device cargo xtask test-handheld harness
```

The ZIP contains the engine, extractor, launchers, bridge, shader sources, notices and PortMaster metadata. The build reports the Cargo dependencies which compiled for the two binaries. Review that inventory and embedded resources for license obligations before distributing the ZIP. Westonpack and the OS libraries come from the handheld.

The engine links Bevy's subset of Fira Mono. Its notice matches the file shipped by the Bevy 0.19.1 source revision. [Fira Mono license in Bevy](https://github.com/bevyengine/bevy/blob/b56fc29d3016e641754765244b5ba3f9cc504671/assets/fonts/FiraMono-LICENSE).

The crate archives for some dependencies carry license declarations in their metadata. The [supplemental notices](licenses/dependencies/sources.json) record the exact upstream license files or the canonical texts for those declarations.

Use the [player guide](README.h700.md) for clean-card tests. Keep candidate archives private until the exact package passes the rights and device checks.
