# Build ReRAC for H700 handhelds

Build with the pinned handheld container recipe. This cross-compiles ReRAC, the extractor, the native bridge helpers and seatd from their source. A game disc is only needed when running the installed port.

From the repository root, build the container and run the release scripts in it. Use a fresh output directory for each build.

```sh
podman build -t localhost/rerac-release .devcontainer/handheld
podman run --rm --userns keep-id --user "$(id -u):$(id -g)" \
  -v "$PWD:/workspace/rerac:Z" localhost/rerac-release sh -eu -c '
    python3 -B packaging/portmaster/prepare_h700.py dist/stage
    python3 -B packaging/portmaster/package_h700.py dist/stage dist/rerac.zip --version 0.1.0
    cd dist
    sha256sum rerac.zip > SHA256SUMS
  '
```

The ZIP contains the engine, extractor, launchers, bridge, shader sources, notices and PortMaster metadata. The build reports the Cargo dependencies which compiled for the two binaries. Review that inventory and embedded resources for license obligations before distributing the ZIP. Westonpack and the OS libraries come from the handheld.

The engine links Bevy's subset of Fira Mono. Its notice matches the file shipped by the Bevy 0.19.1 source revision. [Fira Mono license in Bevy](https://github.com/bevyengine/bevy/blob/b56fc29d3016e641754765244b5ba3f9cc504671/assets/fonts/FiraMono-LICENSE).

The crate archives for some dependencies carry license declarations in their metadata. The [supplemental notices](licenses/dependencies/sources.json) record the exact upstream license files or the canonical texts for those declarations.

Use the [player guide](README.h700.md) for clean-card tests. Keep candidate archives private until the exact package passes the rights and device checks.
