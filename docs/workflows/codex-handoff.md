# Current Linux/Codex handoff

Updated 2026-10-19 UTC. Read [AGENTS.md](../../AGENTS.md) first. The complete commands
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

## RG40XX H / muOS port

Updated 2026-10-20 06:12 UTC. **The >30 FPS physical feasibility milestone
passes**, including a strict 45-second run and the same-candidate 90-second
confirmation. Goal controller marked this feasibility objective complete at
06:11 UTC after the final evidence check. **60 FPS remains the optimization target.** The user accepts graphical
tradeoffs and prioritizes memory/performance before remaining controls/audio/
packaging. The [performance report](../plan/rg40xxh-performance-2026-10-20.md)
owns exact results and reproduction; use the [iteration workflow](handheld-iteration.md)
and [process review](../plan/development-process-review-2026-10-19.md).

### Current device and access

- SSH root/root at 192.0.2.11 works. The user restored access on October 20.
  Verified boot `03d6df2e-ebe6-48fb-916a-1591d22bd5b4`; actual official muOS
  launcher script hashes still match. Screensaver remains 0.
- Final read-only inventory/menu proof
  `20261020T060804Z-device-inventory-ee632620e2bd` passes after cleanup: real
  SD2 `/dev/mmcblk1p1` vfat/rw, 135,561,216 bytes free, native menu stable over
  three observations after five-second settle, same boot, no owned processes
  or loops. Ledger: 294 lab runs / 87 releases. All local/physical jobs are
  terminal; no active GPU measurement or compilation.
- **Use SD2 `/mnt/sdcard` for device task reads/writes**, with files confined to
  `/mnt/sdcard/rerac/`. No SD1/internal fallback. Preserve user data, saves,
  shared releases/dataset and incident evidence. Installed firmware reads and
  documented native OS IPC remain the existing exceptions.
- Today's MTP session failed with stale object handles; unmount/reopen failed
  to open USB001,018. Working SSH published small deltas. Do not spend an FPS
  experiment window repairing USB unless bulk transfer requires it.
- Host key file `work/handheld/access/ba753efa2015157bd094d405.known_hosts`, SHA
  `c753aa1ef1ffbfda40607c1f7ead044f87c1d998fa072da0bfb1fe527626c4a0`.
  Use sandbox escalation for Podman/LAN access when needed; it works.

### Performance proof and limits

| Strict physical run | Mean FPS | Actual game Hz | Last successful presents, FPS |
|---|---:|---:|---|
| `20261020T054522Z-device-game-cef0e6054103`, 45 s | 30.789563 | 58.202494 | 30.7 / 30.4 / 30.4 |
| `20261020T055546Z-device-game-d644633a8599`, 90 s | 30.467341 | 57.735778 | 30.3 / 30.5 / 30.3 |

Both fixed clocks are 60.002 Hz. Same immutable engine/runtime/dataset/settings;
only duration and owned run paths differ. Actual Veldin, 256×192 scaled640×480,
Reduced0.5/coarse props, AA/shadows/audio off, threads1, normal clocks. Full
2,938-file /4,209,359,527-byte verification in each; no exploratory session.
All measured stalls retained. Raw p99 intervals46.035/48.405ms; this is not a
locked30FPS floor. Actual clock is near the lower 57..63Hz accepted bound.

Both images visually reviewed (Ratchet/ship/robot/world/sky; visibly pixelated),
full503/731-line client logs audited (four established optional-feature/XSETTINGS
warnings, no client errors), server fatal audits empty. Every client/application/
worker exit0/unforced; runtime, memory group, namespace, loop and foreground
cleanup pass. Sampled HWM561.340/561.063MiB; minimum MemAvailable352.395/351.469MiB;
max temperatures71.180/74.015C; worker cgroup peaks432.152/433.512MiB, memory and
memsw failcnt0. This does not establish whole-stack PSS/GPU650MiB, all levels,
audio, broad controls, packaging, long thermal soak or60FPS acceptance.

