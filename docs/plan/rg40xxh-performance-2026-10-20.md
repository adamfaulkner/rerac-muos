# RG40XX H: first sustained >30 FPS feasibility result

**Kerwan/Metropolis update, 2026-11-02:** A 15-second physical level-03
exploratory run with shrub meshes and billboards disabled measured **32.459
FPS**, late present windows **32.3/32.3/32.6 FPS**, and **59.919 actual game
ticks/s**. The same game executable with shrubs enabled previously measured
30.032 FPS, late 30.0/30.0/30.1, and 58.399 actual ticks/s. The tested image
retains the large trees and overhead greenery but loses small side foliage;
other levels can lose different decorative props. The run used Reduced detail,
internal 256×192, direct present, and disabled AA, shadows, water, moby metal
and audio. Peak worker cgroup was 509,784,064 of 629,145,600 bytes with no
failures and clean teardown. Successful presents measure calls, not scanout.
The experimental shrub switch is opt-in and not an in-game setting. Evidence:
`work/handheld/20261102T162434Z-device-game-7ee3a37d71c0`; the current handoff
records the runtime, option and exact limitations. This is one scene and one
short run, not an all-level or audio-enabled performance claim.

On 2026-10-20, the physical RG40XX H passed the current >30 FPS feasibility
protocol in a 45-second run and a 90-second confirmation of the same immutable
engine/runtime/settings. **60 FPS remains the optimization target.** These
results establish one Veldin workload, not a locked 30 FPS floor or all-level,
audio, complete memory-budget or finished-port acceptance.

An independent 45-second level-01 **Novalis** run later the same day measured
17.744 FPS under the same engine, runtime and quality settings. Earlier versions
of this report incorrectly called it Kerwan/Metropolis. Kerwan is level 03.
See the current handoff for the later actual Kerwan measurement.

## Workload and results

Stock muOS 2601.0, Cortex-A53/Mali-G31, real GLES 3.2 with zero vertex storage
buffers. Direct boot into level 0, normal game time, internal 256×192 scaled to
the 640×480 display, Reduced detail 0.5/coarse props, AA/shadows/audio off, one
task-pool thread. Continuous window updates and the existing single-threaded
main/GL paths remain enabled. Settings, saves and engine cache are disabled.
Both acceptance runs freshly hash all 2,938 dataset files; neither uses the
exploratory metadata cache. Every interval inside the measurement is retained.
Pipeline preparation and the fixed five-second warmup precede measurement.

| Physical measurement | 45-second run | 90-second confirmation |
|---|---:|---:|
| Measured duration, s | 45.015 | 90.031 |
| Mean frame rate, FPS | 30.790 | 30.467 |
| Fixed-schedule clock, Hz | 60.002 | 60.002 |
| Actual `Game::counter`, Hz | 58.202 | 57.736 |
| Last three successful HAL-present windows, FPS | 30.7 / 30.4 / 30.4 | 30.3 / 30.5 / 30.3 |
| Frame interval p99, ms | 46.035 | 48.405 |
| Sampled process HWM, MiB | 561.340 | 561.063 |
| Minimum sampled MemAvailable, MiB | 352.395 | 351.469 |
| Maximum sampled temperature, °C | 71.180 | 74.015 |

The established gate is mean >30 FPS, fixed and actual clocks both 57..63 Hz,
and each of the final three successful present windows >30 FPS. It also requires
scene/log review, memory headroom, unforced lifecycle cleanup, exact storage
inventory and an independently stable delayed native-menu return. Both runs
pass. The actual game clock is close to the lower accepted bound; this is not
a claim of perfect 60 Hz simulation. Early/slow presentation windows and frame
stalls remain in the raw reports. Successful HAL calls do not measure physical
scanout cadence.

Both actual captures were visually reviewed: Ratchet, ship, robot and Veldin's
world/sky are present, with visible low-resolution softness/pixelation. Native
192p and 240p regular-font HUD samples were also reviewed earlier. The complete
503/731-line client logs have the four established optional-feature/XSETTINGS
warnings and no client graphics errors; server audits contain no fatal errors.
All client/application/worker exits are zero and unforced. Memory groups, owned
runtime/namespace/loop resources and native foreground ownership are released.
Cgroup memory and memory+swap fail counts are zero; these worker measurements
do not establish the provisional 650-MiB whole-stack PSS/GPU budget.

## Immutable evidence and device storage

Host evidence is under `work/handheld/`:

| Evidence | Run |
|---|---|
| Engine candidate | `20261019T064236Z-build-8732ef8babfc/candidate` |
| Runtime candidate | `20261019T064221Z-build-bridge-runtime-05ce9d09af69/candidate` |
| Runtime ARM/FAT qualification | `20261019T064251Z-bridge-vm-c68d2caf46fd` |
| Dataset publication | `20261017T213033Z-device-data-ecc284e49a7d` |
| Strict 45-second result | `20261020T054522Z-device-game-cef0e6054103` |
| Strict 90-second result | `20261020T055546Z-device-game-d644633a8599` |
| Final 45-second inventory/menu proof | `20261020T060526Z-device-inventory-63e95a6b65e3` |
| Final 90-second inventory/menu proof before reclamation | `20261020T060617Z-device-inventory-10d5b60695a2` |
| Exact final runtime-copy reclamation | `20261020T060639Z-runtime-copy-cleanup-5bb8b901cc38` |
| Final post-cleanup inventory/stable-menu proof | `20261020T060804Z-device-inventory-ee632620e2bd` |

