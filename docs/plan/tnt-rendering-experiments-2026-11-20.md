# TNT rendering experiments, 20 November 2026

## What was tested

The control includes the child-spark reduction from the [previous native measurement](umbris-fences-tnt-2026-11-16.md). A single experimental executable selects each renderer with `RC_TNT_LAB`. The experiments affect how particles are drawn. The game still computes the crate fuse, chain reaction, damage, loot and particle simulation.

Both fixtures run at 640×480, with reduced geometry and game audio enabled. Local rendering used OpenGL ES 3.2 on the Radeon 760M. The local validation display has no audio output device. The scripted hit lands at game tick 481. An identical run without that hit leaves the targeted TNT intact at the capture frame.

| Scene | Target | What the camera sees |
| --- | --- | --- |
| Novalis | Crate 549 | A single TNT blast at wrench range. The camera looks from the open side of the platform, with Ratchet, loot and enemies visible. |
| Umbris | Crate 321 | A six-crate stack between the fences. The later capture shows the smoke after the large explosion shells fade. |

## Image and workload evidence

| Experiment | Observation |
| --- | --- |
| Trim transparent sprite margins | On both first blast captures, rectangular and octagonal geometry changed at most two levels in any 8-bit color channel. The octagon increases the mesh from two to six triangles per sprite. |
| Stream instanced sprites | Exact-count indexed draws use one shared quad and one 48-byte record per sprite. The two blast captures match their controls pixel for pixel. |
| Half-resolution smoke | The longest consecutive group of eligible normal-blend smoke renders into a 320×240 target against conservative scene depth. Other sprites retain their original order and resolution. At tick 501 on Umbris, 230 of 399 normal sprites qualified. In the later Umbris capture, 9.2% of pixels changed, but only 0.03% changed by more than 8 color levels. Omitting the smoke entirely changed 7.0% of pixels by that amount. |
| Merge nearby secondary sparks | At tick 500 the merge combined 32 Umbris sprites and three Novalis sprites. The first Umbris blast capture changed in 0.53% of pixels. Only nearly coincident additive children can merge. |

The first half-resolution shader failed to compile on GLES. The working version reads depth as an unfilterable float texture and combines smoke compositing with the following effects pass. Failed runs and the obstructed first Novalis camera are excluded.

## Normal-clock results

Numbers are milliseconds per rendered frame during the explosion. The 95th percentile uses the nearest ordered sample. A separate pass repeats the two leading candidates in reverse order, then repeats the control. All measured runs advanced the game at approximately 60 ticks per second.

| Mode | Umbris mean / p95 | Novalis mean / p95 | Umbris repeat mean / p95 |
| --- | ---: | ---: | ---: |
| Installed settings | 3.084 / 5.266 | 3.118 / 5.143 | 3.068 / 5.204 |
| Rectangle crop | 3.029 / 5.311 | 3.022 / 5.213 | 3.052 / 5.130 |
| Octagonal crop | 3.078 / 5.144 | 3.074 / 5.183 | — |
| Instance stream | 3.067 / 5.308 | 3.144 / 5.235 | — |
| Half-resolution smoke | 3.237 / 5.492 | 3.089 / 5.175 | — |
| Merged sparks | 3.034 / 5.145 | 3.059 / 5.128 | 3.055 / 5.246 |
| Smoke omitted (diagnostic only) | 3.073 / 5.214 | — | — |

The rectangle and merge reduced the mean slightly in both Umbris comparisons. Their p95 ranking against control reversed between runs. The depth-tested half-resolution pass increased both mean and p95 on Umbris. Even omitting the eligible smoke entirely bought only about 0.01 ms in the first Umbris mean on this GPU. The scope of that diagnostic is normal-blend smoke. The blast includes additive sprites, explosion geometry and other work.

The desktop results initially favored testing the rectangular crop and instancing first on Mali. All modes were available in the same ARM binary, so the native comparison also exercised the half-resolution pass that had regressed on desktop.

## Native handheld experiment

On 20 November the RG40XX H reconnected at 192.0.2.6. One ARM executable on mounted SD2 supplied every test mode. MuOS launched both gameplay fixtures with the native 640×480 Mali-G31 GLES renderer, audio enabled, and isolated test sessions. Each result records frame intervals alongside the simulation counter. Timing screenshots show the scene after the explosion.

The numbers below cover the 75 simulation ticks around the scripted hit, excluding level loading and the post-blast screenshot. Each update interval is labeled with the game counter sampled at its end. The duration for 75 ticks interpolates the two endpoints between samples. The final two columns cover the entire 10-second window. Actual game ticks/s comes from the game counter. The runtime’s fixed scheduler can advance faster than the game during overload.

