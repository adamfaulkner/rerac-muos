# Working in this checkout

This is the **game** repository. If the workspace opens at its parent `ratchet/`,
enter `rerac/` first; sibling `rerac-launcher/` is a separate repository. Commands
below assume this checkout's root. Follow current user/session instructions for
model roles, delegation and commits; historical orchestration notes are not
current operating instructions. Start with the [handoff](docs/workflows/codex-handoff.md).

For RG40XX H / muOS tasks, read the [port plan and task queue](docs/plan/rg40xxh-muos.md)
and the [verified hardware-access workflow](docs/workflows/handheld.md).
Use the repo skills for [SSH copy](.agents/skills/rerac-handheld-copy/SKILL.md),
[one-process tests](.agents/skills/rerac-handheld-tests/SKILL.md), and
[PGO builds and installation](.agents/skills/rerac-handheld-release/SKILL.md).

## Environment and state

- Run builds, tests, profiling and dependency installation **inside dev
  containers** using rootless Podman. Never install build packages on the host.
  Host shell/Git/container orchestration and the host play helpers are expected.
- `rerac-dev` is the development container; the checkout is `/workspace/rerac`,
  extracted data is mounted read-only at `/game-data`, and Cargo uses its shared
  volume. See [container setup](docs/workflows/render-backends.md).
- The host entrypoint `.devcontainer/play.sh gl` uses separate, controller-aware
  `rerac-play`, a release build and persistent host `work/play/memcard`. It passes
  the save path and host timezone at exec time, including for older containers.
  Explicit `RC_SAVE_DIR=0` or empty still disables the card. Normal play is not
  the automated-test entrypoint.
- Preserve active user games, the play card and installed native saves/settings.
  Do not stop/recreate their containers, migrate saves, or edit the sibling
  launcher/installed runtime as a side effect of game development.
- Set `RC_SETTINGS_FILE=0 RC_SAVE_DIR=0 RC_CACHE=0` explicitly for automated runs;
  save/load tests use a separate unique card directory. Helpers preserve nonzero
  overrides, and a play container may default to the real play card.
- Keep frozen binaries, matching assets/manifests and evidence under `work/`
  intact. Choose new artifact/output names for new candidates. Ignored local
  reports are evidence, not the only documentation of how to reproduce a task.
- The user explicitly prohibits repeating game-data verification. Reuse prior
  dataset provenance without rehashing, rescanning or comparing file metadata
  on each run. Continue the SD2 mount and owned-process lifecycle checks.
- On the RG40XX H, use **SD2 (`/mnt/sdcard`) as the main drive for ReRAC
  reads and writes**, per the user's instruction. Verify SD2 is mounted before
  writing; do not fall back to SD1 or internal storage. Keep task files under
  `/mnt/sdcard/rerac/`, with uniquely named lab runs and cleanup manifests;
  keep user data/saves separate from disposable lab files. Read installed OS
  and PortMaster inputs in place when required. See the
  [device storage policy](docs/workflows/handheld.md#device-storage-and-cleanup).
  Do not scatter loose task files at either card root. Retain an exact-path
  inventory of device artifacts and their cleanup status in the host evidence
  and handoff. Keep the active lab candidate and at most two older backup
  candidates on SD2, preserve the shared dataset, required runtime and user
  content, and minimize large writes as described in the
  [Kerwan loop](docs/workflows/kerwan-optimization-loop.md).

## Build and test

Coordinate Cargo ownership and GPU validation with other agents before starting
work; never overlap competing Cargo builds/tests or benchmark GPU workloads.
Do not kill a user's game to obtain a benchmark window. Preserve the Bevy build
cache; change dependency/features/profile settings only when the task needs it.

Tests run **only through `cargo xtask test-*`**; never invoke Cargo's test runner
or nextest directly. Fixture tests need `RC_EXTRACTED=/game-data` or can silently
return early. Canonical host commands for the development container:

```sh
podman exec rerac-dev cargo check-all
podman exec rerac-dev cargo clippy-all
podman exec -e RC_EXTRACTED=/game-data -e RC_SETTINGS_FILE=0 -e RC_SAVE_DIR=0 -e RC_CACHE=0 \
  rerac-dev cargo xtask test-quick rc-engine
```

Use the [testing workflow](docs/workflows/testing.md) for area/integration jobs
and the [repository guards](tools/repo-checks/README.md). Report baseline failures
honestly; do not weaken the personal-path guard to make unrelated failures pass.

## Renderer verification

- Select exactly `WGPU_BACKEND=gl` for native GL presentation. Verify the actual
  adapter/version string: `Gl` alone can mean desktop OpenGL. On this Mesa setup,
  `MESA_GL_VERSION_OVERRIDE=3.2` caps desktop GL so wgpu falls back to genuine ES;
  set `MESA_GLES_VERSION_OVERRIDE=3.1` when validating the minimum supported ES
  version. These overrides are specific to Mesa.
- Use `.devcontainer/with-validation-display.sh` **inside** the container for
  unattended GPU-backed Weston runs. Capture only the game frame/primary window
  (`RC_CAPTURE_WINDOW=1` for presentation), never the full host desktop. Do not
  unlock or change the host session to bypass compositor throttling.
- A zero exit status is insufficient: inspect the complete log, decode/check
  expected PNG dimensions and look at the image. Audit shader/device/readback
  failures; allow only specifically established baseline/probe messages.
- For performance, follow the fixed release/scene/resolution/quality and
  normal-clock protocol in the [handoff](docs/workflows/codex-handoff.md).
  Preserve workload and count actual presents independently; frame-exact capture
  FPS and physical display refresh are different measurements.
- Naga/wgpu-hal are exact vendored versions with focused changes. Preserve their
  licenses/provenance and keep `vendor/gles.patch` reconstructible; see
  [vendor notes](vendor/README.md) and the [backend guide](docs/workflows/render-backends.md).