The engine executable is 90,262,336 bytes, SHA-256
`1dbb47383253f4f0dfa9c2bc0dea518e1d1219cc9b6393649e37b1f56fab34e3`.
Game release is `c64a91535847cafec7cae9c13484e0caf43db78a002b27d89c48c9ce907d5555`;
runtime release is `c2e64307dafecf01b0a98dd552f2591b2d3ebd6beb1be4e9dd13bbe07e6a9d3c`.
Both complete release file tables match in both runs. Requests differ only in
run paths/identity and measurement duration. Raw timing, actual-clock/present,
observer, full logs, captures, lifecycle receipts and `review-summary.json`
are retained per run. `access/192p-acceptance-20261020.json` records the combined
audit and `access/review-192p-acceptance-20261020.py` reproduces its checks.

All task reads/writes use SD2 (`/mnt/sdcard/rerac/`), apart from documented OS
IPC and installed read-only firmware/runtime inputs. Exact inventories include
the final remote `result.json`, plus both releases and their retrieved/hash-checked
metadata. After collection and independent menu proof, only each finished run's
55,398,400-byte duplicate runtime image was removed against the preserved host
backup. Cleanup receipts identify each exact path. Logs, captures, metadata,
shared releases, dataset, user files and saves are retained. Screensaver remains 0.
Final post-cleanup inventory has48run files/936,151B, with135,561,216Bfree on SD2;
the storage ledger records294lab runs/87releases. Same-boot delayed native-menu
observations still pass with no owned processes or loops.

## Reproduction and next optimization

Use the existing cross/device lab, with the immutable releases already deployed:

```sh
podman exec -e RC_EXTRACTED=/game-data -e RC_SETTINGS_FILE=0 -e RC_SAVE_DIR=0 -e RC_CACHE=0 \
  rerac-handheld-device cargo xtask test-handheld device-game \
  --candidate work/handheld/20261019T064236Z-build-8732ef8babfc/candidate \
  --runtime-candidate work/handheld/20261019T064221Z-build-bridge-runtime-05ce9d09af69/candidate \
  --reference work/handheld/20261019T064251Z-bridge-vm-c68d2caf46fd \
  --data-reference work/handheld/20261017T213033Z-device-data-ecc284e49a7d \
  --level 0 --performance-seconds 90 --render-height 192 \
  --disable-aa --disable-shadows --threads 1
```

Follow the [iteration workflow](../workflows/handheld-iteration.md): screen
correctness/visual changes locally, use metadata reuse only for exploratory
physical experiments, then confirm promising changes with the normal-clock
presentation, game-speed, and lifecycle protocol. Reuse the established dataset
verification receipt through the metadata-only session; do not rehash the full
dataset as part of this optimization loop.
Do not mix native and handheld GPU measurements, or deploy during measurement.
The next experiment should measure CPU/driver/render overlap and threading
before another micro-optimization cycle. Resolution reduction alone has not
established a path to 60 FPS; the current result has limited margin. Preserve
this candidate as the control and use matched repeated samples to assess gains.

## Cross-level check: Novalis (previously mislabeled Kerwan)

All “Kerwan” labels in the historical comparison below refer to the level-01
Novalis run, not Kerwan. The original numbers and artifact IDs are retained.

The frozen native GLES candidate screened Kerwan as a heavier scene before the
physical run: 1,004 terrain fragments, 237 textures and 61,919 LOD-0 terrain
triangles loaded, versus Veldin's 460, 124 and 24,520. Its local 15-second
run measured 241.149 FPS against Veldin's 340.035 FPS with the same candidate
and settings. These native figures selected the workload; they did not predict
Mali performance.

The physical level-1 run used the exact Veldin ARM engine/runtime, dataset and
192p/Reduced, AA/shadows/audio-off, one-thread, 45-second normal-clock settings.
It used a different boot and a different scene; the numbers describe these two
direct-boot traces, not all locations in either level.

| Physical 45-second trace | Veldin | Kerwan |
|---|---:|---:|
| Mean successful presents, FPS | 30.790 | 17.744 |
| Actual `Game::counter`, Hz | 58.202 | 35.487 |
| Last three present windows, FPS | 30.7 / 30.4 / 30.4 | 17.0 / 17.9 / 18.3 |
| Frame interval p99, ms | 46.035 | 67.483 |
| Sampled process HWM, MiB | 561.340 | 710.207 |
| Minimum sampled MemAvailable, MiB | 352.395 | 230.363 |
| Worker cgroup peak, MiB | 432.152 | 549.082 |

Kerwan is 42.4% below Veldin's measured FPS and misses both the >30 FPS
presentation gate and normal game-speed gate. The 600-MiB worker cgroup recorded
no memory or memory+swap limit failures. The lower sampled device temperature
(68.345°C versus 71.180°C) does not suggest a thermal explanation for the gap;
these samples alone cannot identify the limiting renderer stage. The captured
640×480 image was visually reviewed: Ratchet, Kerwan vegetation, geometry and
effects are present. The full client log has no graphics errors; the application
and workers exited normally, and the delayed muOS native menu check passed.

Evidence: `work/handheld/20261020T183418Z-device-game-ee8cb886ecc6` (physical
run), `20261020T182531Z-vertex-data-render-8e4158e3af0f` (native screen),
`20261020T184258Z-runtime-copy-cleanup-760d3e8344f6` (single exact duplicate
runtime removed), and `20261020T184313Z-device-inventory-0023da789b7a`
(post-cleanup 48-file run inventory, both releases and stable native menu).
All device files remain organized under `/mnt/sdcard/rerac/`; game data, releases,
run logs/capture, user files and saves were preserved. The strict physical run
spent 181.669 seconds rehashing the complete dataset. This was unnecessary for
an exploratory area comparison. The later
[Kerwan operating model](../workflows/kerwan-optimization-loop.md) requires
metadata-only reuse for subsequent area sweeps, without timed expiry or
repeat full verification.