| Scene | Mode | Run | Mean ms | p95 ms | Worst ms | Seconds for 75 game ticks | Whole-run FPS | Actual ticks/s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Umbris | Control | 1 | 61.55 | 132.65 | 133.37 | 1.929 | 28.30 | 55.80 |
| Umbris | Rectangle | 1 | 59.76 | 123.85 | 128.38 | 1.756 | 28.92 | 56.94 |
| Umbris | Octagon | 1 | 59.76 | 130.26 | 133.16 | 1.835 | 28.71 | 56.43 |
| Umbris | Instanced | 1 | 63.36 | 119.09 | 132.68 | 1.797 | 28.44 | 56.37 |
| Umbris | Merged sparks | 1 | 61.30 | 118.29 | 131.46 | 1.825 | 27.92 | 56.34 |
| Umbris | Half-resolution smoke | 1 | 54.50 | 101.33 | 102.88 | 1.618 | 28.25 | 57.89 |
| Umbris | Eligible smoke omitted | 1 | 49.99 | 84.84 | 99.39 | 1.498 | 29.84 | 58.58 |
| Umbris | Control | 2 | 61.79 | 130.81 | 132.79 | 1.820 | 27.99 | 56.57 |
| Umbris | Rectangle | 2 | 57.41 | 115.90 | 142.90 | 1.825 | 29.69 | 56.49 |
| Umbris | Half-resolution smoke | 2 | 55.27 | 103.05 | 105.15 | 1.618 | 28.48 | 57.75 |
| Novalis | Control | 1 | 40.16 | 52.83 | 54.45 | 1.258 | 33.55 | 60.01 |
| Novalis | Rectangle | 1 | 41.02 | 54.65 | 56.42 | 1.271 | 33.57 | 59.95 |
| Novalis | Instanced | 1 | 40.22 | 50.14 | 64.08 | 1.265 | 33.26 | 59.93 |
| Novalis | Half-resolution smoke | 1 | 41.52 | 63.98 | 66.86 | 1.306 | 33.00 | 59.69 |

**Decision.** Keep half-resolution smoke as the candidate for large chain reactions. Across both Umbris pairs, it took roughly 28–31 ms off the 95th-percentile frame, and the same 75 game ticks finished in 1.62 s instead of 1.82–1.93 s. Average blast frame time improved by 11% but remained around 55 ms, above the 33.3 ms budget for 30 FPS. Audio was enabled in all cases. The engine reported six sound plays on Umbris and 47–49 on Novalis, with occasional underruns and zero reported dropped output frames. This was an automated test. Audible quality was not assessed.

The single Novalis crate gave a different result. In one pair, half-resolution smoke raised p95 from 52.83 to 63.98 ms. The test selects a run of at least 16 eligible sprites when at least 96 particles are visible, which lets ambient particles help trigger it. The next experiment should gate the pass on the projected screen area of the smoke it would actually draw. This can target the large Umbris plume and keep the ordinary draw for smaller explosions.

Rectangle cropping lowered the Umbris mean in both runs, but its repeated worst frame reached 142.90 ms. Instancing, octagons, and merging did not materially reduce the worst frame. Omitting all eligible normal-blend smoke brought the Umbris mean to 49.99 ms. Other effects still matter, including additive dust and explosion geometry. The difference between the desktop and Mali results shows why local timing alone could not select the winner.

Matched frame-545 captures on Mali both show suspended debris and the late gray smoke plume between the fences. The half-resolution pass changes the shading of the smoke over the ground. Both requested the same rendered frame. Readback completed one gameplay tick apart, so the pixel comparison includes that uncertainty. [Control capture](../../work/tnt-lab-20261120/shader-cache-tnt-lab-20261120-control-chain-1-frame545-level07-firstuse/frame.png) · [Half-resolution capture](../../work/tnt-lab-20261120/shader-cache-tnt-lab-20261120-half-chain-1-frame545-level07-firstuse/frame.png) · [Native frame-time plot](../../work/tnt-lab-20261120/native-umbris-frame-times.png)

The game selected in Ports remained 738b2. The oldest game backup, 1bd16, was retired through its deployment receipt before publishing experimental release 60817cc5. The recorded wire transfer was 10,748,381 bytes. Temporary delta files used RAM and were cleaned. Deployment receipt `work/handheld/20261120T080019Z-deploy-8175bcaaa3cd/deployment.json`. Retirement receipt `work/handheld/20261120T080000Z-guarded-retention-47f529ce5de7/cleanup-receipt.json`.

All 14 timed runs and both visual captures exited unforced with clean application and runtime results. All 16 owned run directories and the separate upload-stage directory have been removed from SD2. Final stage cleanup receipt is `work/handheld/20261120T082133Z-guarded-retention-a12ee28bbc4a/cleanup-receipt.json`. The final menu was `muxfrontend launcher`, with 20,996,227,072 bytes free on SD2 and an empty lab run directory. Under `/mnt/sdcard/rerac/lab/releases/`, the three game releases are the active experiment `sha256-60817cc5…`, the selected playable `sha256-738b2d88…`, and backup `sha256-e1e5fb8b…`. The two existing support releases are retained. The exact test, release and cleanup paths are in the [host inventory](../../work/tnt-lab-20261120/native-inventory.json).

## Reproduction

The host evidence is in `work/tnt-lab-20261120/`. The camera positions and scripted hits are in `native-fixtures.json`. Use `run.py` for the fixed-frame captures, `perf.py` for normal-clock runs, and `analyze.py` for event timing. The event metric covers game ticks 481–555. Each measured interval carries its actual game counter in `performance.json`. The program waits for ready pipelines and warms up for five seconds before starting the 10-second measurement.

The valid local executable is `candidate-v2/rerac` with SHA-256 `d5aadc339a47ef84e95b98f062465794d7f4caf7d5717095e6b0ad65c6dd26f7`. The ARM build receipt is `work/handheld/20261120T072644Z-build-10cb656417cc/result.json`. Its host-side delta archive against the installed 738b2 release is 10,610,865 bytes. The [tested source patch](../../tools/handheld/probes/tnt-rendering.patch) is kept separate from the default renderer. Apply it with `git apply tools/handheld/probes/tnt-rendering.patch` on the working tree containing the earlier loading, fence and child-spark changes. The frozen ARM candidate can run every mode without recompilation.
