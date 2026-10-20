# RG40XX H: first sustained >30 FPS feasibility result

On 2026-10-20, the physical RG40XX H passed the current >30 FPS feasibility
protocol in a 45-second run and a 90-second confirmation of the same immutable
engine/runtime/settings. **60 FPS remains the optimization target.** These
results establish one Veldin workload, not a locked 30 FPS floor or all-level,
audio, complete memory-budget or finished-port acceptance.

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
physical experiments, then confirm promising changes through the full protocol.
Do not mix native and handheld GPU measurements, or deploy during measurement.
The next experiment should measure CPU/driver/render overlap and threading
before another micro-optimization cycle. Resolution reduction alone has not
established a path to 60 FPS; the current result has limited margin. Preserve
this candidate as the control and use matched repeated samples to assess gains.