Original returned artifact tables contain48files but predate remote result.json.
New reusable `device-inventory` retrieves complete final tables/metadata and
both release hashes, then independently checks delayed stable native menu.
Strict45 final inventory `20261020T060526Z-device-inventory-63e95a6b65e3` has
48remainingfiles after exact runtime reclamation. Strict90 pre-cleanup inventory
`20261020T060617Z-device-inventory-10d5b60695a2` has49files; final060804 has48files/
936,151B after reclamation. Complete game/runtime releases have41files/90,516,720B
and13files/362,184B including metadata. All requested content hashes agree.
`access/review-192p-acceptance-20261020.py` reproduces the raw-evidence audit;
`access/192p-acceptance-20261020.json` and each `review-summary.json` record it.

Exploratory scout `20261020T053912Z-device-game-23b355f21d02` measured30.768778FPS,
actual57.694235Hz, late30.3/31.1/30.7 and clean lifecycle/menu. Its cached-input
mode remains target_met=false; it is not substituted for either strict pass.

Previous240p `20261019T045946Z-device-game-84be64778605`:30.120162FPS,
actual57.908011Hz, late29.9/30.0/30.2 FAIL. Previous480p
`20261019T050643Z-device-game-9cc03604c91e`:16.604196FPS, actual33.030808Hz,
late16.8/16.9/16.9 and delayed native-menu FAIL. Preserve the incident's run and
runtime image. Manual recovery does not repair that automatic-lifecycle failure.
The current192p and older240p candidates differ, so do not attribute their small
FPS difference solely to resolution.

### Immutable inputs and process improvements

All engine/runtime candidate IDs below have prefix `work/handheld/`.

| Input | Frozen candidate / proof |
|---|---|
| Current ARM control | `20261019T064236Z-build-8732ef8babfc/candidate`; ABI `20261019T065029Z-abi-a4a6b4778cee` |
| Current runtime | `20261019T064221Z-build-bridge-runtime-05ce9d09af69/candidate`; ARM/FAT `20261019T064251Z-bridge-vm-c68d2caf46fd`; independent verifier `20261019T065123Z-verify-runtime-047a0c8d5c21` |
| Dataset | `20261017T213033Z-device-data-ecc284e49a7d`; ID `2bb9b98383b7ccc84127e5891731463839828945e57772ff156618f8f61c05f0` |
| Current native reference | `20261019T063755Z-vertex-data-render-255ea750bc4c/candidate` |
| Prior deployed ARM | `20261019T045056Z-build-f7f828111e78/candidate`; release `c6bc82a1bc066b4331e2474a65f9489e8bba05238e7aee51ebdac36331b1b6e8` |
| Delta trial base ARM | `20261019T042313Z-build-76e50bbe29d8/candidate`; release `c011170902f190cd5561499e9af89ab51eb84d9cbb8a7db39ab30d285a72bf22` |

Current executable90,262,336B, SHA
`1dbb47383253f4f0dfa9c2bc0dea518e1d1219cc9b6393649e37b1f56fab34e3`.
Engine release `c64a91535847cafec7cae9c13484e0caf43db78a002b27d89c48c9ce907d5555`;
runtime release `c2e64307dafecf01b0a98dd552f2591b2d3ebd6beb1be4e9dd13bbe07e6a9d3c`.
SDK image `f2aedb2030ac03e82d9d5a8d870e361bf39e08db0fec18116df03cf6c7def82d`.
ThinLTO/codegen1/opt3 build took436.842s; no universal build-speed claim.

Renderer: framebuffer cache OFF; continuous updates, sparse palettes, world LOD
cache, CPU staging, empty-buffer skip, framebuffer-state reuse, actor arrays,
billboard cull, single-thread main/GL ON. Parallel poses, whole-system/CPU
instrumentation and transfer-reset skip OFF. Use frozen cfg, not current working
sources, as the settings authority.

