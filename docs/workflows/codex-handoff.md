# Current Linux/Codex handoff

Updated 2026-10-16. Read [AGENTS.md](../../AGENTS.md) first. The complete commands
and renderer design are in [render-backends.md](render-backends.md); test policy
is in [testing.md](testing.md). This note records current changes, evidence and
limits without requiring the ignored local reports.

## Environment and recent changes

The workspace can open at parent `ratchet/`: `rerac/` is this game repository,
and `rerac-launcher/` is separate. All builds/dependencies run in rootless Podman
dev containers. Installed versions/native saves remain outside this checkout.

From the host checkout root, normal play is:

```sh
MESA_GL_VERSION_OVERRIDE=3.2 .devcontainer/play.sh gl
```

This uses controller-aware `rerac-play`, a release build, persistent host
`work/play/memcard` and the host timezone. Development uses `rerac-dev` and
explicit test isolation; do not use the play card for QA. The backend guide
contains setup, fixture-enabled checks and private-display commands.

| Local commit | Implemented behavior |
|---|---|
| `d4c3e6e` | Native GLES 3.2, PS2 screen-affine varyings, compatible GL resources/menu composition, real MSAA, EGL presentation and upload/render-schedule optimizations |
| `bab9795` | Opaque presentation of boot framebuffer pictures; separate controller play-container helper |
| `37350e1` | Persistent play memory card, exec-time overrides for older containers, host timezone forwarding |

The renderer uses Bevy 0.19.1 / wgpu 29.0.4. Exact Naga/wgpu-hal 29.0.4 sources,
licenses, checksums and reconstructible patch are in
[vendor/README.md](../../vendor/README.md). Reassess those fixes when upgrading.

The September [orchestration handbook](../plan/orchestration.md) is historical,
including its model names, macOS paths, no-commit claim and fixed build rules.
This work used GPT 6.1 Sol xhigh for planning/coding and GPT 6 Luna for independent
verification at the user's request. Current session/user instructions govern
future model roles, delegation and commits; inspect Git state rather than
assuming the older uncommitted snapshot.

## Verified reference

Initial hardware: Fedora 43, Radeon 760M (Phoenix), Mesa 25.3.6, actual ES 3.2
confirmed in the game adapter log. Functional coverage included all 19 levels,
Vulkan controls, 2×/4×/8× MSAA, live AA changes, water, effects, shadows, cable,
menus and primary-window presentation. The optimized release repeated 19 GLES
levels plus 12 focused GLES cases and five Vulkan controls. This was not a full
playthrough or a guarantee for every ES device.

Performance reference: standard release, level 1, 960×720 / 4:3, Original AA,
shadows on, audio off, `RC_NOVSYNC=1`, normal wall-clock time and 45-second
`RC_SCREENSHOT_DELAY` runs on private 1280×960, 60 Hz Weston. Unset
`RC_SCREENSHOT_FRAME` and diagnostic quality/staging overrides; serialize runs
without competing builds/GPU workloads and record exact binary/assets/settings.
Discard only the documented first five-second warmup window. Three independent
GLES runs had medians 107.2–107.4 FPS and minimum 105.9; independent successful
HAL present rates agreed. These are update/present-call rates, not physical
scanouts or asynchronous GPU-completion timing. Preserve resolution, effects,
gameplay and timing when comparing candidates.

| Immutable local artifact under `work/build/` | Hash prefix | Evidence |
|---|---|---|
| `gles32-release/` | `8688461a` | Repeated release performance and 36 rendering checks |
| `gles32-release-bootfix/` | `70a10565` | Subsequent boot-opacity fix, default boot and persistent-card UI |

Keep each binary with its matching assets, licenses and `build-info.json`;
freeze new candidates in new folders. These ignored snapshots may not exist in
another checkout. Performance measurements belong to the first artifact.

The boot fix showed matching readable no-card prompts on GLES/Vulkan and a full
publisher-movie→title flow. A separate UI card test saved slot 0, then a new
process loaded it into Veldin with zero card errors; the 59,912-byte file passed
all 21 section CRCs. This used a validation card, not the user's card. Host/local
timezone context was checked separately after the initial UTC-dated test save.
Controller discovery/Bevy connection was verified; physical buttons were not
asserted. Detailed reproducible scope is in the backend guide.

## Limits and baseline issues

- Use exactly `WGPU_BACKEND=gl` for display-aware initialization. Mixed automatic
  selection retains Bevy's original path. `Gl` can mean desktop GL: verify the
  actual version. Mesa's desktop cap above exercises ES fallback; never fake ES
  capability with `MESA_GLES_VERSION_OVERRIDE`. Native ES 3.2 also needs eight
  storage buffers per stage; this does not provide WebGL 2 support.
- Host play currently uses X11/Xwayland; unattended validation uses private
  Wayland. Locked/occluded host sessions can throttle EGL. Capture only the game
  frame/window and do not unlock or capture the host desktop for tests.
- Exit 0 alone missed earlier readback failures. Check full logs, valid PNG
  dimensions and image content. Expected failed desktop-context probes before
  successful ES startup and a specifically established optional frontbin warning
  do not justify blanket suppression of graphics errors.
- One exploratory desktop-GL movie-transition capture failed with EGL
  `BadDisplay` during shutdown; it was preserved as a failure, not allowlisted.
  The later complete ES boot passed. Establish baseline/reproducibility before
  attributing future teardown failures to a new change.
- Fixture tests can return early without data. The performance pass recorded
  1,034 passed / four ignored with fixtures; GPU upload/readback and two later
  boot checks ran separately. This does not cover every optional fixture/branch.
- The repository-guard baseline is 7/8: existing respawn-probe references in
  `gameplay.rs` and `input_map.rs` trip the personal-path guard. Preserve the
  matcher and report that separately. Known Clippy warnings are not broadly
  suppressed. See [repository checks](../../tools/repo-checks/README.md).

Current switches: [dev-switches.md](dev-switches.md). Ignored `work/` reports
supplement these tracked instructions; they must not be the sole future handoff.
