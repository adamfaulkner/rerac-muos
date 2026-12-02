---
name: rerac-handheld-release
description: Build a production ReRAC H700 candidate with fresh on-device PGO and install it into an existing muOS Ports entry when requested.
---

Build with the current checkout and idle enrolled handheld.

```sh
podman exec -e RC_HANDHELD_PASSWORD rerac-handheld-device python3 -B tools/handheld/workflow.py production
```

The command builds an instrumented ARM candidate, trains on four planets at the fixed Ports preset, retrieves and merges their profiles with Rust's LLVM tools, then builds and checks the final candidate. Both builds use native math. Keep the printed production run path. When installation is requested, run

```sh
podman exec -e RC_HANDHELD_PASSWORD rerac-handheld-device python3 -B tools/handheld/workflow.py install PRODUCTION_RUN
```

Installation publishes the immutable candidate, smoke-tests it in isolation, then switches the existing Ports selection. Builds with fixed Ports play also receive the matching launcher and README. The installed memory card and runtime are retained. Use the printed receipt to confirm the selected release.

### Device setup

Start the rootless builder with the fixture and target runtime mounts from the [handheld lab guide](../../../tools/handheld/README.md#isolated-build-image). Set `RERAC_HANDHELD_CONTAINER=rerac-handheld-device` and `RERAC_HANDHELD_SOURCE_READONLY=1` when running `.devcontainer/handheld/start.sh`. The builder image includes the matching LLVM tools. For an older running builder, install the pinned component inside it with `podman exec rerac-handheld-device rustup component add llvm-tools`.

Run this once inside the builder from the game checkout. Use the exact frozen runtime candidate, passing runtime VM evidence, published data receipt and already-qualified session from the project [handheld workflow](../../../docs/workflows/handheld-iteration.md#reuse-verified-inputs-for-exploratory-device-runs).

```sh
python3 -B tools/handheld/workflow.py configure --host HOST --session SESSION \
  --runtime-candidate RUNTIME_CANDIDATE --runtime-reference PASSING_RUNTIME_RUN \
  --data-reference PUBLISHED_DATA_RUN
```

If the backup skipped the frozen VM files, replace `--runtime-reference` with
`--fetched-runtime FETCH_RUNTIME_RUN`. Setup then generates the pinned ARM VM
inputs and qualifies the frozen runtime. Keep the existing dataset session.

For a retained ARM release stored outside an ordinary build run, add `--delta-base CANDIDATE` during setup. The commands prefer delta publication against a retained build. The runner reuses recorded game-data provenance. It requires the mounted SD2 and an idle muOS menu.