- Real ARM decoder `20261020T052744Z-delta-verify-c48415cdf3dc` passes:9,268,074B
  reconstruct/hash-verify139,930,257B in1.084s; base verify0.549s/receive71.037s.
  No publication. Large SSH exec source now compressed/bounded while stdin
  remains the archive stream; owned SD2 argv remains visible.
- Actual engine publication `20261020T053637Z-deploy-f959ecb06c9e` used4,092,911B
  delta /4,216,465B wire /90,509,080B output,38reuse/1copy/1patch, reconstruct1.297s.
  Runtime `20261020T053748Z-deploy-b515be9e9ec7` transferred5,863B. Empty failed
  MTP stage053429 retains metadata only. Immutable bases preserved.
- Cold/warm exploratory sessions053011/053328 took183.693s/0.984s. Session
  `perf-20261020-03d6df2e` expires after2h; boot/media/fileset/metadata/receipt
  changes invalidate it. Never count cached-input measurements as acceptance.
- Separate symbols/strip-unneeded keeps runtime sections unchanged; target ABI
  passed. Do not claim RAM gains from symbol stripping. Dynamic linking was
  investigated; optimized delta publication is the selected initial approach.
- Native192p scene and regular-font text samples reviewed. Three native240p/192p
  samples each gave means334.505/337.898FPS, CV0.526%/1.094%, overlapping samples;
  no useful gain or Mali prediction. Frozen late1200 image matches old reference.
  Comparison `work/process-audit/20261019T063700Z-resolution-comparison.png`.
- Stable `test-quick/job/full --vertex-data-textures` feature selection avoids
  graph churn;14xtask checks and xtaskClippy pass. Warm five-case check0.79s.
  Latest harness `20261020T060225Z-harness-0b19d212c675`:225passed. Strict combined
  engine/game Clippy still reports unchanged baseline chunks/type-complexity
  lints in saves.rs/view_bindings.rs/world_indices.rs; see ARM lint-summary.json.
- User-requested GPT-6 Luna xhigh audit complete at
  `work/process-audit/20261019T053144Z/`. The tracked review preserves conclusions.
  Actual build/test/dependency work remains container-only.

### Exact cleanup and next action

Today's completed/retrieved/SHA-verified cleanup runs:
`20261020T052355Z-archive-cleanup-a9937e6e55ca` (published39,962,861B stage),
`052355Z-runtime-copy-cleanup-09528194f878` (old successful045946),
`054455Z-runtime-copy-cleanup-b72434ab95bf` (exploratory scout),
`055407Z-runtime-copy-cleanup-61ca6bfa4408` (strict45), and
`060639Z-runtime-copy-cleanup-5bb8b901cc38` (strict90). Prefix20261020T on short IDs.
Each runtime copy55,398,400B. Four receipts per cleanup retrieved/hash-verified;
exact paths/journals retained. Host backup remains
`20261017T061421Z-fetch-runtime-adeec2ca0a1f/inputs/weston_pkg_0.2.squashfs`, SHA
`0bccaeebc11296bb1fe4278c9677cb82965c5a04bcd63745fa09d78228bc1a93`.
Only duplicate transport/runtime files were removed; shared releases, all logs,
captures, metadata, dataset and user content stay. Final060804 inventory/status
above is authoritative after the final cleanup.

Next60FPS experiment: retain the accepted candidate as control, measure
CPU/driver/render overlap and threading with per-run knobs before rebuilding
for another small source optimization. State hypothesis and stop condition,
qualify correctness/visuals locally, then compare matched repeated physical
exploratory samples; selected improvements still require strict confirmation.
Do not infer A53/Mali performance from native Radeon or VM/software GLES rates.
Remaining controls/audio/packaging and whole-stack memory acceptance stay open.

The [archived handheld timeline](codex-handoff-history-2026-10-19.md) preserves
older evidence. Keep this handoff concise and replace current state instead of
prepending another chronological snapshot.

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
