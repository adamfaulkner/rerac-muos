## Save states and GLES 3.1 release installed, December 11

Ports selects the SD2 lab release `38f6daaf8ad2e8da1b9364495571988b9af9749d78c28719d54443d1d2dd83db`
with executable SHA-256 `921360ea3686456b5775d652aed3452e6ae6a8da4a296c91cbdfbf4e9e043e8e`.
The previous `58d99ac7fbde` release remains available. The installation,
preceding selection and trainer-retirement receipts are in
`work/handheld/20261211T071315Z-workflow-install-e926c008f1fa/`.
Four on-device training passes and the optimized build are recorded in
`work/handheld/20261211T062313Z-workflow-production-038ae321add9/`.
The optimized build used eight engine code-generation units after the host
ran out of memory with one unit.

The Novalis installation smoke averaged 29.1 FPS with a 47.9 ms p95 frame
time and no visual flags. The Mali driver reported ES 3.2 for the ES 3.1
context request. Local Mesa QA exercised an actual ES 3.1 context, including
4× MSAA and persistent same-planet and cross-planet restores. The local
report and independent installation verification are in `work/save-state-qa/`.

The first Ports slot in `/mnt/sdcard/rerac/port/memcard/BASCUS-97199RATCHET/`
contains Ultra Nanotech and the Hoven Infobot. The original is saved alongside
it as `save0.pre-orxon-20261210.bin`. Both save hashes matched after installation.

## H700 framebuffer pacing trade-off awaiting handheld playtest

Commit `888bed1` introduced four-buffer pacing in the H700 runtime. In
post-opening Batalia, p5 FPS rose from 19.0 to 21.5 and p99 frame time fell
from 55.9 to 49.3 ms. In the separate timing runs, median swap-to-pan delay
rose from 58 ms to 72–84 ms. That timer covers EGL swap entry through the
framebuffer flip. How the trade-off feels during camera turns and aiming is
pending a handheld playtest. [Full pacing results](../plan/framebuffer-flip-experiments-2026-11-12.md#wait-before-reusing-the-next-window-buffer-december-3)

The December 3 validation used isolated launches. For a playtest comparison,
use the same game build and fixed Ports preset with the stock two-buffer
runtime and the four-buffer runtime. The controller
logs `H700 framebuffer pacing uses four slots` when pacing is active. The
[runtime launch policy](../../crates/rc-engine/handheld/launch.py) selects the
mode. The [framebuffer worker](../../crates/rc-engine/handheld/fb_pan.c) controls
queue depth and waits before window buffer reuse.

## Batalia five-frame trials, December 3

The paced and prop-batched 640×480 control trace covered post-opening
gameplay. The five longest engine frames measured 70.3, 60.5, 58.5, 57.8 and
57.5 ms in the diagnostic run. In these hitches, the main thread spent
18–30 ms off-CPU between entering render extraction and handing off the
next frame. Several long GLES texture uploads spent most of their elapsed
time off-CPU.

Full palette uploads, PBO staging, pinning main and render to separate
cores, and raising the pan worker priority each ran twice against three
interleaved controls. The control led on the mean of the five longest
engine frames and on p5 FPS. The reports, profiles, and cleanup receipts
are in `work/handheld/worst-five-20261203/`. The receipts list the temporary
overlay under `/mnt/sdcard/rerac/lab/sync/worst-five-20261203/`, the exact
release and upload paths, and the existing Ports selection.

## Actor texture upload benchmarks, December 3

The compact actor-detail record and visibility-aware upload trials are
preserved in the isolated checkout at
`work/handheld/actor-lod-writes-resumed-20261203/source`.
Across 18 matched H700 planets, compact cut actor-detail texture bytes
per second by 53.2% and improved median p5 by 0.17 FPS. Skipping hidden
updates cut texture calls per second by 28.8% and improved median p5
by 0.11 FPS. Both raised p5 in 14 scenes. The six post-opening Batalia
replays clustered near 21.4 FPS at p5. The local GLES sweep and
all comparisons are recorded in the trial directory.

The trial release `sha256-109c91126417b69fb3d1162d87edf43d08ab9280a51f7caa2460e768570998e9`
was retired from `/mnt/sdcard/rerac/lab/releases/`. The cleanup receipts
also cover `/mnt/sdcard/rerac/lab/sync/actor-lod-writes-resumed-20261203`,
`/mnt/sdcard/rerac/lab/runs/20261203T162058Z-deploy-c60de81bec7f`,
and the per-run wrappers under `/mnt/sdcard/rerac/lab/runs/shader-cache-actor-lod-*`.
The before and after receipts match for the existing Ports selection and backup.

## GLES call profiling and GPU texture patch trial, December 3

The call profiler records wall time in each GL and EGL call site on the
presenting thread. Build with `RERAC_BUILD_GLES_CALL_PROFILE=1` and set
`WGPU_GLES_CALL_PROFILE=1` in the isolated replay. Use
`python3 -B tools/handheld/gles_call_profile.py last-game.log` to rank calls
for typical frames and the slowest 5% and 10% of present intervals.

Two 30-second post-opening Batalia profiles recorded 819 and 816 present
intervals. `tex_sub_image_2d` averaged 6.97–7.10 ms per frame and
16.24–18.75 ms in the slowest 5%. Instanced draws averaged about
3.94 ms per frame. The times include time waiting inside the driver.
Evidence and retirement receipts are in
`work/handheld/gles-call-profile-20261203-complete/`. The temporary SD2
release `sha256-dc63db2244859603e5193495e5094d084c297f21b9af3acf5e8348a3fe6303a0`
and deploy/stage wrappers `20261203T032203Z-deploy-6891b90faa9c` and
`20261203T032147Z-deploy-stage-07337bc42874` were retired.

Drawing sparse actor texture changes as GPU points passed exact GLES
integer readback. In the two interleaved Batalia controls, p5 measured
20.11 and 19.26 FPS. The GPU patch runs measured 18.91 and 18.60 FPS.
A separate driver context trace reproduced the slowdown. The detailed
reports are in `work/handheld/actor-texture-patch-20261203/` and
`work/handheld/actor-texture-patch-context-20261203/`. Their receipts
record retirement of release
`sha256-aa0fc892e3b47746b20821ab0c7f2331df8d162896bb1d732cc9ed442aa5e440`,
the deploy and stage wrappers, and the context preload at
`/mnt/sdcard/rerac/lab/sync/actor-patch-context-20261203/texture_context.so`.

## Batalia actor texture wait follow-up, December 3

The actor detail texture rotation trial ran through isolated overlays
and was retired after the Batalia measurements. The Port uses a single
actor detail texture.

In the lighter trace, all 166 GLES uploads lasting at least 2 ms had a
pending fence covering their prior sampling draw. Most elapsed time was
in a driver condition wait. In 415 pairs with the unread LOD texture
updated first, zero spare writes reached 2 ms and 18 writes to the
rendered texture did. The calls used identical sparse bytes and
rectangles. This ties the sampled LOD waits to the rendered destination.

An idle and up-to-date spare cut eligible upload p95 from 1.56 to
0.22 ms. Only 49 of 1,631 rotation updates qualified. Engine p5 FPS was
21.15 on one backing and 20.98 with conditional rotation. Controls and
trials passed an exact GPU texture readback after measurement. The
roughly 100 ms spike from the early sampler probe disappeared when
inspection was moved outside the timed window.

The reports, replay recipes, captures and cleanup receipts are in
`work/handheld/texture-waits-20261203/`. The owned SD2 overlay was under
`/mnt/sdcard/rerac/lab/sync/texture-waits-20261203/`. The release and
upload receipts record the exact staging paths. The work is uncommitted.

## Current RG40XX H camera release — 2026-11-27 UTC

Ports selects `/mnt/sdcard/rerac/lab/releases/sha256-45278da3e24cd377d14c0d490078faa4d514a4df8e6fa9ad8181b8123043898b/rerac.aarch64`.
The executable SHA-256 is `1fdcd79ea43d5116c0865d27123ae6304469318680a41949ef7f9a83a692afe9`.
The release uses fresh handheld PGO and the fixed 640×480 Ports preset
with anti-aliasing off.

Across five uninterrupted gameplay routes, the full profile measured
17.6–29.9 ms per frame in fixed updates and 10.7–13.7 ms in GLES driver
submission, which can overlap. The actor scheduler accounted for 8.3–13.0 ms
within fixed updates. The retained change checks actor focus records inside
the camera's collision query and preserves pose-cache order. Camera
preparation fell from 0.159–0.646 to 0.014–0.033 ms per simulation tick.
The VU trigonometry and bolt update trial was reverted after its mixed
console results.

The final release improved lower-quartile FPS on four of five routes,
with a median gain of 0.55 FPS. Kerwan gained 2.52 FPS and Kalebo III
gained 1.55. The separate Batalia gameplay replay averaged 27.2 FPS.
The Novalis installation smoke had zero visual flags and averaged 27.9 FPS.

Evidence and final SD2 inventory are under
`work/handheld/latency-aa-off-20261127/`. The PGO build and install receipts
are in `work/handheld/20261127T201130Z-workflow-production-0101f329a4b4/`
and `work/handheld/20261127T205515Z-workflow-install-79a4f06c1edc/`.
Installation reused the staged release and copied zero runtime bytes.
The temporary trainer and both trials were retired. The previous
`0a26b028bf2e` release and the SD2 memory card are retained.

## Previous RG40XX H release — 2026-11-27 UTC

Ports selected `/mnt/sdcard/rerac/lab/releases/sha256-0a26b028bf2e71b75ddc47b25577633c3fdb0e5f6eca51fce142f3cf15250f68/rerac.aarch64`.
Its SHA-256 is `d967d6d9d4ef20974a4b0f87bea1b7c03b423ad5354ab5239079f7e1536b202c`.
The compiled 640×480 preset fixes anti-aliasing to Off in Ports and the
handheld suites. The release used fresh on-device PGO from Novalis, Umbris,
Rilgar, and Pokitaru. The Novalis installation smoke confirmed AA Off and
showed no visual flags. It averaged 27.7 FPS with a 51.6 ms p95 frame time.

The production manifest, installation receipt, and trainer retirement receipt
are under `work/handheld/20261127T182127Z-workflow-production-8ebf9424ac6d/`,
`work/handheld/20261127T185901Z-workflow-install-7580b01da52d/`, and
`work/handheld/20261127T185857Z-retire-disposable-release-070df9baea88/`.
The installer kept the existing SD2 memory card and runtime.

## Previous RG40XX H release and profiling — 2026-11-26 UTC

Ports selects `/mnt/sdcard/rerac/lab/releases/sha256-9ba044077f1d44ba7d53c75f6c8635e90fbfdbe60b007e204dc446d6a4217d35/rerac.aarch64`.
The executable SHA-256 is `2f8d7ec3b27f997337dc972f933e6492380f44e2c08f362e560c46dce17e36fd`.
Source `9a01667` restores detailed simulation timings in full profiles. The build
used profiles from four on-device training passes. The optimized executable passed
ARM ABI checks, a seven-planet render sweep and the Novalis installation smoke at
the fixed 640×480, 4× MSAA Ports preset.

Fixed updates took 17–35 ms per frame and GLES driver submission took 9–26 ms
across the seven routes. The bounding-sphere cache and rotating sparse actor
palette were reverted after the lightweight comparisons failed to show a
repeatable lower-quartile frame rate gain. Use the [handheld test skill](../../.agents/skills/rerac-handheld-tests/SKILL.md)
for matching light comparisons and full diagnostics.

Host evidence is under `work/handheld/latency-20261126/`. `sd2-inventory.json`
records the selected release, two backups, the reused runtime image, retained
run directories and retired paths. `final-install.log` points to the installation
receipt. The install reused the published binary and copied zero runtime bytes.

## Handheld TNT experiments complete — 2026-11-20

On the RG40XX H, half-resolution smoke reduced the Umbris six-crate p95 from 131–133 ms to 101–103 ms in two matched pairs. On the single Novalis crate the same mode raised p95 from 53 to 64 ms. Keep it experimental pending a screen-coverage threshold. The Ports selection remains 738b2. The test build 60817cc5 remains on SD2 alongside 738b2 and backup e1e5. All 16 run directories and deployment staging were cleaned, and muOS returned to its launcher. The [report, measured frame times, fixed-frame comparisons and cleanup receipts](../plan/tnt-rendering-experiments-2026-11-20.md) include the tested source patch and frozen executable location.

## Umbris fence fix and reduced TNT spikes installed — 2026-11-16

[Results, reproduction and receipts](../plan/umbris-fences-tnt-2026-11-16.md).
Ports → ReRAC selects738b2d887991771b5434c8b2034d025943bd135deb5d420ae9ca8f517cd7d924;
executable326338e53178f7e7a1b809416bdcfd486e14f9d6940e0c803bda206d700b5e7b.
Umbris07 classes236(posts)/237(barbedwire) now survive foliage omission in both
mesh paths and distant billboard generation. Exact local/native views confirm
fences restored; adjacent walls remain visible without broader shrub restoration.
Prior horizontal-surface audit missed vertical barriers; empty samples were not
proof of absent collision.

TNT stalls here are recurring particle drawing, not missing shader binaries.
Native cached two-stack fixture peaks1547particles. Serialized stride4 particle
profile has23.210ms completionwait (not normal GPUtiming). Render-only stable
half-selection of additive type11 child sprites preserves roots/depth writers,
other effects, FLAG_DRAWN, simulation/RNG/damage/audio. Shared schema27 profile
now enables reduce_child_sparks; explicit RC_REDUCE_CHILD_SPARKS0 disables it.
Matched native off/on:35.02/35.26FPS, p9981.32/66.07ms,max100.68/71.46ms,
59.66/60.00actualticks/s. AverageFPSflat; spikes reduced, NOT eliminated. Remaining
71ms frame and other explosion views remain optimization targets, no locked30FPS
claim. No cache identity change or all-planet sweep was needed.

Local protectiontest1/profiletests4/build/captures pass. ARMbuild342.96s:
work/handheld/20261116T062531Z-build-8ac73453bbac. Host-only config-enabled
variant shares identical executable; deployed once via6,914,475-byte delta.
Evidence/helpers: work/umbris-tnt-20261116/; install-receipt.json and before/after
snapshots show settings/brightness preserved, memcard untouched. Native owned
runs and deploy stage cleaned. Retained current738b2 +backupse1e5/1bd16; oldbd74
removed, required runtimes retained. Console idle menu, no pending test/build.
Code/docs uncommitted alongside loading changes (no commit requested).

## Loading optimizations installed in Ports — 2026-11-16

User requested production build+install; completed. **Ports → ReRAC** selects
release `e1e5fb8b42a0c8ec5b736fc0500b4214e4e66f77fdfeb07afbc56b6494103c32`,
executable SHA `8bbefbc9cd66b1426fd7033d8ecf5deadcea05e9631465aa2bbe1af8a612ead0`.
[Production receipt and scope](../plan/loading-production-2026-11-16.md).
All four local loading improvements retained. Native interactive ARM startup
now defaults the portable lookup cache to mounted SD2
`/mnt/sdcard/rerac/cache/overlay-queries-v1`, independently of the existing GL
cache. Explicit env overrides win; saves-disabled automation opts in explicitly.
All19planet tables prepared locally and installed:342 files /152,348 logical
bytes /11,304,960 allocated bytes (10.78125MiB). No dataset re-verification.

ARM build414.87s,86,533,520B; delta transfer10,938,512B. One native menu smoke
passed and its640×480 image was reviewed: clean application/controller/runtime
return,34 GL hits/0stores,39 lookup-cache hits/no cache errors. Native CPU loader
5.812s; no native before/after comparison or full-game guarantee is claimed.
Existing saves/settings/brightness and installed launcher/runtime are preserved.
Final console state is the main muOS menu. No further run pending.

Retain selectede1e5 + backups1bd16/bd74; old37e7 retired. Both required runtime/
helper releases remain. Test/staging directories cleaned; SD2free20,997,013,504B.
Evidence `work/loading-production-20261116/`, build
`work/handheld/20261116T023402Z-build-c5f164174315/`, deploy
`work/handheld/20261116T024407Z-deploy-0a517338879d/`.
Code/docs remain uncommitted (no commit requested). See report for install and
cleanup receipts. Earlier local-only/no-install statements below are historical.

## Four local loading optimizations retained — 2026-11-15

User authorized all four ideas locally. All completed; console untouched.
[Implementation, results and reproduction](../plan/loading-optimizations-2026-11-15.md).
In-memory overlay indexes/query memoization, shared high/low actor atlases and
lighter generation0 frontend scenery now default on. Persistent compact query
files are enabled by explicit `RC_RELOCATION_CACHE_DIR`; native launcher and SD2
configuration remain unchanged. CPU-only generator:
`cargo run --release -p rc-game --example prepare_overlay_cache -- DATA CACHE LEVEL...`.

Local x86/GLES results: Novalis CPU loader11.423s→2.458s with index reuse;
combined cold/warm cache2.213s→1.727s. Four planets' prepared tables total31,552
logical bytes; all cached-versus-live checks pass and warm files are not rewritten.
Novalis/Pokitaru shared-atlas frame pairs are pixel-identical; moby construction
20–24% faster. Title menu appears1.139s earlier, pixel-identical; New Game and
isolated-card Load both restore full Veldin generation1. Actual Novalis→Kerwan
travel passes: destination CPU7.533s→2.514s, final scene replacement3.840s→0.613s,
post-flight pause6.924s→3.097s. Authored flight/landing stays intact. Not handheld
measurements; physical audio/ARM peak memory unmeasured. No further tests pending.

Evidence `work/loading-optimizations-20261115/`; frozen combined SHAe49d78f6...
was tested with explicit title-light1. Final source defaults that same path on,
clarifies its log and removes the unused global-level GS-read wrapper.
Focused format tests passed via `cargo xtask test-quick rc-formats --filter overlay`;
missing-nextest fallback otherwise runs all workspace units. Static release
build uses only `--features vertex-data-textures`, never dev. Use the NEW runner
in this evidence root and `run_manifest.py` for exact frontend environments;
do not reconstruct flags or use the old research runner. Invalid early controls
and incomplete Load checkpoints are explicitly excluded in the report.

Changes remain uncommitted; no commit was requested for this task. Production
SD2 shader-cache build remains unchanged. For future cache deployment, choose a
dedicated mounted-SD2 cache path and preserve saves/settings; no fallback to SD1.

## Local loading-time investigation complete — 2026-11-15

User requested research without console access. No console use/deploy occurred;
production remains the persistent-cache build below. [Findings and next experiments](../plan/loading-performance-2026-11-15.md).
Local static release timers: Novalis loader10.865s (particles/class discovery5.519s,
water relocation4.833s); Pokitaru10.693s (5.138s/5.071s). Warm GL cache,0stores.
Actual normal-clock Novalis→Kerwan: destination loader7.533s, water7.017s;
post-flight pause before landing6.924s, with further class/camera analysis gaps.
Authored flight/landing duration is separate and overlaps background loading.
First optimization to investigate: share destination code indexes/reference xrefs
and memoize lookup results while preserving exact ambiguity/fallback semantics.
Make destination ownership explicit (global current-level lookup can select the
outgoing level during background load). Then consider compact precomputed lookup
tables; title-first boot and shared actor atlases are secondary opportunities.

Only new opt-in `RC_LOAD_TIMINGS` instrumentation in level_load.rs and research
notes are uncommitted; no optimized behavior shipped. Evidence/runner and frozen
static timing candidate under `work/loading-research-20261115/` (SHA96b3b63a...).
Build: `cargo build --release -p rc-engine --features vertex-data-textures` inside
rerac-dev; do NOT add dev (dynamic Bevy) to this release lane. New-game startup
uses default level1 before the title world. All final local captures reviewed,
no relevant errors; stop at this completed attribution rather than expanding the
matrix. Timings are local x86/Mesa, not measured handheld savings.

## Persistent shader cache installed — 2026-11-15

Ports now selects cache-capable release
`1bd16b2aeb82f103029926e229b5804805b325d48828b67a1a76be4e3e1db6f0`,
executable `4535939662a48506041f0b6aa1aab995657ddbab06be797650870013a2e442a0`.
Settings (including brightness), saves and shared runtime are preserved.
Install receipt: `work/shader-cache-20261115/install-receipt.json`.
[Implementation, evidence and limits](../plan/persistent-shader-cache-2026-11-15.md).

All 19 levels populated, plus actual pause UI, frontend intro and lazy Swingshot
rope pipeline coverage. Local four-level image comparisons and corrupt-entry
fallback passed; actual Mali cold/warm runs passed with unchanged cache files
on warm reuse. Cache-only first-use Blarg max stall fell from about 1.9s to
108.67ms with explosion prewarm OFF. Normal play retains that prewarm too.
This does not guarantee exhaustive future variants or eliminate all stutters.

Persistent SD2 output `/mnt/sdcard/rerac/cache/gl-programs-v1`: **60 programs**,
1,352,474 file bytes; **2,686,976 allocated bytes (2.5625 MiB)** including directory.
128 MiB cap, no eviction; do not delete this as lab scratch. Warm hits do not
rewrite files. Whole SD2 approximately10.15 GiB used /19.57 GiB available.
Keep selected1bd16 + backupsbd74/37e7 (three game releases). Dataset unchanged;
never reverify it. Installed baseline fixes committed as b903b70. Reusable
population tools are tracked under `tools/handheld/shader_cache/` (see README);
cache implementation and tools committed together in the following commit.
Historical source-uncommitted statements below describe earlier snapshots.
Host task evidence under
`work/shader-cache-20261115/`; all 19 completed runs are journaled, do not repeat
population. Device cleanup receipts and final return state are in the report.

## Blarg explosion freeze fix validated — 2026-11-15

User reported extreme explosion slowdowns. Reproduced a1.88–1.89s frame stall
during Blarg escape: synchronous first-use compilation of two moby flash
pipelines (EffectTested/EffectLowAlpha, AREF96). New handheld-preset prewarm
moves these exact variants into loading. Nine focused tests pass;10local
GLES3.2 captures across4levels are pixel-identical on/off, both passes ready
before the fixture. Native max1879→53ms, actual game49.09→59.98Hz, average
29.29→35.39FPS. This fixes the cold stall, not all sustained explosion costs.
[Full strategy, evidence and reproduction](../plan/blarg-explosion-performance-2026-11-15.md).

Source changes uncommitted. Experimental defb378e is deployed for testing only;
Ports still selects productionbd74 below. Keep bd74+backup37e7+experimentaldefb
(three games); prior experimentalcb74 retired. Saves/settings/shared data and
runtime unchanged. No production installation requested in this task. New
`RC_MOBY_EXPLOSION_PREWARM=0` opt-out /1force; default enabled with existing
planet-performance preset. Save-disabled `RERAC_TEST_BLARG_ESCAPE=1` fixture
starts the level6 normal escape handoff at tick120, omitting tube ride/dialogue.
Local shader discard experiment rejected; no particle approximation shipped.
Temporary test run and both task deploy metadata directories cleaned; receipts
and host evidence are listed in the report. Native controller exited cleanly.
Audio enabled with5underruns/0droppedframes; no new audible-quality claim.

## Blackwater visibility update installed — 2026-11-15

Ports now selects production bd74a27654bacca9c94e15377c3021a8ccd649ce2b04cf01891c4d8f16e80968
(executable2546285a1d8004d82080d8ac15a1c166a810dd144502f78bd67035ad3b2294c6).
Brightness mode2 is selected for this installation; previous mode1 was too dark
for the user's Blackwater playtest. Qualified empty-static/early-black HUD
optimizations are now enabled in the handheld profile. Final display emits
opaque alpha/REPLACE; alpha isolation was pixel-identical in the sampled race
view, so do not claim it caused that darkness.

Local profile/HUD tests8/8 and GLES race/pause captures pass; actual Mali-G31
GLES3.2 paused-race capture reviewed, clean return. First unattended native run's
camera became occluded; its30.54FPS is NOT a race benchmark. **Race completion
is not verified and no mechanics fix was diagnosed.** Await user clarification
whether visibility or controls/laps/finish prevents completion; do not invent a
race bug from the report. [Changes, evidence and workflow lessons](../plan/blackwater-playability-2026-11-15.md).

ARM build072912 passed336.2s, deploy073747 used3.82MB delta fromb574. Installreceipt:
`work/blackwater-playability-20261115/install-receipt.json`. Saves/settings/runtime
preserved, only supported brightness value changed. Oldbackup124a0 removed under
standing userretention authorization; SD2retains newbd74 +37e7 +b574 (three games).
Both temporary Blackwater runs and deployment metadata cleaned. Idle muOS, no
ownedworkers/loops, no gameauto-launch. Source changes remain uncommitted.

## Native HUD optimization research complete — 2026-11-15

Combined HUD switches are recommended for future handheld enablement, but remain
OFF by default; Ports still selects37e7. Same-binary control→combined FPS:
Veldin32.206→35.451(+10.08%), Novalis29.212→30.817(+5.50%),
Gaspar26.194→26.416(+0.85%,inconclusive), Pokitaru29.311→30.468(+3.94%).
Pokitaru p95 worsened43.354→44.879ms; other p95s improved. Simulation preserved.
Current-session installed37e7 Novalis29.550FPS: combined is4.29%faster. No locked
30FPS/full-game claim; Gaspar remains below target. All11native captures intact,
controllers/owned-run cleanups passed; local4tests and22pixel-identical captures
passed earlier. Actor experiment removed; speculative GLcache pruned.
[Full results, caveats and reproducible evidence](../plan/novalis-optimization-candidates-2026-11-15.md).

Console returned to muOS; no active workloads or pending experiments. Finalcleanup
20261115T063350Z-guarded-retention-b2822a574259 confirmed idle muxfrontend/noowned
processes orloops and removed deploymentmetadata. SD2retains installed37e7,
backup124a0 and experimentalb5741 (3games), saves/settings/runtime unchanged.
Experimentalreleaseb5741dbc5a10f2bb9ae3c9179b623069b480a0e973239af8c12ca0ef8d14d412;
ARMartifactwork/handheld/20261115T051443Z-build-cd17b70d08e0/candidate,
exe513e6f434a17863c250236862fd0a3daf56fc8ed8378cf91acf28c2b174a231a.
Delta8.8MB from37e7, no fulltransfer/datareverification. Successful build command,
native-results.json and helpers inwork/novalis-optimizations-20261115. Do not
repeat completedlocal/native matrices or rebuild this evidence artifact. Future
playable enablement needs renderer-policy wiring for the two tested switches;
never mutate frozenreleaseassets. No install/default changes made in this phase.
Source/docs are uncommitted; follow next user instruction.

## Playable Ports update installed — 2026-11-15

User returned to muOS; prepared guarded promotion succeeded. Ports now selects
already-tested37e7e2241c67de11d436ef28fee7f8f06082dd318b5550b557795a6b1ceb0d23
(executable520d19ebfb24839ac98c2d978dcd61694f8060188ed949fe30bd389e814de45a).
Includes upstream fixes and measured tint/HUD regression corrections. New local
HUD/actor experiments are NOT enabled/included. No rebuild or large transfer was
needed. Installer receipt confirms unchanged launcher/README/game configuration,
preserved settings and untouched SD2 memcard. Runtime and three release retention
unchanged; user may launch ReRAC from Ports. No automated game launch requested.
Receipt: work/novalis-optimizations-20261115/playable-install/install-receipt.json.

Local candidate72fdb0d4 built, HUDtests4/4passed, all16captures across4planets passed
and each candidate pixel-identical tocontrol. Root reviewed4views. Perf/menu phases
NOT run yet; batch stopped per userpriority. No local workloads active. Speculative
GLbindingcache pruned bylocalprofile; HUDstatic/black and actorhidden flags remain
optinpendingfurthermeasurements. Earlier attemptedfreshARMbuild failed before
compilation because rerac-dev lackedruntime_rootfs; no retry was needed for this
installation. [Candidate status and remaining work](../plan/novalis-optimization-candidates-2026-11-15.md).

## Rendered Novalis movement profiled — 2026-11-15

Completed full-world adaptation of the ready-made MOVES test at640×480/audio-on,
reusing deployed37e7. Clean31.050FPS,p9540.770ms,actual60.002Hz; five-second
segments28.42–35.08FPS, so not locked30. Full diagnostic trace confirms jumps,
double jumps,crouch/flip,run/fall/landing/look within measurement ticks262–2060.
Movement profile points to driver submission13.815wall/12.934CPU ms/frame,
encoding4.920/4.707,actor publication+visibility~3.1CPUms. Overlapping scopes;
not additive GPU/frame timings. [Protocol, profile, ranked ideas and receipts](../plan/novalis-rendered-movement-profile-2026-11-15.md).

Next candidates: command-level driver attribution, skip empty HUD static composite,
black-before-color-conversion HUD rejection, targeted actor publication/visibility
reuse. No engine changes/build/deploy this task. All3ownedSD2runpaths cleaned,
installed124a0/saves/settings/3release-retention preserved. Profile-r0 log clipped
at512KiB; only diagnostic repeated asr1 with temporary8MiBcap, full log retained.
No further run pending; prior regression-fix source remains uncommitted.

## Upstream rendering regression disabled and tested — 2026-11-15

Task complete. Default screen tints now use premerge on-demand whole-image
coverage, avoiding world-alpha blending and idle tint copies. Exact high-alpha
HUD composition (two extra full-screen nodes) is also off by default; its special
reticles use the premerge opaque approximation. Actual tint effects and ordinary/
additive HUD are preserved, as are upstream gameplay/audio fixes. Opt-ins:
`RC_WORLD_TINT_MODE=coverage`, `RC_HUD_EXACT_ALPHA=1`; `copy` is tint diagnosis only.
[Full causal experiments, results, compromises and receipts](../plan/handheld-tint-regression-2026-11-15.md).

Final640×480/audio-on FPS (premerge→merged→fixed): Veldin32.154→23.314→30.993;
Novalis28.415→22.474→28.545; Gaspar26.830→22.589→25.993;
Pokitaru30.445→23.769→29.714. Most loss recovered; finalmeans−3.6..+0.5%vs
premerge, Veldinp95still9.5%worse. ActualgameHzessentially restored. Four sampled
routes, no exact parity/full-game30FPSguarantee. Gaspar samebinary experiments
isolate worldcoverage+7.4%FPS, idlecopyonly+0.47%(inconclusive), HUD+1.75%;
HUD benefit varies byplanet. No precise additive causal shares claimed.

NinefocusedRusttests passed. Thirteenacceptednative runs/captures reviewed,
including forcedredtint and visibleL1/R2reticle; one2ssetupattempt rejected by
engine min10s, exact-cleaned and retriedonlythatcorrectnessslot. Nofullsuite,
datareverification, or failedbuildrestart: hostsession143leftcompileralive and
samebuildfinishedsuccessfully. FinalcodefrozeninHUDbuild
20261115T012347Z-build-28c1d625fbad, release37e7e2241c67de11d436ef28fee7f8f06082dd318b5550b557795a6b1ceb0d23,
executable520d19ebfb24839ac98c2d978dcd61694f8060188ed949fe30bd389e814de45a.

**Ports still selects installed124a0**, saves/settings unchanged. SD2retains
124a0+tint889+fixed37e7 (3games) and existingruntimes. All14exactrunpaths absent;
finalstatus20261115T014533Z-device-status-0c94ab9a5060 passed idle menu;
stagecleanup20261115T014633Z-guarded-retention-fb26440d6f15 passed. Small final
record`work/handheld/upstream-gpu-regression-20261115/final-device-presence.json`.
No further experiment is running. Source/docs uncommitted; no commit or Ports
promotion requested. Retain frozen evidence and same PGO path/cache. Next work
should follow user instructions rather than automatically repeat these matrices.

## Handheld upstream impact measured — 2026-11-15 UTC

All eight native samples complete at640×480 with audio enabled; matched ARM
PGO/ThinLTO72a4ab9→3a1f22b. FPS: Veldin32.154→23.314(−27.49%),
Novalis28.415→22.474(−20.91%), Gaspar26.830→22.589(−15.81%),
Pokitaru30.445→23.769(−21.93%). p95 worsened17–33%; actual game counter
rates also fell0.4–2.0Hz. Completed-present logs support the rendering loss.
Root reviewed all8captures, intact; all8controllers/cleanups passed. These are
sampled routes, not all-area minima. No test was repeated. Upstream tint/world
blending are hypotheses, not isolated causes; no optimization was implemented.
[Full protocol, results and provenance](../plan/handheld-upstream-performance-2026-11-14.md).

Installed124a0/saves/settings preserved. Unselected1c519/51eb/8b0 game releases
were exact-cleaned before deployment; existing runtimes untouched. Two frozen
test candidates plus installed124a0 satisfy the3game limit. Both deltas reused
runtime/data; no data re-verification/full suite. Baseline source worktree and
copied PGO profile remain under`work/handheld/upstream-performance-20261114/`
to retain the exact recorded build path. No need rebuild or rerun this matrix.
Do not promote merged build as performance-neutral. Final status20261115T003515Z-device-status-c4e62edc4945 passed: idle menu,
SD2rw, no owned processes/loops; installed124a0 unchanged. Exact deployment
metadata cleanup20261115T003659Z-guarded-retention-11287197a094 passed.
All eight device run paths absent; task complete, no further tests running.

## Local upstream performance comparison complete — 2026-11-14

Compared release72a4ab9 vs3a1f22b at640×480 on AMD760M/GLES3.2: two accepted
30-second runs per arm on four planets, identical quality/pacing/audio-mixing
settings. Merged FPS regressed Veldin5.42%, Novalis4.87%, Gaspar6.96%, Pokitaru5.85%;
p95 worsened4.8–8.0%. Actual simulation rate is essentially unchanged. This
establishes sampled desktop regression, not handheld FPS or tint causation.
[Protocol, raw repeats, benefits and workflow notes](../plan/upstream-performance-2026-11-14.md).
16 accepted runs; one interrupted attempt excluded, only its missing slot replayed.
No engine changes, correctness suite reruns, data re-verification or console access.
Frozen binaries, captures and reports: `work/upstream-performance-20261114/`.
Next proposed investigation is CPU/GPU profiling to isolate changed cost; no
further experiment or deployment is currently running. Documentation is uncommitted.

## Upstream merge complete — 2026-11-14

Merged upstream `origin/main` at `ae1e343` (191 commits, through v0.3.9-alpha).
Rollback checkpoint `72a4ab9`, annotated tag `pre-upstream-merge-2026-11-14`.
[Integration decisions, evidence and limitations](../plan/upstream-merge-2026-11-14.md).
Local units:1,296 passed/14 ignored. Affected integrations:433 passed/6 failed/
38 ignored; all six failures reproduce identically at the pre-merge tag.
Final equipment-animation filter:11/11 passed. Six GLES captures across four
planets and three prop paths passed; full Novalis→Metropolis transition passed.
Root reviewed all seven captures. No expectations or baselines were rewritten.

**No console access was performed.** Installed124a0 and saves remain untouched.
No hardware build/install is requested. Upstream world-alpha/tint rendering
changes mean previous handheld FPS measurements do not qualify this merge.
Fixed baked props retain frozen decorative wind; other prop paths support sway.

## Installed transition and menu-return fixes — 2026-11-14 21:46 UTC

Ports selects SD2 release124a0 (executable SHA668c23c5…), with corrected real
`/mnt/sdcard/ROMS/Ports/ReRAC.sh`. Runtime/controller, saves, settings, brightness,
performance options and game data are unchanged. No physical game/fault test was
run; leave muOS ready for user play. Six focused Rust tests and four local full
ship routes pass. The forced opening-Veldin ship fixture is unsuitable and was
excluded; normal first departure uses a different story exit.

Fix commits `e1ffd9c`, `5552d65`; verification report `ac4c00f`.
[Audit, exact identities, evidence, installation and limitations](../plan/render-lifecycle-sweep-2026-11-14.md).
The separate external SIGKILL patch remains uninstalled pending its qualification.
User's unrelated graphics edits below were preserved, included in the frozen
production source snapshot, and remain uncommitted. Do not discard them.

## Completed handheld larger-cell comparison — 2026-11-14

The user authorized a console trial after the local-only task. Compared 64 vs
128-unit prop cells on four planets at 640×480, audio enabled, with one frozen
ARM candidate and unchanged simulation settings. All eight runs completed cleanly.
128-cell FPS regressed on Gaspar (−2.67%), Novalis (−7.63%), Pokitaru (−2.89%)
and Veldin (−0.87%); all four p95 frame times worsened despite fewer draw calls.
Rejected and removed the runtime cell-size switch; fixed 64-unit cells remain.
Opaque group ordering remains an independent disabled, unproven experiment.

[Protocol, results and cleanup receipts](../plan/handheld-larger-prop-cells-2026-11-14.md).
All test runs, failed candidate5930 and deployment staging were exact-cleaned.
Installed Ports51eb7, backup8b0, runtime, data and saves/settings were preserved.
No promotion or further device experiment is pending. Changes are uncommitted.
After pruning, the focused baked-prop tests passed 11/11; no ARM rebuild needed.
Root implemented/interpreted, Luna built/tested, Astra advised; separate Astra
reviewed workflow only. No game-data re-verification or full suite.

## Completed local graphics exploration — 2026-11-14

User requested local-only work so they can play the handheld. **The console was
never accessed during that local task; the subsequent authorized trial is above.**
This task is complete; do not automatically resume the matrix or deploy.

Full plan, measured results, image limitations and reproduction:
[local graphics candidates](../plan/local-graphics-candidates-2026-11-14.md).
Root implemented; Astra reviewed program ideas; Luna ran local builds/tests;
separate Astra reviewed workflow only. No game-data verification or broad suite.

At the end of the local screen, retained disabled experiments were
`RC_PROP_CELL_SIZE=128` (subsequently rejected and removed above) and
`RC_OPAQUE_GROUP_ORDER=1`. Defaults remain64-unit cells/order off. Larger cells
are the leading candidate: local FPS changes +1.74%, −0.72% (provisional timing),
+4.59%, +2.40% on Veldin/Novalis/Gaspar/Pokitaru, with small pixel differences
on Gaspar/Pokitaru. This is AMD desktop GLES, not a Mali gain. Ordering is mixed
and inconclusive; all four sampled ordering images matched baseline exactly.

Removed projected LOD (already cheapest coarse geometry),32-unit cells (slower
in all four local scenes), tiny-spark filtering (negligible work), and bounded
single-triangle occlusion (zero extra removable indices in70 sampled views).
The complete tested prototype patch and rejected LOD source remain under
`work/local-graphics-20261114/`, alongside frozen candidate, runner, reports,
captures, `summary.json` and `workflow-trace.md`.

Final-pruned focused tests passed21/21 (world indices10, baked props11), with
only two existing unrelated warnings. One Novalis128-cell timed run completed
its report/image but lost wrapper status/log tail after exit143; treat its
measurement as provisional. Its separate matched capture passed. Audio mixing
was enabled locally but no audio output device existed. No production profile,
launcher, saves/settings or installed handheld release changed. Changes remain
uncommitted at this handoff.

## SD2 lab backlog cleanup — 2026-11-14

At the user’s request, removed 681 obsolete lab run directories using exact
inventoried paths and the guarded retention helper. Reclaimed 1,639,840 KiB
(1.56 GiB); SD2 now has 20,522,848 KiB (19.57 GiB) free, 34% used.
Installed releases, two game backups, shared runtime, game data, saves/settings,
and unrelated ports were preserved. Lab releases occupy 250 MiB; two historical
session directories (768 KiB total) remain. The run directory itself is empty.

Host inventory and preserved small records:
`work/handheld/lab-backlog-cleanup-20261114/`.
Successful exact-path cleanup receipt:
`work/handheld/20261114T054904Z-guarded-retention-28c3c7e3f5d4/cleanup-receipt.json`.
No benchmarks or game-data verification were performed.

# Current Linux/Codex handoff

**Global opaque-prop optimization installed — November14, 05:26 UTC.**
User stopped the expanded sweep and requested global adoption unless significant
slowdown. This task is complete: do NOT resume the remaining planet queue or add
final-artifact benchmarks. Code commit `249c6e7` makes the existing exact-opaque
fixed-prop `auto` policy global; explicit `RC_TIE_OPAQUE_SPLIT=0` remains an opt-out.
No new shader, geometry reduction, audio or framebuffer change was introduced.

Completed 27 valid areas across levels 00–08: 19 gain at least 3% FPS; worst observed
average loss 1.46%. Five single-pair p95 regressions remain documented playtest
risks. Levels 09–18 were not covered by this expanded sweep. All 74 physical runs
are terminal/exact-cleaned. See [results, limitations and reproduction](../plan/opaque-prop-all-area-audit-2026-11-13.md)
and the [tracked accepted-scenario manifest](../plan/opaque-prop-audit-scenarios-2026-11-13.json).

**Ports → ReRAC** selects release
`51eb7e700712773e1e2c726fa6648501980e8ddb5d6e61a79ad3e1882b6e3bb9`,
executable SHA256 `7a112207a49ab012f0c6e3d1dc9c82cd17223e2283dd4fa7bfabd15510f4e174`.
Focused policy test 1/1 and ARM PGO/ThinLTO build passed. Build:
`work/handheld/20261114T051933Z-build-5d65482c9f35`; delta deployment:
`work/handheld/20261114T052529Z-deploy-ec24df262bf6` (427,627-byte archive from 8b0).
Install receipt:
`work/handheld/native-pipeline-experiments/global-props-install-20261114T052603Z/receipt.json`.
Only executable selection/digest changed. Existing launcher/readme/runtime,
performance settings and saves were preserved; runtime 5badaa was reused.

Guarded retention `20261114T052032Z-guarded-retention-f1b47ca10df7` removed only
old experimental 4451. SD2 retains new 51eb7e7 + 8b0 + d5420 game candidates, the
shared runtime/dataset and user content. No further benchmark, data verification,
full-suite run or automatic launch was performed. Device left at native launcher.
Separate local-only emergency-exit supervisor work below remains uninstalled.
Next work should follow user play feedback, not reopen the cancelled audit.

**Graphics follow-ups completed and installed, November 13, 16:19 UTC.**
Ports → ReRAC now selects release
`8b0f597a3fbb805b0926886db009b1372ee8a2f8d88c33544bbde322fb035a71`,
code commit `c522752`. Native 640×480/audio tests compared exact-opaque fixed
props on Veldin, Novalis, Gaspar and Pokitaru. Only starting Veldin showed a clear
win; schema 26 `opaque_prop_split=auto` enables level 0 only. The exact final-build
pair confirmed **27.318 → 34.023 FPS**, p95 **56.253 → 48.397 ms**, with game
clock **59.601 → 59.624 Hz**. This is the sampled opening/gameplay route, not a
whole-planet minimum or full-game 30 FPS guarantee. Other planets retain their
previous batching; no new visual reductions were selected.

Palette texture rotation lost to its matched refresh control and remains off.
The ordinary uploader avoids the prototype's slot-vector allocation. Actor
opacity census found zero additional recoverable triangles in the four scenes;
existing actor classification already covers them. AlphaMask reordering was
excluded because those passes blend while writing depth. No more flip/queue
experiments, broad tests, or game-data verification were performed.

Experiments commit `05756b9`; selected production code `c522752`. Focused CPU,
profile/policy and actual GLES readbacks passed, as did native image/lifecycle
checks. Build `20261113T160823Z-build-1d5425415e72`; delta deployment
`20261113T161411Z-deploy-05ba1162d687` transferred 7.35MB and reused the runtime.
Install receipt:
`work/handheld/native-pipeline-experiments/graphics-install-20261113T161928Z/receipt.json`.
Saves/settings preserved; final status
`20261113T162001Z-device-status-e37bfb69ef3b` passed. Device left at muOS launcher.
SD2 retains installed 8b0 + d5420 + experimental 4451, no extra game candidates.
All disposable run directories cleaned. Separate local-only emergency-exit
supervisor work below is still not installed. Full methods, results and evidence:
[graphics follow-up report](../plan/native-graphics-followups-2026-11-13.md).
This batch is complete; next work should use these results and user play feedback.


**Emergency exit implementation, November 13 — LOCAL ONLY, not installed.**
User reports Menu+Start can hang indefinitely and explicitly wants external
immediate SIGKILL. They cannot recover a failed device test right now. Root
implemented firmware-key polling in the independent application supervisor,
disabling the engine shortcut only for that supervised muOS launch. Kill targets
the owned unreaped game group; worker/guardian survive for cleanup. Post-kill
application/compositor/mount-net waits are bounded; repeated signals do not
extend the guardian deadline. No automatic reboot is implemented.
See [design, limits and local tests](../plan/handheld-emergency-exit-2026-11-13.md).
Local emergency tests9/9 and focused existing ownership tests3/3 passed;
evidence is in work/emergency-exit-20261113/. Code review completed.
The existing installed d5420 runtime has NOT been patched or fault-tested.
Future native acceptance should update only small Python runtime helpers, reuse
all game/runtime images, isolate saves, and preserve the known-good installation.
Do not initiate a physical hang/reboot test while the user cannot recover it.

**Production update installed, November 13, 06:17 UTC.**
Ports → ReRAC selects release
`d5420a82888d3d1017ac6b508eb201f4fbb30a57fd81c5832c6a7c5e239bec0f`,
built from code commit `5a48778`. User saves, settings and performance config
preserved; device left idle at muOS launcher. Install receipt:
`work/handheld/native-pipeline-experiments/structural-travel-install-20261113T061704Z/receipt.json`.

All 19 levels audited, five planets visually sampled for omitted structural
surfaces. Preserve Metropolis/class218 (15 grates, user-confirmed) and
Orxon/class554 (13 grates); foliage remains omitted. Both mesh paths filter
consistently and atlas uploads only selected textures. The ship-scene actor
ownership leak is fixed; its focused regression passed. Local builds/captures
and physical Mali Orxon capture pass.

Physical actual menu-input Metropolis→Aridia test on d5420 completed takeoff,
selection, flight, level swap, landing and gameplay; frame4800 is clean. Both
candidate runs exited0, unforced, runtime/memory clean and exact SD2 run dirs
were removed. Evidence: native-pipeline-experiments/departure-20261113-{fixed,orxon-fixed}.
The original reported crash was NOT reproduced, so do not claim its cause was
established by the independent leak fix. Old e4 frame2100 image-target capture
was corrupted; new acceptance used primary-window capture with native alias
still enabled. No unrelated alias/volume/flip changes were made.

ARM build `20261113T060012Z-build-686b4dd7e8e1` (316.1s), delta deployment
`20261113T060720Z-deploy-9b26c0c0241e` (12.43MB archive). Shared runtime reused;
current d5420 plus e4/ec53 backups retained. Guarded cleanup removed only b4cfa.
No data verification or full test sweep. See
[the audit and reproduction notes](../plan/structural-shrub-audit-2026-11-13.md).
Next: user play feedback, particularly the previously reported departure crash.
Root owns code, Astra program ideas, Luna builds/tests; separate Astra reviews
workflow only every30 active minutes. Last workflow review05:54UTC, saved under
work/process-audit/20261113T0554Z-omission-audit-workflow.md.

**Input-edge fix installed, November12:** Normal Ports → ReRAC now selects
`e4d0aca8531481a3ef505ae920fc8a952365bc1b26b1d3c0157f0d897f60cfd8` from code
commit`7715157`, retaining the Swingshot fix and user settings/saves. Render-frame
held-state snapshots lost release/repress sequences. Ordinary live gameplay now
buffers processed digital transitions until actual ticks, with context/fade/
level/filter resets and unchanged menu/media snapshots and original jump rules.
Focused tests7+1 passed. The identical real-evdev Novalis stress test improved
from2/6 to6/6 double jumps; all24 transitions reached gameplay in order. Clean
images/lifecycles and exact temporary SD2 cleanup on both runs.

Measured injected-event→platform trace mean18.213 ms/max47.018; subsequent
gameplay delivery mean0.898/max8.052 ms. This diagnoses frame-paced collection,
not physical button-to-panel latency. Do not claim all perceived lag is gone.
Trace-enabled FPS was effectively unchanged (28.43→28.37), game ticks≈60 Hz.
Details: [input investigation and reproduction](../plan/handheld-input-latency-2026-11-12.md).

Build`20261112T061734Z-build-d2665936b80d`, delta deploy
`20261112T062614Z-deploy-599992391000`, install receipt
`work/handheld/native-pipeline-experiments/input-install-20261112T063120Z/receipt.json`.
Preserve-settings updater reused the shared runtime. Guarded retention removed
only old70f; SD2 retains newe4 + ec53/b4cfa backups. Device left idle at launcher.
No data verification, runtime rebuild, full-suite run or experimental flip shim.
Next: user feedback on quick double jumps and remaining perceived latency;
software collection timing is now known, panel latency remains unmeasured.

**Framebuffer experiments completed, November 12: do not promote globally.**
Preserved installed Swingshot-fixed ec53. A synchronous diagnostic measured 946
successful pans averaging 9.293 ms without ptrace. Existing backing supports six
slots; three-slot sync was neutral and N3/Q1 async regressed Novalis. N4/Q2 async
was then compared with matched four-slot synchronous controls on four planets:
Novalis 27.227→27.782 FPS (p95 53.553→44.876 ms); Veldin intro+gameplay
28.362→27.094 (56.299→56.910); Gaspar 26.326→25.708 (52.702→49.844);
Pokitaru 28.963→30.266 (49.603→38.442). Measured game clocks remain about
59.6–60.0 Hz. This is scene-dependent, not a global >30 FPS win.

All images/lifecycles were clean; completed physical pans matched successful
swaps/enqueues. Every test restored original virtual 640×960 geometry and its
exact SD2 wrapper was collected and cleaned. Ports, saves/preferences, shared
runtime and retained ec53/b4cfa/70f game candidates are unchanged. No game
rebuild, runtime-image transfer, data verification or extra release deployment.
Keep the experimental three/four-buffer supervisor and strict async shim under
`tools/handheld/probes/` for reference; they are not loaded by installed Ports.
See [design, complete results and reproduction](../plan/framebuffer-flip-experiments-2026-11-12.md).
Next throughput work should focus elsewhere; do not repeat this batch or try
larger queues without new evidence. Scene-specific use would need repeatable
benefit and input-latency assessment. Volume investigation remains deferred.

**Swingshot crash fixed and installed, November 12:** Commit `b616894`
replaces the rope's StandardMaterial with a dedicated unlit texture shader.
The previous runtime `unlit` flag still compiled PBR shadow sampling; Mali
rejected `GL_EXT_texture_shadow_lod`, invalidated the pipeline and exited.
See [root cause and reproduction](../plan/swingshot-render-crash-2026-11-12.md).

Normal **Ports → ReRAC** now selects release
`ec53fde18954c7703ea3650adf77638f7738b4b633c68ce7a196b13d1fe135b9`.
Local GLES frame-120 capture visibly shows an attached rope. Actual Mali
Aridia swinging and pulling runs both completed with clean lifecycle and no
shader/render errors; their final captures are post-use, not held-rope proof.
Ten-second diagnostic samples: swing 25.53 FPS / 53.35 game Hz; pull 25.33 FPS /
60.02 game Hz. This fixes the crash; it makes no new performance guarantee.

ARM build `20261112T044331Z-build-d9a599e2a20c` passed; delta deployment
`20261112T044912Z-deploy-2dfb0b5a843a` reused b4cfa and the existing runtime.
Guarded retention `20261112T044540Z-guarded-retention-6235c7c878cc` removed only
oldest 00071. SD2 retains new ec53 plus b4cfa and 70f backups. Both exact test
run directories were collected and cleaned; device left idle at launcher.
User saves, brightness, graphics preferences and performance settings preserved.
Installation receipt (small-file before/after backup):
`work/handheld/native-pipeline-experiments/swingshot-install-20261112T045430Z/receipt.json`.
Evidence: `work/handheld/swingshot-crash/20261112T043050Z/` (original crash),
`20261112T043257Z-host-rope/` (local capture), and native-pipeline-experiments
`swingshot-20261112-swing` / `swingshot-20261112-pull` (Mali runs).

Prepared replay helpers remain under `work/handheld/native-pipeline-experiments/`:
`queue_swingshot.py`, existing collect/cleanup, `swingshot-candidate.json`.
`install_swingshot.py` was a one-shot installer expecting old b4cfa; do not
rerun it after promotion. The tracked updater supports `preserve_settings=true`
for future bugfix-only updates. Next is user playtesting, then the previously
deferred framebuffer investigation. Do not repeat dataset verification.

**Playable native update installed, November 12:** Normal muOS **Ports → ReRAC**
now selects release `b4cfa466c94dc476a9546c55ac1f840797c38a323f9ac0a2b943f5eb343c3def`
from playable commit `5f0240e` (experiment commit `ce08363`). Native 640×480,
Reduced detail, AA off, Original textures, audio on; schema 25 enables native
frame alias and opaque terrain split. Texture specialization follows live menu
settings and newly loaded materials. Saves and brightness were untouched.
Shared runtime `5badaa580dd704761c5b4c2488df74bdecabb3241da018661618f1472204dafe`
was reused without copying its image. Device was left at the idle launcher.

Reused completed ARM build `20261111T191216Z-build-803bfd4d6eef`; delta deployment
`20261112T013707Z-deploy-08eecc742718` passed. Guarded retention
`20261112T013629Z-guarded-retention-f82fee2e4662` removed only backed-up b7397;
SD2 now retains new b4cfa plus older 00071 and 70f candidates. The initial
Connectivity screen was returned through muOS's normal action/safe_quit
handoff, without relaxing retention guards or changing firmware settings.

Two isolated production-candidate smokes passed: Novalis 28.597 FPS / 59.990 Hz
for 30.04s with intact 640×480 capture and clean teardown; front end reached
its expected no-card prompt with `RC_SAVE_DIR=0` and exited cleanly. This is a
startup/gameplay smoke, not a new save/load or full-game completion test.
No shader/GLES failures; six audio underruns in the gameplay smoke, no dropped
audio frames. Both temporary SD2 run directories were collected and removed.
Evidence: `work/handheld/native-pipeline-experiments/` run names ending
`both-playable-game` and `both-playable-frontend`; installation before/after
receipt `playable-install-20261112T014408Z/receipt.json`. Full small-file
rollback inputs are in that host receipt; user save contents were not read.

Next: user playtest, then the deferred framebuffer-flip investigation. The
>30 FPS native target remains unmet; volume investigation remains explicitly
deferred. Do not repeat builds, full validation or game-data verification to
resume. Durable install helper: `packaging/portmaster/update_native_install.py`.

**Four native-resolution planets measured, 2026-11-11:** Selected experimental
combination is Reduced detail + frame alias + opaque terrain split + exact
Original texture-mode shader specialization, with original skies and audio on.
Same-candidate controls→optimized FPS: Novalis 22.160→27.203, Veldin
21.534→27.412 (intro+gameplay), Gaspar 21.462→26.412, Pokitaru 24.709→29.693.
Actual game rates stayed about 59.6–60.0 Hz in optimized runs. Captures intact,
clean exits, no shader/GLES errors. LOD0 on 00/01, LOD1 on 09/11 in both arms.
This meets the user's four-planet experiment scope, not the >30 FPS target.
Ports was subsequently updated as recorded above. The bounded trace then confirmed blocking framebuffer
pans on the Mali backend thread that also issues job-submit-compatible ioctls.
Heavy ptrace overhead prevents an FPS claim; pending backend events suggest
serialization, not proof of GPU starvation. Follow-up alpha/clamp shader probes
measured 27.362/27.427 FPS with worse p95 than the 27.203 baseline: do not select
either. Next substantial investigation is buffer-ownership-aware asynchronous
presentation, not another trivial shader arithmetic tweak. It is unimplemented.
All batch wrappers have been collected and removed from SD2; ledger state is
`cleaned` and no device workload is active. No build, deployment or dataset
verification was needed for this resumed batch. Volume remains deferred.
See the experiment record and `work/handheld/native-pipeline-experiments/loop-state.json`.

**Volume issue deferred; graphics testing resumed, 2026-11-11 18:30 UTC:**
User explicitly asks to leave the volume issue alone and resume prior tests.
Audio-enabled benchmarks are authorized again; do not continue volume diagnosis
as part of this task. Texture/sky wrappers are cleaned. Next is original-texture
specialization + alias + opaque, followed by the required four-planet comparison.
The reported full-volume playback and unresponsive buttons remain unresolved.
Stock firmware deliberately
sets the hardware mixer to maximum and controls output through PipeWire's
default sink; our launcher sets `PIPEWIRE_RUNTIME_DIR=/run`, with no explicit
full-volume override. The actual failure is not yet established.
Read-only receipts `work/handheld/native-pipeline-experiments/volume-*-readonly-*`
show internal speaker sink 33 (`audiocodec`, hw:0) is default at 0.00, matching
saved volume 0. Sink 25 at 1.00 is HDMI, not a duplicate speaker output.
The observed stream is **muxfrontend**, correctly linked to internal sink 33;
there was no active game, so this does not establish the game's actual route.
Hotkey services run with correct runtime paths. Do not infer failed key dispatch
from missing shell call sites alone. A future volume diagnostic should inspect a game
stream with software output muted, without exposing the user to loud playback.
Latest results: texture specialization+alias 24.809 FPS / 59.975 actual Hz;
Novalis sky omission+alias 24.360 / 59.984, visibly removes clouds. Triple
combination and the required four-planet comparison subsequently completed as
recorded above. Volume diagnosis remains deferred at the user's request.

**Resumed after power loss, 2026-11-11 17:30 UTC:** User explicitly authorized
continuing experiments. Luna is recovering the interrupted opaque-terrain run
before starting another test; reuse the deployed candidate and shared runtime.
No rebuild, redeployment or dataset verification is needed for this recovery.
Recovery succeeded: the opaque run completed before the outage, with clean,
unforced controller exit and all six artifacts now on the host. It measured
25.761 FPS (38.819 ms mean, 54.288 ms p95); the image looks intact. Actual
Game::counter rate was 60.019 Hz. SD2 is writable and no game is active,
but muOS is in Connectivity (`act_go=connect`), so cleanup and new tests await
the user's return to the launcher. User has been asked asynchronously. Next:
clean the recovered wrapper, measure alias+opaque together, then the prepared
texture and sky overlays independently. Reuse the same candidate throughout.
Native Novalis Reduced/audio-on same-candidate control measured 22.160 FPS;
`RC_NATIVE_FRAME_ALIAS=1` measured 23.266 FPS / 60.032 actual game Hz and logged
720 identity copies skipped. Both completed cleanly with intact captures and
their disposable wrappers were removed. Opaque-terrain split completed before
the interruption, as recovered above. Its exact remaining device path
is `/mnt/sdcard/rerac/lab/runs/native-pipeline-20261111-level01-reduced-lod0-opaque`.
Use `work/handheld/native-pipeline-experiments/loop-state.json` for receipts.
One new experimental release `70f7805ec8d4e4435321b6c9833387e3acf04efb7a82d5c7630fedb0d0824606`
was delta-deployed (13,898,744 transport bytes; 84,706,088 reconstructed bytes).
Ports selection/settings/saves remain unchanged; obsolete OOM release `200a943...`
was pruned first. Original-texture specialization and Novalis textured-sky
omission overlays are prepared but untested. The online asynchronous fbdev-flip
idea was researched, not implemented or experimentally confirmed on this SDL
MALI path; frame-copy removal is a separate demonstrated improvement.

**Native-resolution experiments, 2026-11-11 UTC:** User authorized experiments,
prioritizing geometry reductions at native pixels (point 1 of the research),
then the remaining opportunities. Track results and pending work in
[the experiment record](../plan/native-resolution-experiments-2026-11-11.md).
Two presentation-attribution runs completed using the installed game/runtime.
Novalis Maximum measured 20.794 FPS / 58.750 actual game Hz; Reduced improved
to 22.164 / 59.593. Terrain LOD1 added only 0.116 FPS, so retain LOD0. World
and sky color-polynomial overlays regressed to 19.709 and 22.062 FPS; retain
original shaders. All temporary SD2 wrappers were removed after host collection.
Root prepared default-off `RC_NATIVE_FRAME_ALIAS` and `RC_TFRAG_OPAQUE_SPLIT`
for the ARM candidate now described above. Compilation, focused GLES
retained-pixel/capture and exact-opacity CPU tests pass. The later alias
measurement and deployment above supersede the initial pre-deployment status.
Preserve installed Ports game/settings/saves. Root owns code, Luna
operates tests, Astra supplies ideas. Workflow review at 06:37 UTC requires
boundary tickets and queued-as-active state tracking. A second workflow review
occurred at 07:06 UTC; the next is due after 30 active minutes of resumed work,
excluding the power-loss pause.

**Native-resolution comparison, 2026-11-11 UTC:** At the user's request,
four matched 30-second physical-device camera-pan pairs used the installed
`00071b...` game and `5badaa...` runtime, audio on, AA off, and the user's
saved Maximum detail. 192p rendered 256×192 and native 480p rendered 640×480.
The script and controls matched within each pair; direct boots skipped arrival
scenes and used isolated settings and no save card. Results (192p→480p):
Veldin 39.81→21.15 FPS, actual game 59.54→57.09 Hz; Novalis 28.53→20.80,
60.00→58.66 Hz; Pokitaru 30.86→21.89, 59.59→59.15 Hz; Gaspar 28.17→20.30,
58.18→57.48 Hz. Gaspar included ~1-second hitches at both resolutions.
These are sampled camera routes, not complete-planet or full-game coverage.
Eight run folders and their performance JSON, screenshots, client logs and
controller results are under `work/handheld/native-resolution-comparison/`.
The shared port runtime was reused in place without a large copy; after host
collection the exact eight temporary SD2 wrapper directories were removed
under the idle play lock. No game data or user save was rechecked or changed.

**muOS exit shortcut, 2026-11-10 UTC:** The user confirmed the installed
Start+Select two-second hold works, and requested the standard M+Start shortcut.
`input_map.rs` now recognizes Bevy Mode+Start immediately, waits for an ongoing
card operation to finish, and retains the previous hold as a fallback. A
focused unit test passed; ARM build
`work/handheld/20261110T050513Z-build-bab854e70a89/candidate` passed. The M→Mode
mapping is inferred from the muOS controller map and is not yet physically
confirmed. The handheld was unreachable at 192.0.2.6 after the build; user
was asked to reconnect. The update is not yet installed. Once reachable and
idle, prune the known OOM-failing game backup
`sha256-200a9436124fe85e6c7b66c9276bab303a8d35b2d74d5c88870f1c1bd48f1fe3`
with the guarded retention helper, preserving the active `00071b...` and the
older working `b7397...`. Deploy the new game as a delta from
`work/handheld/20261109T071032Z-build-6b5d7f10a7c4/candidate`, atomically
switch the Ports game only under the play lock, and ask for a physical M+Start
check. Update the installed README to match; don't copy the shared image.
Do not interrupt a live game or repeat game-data verification.

**Workflow review, 07:14 UTC, 2026-11-09:** Prepare focused test conditions,
success markers, the muOS `SETUP_APP` handoff and optional movie skip before
starting a build; complete the code review before freezing the candidate.
Request application tail, controller result, kernel OOM lines and process state
in one test ticket; a missing completion marker is not a pass. The prior 11 MB
network delta reconstructed an 84 MB game on SD2, so reuse it for wrapper-only
retries and transfer a new executable only for a changed candidate. Next review
is due 07:44 UTC during active work.

**Workflow review, 06:44 UTC, 2026-11-09:** Give the test agent exact build
commands in a separate code block, including the correct handheld container and
pinned image. The earlier wrong-container and punctuation retries both failed
before compilation. Request crash log, kernel OOM evidence and process state
together. Prepare an isolated transition test while the one ARM build runs;
use a unique lab card and preserve user saves. Reuse the runtime image and
delta deployment, prune only the recorded obsolete candidate, and never repeat
game-data verification. Next workflow review due 07:14 UTC during active work.

**Controller correction installed, 2026-11-09:** The Ports runtime now maps
physical X = Triangle, A = Circle, B = Cross and Y = Square. The focused mapping
test passed; physical confirmation is pending. The corrected runtime release is
`5badaa580dd704761c5b4c2488df74bdecabb3241da018661618f1472204dafe`, deployed
as a small delta in `work/handheld/20261109T063901Z-deploy-9b7d0747efac`.
The oldest runtime backup was removed with guarded retention receipt
`20261109T063845Z-guarded-retention-8f5ee2db0941`; saves and the shared runtime
image were retained. No game binary or large image was copied. The user had
confirmed physical movement and Start work and brightness and audio look/sound
good under the previous mapping.

**Novalis transition crash, 2026-11-09:** The user reached the transition to
Novalis, where the kernel killed ReRAC for lack of memory. Kernel reported
494,124 KiB anonymous and 157,304 KiB file RSS at the kill. The capped application log
reached the old level's entity despawn and Novalis asset uploads; it was saved
as `work/handheld/20261109-novalis-transition-oom/last-game.log`. An initial
fix retires hidden outgoing scenery once per blanked handheld transition, not
only the title transition, while keeping flight/game/audio resources. ARM
candidate `work/handheld/20261109T064932Z-build-3cd44e85c3c5/candidate` built
and was deployed as release
`200a9436124fe85e6c7b66c9276bab303a8d35b2d74d5c88870f1c1bd48f1fe3`
using an 11 MB delta, after guarded deletion of the oldest game backup
`0c78f922de3e19ba22380a20c5a11ca6e216e54e9b3e4f3db6ea5437e23f7f2f`
(receipt `20261109T065142Z-guarded-retention-c02b99b5a34f`). A focused
audio-on, no-save Veldin→Novalis test in session `20261109T070155Z-21290`
reached Novalis asset setup but the kernel OOM-killed the game at 529,380 KiB
anonymous and 118,480 KiB file RSS. Its log was preserved at
`work/handheld/novalis-transition-focused/first-attempt-game.log` and its
disposable SD2 wrapper was removed. The next source change retires hidden
actor caches and decoded old static data as well, and trims after replacing
the old Level before destination startup. Build
`work/handheld/20261109T071032Z-build-6b5d7f10a7c4` passed, was deployed as
`00071b910e33b29ca7add9c75ad19d3706c3c2f3f5a284a69bac41eb66188b32`, and
is now selected by Ports. An audio-on, no-save, movie-skipping retest completed
the 00→01 swap, reached level entry, and survived its 120-second window without
an OOM. The captured frame shows Ratchet in Novalis; evidence is in
`work/handheld/novalis-transition-focused/second-attempt/`. The arrival scene
was suppressed, save/load remains untested, and the 11.54 FPS aggregate includes
loading and a 33.7-second interval; it is not a steady-gameplay measurement.
The disposable test wrapper/runtime and the earlier finished
`/mnt/sdcard/rerac/port/acceptance-20261109T055215Z` wrapper were removed after
collecting evidence; installed data and card slots were preserved.
The older
game backup `efbd111f84d94763b5727347c77984e673b1897cbc613b12159ffbf64e3e5149`
was removed under receipt `20261109T071103Z-guarded-retention-79f70aeef61b`.
On a destination load error, current travel incorrectly advances and can stay
blank after scenery retirement; implement retry/error handling before claiming
robust failure recovery. The earlier
`064318` candidate has an incorrect per-generation retirement guard and must
not be deployed. The user confirmed they have no player saves; preserve any
existing SD2 test slots nonetheless. Save/load remains unconfirmed.

**Current handheld playtest, 2026-11-09:** SD2 Ports entry
`/mnt/sdcard/ROMS/PORTS/ReRAC.sh` selects game release
`00071b910e33b29ca7add9c75ad19d3706c3c2f3f5a284a69bac41eb66188b32` and
runtime release `5badaa580dd704761c5b4c2488df74bdecabb3241da018661618f1472204dafe`.
The game passed the previous OOM point: title and boot scenery retired, Veldin
loaded, its opening scene finished, and the device displayed Ratchet by the
ship. The user confirmed the physical left stick and Start both work, and
reported that the picture and sound look and sound good. Earlier synthetic
input tests did not establish pause/exit and are not evidence against the
user's physical-control report. A request for human save/load feedback is
pending. The earlier live session ended in the Novalis transition OOM above;
the installed replacement has passed the focused transition test described above.
Slots 1–3 were created by the test; keep them, since the user may
now have made progress. Settings and card are under `/mnt/sdcard/rerac/port/`.
Other planet transitions, full-game completion and current-build performance
across the game are not established. Audio logs reported underruns despite the
user's positive sound feedback. The original performance work was committed as
`3671739`; the playable-port and transition fixes remain uncommitted.

**Playable-port work in progress, 2026-11-09:** The user requested a real
Ports entry, normal frontend, new game, save/load, audio, and a fix for the
dark handheld display. The earlier performance state was committed as
`3671739`; the newer interactive-port edits are uncommitted. The new ARM game
candidate `work/handheld/20261109T043939Z-build-2dfe7db7fb2e/candidate` and
quarter-error runtime candidate
`work/handheld/20261109T044629Z-build-bridge-runtime-c68f8ed20dfe/candidate`
built successfully. Their SD2 release IDs are respectively
`e864f2701e3eeee396f6afe98a618b5bae00b89167bc2fba01435367d45a00ba` and
`1c519297038c1a649d2d2afa070a1ad5d28a418478494110b0ab1f840d71a8bf`.
The ARM build discarded profile counts in a changed direct-present system
wrapper; prior FPS evidence does not prove the new build's performance.

The private entry was installed as `/mnt/sdcard/ROMS/PORTS/ReRAC.sh`, with
its configuration and persistent card under `/mnt/sdcard/rerac/port/`. The
shared runtime image was **moved**, not copied, from lab run033125 to
`/mnt/sdcard/rerac/port/runtime.squashfs`; do not remove it when pruning lab
runs. The two oldest lab release directories `sha256-adf7ce33e2e00acb29b9f9d3d55d1cf828464beae38df28161ad5f233483f57d`
and `sha256-e628cc62f46efebc31008251692cc15a0dcb865285734b236e68d9c3e512b694`
were removed by guarded-retention receipt `20261109T044334Z-guarded-retention-019918c638c1`.
Each release category now has the new candidate and two older backups. No
game-data revalidation occurred. Runtime cleanup must preserve installed port
dependencies and user saves.

The launcher sets a first-run 192p preference, keeps sound on, restores the
system backlight after temporarily lifting low brightness, and supports a
final-present brightness setting and Start+Select hold to exit after card work.
The new interactive environment contract passed one focused test; eight
existing runtime filters and the feature compile check also passed. A physical
interactive launch/menu/save/load check is currently in progress. No claim of
successful launch, correct panel brightness or complete-game playthrough should
be made until there is corresponding evidence.

**First interactive run:** The actual Ports script launched through the muOS
foreground handoff and showed the opening/title flow, but then panicked in
`world_indices::compact` on a tie index from the previous world after the
title world's shorter LOD state replaced it. The game returned to muOS; the
empty SD2 card and logs were preserved in
`work/handheld/20261109T045251Z-port-interactive-acceptance/`. Menu input,
save/load, panel brightness and audible output were not established. The fix
binds each terrain/prop index stream to its creating LOD resource and suppresses
it while a different world owns the active resource. The focused regression
passed; replacement ARM build `20261109T050108Z-build-87f645f7c416/candidate`
passed, and the Ports entry now selects SD2 game release
`b698c6e9dc0026ad058a784cb1056040757370f2177cb8d608d124707dfc68c7`.
Old game backup `sha256-97c4ec5864e3235341634c82041036e05e8cf2205038fc1e798bf86feb288357`
was removed under receipt `20261109T050108Z-guarded-retention-22162b700c41`;
the current game and two older game backups remain. The corrected game has
displayed the title world and continued into attract movies without the earlier
bounds panic. Menu input and save/load have not yet been established.

**Interactive New Game memory failure:** Corrected game b698 reached the main
menu, accepted Start, New Game, card creation and slot 1, and played the
opening movie. The device then OOM-killed it while level00 loaded: kernel
reported anonymous RSS 423,088 KiB and file RSS 225,616 KiB. The SD2 card was
preserved with `save0.bin` through `save4.bin`; loading a save, real gameplay,
audible output and completion are still unproven. Audio reported underruns.
The live screen backlight reached160 while the saved muOS setting remained48.

The pending memory fix releases covered title-world data and title-only render
entities after the front end ends, preserves transition state/audio/UI, and
defers handheld level loading briefly to let assets retire. Feature compile
check passed. An independent review found that title camera cleanup needed its
`shown` flag preserved; that was fixed before restarting the ARM build. The
current frozen candidate build is
`work/handheld/20261109T052819Z-build-ea3945871225`; it passed and was published
as SD2 release `efbd111f84d94763b5727347c77984e673b1897cbc613b12159ffbf64e3e5149`.
The Ports entry selects this build; its physical memory effect is pending. The
title-crashing game release `sha256-e864f2701e3eeee396f6afe98a618b5bae00b89167bc2fba01435367d45a00ba`
was removed under guarded-retention receipt
`20261109T052738Z-guarded-retention-18c5c30870cb`, retaining the b698 active
release, earlier 0c78 backup, runtime and all user data.

**Memory retest:** efbd reached level00 parsing and the level swap after
logging the title-world retirement, but the kernel OOM-killed it while Veldin
render geometry was being created (anonymous RSS 468,064 KiB, file RSS
183,920 KiB). New Game and card creation worked; gameplay and Load Game remain
unproven. The next source change also retires the hidden boot world's static
terrain, props, shrubs, sky and stars during the already-blanked frontend
transition, including dormant meshes. It preserves the flight sky layer,
game state, actors, audio and UI. Feature compile and independent lifecycle
review passed; ARM candidate `20261109T055215Z-build-d7540e43e76f` was built.
The obsolete b698 game was removed under receipt
`20261109T055216Z-guarded-retention-c459c34d12e2`; efbd, 0c78, runtime,
shared image and both test saves were retained.

The expanded cleanup ARM candidate subsequently passed and was published as
SD2 release `b7397aed6eb91a84cea295553cace26244878b80bdb7d13a004702425f6bfd68`.
The Ports entry now selects it. A same-transition physical run is beginning;
its outcome and full-game playability are not yet established.

**Build ownership correction:** The interrupted supervising session for
`20261109T052723Z-build-256a7d656f92` left its compiler running; its recorded
build completed despite the apparent interruption. Replacement build052819
waited for the same build-directory lock and took566.24 seconds. Before
starting a replacement after interrupting a build, ensure the owned compiler
and process group have actually exited; an interrupted outer session alone
does not establish that Cargo is free. No repeat build or device check is
needed for this historical correction.

**Playable-port handoff, 2026-11-09 UTC:** The current user priority is a
muOS Ports entry for human playtesting, with menu, new game, save/load, audio,
controls and brighter presentation. See the concise [performance and status
handoff](../plan/handheld-performance-handoff.md) before the historical notes
below. The Nebula simplifier was screened locally only; its ARM build completed
on the host despite interruption of its supervising session, and no device
release was deployed. The automatic class-sized
palette policy is staged but also has not been built or deployed. Historical
sampled performance does not establish full-game completion or an everywhere
30 FPS floor. SD2 and user-save preservation remain mandatory.

**Nebula simplifier local screen, 2026-11-09 04:10 UTC:** Scoped source now
permits existing quarter-error baked-prop simplification on Nebula06 only when
explicitly enabled; `auto` stays limited to09/15/16. Focused Rust policy and
native runner filters passed; independent review found no scope blocker. Local
45s ON040725 passed audit and emitted actual simplified-geometry marker; same
candidate OFF041013 is active. Require >=15% fewer comparable selected indices
in both900–1200 and1200–2100 phases with no >2% native FPS loss before any
visual/device followup; check U16 fallback. No ARM build, data check or profiler.

**Workflow-only review, 2026-11-09 04:08 UTC:** Name the actual frozen
candidate in both commands: failed OFF034039 used a run folder; corrected
request followed39.32s later, without a rendered duplicate. For aggressive
quality cuts, an early representative image can reject an option before a
timed pair; cap120's two renders took127.70s before visual rejection, a
conditional opportunity rather than proven wasted time. Reusing existing
same-candidate OFF035539 saved another64.30s control render. Keep failed
audio audits recorded; no extra verification. Next review04:38 UTC.

**Nebula dense-palette eligibility screen, 2026-11-09 04:02 UTC:** No-build
native ON040047 enabled dense + class-sized packing and both activation
markers fired. Against same-candidate OFF035539, ticks600–1200 had19.015MB/
1,422 partial spans vs18.917MB/1,420: no reduction, despite comparable
world/actor activity and361.12/350.82 native FPS. The predeclared byte/span
gate failed; no device test or auto-scope expansion. OFF035539's retired
small-prop flag was0, so ON replayed its otherwise identical034119 options
on the same frozen035247 candidate without restoring the removed prototype.
No data check or new profiling. Nebula033125 remains the current SD2 image.

**Nebula small-prop-only screen rejected, 2026-11-09 03:57 UTC:** Local-only
prototype preserved original distances for large/invalid bounds, and capped
only small props with no global cap. Same-candidate45s ON035247/OFF035539
passed audit with activation only ON and comparable actor activity. Selected
indices fell only1.6% in ticks900–1200 and1.4% in1200–2100, missing the
predeclared15% gate; native FPS364.15/350.82 (+3.8%) is insufficient alone to
establish a device benefit from this small work change. Prototype, test and
native forwarding were removed; no image/device run, data check or profiling.

**Nebula cap160 rejected visually, 2026-11-09 03:47 UTC:** Same-candidate
frame900 cap160 034650 versus uncapped034458 still removes the central green
station module and connecting structure. Reject this cap for quality, with no
device run. Existing size-aware cap is hard-scoped to Kalebo/cap200 and was
physically neutral there; no Nebula benefit is established. Investigate a
more selective or lossless option from existing evidence, without new profiling.

**Nebula cap120 rejected visually, 2026-11-09 03:45 UTC:** Same-candidate
native timed cap120 ON033910 vs uncapped OFF034119 passed audit with ~50%
fewer selected world indices in ticks900–2100 and368.51/365.60 FPS. However
frame900 cap120 ON034358 versus uncapped OFF034458 removes the prominent green
station shell and connecting structure, leaving obvious holes; this exceeds
the user's accepted quality tradeoff. No device run. One no-build cap160
frame900 is authorized against saved OFF to check visual feasibility before
any timed pair. First OFF attempt034039 failed before rendering due to an
incorrect candidate path; corrected OFF used candidate014357. No data check.

**Nebula cap120 local screen, 2026-11-09 03:39 UTC:** Existing traversal
033125 had ~182k–212k world indices and small palette uploads; user permits
distant detail reductions. Native no-build45s cap120 ON033910/uncapped OFF
pair is underway on candidate014357, with033125 walk/sweep and explicit
terrain/prop U16, fresh/relevant keys and audio. Both replace preset cap
dispatch with explicitly pinned equivalent options; the cached-world policy
remains enabled. Gate >=15% fewer selected indices in comparable900–1200 and
1200–2100 phases and no >2% native FPS loss before any visual/device followup.
Single Rodio error in033125 occurred after measurement/capture, but audit
remains failed; do not infer cause or suppress it. No new profiler/data check.

**Workflow-only review, 2026-11-09 03:38 UTC:** Chain prewritten OFF directly
after custody/cleanup: Rilgar ON result→OFF request81.15s included65.82s to
cleanup receipt and15.33s more, recoverable share unknown. Use established
escalated Podman initially; one known sandbox failure recurred, delay unmeasured.
Prepare conditional device command during local scout review; Nebula accepted
scout→device request91.30s included necessary review/setup. The longer scout
render32.44s established a new endpoint and was useful. Next review04:08 UTC.

**Nebula traversal below strict target, 2026-11-09 03:34 UTC:** Physical
audio-on45s walk/sweep033125 on game0c78/runtime b776 averaged33.555 FPS,
windows37.5/34.5/30.0/31.6/31.4/31.4/33.9/36.5/36.1 and actual2685 ticks/
59.666Hz. One270.62ms frame, p95 36.59ms. Audio counter21 underruns/0 drops,
but a separate Rodio buffer underrun/overrun error caused the audit to fail;
controller lifecycle passed. Peak531,079,168B/failcnt0, no reset. Dense and
variable palettes OFF, policy1:392188:392188:392164. This is not a passing
strict >30/audio-clean result. Image031836→033125 was zero-copy; guard033427
removed only image-free031836. Current image:
`/mnt/sdcard/rerac/lab/runs/20261109T033125Z-device-game-987fb7860cbc/runtime.squashfs`.
No repeat/data check/new profiling.

**Nebula traversal coverage, 2026-11-09 03:31 UTC:** Camera-only115505 passed
after older moving samples had been substantially slower; walking remained
uncovered. Native scout032741 short walk was grounded but barely changed view;
longer032919 `600–719:stick 0 0.5` reached a distinct grounded deck position,
with no reset. One no-build45s audio-on physical run033125 is active on game
0c78/runtime b776 with that walk and camera sweeps900–2099, current versioned
policy, saved dense/variable OFF and quality settings. Image031836 is the
zero-copy source; guard-clean it only after custody receipt. No data recheck or
new profiler/counters.

**Rilgar class-sized palette physical pair, 2026-11-09 03:21 UTC:** On game
0c78/runtime b776 and the saved45s audio-on walk/attack/pan, ON031447 averaged
32.945 FPS, post-start windows35.1/32.6/31.5/31.1/31.9/32.7/34.5/33.3;
OFF031836 averaged33.327, windows34.8/33.3/31.7/30.9/32.1/31.9/34.5/35.3/
35.5. Actual60.004/59.989Hz, audio21/19 underruns and0 drops, peaks494.1/
504.5MiB/failcnt0, no reset or >250ms frames, audits clean. ON packed marker
present, OFF absent. This pair does not establish a gain; leave Rilgar05 out
of staged variable auto. Handoffs were zero-copy; guards031819/032116 removed
only image-free030742/031447. Current reusable image:
`/mnt/sdcard/rerac/lab/runs/20261109T031836Z-device-game-16193f2d8a0f/runtime.squashfs`.
No game-data check or new profiling.

**Rilgar class-sized dynamic palette pair, 2026-11-09 03:14 UTC:**
Physical45s audio-on ON031447 is active on installed game0c78/runtime b776,
replaying202606's walk/attack/pan with dense ON and variable ON; OFF follows
with only variable disabled after exact activation/custody gates. The current
image source is Batalia OFF030742; handoffs must be zero-copy, with immediate
exact image-free predecessor cleanup. Staged variable auto scope is now
Umbris07/Batalia08/Gaspar09, based on sampled ON/OFF physical pairs; Quartu15
remains outside scope. Focused Rust policy test and auto-marker harness passed;
explicit variable-OFF marker audit now covers automatic base-dense policy too.
No new build, full verification, data check or profiler.

**Batalia class-sized dynamic palette physical pair, 2026-11-09 03:11 UTC:**
Same installed game/runtime, 60s factory approach: ON030424 averaged35.50 FPS,
windows39.6/38.8/40.1/38.3/40.1/37.2/32.0/31.8/31.4/31.7/31.7/35.4;
OFF030742 averaged35.03, windows37.5/38.0/39.1/40.9/38.5/39.8/33.0/31.0/
30.7/29.9/30.2/33.6. Both ~60Hz, no reset or >250ms frame, audio23/22
underruns/0 drops, peak465.1/458.0MiB/failcnt0; audits clean. ON marker
present, OFF absent; modest mean and1.5FPS worst-window difference from one
pair do not prove whole-planet performance. Image handoffs zero-copy;
guard031101 removed only image-free030424. Variable auto scope08 is staged,
not yet in installed0c78; avoid a separate84MB game write solely for policy.

**Workflow-only review, 2026-11-09 03:08 UTC:** Continue runtime-only policy
updates when the installed game supports the semantics: Quartu reconstructed
473,686B instead of84,603,574B (about84.13MB less SD2 writing). Name exact
same-game/settings controls in tickets; reusing023636 avoided its150.52s SSH
wall. Prepare conditional timing/capture pairs up front; recent local pair
boundaries39.71s/29.99s include processing, recoverable share unknown.
Batalia result→OFF request36.40s included cleanup. No additional verification;
next workflow review03:38 UTC.

**Batalia class-sized dynamic palette comparison, 2026-11-09 03:04 UTC:**
No-build physical60s audio-on factory approach ON030424 is active on installed
game0c78/runtime b776, replaying203616's walk2100–2299 and camera sweeps
2400–3599. Dense ON in both arms; variable ON vs OFF is the only intended
change. Require actual packed-slot marker before OFF, normal audio/ticks and
clean lifecycle. Image025939 is the zero-copy source; guard-clean only the
image-free predecessor after each custody receipt. No data check/profiling.

**Quartu runtime policy factory-route result, 2026-11-09 03:02 UTC:**
Audio-on025939 used installed game0c78/runtime b776, policy
`1:392188:392188:392164`, terrain overrides unset. It selected LOD1/U16 and
compacted175,967→46,875 vertices/101,886 indices with zero fallback, averaging
35.83 FPS; windows38.2/37.2/35.0/33.0/33.0/32.8/34.3/39.6/39.5, actual
~59.99Hz, p95 36.32ms/max50.64ms, audio24 underruns/0 drops, peak481.6MiB/
failcnt0, no reset. This is one distinct route, not whole-level qualification.
Image025204→025939 was zero-copy; guard030242 removed image-free025204.

**Quartu LOD1 policy runtime, 2026-11-09 02:59 UTC:** Physical LOD1+U16
025204 on hard route averaged36.22 FPS, windows37.7/37.2/31.6/32.7/32.8/
34.7/40.2/40.1/39.2, ~60Hz, p95 36.32ms/max61.54ms, audio25 underruns/0
drops, peak481.0MiB/failcnt0, no reset/hitch. Same-game/runtime saved LOD0
OFF023636 averaged34.75, minimum30.0; one pair, so causal precision limited.
LOD1 compacted to46,875 U16 vertices with no LOD0 fallback; reviewed frame
retained the route. Runtime025800 sets default planet-policy masks
392188/392188/392164 (adds Quartu15 to LOD1 and terrain U16); focused tests
passed3/3 and independent review passed. Guard025829 retired only old runtime
571657; delta025848 published runtime b77655ba57bcd2778e6c31bef9766c89ce4266b3860706d49088bbc9eed08121
(11,407B transferred/473,686B reconstructed) against5a96. No game rebuild.
Distinct audio-on Quartu factory route025939 is active with new runtime policy,
terrain overrides unset, dense ON/class-sized OFF, image025204 zero-copy.
Clean image-free025204 only after custody receipt. No data recheck/profiling.

**Quartu compact LOD1 screen, 2026-11-09 02:52 UTC:** Native ON024440 vs
same-candidate OFF024624 on the hard route reduced selected world-index means
~18.8–19.2% over ticks900–1800 with comparable actors/particles; native FPS
381.17/378.90 (+0.6%). LOD1 compacted175,967→46,875 vertices/101,886
indices, zero LOD0 fallback. Same-candidate frame1200 ON024859/OFF025013
both showed coherent floor, rails and factory; reduced fidelity is allowed.
Physical audio-on ON025204 is active on installed game0c78/runtime5a96 with
explicit LOD1+terrain U16, matching saved OFF023636 in all other requested
settings/script; do not repeat OFF. Image023636 is zero-copy source and should
be cleaned only after custody receipt. No build, data check or new profiler.

**Workflow-only review, 2026-11-09 02:38 UTC:** Chain prewritten OFF after
the existing ON activation/custody gates; recent ON-result→OFF-request gaps
were131.79s/44.88s/53.81s including cleanup/preparation, recoverable share
unknown. Take planet, level, run IDs and image predecessor from the current
receipts when reporting; this prevents stale Umbris/Gaspar labels and wrong
predecessor names without adding a verification stage. Bundle staged scoped
policy with a justified later game publication. Next review03:08 UTC.
Quartu OFF023636 currently owns the reusable SD2 image; guard023938 removed
only image-free023310.

**Quartu class-sized palette physical pair, 2026-11-09 02:39 UTC:** Same
game0c78/runtime5a96 and45s audio-on hard route: ON023310 averaged34.42 FPS,
windows37.4/35.2/32.6/30.1/30.8/30.8/34.4/38.8/38.8; OFF023636 averaged
34.75, windows37.6/35.8/30.0/30.8/30.6/31.0/39.1/39.2/39.0. Both ~60Hz,
audio20/23 underruns,0 drops, peaks483.4/485.2MiB/failcnt0; no reset or
>250ms hitch and both audits passed. ON actual packed-slot marker present,
OFF absent. This pair does not establish an improvement; automatic scope
remains Umbris07/Gaspar09. Image moved022325→023310→023636 zero-copy;
guard023617 removed image-free022325; tester is guarding cleanup of023310.
No dataset check, new profiling or binary deployment.

**Quartu class-sized palette coverage, 2026-11-09 02:33 UTC:** No-build
physical45s audio-on hard-route ON023310 is active on installed game0c78/
runtime5a96, replaying083537, dense ON in both arms, variable ON/OFF only.
Use image022325 zero-copy; guard each image-free predecessor after custody.
Host supports explicit OFF with old runtime only when the frozen game advertises
variable-v1 but not variable-auto-v1; new auto-capable games still require
forwarded0. Focused compatibility filters passed3/3 (023225), independent
review found no blocker. No data check, build or profiler.

**Scoped class-sized auto policy staged, 2026-11-09 02:32 UTC:** A future
planet-performance build selects class-sized dense packing on Umbris07 and
Gaspar09, re-evaluating each level; explicit0/1 overrides and dense OFF takes
precedence. Auto emits a level decision even for excluded starts, preserving
later-travel behavior in replay; old fixed-block receipts pin OFF. Scoped Rust
policy test and focused runner/replay/audit tests passed, including excluded
start/transition and old-runtime compatibility. This auto policy is staged,
not installed; current0c78 requires explicit variable ON. Bundle with a later
worthwhile game update instead of writing84MB just for policy.

**Gaspar class-sized palette device pair, 2026-11-09 02:26 UTC:** Same game
0c78/runtime5a96, 45s audio-on combat route, dense ON in both. Variable
ON022020 averaged31.99 FPS, windows30.8/32.6/32.0/31.8/30.8/30.7/30.7/
32.4/33.9; OFF022325 averaged29.29, windows30.2/30.8/26.5/28.3/27.0/30.3/
29.0/30.7/32.0. Actual ~60Hz both, p95 35.88/45.07ms, peak440.7/445.5MiB,
failcnt0, audio15/20 underruns and0 drops; no reset, clean audits. ON marker
present, OFF absent. One pair shows +9.2% average and ON clears every window;
workload variability limits causal precision. Image handoffs zero-copy;
guards022312/022606 removed only image-free021353/022020.

**Class-sized dynamic palette physical ON, 2026-11-09 02:13 UTC:** Audio-on
Umbris interaction020907 on game0c78/runtime5a96, dense and class-sized ON,
averaged37.447 FPS; all five-second windows exceeded30:54.2/40.6/45.9/44.1/
40.7/35.8/31.4/31.7/32.5/32.1/32.6/32.7. Actual59.701Hz; report fixed-game
rate59.93Hz, p95 36.54ms/max57.93ms, audio21 underruns/0 drops, audit clean;
actual packed-visible-slot marker present. This is one route; comparison and
peak memory pending. Image moved011524→020907 with copied_bytes=0; guard021326
removed only image-free011524. Same-binary OFF021353 is active, with identical
script/preset/audio/dense ON and class-sized switch OFF. No dataset recheck.

**Class-sized palette device pair, 2026-11-09 02:09 UTC:** Same-candidate
frame2310 ON014924/OFF015047 were exactly equal in RGB; both audits passed.
Focused device-option/compatibility/activation tests passed4/4 (015358).
ARM PGO/ThinLTO game015558 and quarter-error/policy runtime020223 passed.
The reported27,292,168-count `world_indices::compact` Bevy wrapper mismatch
is identical to the prior194511 build, not a new warning. Guard020420 retired
only old game706451/runtime1899; runtime delta published5a96d2046704094039c753518fcbaa4b475de2e975c39fb08a8baa70e7f3b40d
(11,364B transferred/473,322B reconstructed) and game delta published
0c78f922de3e19ba22380a20c5a11ca6e216e54e9b3e4f3db6ea5437e23f7f2f
(10,101,469B transferred/84,603,574B reconstructed). Physical60s audio-on
Umbris interaction ON020907 is active, same preset/script as004347, dense ON
in both arms and class-sized switch ON vs OFF. Image011524 is zero-copy source;
chain exact image-free cleanup after each successful custody receipt. Preserve
shared data/saves and at most two older release backups. No dataset recheck,
new profiling or counters. Workflow review dispatched02:09.

**Umbris class-sized dynamic palette gate, 2026-11-09 01:49 UTC:** Same
candidate ON014357/OFF014644, dense/audio ON, produced409.12/404.19 native
FPS and ~59.72Hz. Existing summaries between tick2100–2400 showed similar
selected indices85,232/85,306, upload bytes45.36/69.94MB (−35.1%) and
partial spans3,255/3,828; at2400–2700 indices70,459/69,980, bytes44.02/
57.64MB (−23.6%) and spans2,970/3,675. Counts exclude full upload calls.
Both audits passed and the actual compact-visible-slot marker appeared only
ON. A targeted same-candidate frame2310 ON/OFF comparison is underway before
any device build. Current SD2 runtime image remains in OFF011524; guard012915
removed only image-free004347/011113. No game-data check/new profiler.

**Umbris class-sized dynamic palette local screen, 2026-11-09 01:46 UTC:**
Default-off experiment retains authoritative full CPU slots but packs each
visible dynamic class's shader-readable prefix into the existing GPU mirror.
Bounds cover high/metal and nonidentity low joints; before writing bases an
active unsafe class forces the original fixed layout for that frame. Hidden
slots use the same mode exclusion as the upload. Focused dense filter passed
3/3 (014331); independent review found no concrete blocker for supported
slot-bounded classes. First whole-level fallback013441 did not activate because
hero class0 exceeds the dynamic slot. Revised scan013907 also did not compact;
an OFF run was accidentally started before its exact activation marker was
checked and both were ~405.9 native FPS. After matching the hidden-slot mode
exclusion, ON014357 did emit `class-sized dense dynamic palette packed a
visible slot`, passed audit and averaged409.12 native FPS/~59.72Hz. Matching
OFF014644 on the same candidate is active; require comparable tick2100–2700
work and >=20% fewer existing upload bytes without materially more counted
spans, or >=3% native FPS, before further work. Counts exclude full uploads.
This is local only; no game-data check/new profiling/device write.

**Workflow-only review, 2026-11-09 01:38 UTC:** Chain exact predecessor cleanup
after image custody before independent local jobs; cap120 OFF result to cleanup
receipt was11m17s including other work, so recoverable delay is unknown. Review
scene eligibility before freezing a local candidate: nonactivating013441 used
82.23s compilation plus67.96s render before its fallback was understood. Prepare
the next matched device command in advance; cap100 result to cap120 request
was96.22s including interpretation. No extra verification; next review02:08.

**Umbris cap pair / fresh local result, 2026-11-09 01:20 UTC:** Same explicit
settings/game/runtime and interaction script, cap100 ON011113 averaged37.047
FPS and cap120 OFF011524 averaged36.628; both had a29.7 FPS worst five-second
window and ~59.7 actual ticks/s. The shorter cap did not clear the target and
is not promoted. Both retained audio; detailed OFF cleanup/custody pending
tester report. Native fresh-index ON011735 averaged404.953 FPS vs saved
cap100 OFF005626 414.795 (−2.37%), missing the predeclared −2% gate; no
conditional frame capture or physical fresh-index run. No new profiling,
data check or game/runtime deployment.

**Umbris fresh-index local screen, 2026-11-09 01:17 UTC:** In parallel with
physical cap120 OFF011524, native50s run011735 is active against the saved
cap100 OFF005626 candidate/options, changing only explicit fresh world-index
allocation ON; shared slabs remain OFF. Existing profile line should say
fresh_world_indices=1/shared_mesh_slabs=0. Compare normal FPS, matched scene
progression and indices; only if comparable and no worse than2% capture
frame2310 against saved cap100 OFF005315. The optimization preserves geometry
but can increase retained GPU allocations, so physical peak/failcnt/audio
matter. No build/data check/new profiler/counters.

**Umbris cap100 device ON, 2026-11-09 01:15 UTC:** Physical audio-on60s
011113 using explicit cap100 and preset-equivalent Umbris options measured
37.05 FPS; windows51.8/42.4/42.8/43.8/41.1/33.7/29.7/31.5/31.7/32.0/
32.3/32.3, actual3583 ticks/59.711Hz, p95 38.44ms/max88.53ms, no >100ms
frames; audio16 underruns/0 drops, peak450,633,728B/failcnt0. Requested
geometry/prewarm/dense markers active, no reset and clean audit. The29.7 bin
misses >30; matched cap120 OFF011524 is now active using same explicit
settings/script. Image moved004347→011113 zero-copy; preserve until OFF
custody is confirmed and then guard exact image-free predecessors.

**Umbris cap100 physical pair, 2026-11-09 01:11 UTC:** Same-candidate local
frame3000 cap100 010229 vs cap120 010410 showed the shorter cap removes a
distant right-hand tower while preserving the nearby bridge/route; frame2310
was also coherent. Tester is running physical60s audio-on cap100 ON011113,
with cap120 OFF to follow. Since numeric caps replace the planet preset, both
explicitly retain observed Umbris LOD1/terrain U16, prop U16, relevant keys,
fresh OFF, guarded hold OFF, additive/fade prewarms, dense ON and identical
interaction script. Game97c4/runtime e628 reused; image004347 zero-copy.
Guard image-free predecessors only after each image-reuse receipt. No data
checks, new profiler or counters.

**Workflow-only review, 2026-11-09 01:08 UTC:** Request the timed summary when
the gate needs selected indices; the earlier capture showed only tie counts.
Prepare equivalent numeric-cap requests while local visuals render and choose
event-bracketing captures in advance, executing the second only when needed.
The frame3000 ON/OFF pair consumed177.41s, numeric-pair render gap20.65s and
image-pair gap12.78s; result-to-next-request gaps include necessary analysis,
and recoverable time is unknown. No duplicate benchmark or added validation.
Next workflow-only review01:38 UTC.

**Umbris cap100 timed native pair, 2026-11-09 01:02 UTC:** Same-candidate
audio/dense ON50s runs cap100 005626 vs cap120 005754 yielded414.795 vs
410.108 FPS (+1.14%, not physical), ~59.72Hz both. Between tick anchors
2100–2400 selected-world-index means71,450/85,176 (−16.1%); 2400–2700
59,375/70,088 (−15.3%), with closely matched actor pose counts/progression.
This meets the geometry gate. Same-candidate frame3000 cap100/cap120 captures
are underway for quality review; no physical test has yet been dispatched.

**Umbris cap100 local screen, 2026-11-09 00:56 UTC:** Same-candidate frame
005315 versus cap120 frame003830 at2310 retained a coherent nearby route and
crate-impact scene; visible tie counts fell121→96 (−20.7%), a proxy rather
than selected-index count. A50s cap100 ON005626/cap120 OFF native pair is
underway with audio/dense ON and the full physical004347 script. Require
matched2100–2700 selected indices at least10% lower before same-candidate
frame3000 visual captures or device work. No build/data check/new profiling.

**Umbris slow-window comparison, 2026-11-09 00:53 UTC:** Existing logs align
004347's27.9 FPS bin approximately to ticks2100–2400, covering the walk and
SQUARE pulse but not isolating either. Same-build dense ON baseline203132 had
31.7 in the following2400–2700 bin versus30.8, and31.6 versus30.3 in
2700–3000. During2100–2400 world indices were82,146–85,494 vs84,456–84,720;
actor counts and particle ranges were broadly similar. Aggregate sparse
uploads were41.70MB/703 partial updates/1,727 spans vs23.11MB/715/1,616;
partial counts exclude full fallback uploads. No >100ms frames. User-permitted
shorter static-prop distance is being screened locally: capture005315 changes
only cap120→100 against same-candidate003830, frame2310. Require a material
selected-geometry reduction and coherent nearby route before device work.
004347 owns the SD2 runtime image; guard004719 removed image-free003324.

**Umbris crate route below target, 2026-11-09 00:47 UTC:** Same installed
game97c4/runtime e628 and dense ON, physical60s interaction004347 reported
windows54.0/40.7/45.0/44.0/40.5/33.4/27.9/30.8/30.3/30.4/31.2/31.0;
36.12 FPS average, actual3584 ticks/59.708Hz. One window misses >30, with
max65.07ms and no frame >100ms, so this is not a ~1s stall. Audio22 underruns/
0 drops; peak483,225,600B/failcnt0; audit clean, no reset, prewarms ready.
Image moved003324→004347 with copied_bytes=0; guarded predecessor cleanup
is underway. Compare ordinary existing logs with same-build203132 before
choosing an intervention; no new profiling or counters.

**Umbris crate interaction, 2026-11-09 00:43 UTC:** Native scout003830
reused candidate002524 with the established walk and one SQUARE pulse at
2280–2284. In same-script frame2275 (004048) the wooden crate is beside
Ratchet; by frame2310 (003830) it is absent and a puff/debris appears. Both
audits passed and no reset was logged. Physical60s audio-on run004347 is
active on installed97c4/e628, dense ON, the scouted walk/strike and the
previous alternating75-tick camera sweeps extended through3599. Image003324
is its zero-copy source; clean it only after the reuse receipt establishes
custody. No build/deploy, data check or new profiler/counters.

**Workflow-only review, 2026-11-09 00:38 UTC:** After a confirmed host resume,
inspect the existing run/owned state and image custody rather than treating
suspended time as benchmark time; retry only after the original is terminal.
Use the already-established elevated Podman invocation initially. Prepare exact
conditional cleanup/control with the benchmark ticket: Pokitaru result to
cleanup was139.00s and Quartu116.58s, including tests, interpretation and
preparation, so recoverable time is unknown. Native ON render completion to
OFF start was35.37s including receipt processing. Compilation135.42s and
two renders68.08s were measured work; both physical image transfers were
zero-copy. No added verification stage. Next workflow review01:08 UTC.

**Quartu previously failing route passes, 2026-11-09 00:38 UTC:** Physical
run003324 on installed97c4/e628, audio on and dense dynamic layout ON,
replayed083537's short-walk/sweep. Windows39.0/35.9/34.4/30.6/30.7/30.7/
34.3/39.0/39.2; average34.81 FPS and actual2701 ticks/60.007Hz. No frame
exceeded100ms (max58.26ms), versus two ~1s frames in the older sample;
different builds mean the cause of improvement is not isolated. Audio23
underruns/0 drops, peak510,095,360B/failcnt0; audit/lifecycle clean, no reset,
and all10 additive/fade prewarm variants ready. Image moved002001→003324 with
copied_bytes=0; guard003752 removed only image-free002001. Current image is
`/mnt/sdcard/rerac/lab/runs/20261109T003324Z-device-game-6766461f1476/runtime.squashfs`.
This is one route, not whole-level proof. Umbris local frame2310 interaction
scout003830 is active; no device follow-up yet. Workflow-only review dispatched
00:38 with the recorded timings, no data checks/new profiling.

**Quartu previously failing route rerun, 2026-11-09 00:33 UTC:** Physical
run003324 is active on installed97c4/e628, replaying083537's audio-on45s
short-walk/camera sweep with dense dynamic palette ON. The previous sample
had windows29.4/24.3 and two ~1s stalls. Image002001 is the zero-copy source;
require the ordinary reuse receipt before removing its image-free predecessor.
No build, deployment, data check, or new profiler/counters.

**Pokitaru placed-palette screen rejected, 2026-11-09 00:30 UTC:** Same
frozen candidate native15s ON002524/OFF002849 kept dense dynamic layout on
and audio enabled. ON321.283 vs OFF318.774 FPS (+0.79%); both had ~60Hz,
clean audits, and the ON-only spatial marker. In the first25 comparable
world/activity summaries ON wrote23.64MB vs OFF18.97MB (+24.6%), with
1,102 vs1,083 partial updates and3,780 vs2,907 row spans. Later workloads
diverged; whole-log byte totals are not directly comparable. It missed both
predeclared gates, so no frame captures or device build were run. Removed the
level11 local switch and focused assertions; existing Gaspar behavior remains.
This is a local screen, not a claim about handheld performance.

**Pokitaru dense layout coverage, 2026-11-09 00:24 UTC:** Physical run002001
on installed game97c4/runtime e628, saved193137 forward route and explicit
dense ON averaged37.20 FPS; post-start five-second windows30.8/30.8/35.8/
35.8/40.0/40.4/39.7/38.1/39.3. Actual2699 ticks/59.976Hz; audio enabled,
24 underruns/0 PCM drops, peak493,727,744B/failcnt0, no reset/death, audit
clean. Dense marker active; image moved204008→002001 with copied_bytes=0.
This is one route, not an ON/OFF comparison or whole-planet result. The
tester is cleaning the two image-free predecessors under existing guards.

**Pokitaru placed-palette local screen staged:** Native-only explicit spatial
option11 selects the existing spatial placement on level11, without changing
the existing Gaspar preset or explicit0/1 behavior. Focused spatial tests
passed2/2 and render harness passed (`002400Z-spatial-palette-focused-tests`).
One same-candidate native ON/OFF screen is queued, keeping dense ON in both;
device benefit and broader visual behavior are unknown. No data check.

**Pokitaru retry, 2026-11-09 00:20 UTC:** Exact-path lstat found the runtime
image absent from203616 and present as a 55,398,400-byte regular file in
204008; no hash or dataset check. Replacement audio-on Pokitaru11 run002001
is active with the same installed game/runtime, saved route and explicit dense
ON, using204008 as its zero-copy source. Its source snapshot is frozen.
Require the ordinary image-reuse receipt before any predecessor cleanup.

**Pokitaru interrupted run resolved, 2026-11-09 00:16 UTC:** Bounded status
001606 found the device reachable at the idle menu, SD2 mounted, and no owned
lab processes or loops. Run204008 then terminated on its host SSH timeout,
with an empty device result and no runtime-image custody receipt. Do not use
it as an FPS result. The tester is locating the image at the exact old/new
owned paths before one already-authorized replacement; no rebuild, release
deployment, game-data check, or large image copy is intended.

**Pokitaru run and workflow review, 2026-11-09 00:15 UTC:** The existing
audio-on level11 run204008 is still live; its SSH log last reported preflight,
and its result is empty. That does not establish whether gameplay started.
Host journal records suspend 20:41:44–00:01:50 UTC, accounting for 3h20m06s
of the apparent delay. Python's monotonic wait deadline excludes suspend.
Preserve the original process/handle and inspect state before any replacement;
no dataset check. A bounded read-only status attempt did not launch because
automatic escalation review timed out; one retry was requested. Workflow review
found completed recent device SSH runs took140.71/151.33/152.51s, and suggested
checking process/receipt state on a substantial overrun rather than unchanged
polling. Cleanup took26.50/31.15/31.54s; no duplicate run or material handoff
waste established. Continue bundling policy changes. Next workflow review
00:38 UTC.

**Dense dynamic palette Batalia coverage, 2026-11-08 20:39 UTC:** Physical
run203616 used installed game97c4/runtime e628, explicit dense ON and the
saved150141 60s factory approach. Remap and actor-prewarm markers activated;
clean audit,35.580 FPS, post-start windows38.0/39.4/40.2/40.1/38.5/39.0/
32.1/31.9/31.5/31.5/31.1/35.2, actual3586 ticks/59.761Hz (fixed3600/
59.994Hz), p95 38.260ms/max64.052ms, audio24 underruns/0 drops, peak
459,124,736B/failcnt0. No death/reset; root saw a coherent rainy factory
frame. One route only; no same-build OFF or whole-planet claim. Image moved
zero-copy203132→203616; guard203923 removed only image-free203132. Current
image: `/mnt/sdcard/rerac/lab/runs/20261108T203616Z-device-game-97ca3228a51b/runtime.squashfs`.
Staged auto scope now covers05/07/08/09/15; not built or deployed yet.
No release publication, dataset check, new profiler/counters.

**Dense dynamic palette Umbris coverage, 2026-11-08 20:34 UTC:** Physical
run203132 used installed game97c4/runtime e628, explicit dense ON and134412's
saved60s crate/bridge approach. Remap activated; clean audit,36.99 FPS,
post-start windows54.1/40.3/45.0/44.0/40.7/35.1/30.2/31.7/31.6/31.4/31.9/
33.1, actual3584 ticks/59.714Hz (fixed schedule3598/59.948Hz), p95
37.335ms/max69.576ms, audio20 underruns/0 drops, peak485,941,248B/failcnt0.
No death/reset; root saw a coherent crate/bridge scene. This is one route,
not an ON/OFF comparison or whole-planet proof. Image moved zero-copy
202606→203132; guard203438 removed only image-free202606. Current image:
`/mnt/sdcard/rerac/lab/runs/20261108T203132Z-device-game-9589a6ccd95e/runtime.squashfs`.
Staged per-level auto now also covers Umbris07 (05/07/09/15); not built or
deployed yet. No release publication, data check, new profiler/counters.

**Dense dynamic palette Rilgar coverage, 2026-11-08 20:29 UTC:** Physical
run202606 used the existing installed game97c4/runtime e628, explicit dense
ON and111101's saved 45s walk/attack-input/pan route. Activation and audit
passed:32.975 FPS, post-start windows36.2/34.2/31.9/31.4/31.5/31.7/32.8/
34.7/34.2, 2700 ticks/59.996Hz, p95 34.749ms/max56.527ms, audio20 underruns/
0 drops, peak526,680,064B/failcnt0; no death/reset. Root saw a coherent
captured frame. This is one route, not a same-build ON/OFF or whole-planet
claim. Image moved zero-copy201039→202606; guard202857 removed only the
image-free201039. Current image:
`/mnt/sdcard/rerac/lab/runs/20261108T202606Z-device-game-56b02ff0f395/runtime.squashfs`.
Staged per-level auto policy now covers Rilgar05 as well as Gaspar09 and
Quartu15; it is not built/deployed yet. No new release publication, data
check, profiler or counters.

**Dense palette scoped preset staged, 2026-11-08 20:24 UTC:** The tested
explicit-ON layout is now staged for automatic selection only on Gaspar09 and
Quartu15 under the opt-in planet-performance preset. `DynMobys::new` resolves
the current level on each creation, so transitions enter/leave the scope;
explicit `0` disables and `1` enables independently of preset. Typed
`dense_dynamic_palette_auto` requests require a distinct game capability and
an exact per-level auto-policy marker. Replay pins historical untagged OFF
receipts to OFF and preserves recorded auto/explicit choices. The previous
runtime supports compatible requests only; explicit OFF/auto need the new
client. Two focused Rust tests and11 targeted fixture harness tests passed;
independent review found no blocker. This policy is **not yet built or
deployed**: installed97c4/e628 still require explicit ON. Bundle the scoped
policy with the next worthwhile game publication to avoid another ~84.6MB
SD2 reconstruction. Normal interactive launcher/preset/audio/save integration
is separate and remains unproven. Current SD2 image is in201039.

**Dense dynamic palette Quartu coverage, 2026-11-08 20:13 UTC:** Physical
audio-on factory-approach run201039 used installed game97c4/runtime e628,
recorded131331 controls/settings and dense ON; actual remap marker appeared.
It averaged34.17 FPS, post-start windows38.9/35.7/34.4/33.3/30.5/30.9/31.0/
34.2/39.1, actual59.991Hz/2700 ticks, p95 38.205ms/max54.091ms, audio21
underruns/0 drops, peak497,795,072B/failcnt0. Clean audit, no death/reset;
root saw a coherent factory frame with Ratchet grounded. This is one new
route on the installed candidate, not a same-binary ON/OFF or planet-wide
claim. Image moved zero-copy200258→201039; guard201338 removed only the
image-free200258. Current image:
`/mnt/sdcard/rerac/lab/runs/20261108T201039Z-device-game-a23894f68350/runtime.squashfs`.
No release deployment, game-data check, new profiler or counters.

**Dense dynamic palette physical pair, 2026-11-08 20:07 UTC:** Game194511
(SD2 release97c4ec5864e3235341634c82041036e05e8cf2205038fc1e798bf86feb288357)
and runtime194440 (e628cc62f46efebc31008251692cc15a0dcb865285734b236e68d9c3e512b694)
ran the same audio-on Gaspar combat script, with only dense_dynamic_palette
changed. ON200039 averaged32.199 FPS, windows30.4/32.2/32.0/33.1/31.1/33.4/
31.2/33.2/31.2, real60.020Hz/2701 ticks, p95 36.177ms/max54.302ms, audio
15 underruns/0 drops, peak449,400,832B/failcnt0. OFF200258 averaged30.210
FPS, windows30.7/30.6/30.0/28.9/29.5/30.0/30.4/32.7/28.9, real59.999Hz/
2701 ticks, p95 42.319ms/max56.707ms, audio18 underruns/0 drops, peak
479,608,832B/failcnt0. Both audits clean, no reset/death; ON marker present,
OFF absent. ON meets every-window >30 on this run; +6.58% overall is not yet
attributed pending existing phase/activity comparison. This is not full-level
proof. Retention195753 removed only old game fae889 and runtime ef466; runtime
delta sent11,282B/reconstructed472,759B, game sent12,931,511B/reconstructed
84,601,064B. Image moved zero-copy161014→200039→200258; guard200702 removed
only image-free161014/200039. Current image:
`/mnt/sdcard/rerac/lab/runs/20261108T200258Z-device-game-8e2efcd7b8ea/runtime.squashfs`.
No dataset check/new profiling/counters.

**Workflow-only review, 2026-11-08 19:46 UTC:** State metric semantics and
device escalation criteria before retiring a candidate: partial spans exclude
full fallbacks, and native throughput cannot alone establish Mali benefit.
The reconsideration was legitimate; restoration time is unmeasured. Update
mocked runtime capabilities with the contract: the missing fixture capability
cost36.57s from failed result to corrected pass, though harness execution was
0.256/0.235s. Prepare exact receipt-selected retirement, delta and paired-run
commands during ARM compilation; no added validation. Logged native compile
was126.09s, renders203.51s; ~244s focused-test compilation was needed build
work. Next workflow-only review20:16 UTC.

**Dense dynamic palette physical candidate, 2026-11-08 19:45 UTC:** Revisited
the earlier byte gate because counted partial spans exclude full fallbacks:
unpaced matched ticks300–1200 showed34% fewer aggregate bytes with similar
particles/world/actors, even though desktop FPS was flat. One exploratory
same-build audio-on Gaspar combat pair is justified to test Mali, not a claim
that the late29.7 window is fixed. Restored the default-off dense code from
frozen184951; frame900 ON193558/OFF193648 matched all RGB pixels. Focused
remap and bounded client/replay/legacy-runtime/capability/OFF-control tests
passed. Runtime194440 built with quarter-error and the existing policy. ARM
PGO/ThinLTO game194511 is frozen/building on the pinned image; compare its
profile mismatches before deciding publication. Current SD2 runtime image is
still in161014; no physical write or data recheck yet. If the pair proceeds,
retain at most three game/runtime releases, retire only exact receipt-backed
oldest releases, delta deploy, move the 55MB image zero-copy, use SD2 only,
and compare real ticks/audio/window FPS on the same game and script.

**Scheduler allocation-reuse screen rejected, 2026-11-08 19:34 UTC:**
Same-candidate unpaced ON192842/OFF193150 ran at260.649/260.720 native FPS,
59.981/59.997 actual Hz and clean audits; no >=2% gain. Actor pose-cache and
LOD cache checkpoint totals matched, though mid-sweep world indices and some
particle summaries differed. Focused reused-vs-fresh ordering test had passed;
the source/test/forwarding were removed. Native build took2m06s, with no PGO
profile and only established warnings. No ARM, SD2, data check or new
profiling/counter.

**Scheduler allocation-reuse local screen, 2026-11-08 19:29 UTC:** Gaspar's
scheduler scans over1,100 slots, but saved timing does not isolate allocator
cost. A default-off local screen reuses entries, output list and target vector
capacity for the full tick builder while recomputing every activity/group
decision and preserving group duplicates, class order and target publication.
Projected builders remain unchanged; output is still zeroed before scatter.
Focused fresh-vs-reused mutation/group/target test passed1/1 and independent
review found no blocker. Unpaced15s camera-only ON192842 is frozen/building;
same-candidate OFF follows on actual activation/clean audit/~60Hz. Require
>=2% FPS gain on comparable world/actor/particle phases before further work.
No new profiler/counter, dataset check, ARM build or SD2 write.

**Particle aligned-read screen rejected, 2026-11-08 19:20 UTC:** No-build
same-candidate ON191704/OFF191809 used a local shader overlay and normal
camera-only route. Both had clean audits, matching particle/world/actor
progression and59.999/60.053 real Hz; ON272.327 versus OFF277.470 native
FPS was1.86% slower. It missed the >=2% gain gate. Overlay plumbing was
removed; frozen artifacts remain. No visual/GPU follow-up, device action,
game-data check, profiling or new counter.

**Workflow-only review, 2026-11-08 19:16 UTC:** Keep retirement provisional
while one already-identified, bounded discriminator is pending; the paced
dense test was followed by a no-build unpaced question and later source
restoration, with recovery time unmeasured. Reuse frozen candidates and
prepared controls: the distinct unpaced pair rendered in64.98s without a
compile, and ON-result-to-OFF-render boundaries were27.88/26.32/26.63s
including review. Logged compilation/render work was162.77/196.78s; the
10m37s between the unpaced result and follow-up launch included implementation,
tests and review, not established idle. All failed gates stopped before ARM
or SD2 publication. Next workflow-only review19:46 UTC.

**Particle aligned-read local screen, 2026-11-08 19:17 UTC:** An exact
shader-only local overlay replaces the three aligned48-byte particle record
reads with existing aligned vertex-data helpers; count guarding, simulation
and frozen candidate assets stay unchanged. Independent review found no
blocker for candidate190852. ON191704 loaded the overlay with clean audit,
actual59.999Hz; the same-binary normal-shader OFF is in progress. Require
>=2% matched native FPS with comparable particle/world/actor activity before
visual or device work. No game build, profiling/counter, data check or SD2
write. Remove temporary overlay plumbing if the screen fails.

**Dense dynamic coalescing screen rejected, 2026-11-08 19:13 UTC:** The
same-candidate unpaced pair ON190852 (dense + coalesce)/OFF191111 (dense)
had clean audits, both activation markers,59.997/59.994 actual Hz and
279.718/281.503 FPS. Tick-aligned300–1200 phases had broadly comparable
world/actor/particle summaries. Existing partial-write counts were8,901/
8,747 (+1.76% ON), aggregate bytes129,987,200/126,973,088 (+2.37% ON).
It missed the >=10% partial-write-reduction gate. Full fallback calls remain
excluded, so this is not a total API-call comparison. Source, tests and
forwarding were removed; the prior native dense-only byte reduction has no
shown FPS benefit. No GPU readback, ARM build, SD2 write, dataset check or
new profiler/counter.

**Dense dynamic palette + coalescing local screen, 2026-11-08 19:08 UTC:**
The unpaced dense layout reduced aggregate bytes but increased counted partial
spans; full-fallback calls are not in that count, so total call overhead is
unknown. A distinct opt-in follow-up tags only the dense dynamic palette and
merges successful sparse rows into one tight staging rectangle only when it
adds <=25% bytes and occupies <=25% of the texture. This is not the rejected
full-fallback crop; old coalescing ran on a different, scattered layout. Both
focused reconstruction/remap tests passed; independent review found no
blocker. Existing counter now prints `partial writes` to describe the same
partial-call metric; it still excludes full-fallback calls. ON190852 is
frozen/building for an unpaced15s camera-only pair; same-candidate dense-only
OFF follows only after both actual activation markers, clean audit and ~60Hz.
Require >=10% fewer partial writes, <=5% more aggregate bytes and comparable
particle/world/actor work. No profiling/new counters, data check, ARM build
or SD2 write; GPU readback remains pending if the screen qualifies.

**Dense dynamic-palette unpaced discriminator, 2026-11-08 19:02 UTC:**
Reused frozen184951 candidate for a single 15s camera-only ON185642/OFF185741
pair, no rebuild. Actual59.994/59.985Hz, native278.907/279.063FPS, clean
audits. Across game ticks300–1200, normal/additive particle means/maxima,
actor counts and world-index means were broadly comparable. Existing
upload summaries normalized to game time reported130.27/197.36MB (−34.0%
ON) but8,955/8,147 partial row spans (+9.9%). The large byte saving was
concentrated in ticks600–900 (19.40/80.75MB); other intervals were97.18/
103.65MB and13.69/12.96MB. No local FPS gain and span count increased, so
the predeclared gate still fails; do not claim physical benefit. Temporary
replay forwarding was removed. No new profiling/counter, dataset check, ARM
build or SD2 write.

**Dense dynamic-palette screen not promoted, 2026-11-08 18:54 UTC:** Paced
same-candidate ON184951/OFF185217 ran at60.030/59.957 actual Hz and had clean
audits; ON remap marker fired. Ten existing equal-length upload summaries
reported85,364,752/77,921,792 bytes (+9.5% ON), and 5,780/5,719 partial row
spans. World and broad actor summaries were close, but particle summaries
differed materially; aggregate bytes do not isolate the prototype's effect.
The >=20% saving gate was not met, so its source/test/forwarding were removed;
frozen evidence remains. No GPU readback, ARM build, SD2 write, game-data
check or new profiler/counter.

**Dense dynamic-palette local screen, 2026-11-08 18:49 UTC:** Gaspar has
256 dynamic slots ×92 matrices =1,507,328B in a palette distinct from its
placed-actor bank. Default-off prototype retains the authoritative per-slot
palette including class-swap tails, then copies complete shown-slot blocks
into a GPU mirror's dense prefix and publishes packed matrix bases in records.
Identity-low, metal, visibility, slot record IDs and simulation remain as
before; unused suffix remains intact. Retained CPU mirror costs ~1.44MiB.
Focused remap/tail test passed1/1; independent review found no concrete
blocker. Paced50Hz camera-only ON184951 is frozen/building; conditional
same-candidate OFF follows clean remap activation/~60 actual Hz. Require
>=20% lower existing aggregate bytes without increased spans and comparable
world/actor/particle work before deeper testing; same-slot record-base
publication and actual GPU readback still need coverage if this passes.
No profiling/counters, data check, ARM build or SD2 write.

**Workflow-only review, 2026-11-08 18:46 UTC:** Start comparable local
Gaspar paced screens from qualified50Hz pacing; the30Hz pacing attempt rendered
32.99s and failed real-game-Hz qualification, although its82.83s compilation
was reused. Retain the real-Hz gate for changed workloads. Keep activation and
numeric gates ahead of controls and deeper tests: the missing-band marker
correctly skipped OFF; the rectangle was a distinct eligibility question.
Valid ON-to-OFF render boundaries were26.98/25.48s including audit/preparation,
with no substantial idle established. Logged compilation/render work was
255.23/197.42s; no ARM/device writes. Next workflow review19:16 UTC.

**Sparse rectangle fallback not promoted, 2026-11-08 18:45 UTC:** Same-
candidate ON184002/OFF184231 ran paced, with clean audits, actual59.996/
59.956Hz, and activated ON marker. Ten matched 60-frame summaries reported
123,085,152/73,720,672 uploaded bytes (+66.9% ON); FPS30.764/30.777 was
pacing-limited. World-index and broad actor summaries were close, but particle
summaries differed materially; aggregate bytes do not establish causation
by the rectangle code. The required >=20% saving was not shown; experiment,
test and forwarding removed. Frozen artifacts remain. No GPU readback, ARM
build, SD2 write, dataset check or new profiler/counter. The full-width band
screen183420 never activated and had no OFF.

**Sparse rectangle fallback local screen, 2026-11-08 18:40 UTC:** Full-width
band ON183420 ran at60.009 actual Hz and had clean audit, but never activated;
OFF was skipped. A distinct final local discriminator crops both axes to one
bounding rectangle at most half the padded texture, comparing all texels and
still issuing one write. It preserves full pitch/header/padding and existing
fallback/snapshot rules. Focused cropped-source reconstruction test passed;
read-only review found no blocker. ON184002 is frozen/building with the same
15s paced50Hz camera route; same-candidate OFF follows only on clean actual
activation and ~60Hz. Require >=20% lower existing aggregate upload bytes
with comparable scene; if not activated, stop. No profiling/counters, data
check, ARM build or SD2 write. GPU readback remains pending only on a pass.

**Sparse row-band fallback local screen, 2026-11-08 18:34 UTC:** A default-off
prototype replaces a sparse full-texture fallback with one full-width band
when exact full-payload comparison finds changed rows spanning at most half
the texture. It retains full packing, same view/texture, one write, header,
padding, snapshot advancement and normal <=8-row sparse path. Focused CPU
reconstruction passed1/1; independent review found no blocker. This differs
from the earlier <=8-row coalescer and multi-call 9–32-row extension.
15s paced50Hz camera-only ON183420 is frozen/building; same-candidate OFF
must follow if actual activation and ~60 game Hz pass. Require >=20% lower
existing aggregate bytes with comparable scene progression; row-span counts
exclude fallback writes and do not represent total API calls. No new profiler,
counter, dataset check, ARM or SD2 write. GPU execution/readback remains to
be tested only if the screen passes.

**Placed-palette cadence screen rejected, 2026-11-08 18:28 UTC:** The
same-candidate paced50Hz ON182423/OFF182523 pair had clean results and
60.011/60.047 actual Hz. Presented FPS 30.638/30.590 was capped by pacing.
Across ten matched 60-frame existing upload summaries each, ON wrote
112,901,440 bytes /5,454 spans versus OFF77,551,968 bytes /5,386 spans:
45.6% more bytes and 1.3% more spans despite fewer private pose evaluations.
World-index and actor progression were closely matched. This broad screen
missed the >=20% upload-reduction gate; its local-only code/test/forwarding
were removed. Global invalidations and shared aggregate traffic mean this
is not an absolute bound on a different per-instance design. The earlier
simulated30Hz ON182113 had only50.081 actual Hz, so its OFF was skipped.
No ARM build, SD2 write, dataset check or new profiling/counters.

**Placed-palette cadence local screen, 2026-11-08 18:21 UTC:** A default-off,
local-only screen holds the whole placed-actor render palette for up to four
actual game ticks, with initialization, resize, counter rollback, reveal and
existing `pose_dirty` refreshes. Visible hero, extras, attachments, gameplay
state and audio retain their own paths. This broad hold is not a playable or
promotable policy; global invalidations can also defeat it, so a negative is
not a strict upper bound for per-instance cadence. One focused test passed
after a read-only review and actual-hold marker/refresh fixes. ON182113 has
frozen and is building for a 15s camera-only screen paced at 30Hz; the
ON182113 at simulated30Hz had 16.694 native FPS and 50.081 real game Hz,
so the OFF was skipped. A no-build retry uses prior qualified simulated50Hz
pacing, with the same conditional OFF. Compare existing sparse bytes/spans
over matched game time, plus ordinary scene and tick evidence. No added
profiler/counter, data check, ARM or SD2 write.

**Workflow-only review, 2026-11-08 18:16 UTC:** Put the exact `--seconds` or
`--capture-frame` option in each executable replay ticket and prewrite both
legs. Wrong-mode capture180751 completed in 34.81s with exit0 and is invalid
for the timed pair; corrected request180847 followed 55.51s after the wrong
request. Review new fixture syntax against nearby working examples before
dispatch; the first focused compile failed after ~119s, though dependencies
were reusable and avoidable retry time is unknown. Camera-only ON result to
OFF render was 66.61s versus 26.66s for the earlier combat pair, including
review; recoverable time is unknown. Native release compilation took 224.64s,
and camera-only renders totaled 64.68s. Next workflow review 18:46 UTC.

**HUD early visibility rejected, 2026-11-08 18:13 UTC:** The distinct
same-candidate 15s camera-only ON180847/OFF181026 screen had closely matched
world and actor progression, 290.318/289.463 native FPS (+0.30%),
59.997/59.999 actual Hz and clean audits. The five-second FPS bins were
269.30/299.23/302.43 ON and 273.78/296.51/298.11 OFF; 872 actors, pose
counts and private evaluations closely matched. It missed the >=3% local
gate. Source, focused test and native forwarding were removed; no ARM build,
device write, data check or new profiling/counters. The prior divergent
combat result cannot be promoted as an attributable gain.

**HUD early visibility local screen, 2026-11-08 18:01 UTC:** Default-off
experimental scheduling previews retained HUD camera dirtiness after asset
events and before ordinary visibility, with independent Last readers and a
scoped late-activation fallback for unexpected late updates. It avoids the
ordinary full scene scan for clean retained cameras while retaining standard
culling for dirty views. Independent review found no closed-path blocker;
focused retained-HUD tests passed 2/2 after fixing initial test compile errors.
Same-candidate ON175407/OFF175918 measured 327.023/295.621 native FPS,
60.020/59.994 actual Hz, with clean audits and ON activation marker. World
indices matched reasonably around tick900–1500 but ON remained near43k after
tick1800 while OFF rose to67k; actor activity also diverged. Thus +10.62%
overall is not an attributable matched-phase gain. Saved 5-second FPS bins:
ON288.6/320.2/316.6/312.0/339.6/349.8/345.0/344.4; OFF268.8/301.6/296.0/
305.8/293.0/292.2/306.0/301.6. Early-phase interpretation is in review; no
physical result, ARM build, SD2 write, data check or new profiler/counters.
The estimated matched tick900–1500 portion is +2.2–2.4%; first20s is +5.56%
but particles and cache activity differ. ON180323/OFF180427 frame900 were
identical in all RGB pixels and show the HUD. A distinct 15s camera-only
screen on candidate175407 is in progress (ON180847, then same-build OFF);
the mistakenly dispatched capture180751 completed, but is inadmissible for
the requested timed comparison (see 18:16 workflow review).
Do not treat later unmatched bins as a device speedup.

**Sampled planet coverage, 2026-11-08 17:54 UTC:** All 19 level indices have
at least one saved physical audio-on route with every recorded post-start
five-second present window above 30 FPS and actual game rate 59.615–60.023 Hz.
These are historical samples on different builds/settings, not whole-planet
qualification; nine are camera-only, and Gaspar combat still fails. Worst
window and receipt per level: 00 Veldin 36.0/061421; 01 Novalis 32.9/054217;
02 Aridia 31.2/143015; 03 Kerwan 32.0/005558; 04 Eudora 33.1/111801;
05 Rilgar 31.0/111101; 06 Nebula 32.8/115505; 07 Umbris 31.3/134412;
08 Batalia 31.8/150141; 09 Gaspar 30.1/031058; 10 Orxon 32.5/052657;
11 Pokitaru 33.6/033117; 12 Hoven 31.5/081742; 13 Gemlik 34.3/235802;
14 Oltanis 38.9/063201; 15 Quartu 30.7/131331; 16 Kalebo 31.9/082754;
17 Veldin Orbit 31.1/053532; 18 final Veldin 32.1/235327. The later Gaspar
combat OFF161014 sample reached 27.0, so the goal remains open.

**Workflow-only review, 2026-11-08 17:46 UTC:** Include activation and
retained-resource requirements in the first focused-test brief so useful test
refinements need not add a separate handoff; savings are unmeasured. Complete
review of vendor changes before a release-candidate freeze: the last native
compile took 216.88s rebuilding dependencies, not idle time. Native renders
took 57.95/57.65s and the ON-result-to-OFF-render gap was 23.56s; the pair
finished at 17:37:53.998. The second focused GLES run tested a source/test
refinement and was justified. Failed local gate avoided ARM and SD2 work.
Next workflow-only review 18:16 UTC.

**Mutable palette-storage screen rejected, 2026-11-08 17:40 UTC:** Focused
GLES ES3.2 test passed exact repeated full uploads, resize and retained bind
group with the real mutable-texture marker; it explicitly skipped the old
draw-finish profiler. Same-candidate ON173155/OFF173654 then measured
286.545/291.193 native FPS (ON1.60% slower), ~60Hz and clean audits. ON full
uploads wrote roughly11–14 times as many bytes despite fewer spans; later
scene/actor activity and timed captures differed substantially, so this is
not an exact visual or matched-late-phase result. Source, temporary forwarding,
GPU test and appended GLES patch were removed; no device/SD2 write. This
does not disprove sparse multi-texture rotation or a Mali-specific effect.

**Mutable palette-storage local screen, 2026-11-08 17:32 UTC:** A default-off
GLES experiment marks only the placed actor palette for mutable 2D RGBA32Uint
storage and full queued `glTexImage2D` replacement, preserving its texture
name and existing material views. Partial/other copies keep the normal path;
packed uploads include the header and padding. The HAL marker proves actual
activation when labels are retained. `vendor/gles.patch` records the changes.
Independent review found no concrete source blocker. Focused ignored GLES
readback passed on ES3.2, including repeated full updates, resize and a
retained bind group; it explicitly does not request the legacy draw-finish
profiler. It waits between updates, so in-flight replacement is not yet
covered. Current-source ON173155 is frozen/building, with preauthorized
same-candidate sparse OFF. Require clean marker/audit, ~60Hz and >=2% matched
native FPS gain before more work. This full-orphan versus practical-sparse
comparison does not isolate orphaning; a negative result cannot disprove a
different sparse rotating-texture architecture or a Mali-specific benefit.
No device write/data check/new profiler or counter. Next workflow review17:46.

**Shared actor-pose screen rejected, 2026-11-08 17:15 UTC:** Corrected
same-candidate ON171009/OFF171255 had287.825/293.753 native FPS (ON2.02%
slower), ~60 actual Hz and clean audits. Early tick900–1800 existing aggregate
upload bytes fell only4%; later ON bytes and spans increased1.5–2.6%.
Actor-cache checkpoints matched and indices were close, but saved frames
differed (87,912 RGB pixels, mean channel delta0.403), so exact visual
equivalence is not established. Focused3/3 tests passed; this is still not a
physical or whole-game result. Root removed the experimental code, tests and
forwarding. No device/SD2 write, data recheck, new profiler or counters.

**Shared actor-pose corrected screen, 2026-11-08 17:10 UTC:** Initial ON170641
was canceled and is inadmissible after independent review found that palette
upload needed ordering before asset events, class-swappable instances could
retain meaningful historical tail matrices, and the evaluator fills at most
0x70 joints. Root fixed all three, limiting the new ordering to this default-off
experiment and excluding swappable/partial/oversized cases. Review found no
remaining concrete blocker; three focused tests passed, including owner
turnover, private/snapshot/overlap, oversized fallback and parallel path.
Corrected ON171009 is frozen/building and preauthorized same-candidate OFF
must follow if audit/ticks pass. The prior >=20% aggregate upload reduction,
no span increase and >=2% native FPS gates apply. No device/SD2 write, new
profiling/counter or data recheck. Next workflow-only review17:16.

**Shared actor-pose local prototype, 2026-11-08 17:07 UTC:** Root added a
default-off local screen that aliases identical immutable poses to an active
representative's existing palette range. It requires disjoint reservations,
matching class/pose key/slot count and a fully written pose; private snapshots,
modifiers, partial palettes and invalid ranges retain private slots. Live
visibility picks owners every frame; actor-record palette bases publish in the
existing flush before palette evaluation. Three focused tests passed,
including owner changes, fallback and serial/parallel overlap; independent
source review remains in progress. ON170641 is frozen/building from the
current source, with a preauthorized same-candidate OFF. Require >=20% fewer
existing aggregate sparse-upload bytes with no span increase, >=2% comparable
native FPS gain, ~60Hz/clean audits and coherent matching capture before any
physical consideration. This is not a device result. No added profiler or
counter, SD2 write or game-data recheck. Next workflow review17:16 UTC.

**Actor world-sphere cache rejected, 2026-11-08 16:53 UTC:** Focused test
passed and local ON164852/OFF165133 were clean, ~60Hz and visually identical
at their saved frame, but ON286.394 versus OFF289.671 native FPS was1.13%
slower; later actor/scene phases diverged. The cache and temporary forwarding
were removed without a device write. A sharper dirty-invalidation path used
existing gameplay publication but still failed the predeclared2% gate; the
older scheduler sphere cache is a separate path and was also negative.

**Actor world-sphere cache local screen, 2026-11-08 16:49 UTC:** Root added a
default-off, native-only screen that retains an instance's last resolved
sequence sphere and world transform. Existing gameplay publication keys avoid
unchanged placements; both placement publication paths and successful class
swaps invalidate, while live camera/occlusion/LOD decisions still execute.
Sequence spheres compare raw float bits; nonfinite results are not retained.
Focused test1/1 and independent source review passed; publisher/class-swap
invalidation still needs integration-level coverage if the screen passes.
ON164852 is frozen and running; chain same-candidate OFF without the switch.
Require >=2% comparable native gain and coherent matching frame before any
device consideration. This differs from the rejected scheduler PS2 sphere
cache, but no saved hit-rate or physical-gain evidence exists. No device
write, data check, profiler or new counter. Next workflow-only review17:16.

**Dynamic-far experiment retired, 2026-11-08 16:44 UTC:** Physical phase
comparison and two local follow-ups did not establish a reliable FPS win, and
the added renderer query also changed PGO coverage even when switched off.
Root removed the experiment from current Rust and handheld/native forwarding;
the three renderer files were restored to the pre-experiment frozen124039
contents after confirming their differences were exclusively experimental.
Prior benchmark evidence and deployed game adf7/runtime571657 remain; no SD2
write was made for removal. The runtime's retired field/validation/forwarding
is normalized only for requests that do not name it, allowing safe reuse of
160404 without republishing. Independent review found no blocker. Focused
harness164344 passed4/4 and engine selection/simplifier tests passed2/2.
The staged Gaspar spatial-palette default in other game source remains.

**Gaspar bounded pairs not promoted, 2026-11-08 16:37 UTC:** The current-source
same-binary ON163257/OFF163547 pair measured290.165/292.178 native FPS (ON
0.69% slower), both ~60 actual Hz with clean audits and40/0 pairs. Early
selected-index samples were close, but actor and geometry activity diverged
after tick1800, so this is not a tightly matched late-scene comparison.
The earlier +2.35% unpaced result used old candidate100105 before spatial actor
palettes. Current-source option, its temporary native forwarding and the
greedy-only test were removed; no further ARM build or device write. The
original shared paired-batch test remains.

**Gaspar bounded prop-pair throughput, 2026-11-08 16:33 UTC:** The unpaced
old-candidate ON162656/OFF162828 pair passed:294.217/287.465 native FPS
(+2.349% ON), ~60Hz, no reset, close selected-index progression and matched
actor summaries. Forty adjacent pairs reduced batches117→77 in the saved
summary; this is not a physical FPS claim. Root ported the opt-in bounded
pairing to current source, with split-alpha and dynamic-far exclusion, exact
draw order/selection ranges, U16 and allocation guards. Independent review
found no concrete blocker; focused Rust pairing tests passed2/2. Current-source
ON163257 has frozen and is building; if clean with pairs active, chain same-
candidate OFF using the current spatial palette. Require >=2% comparable native
gain before typed device forwarding/build. No game-data recheck/new profiler.

**Gaspar bounded prop-pair unpaced screen, 2026-11-08 16:27 UTC:** Prior
paired-cell screen100559/100824 was presentation-limited, leaving throughput
unmeasured; this is a new unpaced screen rather than a repeated paced test.
Existing frozen candidate100105 and saved combat baseline141214 run with
temporary native-only `RERAC_NATIVE_GASPAR_PROP_PAIRS=1`; ON162656 is active,
and an identical-candidate OFF must follow if it passes. The old game predates
spatial actor-palette implementation, so this is neither current-build nor
physical evidence. Dynamic far is OFF in both arms, because dual-index batches
cannot use `append_batch`. Require >=2% matched native FPS gain and comparable
tick/actor/world progression before considering integration; prior pixel match
is recorded below. Remove temporary forwarding after this screen. No device
write, game-data recheck, new profiler or counters.

**Gaspar quality-decision cache rejected, 2026-11-08 16:22 UTC:** Exact
per-source near/far-decision reuse passed focused2/2 and cut existing selection
evaluations85.1% in tick2100–2400 and100% in tick2400–2700, with closely
matched actor activity and settled indices. Same-candidate ON161729/OFF162038
ran291.585/294.099 native FPS (ON0.855% slower), so it failed the predeclared
2% speed gate. Both had clean audits, ~60 actual Hz and2400 ticks. The
local-only cache code and forwarding were removed; no device write. Do not
infer saved total work from fewer selection evaluations alone.

**Gaspar physical dynamic-far comparison, 2026-11-08 16:16 UTC:** Game
`155621` (SD2 adf7ce33…) and quarter-error runtime `160404` (571657…)
passed the same-binary audio-on combat pair. ON160753 averaged31.306 FPS,
60.012 actual Hz and 30.1/32.2/30.1/30.6/28.8/31.4/31.0/32.0/33.2 five-second
windows; OFF161014 averaged31.064 FPS, 60.017 Hz and
30.6/30.9/27.0/31.3/31.0/29.7/30.4/33.1/33.5. Neither meets every-window
target. Actor activity differed in later phases, so the 0.78% average
difference is not a conclusive performance win. Audio underruns/drops were
14/0 ON and19/0 OFF; cgroup peaks452,186,112/475,910,144 B, failcnt0.
Saved phase summaries show 59,076/68,796 late selected indices (14.1% fewer)
but differing actor activity and continuing ON selection work; late ON
32.0/33.2 FPS versus OFF33.1/33.5 does not show a repeatable net gain.
PGO emitted newly mismatched profiles for existing systems; comparisons with
older game124039 are uncontrolled. Same-binary OFF was31.064 versus old
ON124831's31.819 FPS; this does not isolate a cross-build regression. Runtime
image moved zero-copy150141→160753→161014, and guard161604 removed only the
two image-free predecessors. Current image is
`/mnt/sdcard/rerac/lab/runs/20261108T161014Z-device-game-799b3b558e55/runtime.squashfs`.
Guard160534 retired only the oldest c076 game/9d31 runtime. Game delta sent
13,311,844 B and reconstructed84,633,059 B; runtime delta sent11,374 B.
No data recheck or new profiling. A local-only exact quality-decision reuse
screen is running from frozen161729 after focused2/2 tests; same-candidate OFF
must follow. Require >=70% fewer matched late evaluations AND >=2% native FPS
gain before considering another device build; do not treat fewer evaluations
as proof of lower total cost. Next workflow-only review16:46 UTC.

**Gaspar live far-geometry candidate, 2026-11-08 15:56 UTC:** The moving
player/camera-aware prototype supersedes the fixed-anchor experiment below;
the latter's implementation and forwarding have been removed. Matching local
ON154349/OFF154645 from one frozen binary selected 58,236/66,846 indices in
24 late summaries (12.88% reduction), ran at 289.323/289.808 native FPS and
59.994/59.996 actual game ticks/s, with comparable actor activity and clean
audits. ON resident prop vertices increased 172,751→292,199, so physical
memory remains a material gate. Frame2100 captures ON155006/OFF155131 show
the nearby route and Ratchet intact, with reduced detail in distant wall
supports; root reviewed both. The option remains experimental/default off.
Focused Rust tests passed5/5, initial forwarding tests6/6 and final capability,
result-label and forwarding checks5/5 (harness155603). Current source uses a
typed explicit device ON/OFF and an engine capability guard; the option cannot
be recorded as a final target pass until physically and visually qualified.
ARM PGO build155621 is running from frozen source; no device result or FPS
gain is claimed. Follow the user's no-data-recheck/no-new-profiler rules,
preserve audio, and use SD2 with the existing image moved zero-copy.

**Gaspar whole-instance far feasibility screen:** The prior group-only
fixed-anchor screen reduced late indices17.1% but is an upper bound: material
subgroups do not certify a whole instance. Root added a default-off, local-only
Gaspar discriminator that aggregates each instance's original represented
vertices across all parts/LODs in its spatial batch, expands its XZ AABB by
0.501, and uses the existing quarter-error library's error2 only when the full
box is >=100 units from the saved fixed hero-start anchor; near/invalid inputs
retain error1. Existing displacement guard and quarter target remain. This is
still not a moving-player policy or device candidate. Focused bounds/grouping
tests passed2/2. Same-candidate ON152549/OFF152841 averaged55,589/66,811
indices across25 late-phase summaries (-16.8%), with matched actor activity,
clean audits and~60Hz. Native FPS293.25/289.55 is not a Mali claim.

Root is implementing a default-off live player/camera-aware dual-geometry
prototype: complete original per-instance bounds plus0.501 margin; near if
either position is close/missing/nonfinite or views are ambiguous; no new draw
or draw-order change; checked U16 and near-only fallback, near-only initial GPU
index allocation, and quality-dependent selection cache keys. Far groups must
use fewer indices than their near counterpart. Focused tests initially passed
4/5; the remaining test had an overly strict f32 boundary comparison and
passed after its expected boundary was compared in f64. Native ON153821 was
interrupted after root noticed its startup message emitted a new count in
conflict with the no-new-counters rule; the count did print before termination,
and its result is not used. The owned renderer and children were confirmed
exited; root replaced the message with a boolean activation marker. Independent
review identified alternate-camera/cutscene eligibility; root added conservative
gameplay-view, transition, missile and death fallbacks. Corrected focused
bounds/selection/cache/capacity/grouping batch passed5/5. Native ON154349 is
frozen and building; require >=5% matched late-index reduction, normal ticks
and clean audit, then conditional same-candidate OFF; images are still required
before any device consideration. Extra
resident vertices and load work are material risks. No data checks/new
profiling; do not edit tracked files during source freeze or Cargo compilation.

**Workflow-only review 15:16 UTC:** A status request does not cancel an
already authorized conditional follow-on. ON151422 ended at15:15:30; OFF
started64.70s later after the status request was misread as suspending the
pair, though the avoidable share is unmeasured. Initial ordinary-scout tickets
should use profile cache policy rather than an irrelevant hit assertion; the
late Batalia correction caused no failure or rerun. Prepare gate extraction
and exact cleanup in parallel with live work. No duplicate benchmark, device
binary write or additional material waste was established. Next review15:46.

**Gaspar far-geometry feasibility screen:** Previous error2.0
simplification cut selected geometry but broke a near walkway; error1.0 is
retained. A distinct local-only wrapper classifies each material group's
world-XZ AABB against the fixed saved Gaspar start [291.3,392.3] in game XY,
using error2.0 only if the entire group is at least100 units away, otherwise
the existing error1.0. Caller guards and quarter target remain. This is a
scene-specific feasibility screen, not a camera/hero-following policy: a
group far from the fixed point is not necessarily safe for a moving player,
and a subgroup does not certify its whole instance. Native ON151144 versus
frozen141214/control141214 had55,428 versus66,846 late-phase indices (-17.1%),
comparable actor activity, clean audit and59.995Hz. This passed the5% work
gate. Matched frame2100 ON151422/OFF151634 and frame900 ON151846/OFF151938
preserve the nearby platform and actors; root saw several distant wall
buttresses removed and overall structure still recognizable. RGB differences
were17,980 and17,745 pixels, respectively, concentrated in the distant upper
scene; this is not equivalent or whole-game quality approval. Root removed the
local forwarding after the screen. Further work requires whole-instance bounds
and both live hero/camera clearance, memory/U16 and selector-cache safeguards;
no device trial or promotion is authorized on this evidence alone.
No game-data check/new profiling. Wrapper/source are under
`work/handheld/20261108T1510-gaspar-far-screen/`.

**Batalia approach coverage:** Earlier physical051704 used a
stationary player and long camera pans. Native145833 on frozen candidate122529
walked half speed2100–2299 after the opening, then panned2400–2549; root
reviewed frame2550 with Ratchet grounded at the platform railing, facing a
distinct industrial area with actors/effects. No death/reset or audit error.
Physical60s/audio run150141 on current game706451/runtime1899 used the same
walk and extended75-tick alternating camera sweeps through3599. Its twelve
post-start windows were37.8/39.2/39.9/39.8/39.0/39.2/32.8/31.8/32.0/32.0/
31.9/35.2 FPS; actual59.764Hz/3586 ticks, p95 38.01ms/max63.68ms, audio22
underruns/0 drops, peak482,873,344 B/failcnt0. Preset/terrain-U16/prop-U16,
four fade and additive prewarms activated; no death/reset, audit clean. Root
reviewed the device capture. Bins7–8 approximately overlap the walk, and bins
9–12 the camera sweep. Runtime image moved zero-copy from143015 to
`/mnt/sdcard/rerac/lab/runs/20261108T150141Z-device-game-7f6792ea0244/runtime.squashfs`;
guard150624 removed only image-free143015. This is new coverage, not an A/B
or whole-level result; no data checks/new profiling.

**Gaspar actor-LOD texture-fetch local screen rejected:** The normal base actor shader
loads four LOD misc words via vertex texture for every actor vertex. The placed
Gaspar bank holds872 records, small enough for a 16KiB uniform; metal and
extra/dynamic actor fallback would still need the full texture. Before building
that more complex exact implementation, local-only overlay145443 replaces the
base actor LOD misc with `[128,0,0,0]`, a deliberately lossy fade/glow/tint
quality variant that removes the fetch. It preserves actors and simulation,
but changes alpha/coverage and removes shader branches. Same-candidate ON145443
measured290.426 FPS vs control141214's294.269 (-1.31%), with closely matched
actor/world activity, 59.995Hz and clean audit. It failed the predeclared >=2%
gate; root removed the overlay and forwarding without visual or device work.
This desktop result does not establish Mali's cost. No game-data check, new
profiler or shader trace.

**Gaspar actor-culling review:** In physical124831's29.7 FPS interval the
existing tie and terrain decisions both report0 reused/60 evaluated while
world indices rise57,801→68,820. An exact-camera actor-decision cache has no
demonstrated eligibility in that interval. Roughly432/872 actors were already
occluded before sphere/proc work; ~325 were culled, including ~163 draw-
distance rejects. A conservative class-envelope broad phase might reject a
subset, but its envelope tightness, FP-safe boundary and net cost are unknown;
do not treat the163 as a demonstrated saving or build it on that basis alone.
No new profiling/counters or game-data check.

**Workflow-only review 14:46 UTC:** Treat source freeze as an exclusive write
phase; keep handoff notes in conversation until the tester confirms the snapshot
is frozen. The interrupted143851 attempt failed in0.928s and the successful
retry began28.76s after it; no render was duplicated. Aridia142708 was a useful
safe intermediate endpoint for road scout142829; reuse those receipts when
their route is relevant. Continue frozen-control reuse and prepared custody
cleanup; no other material idle time or unnecessary device write was shown.
Next workflow review15:16 UTC.

**Tie color-conversion local screen rejected:** A local-only frozen-asset
overlay replaces the tie shader's normal [0,1] sRGB-to-linear high branch
with a shifted monotonic cubic; low branch, exceptional input fallback, alpha,
fog, blending and geometry remain. Numeric143708 sampled 1,000,001 inputs:
max display error0.002618 (<1/255), no negative steps under f32 ordinary or
FMA emulation, including the cutoff. At1.0 f32 overshoots linear1 by9.54e-7.
Same-candidate Gaspar combat control141214 and overlay143920 measured 294.269
vs289.691 FPS (-1.56%), ~60Hz, comparable world/actor activity, clean audit.
The predeclared >=2% gain gate failed; root removed the temporary overlay and
forwarding, with no captures or device work. First attempt143851 stopped before
render because root edited this handoff during source freeze; retry143920 ran
once after the file settled. No game-data checks or new profiling.

**Aridia road-approach coverage:** Existing camera-only005133 had
minimum30.9 FPS. Native142708 extended the prior safe half-speed walk600–659
to600–839 and showed the wall closer; native142829 continued the walk through
tick1199 and swept the camera1300–1599. Root reviewed frame1600: Ratchet stood
on grass at the edge of the dark road, with the illuminated structure close;
both scouts had clean audits and no reset/death. Physical143015 used current
game706451/runtime1899, that walk and camera sweeps extended to2499. Its twelve
post-start windows were 35.3/32.5/34.5/32.2/31.2/31.4/31.4/35.2/36.9/36.9/
36.9/37.3 FPS; actual 60.0076 Hz/3602 ticks, p95 35.96ms/max51.19ms, audio
19 underruns/0 drops, peak464,838,656 B, failcnt0, no death/reset. Preset
LOD1/terrain U16/prop U16 and four fade plus additive prewarms activated.
Walk roughly covers measured bins2–3 and camera bins4–8; this is new route
coverage, not a matched performance comparison. Runtime image moved zero-copy
from134412 to `/mnt/sdcard/rerac/lab/runs/20261108T143015Z-device-game-2b5e47103e12/runtime.squashfs`.
Guard143325 removed only the image-free predecessor134412. No data check or
new profiling.

**Gaspar world-light bookkeeping local screen rejected:** Existing switch
`RC_WORLD_LIGHTS=0` empties render-only world point-light lists; unlike
`RC_NO_LIGHT`, actor and gameplay lighting remain active. Baked terrain and
fixed props omit dynamic world lights, suggesting possible redundant CPU work.
On the same frozen141214 candidate and combat/audio inputs, normal-light
control141214 was 294.269 FPS and lights-off142219 was 289.521 FPS (-1.61%),
with ~60 Hz, clean audits and broadly comparable world/actor activity. This
missed the >=2% local gate; no captures, ARM build, device writes, data checks
or new profiling. Root removed temporary native forwarding.

**Fixed-prop minimum-LOD2 local screen rejected:** The exact shortcut passed a
focused differential test across 5000 cases but the same-build timed native
pair had comparable scene activity and gave 294.27 FPS OFF141214 vs 293.85
FPS ON141506 (-0.14%), missing the predeclared >=2% gate. Both ran at ~60 Hz
with clean audits. Root removed the prototype and forwarding. No visual pair,
ARM/device work, data checks or new profiler/counters.

**Workflow-only review 14:16 UTC:** Include prior route endpoints and failures
in scout tickets; require a concrete visual coverage difference before extending
a similar scout; prepare exact cleanup while the device run proceeds. Numeric-
first screening avoided unnecessary captures and device writes on the rejected
shortcut. Next workflow review 14:46 UTC.

**Kalebo far-bridge scout mistake:** Local140221 used walk600–779 and died at
tick882 before frame1020. This repeated the documented failure of scouts171003/
171222, which root had read but failed to apply before dispatch. No physical
run occurred. Before proposing another route, check prior route/death outcomes,
including nearby numeric script endpoints; do not repeat this straight walk.
No new data check or profiler.

**Aridia movement scouts stopped locally:** Prior audio-on camera-only run005133
had a30.9 FPS minimum; saved frame003800 showed a broad grassy landing.
Scout135154 walked half-speed600–614 then swept the camera900–1199; scout135344
extended the walk to600–659 with the same sweep. Both passed/no reset, but root
found each final view very close to the already covered scene, so no device run
was justified. No data check, profiler, game publication or device write.

**Spatial preset replay correction:** A recorded non-Gaspar start under the
new runtime has launch-global `RC_SPATIAL_MOBY_PALETTE=1`, allowing a later
Gaspar transition. Replaying it must preserve `auto`, not manufacture an
invalid explicit Gaspar-only ON. Root corrected benchmark_command and focused
harness135104 passed2/2. Historical preset runs that recorded the flag absent
remain pinned OFF unless explicitly unset to adopt current defaults.

**Workflow-only review 13:46 UTC:** For local prototypes where failure of a
numeric gate is sufficient to stop, run the timed screen before the visual
pair; the rejected packed-palette candidate consumed116.33 s in captures
that could have been avoided. Still require visual checks before advancing a
numerically promising candidate. Prototype compile82.43 s, timed renders
115.49 s, visual renders116.33 s; scout75.47 s, scout result→physical request
64.54 s including review. Conditional commands were prepared during scout.
No duplicate capture, unnecessary device write or data verification occurred.
Next workflow review14:16 UTC.

**Umbris crate camera coverage in progress:** Native scout134150 used the
known walk2100–2249 followed by a single camera sweep2400–2474; root reviewed
frame2475 and confirmed grounded footing beside the crate, no reset and a
distinct bridge view. One authorized physical60s/audio run follows with the
same walk plus alternating75-tick camera sweeps2400–3299, current game706451/
runtime1899/preset and no new build. Physical134412 passed with windows
53.9/40.3/45.2/43.6/40.5/34.6/31.3/32.5/32.3/32.1/32.3/32.9 FPS,
actual59.708 Hz/3584 ticks, audio19 underruns/0 drops, peak480,694,272 B/
failcnt0, max60.89 ms, no reset. Terrain LOD1/U16, prop U16 and cap120 active;
additive and two fade variants ready. Index summaries increased to81,780 as
view settled. Image moved zero-copy from131331; guard135001 removed only that
image-free predecessor. Current image: `/mnt/sdcard/rerac/lab/runs/20261108T134412Z-device-game-d6474de12351/runtime.squashfs`.
This is new coverage, not an A/B comparison; no data check/profiler.

**Packed actor-palette local prototype:** Root added a default-off Gaspar-only
48-byte GPU format for placed actor matrices; CPU poses/cache remain 64-byte
matrices. It stores exact xyz float bits, converts only changed matrix ranges,
and uses a per-record format bit and process-global experimental shader define
so dynamic actors and prewarm proxies retain full64 palettes. Base/metal
shaders reconstructed the same used xyz lanes; invalid dirty hints fell back
to full packing. Focused bit/dirty-range test passed; same-candidate frame1800
ON132700/OFF132944 were RGB-identical with matching moby counters. Timed
ON133239/OFF133118 at ticks1200/1500 had 1,478,320/1,532,272 B written
(-3.52%), 200/232 spans, closely matched activity, native292.55/288.95 FPS
(+1.25%), ~60 Hz. This missed the predeclared >=15% byte or >=3% FPS gate;
root removed prototype, shader edits and forwarding. Frozen evidence remains.
No device write, profiler or game-data check.

**Quartu new factory approach:** Native scout131120 on frozen candidate122529
used existing controls through frame900, a short half-speed walk901–930,
and brief camera sweeps. Root reviewed frame1200: Ratchet grounded on continuous
floor facing the factory, no reset/death. Physical run131331 is live with current
game706451/runtime1899, same scout through tick1200 followed by alternating
75-tick camera sweeps1201–2400, audio and preset; spatial policy auto is launch
global but game activates it only on Gaspar. Run131331 passed with windows
38.1/36.5/34.5/33.3/31.0/30.8/30.7/34.5/38.8 FPS, actual59.9946 Hz/2700
ticks, audio24 underruns/0 drops, peak491,347,968 B/failcnt0, max51.14 ms,
no reset. Additive prewarm and all nine fade variants exact-ready; five
translucent variants were queued but no separate ready marker was logged.
Image moved zero-copy from125156 to131331; guard131658 removed only image-free
125156. Current image: `/mnt/sdcard/rerac/lab/runs/20261108T131331Z-device-game-e7ce5337c93a/runtime.squashfs`.
This is new coverage, not an A/B comparison; no data
recheck/profiler.

**Workflow-only review 13:16 UTC:** Runtime-only policy promotion reconstructed
472,591 B versus84,601,408 B for a game release because the existing game
already scopes the behavior by level; bundle the Rust default with the next
necessary game publication. Include replay, explicit-OFF and backup-client
semantics in initial reviews; harness batches took0.489/0.401 s, while the
158.80 s between results and next request included corrections/review. Use
the existing executable pair supervisor for compatible future physical pairs;
ON→OFF request took68.18 s including interpretation, scout→device86.49 s.
Physical pair SSH walls131.83/132.68 s, Quartu144.03 s. Next review13:46 UTC.

**Spatial placed-palette local screen in progress:** Saved native115132 shows
multiple >=15 MB/60-frame sparse-upload bursts around tick900–1800; physical
120904's slow early interval likewise had large bursts, while matched OFF
121247 did not. The aggregate counter does not identify the source texture.
Root added a default-off Gaspar-only load-time palette range permutation by
8-unit placement cells, preserving animation/gameplay/draw order and total
slots, patching each explicit base before both record and palette buffers are
created. Review identified and root corrected an initial units error before
the screen; focused ownership/range test passed on corrected source. Native
OFF122529 reproduced multiple >=15 MB/60-frame bursts in the ~43k-index view;
same-candidate ON122858 wrote 76.7 MB/11,737 spans versus OFF185.0 MB/13,553
spans across 97 summaries at ticks900–1800, though private activity differed.
In the better-matched tick1200–1500 phase private deltas were 540/524 ON/OFF,
visible means43,465/43,369, and mean bytes per summary680,986/2,439,770
(-72.1%), spans107.9/141.3. Frame-exact1800 ON123236/OFF123348 images and
moby counters matched exactly; deterministic captures do not print upload
summaries. OFF123558 mistakenly duplicated the already-successful control
after a status request was misread as a new launch; it was unnecessary.
Native full-run FPS291.45/294.22, not a device claim. Typed opt-in Gaspar-only
forwarding and focused harness123957 passed. Runtime124015 built with
quarter-error/policy1:359420:359420:392164; ARM build124039 passed, with new
startup-related PGO warnings. Runtime deploy124656 published ef466e7b975f043cc9c17813ca81aa44c25363a7fbfe53595af34ed6fa28846c
(11,081 B archive, 472,312 B reconstructed); game deploy published
7064514746e8215dec0d5ea793787843f932fa6e0636bfa598cf8d0872a8031d
(8,492,812 B archive, 84,601,408 B reconstructed). Physical ON124831 gave
30.2/32.6/30.9/32.9/31.8/33.0/32.3/29.7/32.0 FPS, 31.82 overall, actual
59.994 Hz/2700 ticks, p95 36.59 ms, audio19 underruns/0 drops, peak435,580,928 B.
Same-build OFF125156 gave 30.4/31.2/27.2/31.8/26.9/30.6/30.3/31.3/32.7,
30.52 overall, 60.020 Hz/2702, p95 42.90 ms, audio17 underruns/0 drops,
peak480,382,976 B. Both failcnt0/no reset. ON +4.3% overall and fewer below30
windows, but neither meets the strict target and later scenes diverge; treat
as directional. Existing summaries show ON ~2.7–3.6 MB versus OFF spikes
23.6–40.1 MB per60 frames in comparable early visible views; marker activated.
Image custody moved zero-copy121247→124831→125156. Guard125516 removed only
the two image-free predecessor runs. Current image:
`/mnt/sdcard/rerac/lab/runs/20261108T125156Z-device-game-a94889aa4bfc/runtime.squashfs`.
No game-data check or profiler. Root staged a Gaspar-only game policy for the
planet-performance preset, explicit 1/0 overrides, and runtime launch-global
forwarding so the already-built706451 game can benefit even after transitioning
from another starting planet. Replay now pins older resolved spatial settings;
native explicit0 is forwarded, request-equivalent older clients are scoped,
and focused policy plus seven harness filters130049/130329 passed. The Rust
default is not in706451; bundle it into the next worthwhile game build rather
than reconstructing another large release just for the policy. Runtime130422
built with quarter-error/policy1:359420:359420:392164; guard130453 removed only
oldest runtime28eb and delta130512 published runtime
1899deab8eb6440454d781a8621099f665b35dbe0a98a7a61c6eff5443805d07 from
ef466 (11,226 B archive, 472,591 B reconstructed). Backups ef466/9d31;
game remains706451 with fae889/c076 backups. The runtime enables the preset
for the existing game, but does not establish interactive launcher integration.
Current image stays run125156; no repeat benchmark.

**Workflow-only review 12:46 UTC:** Reuse first successful control receipt;
OFF123348 already satisfied the capture before an unnecessary duplicate
OFF123558 (57.96 s). State explicitly that status requests never authorize a
new launch. Decide required phase/evidence before capture: frame900123134
(35.25 s) was superseded by the frame1800 pair. ARM compiler314.65 s, runtime
package4.23 s, targeted harness0.401 s, native compile/render work406.35 s
including duplicate. Stable+one backup leaves room for current publication;
chain existing deployment/pair gates directly. Next review13:16 UTC.

**Pose cache capacity local screen:** Existing Gaspar physical070937 shows
an immutable-pose whole-cache flush at the 4 MiB payload limit around the
late camera transition. Root added a default-off 8 MiB payload experiment;
the existing pose cache fixture passed, including snapshots and modifiers.
Same-candidate frame900 ON114805/OFF115024 had 0 changed RGB pixels. Timed
ON115132 had 0 evictions through tick2700, 2395 misses and 7,697,088 payload
bytes; ~60 Hz, no reset. Its final scene selected 63,663 indices, outside the
predeclared 65–68k late-scene gate, so that comparison was stopped. The existing
logs suggest a separate earlier combat-interval question: same-candidate
ON115132 versus OFF115436 in ticks900–1800 had 766 versus 1440 misses (46.8%
fewer ON), no ON eviction, mean 43,373 versus 43,558 visible indices and
private evaluation deltas 1621 versus 1508. Full native FPS was 289.76 versus
291.90, with divergent late scenes; no late-scene or handheld speed claim.
Typed opt-in handheld forwarding and three batched focused harness filters
passed. Runtime115902 built with quarter-error and policy1:359420:359420:392164.
PGO/ThinLTO ARM build115943 passed, with 12,555 PGO counts discarded for the
changed remember_pose and two new unprofiled initialization functions; compare
only same-build controls. Guard120736 retired exactly bde7 (game) and ca9189
(runtime). Runtime release b702413f1377d76609992844d502987ef6436607dcd14f719e697b61cfcf248b
transferred 11,067 B archive/reconstructed 472,117 B; game release
d82963c70e70481f3df72cbf86320844eeac7936f2c0eb070f5fa94bce1692d5
transferred 8,136,607 B archive/reconstructed 84,595,664 B. The delta plans
listed 36,468/8,206,423 B before archive compression. Physical ON120904 had
30.3/30.9/27.2/30.4/30.6/31.3/30.8/31.1/32.9 FPS, 59.987 Hz, audio17
underruns/0 drops, peak448,065,536 B; OFF121247 had 30.5/32.2/30.9/31.2/
30.5/31.0/32.2/31.3/32.3 FPS, 60.010 Hz, audio15 underruns/0 drops,
peak476,282,880 B; both failcnt0 and no reset. Later scenes diverged and the
early27.2 dip preceded either cache flush, so this does not identify a cause.
The physical pair did not support promotion; root removed the experiment and
forwarding from source. Image custody moved zero-copy111801→120904→121247;
guard121650 removed only the two image-free predecessors. Current image:
`/mnt/sdcard/rerac/lab/runs/20261108T121247Z-device-game-b3be4c1d4ff2/runtime.squashfs`.
Guard121901 then retired exactly the rejected d829/b702 releases. The stable
game/runtime releases fae889/9d31 and their c076/28eb backups remain on SD2.

**Workflow-only review 12:16 UTC:** Preauthorize physical ON→OFF after existing
audit/marker/custody gates; last ON→OFF request took 83.77 s including review.
Keep separate predefined questions for distinct scene phases and reuse the ON
when it answers another supported question. Prepare retention and focused host
switch checks during ARM compilation when possible; build completion→retention
took 156.02 s including the post-build filter and review. Native machine work
266.78 s, ARM compiler312.02 s, runtime package4.42 s, SSH walls134.16/133.19 s;
these are measured work, not idle. Next workflow review12:46 UTC.

**Workflow-only review 11:46 UTC:** HUD and effects candidates took 267.03 s
and 267.73 s of logged local machine work; Eudora SSH lifecycle took 135.47 s,
excluding focused-test compilation and orchestration. Predeclare the intended
scene signature and phase, and stop after ON if it misses that signature,
before running a control that cannot support attribution. HUD's divergent ON
scene made its timed pair inconclusive; do not mislabel it a proven regression.
Keep conditional capture/timing legs in one ticket and advance on the existing
decision, avoiding extra narrative handoffs. Both prior candidates stopped
before ARM/device publication. No data recheck or broad testing. Next workflow
review 12:16 UTC.

**Fast-effects pass fusion local screen rejected:** An opt-in candidate moved
whole, homogeneous effect batches after world transparency inside the same
pass, only with matching MSAA-off view settings. Focused retained-HUD test
passed; same-candidate frame900 ON113932/OFF114156 had 0 changed RGB pixels.
Timed Gaspar ON114257/OFF114421 was 293.023/291.971 FPS (+0.36%), both
about 60 Hz; comparable summaries and same settled 66,846 visible indices.
This missed the predeclared 3% gate. Source and native forwarding removed;
frozen evidence remains, no ARM build or SD2 write.

**HUD private visibility local screen rejected:** A default-off experiment
avoided Bevy's scene scan for the two private HUD views and reconstructed
their owned visible lists. Focused retained-HUD test passed. Same-candidate
frame900 ON112901/OFF113125 had 0 changed RGB pixels with the ammo HUD
visible; root reviewed ON. Timed Gaspar ON113258/OFF113437 was 295.43 versus
291.57 FPS (+1.32%, below the predeclared 3% gate), both about 60 Hz, but the
settled views diverged to 43,026 versus 66,846 visible indices, so the small
difference is not attributable. No ARM build or SD2 write. Source and native
forwarding were removed; frozen evidence remains. Review identified needed
per-view ownership and renderable-camera fallback for any future attempt.

**Eudora movement and camera coverage:** Scout111507 showed the short
300–314 half-stick movement grounded on the grassy platform. Physical111801
followed that movement with the saved camera sweep, with audio enabled and
current game/runtime. Its five-second windows were 37.3/36.7/35.2/33.1/33.5/
33.4/33.7/37.9/38.8 FPS; actual 60.0129 Hz/2702 ticks, max 51.05 ms, audio
19 underruns/0 dropped frames, peak 506,904,576 B/failcnt0; no reset/death.
This is one sampled route, not a whole-planet guarantee. The runtime image
moved zero-copy from111101 to `/mnt/sdcard/rerac/lab/runs/20261108T111801Z-device-game-27f29576c451/runtime.squashfs`;
guard112203 removed only image-free111101 and restored the launcher.

**Workflow-only review 11:16 UTC:** For capture comparisons report candidate
and frame IDs, comparison mode, and changed RGB pixel count; RGBA difference
bounding boxes can incorrectly hide RGB changes when alpha is unchanged. The
half-resolution HUD pair had 2,541 changed pixels; earlier exact equality
claims were supported by existing identical PNG hashes. Prewrite physical
commands during the local scout: the Rilgar scout-to-request interval was
92.89s, including review and preparation. No duplicate captures or broad
validation are needed. Next workflow review 11:46 UTC.

**Workflow-only review 10:46 UTC:** Choose the known feature-visible frame
before a visual comparison. HUD frame2100 ON/OFF took65.68/65.64s but had no
visible HUD; frame900 is now being compared for that specific need. Compare
only exact same-candidate/tick/common-setting receipts. ARM result→deploy was
97.38s, deploy→physical47.62s and physical result→cleanup152.96s including
review; recoverable portions unknown. Prepare deployment and cleanup commands
as soon as their candidate paths are known. No broad testing or data recheck.
Next workflow review11:16 UTC.

**Workflow-only review 10:16 UTC:** Preserve the exact ARM build command with
its `RERAC_HANDHELD_IMAGE_ID`, PGO and ThinLTO settings. Missing the image ID
at101229→corrected101250 cost20.21s and stopped before compilation. Prewrite
native ON/OFF controls as for the physical pair: device ON→OFF request was
0.556s versus native capture61.58s and paced85.83s including review; recoverable
shares are unknown. Batched four-filter harness took0.269s. The current
runtime policy has no level-scoped prewarm setting, so there is no existing
runtime-only substitute for the pending game publication. Next review10:46.

**Workflow-only review 09:46 UTC:** Keep native and device capture diagnostics
off by default; no blanket rerun of previous captures. Batch already-prepared
focused harness filters: four individual invocations spanned20.68s including
review, with0.93s total test time. Runtime packaging took4.33s, ARM compiler
316.16s; guarded retention ran during the ARM build. Proceed directly with
the prepared delta publications and matched physical pair after the existing
build/PGO gate. Next review10:16 UTC.

**Native capture profiler correction 09:33 UTC:** The visual-capture helper
had unconditionally set `RC_RENDER_DIAG=1`, which installs Bevy's render
diagnostics plugin. Replay092955 had already completed before root discovered
and stopped it; earlier captures using that default also enabled the plugin.
This violated the no-profiler instruction. Native timed runs independently set
the variable to0, as did the physical runs; the rejected handheld diagnostic
was not retried. The capture helper now explicitly sets it to0, and focused
test093234 passed. Replay093119 used the corrected helper, fast effects and the
existing optional late-trim deferral, with no added profiler: existing messages
show late59- and60-pipeline batches. Root saw a coherent Quartu frame1200.
An opt-in, local-only ordinary actor-pass prewarm candidate passed its focused
Rust test. Same-binary, no-profiler Quartu captures ON093356 and OFF093641
used fast effects and existing deferral markers: all nine ON passes and
additive were ready before measurement, ON had one later batch63 whereas OFF
had an earlier batch59 and later60, and frame1200 images were pixel-identical.
The late60/63 occurs immediately before frame1200 screenshot capture; Bevy
specializes a screenshot pipeline at capture. Physical091430 likewise logged
batch54 after performance complete, before its screenshot. Do not treat the
terminal batch as a measured-gameplay stall. Nearby scene summaries matched.
The result justifies a physical ON/OFF pair,
but does not identify the pipeline or prove the handheld stall is fixed. Root
added an explicit scoped switch to the client and benchmark helpers; focused
tests093914/093918/093923 passed. Runtime094008 built with quarter-error and
policy1:359420:359420:392164; ARM PGO/ThinLTO game094042 is compiling.
Guard094135 removed only older game3c0eb and runtime2c2ef using their own
receipts. Runtime deploy094858 published9d31dda8e8edee9b6042228782dea5e5b5f313e07574027d05f53d2e32a89aed
(11,028 B transferred /471,984 B reconstructed); game deploy094910 published
c0761865d5801c64d939c9a7b883e6bba4d239a1b3efb972e142e05ad0c1440f
(10,531,912 B transferred /84,594,752 B reconstructed). Backups game bde7,
6d239 and runtime28eb, ca9189 remain. ON physical run094941 and its gated
same-game OFF comparison095212 passed. ON passed with nine fade variants
and additive exact-ready, including all three ordinary AREF96 passes. Its
post-start windows39.0/36.1/32.7/30.6/30.7/31.0/36.1/39.3/39.4 FPS,
actual59.980Hz/2700 ticks, max67.93ms, p95 36.54ms, audio22 underruns/0
dropped frames, peak489,738,240 B/failcnt0. Same-game OFF095212 with ordinary
warmup disabled yielded36.4/36.7/24.7/30.3/30.9/30.6/37.4/38.9/39.1,
actual58.815Hz/2647 ticks, one951.64ms frame, audio20 underruns/0 drops,
peak515,153,920 B/failcnt0. This supports the ON win on one route, not a
whole-planet guarantee. Image moved zero-copy091430→094941→095212; guard095611
removed only image-free091430 and094941. Current image:
`/mnt/sdcard/rerac/lab/runs/20261108T095212Z-device-game-546b85f58e61/runtime.squashfs`.
Installed c076 needs explicit warmup flags; root has prepared automatic
Quartu-only source policy with explicit-off handling; focused Rust policy and
four batched harness filters095638/095752 passed. Automatic-policy native
capture101030 ran on candidate100105 with all four overrides unset: all nine
fade and additive variants became exact-ready, and frame1200 was pixel-identical
to explicit ON093356. The unrelated Gaspar candidate below missed its gate,
so the Quartu change was built alone for normal use (ARM101250); the preceding
101229 invocation stopped before work because the pinned image ID environment
variable was absent. Build101250 passed and had no new unrelated PGO losses.
Guard101312 removed only older game6d239. Game deploy102023 published
fae889271e9c8601305db286250ad06296e050076cce8d9723e7701f858a5f37 from c076
(4,012,471 B transferred /84,595,136 B reconstructed). Backups c076/bde7;
runtime remains9d31 with backups28eb/ca9189. Physical102123 passed under the
normal preset with all four prewarm overrides unset and audio ON: all nine fade
and additive variants exact-ready; post-start38.6/35.7/32.8/30.6/30.5/31.0/
35.8/39.0/39.1 FPS, actual60.011Hz/2701 ticks, max60.91ms/p95 37.09ms,
audio24 underruns/0 dropped, peak492,498,944 B/failcnt0, no >250ms frame.
This validates the automatic improvement on this one route, not all of Quartu.
Image moved zero-copy095212→102123; guarded cleanup of image-free095212 is
complete via receipt102624. Current image: `/mnt/sdcard/rerac/lab/runs/20261108T102123Z-device-game-f9b5d3719a2f/runtime.squashfs`.
No game-data check.

**Gaspar bounded prop pairs local screen:** Root added a default-off Gaspar
experiment pairing only disjoint, adjacent fixed-prop cells within existing
allocation limits and U16 bounds; per-instance selected indices remain intact.
The eventual source additionally requires split-alpha OFF; frozen candidate
100105 predates that guard but both local screens used split-alpha OFF.
Focused greedy-pair test passed. Same-candidate frame900 ON100105/OFF100413
were pixel-identical; ON merged40 pairs and reduced116 resident prop meshes to
76 with172,751 vertices unchanged. This count is not active draws per frame.
Paced50Hz matched40s ON100559/OFF100824 had clean audits and ~59.99Hz. The
43,026-index view had540 source decisions in both; later ON68,043 indices had
1080 decisions vs OFF67,017/1320 (18.2% fewer, slightly different visibility),
missing the20% work gate. Both were30.86 native FPS, presentation-limited.
Root removed the experiment and native forwarding; no throughput or handheld
test. Audio WAV/async was configured; the native container has no audio
output device, so captured WAV drops say nothing about physical audio. No ARM
build or device write for this test. Quartu automatic-policy capture101030
passed on candidate100105 with all four explicit prewarm switches unset.

**Gaspar HUD sensitivity local screen:** The existing HUD still replaces its
mesh when animated primitives change; old Mac measurements of global asset
invalidation are not an ARM estimate. Root added a local-only replay switch
for `RC_HUD=0` as a broad diagnostic, never a playable setting. HUD-ON102643
passed with active HUD, 288.45 unpaced native FPS, ~60Hz and a 43k→67k world
transition; HUD-OFF102843 on the same candidate/script/audio measured312.42
FPS (+8.31%), ~60Hz, no reset and matching start/settled world-index totals.
This passes the5% sensitivity gate for a local HUD-preserving prototype, but
removing the HUD affects more than mesh insertion and can change gameplay/RNG,
so8.31% is a broad bound, not expected benefit. No device write.

**Rilgar attack-input coverage:** Scout110836 reuses the safe 600–689 walk
and 900–2099 camera sweep from physical064808, adding eight brief SQUARE
inputs. Frame1500 showed Ratchet upright on the platform; no reset/death was
logged. Existing logs do not establish whether attacks hit, so do not label
this confirmed combat. Physical111101 on gamefae889/runtime9d31 passed:
post-start35.1/32.9/31.9/31.0/32.2/32.2/35.0/35.6/35.2 FPS,
actual59.995Hz/2701 ticks, max48.15ms/p95 34.34ms, audio20 underruns/0 drops,
peak532,545,536 B/failcnt0, no reset. Terrain LOD1/U16, prop U16 and four
fade variants activated. Image moved zero-copy102123→111101; guard111428
removed only image-free102123. Current image:
`/mnt/sdcard/rerac/lab/runs/20261108T111101Z-device-game-2e44906aa233/runtime.squashfs`.
No data check, profiler or release publication.

**HUD live-mesh local rejection:** A default-off prototype retained the main
HUD asset and index allocation, publishing changed packed vertices to fresh
dedicated allocations; it retained the target until actual draw acknowledgement
and fell back on overflow. Focused packing/retention tests passed. Same-binary
frame900 ON104628/OFF104724 were pixel-identical with the ammo HUD visible;
frame2100 ON104141/OFF104503 also matched but did not show the HUD. Matched
unpaced Gaspar ON104827/OFF104951 ran290.346/297.285 FPS (−2.33%) and ~60Hz,
with comparable visibility and no reset. It missed the3% improvement gate;
root removed the prototype, diagnostic switches and associated test additions.
Frozen evidence remains. No ARM build or device write for this experiment.

**Half-resolution HUD local screen:** An opt-in local prototype halves both
HUD RGBA16F target dimensions at creation and aspect resize, maps scissor
coordinates back to logical pixels, and adjusts composite sampling bias.
Focused aspect test passed. Same-candidate frame900 ON105842/OFF110058
changed2,541 RGB pixels in the ammo HUD region (bbox529,21–621,59; max channel
delta82); root saw a softer but readable ammo display. The initial automated
claim of pixel identity was wrong because RGBA difference ignored RGB when
alpha matched; future image diffs must compare RGB or channel bytes. Previous
Quartu, Gaspar pairing and HUD live-mesh equality claims above were confirmed
by identical complete PNG digests. Matched40s ON110240/OFF110357 measured
289.293/288.231 FPS (+0.37%), ~60Hz with comparable scene progression, below
the3% gate. The prototype and forwarding were removed without broader quality
checks or device testing. No ARM/device write for this experiment.
The device client also defaulted capture-only runs to `RC_RENDER_DIAG=1`;
root corrected it to0 and the fix is present in runtime9d31. Older backup28eb
still has the old capture default. Timed device benchmarks already set0.
Focused device-client capture/profiler test093830 passed.

**Workflow-only review 08:46 UTC:** Prepare full conditional device command and
exact cleanup while the scout/run is active. Scout→device handoffs were
67.96–79.99s and result→cleanup53.47–140.80s, including necessary review and
preparation; recoverable shares are unmeasured. Quartu's additive-only screen
reused the existing matched control and avoided both another baseline and
unnecessary publication. Physical SSH walls137.67–144.43s included the45s
measurements and lifecycle. Next review09:16 UTC.

**Quartu short movement and hitch:** Native083344 raised the camera with
right-stick540–900 and walked half-speed600–614; root saw Ratchet grounded
within a broad platform at frame900, with no reset. Physical45s/audio083537
used the same movement plus alternating camera901–2100 under current
preset/policy. Post-start windows36.3/29.4/24.3/30.5/30.8/30.9/38.8/38.6/
39.0 FPS, actual57.487Hz/2588 ticks, audio21 underruns/0 drops, peak
516,661,248 B/failcnt0. Two consecutive959.32/1012.58ms frames ended
8.39/9.41s into the measured period near the first sweep; the cause is not
established. Terrain used LOD0/two U16 meshes, guarded hold/fresh and prop
simplification active; no reset. Image moved zero-copy from082754; guard083924
removed only image-free082754. No profiling or data check.

Physical084131 tested only explicit additive moby prewarm against083537's
same route/game/runtime/audio; exact main-view additive ready after37 frames.
Paired961.29/968.83ms pauses persisted at8.41/9.37s, windows37.5/36.5/19.3/
30.7/30.8/30.7/35.8/38.9/39.2, actual57.567Hz, audio21 underruns/0 drops,
peak521,392,128 B/failcnt0, no reset. Additive alone does not fix this route.
Image moved zero-copy from083537; guard084451 removed only image-free083537.
The image later moved through the fade and translucent screens below.

**Quartu opt-in fade prewarm:** Root extended existing static-actor fade
eligibility to level15, leaving the automatic preset OFF. Two focused
policy/eligibility tests passed; native084642 queued four exact fade variants,
all ready within23 frames, additive ready after22, no timeout, and root found
frame900 coherent. ARM PGO/ThinLTO build085014 passed; only two new warnings
concern startup-prewarm paths (fade spawn discarded up to1515 PGO counts).
Guard085720 retired only game04d092. First delta attempt085745 failed locally
before publication because the device-build container lacks zstd; corrected
rerac-dev deploy085837 published bde7b969c1c2e802fb9596233333efd60100540d61a4a4d112bc29310c1242e1,
transferring7,464 B and reconstructing84,594,112 B on SD2. Game6d239 and3c0eb
remain backups. Physical fade-ON085936 is in progress against084131 with
additive already ON and all other settings unchanged. Require all queued fade
variants ready, audio/actual ticks, all >250ms frames and custody; keep the
preset OFF until evidence warrants promotion. No data checks or profiling.

Fade-ON085936 queued four and all four exact-main-view fade variants plus
additive were ready. It had one943.84ms frame at8.42s, rather than the two
consecutive ~1s frames in084131, windows37.6/36.9/25.2/30.8/31.0/30.7/
36.3/39.2/39.1, actual58.818Hz,20 audio underruns/0 drops, peak493,993,984 B/
failcnt0. This is a partial single-pair improvement, not >30 acceptance or
proof of cause. Image moved zero-copy from084131; guard090414 removed only
image-free084131.

Native090505 found two additional AREF96 variants; both and the four existing
fade variants/additive were exact-main-view ready before frame900; root saw a
coherent image. Host-only allowlist and policy-marker changes permit an
explicit level15 translucent experiment on game085014 without a runtime/game
publication. Focused gates passed: initial090725 had one test-fixture error
from reusing an exclusive output file; root corrected that fixture and reran
only the failed filter090811. Physical090826 tested translucent ON against
085936 with the same game/runtime/audio/script; all six queued fade variants
(including two AREF96) and additive were ready before measurement. It still
had a951.38ms frame at10.53s, windows36.6/36.6/25.1/30.8/30.5/30.5/37.3/
39.0/39.0, actual58.814Hz,21 audio underruns/0 drops, peak523,362,304 B/
failcnt0. Translucent warmup does not fix the remaining stall in this sample;
leave it opt-in. Image moved zero-copy from085936; guard091149 removed only
image-free085936. Its image was later moved to091430 below.

Late-trim ON091430 retained the exact translucent/fade/additive route and
logged deferred late preparation/ready for a53-pipeline batch during gameplay,
but still had a961.45ms frame at10.46s and windows38.0/35.8/26.8/30.6/
30.7/30.6/34.6/39.3/39.0, actual58.798Hz, audio23 underruns/0 drops,
peak516,730,880 B/failcnt0; no reset. The deferral does not fix this sample;
leave it OFF. Image moved zero-copy from090826; guard091741 removed only that
image-free run. Current image is `/mnt/sdcard/rerac/lab/runs/20261108T091430Z-device-game-b25147f1abd8/runtime.squashfs`.

**Kalebo bridge movement:** Native082607 used the established
short walk600–630 and a new camera sweep900–2099 with current-quality cap200,
terrain/prop U16, simplification, fresh/guard and prewarms. Root reviewed
frame1020: grounded on a continuous railed bridge; no reset was logged.
Physical45s/audio082754 used the equivalent automatic preset/current policy
and passed with post-start windows31.9/32.5/32.2/32.2/32.2/33.3/34.1/34.2/
34.1 FPS, actual59.972Hz,21 underruns/0 drops, peak522,747,904 B/failcnt0,
p95 35.57ms/max66.63ms; no reset. Camera movement showed terrain0/60 and tie
~30/60 cache reuse. Fresh, cap200, LOD1/terrain U16, prop U16, simplifier
and additive/fade prewarm activated. Image moved zero-copy from081742;
guard083111 removed only image-free081742. Current image is
`/mnt/sdcard/rerac/lab/runs/20261108T082754Z-device-game-9ac139da0827/runtime.squashfs`.

**Hoven movement coverage:** Native081357 captured a grounded
short walk600–659 on the snow pad; frame900 showed a Thruster-Pack tutorial.
Native081530 frame1500 showed Ratchet on the pad after the tutorial cleared;
no reset was logged. One current-policy 45s/audio physical run081742 is now
using that walk and camera sweep900–2099. Physical081742 passed with post-start
windows37.2/33.7/31.8/31.5/31.9/31.5/34.0/35.5/35.4 FPS, actual60.001Hz,
22 audio underruns/0 drops, peak533,528,576 B/failcnt0, p95 38.14ms/max57.50ms;
no reset. Tie/terrain cache 0/60 near ticks1201/1801 confirmed moving view;
LOD1/U16 activated with0 fallbacks,151,130→37,854 vertices/86,094 indices.
Image moved zero-copy from080615; guard082224 removed only image-free080615.
The image later moved to Kalebo run082754 above.

**Workflow-only review 08:16 UTC:** Supply exact host command, complete game
and runtime candidate paths, script and image source in each device ticket.
Rilgar's first command failed locally on missing candidate arguments, not on
device; its total scout→physical interval109.54s includes review, and the
failure's individual cost is unmeasured. Prepare ON/OFF commands while visual
screens run; observed capture→timed60.20s and ON→OFF16.87s include review.
Hoven's later view addressed a distinct tutorial/control question, not a proven
duplicate. Next review08:46 UTC.

**Rilgar reverse-traversal coverage:** Native080342 retained the earlier
approach600–689, added reverse900–959 and shifted camera sweep1050–2249;
root reviewed frame1200 with Ratchet grounded, no reset. Physical080615 used
that new route/current policy with audio: post-start windows35.0/33.3/32.7/
30.8/31.6/31.7/32.3/35.1/35.1 FPS, actual59.993Hz,20 underruns/0 drops,
peak502,415,360 B/failcnt0, p95 34.50ms/max60.08ms, no reset. Window/phase
association is approximate. Cap100, LOD1/terrain U16 and prop U16 activated.
Image moved zero-copy from074437; guard081035 removed only image-free074437.
The image was later moved to the Hoven run above.

**Particle alpha-first local screen rejected:** A local-only shader overlay
read particle color and applied the existing A-pass rejection before loading
position data. Focused overlay tests passed; frame075517 was pixel-identical
to OFF070543. Same-candidate combat ON075653 versus OFF075742 ran280.867 vs
283.107 FPS (−0.79%), actual59.986/59.980Hz, with existing summaries showing
up to703 sprites. Both audits passed. The 2% native gain gate failed, so root
removed the overlay and its helper; no ARM build or device write.

**Workflow-only review 07:46 UTC:** Late capture071815 completion→timed
request072541 spanned378.71s including manual setup; exact recoverable share
is unknown. Use the now-tested `native_replay --seconds` to preserve capture
inputs directly. Gate native comparisons on reproduction of the physical
phase/transition rather than tick rate alone. Prefer already-deployed broad
diagnostics when they answer the question: omit-ties avoided a roughly
471,581 B runtime reconstruction versus the scoped shader alternative.
Next workflow review08:16 UTC.

**Gaspar prop-path diagnostic:** No-build physical074437 used the exact
combat script from070937 but omitted static props to assess broad prop-path
sensitivity; this is NOT a playable preset or isolated raster measurement.
Preset was unset so prop-marker audits did not require absent props; terrain
LOD1/U16 and relevant keys retained, audio on, fresh/parallel/prewarm/hold off.
Windows30.8/35.3/33.5/34.4/32.9/31.9/35.2/29.1/32.3 vs OFF070937
32.2/31.0/32.9/30.5/30.9/31.5/29.7/33.0/31.7; actual59.992Hz,18 underruns/
0 drops, peak428,949,504 B/failcnt0, p95 40.76ms/max72.18ms, no reset.
Terrain indices7080→9402, only one batch. The shifting dips and missing prop
depth make attribution weak; this does not prove raster cost or target met.
Image moved zero-copy from073556; guard074721 removed only image-free073556.
The image was later moved to Rilgar run080615 above.

**Gaspar new combat workload:** Native070543/070700 captured frames900/1800
of the known approach300–359, repeated Square presses600–1774 and alternating
camera pans600–1799. Root reviewed both: Ratchet remained on the platform with
enemies and attack effects; no reset/death was logged. Physical45s/audio-on
070937 used the same route and current policy; post-start windows32.2/31.0/
32.9/30.5/30.9/31.5/29.7/33.0/31.7 FPS, actual60.014Hz,17 underruns/0 drops,
peak477,757,440 B/failcnt0, max56.23ms/p95 36.40ms. LOD1 terrain U16, prop
U16 and simplifier markers activated; no reset. Existing timestamped logs
place31.0/32.9/30.5/30.9 as full attack/pan bins and31.5 at the ending
boundary;29.7 is wholly after the last scripted input. Visible world indices
increased43k→59k→67k near the later interval, while particle counts were low;
this does not establish the cause. Native frame2100 071815 was coherent.
Image moved zero-copy from064808; guard071258 removed only image-free064808.
The image was later moved to motion-hold run073556 below.

**Gaspar post-input motion-hold screen:** Paced native ON072541 enabled the
existing small-motion cache hold with the combat script and audio; actual
59.995Hz. Its hold marker fired early. After tick1802 one window reused13/60
and later windows reused60/60 with constant43,026 visible indices, so exact
reuse in the settled view does not prove a gain at the device's later changing
visibility transition. The target transition was not reproduced; no OFF or
device trial was run. The capture→timed setup delay led to `native_replay
--seconds`, preserving the saved options; focused helper test072651 passed.
No-build OFF073058 using simulated50000 refresh reproduced the changing view:
43,026 indices near tick1805, then54,492→63,648→63,843 near tick2106 with
0/60 tie/terrain reuse; 30.71FPS/59.997Hz. Nominal30000 had previously
lowered Gaspar's game tick rate. Same-candidate ON073303 instead diverged:
around tick2105 indices stayed41–43k despite19–30/60 cache hits, then Ratchet
was killed by class193 at tick2447 and reloaded. Actual tick rate is unavailable
because of the reset (fixed-schedule59.70Hz, max329.85ms). Thus it is not a
fair comparison, and no effect or cause can be assigned from that native pair.
Physical ON073556 used exact OFF070937 script/game/runtime/audio with only
world_lod_motion_hold enabled. Post-start windows30.0/32.4/30.6/30.2/30.0/
29.8/29.7/29.8/33.0 vs OFF32.2/31.0/32.9/30.5/30.9/31.5/29.7/33.0/31.7;
actual59.998Hz,16 audio underruns/0 drops, peak463,073,280 B/failcnt0,
p95 41.11ms/max61.12ms. The changing-visibility sequence was similar but
ended62,289 instead of67,557 indices; cache reuse rose in some windows.
Attribution is inconclusive, but ON missed >30 and is mixed/worse, so leave
hold OFF. No reset was logged. Image moved zero-copy from070937; guard073940
removed only image-free070937. The image later moved to074437 above.

**Gaspar walking scouts rejected:** Local063650 extended the known 300–359
forward pulse with600–689 half-stick; local063923 reversed and shortened the
second pulse to600–629. Both frame900 views show Ratchet at/over the edge of
the platform near lava and enemies, although neither logged a reset by that
frame; possible enemy knockback is not proven. The safe earlier frame201040
was qualified only through frame600, not through the later enemy encounter.
Do not use either new route physically without a safer scout.

**Rilgar mid-approach new route:** Native064543 preserved existing cap100/U16/
LOD1/audio and shortened the known walk600–780 to600–689; root reviewed
frame900 showing Ratchet standing on the approach. Physical audio-on064808
at this new stopping point with saved900–2099 camera sweep passed audit:
post-start bins35.0/32.5/32.0/30.3/32.0/32.4/34.5/34.5 FPS, actual60.002Hz,
audio19 underruns/0 drops, peak511,774,720 B/failcnt0, max50.18ms/p95 35.97ms.
Policy and U16/LOD/prewarm markers activated and no reset was logged. Image
moved zero-copy from063201; guard065151 removed only image-free063201. That
image was later moved to the Gaspar run above.

**Split texture updates rejected locally:** Default-off prototype split
hinted dirty regions across >=4KiB gaps when a row saved >=25%, preserving
the <=8-write/dense fallbacks; focused reconstruction/helper tests passed.
Rilgar ON065425 versus same-candidate OFF065708 passed audits and marked actual
splits. Across 13 pan-aligned existing summaries ON wrote48,344,992 versus
59,845,520 B (−19.23%) in9,771 versus8,497 spans (+15.0%); FPS39.246/39.259,
actual60.002/59.988Hz. Both byte and call gates failed; root removed the
prototype without captures, ARM build or device writes. Native FPS does not
establish Mali behavior.

**Workflow-only review 06:46 UTC:** Prewrite and chain ON→OFF controls using
existing gates; measured ON-result→OFF-render intervals were34.36s and47.92s,
including review. Record the endpoint of qualified movement routes: the safe
Gaspar frame600 did not qualify frame900. Prepare conditional device and exact
cleanup tickets during the local scout; Oltanis scout-result→device-request
89.13s and result→cleanup94.32s include interpretation and preparation, so
recoverable time is unknown. Next review07:16 UTC.

**Workflow-only review 07:16 UTC:** Prepare conditional controls and visual
captures ahead of first-leg completion; ON-result→OFF-render was31.56s and
frame900-result→frame1800-render41.67s, including review. Record script-phase
boundaries beside benchmark results so low bins are aligned before causal
attribution; saved time is not measured. Continue zero-copy SD2 custody and
stop locally failed experiments before ARM publication. Next review07:46 UTC.

**Terrain-only fresh allocation local screen:** Root tested a default-off
prototype replacing changed terrain-only index allocations while retaining
normal prop uploads; mixed sources were excluded. Focused tests passed063912.
Same-candidate Gaspar audio/pan ON064100 versus OFF064343 measured274.53 vs
284.13 FPS (−3.38%), with actual59.999/59.998Hz; both audits passed and ON
logged replacement of a changed, already-uploaded terrain stream. This missed
the predeclared local regression gate, so the prototype was removed; no ARM
build, device write or image pair. Native FPS does not establish Mali behavior.

**Oltanis automatic policy and new walking coverage:** Local scout062925
combined alternating short player movements and camera pans1800–2999 after
control; root reviewed frame2100 and no reset was logged. Physical063201
used the same new route, audio, preset and runtime28eb policy with no explicit
terrain/prop overrides. Four full movement bins were39.9/39.4/38.9/40.8 FPS,
actual59.704Hz, audio21 underruns/0 drops, peak482,693,120 B/failcnt0,
max81.59ms/p95 34.00ms. Automatic level14 LOD1/terrain U16/prop U16 activated
with0 terrain fallbacks and103,521→25,702 terrain vertices; no logged reset.
Image moved zero-copy from061421; guard063610 removed only image-free061421.
Current image is `/mnt/sdcard/rerac/lab/runs/20261108T063201Z-device-game-b3124535c018/runtime.squashfs`.
This is a new short route, not a full-level or audio-continuity guarantee.

**Gaspar parallel tie-record experiment rejected:** Root prototyped a
default-off, two-chunk split of the independent tie-record calculation using
the existing task pool; focused split test passed. Same-candidate local Gaspar
pan/audio pair062126/062354 gave ON276.20 versus OFF278.02 FPS (−0.66%), with
actual59.9998/60.0571Hz and clean audits. This missed the predeclared +3%
screen; root removed the prototype. No ARM build, device write or additional
visual tests. Result is a native screen, not a device performance claim.

**Oltanis LOD1 + terrain U16 physical result and runtime policy:** Two
opposite camera views (055836/055304 and 060044/060211) retained coherent
terrain and skyline with the reduced-detail setting. Physical ON060429 moved
at 36.6/36.4/35.8/37.4 FPS versus prop-only OFF055441 at 31.0/30.5/30.5/
30.1. Actual 59.746 Hz, audio20 underruns/0 PCM drops, peak499,871,744 B,
failcnt0, max90.614ms/p95 34.535ms. LOD1 had0 fallbacks and terrain U16
compacted103,521 to25,702 vertices/56,628 indices. Guard060806 removed only
image-free055441. Runtime policy now includes level14: schema1 masks
359420/359420/392164. Focused policy harness060852 passed; runtime candidate
060931 uses quarter-error. Guard061012 retired only runtime f4fd, then
deploy061040 published runtime 28eb758a7746d26e176ae975f73ab39cf62408e330856547a1e72f2fae89dbf8
from 2c2ef: 2,371 B transmitted and 471,581 B reconstructed. Run060429 used
explicit overrides; the newer063201 run above exercised the automatic level14
policy. Do not repeat the dataset check or a full benchmark.

**Opening Veldin coverage:** Native scout061225 used level0, audio, profile
cache and short camera sweeps1200–2399; frame1500 was visually coherent.
Physical audio-on 45s/192p run061421 passed with post-start windows42.3/48.7/
45.5/37.6/36.2/36.6/36.0/40.1/42.9, actual59.688Hz, audio17 underruns/0
drops, peak431,157,248 B/failcnt0, max51.26ms/p95 34.73ms. The marker
accepted policy 1:359420:359420:392164. Runtime image moved zero-copy from
060429, and guard061749 removed only image-free060429. Current image is
`/mnt/sdcard/rerac/lab/runs/20261108T061421Z-device-game-39ba98a07471/runtime.squashfs`.
These are camera samples, not whole-level gameplay proof.

**Workflow-only review 06:16 UTC:** Defer all repository edits through the
runner's source-freeze window: failed060022 cost0.869s and the corrected
request followed22.53s after the first, with no duplicated render. Runtime
policy deployment reconstructed471,581 B rather than84,594,112 B for the
prior game deployment; packaging4.165s, deploy1.491s. Prepare conditional
tickets and advance directly; observed handoff intervals include review and
do not establish idle time. Next review06:46 UTC.

**Oltanis LOD1 + terrain U16 local scout:** ON frame2100 055836 preserved
the reviewed plaza and skyline compared with prop-only OFF055304. Audit
passed; LOD1 had0 fallbacks and compacted terrain103,521→25,702 vertices /
56,628 indices. This deliberately reduces terrain detail. One matched
opposite-angle frame2175 pair is authorized before any physical test.

**Oltanis prop U16 physical result:** Same game6d239/runtime2c2ef and
camera/audio route, ON055441 moving bins31.0/30.5/30.5/30.1 FPS versus
OFF054833 30.1/30.5/29.7/31.6. Although ON windows all exceeded30, the
mixed shifts and ~0.05FPS mean difference do not establish material gain;
do not promote yet. Actual59.679Hz, audio22 underruns/0 drops,
peak500,645,888 B/failcnt0, max89.017ms/p95 40.281ms; audit passed,
76 prop meshes/draws unchanged. Image moved zero-copy from054833; guard055804
removed only image-free054833. A separate LOD1+terrain U16 visual screen is the next
candidate, with user-accepted fidelity tradeoff and zero-fallback gate.

**Oltanis new moving-camera result:** Current game6d239/runtime2c2ef,
054833, 60s/audio/policy with camera1800–2999 after control frame1462,
passed audit. Moving bins30.1/30.5/29.7/31.6 FPS, post-script held40.3/
40.2/40.2; actual59.703Hz, audio18 underruns/0 drops, peak503,205,888 B/
failcnt0, max119.127ms/p95 38.809ms. One moving bin misses strict >30.
Image moved zero-copy from054217. Local prop-U16 ON055304 passed audit and
was pixel-identical to OFF054636, retaining76 meshes/draws; same-game
physical ON is launching. No terrain-LOD change is involved.

**Workflow-only review 2026-11-08 05:46 UTC:** Seed ordinary route scouts
from the corrected profile-based cache receipt; reserve explicit cache-hit
assertions for cache experiments. The Veldin diagnostic mismatch caused one
extra 34.305s render; total failure→corrected result151.34s included useful
helper work/review. Reuse the qualified short75-tick sweep where appropriate;
Orxon's initial long-sweep discovery produced a flat view, but was useful
evidence rather than proven waste. Preauthorize exact predecessor cleanup
and prepared next commands; observed scout→physical requests were 74.18s,
30.53s and44.41s, with unknown recoverable share. Physical 45s runs took
125.52–134.15s SSH wall including lifecycle work. Next review06:16 UTC.

**Oltanis new camera scout:** Level14's old 025235 result was audio-off and
intro-mixed (~38FPS post-intro); saved control return was frame1462. One
no-build audio/policy native scout054636 at frame2100 used short alternating
camera sweeps1800–2999 and normal cached profile; audit passed, control
returned at frame1462 and root reviewed a coherent city/player view. One
60s audio-on physical run from Novalis054217 is authorized; this is new
workload coverage, no game-data check/build.

**Novalis new moving-camera result:** Game6d239/runtime2c2ef, 054217,
45s/192p/audio+async, saved policy and camera-only600–1799: moving windows
36.9/33.2/33.5/32.9 FPS, held35.0/40.1/40.0/40.3; actual59.9997Hz,
audio16 underruns/0 drops, peak496,889,856 B/failcnt0, max64.728ms/p95
36.243ms. Audit passed, policy marker correct; level1 remains LOD0/no U16.
One sampled route passed, not whole-level evidence. Image moved zero-copy
from053532; guard054502 removed only image-free053532. The conditional LOD1/U16
screen was skipped because all moving bins exceeded30.

**Novalis new camera scout:** Level01's earlier 015953 sweep sample was
stationary/audio-off (~37FPS); arrival dialogue was dropped and no long intro
was logged. A no-build native frame900 scout is authorized from corrected
Veldin17 053425 with level1 and the same audio/policy/short-sweep600–1799
script. Scout054057 passed and root reviewed a coherent player/buildings view.
One physical run from level17 baseline053532, changing only level, is
authorized; no data check/build.

**Veldin Orbit new moving-camera result:** Game6d239/runtime2c2ef, 053532,
45s/192p/audio+async, saved policy and camera-only600–1799: moving windows
37.0/31.2/31.1/31.8 FPS, held32.9/40.1/40.5/40.7; actual59.990Hz,
audio16 underruns/0 drops, peak463,585,280 B/failcnt0, max57.293ms/p95
35.104ms. Audit/lifecycle passed, policy marker correct; level17 remains
LOD0/no U16. One sampled route passed, not a whole-level guarantee. Image
moved zero-copy from052657; guard054018 removed only image-free052657. The
conditional prop-U16 screen was skipped because all moving bins exceeded30.

**Veldin Orbit new camera scout:** Level17's earlier 023449 sweep sample was
stationary and audio-off (~36FPS), with no intro observed. A no-build native
frame900 scout is authorized by replaying Orxon052506 with level17 and the
same audio/policy/short-sweep600–1799 camera script. Scout053154 showed a
coherent room/player view but failed only the inherited `--world-lods cached`
diagnostic that requires an identical-input cache hit. Its own profile log
shows `cache_world_lods=1`; changing camera can legitimately produce no hit.
Root added `native_replay --profile-world-lods` to omit the unnecessary test
flag while using that same profile. Focused helper check053416 passed;
corrected scout053425 passed, retained `cache_world_lods=1` and was
pixel-identical to reviewed053154. One physical level17 camera test is
authorized from Orxon052657. No game-data check/new build.

**Orxon new moving-camera result:** Current game6d239/runtime2c2ef,
052657, 45s/192p/audio+async, recorded policy snapshot and camera-only
600–1799, passed audit. Held/start37.1/33.3, moving32.5/32.6/33.0/35.0,
held36.3/36.6/36.5 FPS; actual59.971Hz, audio17 underruns/0 drops,
peak477,270,016 B/failcnt0, max91.142ms, no >100ms/no reset. Level10
correctly used uncapped props, LOD0, no U16 or prewarm; exact policy marker
present. This is one sampled new view, not whole-level evidence. Image moved
zero-copy from051704; guard053038 removed only image-free051704. No prop-U16
screen was run because all moving windows passed.

**Orxon new moving-camera scout:** Earlier audio-on223447 was stationary at
~36 FPS; no played intro was logged. Root added bounded `native_replay --level`
to change levels without rebuilding the recorded environment. Focused helper
test and a no-build level10 frame900 camera-only scout are authorized using
new native policy-capable candidate050126, full runtime mask, audio and script
600–1799. First scout052335 used 300-tick camera sweeps and passed technical
audit, but root saw an almost solid fog-colored frame, unsuitable as a moving
benchmark. Corrected 75-tick alternating sweep scout052506 passed and root
reviewed a coherent factory/player view. One 45s audio-on physical camera
workload is now authorized using current game6d239/runtime2c2ef and saved
policy snapshot from051704, with no game-data check or new build.

**Runtime policy bridge: Batalia physical result:** 051704 on game6d239/
runtime2c2ef used recorded policy `1:343036:343036:375780`; the exact engine
marker and automatic level8 LOD1, terrain U16, prop U16 and prewarm markers
activated. Moving windows 35.8/32.3/35.1/33.8 FPS, actual59.766Hz, audio18
underruns/0 drops, peak439,320,576 B/failcnt0, max64.904ms/p95 36.816ms;
audit and lifecycle passed. Terrain56,299→14,848 vertices/34,680 indices,
0 LOD0 fallback. This is a single route and demonstrates the intended policy
activation, not an all-game or FPS-attribution claim. Image moved zero-copy
from043908; guard052051 removed only image-free043908. Current image is
`/mnt/sdcard/rerac/lab/runs/20261108T051704Z-device-game-1533ca1cf419/runtime.squashfs`.
A report that called043908
the prop-only control was incorrect:043908 already had terrain+prop U16;
prop-only control was042903.

**Workflow-only review 2026-11-08 05:16 UTC:** Use the versioned bridge for
future eligible scope-only updates after its current device test; projected
runtime reconstruction ~0.47MB versus game ~84.59MB avoids ~84.12MB (99.44%)
per such publication, not yet a measured future saving. Batalia already
justified this game's publication. Include legacy/no-policy replay and frozen
client compatibility in the first policy-change review, avoiding late fixes
without adding a new verification stage. One 86.34s native compile served two
77.27/77.42s distinct captures; first result→second render was 23.28s.
ARM result→runtime request was 36.71s, runtime package 4.54s. No substantial
avoidable idle interval was established. Next workflow review 05:46 UTC.

**Runtime policy bridge publication:** ARM game050815 built with
`planet-policy-masks-v1`; runtime051411 built with quarter-error and schema1
masks343036/343036/375780. Exact guard removed only old game4e2bc6 and
runtime07795. Game deploy051550 published 6d23953e…b3c5c5 from3c0eb with
9,922,655 B transferred /84,594,112 B reconstructed; runtime deploy051634
published 2c2ef86e…a4bc3248 from f4fd with 10,976 B /471,581 B. Existing
game3c0eb and runtime f4fd plus standard runtime remain backups. One Batalia
60s/audio/pan physical run is starting with `--use-runtime-policy` and all
three scoped settings automatic; image043908 is the zero-copy source. This
tests the policy bridge and qualified Batalia settings, not normal-play launch.

**Runtime-owned planet policy bridge in progress:** To avoid future ~84.6MB
SD2 reconstructions for scope-only changes, root is bundling an optional
versioned runtime policy containing bounded level masks for automatic LOD1,
terrain U16 and prop U16. The game resolves masks per level, keeps explicit
feature overrides and existing geometric/fallback guards, and emits an
accepted-policy marker. Runtime metadata supplies a snapshot, benchmark
replay records/preserves it unless explicitly switched to the selected
runtime's policy, and old games without the new capability are rejected for
policy requests. Legacy receipts remain policy-free unless explicitly adopting
the selected runtime policy; exact older clients remain eligible only without a
policy. Compiled defaults remain the fallback; LOD0 U16 on9/15/16 is independent
of the LOD1 mask. Focused Rust 4/4 and Python8/8 plus regressions1+3 passed.
One targeted native forwarding test passed. Native Batalia empty-mask 050126
passed with policy marker `1:0:0:0` and no LOD1/terrain-U16/prop-U16 markers;
same-candidate level8 mask 050433 passed with `1:256:256:256`, LOD1/terrain
U16/prop U16 active and 0 LOD0 fallback. This is not yet built/deployed and applies only
to the benchmark-launch path, not interactive
launcher/saves. No new FPS claim, game-data check or full suite.

**Batalia preset scope pending:** Root extended the opt-in planet preset to
select level8 fixed terrain LOD1, terrain U16 and prop U16, matching the
qualified physical 043908 recipe and retaining explicit OFF/fallback behavior.
Host audit and targeted policy tests updated; focused checks are running.
This is not yet built/deployed; until a meaningful bundled game publication,
older game3c0eb should use explicit overrides on level8. Avoid a ~85MB SD2
rewrite solely for this scope change if another improvement can be bundled.

**Batalia LOD1 + terrain U16 physical result:** Same game3c0eb/runtime f4fd,
043908 added only terrain LOD1 and terrain U16 to prop-U16 ON042903. Full
moving windows33.5/35.2/33.6 FPS versus OFF31.6/34.1/30.4; actual
59.754/59.749Hz, audio26/23 underruns and zero drops, peak454,410,240/
474,193,920 B, failcnt0; max72.165/67.55ms and p95 37.149/40.11ms. ON
terrain compacted 56,299→14,848 vertices /34,680 indices, zero LOD0
fallback, prop U16 remained active. Two camera angles were visually coherent;
this is reduced terrain detail and a single sampled route. Image moved
zero-copy from042903; exact predecessor cleanup is underway. Both qualified
level8 prop U16 and LOD1/terrain U16 should join a later bundled preset game
update, avoiding an executable reconstruction solely for a policy scope.

**Batalia LOD1 + terrain U16 local scout:** Frame2550 ON043238 preserved a
coherent starting platform and factory compared with prop-U16/LOD0 OFF042714.
LOD1 reported zero fallbacks and terrain compaction 56,299→14,848 vertices /
34,680 indices; audit passed. This deliberately reduces terrain detail.
Matched reverse-pan frame2850 ON043519/OFF043659 also passed audit; root
reviewed both angles as coherent. One same-game/runtime 60s audio-on device
ON against prop-U16/LOD0 OFF042903 is authorized without a build; no hardware
FPS gain or whole-route quality is established yet.

**Batalia prop U16 physical result:** Same game3c0eb/runtime f4fd and saved
042159 60s camera/audio route, ON042903 changed only prop U16. Full moving
windows31.6/34.1/30.4 FPS versus OFF29.9/31.9/30.9, actual59.749Hz in both;
audio23/21 underruns, 0 drops, peak474,193,920/468,398,080 B, failcnt0;
max67.55/65.54ms and p95 40.11/43.16ms. All ON moving windows exceeded30,
but margin remains narrow and a single comparison is not all-route evidence.
Pixel-identical native screen and U16 marker passed; 44 draws unchanged.
Image moved zero-copy from042159; guard043221 removed only image-free042159.
Keep level8 prop U16 explicit until a further justified bundled game build;
do not reconstruct 85MB solely for a policy-scope update.

**Batalia prop U16 local gate:** ON frame2550 042714 versus saved OFF041935
passed audit and was pixel-identical. Prop U16 activated with unchanged
44 meshes / 234,114 vertices / 44 draws. One same-game/runtime, same-route
physical ON versus saved OFF042159 is authorized and launching; no game
build, runtime publication or data check.

**Batalia new moving-camera result:** Game3c0eb/runtime f4fd, 042159,
60s audio-on auto preset and camera pan2400–3599 after talker ends frame1982:
full moving windows29.9/31.9/30.9 FPS, partial movement30.6, actual
59.749Hz, audio21 underruns/0 drops, peak468,398,080 B/failcnt0, max65.54ms,
p95 43.16ms; clean audit. One moving window misses strict >30. Props uncapped,
additive prewarm ready; image moved zero-copy from041342, and guard042654
removed only image-free041342. Local frame2550 prop-U16 screen is running;
if pixel identity/marker/batch gates pass, one no-build physical ON against
saved OFF042159 is authorized. This is a new workload,
not a repeat of the earlier stationary sample.

**Batalia new moving-camera workload:** Prior audio-on 035542 covered an
automatic arrival conversation and stationary gameplay, not a moving camera.
Native scout041935 used current-like audio/minimal/preset settings, camera
pan2400–3599 after talker control returned at frame1982, and capture frame2550.
Audit passed, no death/reset and root reviewed a coherent starting-platform
view. One new 60s physical camera-only run is authorized on game3c0eb/runtime
f4fd using 035542 as request baseline, with the scripted pan and three-tick
budget; image source041342 moves zero-copy. This is new workload coverage,
not a recheck of game data or a claim about the whole planet.

**Bundled preset: Umbris physical result:** Game3c0eb/runtime f4fd,
041342 automatically selected cap120, terrain and prop U16 plus additive/
fade prewarming on the saved 60s movement route. All post-start windows were
above30: 53.9/41.6/45.4/43.8/40.4/35.4/31.8/30.5/31.3/32.9/33.5/34.0;
movement windows approximately30.5/31.3/32.9. Actual59.702Hz, audio23
underruns/0 drops/32,551 recovery-adapted frames, peak421,814,272 B/failcnt0,
max86.63ms/p95 37.07ms. Terrain96,205→25,257 verts/49,830 indices, 0
fallback; prop49 meshes/49 draws. Image moved zero-copy from040106; exact
guard 041754 removed only image-free 040106. Current image remains in 041342.
This is one sampled route. Batalia camera-only local scout is now starting;
its previous audio-on physical sample was stationary after the opening scene.

**Workflow-only review 2026-11-08 04:16 UTC:** Batching the already-identified
Umbris prop trial into the pending game bundle avoided a separate ~84.6MB SD2
reconstruction and ARM build; keep such pauses bounded to a concrete candidate.
Prepare native ON/OFF capture commands together; ON result→OFF render was
28.828s including necessary audit/preparation, recoverable share unknown.
ARM result→retention was 19.304s; publication→benchmark request 37.231s;
physical ON→OFF request 37.988s including cleanup. The 309.558s ARM compile
and ~149–151s SSH wall per 60s physical run were machine/lifecycle work.
Runtime reuse and the single 13,840B transfer still entailed one 84,585,994B
SD2 game reconstruction. Next review 04:46 UTC.

**Bundled game published; automatic Umbris test:** Focused terrain and prop
policy/audit tests passed. ARM 040658 built; exact guard 041232 removed only
old game fc0fbf. Game release 3c0eb295ee03b3b1e2dea243e3313356f201d89b3c07d3eddfebd180a808ec15
was delta-published from04d092 with 13,840 B transfer /84,585,994 B SD2
reconstruction. Runtime f4fd is unchanged. Umbris automatic-preset run
041342 is active using saved 040106's 60s/audio/gentle/movement route, with
the qualified terrain/prop U16 and prewarm options unset to exercise auto.
Image040106 is the zero-copy source; test and predecessor cleanup pending.

**Umbris prop U16 physical result:** 040106 on unchanged game04d092/runtime
f4fd added only prop U16 to terrain-U16 ON034916. All post-start windows
51.8/42.1/43.0/43.4/40.5/34.5/31.2/31.3/31.8/33.0/33.7/33.7 FPS exceeded
30 versus the prior 29.8 minimum. Actual 59.697Hz, audio22 underruns/0 drops,
peak433,917,952 B/failcnt0, max72.04ms/p95 36.55ms. Markers confirmed prop
U16 plus terrain compaction; native frame was pixel-identical. One sampled
pair favors it; peak variation and the older OFF hitch prevent broad claims.
Image moved zero-copy 035230→040106; guard040541 removed only image-free
035230. Root included level7 prop U16 in the same pending game preset bundle,
with explicit OFF retained, avoiding a separate ~85MB reconstruction.

**Umbris prop U16 local gate:** ON frame2250 035913 passed audit with fixed
prop U16 active, unchanged 49 meshes / 203,976 vertices / 49 draws, terrain
U16 still active and zero LOD0 fallback. It was pixel-identical to saved
terrain-U16 ON / prop-U16 OFF 034546. One same-game/runtime, same-route
physical ON against existing OFF 034916 is now starting; no build or game
write, and no claim of device gain yet.

**Umbris prop U16 screen:** Existing ordinary log for 034916 records 49 fixed
prop batches, no merged pairs and a largest 33,487-vertex batch; the global
explicit U16 path is likely eligible and preserves geometry/draw order. A
no-build native frame2250 ON against saved terrain-U16 ON / prop-U16 OFF
034546 is authorized, then one physical ON against same-game/runtime OFF
034916 only if marker/audit/pixel/batch gates pass. User's SD2 wear constraint
favors screening before the already-planned game publication. The level4/7/
11 terrain policy and handheld marker focused tests each passed 1/1. Level7
prop U16 now joins that bundle; its two focused policy/marker checks, one ARM
build, guarded oldest-game retention, one game delta and one Umbris automatic
preset screen are authorized. Current runtime f4fd and image040106 are reused.

**Terrain U16 preset bundle in progress:** Root extended automatic LOD1 U16
to levels4/7/11, based on matched audio-on physical screens and pixel-identical
local captures, while preserving explicit off, all-LOD1 and overflow fallback.
Extracted/tested policy logic preserves older LOD0 scope for9/15/16. Focused
Rust + handheld policy tests, one ARM build, exact guarded old-game retention,
one delta publication and a single automatic-preset Eudora device run are
authorized as a chain. Runtime f4fd is reused; no data checks/full suite or
additional runtime build. Umbris's 29.8 window and +46.7MB peak versus OFF
remain unresolved; its OFF hitch limits attribution.

**Umbris terrain U16 physical pair:** Same game04d092/runtime f4fd and
60s saved 093932 route/settings: ON034916 approximate movement windows
31.7/32.3/32.5 FPS versus OFF035230 29.0/29.0/30.6. ON also had an earlier
29.8 window, so strict >30 throughout was not met. Actual rates both
59.68Hz, audio22/25 underruns, 0 drops; OFF had 563,601 recovery-adapted
frames, ON 0. Max interval67.32/868.56ms, p95 37.03/43.62ms; the OFF hitch
limits causal interpretation. Peak473,608,192/426,868,736 B (ON higher by
46,739,456 B), both failcnt0 under 600MiB; memory benefit is not established.
Audits passed, native images matched exactly, ON compacted 96,205→25,257
vertices/49,830 indices with 0 fallback. Zero-copy image now in 035230;
guard035539 removed only image-free ON034916. Given directionally better
moving FPS and exact geometry, root included level7 with the qualified level4
and11 automatic terrain-U16 bundle, retaining explicit off and fallback;
keep the sub-30 window and memory variation visible in future decisions.

**Umbris terrain U16 physical ON:** 034916 on game04d092/runtime f4fd,
saved movement settings and 60s duration, produced post-start windows
53.1/40.1/44.9/43.8/40.9/35.2/29.8/31.7/32.3/32.5/33.7/33.8; actual
59.678Hz, audio22 underruns/0 drops, peak473,608,192 B/failcnt0, max67.32ms.
Compaction 96,205→25,257 vertices /49,830 indices, 0 fallback. One window
was below strict >30; same-build OFF is pending before drawing conclusions.
Image moved zero-copy from Eudora OFF 034200.

**Umbris terrain U16 local qualification:** Explicit 2250-frame traversal
ON 034546/OFF 034725 differed only in the terrain U16 option; both passed
audit and were pixel-identical. ON compacted 96,205→25,257 vertices / 49,830
indices, 0 LOD0 fallbacks. The current-game/runtime audio-on 60s ON/OFF pair
is active, preserving saved 093932's cap120, gradual recovery, prewarms and
2100–3000 movement; the shorter duration retains that complete route. ON
034916 uses zero-copy image from Eudora OFF 034200. No new builds/data checks.

**Workflow-only review 2026-11-08 03:46 UTC:** Update shared forwarding-test
fixtures when introducing a new required runtime qualification; the stale
fixture cost 31.215s from failure to corrected retry. For legacy native runs
without an input receipt, reconstruct inputs once, then derive subsequent
legs from the newly saved receipt and named overrides. Pokitaru/Eudora ON
result→OFF request took 45.747/43.304s including cleanup; cleanup→request
was 14.705/13.589s. Runtime build took 4.240s and targeted harnesses ~0.34s.
No broad new checks or speculative build-profile changes are warranted.
Next workflow review 04:16 UTC.

**Eudora terrain U16 physical pair:** Same game 04d092/runtime f4fd and
saved 102304 audio/pan settings with explicit LOD1 in both: ON 033909 windows
32.8/33.3/31.9/34.2/36.9/38.8 FPS versus OFF 034200 30.4/30.6/29.5/
32.3/35.0/36.5. Actual 59.995/59.900Hz; audio 16/17 underruns and 0 drops.
Max frame 59.90/106.70ms, p95 37.46/39.06ms; peak 483,696,640/
469,774,336 B, both failcnt0. Both audits passed. ON compacted
77,696→18,737 vertices / 45,204
indices, 0 fallback; native frames pixel-identical. This single sampled
route is a material improvement; add level4 to automatic terrain U16 when
bundling level11's already-qualified change. Image moved zero-copy ON→OFF;
guard 034430 removed only image-free ON 033909. Umbris07 local screen follows.

**Eudora terrain U16 physical ON:** 033909 on game 04d092/runtime f4fd,
saved 102304 settings with explicit LOD1 and terrain U16, produced
32.8/33.3/31.9/34.2/36.9/38.8 FPS, actual 59.995Hz, audio 16 underruns/
0 drops, peak483,696,640 B/failcnt0, max59.90ms. LOD1 terrain 77,696→18,737 vertices/45,204 indices,
0 fallback. Image moved zero-copy from Pokitaru OFF 033404. Same-game OFF
is underway; ON alone does not establish the change's effect.

**Eudora terrain U16 local qualification:** Same candidate frame900 ON 033654
/ OFF 033748 passed audits and were pixel-identical. ON compacted
77,696→18,737 terrain vertices / 45,204 indices with zero LOD0 fallback.
One matched audio-on physical ON/OFF pair is authorized on existing game
04d092/runtime f4fd, using saved 102304 cap120/pan settings and explicitly
setting LOD1 in both legs. No build or data check; runtime image moves
zero-copy from Pokitaru OFF 033404, with exact image-free predecessor cleanup.

**Pokitaru terrain U16 physical pair:** Same game 04d092/runtime f4fd and
saved 191818's cap120/audio/pan settings: ON 033117 windows 33.6/35.4/35.7/
36.1/36.9/36.0 FPS versus OFF 033404 30.0/31.1/32.0/31.6/34.1/33.5;
actual 59.615/59.548Hz, audio 21/24 underruns and 0 drops. Peak
466,051,072/485,367,808 B (ON lower by 19,316,736 B), failcnt0; maximum
252.68/231.16ms and p95 36.18/46.76ms. Both audits/lifecycles passed.
ON's LOD1 terrain 96,999→23,474 vertices / 51,564 indices, 0 fallback;
native matched frame was pixel-identical. This is a useful single-route
FPS/memory win, with a recurring early long frame in both runs. ON image
moved zero-copy to OFF; guard 033635 removed only image-free ON 033117.
Add level11 to automatic terrain-U16 only when bundling the next game update;
do not reconstruct ~85MB solely for a scope change. Eudora04 is now being
screened locally for the same exact, lossless mechanism.

**Pokitaru terrain U16 physical ON:** 033117 on game 04d092/runtime f4fd,
saved 191818 settings plus terrain U16, produced windows 33.6/35.4/35.7/
36.1/36.9/36.0 FPS, actual 59.615Hz, audio 21 underruns/0 drops, peak
466,051,072 B/failcnt0, p95 36.18ms but one 252.68ms maximum frame.
LOD1 U16 compacted 96,999→23,474 vertices/51,564 indices, 0 fallback;
normal audit passed. OFF on the same game/runtime is pending; ON alone does
not establish attribution or eliminate the hitch. Image moved zero-copy from
032610; exact predecessor cleanup and OFF are proceeding.

**Pokitaru terrain U16 local qualification:** Same candidate, audio-configured
frame900 ON 032901 / OFF 032953 both passed audit and were pixel-identical.
ON compacted 96,999→23,474 terrain vertices, with 51,564 indices and zero
LOD0 fallback; the selected geometry is unchanged. A single matched audio-on
device ON/OFF pair is authorized on current game 04d092/runtime f4fd, using
saved 191818's cap120/pan/other settings, without any build or game-data check.
Use zero-copy image from 032610 and exact image-free predecessor cleanup.

**Gaspar cap160 rejected on device:** 032610 measured 28.5/29.7/31.3/32.8
FPS during the first pan bins, versus preset 031058's 30.1/31.7/31.3/31.2;
actual 59.975Hz, audio 17 underruns/0 drops, peak 479,109,120 B/failcnt0,
max71.24ms. The game was unchanged and runtime variants had the same
quarter-error simplifier; numeric mode used explicit LOD1, terrain/prop U16
and relevant keys instead of the baseline's matching preset choices.
The physical result is mixed/worse despite -15.65% local selected indices;
do not promote or sweep the cap. Runtime image moved zero-copy 031413→032610;
guard 032841 removed only the now-image-free 031413. The cap160 runtime
option remains experimental; avoid a write solely to remove it.

**Gaspar cap160 physical trial:** Focused client/benchmark filters passed;
the device-forwarding fixture was updated to represent the qualified runtime
required by the prior preset change, and that filter then passed. Runtime
032440 built with quarter-error; exact guard 032501 removed only ac9f and
deployment published f4fd3363 (10,636 B transferred / 470,456 B
reconstructed). No game write. One same-route audio-on Gaspar physical trial
032610 is active with cap160 and explicit LOD1, terrain/prop U16, relevant
keys, simplification and other baseline-equivalent settings; image 031413 is
the zero-copy source. Results are pending.

**Gaspar cap160 local qualification:** Same-candidate timed 032010 averaged
55,880 selected indices against saved uncapped 185225's 66,244.5 (-15.65%)
across six pan summaries; audit passed and actual rate 59.990Hz. Root reviewed
cap160 frame900 031848 and opposite frame975 032143 against uncapped 185339/
185433: wall, dome and nearby route remain coherent. Added an explicit runtime
cap160 option for one physical test, preserving LOD1, terrain/prop U16,
relevant keys, quarter-error simplification, fresh OFF, audio and tick budget;
this is a reduced-detail tradeoff and not yet a device FPS result. No game
reconstruction needed.

**Gaspar cap160 local screen:** Current preset 031058's moving windows are
30.1–31.7 FPS, so margin is narrow. Earlier cap120 removed central wall/dome
and cap200 was neutral; no cap160 result was found. No-build capture 031848
at frame900 retained the wall, dome and nearby walkway compared with uncapped
185339; 160-cap, LOD1 terrain U16 and quarter-error simplifier markers were
present. One same-candidate 15s timing screen is running against saved
uncapped 185225, requiring >=10% fewer pan-aligned selected indices, then
conditional opposite-pan frame975. This is exploratory, not an FPS claim.

**Workflow-only review 2026-11-08 03:16 UTC:** Prepare runtime packaging
while ARM compilation and independent host review proceed; the final focused
harness ended 88.052s before packaging started, including review/setup, with
unknown recoverable share. Advance the prepared next physical run after its
existing audit and custody gates: Rilgar result→Gaspar request took 129.390s
including cleanup, of which cleanup completion→request was 27.475s. The ARM
compile itself took 312.917s; two targeted Python harnesses took 0.403/0.351s.
Selected Rust tests ran without a full suite despite fallback compilation of
workspace test binaries. No evidence supports changing profiles or adding
checks. Next review 03:46 UTC.

**Bundled preset: Hoven physical result:** 031413 on game 04d092/runtime
07795 with auto preset and formerly explicit cap/terrain/prop/fresh/cache
inputs unset passed audit. All post-start windows were 31.1–35.4 FPS;
actual 59.975Hz, audio 20 underruns/0 drops, peak 496,902,144 B/failcnt0,
max55.81ms. Auto cap200, fresh=true, prop U16 and LOD1 terrain U16 activated
(151,130→37,854 vertices, 86,094 indices, 0 fallback). This is one sampled
route. Image moved zero-copy from Gaspar 031058; guarded receipt 031732
removed only that image-free predecessor. Current image remains in 031413.

**Bundled preset: Gaspar physical result:** 031058 on game 04d092/runtime
07795 with auto preset and formerly explicit terrain/prop/fresh/simplifier
settings unset passed audit. Pan bins 30.1/31.7/31.3/31.2 FPS, actual
60.023Hz, audio 16 underruns/0 drops, peak 483,053,568 B/failcnt0, max
49.32ms. LOD1 terrain U16, prop U16, fresh=false and qualified simplifier
activated. This is a narrow single-route pass. Image moved zero-copy from
030627; guard 031344 removed only image-free 030627. A targeted Hoven preset
run is authorized to exercise the distinct fresh=true/200-cap policy path.

**Bundled preset: Rilgar physical result:** Game 04d092d6/runtime 07795c2c,
run 030627, auto planet preset with formerly explicit cap/LOD/U16/prewarm/
grid/cache inputs unset, yielded pan 31.7/30.5/31.7/31.5 FPS, 59.999Hz,
audio 19 underruns/0 drops, peak 502,370,304 B/failcnt0, max57.78ms.
Audit passed; cap100, LOD1 terrain and prop U16, fresh=false and exact fade/
additive readiness activated. Image moved zero-copy 024206→030627; guarded
receipt 031029 removed only image-free 024206. Gaspar auto-preset run follows.
Earlier guard 030459 removed exactly old game c4c96 and runtime 2cda; deploys
published game 04d092d6 (11,995,539 B wire / 84,585,994 B reconstruction)
and runtime 07795c2c (10,614 B / 470,313 B). Preset remains benchmark-only;
no normal interactive-launch or all-route claim.

**Cross-level preset integration in progress:** Previously passing scenes use
different explicit launch overrides, so no single existing preset reproduces
them across transitions. Root is bundling opt-in per-level cap, fixed LOD1,
terrain/prop U16, fresh allocation, fade-prewarm, guarded-hold and Veldin
parallel-pose choices from those receipts. Simplification remains scoped to
9/15/16 and is auto-selected only for the recorded quarter-error runtime
variant; explicit off wins. This changes game and runtime code and is not yet
deployed or a claim of transition/whole-game performance. Focused Rust policy
and handheld forwarding batches passed 8/8 each. ARM game build 025722 passed;
post-review runtime-variant and preset-auto forwarding tests passed 2/2 in
030301. Runtime build, one guarded release replacement and audio-on Rilgar/
Gaspar preset tests are authorized as a single chain. The normal
interactive launch still needs preset/audio/save integration; current work
only exercises the isolated benchmark path. No broad verification/data checks.

**Workflow-only review 2026-11-08 02:46 UTC:** Select the inactive release
ID first, then resolve a receipt whose own `release_id` matches it; pass that
independently selected ID to the new receipt argument. The mistaken cleanup
to restored deployment took 95.131s and wrote 468,904 B; avoidable time
beyond the restore is unknown. Prepare the next benchmark command before
runtime publication completes: corrected publication to physical request
took 84.691s including setup, recoverable share unknown. Keep focused tests
(0.392s forwarding, 0.192s retention) and runtime packaging (4.198s).
Next workflow review 03:16 UTC.

**Gaspar starting-pan retest:** On current game 4e2bc6/runtime ac9f5865,
024206 replayed 185631's 192p/audio/quarter-error1/LOD1/U16 settings and
camera pan unchanged. Moving bins 30.2/30.6/30.5/32.0 FPS, actual 59.992Hz,
audio 18 underruns/0 drops, peak 482,107,392 B, failcnt0, max51.23ms, no
death/reset and clean audit. Old game 481911/runtime c895 185631 yielded
29.9/30.7/31.8/32.1, so this is directional across builds and one route;
the 30.2 margin is narrow. U16 and simplifier markers activated. Runtime
image moved zero-copy 023557→024206; guard 024523 removed only image-free
023557, leaving launcher idle.

**Rilgar 100-unit physical result:** 023557 on unchanged game 4e2bc6 and
runtime ac9f5865 measured 31.6/30.8/31.9/31.5 FPS across the four sustained
pan bins, versus prior 120-unit 013549's 29.8/29.2/30.8/30.0. Actual rate
59.996Hz / 2701 ticks, audio enabled with 21 cumulative underruns and zero
PCM drops; 521,957,376 B peak under 600MiB, failcnt0, max51.76ms. Cap100,
terrain/prop U16 and fade-prewarm markers activated; audit clean, no >100ms
hitch or death/reset. These are single sampled routes, not whole-level
evidence; 100-unit quality removes some distant connecting detail. Runtime
delta sent 10,358 B and reconstructed 469,047 B; game was not copied. Image
moved zero-copy from 021832 to 023557; exact guarded receipt 024023 removed
only the now-image-free 021832. Next investigate Gaspar's known 29.9 window.

**Runtime retention error and restoration:** A cleanup mistakenly selected
013517's receipt for its `delta.base_release_id` f0c856, but the receipt's
own `release_id` was current 2cda20c1, so cleanup removed that release.
Game/data/saves were untouched. Runtime 2cda20c1 was restored from local
candidate 013327 with f0c856 as delta base in deploy 023343. The correct
f0c856 target came from receipt 005041's own release_id; it was removed under
guard and the new 100-unit runtime deployed. Retention helper now requires
the intended full release ID beside each receipt, preventing this ambiguity
without a separate device check; focused harness 024056 passed 1/1.

**Rilgar 100-unit local pair:** Same frozen candidate ON 022520 / 120-unit
OFF 022628 both passed audit with actual 59.995/60.018Hz. Ten matched
pan-aligned summaries averaged 61,686 vs 84,793 selected indices (-27.25%).
Native audio was configured but cumulative host audio-frame drops preclude a
device-audio claim. Root added an explicit experimental 100-unit runtime
option, with no game-binary change, in preparation for one audio-on physical
test; focused forwarding/conflict tests and a small runtime deployment are
needed. Keep the standard runtime backup and remove only the superseded
nonstandard backup under the integrated SD2 retention guard.

**Rilgar 100-unit distance local screen:** Compared with the established
120-unit cap, 100-unit no-build captures 022152 (frame1200) and 022314
(frame1275) preserve the nearby dock, character and main buildings; some
distant connecting detail disappears, within the user's stated tradeoff.
Both audits and the level5/100-unit markers passed. One same-candidate paced
local ON/OFF pair is queued to measure existing pan-aligned selected-index
counts before considering any runtime or physical test; captures alone do
not establish performance or whole-level visual quality.

**Rilgar 160p physical result:** 021832 reproduced 013549's route and
settings at 160p on the same game/runtime: sustained pan bins were
29.5/29.0/29.7/29.8 FPS versus 192p's 29.8/29.2/30.8/30.0. Actual game
rate 59.996Hz; audio enabled, 21 underruns/0 drops, peak 526,659,584 B under
600MiB, failcnt0, max45.62ms. Audit passed, expected U16 compaction and fade
prewarm activated. Despite an acceptable local visual screen, this setting
did not meet the target or improve on 192p; retain 192p. Runtime image moved
zero-copy from 014024 to 021832. Guarded receipt 022136 removed only
image-free 014024; launcher restored and no owned loops/processes remain.

**Workflow-only review 2026-11-08 02:16 UTC:** When revising a variant
to fix a known visual defect, capture its known failing frame before running
timed ON/OFF screens; this would have avoided 95.371s of rendering for the
rejected conservative simplifier. Prepare OFF while ON runs, then launch it
as soon as the existing audit, activation and actual-Hz gates pass. Keep the
focused replay-helper tests; their cost was only 0.211–0.241s. Next workflow
review is 02:46 UTC.

**Rilgar 160p visual screen:** Local 021511 passed audit at 160p. Root
compared frame1200 with 192p 012602: the route, character and nearby
structures remain readable with modest additional softness. One physical
160p test against the existing 013549 baseline is in progress; the visual
screen is not a performance result.

**Rilgar 160p hypothesis:** No saved Rilgar 160p run was found; Pokitaru,
Kalebo, Nebula and Gaspar 160p screens were neutral, so expected benefit is
uncertain. One no-build 213×160 visual screen is authorized before any
physical test; user accepts reduced detail if the route remains readable.
Root added `native_replay --height` to override one saved render height without
reconstructing unrelated inputs; a focused replay helper test is queued.
Current clean 192p baseline remains 013549, 29.8/29.2/30.8/30.0 pan.

**Rilgar simplifier rejected on quality:** Full quarter/error1 native ON
saved 46.05% of selected indices but truncated a nearby railing post at
frame1275 (ON 020044 vs OFF 020159). One level5-only small/thin subgroup
preservation trial still saved 39.81% (ON 020602 / OFF 020830) but the same
near post was still missing in ON frame020945 vs OFF 020159. Root rejected
both under the user’s playable/not-too-ugly requirement and removed the
unshipped level5 scope and heuristic. No device/ARM publication. Avoid
threshold sweeps or repeating this without distinct evidence.

**Rilgar conservative simplifier numeric gate:** Fresh ON 020602 / same-
candidate OFF 020830 passed audit and 59.983/59.988 actual Hz. For 13 pan
summaries ON averaged 51,650 selected indices vs 85,814 OFF (-39.81%),
exceeding 15% gate despite small/thin subgroup bypass. ON frame1275 capture
is underway; compare the previously damaged near railing to OFF 020159 before
any further work. No ARM/device/data check/profiling.

**Rilgar simplifier quality refinement:** Full quarter/error1 simplification
saved 46.05% selected indices locally but truncated a near railing post in
matched frame1275 ON 020044 vs OFF 020159, so rejected as-is. Root added one
level5-only conservative subgroup bypass: preserve original geometry when its
world AABB longest extent <=4 units or second-largest <=1 unit. This heuristic
may miss a post merged into a larger subgroup; it is not a proximity proof.
One fresh native ON/OFF paced pair is authorized, >=15% selected reduction
gate; only if it passes, inspect ON frame1275 against 020159 first. Other
levels' simplifier behavior remains unchanged. No device/ARM/data checks.

**Rilgar prop-simplifier numeric gate:** Fresh native ON 015527 and same-
candidate OFF 015756, same paced/audio/cap120/U16/fade route, passed audits
at 60.002/59.995 actual Hz. Thirteen pan-aligned visible-index summaries
averaged 45,935 ON vs 85,136 OFF (-46.05%), exceeding fixed 15% gate. Native
FPS ~39.25 is pacing, not handheld evidence. ON frame1200 015920 passed audit;
root found route/major structures coherent with visible distant simplification.
Opposite-pan ON frame1275 020044 is underway; topology/UV can change despite
displacement safeguards. No device build, data check or profiling yet.

**Rilgar prop simplification local screen:** With guarded hold rejected and
compact terrain+props/fade still ~29.2–29.8 FPS, root extended only the
existing opt-in quarter-target/error1.0 prop simplifier's Rust/native local
eligibility to level5. One 30s paced fresh-candidate ON screen is authorized
using `native_replay.py` baseline 014945 `--build` plus only named simplifier
and existing library overrides; OFF starts on the same frozen candidate only
if ON audit/activation/actual 57–63 Hz pass. Require >=15% fewer pan-aligned
visible indices before any conditional frame1200 visual. Per-group safeguards
do not guarantee intact topology/UV; reject visible missing structures. No
device/game publication, data checks or new profiling yet.

**Rilgar guarded hold rejected locally:** Same-candidate paced ON 014646 /
OFF 014945 both passed audit and actual game-speed gate. During pan ON reused
~29–30/60 tie decisions versus OFF 0/60, but selected-index mean was 116,031
ON vs 84,108 OFF (+37.9%), far above the 15% inflation gate. No capture or
device run. Root removed the unshipped level5 scope edit. Don't repeat without
distinct evidence. NativeReplay focused harness is queued for the new --build
workflow helper. No data checks/profiling.

**Replay workflow fix queued:** Root extended `tools/handheld/src/native_replay.py`
with `--build`, mutually exclusive with `--candidate`. It reconstructs the
saved request/explicit native-option receipt, removes any old candidate and
starts a fresh build with only named overrides, avoiding manually reconstructed
environments like invalid 012140. The existing `--candidate` path is unchanged.
Focused NativeReplay harness is queued after the current GPU work; no device
or data checks.

**Workflow-only review 2026-11-08 01:46 UTC:** Construct fresh-build inputs
directly from saved native-input-options, then apply only named differences;
012140 accidentally added nine unrelated overrides, costing a corrected
42.726s render and 135.677s result-to-correction request including diagnosis.
The frozen candidate avoided another 82.328s compile. Prepare authorized next
physical legs ahead: combined result→fresh request was 134.485s including
interpretation and cleanup; publication→first benchmark was 30.637s. Keep
the new actual-Hz gate before starting OFF. Focused harness 0.524s, runtime
packaging 4.588s and ARM compile 309.137s were useful work. Next review02:16.

**Rilgar guarded hold local screen:** Root extended the existing explicit-only
one-frame guarded fixed-prop hold scope to level5 without changing motion,
mask, refresh or finite-input guards. One 60Hz-simulated native ON/OFF pair
with compact terrain/prop U16, fresh OFF, audio, prewarm, cap120 and saved
route/pan is authorized; ON must individually pass audit/hold activation and
actual 57–63 Hz before OFF starts (native_pair's ordinary marker gate alone
does not check actual Hz). Require sustained-moving >=20/60 tie reuse and
<=15% selected-index inflation; conditional visual view only after numeric
gate. This is an exploratory candidate, not a demonstrated gain; no device
build/data checks/profiling yet.

**Rilgar compact-terrain + fresh result:** 014024 changed only fresh indices
ON from 013549 on the same game/runtime. Post-start bins
35.5/32.6/30.7/28.7/30.0/30.2/33.2/34.5/34.1 FPS, actual 60.010 Hz/
2,702 ticks; at least one sustained moving window fell to 28.7, versus
013549's 29.8/29.2/30.8/30.0 pan. Mixed/worse; do not promote fresh here.
Audio 21 underruns/0 drops, max49.47ms, p95 35.95ms, peak517,468,160 B /
failcnt0; U16 terrain/props and four fade readiness markers confirmed, audit
passed. Image moved zero-copy from013549; guard 014310 removed only that
image-free predecessor. Current image is
`/mnt/sdcard/rerac/lab/runs/20261108T014024Z-device-game-7d2509cb66da/runtime.squashfs`.

**Rilgar compact-terrain + fresh test:** One no-build physical run 014024 is
live, changing only fresh indices ON from 013549. This is a distinct workload
from old fresh 010823 because current terrain/props use compact U16 indices.
All audio, prewarm, LOD1/cap/grid/relevant/pan and 600MiB settings are retained;
image source 013549 moves zero-copy. No data checks/profiling.

**Rilgar compaction + fade physical result:** 013549 on game 4e2bc6/runtime
2cda20, old 011617 workload with terrain U16 newly ON and explicit fade
prewarm now active, passed audit. Pan-aligned bins 29.8/29.2/30.8/30.0 FPS,
actual 59.973 Hz/2,700 ticks, audio 19 underruns/0 drops/no errors, max
69.66 ms (no frame >100ms), p95 35.81 ms, peak501,833,728 B/failcnt0.
Terrain compacted 101,955→23,319 vertices/55,722 indices, 0 LOD0 fallbacks;
all 4 AREF8 variants + additive reached exact-main-view readiness. Old
different-build011617 had ~999ms hitch and 31.3/23.5/27.5/28.3; comparison
is directional with two changes and does not isolate cause. Hitch absent in
this sample, but two pan windows still <30. Image moved zero-copy from011617;
guard 013920 removed only that image-free predecessor. Current image is
`/mnt/sdcard/rerac/lab/runs/20261108T013549Z-device-game-28a19503b61f/runtime.squashfs`.
Game deploy013450 transferred4,439,700 B
and reconstructed84,587,514 B; runtime deploy013517 transferred10,343 B and
reconstructed468,904 B. No data checks/new profiling.

**Rilgar compaction + fade bundle deployed:** ARM 012738 and runtime 013327
passed. Guard 013421 removed only oldest game 540f and redundant runtime 226c.
Game deploy 013450 and runtime 013517 passed; new game release 4e2bc6a0… and
runtime 2cda20c1…. One Rilgar physical run 013549 is active using saved
011617 settings, explicit terrain U16 ON and newly active explicit fade
prewarm. Old 011617 is directional across build and two changes; no duplicate
baseline or data check. Transfer/reconstruction details pending agent.

**Rilgar conditional build/deployment:** Corrected no-build local replay
012602 passed with 011331 inputs plus only terrain U16=1: audit clean,
101,955→23,319 vertices/55,722 indices, zero LOD0 fallbacks, pixel-identical;
all four queued AREF8 variants reached exact-main-view readiness before
capture. One uncompressed ARM build + small runtime build is authorized; exact retirement
targets are old game 540f/deploy211540 and old runtime 226c/deploy002439,
preserving current game fc0/backup c4 and current runtime f0c/standard ca.
Delta deploy from 004244/fc0 and 004851/f0c, then one Rilgar combined
terrain-U16 + newly active explicit fade-prewarm physical run from image
011617. Old 011617 is directional across builds and the two changes, not a
matched causal comparison; no duplicate baseline, data checks or profiling.

**Rilgar compaction/prewarm local screen:** Focused harness 012018 passed
16/16. Fresh native candidate 012140 compacted 101,955→23,319 vertices /
55,722 indices, zero LOD0 fallback; frame1200 matched 011331 exactly. Four
AREF8 fade variants reached exact-main-view readiness before capture. However
the strict matched-input gate FAILED because the invocation added unrelated
native overrides. One corrected no-build native_replay capture from 011331
with only terrain U16=1 on candidate 012140 is authorized. No data checks or
device/ARM publication; preserve the initial failure in the record.

**Workflow-only review 2026-11-08 01:16 UTC:** Dispatched at 01:22:23,
6m23s late. Check fixed `next_review_due` at ordinary tool/progress boundaries
and immediately dispatch with partial receipts when due; do not wait for an
experiment. Advance on fixed 30-minute UTC intervals, next 01:46 UTC.
Prepare common commands ahead and launch preauthorized next legs after their
existing custody/audit gates, before nonessential narrative. Aridia result→
Kerwan request was 133.601s, Rilgar baseline→fresh 199.482s, fresh result→
prepared native ON 160.439s, each including useful interpretation/cleanup;
recoverable shares unknown. Four physical SSH walls totaled 548.503s; ARM
compile 309.921s and native image pair 85.553s were machine/lifecycle work.

**Rilgar bundled local gate:** After prop-U16 011617 remained 23.5/27.5/28.3
with a 998.64ms hitch, root generalized the internal explicit LOD1 terrain-U16
option to every valid level, retaining current scoped automatic preset,
all-LOD1 requirement and untouched-U32 overflow fallback. Root also added
Rilgar5 to static AREF8 fade-prewarm eligibility; Rilgar's old explicit fade
request had no proxies, while planet auto-prewarm scope remains unchanged.
Focused host compatibility tests and a fresh native frame1200 gate are
authorized: actual terrain compaction, zero fallback, pixel identity to
011331, and nonempty exact-main-view fade variants ready before screenshot.
This tests a hitch hypothesis, not a diagnosis. No device build/data checks.

**Rilgar prop U16 physical result:** 011617 enabled prop U16, disabled fresh,
and otherwise matched 010238. Pan windows 31.3/23.5/27.5/28.3 FPS versus
OFF 31.8/23.3/27.1/27.9; actual 58.732 Hz/2,644 ticks, audio19 underruns/
0 drops, max998.64 ms, p95 41.87 ms, peak521,383,936 B/failcnt0. Marker,
42 draws, audit and custody passed; tiny mixed gain does not meet >30 and the
hitch persists. Image moved zero-copy 010823→011617; cleanup underway.

Root prepared two distinct game changes for a possible single bundle:
explicit fixed-LOD1 terrain-U16 eligibility at any level with existing all-
LOD1/checked-U16/U32-fallback guards and unchanged preset scope; and level5
eligibility for already-requested AREF8 fade prewarm. Existing Rilgar logs
show explicit fade requested but no proxies queued, so the latter is a bounded
hitch hypothesis, not a proven cause. Per-scene compaction/visual and exact
prewarm-readiness gates are required before any device build. No data checks
or added profiling.

**Rilgar prop U16 local gate:** Matched native frames ON 011331 / OFF 011416
on frozen candidate 003800 passed both audits, both retained 42 prop draws,
ON marker fired, no overflow and pixel-identical images. A single no-build
physical comparison is authorized from current image 010823 with fresh OFF
and prop U16 ON, matching original 010238 apart from the prop switch; audio,
cap120, LOD1/grid/relevant/prewarm/route remain. Global explicit runtime f0c
already supports it. No data check/new profiling.

**Rilgar fresh-index physical result:** Matched ON 010823 changed only fresh
indices from OFF 010238. Pan 32.6/23.7/26.8/26.9 FPS versus OFF
31.8/23.3/27.1/27.9; actual 58.755 Hz/2,645 ticks, max 984.16 ms, p95
43.99 ms, audio21 underruns/0 drops, peak527,601,664 B/failcnt0. Marker and
audit passed, no death/reset. This is mixed/worse and still has one ~1s hitch;
do not treat fresh alone as progress. Image moved zero-copy 010238→010823;
exact cleanup underway. Conditional no-build prop-U16 local frame pair is
authorized, but use fresh OFF for the eventual comparison if the local gate
passes, since fresh was physically non-beneficial here.

**Rilgar sustained-pan coverage:** 010238 on current game/runtime, saved
151612 audio/async/cap120/LOD1/grid/relevant/explicit additive+fade settings,
fresh/U16/guard/parallel/recovery OFF, forward600–780 then pan900–2099.
Post-start bins 34.4/31.8/23.3/27.1/27.9/28.1/30.5/33.1/32.8 FPS;
pan-aligned bins 31.8/23.3/27.1/27.9, then held 28.1/30.5/33.1/32.8.
Top-level actual 58.788 Hz/2,647 ticks; audio19 underruns/0 drops, max
979.72 ms (one interval >100ms), peak522,162,176 B/failcnt0, no reset.
Audit passed, but sustained moving bins miss >30. Image moved zero-copy from
005558; guard 010757 removed only that image-free predecessor. Fresh-index ON
comparison underway.
No game-data checks or profiling.

**Next coverage: Rilgar5.** Prior audio-on 151612 passed its short forward
route with minimum 30.9 FPS but returned to 0/480 changed selections after the
600–780 input; sustained camera movement was untested. A distinct 45s run is
authorized on current releases, retaining the known-safe 600–780 forward
segment then adding alternating camera pan 900–2099, with cap120, audio+async,
terrain LOD1, grid uniform/relevant keys and explicit additive/fade prewarm.
Fresh/U16/guard/parallel/recovery are OFF. Current image 005558 is to move
zero-copy; no build, data check or profiling.

**Kerwan terrain U16 physical result:** 005558 on game fc0fbf/runtime f0c856
with saved 224811 audio/fresh/LOD1/uncapped pan and terrain U16 ON passed
audit. Post-start bins 36.1/32.8/32.0/32.2/32.2/36.2/37.5/37.5/37.2 FPS,
top-level actual 60.005 Hz/2,701 ticks, audio 20 underruns/0 drops/no errors,
max 57.01 ms, p95 33.82 ms, peak 511,492,096 B/failcnt0. Compaction
115,741→30,224 vertices/70,662 indices, zero LOD0 fallbacks. Earlier 224811
30.3/30.4/30.1/30.3 used a different build; this is directional, not a
matched attribution. Image moved zero-copy from 005133; guard 005913 removed
only that image-free predecessor. Current image is
`/mnt/sdcard/rerac/lab/runs/20261108T005558Z-device-game-2e8a27f15952/runtime.squashfs`.

**Aridia bundled LOD1 + terrain-U16 physical result:** 005133 on new game
fc0fbf/runtime f0c856, saved 002503 route/settings with LOD1 and terrain U16
ON, passed existing audit. Pan windows 31.2/31.2/30.9/32.4 FPS; top-level
actual 59.996 Hz/2,701 ticks. Prior 002503 had 28.0/29.3/29.2/30.5 on a
different build with two settings OFF; comparison is directional. Sampled pan
clears >30; audio 21 underruns/0 drops, max 45.11 ms, p95 36.60 ms, peak
465,727,488 B/failcnt0; compaction 79,981→20,341 vertices/43,791 indices,
zero LOD0 fallbacks, no reset/errors. Image moved zero-copy from 002503;
exact cleanup is underway.

**Aridia/Kerwan bundled release deployed:** ARM 004244 and runtime 004851
passed. Guard 004932 removed only old game c665 and old runtime 177057. Game
deploy 005013 published fc0fbf9b… from c4c96e (14,531 B transfer /
84,587,514 B reconstruction); runtime deploy 005041 published f0c856f4… from
226c9611 (10,410 B / 469,118 B). One Aridia combined LOD1+terrain-U16
measurement from saved 002503 settings is next, then Kerwan terrain-U16 if
the Aridia audit/custody are clean. Both are single new measurements; older
comparisons are directional across builds. No game-data checks.

**Workflow-only review 2026-11-08 00:46 UTC:** Reuse the complete pinned ARM
build invocation including `RERAC_HANDHELD_IMAGE_ID`, PGO and ThinLTO together;
004215's missing ID failed before compile and took 28.547s to correct. The
global explicit prop-U16 runtime avoids scope-only runtime publications on
future scene trials; retain each scene's activation and quality gates. One
82.175s native compile served both Aridia and Kerwan captures; focused harness
and runtime packaging were <0.50s and 4.141s, respectively. Runtime
publication→physical request was 22.062s. Next workflow review 01:16 UTC.

**Aridia/Kerwan bundled build live:** Local gates 003800 / 004027 both passed
actual U16 compaction and pixel identity, and harness 003610 passed 17/17.
First ARM launch 004215 failed before compiling because the command omitted
the already pinned `RERAC_HANDHELD_IMAGE_ID`; no device change. Corrected
ARM build 004244 is live with the established pinned ID; runtime build, exact
retention/deploy and distinct Aridia then Kerwan measurements remain the
preauthorized conditional chain. No game-data check or profiling.

**Aridia/Kerwan bundle authorized:** Native Aridia 003800 passed 79,981→20,341
vertices/43,791 indices, pixel-identical to reviewed LOD1 003436; native Kerwan
004027 passed 115,741→30,224/70,662, pixel-identical to reviewed LOD1 224133;
both had zero LOD0 fallbacks and clean audits. Focused harness 003610 passed
17/17. One bundled uncompressed game + runtime build is authorized, then
receipt-scoped removal only of old c665 game and 177057 runtime, delta deploy
against current c4c96e/226c, and one Aridia combined LOD1+terrain-U16 moving
run followed conditionally by one Kerwan terrain-U16 margin run. Both use
saved route/audio settings, 600MiB containment and zero-copy image; old
physical comparisons are directional across builds. No duplicate baseline,
data checks or new profiling.

**Aridia terrain-U16 local gate:** Fresh native candidate 003800 passed audit,
compacting 79,981→20,341 vertices / 43,791 logical indices, zero LOD0
fallback; frame900 was pixel-identical to reviewed ordinary LOD1 003436.
The odd logical index count exercises padded upload with unpadded draw count.
Conditional Kerwan local gate is underway on this same candidate; no game
publication or device run yet.

**Aridia/Kerwan terrain-U16 local bundle:** Aridia ordinary LOD1 + prop U16
frame 003436 passed audit with zero LOD0 fallback; root compared LOD0 001933
and found ground/route/structures coherent. Unlike LOD1 alone (-9.18% and
rejected), combined terrain U16 additionally compacts 79,981 resident vertices
to at most 43,791 referenced vertices and halves index width; the odd logical
index count uses existing padded-write/unpadded-draw handling. Root extended
the explicit compactor and host/client gate to levels 2 and 3, retaining all
fallbacks and predecessor compatibility. Focused harness, Aridia compacted
frame pixel identity against 003436, then conditional Kerwan frame against
reviewed 224133 on the same fresh native candidate are authorized. Kerwan's
70,662 LOD1 index occurrences do not prove U16 fit; require actual marker.
No ARM/device publication, data checks or profiling yet.

**Aridia cap200 rejected:** Native 30s ON 003035 / OFF 003122 kept explicit
additive/fade prewarm, fresh/relevant/prop U16 and audio; ON cap marker and
both audits passed. First six tick600-aligned visible-index means 107,278 ON
vs 107,439 OFF (-0.15%), far below the fixed 10% gate. No visual/device run;
do not repeat without distinct evidence. LOD1 plus terrain U16 remains a
different fallback (potential resident/byte reduction beyond rejected LOD1
alone), requiring local visual+compaction gates and a game reconstruction.

**Aridia cap200 local screen:** After prop U16 helped but left moving <30,
one no-build cap200 ON/OFF local pair is authorized, retaining fresh/relevant/
prop-U16 and explicitly additive/fade prewarm in both legs while disabling the
planet cap policy (OFF leaves numeric cap unset). This avoids conflating the
cap with Aridia's prewarm. Gate >=10% reduction in movement-aligned selected
indices, then conditional visual review. Existing LOD1-only -9.18% rejection
remains closed. LOD1 plus terrain-U16 compaction is a distinct, stronger
fallback needing a game build, not yet authorized or implemented for Aridia.

**Aridia prop U16 physical result:** 002503 on current game/runtime changed
only prop U16 ON versus fresh ON 000659: moving 28.0/29.3/29.2/30.5 FPS vs
27.4/27.7/27.7/29.2; top-level actual 59.872 Hz/2,695 ticks. Audit passed,
U16 marker with 59 draws, audio 22 underruns/0 drops/no errors, max 171.57 ms,
p95 38.06 ms, peak 490,778,624 B/failcnt0. Still misses strict >30. Image
moved zero-copy 000659→002503; guard 002803 removed only image-free 000659.
Current image is `/mnt/sdcard/rerac/lab/runs/20261108T002503Z-device-game-87234f28ba1c/runtime.squashfs`.
Considering a bounded prop-distance local screen before an ~84.6MB game write.

**Global explicit prop-U16 runtime published:** Runtime 002304 deployed as
226c9611… from 177057 (10,400 B transfer / 469,096 B reconstruction); guard
002408 removed only redundant 5b59, retaining 177057 and standard ca9189.
The switch remains internal/explicit and existing auto-preset scope is
unchanged. Aridia matched physical ON run 002503 is underway from 000659,
using zero-copy image custody. No game build or data checks.

**Aridia prop U16 local gate:** ON 001933 / OFF 002008 frame900 on frozen
233406 passed both audits; all 59 prop meshes/draws retained and ON marker
fired. Largest batch 58,472 vertices, so no U32 fallback was needed; frames
were pixel-identical. Focused harness 002206 passed 15/15, including all 12
predecessor-compatibility tests for the new global explicit opt-in. One
runtime-only build/deploy against 177057 is authorized, with exact retirement
of redundant 5b59 and one matched Aridia prop-U16 ON physical run from 000659.
No game rebuild/data check/new profiling.

**Explicit prop-U16 workflow improvement:** Aridia's 59 fixed prop batches all
fit (largest 2,104,992 / 36 = 58,472 vertices). The game already allows
explicit U16 at any level, checking each conversion and falling back to U32;
root removed only the redundant host/client per-level restriction for this
internal opt-in. Automatic preset scope remains unchanged. Restricted prior
clients are accepted only for absent/false requests. One local Aridia frame
pair and focused predecessor/forwarding tests are queued; a successful single
runtime publication can support future scene screens without repeated ~469KB
runtime reconstructions. No user-facing default change or game-data checks.

**Workflow-only review 2026-11-08 00:16 UTC:** Finish complete native commands
while the preceding physical run is active. Aridia cleanup→native ON was
208.223s including option finalization; recoverable share unknown. Prearrange
authorized next matched legs through existing result/custody gates; Aridia
baseline→fresh request was 52.562s versus earlier Veldin 120.005s, both
including useful interpretation/cleanup. Native pair 91.030s was machine work
and ON→OFF handoff 1.962s; the failed numeric gate correctly skipped further
work. Game delta wire 14,533B still reconstructed 84,587,514B on SD2. Next
workflow-only review 00:46 UTC.

**Aridia terrain LOD1 local rejection:** Frozen 233406, fresh ON and matched
30s pan/audio workload, ON 001313 / OFF 001401 passed audits with zero LOD0
fallback, but tick600-aligned first-six selected-index means 97,221/107,050
were only -9.18%, below the predeclared 10% gate. No visual/device test; do
not loosen the gate or repeat without distinct evidence. Native ~59.998 Hz;
hardware effect not measured. Image remains in device run 000659.

**Aridia fresh-index physical result:** Matched ON 000659 passed existing
audit; moving bins 27.4/27.7/27.7/29.2 FPS versus OFF 000355
26.2/26.2/26.4/28.6, top-level actual 59.976 Hz/2,699 ticks. It helps but
misses moving >30; audio 21 underruns/0 drops/no errors, max58.04 ms, p95
42.97 ms, peak484,798,464 B/failcnt0. Image moved zero-copy 000355→000659;
guard 000945 removed only image-free 000355. A no-build local matched LOD1
ON/OFF screen on fresh ON is authorized, with >=10% work and conditional view.

**Aridia moving-pan baseline:** Current game/runtime run 000355 passed audit
with prewarm preset/audio enabled, fresh/LOD1/U16/hold OFF. Post-start bins
31.9/26.2/26.2/26.4/28.6/34.2/34.2/34.4/34.0 FPS; pan 600–1799 intersects
the four 26.2/26.2/26.4/28.6 bins. Top-level actual 59.876 Hz/2,696 ticks.
The report's overall target flag relies on later held windows and does not
meet strict moving >30. Audio 19 underruns/0 drops/no errors, max 136.24 ms,
p95 48.58 ms, peak 486,932,480 B/failcnt0; uncapped planet preset and no
death/reset. Image moved zero-copy from 235802; guard 000640 removed only that
image-free predecessor. One matched fresh-index ON run is underway. No data
checks/profiling.

**Next coverage: Aridia2.** Earlier audio-on 052509 ran ~32.6–33.3 FPS with
an unscripted stationary camera and index summaries 0 evaluated/780 reused;
it does not establish moving performance. One new 45s audio/async sustained
camera pan 600–1799 is authorized on current game/runtime, planet preset
(uncapped level2, automatic additive/fade prewarm), fresh/LOD1/U16/hold OFF,
using current image 235802 zero-copy. No build, data checks or new profiling.

**Gemlik terrain U16 physical result:** New bundled game/runtime 235802,
saved 220304 route/settings with terrain U16 ON, passed existing audit. Pan
windows 34.7/34.3/34.4/34.5 FPS, top-level actual 59.683 Hz/2,687 ticks.
Old 220304 pan was 31.0/30.1/30.1/30.2 on a different game/runtime; the
comparison is directional, not a matched attribution. Audio 19 underruns/
0 drops/no errors; max 60.04 ms, peak 512,901,120 B/failcnt0; compaction
140,454→36,388 vertices / 81,972 indices, zero LOD0 fallbacks. Image moved
zero-copy from 235327; guard 000134 removed only that image-free predecessor.
Current image is `/mnt/sdcard/rerac/lab/runs/20261107T235802Z-device-game-88d622585399/runtime.squashfs`.
This sampled pan now clears >30 with margin.

**Gemlik bundled terrain U16 physical test queued:** One new physical run
will replay host receipt 220304's Gemlik audio/async/fresh/prop-U16/LOD1/
cap200/pan settings on bundled game 233954/runtime 234547 with terrain U16
ON; current runtime image must move zero-copy from 235327. The 220304 old
30.1–31.0 moving result used a different game/runtime, so the comparison is
directional and this is not a matched control or full validation run.

**Veldin terrain-U16 physical result:** Matched 235327 enabled only terrain
U16 on same-build baseline 234903. Pan windows rose to 32.5/32.4/32.1/34.9
FPS versus 29.8/29.7/30.2/30.1; top-level actual 60.000 Hz/2,701 ticks.
Audit passed; audio 15 underruns/0 drops, max 50.86 ms, p95 33.81 ms, peak
521,293,824 B/failcnt0, compaction 118,120→29,568 vertices / 66,768 indices,
zero LOD0 fallbacks. Image moved zero-copy from 234903; guard 235652 removed
only the image-free predecessor. Current image is
`/mnt/sdcard/rerac/lab/runs/20261107T235327Z-device-game-5d251335863d/runtime.squashfs`.
This one sampled pan clears >30 with margin, not all Veldin coverage.

**Veldin bundled-build baseline:** 234903 on game c4c96e/runtime 177057,
same saved 232802 workload with terrain U16 OFF, passed audit. Pan windows
29.8/29.7/30.2/30.1 FPS; actual 60.005 Hz/2,701 ticks, audio 16 underruns/
0 drops, max 52.36 ms, p95 35.92 ms, peak 506,593,280 B/failcnt0. Image
moved zero-copy from 232802; guard 235259 removed only image-free 232802.
One matched terrain-U16 ON run follows, same build/runtime/route/settings.

**Bundled build deployed:** ARM 233954 and runtime 234547 passed. Guard 234709
removed only old game 481911 and old runtime 6c62. Game deploy 234746
published c4c96eaa… against 540f: 14,533 B transport / 84,587,514 B device
reconstruction. Runtime deploy 234812 published 177057da… against 5b59:
10,456 B transport / 469,377 B reconstruction. A 45s Veldin same-new-build
terrain-U16 OFF baseline 234903 is live with image source 232802; a clean
baseline is to be followed by one matched terrain-U16 ON run. No data checks.

**Workflow-only review 2026-11-07 23:46 UTC:** Prepare exact runtime
packaging/retention/deployment while local images render; 232026 image result
to runtime request was 91.160s including review and preparation. Chain the
already-authorized matched physical legs through existing custody/audit gates;
earlier result-to-next-request was 64.962s and publication-to-benchmark
33.507s including useful setup. ARM result-to-runtime request improved to
34.741s; packaging 4.305s. ARM compilation 311.267s, native compile 82.025s
and ~138s SSH per leg were machine/lifecycle work. Focused harnesses were
under 0.44s. Two locally qualified changes are bundled to avoid an additional
~84.6 MB game reconstruction. Next workflow-only review 00:16 UTC.

**Bundled Veldin/Gemlik device candidate:** Focused harness 233813 passed
21/21, including 16 predecessor-compatibility tests. One uncompressed ARM game
build with both locally qualified terrain-U16 gates and one small runtime build
are authorized. After both pass, exact retirement targets are old game 481911
(deploy 163527) and redundant runtime 6c62 (deploy 223220), preserving current
game 540f/backup c665 and current runtime 5b59/standard ca9189. Delta deploy
from 540f/5b59, then one same-build Veldin baseline and one terrain-U16 ON
comparison are authorized with audio, 600MiB containment, current image
232802 moved zero-copy and exact predecessor cleanup. No data checks.

**Veldin + Gemlik terrain-U16 bundle:** Native Veldin 233406 passed audit and
compacted 118,120 to 29,568 vertices / 66,768 indices, with no LOD0 fallback;
frame1200 was pixel-identical to reviewed 231148. Gemlik 221427 independently
compacted 140,454 to 36,388 vertices / 81,972 indices, identical frame. Root
extended explicit terrain_u16 client/device/replay validation from Hoven12 to
Gemlik13 and Veldin18, retaining explicit LOD1 and request-scoped compatibility
with the earlier Hoven-only client. Focused harness is queued; no ARM/device
publication yet. Bundle both game changes into one future reconstruction.

**Veldin terrain-U16 local candidate:** 232802's LOD1 has zero fragment
fallbacks yet retains 118,120 vertices and U32 indices; 22,256 LOD1 triangles
give 66,768 index occurrences, so one U16 mesh fit is plausible but not
guaranteed. Root extended only the explicit LOD1 compaction game gate to 18,
preserving all-LOD1 guard and safe untouched-U32 overflow fallback. A fresh
native frame1200 capture against 231148 is authorized, requiring actual
compaction, clean audit and identical image. This can bundle with already
qualified Gemlik13; no device/ARM publication or data checks yet.

**Veldin prop U16 + LOD1 physical result:** Matched 232802 changed only LOD1
ON from 232434. Post-start bins 31.7/30.2/30.1/30.2/29.7/31.6/35.6/35.6/
35.2 FPS, with pan bins 30.1/30.2/29.7/31.6; top-level actual 59.981 Hz,
2,700 ticks. Audit passed but 29.7 remains below strict >30; `target_met`
false. Audio 18 underruns/0 drops/no errors; max 73.66 ms, p95 35.76 ms,
peak 528,281,600 B/failcnt0, no death/reset, zero LOD0 fallbacks. Image moved
zero-copy from 232434; guard 233108 removed only image-free 232434. Current
image is `/mnt/sdcard/rerac/lab/runs/20261107T232802Z-device-game-98d3e522623a/runtime.squashfs`.

**Veldin prop U16 physical result:** Runtime 232241 deployed as 5b59c162…
from 6c62 (10,456 B transfer / 469,337 B reconstructed), with guard 232326
removing only old e31. Run 232434 (LOD0/fresh ON/prop U16 ON) passed audit;
pan windows 30.0/30.1/30.0/31.7 FPS, actual 59.975 Hz. Two windows round
to exactly 30.0, so strict >30 is not established. Audio 17 underruns/0 drops,
max 60.05 ms, p95 35.69 ms, peak 527,613,952 B/failcnt0; no client errors or
death/reset. Image moved zero-copy 231452→232434; exact cleanup underway. One
matched combined terrain LOD1 ON run is authorized. No game build/data checks.

**Veldin prop U16 local gate:** Focused harness 231949 passed 18/18. Native
frame 232026 using existing candidate 221427, LOD0/fresh ON and prop U16 ON,
passed audit/activation and was pixel-identical to reviewed OFF 231320. A
runtime-only build/deploy against 6c62, with exact retirement of older e31,
then one matched physical prop-U16 ON / LOD1 OFF run are authorized. No ARM
game rebuild or data checks.

**Veldin LOD1 physical result / next exact option:** 231452 LOD1 ON + fresh ON
had moving 30.0/29.8/29.5/30.1 FPS, actual 59.964 Hz/2,700 ticks, versus
LOD0 225846 29.5/29.4/29.4/30.0. It is mixed and still misses >30; audit
passed, audio 16 underruns/0 drops, max 76.26 ms, p95 35.92 ms, peak
528,871,424 B/failcnt0 and no death/reset. Image moved zero-copy from 225846;
guard 231918 removed only the image-free predecessor. Current image is
`/mnt/sdcard/rerac/lab/runs/20261107T231452Z-device-game-a685668c4270/runtime.squashfs`.
Root extended explicit
fixed-prop U16 host/client forwarding to level18; the existing game already
supports it and saved batches fit. Focused compatibility and no-build native
U16 pixel-identity screen are queued against LOD0/fresh ON. No data checks or
new profiling.

**Workflow-only review 2026-11-07 23:16 UTC:** Hand off fully constructed
native commands, candidate, options and conditional captures while preceding
device work runs. Veldin cleanup-to-native ON start took 413.614s including
settings reconstruction and sandbox recovery; recoverable time is unknown.
Use the established approved `require_escalated` Podman route for authorized
local/physical commands when the sandbox blocks its runtime directory; don't
repeat the known blocked attempt. Chain required matched screenshots through
ON audit; ON-result-to-OFF render was 49.159s while timed pair handoff was
1.898s. Three physical SSH walls totaled 414.217s, mostly nested lifecycle.
Next workflow-only review 23:46 UTC.

**Veldin18 LOD1 numeric gate:** Frozen 221427, 30s local ON 230838 / OFF
230932, matching 225846's audio/cap120/fresh/parallel and traverse+pan. First
six movement-aligned selected-index summaries averaged 59,971 ON versus 68,449
OFF (-12.38%), zero LOD0 fallbacks, ~59.998 Hz and clean audits. Native FPS
388.95/388.15 is not handheld evidence. Frame1200 ON 231148 and OFF 231320
passed audits; root compared route/edge/structures and found them coherent and
very close. Physical LOD1 ON against 225846 is authorized using zero-copy.

**Veldin LOD1 next:** Prior physical 193026/192618 was stationary and neutral
(29.819/29.828 FPS), so is not evidence for the new sustained-pan + fresh
workload. A no-build native matched 30s LOD1 ON/OFF screen using candidate
221427, cap120/relevant/fresh/parallel, audio and the 600–780 traversal then
900–2099 pan is underway as ON 230838; gate >=10% fewer movement-aligned
visible indices, normal audit and conditional frame1200 visual. Local Podman
needed the existing escalation route because the sandbox made its runtime
directory read-only; no host chmod. No device run yet.

**Veldin18 fresh physical result:** 225846 changed only fresh indices ON from
225425; pan bins 29.5/29.4/29.4/30.0 FPS versus 29.1/29.3/28.3/29.7. Actual
59.974 Hz/2,699 ticks, audio 17 underruns/0 drops/no errors, max 79.45 ms,
p95 36.09 ms, peak 526,336,000 B/failcnt0, no death/reset; audit passed. The
worst window improved but remains below strict >30. Image moved zero-copy
225425→225846; guard 230145 removed only image-free 225425. Current image is
`/mnt/sdcard/rerac/lab/runs/20261107T225846Z-device-game-ad3658af0332/runtime.squashfs`.

**Veldin fresh-index comparison:** Matched physical 225425 → fresh ON is
authorized with no build. Existing pan log reports 451–517 changed-selection
evaluations/60 and no world-LOD reuse, then 0 evaluations and ~35.5 FPS after
release. Fresh preserves geometry and already supports level18; user target is
every moving window >30 with actual ticks/audio and existing 600MiB cap.

**Veldin18 sustained-pan coverage:** Current game/runtime run 225425 used
audio+async, cap120/relevant keys/parallel poses, fresh/LOD1/U16/guard OFF,
known-safe forward 600–780 then camera pan 900–2099. Moving bins were
29.1/29.3/28.3/29.7 FPS; held 35.4/35.6/35.6, actual 59.975 Hz, audio 18
underruns/0 drops/no errors, max 79.30 ms, p95 38.27 ms, peak 528,171,008 B,
failcnt0 and no death/reset. Audit passed, despite overall target flag the pan
misses strict >30. Image moved zero-copy from 224811 to 225425; guard 225746
removed only image-free 224811. Current image is
`/mnt/sdcard/rerac/lab/runs/20261107T225425Z-device-game-a1d8500f591a/runtime.squashfs`.
No data checks or added profiling.

**Next coverage:** Gaspar's 185631 start pan still includes a 29.9 FPS window;
its different 201238 traversal passed and no defensible new untested no-build
switch has been identified. Veldin18's 160800 had 30.6/31.7 FPS initial
movement then mostly cached ~35 FPS, with only short 600–780 forward input.
One distinct Veldin sustained-pan run is authorized: known-safe 600–780
forward then 900–2099 alternating camera pan, audio/async, level18 cap120,
relevant keys/parallel poses, fresh/LOD1/U16/hold OFF, current release and
zero-copy image. No dataset checks, added profiling or game build.

**Kerwan LOD1 + fresh physical result:** Same-game/runtime 224811 changed only
fresh indices ON versus 224313. All pan bins were 30.3/30.4/30.1/30.3 FPS,
actual 59.997 Hz/2,701 ticks, audio 18 underruns/0 drops/no client errors,
max 49.04 ms, p95 35.54 ms, peak 523,632,640 B/failcnt 0. LOD1/fresh markers
and normal audits passed; this one sampled pan meets >30 with slim margin.
Image moved zero-copy 224313 to 224811; guard 225113 removed only image-free
224313. Current image is
`/mnt/sdcard/rerac/lab/runs/20261107T224811Z-device-game-6f8da3944ef9/runtime.squashfs`.
The conditional Kerwan terrain-U16 build was skipped and its untested local
level3 scope edit removed; Gemlik13's locally qualified U16 edit remains.

**Kerwan terrain LOD1 physical result:** 224313 (LOD1 ON, prop-U16/fresh OFF)
passed audit. Moving windows 29.6/29.9/29.6/30.1 versus baseline 220902
28.8/29.0/29.1/30.4. Top-level actual game rate 59.985 Hz / 2,700 ticks;
the inner fixed-schedule figure is 60.007 Hz / 2,701 and is not actual rate.
Audio 17 underruns/0 drops; max 64.26 ms, p95 35.99 ms, peak 523,612,160 B,
failcnt0; no LOD0 fallback. This improves several moving windows but still
misses >30. Image moved zero-copy 223303 to 224313; exact cleanup underway.
One matched LOD1 + fresh-indices ON combination is authorized.

**Workflow-only review 2026-11-07 22:46 UTC:** Preserve full native workload
and profile separately from optional audit requests: the invalid 222552
capture took 34.905s and failure-to-correction request 156.860s including
diagnosis; cache enabled does not require a cache hit in a moving screenshot.
Prepared physical commands must carry established `RC_HANDHELD_HOST`; the
missing-host failure stopped before SSH. Reusing existing OFF 222942 avoided a
matched capture (its original render took 34.757s). Corrected pair handoffs
were ~1.9s; focused harness 0.472s, runtime packaging 4.115s, and delta
reconstruction 469,318 B / transfer 10,440 B. No game rewrite or image copy.
Next workflow-only review 23:16 UTC.

**Kerwan terrain LOD1 local gate:** No-build timed ON 223845 / OFF 223920
on frozen 221427, audio+async/minimal/uncapped, fresh and prop U16 OFF,
pan 600–1799. First six movement-aligned visible-index summaries averaged
68,371 ON versus 94,002 OFF (-27.3%); both audits passed, LOD1 had zero
LOD0 fallback and actual ticks ~59.99 Hz. Native FPS 347.82/352.43 is not
handheld FPS. ON frame900 224133 passed; root compared existing same-candidate
OFF frame 222942 and found the view coherent, so no additional capture was
needed. A physical LOD1 ON / prop-U16 OFF comparison against 220902 is underway
using current image 223303, same audio/freshOFF/uncapped/pan settings.

**Kerwan fixed-prop U16 physical result:** Runtime 223129 deployed as 6c62c42c…
from e31 (10,440 B transport/469,318 B reconstruction); guard 223156 removed
only old runtime 49119. Matched run 223303 with prop U16 ON/fresh OFF had
moving 29.1/29.1/28.8/29.1 FPS versus 220902 OFF 28.8/29.0/29.1/30.4,
actual 60.009 Hz, audio 17 underruns/0 drops, max 58.27 ms, p95 37.61 ms,
peak 516,997,120 B/failcnt 0. U16 marker and audit passed, but no useful
improvement; leave opt-in and do not promote it for Kerwan. Image moved
zero-copy 221734 to 223303; guard 223601 removed only image-free 221734. The
current image is `/mnt/sdcard/rerac/lab/runs/20261107T223303Z-device-game-9585c49ac946/runtime.squashfs`. A no-build local terrain
LOD1 ON/OFF work screen, with conditional frame900 view, is authorized next.

**Kerwan prop U16 corrected local gate:** Native ON 222905 / OFF 222942 on
frozen 221427 passed both audits; profiles confirmed cache_world_lods=1 and
minimal_world_detail=1. Both drew 176 prop meshes; ON marker activated.
Frames were pixel-identical and root found the view coherent. Runtime-only
build/deployment is authorized against e31, exact-guard removing only older
runtime 49119 while retaining e31 and standard ca9189. A matched physical
Kerwan prop-U16 ON / fresh OFF test is authorized against 220902's workload,
reusing the current image from 221734 zero-copy. No game publication/data scan.

**Kerwan prop U16 candidate:** 220902's 176 fixed-prop batches contain no
bounded pairs and the largest vertex allocation is 1,027,116 B / 36 = 28,531
vertices, fitting U16. Existing deployed game honors the explicit switch;
root extended only level3 host/client forwarding and predecessor compatibility.
Focused compatibility/forwarding harness and a same-candidate native frame900
ON/OFF screen are queued; fresh remains OFF because 221734 was mixed. No
hardware publication, game-data recheck or new profiling. Focused harness
222230 passed 17/17. Initial native ON capture 222552 rendered the U16 marker
but failed its explicit cache-hit audit because the captured view did not
exercise a hit, and its handheld-profile minimal flag was OFF (although the
resolved graphics detail was Minimal). Root added replayable
`RERAC_NATIVE_MINIMAL_DETAIL` forwarding; corrected pair is queued without an
explicit `--world-lods` audit request. The frozen candidate's profile keeps
`cache_world_lods=true`, matching the device; normal render audit remains.

**Kerwan fresh indices physical result:** Same-build 221734 changed fresh
indices ON versus 220902. Moving windows 28.9/29.5/29.1/29.3 versus
28.8/29.0/29.1/30.4, actual 60.008 Hz; existing audit passed. This result is
mixed and remains below the user's moving >30 goal despite target_met true.
Audio 20 underruns/0 dropped, max 52.84 ms, p95 36.89 ms, peak 523,116,544 B
and failcnt 0. Image moved zero-copy from 220902; guard 222029 removed only
that image-free run. Current image is
`/mnt/sdcard/rerac/lab/runs/20261107T221734Z-device-game-f441ad135121/runtime.squashfs`.
No game publication.

**Workflow-only review 2026-11-07 22:16 UTC:** Prepare exact runtime packaging,
retention and delta deployment commands while the local visual renders, then
chain authorized steps through existing gates. Gemlik image-result to runtime
request was 124.474s, retention to deploy request 82.282s, including review
and setup; recoverable share unknown. Prepare paired matched screenshots and
chain OFF after ON audit: ON result to OFF render was 33.842s. The focused
16-case harness took 0.496s and packaging 4.147s; no reason to cut either.
Runtime reconstruction was 469,307B/10,439B transferred, no game rewrite.
Next workflow-only review 22:46 UTC.

**Gemlik terrain U16 local gate:** Fresh native candidate 221427 using explicit
level13 LOD1 compaction passed audit: 140,454 to 36,388 terrain vertices,
81,972 indices, zero LOD0 fallbacks. Frame1500 was pixel-identical to 215703
with prop U16 already on. This is local evidence only; no device forwarding or
ARM publication yet. Bundle a future game build if justified instead of an
84.6 MB write just for this option.

**Kerwan moving-pan coverage:** 220902 on current game/runtime, audio, 192p,
uncapped planet-performance/relevant keys with fresh/LOD1/U16/hold OFF,
pan ticks 600–1799, passed existing audit. Post-start windows
32.0/28.8/29.0/29.1/30.4/35.0/35.0/35.0 FPS, actual 60.010 Hz. The report's
target_met is true based on its later windows; it does not satisfy the user's
strict >30 requirement during movement. Tick alignment puts those four bins
inside the pan; held bins were 35/35/35. Audio 19 underruns/0 drops, max
57.59 ms, p95 37.92 ms, peak 525,934,592 B/failcnt 0. Image moved zero-copy
from 220304; guard 221235 removed only that image-free run. Gemlik13 terrain-
U16 local fit/capture is queued, followed by a matched Kerwan fresh-indices
ON physical run; no additional game publication yet.

**Next coverage and bundling:** Gemlik 220304 clears the sampled pan with only
0.1 FPS margin in two windows. Root locally extended the existing explicit
LOD1 terrain-U16 compactor gate to level13; no host/client forwarding change
or local fit/capture screen yet, and no device publication. Hold the roughly
84.6 MB ARM write until an independently justified bundle is ready. A Kerwan3
moving-camera physical coverage run is authorized on existing game 540f and
runtime e31b, audio/async and planet-performance policy with cap200, LOD1,
fresh and U16 explicitly OFF; its earlier ~32.93 FPS audio-on sample had no
scripted movement. This is new coverage, not a claim Kerwan is slow.

**Gemlik fixed-prop U16 physical result:** Runtime-only build 220001 deployed
as e31b313f… from 49119 (10,439 B transferred, 469,307 B reconstructed).
Guard 220054 removed only redundant runtime 9c4138 and image-free run 213611.
Run 220304 changed only prop U16 ON from 214831: moving windows
31.0/30.1/30.1/30.2 FPS, actual 59.590 Hz, audio 24 underruns/0 dropped
frames, max 123.26 ms, peak 528,273,408 B/failcnt 0, U16 marker and audit
passed. The previous shutdown rodio error did not recur. This one sampled pan
clears >30 with slim margin; it does not prove all routes. Image moved
zero-copy 214831 to 220304; guard 220624 removed only image-free 214831. The
current image is `/mnt/sdcard/rerac/lab/runs/20261107T220304Z-device-game-415d57bafa07/runtime.squashfs`.

**Gemlik fixed-prop U16 local screen:** Focused harness 215612 passed 16/16,
including 13 runtime predecessor-compatibility cases. No-build native frame
215703 enabled prop U16 against LOD1/fresh baseline 214549, logged the
activation with no oversized-batch fallback, passed audit and was exactly
pixel-identical. Runtime-only build 220001 passed; guard 220054 removed only
redundant runtime 9c4138 and image-free run 213611, preserving runtime 49119,
standard ca9189 and the image in 214831. Delta publication and one physical
prop-U16 ON run are underway; this is a distinct intervention, not a retry of
214831's shutdown audio error.

**Gemlik LOD1 physical result and audio audit:** Matched 214831 versus fresh
ON 213611 produced moving 30.2/29.3/29.1/28.8 FPS, actual 59.698 Hz,
max 58.60 ms, p95 45.63 ms, peak 531,058,688 B/failcnt0. LOD1 marker showed
zero fallbacks. Game audio reported 18 underruns/0 dropped frames during the
measurement, but the audit FAILED on a rodio buffer underrun/overrun ERROR
after performance completed and the screenshot was saved, during shutdown.
Device lifecycle passed; do not present this as an audio-clean pass. Image
moved zero-copy 213611 to 214831; 213611 remains image-free and unremoved
following the failure. Root extended explicit fixed-prop U16 host/client
allowlists to Gemlik13 and request-scoped predecessor compatibility; current
game already implements the option. A focused harness + no-device-write local
capture is queued; no data checks or added profiling.

**Workflow-only review 2026-11-07 21:46 UTC:** Prepare complete, container-
qualified native and conditional capture commands while the physical
prerequisite runs. Gemlik cleanup-to-native ON start was 177.414s and OFF
result-to-capture request 89.921s, including useful reconstruction and gate
review; recoverable shares are unknown. Prearrange authorized next physical
legs through existing result/custody gates: Hoven baseline-to-terrain request
111.635s, terrain-to-hold 74.452s, Gemlik baseline-to-fresh 104.589s included
cleanup and interpretation. Five physical SSH walls totaled 712.980s, mostly
nested lifecycle, not proven idle. Native ON-to-OFF handoff was 1.961s and
image moves ~1ms. Next workflow-only review 22:16 UTC.

**Gemlik terrain LOD1 local gate:** Frozen candidate 210256, matching 213611
with fresh indices ON and only LOD1 toggled, native 45s ON 214208 versus OFF
214314. First six movement-aligned visible-index summaries averaged 102,177
versus 133,946 (-23.72%), with 0 LOD0 fallback, 59.999/59.999 actual Hz and
clean audits. Native FPS 396.44/387.88 does not predict the handheld. Frame
1500 ON 214549 and OFF 214714 passed audits; root compared and found foreground
floor, walkway and major structures coherent. Matched physical LOD1 ON run
214831 from 213611 is underway, preserving fresh/audio/cap/pan and zero-copy.

**Gemlik fresh indices physical result:** 213611 changed only fresh world
indices ON versus 213159. Moving bins 27.6/26.1/26.0/25.9 FPS versus
26.0/23.2/23.4/23.1; actual 59.615 Hz, audio 22 underruns/0 drops, max
76.77 ms, p95 50.91 ms, peak 534,179,840 B/failcnt 0; marker and audit
passed. It helps substantially but remains below30. Image moved zero-copy
213159 to 213611; guarded cleanup is underway. Native LOD1 screen is next,
with fresh indices now ON to match the preferred physical configuration.

**Gemlik moving-pan baseline:** 213159 on game 540f6e0f/runtime 49119d3e,
192p, cap200/relevant keys, audio+async, fixed U16/fresh/guarded hold/terrain
LOD1 OFF, pan ticks 1200–2399. Four bins overlapping movement were
26.0/23.2/23.4/23.1 FPS, versus 31.2/40.1/35.3 pre-movement and 30.6/34.1
post-release; alignment inferred from existing tick markers. Actual game rate
58.350 Hz, 23 audio underruns/0 drops, p95 58.04 ms, max 82.82 ms, peak
528,056,320 B/failcnt 0; audit passed. This is now the slowest sampled pan.
Image moved zero-copy from 212629 to 213159; guard 213538 removed only
image-free 212629. Existing logs show ~700–716 selection evaluations/60 while
moving and 0 world-LOD cache reuse; after tick 2402 FPS recovers with similar
selected-index counts. Matched fresh-world-indices ON physical run 213611 is
underway, no other option changed. If any moving bin remains <=30, a no-build
native LOD1 ON/OFF screen and conditional visual capture are authorized.
No game-data check or added profiling.

**Next coverage:** Gaspar 185631 still has sampled 29.9 FPS, while a different
traversal 201238 passed; no new supported Gaspar knob has been identified.
Gemlik 13 has only old stationary/intro-mixed coverage. Its prior log showed
substantial camera-motion selection and 70,444 LOD0 versus 27,324 LOD1 terrain
triangles. One current uncompressed 45s audio-on moving-pan baseline starting
tick 1200 is authorized, with LOD1, terrain U16, prop U16, guarded hold and
fresh indices OFF, cap200/relevant keys ON. Treat this as coverage, not a
claim Gemlik is slow. LOD1 is a conditional no-build candidate if needed.

**Hoven guarded hold physical result:** Same-build 212629 changed only
guarded hold ON versus terrain-U16 ON 212245. Post-start windows were
32.9/32.5/32.7/32.0/34.8/34.6/35.4/35.6/34.5 FPS, actual 59.990 Hz,
audio 24 underruns/0 dropped frames, max 53.38 ms, p95 38.54 ms, peak
522,657,792 B and failcnt 0. Terrain U16 and guarded-hold markers both fired;
audit passed. Early windows improved by ~1 FPS, other windows changed little
or dropped slightly compared with 212245, so guarded hold remains opt-in and
its result is mixed. Image moved zero-copy 212245 to 212629; guard 212928
removed only image-free 212245. Current image is
`/mnt/sdcard/rerac/lab/runs/20261107T212629Z-device-game-558b50a9063c/runtime.squashfs`.
Both runs clear >30 on this sampled pan, not necessarily all of Hoven.

**Hoven terrain U16 physical result:** Same-game/runtime 212245 changed only
terrain U16 ON versus 211833. All post-start windows were
32.0/31.4/31.3/32.1/35.1/35.1/35.6/35.3/35.3 FPS; 60.003 actual Hz,
audio 22 underruns/0 dropped frames, max 47.53 ms, p95 37.62 ms, peak
527,716,352 B, failcnt 0. Marker confirms LOD1 terrain compacted 151,130 to
37,854 vertices / 86,094 indices and zero LOD0 fallback; held-prop switch OFF.
Baseline 211833 had moving 25.7/29.7/30.0/29.7/29.9 and one ~961 ms hitch.
The sampled pan now clears >30 with ~60Hz; one run does not establish all
Hoven routes or the cause of the missing hitch. Image moved zero-copy 211833
to 212245; guard 212608 removed only image-free 211833. One matched guard-hold
ON test is underway to assess additional margin without another game write.

**Combined Hoven same-build baseline:** Game 210814 was deployed as 540f6e0f…
from c665 (11,480,749 B transfer, 84,587,514 B reconstruction); runtime 211431
deployed as 49119d3e… from 9c4138 (10,422 B transfer, 469,295 B reconstruction).
Guard 211508 removed only game 77664 and redundant runtime 462203. Physical
baseline 211833 with both new switches OFF passed audit: moving
25.7/29.7/30.0/29.7/29.9 FPS, held 32.3/32.1/32.4/32.2, actual 58.797 Hz,
audio enabled. Cleanup/custody report pending; a matched physical terrain U16
ON / guarded hold OFF run is authorized next. No data check/new profiling.

**Workflow-only review 2026-11-07 21:16 UTC:** Include actual game cadence in
the ON-to-OFF gate: invalid 205351 already showed 49.816 Hz before OFF, whose
render took 33.217s; skip that OFF when the declared validity gate fails.
Freeze independently switchable changes together when both are already ready,
but don't delay an experiment speculatively; 210256's second compile took
82.629s and was not shown avoidable. Prepare runtime packaging while the ARM
build runs: ARM result-to-runtime request was 56.975s including review/setup,
recoverable portion unknown; packaging took 4.520s, focused harness 0.509s.
The ARM compile itself took 313.472s. Bundling avoided a second roughly
84.6MB reconstruction. Next workflow-only review 21:46 UTC.

**Combined Hoven physical candidate:** Focused harness 210733 passed 15/15,
including all 12 runtime-compatibility cases. Uncompressed ARM game build
210814 and runtime build 211431 passed; the runtime includes the existing
quarter-error library and explicit Hoven terrain-U16 forwarding. The planned
receipt-scoped retention removes only older game 77664 and redundant runtime
462203 while retaining current game c665 + backup 481911 and current runtime
9c4138 + standard ca9189. Delta publication and a 204735-matched physical
baseline with both new switches OFF are underway; no repeated data checks.

**Hoven guarded prop hold local gate:** Native 205351/205552 at nominal
30 Hz simulated refresh delivered only ~49.8 actual game Hz and are invalid
for acceptance. Same frozen candidate corrected pair 205743/205817 at 60 Hz
simulated refresh delivered 59.286/59.349 actual Hz, clean audits, hold marker,
and movement-aligned selected indices 124,616 versus 118,090 (+5.53%);
ON reuse >=288/600. Captures 210009 ON/210047 OFF passed audits; root found
both coherent (4,974 pixels differ). Physical value remains untested. A
separate explicit-only Hoven fixed LOD1 terrain U16 compaction screen is queued
before the next game write; the all-LOD1 guard and oversized U32 fallback stay
intact. Native screen 210256 passed: one LOD1 batch compacted 151,130 to
37,854 vertices, 86,094 indices, no LOD0 fallback, pixel-identical to 210009.
Root added typed `terrain_u16` device forwarding restricted to explicit Hoven
LOD1 and an activation audit; predecessor compatibility and focused forwarding
checks are queued. Neither change has had a physical test.

**Hoven terrain LOD1 physical result:** 204735 on game c665/runtime 9c4138,
otherwise matching 203652, produced moving 25.0/29.7/29.9/29.3/30.1 FPS,
held 31.9/32.0/32.0/31.9, actual 58.747 Hz, 971.59 ms max interval, audio
21 underruns/0 dropped frames, peak 535,060,480 B and failcnt 0. Existing
audit passed; zero LOD0 fallbacks. This modestly improves most moving windows
versus 203652 but remains below the >30 target. Image moved zero-copy from
203652; guard 205120 removed only image-free 203652. Current image is
`/mnt/sdcard/rerac/lab/runs/20261107T204735Z-device-game-d04c10dcac18/runtime.squashfs`.
Root extended the guarded prop hold game allowlist to Hoven, opt-in only; a
no-device-write local paced comparison is queued with 204257 settings and
gates of >=24/60 reused tie decisions, <=15% extra selected indices and
coherent appearance. No data checks or added profiling.

**Workflow-only review 2026-11-07 20:46 UTC:** When changing a shared
compatibility condition, include its existing focused 11-case class in the
initial batch (the class ran in 0.252s and found seven failures). Give replay
tickets the complete container entrypoint, `tools/handheld/src/native_replay.py`,
exact saved receipt/candidate, and option delta; the terrain ticket took about
three minutes to reconstruct settings, though recoverable time is unknown.
Prepare matched local capture pairs together through existing audit gates;
U16 ON-result to OFF-render was 61.018s. Physical U16 request-to-result was
140.532s including its nested lifecycle, not demonstrated idle time; image
movement remained about 1ms and runtime-only reconstruction was 468,927B.
Next workflow-only review 21:16 UTC.

**Hoven terrain LOD1 screen:** No-build native ON 204257 and OFF 204331
reused candidate 153030 and the 203652 workload. The first six movement-aligned
world-index summaries averaged 118,970 ON versus 138,104 OFF (-13.86%),
passing the 10% work gate; both audits passed, with 0 LOD0 fallbacks. Native
FPS 354.25 versus 356.41 is not handheld performance. Frame 900 ON 204503
passed its audit; root compared it with 202839 and judged nearby snow and
major structures coherent. After the targeted compatibility rerun, one
physical ON run is authorized on game c665/runtime 9c4138, otherwise matching
203652 and preserving audio, SD2 containment and zero-copy image custody.

**Hoven U16 physical result:** 203652 on game c665/runtime 9c4138,
fresh indices ON and explicit fixed-prop U16 ON, passed the existing audit:
moving windows 25.3/29.2/29.1/29.0/29.1 FPS, held 32.3/32.6/32.3/32.3,
actual 58.766 Hz, maximum frame interval 991.93 ms, audio enabled with 23
underruns and zero dropped frames, peak 533,905,408 B, failcnt 0 under the
600 MiB limit. Compared with fresh ON/U16 OFF 202127's moving
26.2/26.1/26.1/26.2/26.0, most moving windows improved to about 29 FPS,
but Hoven remains below target and the long hitch remains. Image moved
zero-copy from 202127; guard 204007 removed only image-free 202127. Current
image is `/mnt/sdcard/rerac/lab/runs/20261107T203652Z-device-game-a693cf3d8d47/runtime.squashfs`.
Existing measured frame intervals put the roughly one-second pause about
3–4 seconds into gameplay in each of 201700, 202127 and 203652, after control
returned and performance measurement began; its cause is not established.
Focused predecessor compatibility 204030 found seven failures: the new
Hoven-to-Pokitaru compatibility downgrade incorrectly also ran its next
downgrade for current-validation older clients. Root fixed the condition;
the focused class rerun 204641 passed all 11 cases. No data recheck or new
profiling.

**Hoven explicit U16 local screen queued:** 202127's46 baked-prop batches
have largest vertex allocation1,677,528B/36=46,598 vertices, fitting U16.
Existing deployed game already supports explicit U16 globally. Root extended
only host/client explicit allowlists to12, with layered earlier-client
compatibility when U16 is unrequested; no preset or game change. No-build
frame900 ON202839/OFF203015 were pixel-identical, audits clean and ON marker
active. Focused harness203245 passed4/4. Runtime build203333 passed; guard203504
removed only rejected inactive c5e, retaining462203 and standard ca9189.
Deploy203530 published runtime9c4138b0… from462203 with10,364B transport /
468,927B reconstructed. Physical U16 ON against fresh OFF202127 is starting.
Fresh ON remains below30; no U16 speed claim yet. No game build/data check/new
profiling.

**Workflow-only review, 2026-11-07 20:16 UTC:** Native capture tickets must
include the complete `podman exec … rerac-dev …` entrypoint; the Quartu host
attempt used rustc1.85 and failed before rendering. Prepare matched physical
OFF controls alongside ON: Quartu ON result→OFF request111.905s and last
local image→ON request213.585s include decisions/setup, recoverable portions
unknown. Pair SSH wall259.918s includes lifecycle work, not handoff delay;
zero-copy image moves remained~1ms. Gaspar's27.087s local route scout gave
new safety evidence. Next workflow review20:46 UTC.

**Hoven moving-camera workload:** Previous Hoven115813 was stationary
at35.572FPS/59.881 actualHz; its 4,604 ties/1,108 tfrags became fully cached,
so it did not cover moving-camera work. Hoven201700 is running45s/audio with
uncompressed game c665, runtime462203, cap200, relevant cache, three-tick,
and alternating camera pan600–1799 (after the observed intro). It passed audit
but moving windows25.8/24.2/25.8/26.1/25.9, held31.5/32.4/31.8/31.8, actual
58.404Hz; this is the slowest current sampled workload. Logs show fresh indices
OFF, ~380–441 selection evaluations/60 during movement and0 held. Same-game
fresh-index ON202127 passed at26.2/26.1/26.1/26.2/26.0 moving vs OFF
25.8/24.2/25.8/26.1/25.9, actual58.697Hz,21 underruns/0 drops, peak
539,697,152B/failcnt0; one980.94ms max hitch remains. Fresh improved the
worst window but is still below30; OFF peak541,253,632B. Prior compressed
builds hit global OOM despite failcnt0; current game is uncompressed and
600MiB containment remains. Image moved zero-copy201700→202127; guard202441
removed only image-free201700. Current image is `/mnt/sdcard/rerac/lab/runs/20261107T202127Z-device-game-8427e93f7190/runtime.squashfs`.
No game/runtime publication, data recheck or profiling.

**Gaspar short traversal scout queued:** Existing start-area benchmarks used
stationary hero plus alternating camera. One no-build local scout on error1
candidate161901 instead uses `300-359:stick 0 -1` and captures frame600 after
release. Scout201040 passed with Ratchet upright on the next green-tiled
platform and no death/reset; root inspected the frame. Physical201238 on
game481911/error1 runtime462203 used this movement then a600–1799 alternating
pan: windows30.6/32.1/32.2/33.7/31.4/33.0FPS, actual60.009Hz,16 underruns/
0 drops, peak539,291,648B/failcnt0, no death/reset; frame shows Ratchet upright
on the platform. Image moved zero-copy200343→201238; guard201601 removed only
image-free200343. This is a distinct route, not a matched A/B; the prior start-area pan
still had29.9. No game/runtime deployment, data recheck or new profiling.

**Quartu higher-error local screen queued:** Quartu151507 previously cleared
sampled moving30.2/30.4/31.2FPS but had little margin; higher-error library
already installed in runtime462203 is scoped for15. One no-build native paced
replay with frozen candidate145442 and its guarded-hold/U16/audio/pan settings
produced selected mean129,621.5 vs regular145442 157,877 (−17.90%); audit
passed and5% work gate cleared. Native paced16.75FPS/~50.25 actual Hz is a
stress screen, not Mali performance. Frame975 first invocation failed before
rendering because it incorrectly used host rustc1.85; corrected rerac-dev run
195332 passed and differed50,032 pixels vs150351; root judged main factory
structures coherent with detail changes. Frame900195522 vs older regular134117
(different candidate) also retained recognizable structures/route. One
physical ON195934 on current game c665/error1 runtime462203 passed: moving
31.3/32.0/31.9FPS, actual59.9996Hz,23 underruns/0 drops, peak528,691,200B/
failcnt0. Matched same-game standard ca9189 OFF200343 passed: first3 moving
29.5/30.4/30.0 vs ON31.3/32.0/31.9, actual60.0119Hz,20 underruns/0 drops,
peak496,574,464B/failcnt0; ON materially improved this one pan, not whole
planet. Both unset explicit fixed_prop_u16_indices so level15 preset selects it
and older standard client remains compatible. Image moved zero-copy194438→
195934→200343; guard200700 removed only image-free194438/195934. Current image
is `/mnt/sdcard/rerac/lab/runs/20261107T200343Z-device-game-4c153a2c28d1/runtime.squashfs`.
No game deployment, data recheck or new profiling.

**Workflow-only review, 2026-11-07 19:46 UTC:** For two independent quality
views, prepare the second command but launch it only after the first visual
decision: rejected error2.0 frame192825→second start11.941s, then second
render36.962s despite the first revealing missing walkway. A matched ON/OFF
pair remains different because both are needed to decide. Accepted error1.25
last visual→runtime request73.260s and deploy→physical request57.143s included
review/setup; recoverable shares unknown. Both runtime publications together
transferred13,117B/reconstructed937,832B, no game rewrite. Next workflow
review20:16 UTC.

**Gaspar intermediate-error local screen queued:** To interpolate between
visually acceptable error1.0 and rejected error2.0, a distinct library-only
wrapper tests quarter-target error1.25 with unchanged weights/grouping and
0.5-unit caller rejection. Same-candidate timed193812 averaged58,986 vs
error1.0 185225 66,244.5 selected indices (−10.95%), native279.53/278.84FPS,
~60Hz; audit passed and5% work gate cleared. Frame900193918 vs185339 changed
43,201 pixels; root found the near walkway intact but surrounding props visibly
simpler. Opposite frame975194056 vs185433 changed40,161 pixels; root viewed
route/wall/dome as coherent with visible prop simplification. Runtime-only
error1.25 build194248 passed; guard194321 removed only redundant older error1
runtime c895, preserving current462203 and standard ca9189. Deploy194340
published error1.25 runtime c5e11457… from462203 (2,756B transport/468,916B
reconstructed). Gaspar194438 on game481911 produced moving30.2/30.3/29.4/
32.6 vs error1.0 185631 29.9/30.7/31.8/32.1, actual60.015Hz,17 underruns/
0 drops, peak540,930,048B/failcnt0. Results are mixed and one moving window
regressed below30; no promotion. Wrapper/forwarding removed; installed
error1.25 release remains c5e11457 with known-better462203 and standard ca9189
retained. Image moved zero-copy193137→194438; guard194728 removed only
image-free193137. Current image is `/mnt/sdcard/rerac/lab/runs/20261107T194438Z-device-game-a077cb57512a/runtime.squashfs`.
No game build, data recheck or profiling; no tolerance sweep.

**Gaspar small-group hybrid local rejection:** Since unconditional error2.0
removed walkway sections, a distinct library-only wrapper uses error2.0 only
when a material group's finite world-space bounding box is ≤1 game unit on its
longest axis, error1.0 otherwise, with identical quarter target/weights and
0.5-unit caller rejection. Small groups can still form important surfaces;
size is not a visual-safety proof. Same-candidate timing193534 averaged
64,478.5 vs185225 66,244.5 selected indices (−2.67%), native276.91FPS/~60Hz;
it missed the predeclared5% gate. Wrapper/forwarding removed, no images/device
run. No data recheck/new profiling or overlapping GPU workloads.

**Pokitaru U16 forward-route trial:** The newly measured U16 path passed
the camera pan, but older forward-route162655 had a first window rounded30.0
on an older game without U16. Run193137 on installed game c665/runtime462203,
U16 explicitly ON and audio, produced post-start bins30.6/32.1/36.5/36.6/
40.0/39.9/38.8/38.3/39.4FPS, actual59.999Hz,21 underruns/0 drops and peak
468,869,120B/failcnt0; no death/reset, normal audit passed. It used the same
forward script but a newer game; comparison to162655 is directional. Runtime
image moved zero-copy191818→193137; guard193451 removed only image-free191818.
Current image is `/mnt/sdcard/rerac/lab/runs/20261107T193137Z-device-game-c3cb31398a05/runtime.squashfs`. No game/runtime
publication, dataset recheck or profiling. Two sampled Pokitaru routes now
clear >30 moving, not whole-level proof.

**Gaspar higher-error local discriminator queued:** Gaspar error1.0 physical
185631 first moving bin was29.9FPS; a separate local-only quarter-target
wrapper tests error2.0 while preserving the existing0.5-unit per-vertex
displacement rejection, weights and material groups. Same-candidate replay192608
averaged49,217 selected indices vs error1.0 185225 66,244.5 (−25.7%), passing
the ≥5% work gate; native276.19/278.84FPS,~60Hz, audit passed. Frame900192825
showed large missing sections of the near walkway and conspicuous openings
versus error1.0: root rejected quality despite the displacement bound. Frame975
was already running and cancellation requested; it completed PASS as192913,
then temporary wrapper/forwarding were removed. No ARM/game/device work, data
recheck or profiling.

**Workflow-only review, 2026-11-07 19:16 UTC:** Prearrange and chain matched
native OFF capture after the existing ON audit/activation gate; Pokitaru
191104 ON result→191238 OFF rendering took58.813s, recoverable share unknown.
Keep approved runtime-build→retention→deploy→benchmark tickets continuous;
Gaspar last visual→physical request79.688s included review and setup.
Physical SSH walls118.882–121.654s include115.871–118.464s lifecycle; release
preflight0.063–0.083s and image moves~1ms are negligible. Focused harness
0.409s is not a bottleneck. No needless write was identified; next workflow
review19:46 UTC.

**Pokitaru explicit U16 prop screen queued:** Physical190052 reported70 baked
prop meshes; the largest vertex allocation1,763,892B at36B/vertex is48,997
vertices, within U16. Existing deployed game code supports an explicit U16
override for any level, so root extended only host/client allowlists to11 and
preserved exact earlier-client compatibility for requests that omit it. This
does not change default presets. No-build frame900 U16 ON191104/OFF191238 on
the same frozen candidate matched pixels exactly; ON activation marker, no
fallback or graphics errors, audio WAV/async configured. Focused harness191547
passed13/13. Runtime build191618 passed; guard191705 removed only old quarter
493df, preserving c895 and standard ca9189. New runtime462203706900… from c895
transferred10,361B/reconstructed468,916B. Physical U16 ON191818 versus same-
game OFF190052 moving windows30.1/31.8/31.9/32.2 vs29.8/30.4/30.6/30.4,
actual59.591/59.655Hz,20/27 cumulative audio underruns,0 drops; ON peak
483,725,312B/failcnt0. One sampled pan clears strict >30; broad coverage and
stability remain open. Image moved zero-copy190052→191818; guard192135 removed
only image-free190052. Current image is `/mnt/sdcard/rerac/lab/runs/20261107T191818Z-device-game-d1f2aa53e42e/runtime.squashfs`.
Root queued level11 U16 under the opt-in planet-performance preset in source;
focused Rust policy1/1 and Python marker harness1923041/1 passed. Bundle with
the next justified game build. Until then, level11 physical requests using
planet-performance must explicitly set fixed_prop_u16_indices true or false,
because updated host audit assumes the undeployed policy. No game build, data
recheck or new profiling.

**Pokitaru new moving view, 2026-11-07 19:04 UTC:** Physical190052 used
current c665/standard ca9189, audio/192p/cap120/medium terrain and a new
alternating camera-pan script (prior162655 was a forward route). Moving
windows29.8/30.4/30.6/30.4, followed by held34.1/33.1FPS; actual59.655Hz,
27 cumulative underruns/0 dropped frames, peak518,197,248B/failcnt0. No
death/reset; the first moving window still misses strict >30 despite the
overall target flag. Existing post-tick300 world-index samples ~57.5–62.5k.
Image moved zero-copy185631→190052; guarded190353 removed only image-free
185631. Current image is `/mnt/sdcard/rerac/lab/runs/20261107T190052Z-device-game-57204623093e/runtime.squashfs`.
No game/runtime deployment, data recheck or new profiling.

**Workflow-only review, 2026-11-07 18:46 UTC:** Run the numeric work gate
before fresh images when a frozen candidate/control already exists: Gaspar's
frame181753 took35.105s before timed182040 missed the5% gate. Keep visual
acceptance before device trials. Prepare exact release/retention/benchmark
commands during final visual screens; runtime completion→retention44.607s and
retention→deployment request35.761s include necessary work and have unknown
recoverable shares. Seven native renders took255.727s; focused compatibility
harness took0.366s request→result. Runtime184527 transferred10,799B and
reconstructed468,902B without a game rewrite. Next workflow review19:16 UTC.

**Quarter higher-error local discriminator:** A local-only wrapper
retains quarter target/grouping/weights and doubles meshoptimizer's absolute
error input0.5→1.0, while existing Rust still rejects any group moving a vertex
over0.5 units. That guard does not bound surface/UV/topology changes; visual
quality remains unproven. Same-candidate Kalebo timed replay183919 averaged
111,788.5 selected indices vs quarter175711 146,691 (−23.79%), native
286.35/287.30FPS and~60Hz; audit passed. Frame900 184054 and safe-bridge
frame1020 184200 differed65,634/71,197 pixels from quarter references; root
viewed both and judged main structures, nearby route and rails coherent despite
visibly stronger detail reduction. Safe route had no death. One runtime-only
build/physical Kalebo screen is authorized against quarter180845 same-game
baseline. Runtime build184402 passed; guard184450 removed only old runtime110d,
and deploy184527 published error variant c895ea80… from quarter493df with
10,799B transferred /468,902B reconstructed. Kalebo184758 on same game c665
produced moving30.2/30.5/30.9/31.2 vs quarter180845 29.8/30.0/30.1/29.9,
actual59.995Hz,19 underruns/0 audio drops, peak505,753,600B/failcnt0. All
sampled moving bins exceeded30; exploratory target_met remains false, and
two local views do not prove full-level visuals/performance. Runtime image moved
zero-copy181242→184758; guard185155 removed only image-free181242.
Gaspar same-error numeric185225 passed: same-candidate movement-aligned
selected mean66,244.5 vs regular162249 87,413.5 (−24.22%) and quarter182040
83,793.5 (−20.94%); native278.84FPS/~60Hz and audit passed. Frame900185339 and
opposite975185433 kept the wall, dome, openings and route coherent in root's
review, with visibly simplified props; no death/reload. Physical Gaspar185631
on retained game481911 and error runtime c895 measured moving29.9/30.7/31.8/
32.1 vs same-game regular163655 29.4/30.2/31.4/31.5; a later held bin rounded
29.9. Actual59.999Hz,18 underruns/0 drops, peak515,375,104B/failcnt0; first
window still below30 and comparisons use different runtimes. Image moved
zero-copy184758→185631; guard185929 removed only image-free184758. Current
image is `/mnt/sdcard/rerac/lab/runs/20261107T185631Z-device-game-2ad39ae2d78b/runtime.squashfs`.
No game/runtime deployment, data recheck or new profiling. A distinct Pokitaru
camera-pan workload is queued to identify remaining slow scenes.

**Eighth-target simplifier local rejection, 2026-11-07:** Quarter-target
library improved Kalebo by~0.3FPS but remains just short of30. A local-only
wrapper asks the same pinned meshoptimizer for an eighth of original triangles
without changing the0.5-unit displacement/error guard or attribute weights.
Native eighth183252 vs quarter175711 averaged143,944/146,691 selected indices
(−1.87%) and286.59/287.30FPS, ~60Hz. It missed the predeclared3% work gate;
no images or device run. Prototype/forwarding removed after the unrelated prune
run's source freeze. No ARM/game/device/data recheck/new profiling.

**Quarter-target component-pruning local rejection:** Separate pinned-library
wrapper enables meshoptimizer's existing SimplifyPrune, which can remove small
disconnected material-group components within the same absolute error budget.
It preserves surviving triangle order and existing Rust fallback but may remove
rails, windows or connectors; displacement bounds do not protect omitted parts.
Same-candidate prune183432 versus quarter175711 averaged151,123/146,691
selected indices (+3.02% work),283.94/287.30 native FPS and~60Hz, missing the
predeclared3% reduction gate. No screenshots/device run; local wrapper and
forwarding removed. No game build/data recheck/new profiling.

**Workflow-only review, 2026-11-07 18:16 UTC:** Tickets must name execution
location: runtime packaging in rerac-handheld-device with /runtime, delta
deployment in rerac-dev, benchmark_command.py --run on HOST. Wrong-container
build failed in0.009s but failure→retry took122.215s (not proven idle).
Prepare exact retention plus both runtime commands before the first paired leg;
quarter result→standard request111.692s included required cleanup, recoverable
share unknown. Physical SSH walls120.957/121.525s include their nested
117.858/118.349s lifecycle; do not add them. Zero-copy image moves~1ms and
release preflight<0.08s. Runtime-only deployment5,519B transported/469,201B
reconstructed, no game rewrite. Next workflow review18:46 UTC.

**Quarter-target local screen, 2026-11-07 18:01 UTC:** Historical
quarter-target simplifier070130 retained the existing0.5-unit displacement/
error and material/alpha guards while reducing selected indices~6.5% beyond
the original simplifier, but missed a then-15% work gate before visual or
physical evaluation. Current medium-terrain same-candidate timed175711 vs
regular154023 averaged146,691/157,937.5 selected indices (−7.12%), native
287.30/289.56FPS and~60Hz. Frame900 quarter175427 vs153805 differed8,048
pixels; near bridge frame1020 quarter175855 vs regular180010 preserves nearby
rail/bridge/major structures, with visible detail changes. Both images were
reviewed, and safe-route logs showed no death. The first runtime build180222
failed before compiling because root chose rerac-dev, which lacks /runtime;
corrected runtime build180424 passed in rerac-handheld-device with the frozen
quarter wrapper and ABI closure. Guarded180647 removed only runtime c5f;
deploy180730 published quarter runtime493dfd73… from standard ca9189, with
5,519B transport/469,201B reconstructed. A physical pair is starting on
unchanged game c665, quarter vs standard ca9189 runtimes, actor U16 OFF,
audio ON. Matched same-game quarter180845 vs standard181242 recorded first-three
moving29.8/30.0/30.1 vs29.6/29.8/29.6FPS (means29.97/29.67, +1.0%), fourth
29.9/29.4 and ~60.025/60.027 actual Hz. Both had0 audio drops,21/18 underruns,
peak496,648,192/478,572,544B, failcnt0. Quarter modestly helps this sample but
still misses sustained >30 and remains exploratory. Image moved zero-copy
174024→180845→181242; guarded181220/181559 removed only image-free174024/
180845. Current image is `/mnt/sdcard/rerac/lab/runs/20261107T181242Z-device-game-748bd848a146/runtime.squashfs`;
quarter runtime493dfd and standard ca9189/110d are retained. Gaspar quarter
local frame181753 vs regular161901 changed15,937 pixels; root reviewed central
wall, route and openings as coherent. Same-candidate quarter timed182040 vs
regular162249 averaged83,793.5/87,413.5 selected indices (−4.14%), below the
predeclared5% device gate, with native274.33/273.91FPS and~60Hz; no Gaspar
physical trial. No game build or data recheck/profiling.

**Workflow-only review, 2026-11-07 17:46 UTC:** Empty launcher output did not
mean a missing run:174024 host result/performance and zero-copy custody/loop
receipts already existed at17:42:27, before the status174253 at17:42:53.
Read the exact host run artifacts first on an empty launcher response; status
took5.692s and later recovery overhead is unmeasured. ARM completion→runtime
request48.940s and runtime completion→retention67.419s include review/setup;
prepare commands during310.507s ARM compile while preserving gates. Runtime
build4.299s and native ON→OFF1.912s were already quick. Actual deployment
receipts record11,538,720B game/10,380B runtime transport, not precompression
payload sizes. Next workflow review18:16 UTC.

**Actor U16 physical trial, 2026-11-07 17:49 UTC:** Guarded
retention173902 selected only oldest game6f76 and runtime81ed. Game deploy
173920 published c66549022e0323f5ccb0df1ae1d7b7b1b9f6c1ee708f6592ebb31f1fbd9718d4
from481911 (11,538,720B transport /84,588,034B reconstructed); runtime
ca9189e51e2f5e05231560163e0f74e3cd06f2da3e1ff6898145a28bdf317e9a
from110d (10,380B transport /469,073B reconstructed). Audio-on Kalebo pan
174024 (medium terrain, actor U16) had moving windows29.5/29.4/29.6 vs the
different-build160156 baseline29.4/29.8/29.8; actual60.0125Hz,21 cumulative
audio underruns/0 drops, peak471,687,168B/failcnt0. No useful improvement
shown; cross-build comparison cannot isolate causation. The Rust prototype and
local/host experiment forwarding were removed; deployed c665 still contains it
default-off until the next justified game build. The deployed runtime retains
its unused client option; source compatibility recognizes its exact extra code
only for requests that omit the option, avoiding a runtime rebuild. Focused
compatibility harness182754 passed9/9, including the exact frozen standard
client with the saved Gaspar request. No data recheck or new profiling. Image moved
zero-copy163655→174024, and guarded174730 removed only image-free163655.
Current SD2 runtime image is `/mnt/sdcard/rerac/lab/runs/20261107T174024Z-device-game-92ff3e074c36/runtime.squashfs`;
game backups481911/77664, runtime backups110d/c5f.

**Exact actor U16 local screen, 2026-11-07 17:27 UTC:** Unlike already
compacted world meshes, ordinary actor material groups still use U32 indices.
Default-off prototype narrows only final merged groups with all indices <=65535
and even index count; odd lengths, oversized and empty meshes keep U32. It
preserves logical count, indices, attributes and ordering, avoiding allocator
alignment/padded-draw issues. Focused boundary test passed; audio-configured
Kalebo frame900 capture172425 was pixel-identical to153805 with matching actor
LOD summaries. A startup marker proves at least one mesh was created U16, not
that it is visible. Same-candidate moving pan ON172721/OFF172802 measured
283.13/276.28 native FPS (+2.48%), actual60.051/59.988Hz; actor counts and
world selections near-matched. Hardware gain was then unproven. Typed bounded
device option focused forwarding checks passed3/3 in173055. ARM game173145
batches the pending terrain policy and passed; PGO warning set151→154, with
new hash mismatch in build_render_parts (36,282,383 discarded counts) and
two zero-count closure/vtable warnings; existing warnings/counts unchanged.
Mesh construction can occur at startup/first use, so a direct gain attribution
needs same-binary comparison. The later physical screen did not show a useful
gain, and the prototype was removed as recorded above. Metal meshes stayed U32.

**Workflow-only review, 2026-11-07 17:16 UTC:** Completed receipts since 16:46
record161.065s compilation and310.790s rendering; other elapsed time includes
implementation/review and is not established idle. The shortened 600–780
route171222 repeated the already-recorded death in100107, wasting40.271s;
search prior route outcomes before another scout. The longer scout was new;
canceling its device run avoided further waste. Existing native-pair handoffs
were ~1.9s; visual-gate gaps include needed review. Explicitly specify terrain
LOD on physical requests until queued auto policy reaches deployed game;
batching that policy avoids a standalone~84.6MB reconstruction. Next
workflow-only review17:46 UTC.

**Kalebo early actor LOD local rejection, 2026-11-07 17:19 UTC:** Default-off
local prototype selected the existing smaller low mesh beyond 32 units for
eligible nonhero level16 actors, preserving sentinel, missing/equal-cost meshes,
current class swaps, culling and game state. Focused guard test passed; audio-
configured native frame900 171536 vs153805 had no selection marker, identical
high/low counts and identical pixels. The guarded path did not activate here;
prototype and native forwarding removed, frozen candidate retained. No timed
pair, ARM/device run, new profiling or data recheck. Native scripts that moved
forward from tick600 fell and respawned at tick882 even when released at780:
scouts171003/171222 are not clean traversal benchmarks, and were not sent to
the device. Current SD2 image, releases and backups remain as below.

**Medium terrain preset policy tests, 2026-11-07 16:57 UTC:** Focused Rust
`terrain_policy_resolves_each_level_and_preserves_overrides` passed1/1, and
focused planet-policy capture-audit harness165730 passed1/1 after adding
levels09/16. Source policy remains queued for the next justified game build;
deployed481911 still needs explicit terrain_lod1 override on those planets.
No device build, data recheck or new profiling.

**Kalebo retail LOD2 local rejection, 2026-11-07 17:05 UTC:** Focused
fallback/compactor tests passed2/2; ON frame170044 retained major scene,
changed5,531 pixels vs medium frame153805, and compacted to35,112 vertices
with0 fallback. Same-candidate/audio-configured ON170346/OFF170427 moving
selected means155,476/157,157.5 (−1.07%), native283.52/286.45FPS, ~60Hz.
It missed3% work gate and regressed locally. Prototype and native forwarding
removed; frozen runs preserve evidence. No ARM/device/data recheck/profiling.

**Kalebo retail LOD2 local screen queued, 2026-11-07 17:00 UTC:** User accepts
playable fidelity tradeoffs; Kalebo medium-U16 sample29.4/29.8/29.8 is within
0.6FPS. Default-OFF native-only scope tests fixed retail LOD2 on level16,
falling back per fragment to LOD1 then LOD0, with compact U16 only if every
fragment has LOD2. LOD2 has ~9% fewer total terrain triangles than LOD1, so
upside may be small and near-floor quality risk real. Focused fallback tests,
frame900 view and conditional same-candidate timing queued; no device/build
or data recheck/new profiling.

**Gaspar/Kalebo medium terrain preset queued, 2026-11-07 16:55 UTC:** Source
extends opt-in planet-performance automatic LOD1 to levels09/16, preserving
explicit0/1 and existing per-fragment fallback/compact U16. Both had positive
audio-on moving physical screens (Gaspar163655 and Kalebo160156) and two
coherent native views, not whole-level quality proof. Focused policy/audit
tests queued; defer game publication until another justified build to avoid a
standalone84.6MB SD2 reconstruction. Existing deployed481911 still requires
explicit terrain_lod1=true on these levels. During the interim, physical
requests against deployed481911 must specify terrain_lod1 true or false
explicitly so the updated host audit does not assume the pending auto policy.

**Gaspar particle-prefix local rejection, 2026-11-07 16:52 UTC:** Focused
fallback test passed; ON frame164726 activated prepared-prefix path and was
pixel-identical to143020. Same-candidate audio-configured 15s ON165023 vs
OFF165058 measured275.66/280.82 native FPS (−1.8%), ~60Hz, ordinary selection
counts near-equal. It missed the predeclared ≥2% gain gate; prototype and
native forwarding removed, frozen runs preserve evidence. No ARM/device/data
check/new profiling.

**Workflow-only review, 2026-11-07 16:46 UTC:** Prepare exact retention and
benchmark commands during ARM compilation: build162748→retention receipt
121.532s, publication→benchmark request73.803s include warning review/guards/
setup; recoverable shares unknown. Prepare gated native capture/timed/opposite
view commands together; capture→timed ON106.212s, timed OFF→opposite ON77.558s
include review, pair handoffs~1.91s. Runtime-only reuse and one accepted game
publication were appropriate; no proof another publication was avoidable.
Correct actual transport for163527 is5,958,028B (device-result), reconstruction
84,587,386B. Next workflow review17:16 UTC.

**Gaspar exact particle-prefix local experiment, 2026-11-07 16:42 UTC:**
Existing ordinary logs show particle meshes often submit more capacity quads
than occupied; unused vertices still execute shader count fetch. Root added a
default-OFF level09 prototype with distinct normal/additive mesh buckets and a
render-world index count derived from the prepared sprite texture snapshot;
missing/invalid snapshot falls back to full capacity, A/B order unchanged.
Focused fallback test and native frame900 ON vs143020 are queued, followed
conditionally by same-candidate timed pair. No device build, new counters/
profiling, or data recheck. Benefit unproven; prior bucket shrinking yielded
only~0.128FPS, so do not infer a large gain.

**Gaspar medium terrain U16 physical screen, 2026-11-07 16:40 UTC:** ARM
build162748 matched154616 PGO warnings. Guard163505 removed only old game8fc;
delta163527 published game
`481911370377bd30b6e1a36a5e6502e5250a8649b3206a5df5a9d55615e2b057`,
actual transport5,958,028B / target reconstruction84,587,386B. With audio/192p,
simplifier, terrain LOD1+U16, fresh0, guard0, run163655 moving windows
29.4/30.2/31.4 vs144655 LOD0 29.2/29.3/30.8; actual60.028Hz, audio14
underruns/0 drops, peak463,572,992B/failcnt0. Zero LOD0 fallbacks, terrain
58,851→14,420 vertices; two native views coherent with detail changes. One
moving window remains below30 and comparisons span builds. Image moved
zero-copy161018→163655; guard164014 removed only image-free161018. Current
image `/mnt/sdcard/rerac/lab/runs/20261107T163655Z-device-game-844ddfbe2c41/runtime.squashfs`.
Current game481911/runtime110d. No data recheck/new profiling.

**Gaspar medium terrain U16 physical trial queued, 2026-11-07 16:27 UTC:**
Frame975 ON162514/OFF162553 differed30,614/307,200 pixels; root viewed both,
central wall/route/major structures coherent with detail changes. Together
with frame900 and−13.85% selected work, one audio-on device comparison vs
144655 is authorized; native FPS−1.65% is mixed and not a hardware result.
One ARM game build/delta, existing runtime110d, SD2 zero-copy image; no
runtime build/data recheck/new profiling.

**Gaspar medium terrain U16 local timing, 2026-11-07 16:24 UTC:** Same
candidate/audio/simplifier ON162249 vs OFF162323 selected-index means
78,978.5/91,683 (−13.85%), native273.91/278.51FPS (−1.65%), both~60Hz.
ON medium compacts58,851→14,420 vertices, 0 fallbacks. Work gate passed but
native timing is mixed; opposite frame975 visual pair queued before any
device decision. No data check/new profiling.

**Gaspar medium terrain U16 local visual, 2026-11-07 16:21 UTC:** Focused
compactor test1/1; ON frame900 run161901 compacted58,851→14,420 vertices /
30,342 indices, 0 LOD0 fallbacks. It differed29,857/307,200 pixels vs LOD0
143020; root viewed both, wall/route/main structures coherent with terrain
detail changes. Audio configured. Same-candidate 15s ON/OFF timing is queued;
no device/build/data check/new profiling.

**Workflow-only review, 2026-11-07 16:16 UTC:** Prepare and chain both device
commands through existing cleanup gates: Gaspar result→Kalebo request252.475s,
cleanup→request121.691s include setup, recoverable share unknown. Prepare
conditional physical command during native screen: spark local result→device
request205.961s included necessary count/image review; game publication→first
device request130.512s. Keep quality/cleanup gates. Report actual transport
from device-result separately from reconstructed bytes; delta-plan payload
before archive compression is not necessarily actual transfer. Bundling avoided
one game build/reconstruction; next workflow review16:46 UTC.

**Gaspar medium terrain U16 local screen queued, 2026-11-07 16:16 UTC:**
Source extends exact existing medium-list compaction to explicitly selected
Gaspar LOD1, requiring all fragments have LOD1. Normal preset remains LOD0.
Earlier neutral Gaspar LOD1 screens used the original58,851-vertex/U32 mesh;
this combined compact-U16 case has not been screened. Focused test and one
audio-configured frame900 ON against143020 are queued, with same-candidate
timing prepared pending visual review. No device/data check/new profiling.

**Gaspar distant sparks physical screen, 2026-11-07 16:14 UTC:** No-build
game77664/runtime110d run161018 reduced additive sprite means107.1→65.6
(−38.7%) vs144655; normal means172.5→168.8 (−2.1%) over existing summaries.
Moving FPS30.3/28.2/30.4 vs29.2/29.3/30.8: mixed with worse middle window,
not a sustained gain; leave option OFF. Actual60.012Hz, audio16 underruns/
0 drops, peak463,802,368B/failcnt0. Image moved zero-copy160156→161018;
guard161419 removed only image-free160156. Current image:
`/mnt/sdcard/rerac/lab/runs/20261107T161018Z-device-game-b2aac82bf475/runtime.squashfs`.
No build, data recheck or new profiling.

**Gaspar distant sparks local screen, 2026-11-07 16:10 UTC:** No-build
ON160617 vs OFF143348, same frozen candidate/audio/simplifier/U16 settings:
existing additive-sprite means fell49.5%,44.1%,47.7% across tick300–600,
600–900,900–1200; normal means within~1.1%, native278.99/277.21FPS ~60Hz.
Root viewed both end captures; main wall/route coherent, particle effect
change is intentional. One no-build audio-on physical trial vs144655 is
authorized; environment flag is not an actual-work marker. No data recheck or
new profiling/counters.

**Gaspar distant sparks no-build screen, 2026-11-07 16:05 UTC:** Existing
opt-in RC_REDUCE_DISTANT_SPARKS can omit a stable subset of distant additive
child sprites while preserving simulation/audio; Gaspar meteor bursts may use
the path, but existing logs do not prove eligible counts. One native ON run is
queued against saved143348 OFF/candidate143020, using preexisting per-60 sprite
summaries aligned by game tick. Require meaningful (~20%) additive reduction
and coherent effects; environment flag alone is not proof of work. No build,
device/data check/new profiling or counters.

**Kalebo medium terrain U16 physical screen, 2026-11-07 16:04 UTC:** On game
77664/runtime110d, run160156 with explicit LOD1, compact U16, simplifier,
guarded hold, fresh1 and audio/192p pan produced moving29.4/29.8/29.8 vs
135043 LOD0 27.8/28.0/28.0; actual60.012Hz, audio19 underruns/0 drops,
peak484,438,016B/failcnt0. LOD1 narrowed140,964→37,605 vertices/86,490
indices with zero fallback; two reviewed native views coherent with detail
changes. Directional cross-build comparison, still below30 in these windows.
Image moved zero-copy155541→160156; guard160442 removed only image-free155541.
Current image:
`/mnt/sdcard/rerac/lab/runs/20261107T160156Z-device-game-4d5946d88593/runtime.squashfs`.
No data recheck/new profiling.

**Gaspar guarded hold physical rejection, 2026-11-07 16:02 UTC:** Build154616
matched previous PGO warning set. Guard155233 removed only old b7b game;
delta155315 published game
`77664de39d4421b7396704ed8b32a9c1c2660aae1beddee828731211c64d1259`
from6f76, 5,152,185B transported /84,587,514B reconstructed. Gaspar run155541
guard ON, simplifier/U16/fresh0/audio pan gave29.0/28.8/28.9 vs144655 OFF
29.2/29.3/30.8; actual60.001Hz, audio18 underruns/0 drops, peak460,001,280B /
failcnt0. Guard marker active but results regressed: leave Gaspar hold OFF.
Image moved zero-copy151507→155541; guard155954 removed only image-free151507.
Kalebo LOD1+U16 run160156 is live, reusing155541. No data recheck/profiling.

**Workflow-only review, 2026-11-07 15:46 UTC:** Prepare complete conditional
timed+visual sequences in first ticket while keeping necessary review gates;
sparse capture→timed ON153.893s, Gaspar timed pair→visual112.594s, Kalebo
equivalents65.781s/86.497s include review, recoverable shares unknown. Keep
accepted changes bundled: current Gaspar+Kalebo bundle avoids one~84.6MB game
reconstruction and ARM build vs separate publications; existing runtime needs
no rebuild. Note simulated refresh applies performance lane, not capture lane;
Gaspar views remain useful image evidence, no repeat. Next review16:16 UTC.

**Gaspar hold / Kalebo medium-U16 bundle queued, 2026-11-07 15:45 UTC:**
Kalebo opposite frame975 ON154308/OFF154347 changed61,393/307,200 pixels;
root viewed both and bridge/route/major buildings coherent. With prior frame900
and −12% local selected work, bounded device screen warranted. One ARM game
build/delta and sequential audio-on screens authorized: Gaspar guarded hold
vs144655 (29.2/29.3/30.8), then Kalebo LOD1+U16 vs135043 (27.8/28/28).
Existing runtime110d supports both flags; no runtime build or data recheck.

**Kalebo medium terrain U16 local timing, 2026-11-07 15:42 UTC:** Same
candidate153030/audio/simplifier ON154023 vs LOD0 OFF154103 selected means
156,153/177,373 (−12.0%), native289.56/282.28FPS, ~60Hz; ON medium U16
37,605 vertices,0 fallbacks. Frame900 root-reviewed coherent with detail
changes; opposite frame975 pair queued. Source now permits existing
planet-performance preset to compact explicitly selected Kalebo LOD1 (normal
level16 preset still selects LOD0). If second view acceptable, bundle with
Gaspar guarded-hold device trial. No device/data check/new profiling.

**Kalebo medium terrain U16 local visual, 2026-11-07 15:39 UTC:** Frame900
ON153805/OFF153842 on candidate153030 with simplifier/audio/U16 retained:
LOD1 compacts140,964→37,605 vertices/86,490 indices with0 LOD0 fallbacks.
Images differed61,917/307,200 pixels; root viewed both and bridge, route and
buildings remained coherent. This is a detail change and one view, not
whole-level acceptance. Same-candidate 15s moving pair is authorized; no
device/ARM build/data recheck/new profiling.

**Gaspar guarded hold frame, 2026-11-07 15:36 UTC:** ON153454/OFF153533
frame975 captures matched exactly, hold marker ON, audio configured. Capture
lane did not apply simulated refresh (it applies only in performance mode),
so this is one-view quality evidence, not paced/motion or device proof. Paced
pair153030/153228 achieved only~50.25 actualHz, though reuse/work gate passed.
Opt-in level09 hold remains undeployed. Kalebo medium-LOD U16 local screen is
next; bundle only locally accepted changes into a later device build.

**Gaspar guarded hold paced local screen, 2026-11-07 15:34 UTC:** Same-candidate
ON153030/OFF153228 with simplifier/U16/fresh0/audio and simulated30Hz had
moving tie reuse30/60 vs0/60 and selected means101,465/94,258 (+7.6%). Native
FPS16.75 and actual game~50.25Hz in both: eligibility evidence only, NOT
normal-speed or physical performance. Hold marker/audits passed; frame975
ON/OFF pair is queued for visual review. No device build/data recheck/profiling.

**Gaspar hold / Kalebo medium terrain local screens, 2026-11-07 15:31 UTC:**
Separate undeployed scope edits allow existing explicit one-frame guarded tie
hold on level09 (unchanged safety bounds), and explicit Kalebo LOD1 terrain
U16 compaction only with all medium lists available. Gaspar paced native
ON/OFF is queued first with simplifier/U16/fresh0/audio, requiring ≥20/60 tie
reuse and ≤15% index inflation. Kalebo medium-U16 is a new combination (older
neutral LOD1 runs used wide/uncompacted terrain), not yet tested. No device
action/data recheck/new profiling.

**Sparse many-row local rejection, 2026-11-07 15:27 UTC:** Focused tests2/2,
ON capture152003 pixel-identical to143020 and >8-row marker active. Same
candidate/audio-configured Gaspar pan ON152437/OFF152512 wrote4,743,600/
4,905,056B across first six sparse summaries (−3.3%, below25% gate); native
278.83/274.93FPS ~60Hz. The large device spike did not reproduce locally, so
its cause remains unknown. Prototype and native forwarding removed; frozen
run archives retain evidence. No ARM/device action/data check/new profiling.

**Quartu guarded hold physical screen, 2026-11-07 15:18 UTC:** Game build
150654 had identical PGO warning set to143946; guard151311 removed only old
game1b28. Delta151337 published
`6f76c14d4717b059f9e37b4cc5e12e5ac318df858c52e32d718defc8257eb103`,
25,438B transport /84,587,386B reconstruction. Audio-on fresh1/simplifier/
terrain U16 run151507 with guarded hold produced moving30.2/30.4/31.2 vs
140524 29.6/30.1/30.3; actual60.026Hz, audio20 underruns/0 drops, peak
492,384,256B/failcnt0. Tie cache reused30/60 in early moving samples; one
frame975 comparison was identical. This meets >30 in three sampled moving
windows on one route, not entire-level or temporal quality acceptance; hold and
simplifier remain opt-in, target_met=false exploratory. Image moved zero-copy
150007→151507; guard151758 removed only image-free150007. Current image:
`/mnt/sdcard/rerac/lab/runs/20261107T151507Z-device-game-555fa845239f/runtime.squashfs`.
Runtime110d; no data recheck/new profiling. Separate sparse-row experiment is
NOT in deployed game6f76.

**Workflow-only review, 2026-11-07 15:16 UTC:** `benchmark_command.py --run`
must run on the host (it launches Podman); deploy runs in rerac-dev. The
wrong-container invocation failed before device access, recovery time unknown.
Preassemble executable benchmark command: Gaspar deploy→request30.708s vs
Quartu80.710s, including setup. Automatic native boundaries ~1.9s. Count SD
reconstruction, not merely transfer: game deploys144615 and151337 each wrote
84,587,386B reconstructed despite151337 transferring only25,438B. Bundle
already-ready accepted changes; do not delay ready work for speculative ideas.
Next review15:46 UTC.

**Sparse many-row upload local prototype, 2026-11-07 15:14 UTC:** Existing
Gaspar logs showed ~33–36MB sparse texture writes in an early60-frame window
vs~2.6–2.9MB next; cause unknown. New default-off local prototype keeps
existing≤8-row behavior and permits9–32 rows only if combined spans≤25% of
payload, otherwise same full upload. Initialization/resize, exact hint base,
2MiB snapshot cap and dense fallback remain. A once-only activation marker is
emitted only when >8 rows are actually selected. Focused reconstruction/
fallback tests and one existing-summary local pair are pending after current
device work; no profiling/new counters/data recheck. It is NOT in candidate150654.

**Quartu guarded hold visual and device trial, 2026-11-07 15:06 UTC:**
Paced frame975 ON150351/OFF150431 on candidate145442 were pixel-identical;
hold marker ON, audio configured. Earlier timed pair reused30/60 tie
decisions at+12.17% selected-index work. One game build/delta and single
audio-on device run vs140524 are authorized; existing runtime forwards the
opt-in switch, no runtime build. One frame is not a whole-level/temporal quality
guarantee. No data recheck/new profiling.

**Gaspar parallel poses physical rejection, 2026-11-07 15:03 UTC:** Same
game8fc/runtime110d, audio/192p/simplifier/U16/fresh0 as144655, run150007
added parallel poses. Moving bins28.8/28.9/29.2 vs29.2/29.3/30.8, actual
59.997Hz, audio17 underruns/0 drops, peak465,956,864B/failcnt0. Parallel
workers activated, but performance regressed; leave OFF for this combination,
no repeat. Image moved zero-copy144655→150007; guard150243 removed only
image-free144655. Current image:
`/mnt/sdcard/rerac/lab/runs/20261107T150007Z-device-game-71a8b2ce27bc/runtime.squashfs`.
No build/device data recheck/new profiling.

**Quartu guarded-hold local screen and Gaspar parallel trial, 2026-11-07
14:58 UTC:** Paced30Hz same-candidate Quartu ON145442/OFF145649 retained
simplifier/audio/U16. ON reused30/60 moving tie decisions vs0/60; selected
means157,877/140,747 (+12.17%, under15% screen), actual~60Hz, native16.76FPS
both under paced stress. Further same-tick visual quality screen is pending.
No new profiling/counters/data check. Separately, no-build Gaspar parallel-pose
trial is authorized against same-game144655, with only parallel_poses ON and
all simplifier/U16/audio/fresh0 settings retained; no extra OFF rerun.

**Quartu guarded prop hold local screen queued, 2026-11-07 14:51 UTC:**
Source extends existing Kalebo-only one-frame guarded tie hold eligibility to
level15, with exact existing safety bounds and explicit switch; not deployed.
Paced30Hz native ON/OFF with simplifier/U16/audio is queued, using existing
per-60 cache and selected-index summaries. Require meaningful reuse and at most
15% selected-index inflation before two-view quality screen/device consideration.
No profiling/new counters/data recheck.

**Gaspar simplifier physical screen, 2026-11-07 14:50 UTC:** Game deploy
144615 published8fc3136e… from b7b (951,639B transport); runtime deploy144553
published110d082c… from c5f (33,253B transport). Guard144533 removed only old
game6e84/runtime a47d. Gaspar09 run144655 with terrain U16, prop simplifier,
fresh0, audio/192p pan produced moving29.2/29.3/30.8 vs125831 27.0/28.3/28.8,
actual60.022Hz, audio17 underruns/0 drops, peak459,091,968B/failcnt0. This
cross-build comparison is directional and two windows remain below30; two
reviewed local views had coherent wall/route with prop detail changes. Image
moved zero-copy142548→144655; guard145008 removed only image-free142548.
Current image: `/mnt/sdcard/rerac/lab/runs/20261107T144655Z-device-game-1c084ac390a6/runtime.squashfs`.
Current game8fc/runtime110d; no data recheck/new profiling. Separate local
Quartu guarded-hold scope edit is NOT in this deployed game.

**Workflow-only review, 2026-11-07 14:46 UTC:** Runtime-only shared/packed
trials together reconstructed937,221B, with no game rewrites or image copies.
Prepare exact retention/publication/benchmark commands during ARM compilation;
recent ARM completion→retention33.050s, runtime→benchmark45.950s/65.640s
include setup, recoverable shares unknown. Prepare both visual views and
timed pair together while retaining decision gates; Gaspar capture→timed ON
88.164s, timed OFF→opposite capture61.851s include review. Pair boundaries
~1.92s. Receipt correction: packed runtime deploy142441 used a47d as delta
base and transported33,242B, reconstructed468,755B. Next review15:16 UTC.

**Gaspar simplifier trial queued, 2026-11-07 14:38 UTC:** Frame975 ON143557/
OFF143636 changed17,161/307,200 pixels; root viewed both, major wall/route
coherent with small detail changes. Together with frame900 and −16.17% selected
indices this supports a bounded device screen. Source extends explicit
prop_simplify to level09 in game/client/device/benchmark; prior-runtime
compatibility accepted only when simplifier absent. Focused checks, one small
runtime build and one game build/deltas plus audio-on Gaspar comparison vs
125831 (fresh0, prop U16, terrain LOD0) are authorized. No data checks/new
profiling; visual evidence covers only two views.

**Gaspar simplifier moving local screen, 2026-11-07 14:35 UTC:** Same native
candidate143020/audio-configured ON143348 vs OFF143423 selected means
102,700/122,508 (−16.17%), native277.21/279.33 FPS at~60Hz; ON marker active.
Initial frame900 review kept wall/route coherent, with detail changes. Opposite
frame975 pair queued before deciding a device trial. No ARM build/device/data
check/new profiling.

**Gaspar simplifier local visual, 2026-11-07 14:33 UTC:** Focused grouping
test1/1; frame900 ON143020 vs OFF123014 changed27,449/307,200 pixels; root
viewed both and central wall, major structures and route remain coherent.
Detail changes visible; only one view, no whole-level quality claim. Simplifier
marker active, audio WAV/async configured. Prepared same-candidate 15s serial
pair is authorized; require substantial selected-work reduction before device
trial. No ARM build/device write/data check/new profiling.

**Gaspar simplifier local screen queued, 2026-11-07 14:29 UTC:** Source now
permits existing bounded simplifier explicitly on level09 in the native lane;
device client/host guards remain limited to15/16 until a local screen passes.
Focused grouping test and audio-configured frame900 capture are queued against
123014 with terrain U16 and fresh0 unchanged. Inspect central wall/route before
timing; simplifier can change visible edges and collision remains original.
No game build/device write/data recheck/new profiling.

**Quartu packed terrain physical screen, 2026-11-07 14:28 UTC:** Runtime
deploy142441 published c5f5028e… from a47d, 33,242B transport; guard142419
removed only old5ac60 runtime. Same game b7b/audio/fresh1/simplifier/pan as
140524 with packed terrain ON and shared slabs OFF, run142548 produced moving
29.7/30.2/30.1 vs29.6/30.1/30.3, actual60.0158Hz, audio21 underruns/0 drops,
peak505,090,048B/failcnt0. Packed marker appeared; device result neutral and
first moving window below30, so keep opt-in and do not claim target met.
Image moved zero-copy141824→142548; guard142840 removed only image-free141824.
Current image: `/mnt/sdcard/rerac/lab/runs/20261107T142548Z-device-game-c9d1d38e9b03/runtime.squashfs`.
No game build/data recheck/profiling.

**Quartu packed terrain runtime-only trial queued, 2026-11-07 14:23 UTC:**
Current game b7b includes the opt-in packed terrain shader/layout from local
prototype; no game build needed. Source adds explicit Quartu-only typed
`packed_tfrag` forwarding and equivalent predecessor handling. Focused harness,
one small runtime delta and one audio-on Quartu moving comparison vs140524
(29.6/30.1/30.3, simplifier ON, shared slabs OFF) are authorized. Current
image141824; data provenance reused, no profiling/data checks.

**Shared slabs physical rejection, 2026-11-07 14:21 UTC:** Runtime deploy
141736 published 81ed0cfc… from a47d (32,953B transport); guard141718 removed
only old runtime36ca. Kalebo run141824 with shared slabs+fresh1/simplifier/
terrain U16/audio activated threshold268,435,456 but collapsed to moving
10.8/12.1/14.4 FPS vs135043 27.8/28.0/28.0; actual rate32.45Hz (device
telemetry35.67Hz), audio123 underruns/0 drops, peak518,365,184B/failcnt0.
Reject shared slabs; runtime option remains explicit OFF by default. Native
305.95 vs278.18 had mispredicted Mali. No repeat. Image moved zero-copy
140524→141824; guard142107 removed only image-free140524. Current image:
`/mnt/sdcard/rerac/lab/runs/20261107T141824Z-device-game-d45a2ce03ca9/runtime.squashfs`.
Current game b7b78e61…, runtime81ed0cfc…; no data recheck/new profiling.

**Workflow-only review, 2026-11-07 14:16 UTC:** Prepare exact guarded
retention→runtime/game publication commands while ARM compiles; retention
receipt→runtime deployment request84.609s and runtime publish→game request
23.700s include necessary preparation, recoverable shares unknown. Game
publish→benchmark request improved to29.990s vs prior170.861s. Runtime-only
build141654 took4.164s vs prior ARM309.541s and avoids84.6MB reconstruction.
Automatic pair boundaries1.891s/1.881s. Preserve focused checks and visual
gate, no extra data checks. Next workflow review14:46 UTC.

**Shared slabs + fresh indices local screen, 2026-11-07 14:13 UTC:** Kalebo
audio-configured same-candidate ON141123/OFF141204 with simplifier, terrain
U16 and fresh indices produced305.95/278.18 native FPS at~60Hz and selected
means177,774/177,653.5. Existing allocation threshold was268,435,456 vs0,
confirming switch. Older device history showed severe shared-buffer stalls;
this changed combination retains dedicated fresh world indices and remains
uncertain on Mali. Source adds explicit guarded typed runtime option requiring
fresh=1, plus equivalent-old-client handling. Focused harness, runtime-only
delta and one Kalebo physical screen vs135043 are authorized; no game build,
profiling or data recheck.

**Quartu simplifier physical screen, 2026-11-07 14:09 UTC:** Focused harness
2/2 and Rust1/1 passed. Runtime deploy140412 published a47d398f… from5ac60
(32,716B transported); game deploy140438 published b7b78e61… from1b28
(9,310,250B transported); guard140247 removed only old runtime1d4f and game
581f. Run140524 with prop simplifier+terrain U16/fresh1/audio achieved moving
29.6/30.1/30.3 vs132525 27.6/28.2/28.2, actual60.0075Hz, audio19 underruns/
0 drops, peak488,656,896B/failcnt0. One moving window remains below30 and this
is one route, not full-level proof. Image moved zero-copy135043→140524; guard
140907 removed only image-free135043. Current image:
`/mnt/sdcard/rerac/lab/runs/20261107T140524Z-device-game-4bb652d95cb2/runtime.squashfs`.
Current game b7b78e61…, backups1b28/6e84; runtime a47d398f…, backups5ac60/
36ca. Simplification remains explicit opt-in. No data recheck/new profiling.

**Quartu simplifier physical trial queued, 2026-11-07 13:55 UTC:** Source
extends optional existing simplifier to level15 and permits explicit request in
client, game_device and benchmark_command, preserving default OFF. Quartu two
local views were coherent with detail changes and selected indices fell20.9%;
Kalebo combination gained directionally. Focused harness/Rust checks, one small
runtime build and one game build/delta plus a single audio-on Quartu benchmark
vs132525 are authorized. Packed terrain remains default OFF. Do not demand a
prop-split marker when simplification makes its oversized batch fit U16. No
data recheck/new profiling.

**Kalebo simplifier + terrain U16 physical screen, 2026-11-07 13:54 UTC:**
No-build game1b28/runtime5ac60 run135043 with regular prop simplification,
terrain U16, fresh1, audio and same pan as125457 produced moving bins
27.8/28.0/28.0 vs25.9/26.3/26.3; actual60.022Hz, audio18 underruns/0 drops,
peak515,923,968B/failcnt0. Both optimization markers active; cross-build
comparison is directional, still below30. Image moved zero-copy132525→135043;
guard135359 removed only image-free132525. Current image:
`/mnt/sdcard/rerac/lab/runs/20261107T135043Z-device-game-59b19b40e803/runtime.squashfs`.
No game publish, data check or new profiling.

**Quartu simplifier opposite-pan and Kalebo combination, 2026-11-07 13:49
UTC:** Frame975 ON134704/OFF134743 differed25,548/307,200 pixels; root viewed
both, major factory/route coherent with small visible detail changes. Together
with frame900 and −20.9% selected indices, this supports a bounded eventual
Quartu physical trial; changes not proof of whole-level visual quality. In the
meantime, same existing device game1b28/runtime5ac60 Kalebo simplifier+terrain
U16 trial is authorized against125457, audio on/fresh1; no game publication.
No data rechecks/profiling.

**Workflow-only review, 2026-11-07 13:46 UTC:** State OFF semantics explicitly
in pair tickets: native_pair unsets the switch; this equals0 for default-off
packed terrain, but not an auto-enabled switch. Packed ON→manual OFF42.222s vs
automatic simplifier pair1.854s suggests up to40.368s handoff opportunity,
not proven causal savings. Prepare timed pair while capture builds, preserving
the visual gate; packed capture→timed ON111.289s, simplifier74.591s include
review, recoverable shares unknown. Prepare complete device command during ARM
build; deploy132224→benchmark request132525 took170.861s including setup.
No broad checks/data scans; next workflow review14:16 UTC.

**Quartu prop simplifier local screen, 2026-11-07 13:46 UTC:** Grouping test
passed1/1; audio-configured frame900 ON134117 vs OFF130434 changed24,346 /
307,200 pixels, with factory, route and hero coherent on root inspection.
Same-candidate 15s ON134431/OFF134512 selected-index means142,189/179,784
(−20.9%), native321.644/321.129 FPS ~60Hz, audio WAV/async; local FPS neutral.
Second opposite-pan frame975 ON/OFF capture queued before physical/quality
decision. Geometry simplification can change seams and triangles; this does not
prove whole-level visual quality. No ARM build/device publication/data recheck.

**Quartu prop simplifier local screen queued, 2026-11-07 13:40 UTC:** Existing
optional bounded meshoptimizer path is now allowed explicitly on level15 as
well as16, with per-instance/LOD/material subgroup handling unchanged. It
can remove/reorder triangles and alter seams; inspect factory/route visual
quality before a timed comparison or device action. A focused test and one
audio-configured frame900 ON capture against130434 are queued; prepare serial
ON/OFF timed commands during capture. Packed terrain remains OFF for this
screen; no game-data recheck/profiling.

**Quartu packed terrain local screen, 2026-11-07 13:38 UTC:** Optional baked
terrain format packs exact K/atlas bits into one u32, retaining float position,
float UV, color, indices and CPU selection; 36→28-byte vertex layout. Focused
packing test1/1 and native capture133141 passed, two activation markers and
0/307,200 pixels different vs130434. Same-candidate audio-configured 15s
ON133534/OFF133655 was321.593/321.461 native FPS at~60Hz; essentially neutral.
Keep experimental RC_EXPERIMENTAL_PACKED_TFRAG=1 (no preset auto), no evidence
of handheld gain and prior packed prop stride regressed on Rilgar. Consider
only with a later justified bundled build; no device publication/data recheck.

**Quartu terrain U16 physical screen, 2026-11-07 13:28 UTC:** On game1b28,
run132525 passed with prop split31,500+65,230 and terrain U16 split82,748
vertices. Moving bins27.6/28.2/28.2 vs125121 23.7/24.7/24.6; overall
later34.3/35.6/36.8, actual59.995Hz, audio25 underruns/0 drops, peak
510,574,592B/failcnt0. Same requested settings, cross-build comparison;
one route still below30. Image moved zero-copy125831→132525, guard132828 removed
only image-free125831. Current image is
`/mnt/sdcard/rerac/lab/runs/20261107T132525Z-device-game-d5340edae20a/runtime.squashfs`.
Current game1b28, backups6e84/581f, runtime5ac60.
Separate packed-vertex local experiment remains untested. No data recheck or
profiling.

**Quartu terrain candidate deployed, 2026-11-07 13:25 UTC:** Build131457
passed2/2 focused tests and had the exact same PGO warning set as123629.
Guard132125 removed only old d24f release. Delta deploy132224 published
game `1b28a37f84e3a4197c651a0cb8aeeb2b2e1612e5f5519ac356fbbdc7e4389077`,
1,596,360B transferred /84,585,378B reconstructed; 6e84/581f are backups.
Quartu matching physical run132525 is live using audio, fresh1, prop-U16=1;
current image source125831. A separate opt-in packed terrain vertex prototype
is being edited locally and is NOT in deployed1b28. No data recheck/profiling.

**Workflow-only review, 2026-11-07 13:16 UTC:** Tickets must specify effective
settings: omitted auto is distinct from explicit OFF. Quartu mismatched run
124733 consumed133.084s request→result; corrected launch followed94.883s later
including cleanup/preparation (recoverable portion unknown). Use existing
control activation/settings evidence in the ticket, no data rechecks. Prepare
timed ON/OFF commands with the capture ticket and chain serially after visual
acceptance; capture130434→ON130956 took203.968s, ON→OFF48.653s including
interpretation, recoverable share unknown. Report queued vs running accurately.
Next review13:46 UTC.

**Quartu terrain U16 local screen, 2026-11-07 13:13 UTC:** With prop split
ON, frame900 run130434 split LOD0 terrain into two U16 meshes/82,748 vertices
vs175,967 original and matched120258 exactly (0/307,200 pixels different).
Audio-configured native ON130956/OFF131123 measured319.06/317.84 FPS,
~60Hz, ordinary selected-index means180,532/179,880; local timing essentially
neutral. Source now queues level15 auto under opt-in planet preset; focused
tests, one combined ARM build/delta and one audio-on physical screen vs125121
are authorized. No device action/data recheck yet for this terrain change.

**Gaspar terrain U16 physical screen, 2026-11-07 13:00 UTC:** Game6e84
run125831 activated single U16 mesh (58,851→30,794 vertices), fresh=0,
prop-U16=1, audio-on192p pan. Moving bins27.0/28.3/28.8 vs081304
26.7/26.4/28.2; actual60.012Hz, audio17 underruns/0 drops, peak466,456,576B /
failcnt0. Cross-build comparison mixed/directional, still below30. Image moved
zero-copy125457→125831; guard130059 removed only image-free125457. Current
image is `/mnt/sdcard/rerac/lab/runs/20261107T125831Z-device-game-c4b39984c02a/runtime.squashfs`.
Current game6e84, backups581f/d24f; runtime5ac60. All three bundle screens
complete; no profiling/data rechecks.

**Kalebo terrain U16 physical screen, 2026-11-07 12:57 UTC:** Game6e84
run125457 activated two terrain meshes/68,251 total vertices; moving bins
25.9/26.3/26.3 vs035955 23.7/24.1/23.8, actual59.98Hz, audio21 underruns/
0 drops, peak513,982,464B/failcnt0. Cross-build comparison is directional;
still below30. Image moved zero-copy125121→125457; guard125735 removed only
image-free125121. Runtime5ac60. No profiling/data recheck.

**Quartu prop split physical screen, 2026-11-07 12:54 UTC:** Corrected
fresh=1 run125121 on game6e84 split31,500+65,230 vertices; moving bins
23.7/24.7/24.6 vs control103559 22.7/23.4/23.3, about60Hz, audio22
underruns/0 drops, peak543,096,832B/failcnt0. Positive directional comparison,
but build/PGO and policies co-vary; still below30. The earlier fresh=0 run
124733 is not a matched control. Image moved zero-copy124733→125121; guard
125434 removed only image-free124733. Kalebo125457 is live; then Gaspar.

**Quartu mismatched fresh-OFF physical screen, 2026-11-07 12:51 UTC:**
Game6e84 run124733 activated prop split31,500+65,230 but accidentally set
fresh=0, unlike control103559's auto-fresh ON. Moving bins20.7/21.6/21.6,
57.16 actual Hz, audio34 underruns/0 drops, peak522,354,688B/failcnt0. This is
not a matched result. Image moved zero-copy115505→124733; guarded cleanup125103
removed only image-free115505. Corrected fresh=1 run125121 is live; then
Kalebo035955 (fresh1/relevant1) and Gaspar081304 (fresh0/U16 props1) follow.
No data recheck/profiling.

**Workflow-only review, 2026-11-07 12:46 UTC:** Carry established U16 upload
alignment constraints into related implementation/test tickets; the failed
Kalebo build consumed83.276s compilation +10.994s launch, avoidable if known
constraint had been applied. Do not add broad checks. Prearrange automatic
serial ON/OFF timed commands with explicit OFF semantics: ON receipt→OFF render
took38.863s Kalebo and30.370s Gaspar including interpretation; recoverable
share unknown. Continue already-authorized device ticket through its endpoint;
retain image gate and zero-copy custody. Next review13:16 UTC.

**Combined physical candidate and Quartu terrain lead, 2026-11-07 12:48 UTC:**
Build123629 passed six focused tests; delta deploy124416 published game
`6e84997853c350b7bcdbadfa51a747cdf2b94d94a7cc35d4d59bf5cd6dfd6a95`, with
10,227,701B transport and84,585,378B reconstructed. Guard124331 removed only
old release b22; 581f/d24f are backups. Same PGO mismatch symbols as114410;
nine new no-profile Batch/iterator/grow glue functions. Three audio-on moving
planet screens are authorized sequentially. After the build, local Rust source
also enabled the existing ordered terrain U16 experiment explicitly for level15;
it is NOT in deployed6e84, and is awaiting a local screen after the device
tests. No dataset rechecks or profiling.

**Gaspar single-mesh terrain U16 local screen, 2026-11-07 12:35 UTC:**
Frame900 run123014 narrowed58,851→30,794 vertices/94,596 indices, matched
baseline080729 exactly and passed audit. Same-candidate audio-configured 15s
ON123251/OFF123354 was278.21/281.26 native FPS, ~60Hz, selected-index means
120,746/119,678. No demonstrated local gain; hardware effect unproven. Source
now queues level09 auto under opt-in preset with explicit0 override; one
combined ARM build and matching audio-on Quartu/Kalebo/Gaspar device screens
are authorized, using zero-copy SD2 runtime image. No data rechecks/profiling.

**Kalebo two-mesh terrain U16 local screen, 2026-11-07 12:28 UTC:** Padding
fix passed focused test; frame900 run122331 activated two meshes with68,251
vertices total, passed audit and matched fallback121550 exactly (0/307,200
pixels different). Same-candidate 15s ON122619/OFF122736:282.77/279.53 native
FPS, about60Hz, selected-index means220,339.5/220,485.5; audio WAV/async on.
One extra draw (82 vs81). Local results do not establish handheld FPS/audio.
Source now queues level16 preset auto for a combined future device build;
explicit0 disables, LOD1/non-baked/split-alpha remain unaffected, overflow
falls back. The auto-policy edit follows the local candidate. Source also
allows explicit level09 fixed LOD0 single-mesh screen, now queued locally.
No device action or data recheck.

**Kalebo two-mesh terrain alignment fix, 2026-11-07 12:23 UTC:** Focused
split tests passed3/3; local run122034 split into two U16 terrain meshes with
68,251 total vertices, but failed before capture: initial odd U16 index buffer
size violates COPY_BUFFER_ALIGNMENT. Source now pads only the Mesh upload,
leaving Source logical count unchanged, as the existing prop U16 path does.
Focused check and one local frame900 retry are queued; no timing result, ARM
build or device action. Do not treat the failed capture as a visual pass.

**Kalebo fixed-LOD0 terrain screen, 2026-11-07 12:19 UTC:** Five focused
terrain/prop tests passed121200. Local frame900 run121550 confirmed a single
U16 mesh overflows and retained original terrain; audio configured to WAV/async,
no physical performance claim. Source now has opt-in level16 experiment for at
most two ordered U16 meshes with shared-boundary vertices copied, unchanged
LOD0 triangles/material/visibility, single-pass only and original fallback.
Focused tests and an audio-configured native image/timing screen are queued;
no ARM build or device write. Current deployed game remains581f.

**Workflow-only review, 2026-11-07 12:16 UTC:** Continue preauthorized device
benchmark directly after publication; deploy receipt→benchmark request took
198.955s despite a prepared ticket, recoverable share unknown. Resolve exact
saved reference/settings before handoff or explicitly state none is known;
bound receipt search and use same-candidate OFF capture when needed. Obsolete
072157 is a timed run with sloppy simplifier, not a matching Kalebo capture.
Automatic native ON→OFF chaining took1.906s; capture→timed ON82.657s includes
visual review, so preserve that gate. Next review12:46 UTC.

**Quartu prop-batch U16 split local screen, 2026-11-07 12:08 UTC:** Source
experiment splits only the largest oversized fixed-prop batch at a whole-instance
boundary, one alpha-tested pass, retaining groups/order/materials and original
fallback. Focused split/overflow tests passed2/2 (120000). Run120258 split
96,730→31,500+65,230 vertices and was pixel-identical at frame900 to103142.
Same-candidate 15s moving native ON120619/OFF120700 gave315.68/312.35 FPS,
~60Hz, selected indices ~180,676/180,417, audio configured to WAV/async
(local capture is not handheld playback evidence). One extra draw; hardware
benefit remains unproven. Source now enables under the opt-in planet preset
for level15 with explicit experimental0 override; this policy edit follows the
local candidate and needs focused checking before the next bundled game build.
Native OFF comparisons must now specify RERAC_NATIVE_PROP_SPLIT_U16=0 when
the preset is enabled. No ARM build, device write, profiling or data recheck.

**Nebula terrain U16 physical screen, 2026-11-07 11:58 UTC:** Combined game
build114410 published as release581f73630fe4cf5141d74062d31eb331894cc35c7f37973ff8b0de3aabf022f9
by delta115122 from d24f, transferring9,961,801B and reconstructing84,573,602B.
Guard115044 removed only old game release a48923; d24f/b22 remain backups.
Same audio-on192p Nebula pan as control111131, run115505 produced moving bins
34.9/32.8/33.0 vs27.9/27.3/27.5 FPS; 34.38 overall /60.0002 actual Hz.
Terrain U16 marker reports229,888→58,142 vertices,127,260 indices, zero LOD1
fallbacks. Audio20 underruns/0 drops; peak514,146,304B/failcnt0. This is one
moving route, not whole-level proof; target_met=false as exploratory run.
Image moved zero-copy112804→115505; guarded cleanup115828 removed only
image-free112804. Current image:
`/mnt/sdcard/rerac/lab/runs/20261107T115505Z-device-game-4d2e0ff38b4b/runtime.squashfs`.
Game build uses same PGO mismatch symbols as101206; one new no-profile terrain
U16 construction function. Runtime remains5ac60, backups36ca/1d4f. No dataset
rechecks or profiling.

**Workflow-only review, 2026-11-07 11:46 UTC:** Prepare capture and serial
timed ON/OFF tickets together during capture, while retaining the visual gate;
capture receipt→ON render took119.945s and ON receipt→OFF render35.692s,
both including interpretation and preparation (recoverable share unknown).
Finish known scope/ownership edits before focused test handoff: the second
two-test run was justified by intervening changes; compilation13.39s, test
execution0.01s. Native compile84.685s was reused for both timed legs. Conditional
deployment/benchmark already prepared during ARM build. No game-code advice.
Next workflow review12:16 UTC.

**Nebula fixed-LOD1 terrain U16 local screen, 2026-11-07 11:42 UTC:**
Experimental exact compaction retains fixed LOD1 triangles and attributes;
level06 baked terrain with zero LOD0 fallbacks fits: 229,888→58,142 vertices,
127,260 U16 indices. Frame900 ON113623 vs OFF110547 is pixel-identical
(0/307,200 differing pixels). Focused compaction/fallback tests passed2/2.
Same native candidate audio-configured timed pan ON114023 vs OFF114131 yielded
349.05 vs342.26 FPS, 60 actual ticks/s; local WAV capture has no audio device
and is not handheld audio evidence. Ordinary sampled selected-index counts
vary slightly with timing. Source now activates only for level06 under the
opt-in planet-performance preset (or explicit experimental 1), baked fixed
LOD1, no fallback; explicit experimental 0 disables it and overflow retains
the original mesh. A combined ARM build is queued with pending preset changes;
compare physical audio-on moving route before claiming a device benefit. No
device publication, profiling or game-data recheck occurred for this screen.

**Nebula 160p physical screen, 2026-11-07 11:30 UTC:** Same game/runtime,
audio, cap200, fresh+U16+LOD1 and pan as 192p112150, changing only height to
160, run112804 produced moving bins27.8/28.0/28.0 vs27.9/28.3/27.7 at
192p; transition29.1 and held33.5/33.4, overall29.95 FPS /60.000 actual Hz.
Audio20 underruns/0 drops, peak551,395,328B/failcnt0. No meaningful gain;
retain192p. Image moved zero-copy112150→112804; guarded cleanup113045 removed
only image-free112150. Current image is
`/mnt/sdcard/rerac/lab/runs/20261107T112804Z-device-game-a0c32cf44490/runtime.squashfs`.
No game build, profiling or data recheck.

**Nebula cap200 physical screen, 2026-11-07 11:25 UTC:** Same game d24f /
runtime5ac60, fresh+U16+LOD1/audio/192p pan as uncapped OFF111131, numeric
cap200 ON112150 passed at30.096 overall FPS /60.026 actual Hz. First three
moving bins27.9/28.3/27.7 vs OFF27.9/27.3/27.5; transition28.8, held
33.8/34.2. The small mixed gain does not meet the moving target despite the
overall average. Audio19 underruns/0 drops, peak555,536,384B/failcnt0;
cap/cache/fresh/U16/LOD1 markers present,0 terrain fallbacks. Image moved
zero-copy111131→112150; guarded cleanup112513 removed only image-free111131.
Current image is `/mnt/sdcard/rerac/lab/runs/20261107T112150Z-device-game-dcf9e5cab225/runtime.squashfs`.
Cap remains
route-qualified experimental; do not claim whole-level visual quality or30FPS.
No game build, profiling or data recheck.

**Nebula cap200 local screen, 2026-11-07 11:21 UTC:** Cap200 frame900
111716 vs uncapped LOD1/fresh/U16 view110547 differed at1,858 pixels and
retained visible structures. Audio-on 15s run111927 averaged190,746 selected
indices over six post-tick300 summaries vs206,067 OFF110903 (−7.4%), with
native345.93 vs342.74 FPS. This missed the original10% work gate; root
explicitly chose one no-build physical comparison because the current moving
scene is within2–3 FPS of target and the view remained coherent. The device
request keeps fresh, U16, LOD1 and relevant-key caching explicit while swapping
the preset prop policy for numeric200; no data check or profiling.

**Nebula LOD1 preset and cap200 local screen, 2026-11-07 11:18 UTC:**
Opposite-pan frame975 LOD1 ON111508/OFF111548 passed audio-on audits; floor,
rails and structures remain coherent but172,422 pixels differ. Source adds
level06 LOD1 to the opt-in per-level terrain policy; focused Rust policy1/1
and combined marker/audio-replay harness2/2 passed (111700/111857). This is
not in deployed game d24f. Cap200 frame900 replay111716 preserved the sampled
scene, differing from uncapped LOD1 by1,858 pixels; its audio-on moving-work
screen against OFF110903 is queued. No game publication/profiling/data check.

**Workflow-only review, 2026-11-07 11:16 UTC:** Validate literal audio-switch
values before native replay so a path cannot silently disable WAV/audio; the
earlier70.159s silent image pair remains useful visual evidence and was not
repeated. Prepare timed commands during visual captures while retaining the
visual gate; the previous visual→timed gap123.076s includes necessary review,
recoverable portion unknown. Automatic ON/OFF boundaries remained ~1.9s.
Focused native audio-value rejection was added and is queued with the policy
harness. Next review11:46 UTC.

**Nebula LOD1 physical screen, 2026-11-07 11:14 UTC:** Same game d24f,
runtime5ac60, audio/192p/fresh+U16/pan as LOD0 OFF110016, LOD1 ON111131
passed audit with zero fallbacks. Moving bins27.9/27.3/27.5 vs24.1/24.3/24.2
OFF (means27.57 vs24.20, +13.9% directional); later28.7 transition and33.3
held. Actual60.017Hz, audio18 underruns/0 drops, peak555,728,896B/failcnt0.
The sampled view is coherent but LOD1 changes terrain appearance; the scene
remains below30. Image moved zero-copy110016→111131; guarded111417 removed
only image-free110016. Current image is
`/mnt/sdcard/rerac/lab/runs/20261107T111131Z-device-game-1e98ccf05857/runtime.squashfs`.
No game publication, profiling or data recheck.

**Nebula terrain LOD1 local visual, 2026-11-07 11:07 UTC:** Frozen native
candidate100500 with audio/async, fresh+U16 ON, frame900: LOD1 ON110547 and
LOD0 OFF110624 passed audits, with zero LOD0 fallbacks and audio enabled in
both. Their main floor, rails and structures remain coherent, but164,947 of
307,200 pixels differ; this is a visual change, not pixel equality or broad
quality proof. Audio-on moving pair LOD1 ON110903 vs LOD0 OFF110938 passed;
six post-tick300 selected-index summaries averaged206,067 vs253,611 (−18.7%),
native342.74 vs336.50 FPS. A single physical LOD1 ON against fresh+U16
OFF110016 is queued, retaining audio/containment and zero-copy image reuse.
No publication, profiling or data recheck.

**Nebula U16 physical screen, 2026-11-07 11:03 UTC:** Same game d24f,
audio/192p/explicit fresh ON as OFF104927, U16 ON110016 on runtime5ac60
passed at27.16 FPS /60.019 actual ticks/s. First-three moving bins
24.1/24.3/24.2 vs23.0/23.1/22.9 OFF (means24.20 vs23.00, +5.2%
directional); 25.4 transition and32.4 held were also reported. Audio20 ring
underruns/0 PCM drops, peak557,531,136B/failcnt0. Both U16 and fresh markers
appeared, image moved zero-copy104927→110016; guarded110253 removed only
image-free104927. Current image is
`/mnt/sdcard/rerac/lab/runs/20261107T110016Z-device-game-3b9466d217c8/runtime.squashfs`.
Source now queues auto-fresh and auto-U16 for Nebula in the opt-in preset,
along with Quartu auto-U16; focused policy/audit checks passed2/2 (110300/
110406). The changes are not in deployed game d24f. The scene remains below30; no game build, profiling or
data recheck occurred.

**Nebula U16 runtime publication, 2026-11-07 11:00 UTC:** Focused harness
105903 passed3/3 and runtime build105918 passed. Guarded105936 removed only
unused cap100 runtime da207; deploy105951 published runtime
`5ac60d40a7dc067fc35708228373afd0a09ccd86ec105af33cd552756309fd85`
from36ca, transferring10,242B and reconstructing468,209B. Backups36ca/1d4f,
game d24f plus a489/b22 and all user/shared files remain. One audio-on Nebula
U16 ON test against fresh-only OFF104927 is starting with image reuse. No game
build, profiling or data check.

**Nebula U16 local visual screen, 2026-11-07 10:57 UTC:** On frozen native
candidate100500 with fresh buffers ON, frame900 U16 ON105551/OFF105628 passed
audits and were pixel-identical. Both inadvertently resolved `RC_AUDIO=0`, so
this establishes only a visual comparison; it is not audio-on evidence. Do not
repeat the images. Source extends explicit U16 opt-in to level06; focused
runner checks, runtime-only publication and one audio-on physical comparison
against fresh-only OFF104927 are queued. Remove only unused cap100 runtime
da207 before publishing, preserving useful1d4f and current36ca. No game rebuild,
profiling or data recheck.

**Nebula fresh-index physical screen, 2026-11-07 10:52 UTC:** Same game
d24f/runtime36ca/audio/192p/uncapped pan as OFF104307, fresh-index ON104927
passed normal audit at59.919 actual ticks/s, with windows23.0/23.1/22.9/24.5/
32.6/32.6 vs OFF15.3/14.8/15.0/15.0/15.0/28.7. First-three means23.00 vs
15.03 (+53% directional); moving speed remains below30. Audio18 cumulative
underruns/0 PCM drops vs OFF70/0, peak564,453,376B vs561,737,728B, failcnt0.
One pair suggests a large benefit, not universal performance or audio quality;
the differing game speeds complicate exact moving-window alignment. Image
moved zero-copy104307→104927; guarded105225 removed only image-free104307.
Current image is `/mnt/sdcard/rerac/lab/runs/20261107T104927Z-device-game-2bb42f7e24a1/runtime.squashfs`.
Source now queues level06 for auto-fresh in the opt-in preset, pending focused
checks/next justified game build. No game publication, profiling or data check.

**Workflow-only review, 2026-11-07 10:46 UTC:** Deployment tickets must name
the zstd-capable `rerac-dev` container explicitly; the failed wrong-container
receipt→corrected request took65.543s, with no repeated build/device write.
Define ticket completion as the authorized benchmark result, not deployment:
deploy→Eudora request took144.208s and included an unnecessary pause for a
restatement, though recoverable share is unknown. Keep Quartu U16 preset source
for the next justified game publication, avoiding an84.30MB rewrite solely to
synchronize the source. No duplicate data verification was identified. Next
review11:16 UTC.

**Nebula G34 moving result, 2026-11-07 10:45 UTC:** Level06 run104307 on
game d24f/runtime36ca, audio-on192p planet preset, passed audit but fell to
17.286 FPS /46.895 actual ticks/s. Post-start windows15.3/14.8/15.0/15.0/
15.0/28.7; the pan lasts until its scripted tick1499 and can span windows
differently when game speed falls. Existing summaries show tie/terrain LOD
cache0/60 reuse and ~842–881 index selection evaluations while panning,
selected indices ~239k–268k, then heavy reuse as the view settles. Actors
~0.04ms/evaluation; particles absent. Audio70 ring underruns/0 PCM drops;
peak561,737,728B/failcnt0. Image moved zero-copy103559→104307; guarded
104548 removed only image-free103559. Current image is
`/mnt/sdcard/rerac/lab/runs/20261107T104307Z-device-game-fd36a362ac5c/runtime.squashfs`.
This is the slowest measured moving sample and needs FPS, game speed and audio
improvement; no data recheck or new profiling.

**Quartu U16 physical screen, 2026-11-07 10:39 UTC:** Game d24f/runtime36ca,
same auto-fresh/audio/192p pan as OFF102703, U16 ON103559 passed at28.07 FPS /
60.008 actual Hz. First-three moving bins22.7/23.4/23.3 vs OFF
21.4/21.9/22.0 (mean23.13 vs21.77, +6.3% directional); later bins
30.6/31.9/33.7 vs29.5/31.5/33.5 include end of movement and held camera.
Audio24 underruns/0 drops, no stream error; peak545,419,264B/failcnt0.
U16 and auto-fresh markers appeared; runtime image moved zero-copy
102703→103559, guarded103850 removed only image-free102703. Historical image was
`/mnt/sdcard/rerac/lab/runs/20261107T103559Z-device-game-3c1046782335/runtime.squashfs`.
One route remains below30; no data recheck or game publication. Source now
adds Quartu U16 to the opt-in planet preset, preserving explicit override and
U32 fallback; focused policy/audit checks passed2/2 (104000/104027). This
source change is not yet in deployed game d24f.

**Quartu U16 runtime publication, 2026-11-07 10:35 UTC:** Focused harness
103348 passed3/3 and runtime-only build103411 passed. Guarded103501 removed
only oldest runtime9d817; deploy103531 published
`36ca0a3ac06be6596e67036e28c2e256cd0b995c02f83c5075e108a91e9a3ee8`
from1d4f (10,223B transferred,468,194B reconstructed). Runtime backups1d4f
and da207, game d24f and backups a489/b22 remain. One Quartu U16 ON screen
against auto-fresh OFF102703 is starting; image102703 will move zero-copy.
No game publication, profiling or data recheck.

**Quartu U16 local screen, 2026-11-07 10:33 UTC:** Auto-fresh frozen native
candidate100500, frame900 U16 ON103142 passed with checked U16/fallback marker;
its frame was pixel-identical to saved OFF100500. Gaspar/Kalebo scoped
client/runner allowlist is being extended to explicit Quartu U16 as well; the
automatic preset remains unchanged. Focused harness103348 passed3/3 and
runtime-only build103411 passed. Receipt-derived retention/deployment and
one physical ON vs auto-fresh OFF102703 are queued. On success, retain
the new current image, all user data/saves/disputed060123, and no more than
three runtime releases. No game rebuild, profiling or data check.

**Combined release Quartu auto preset, 2026-11-07 10:29 UTC:** Game d24f /
runtime1d4f run102703 passed audit with level15 fresh=true policy marker.
Audio-on 192p pan recorded27.17 FPS /59.764 actual ticks/s, moving bins
21.4/21.9/22.0/29.5 and held31.5/33.5. This reproduces the explicit-fresh
improvement but remains far below30 in the sustained moving section. Audio
22 ring underruns/0 drops, peak526,553,088B/failcnt0; image moved zero-copy
102304→102703. Guarded103059 removed only image-free095238 and102304. Current
image is `/mnt/sdcard/rerac/lab/runs/20261107T102703Z-device-game-728e01f50bad/runtime.squashfs`.
This is one route, not whole-level acceptance. No dataset recheck.

**Combined release Eudora auto preset, 2026-11-07 10:25 UTC:** Game d24f /
runtime1d4f, `20261107T102304Z-device-game-6bdac78afdf0`, audio-on 192p pan,
passed at33.818 FPS /60.007 actual Hz. Post-start bins31.0/30.7/30.5/32.8/
35.8/37.4; first three are sustained pan and the fourth may straddle its end.
Automatic level04 cap120, terrain LOD1 (0 fallback) and fresh=false markers
all appeared. Audio19 ring underruns/0 PCM drops, no stream error; peak
484,454,400B/failcnt0, max58.28ms. Image moved zero-copy095238→102304.
This meets the sampled moving-scene goal, not whole-planet acceptance. Quartu
auto-fresh sample is starting; preserve shared data/saves/disputed060123.

**Combined game publication, 2026-11-07 10:20 UTC:** Deploy102023 published
game `d24f91222f70834a1ffc86999a9fce7ee31fc650624e755dcd761beb7dd3889b`
from a489:13,352,318B transferred and84,297,816B reconstructed on SD2. Game
backups a489/b22 remain; runtime1d4f is the selected compatible runtime, with
da207/9d817 also retained. Existing image095238 is queued for zero-copy Eudora
auto-preset testing, then conditional Quartu auto-fresh testing. User data,
shared dataset and disputed060123 remain; no game-data recheck.

**Combined game retention, 2026-11-07 10:18 UTC:** Guarded101839 removed
only oldest inactive game7aaf from its deployment receipt; game a489 and
backup b22, all runtimes, image095238, shared data, user saves and disputed
060123 remain. Delta publication of combined game101206 is in progress. The
first request101917 selected `rerac-handheld-device`, which lacks container-local
zstd and stopped before device write; the corrected attempt uses `rerac-dev`.

**Combined preset ARM build, 2026-11-07 10:17 UTC:** Candidate101206 passed
the exact063458 ThinLTO/PGO build recipe in311.88s. Compiler unit remained
`rerac.1cd8a0ea5baf1429`;119 no-profile warnings and world-index hot-path
warnings were unchanged. Two new profile mismatches were `rerac::main` (3,291
counts) and level-loading `spawn_tfrags_on` (35,547,963 counts). These are not
frame-time measurements; root accepts the possible startup/load regression for
the FPS comparison, with no new profiling. The prepared release removes only
old game7aaf via deployment043125 receipt, publishes game delta from a489,
retains runtime1d4f and reuses image095238. Eudora auto-preset performance
follows; Quartu follows only if Eudora audit/ticks/moving-FPS gate passes.
No publication or data check as of build completion.

**Workflow-only review, 2026-11-07 10:16 UTC:** Bundle both preset promotions
in one game publication to avoid a second ~84.6MB reconstruction. Prepare
timed replay commands while visual captures run but retain the visual gate:
cap200 capture→timed render49.162s and cap16059.682s include image review,
with recoverable share unknown. When defaults change, check auto/ON/OFF
semantics in the existing runner review; the focused native-OFF correction
passed in0.305s and no invalid control or rerun was observed. Next review10:46.

**Quartu cap160 local screen, 2026-11-07 10:10 UTC:** Frame900 cap160
100814 preserved the main factory/route compared with uncapped094335. Timed
run100949 selected177,667 indices vs180,586 OFF094603 (−1.6%), native
317.30 vs319.17 FPS, both audited. The work gate missed; no device screen.
The combined Eudora and level-scoped fresh-index preset source is ready for
one ARM game build using063458's exact ThinLTO/PGO recipe; compare compiler
profile warnings before deciding publication. No data recheck.

**Quartu cap200 local screen and fresh preset, 2026-11-07 10:00 UTC:**
Frame900 cap200 ON095800 retained the main tower and route, changing138 pixels
relative to uncapped OFF094335. Timed cap200 ON095925 selected178,356 indices
on average vs180,586 OFF094603 (−1.2%), native317.82 vs319.17 FPS; reject
without a physical run. Source now adds fresh world-index allocations to the
opt-in planet-performance policy for levels15/16, with explicit 0/1 overrides
and allocation mode carried in the extracted frame resource to avoid level
transition races. Focused Rust policy/publication checks passed4/4 and harness
checks passed5/5 (100208/100312). Local end-to-end capture100500 passed with
`fresh_world_indices=auto` and level15 fresh=true marker. A review found native
explicit fresh=0 had been ignored; forwarding was fixed and its focused test
passed1/1 in100736. The source change is not yet in game a489; memory and whole-level
performance remain unproven.

**Quartu cap120 visual rejection, 2026-11-07 09:58 UTC:** Frozen native
frame900 cap120 run095625 removed substantial left-side factory/scenery vs
uncapped094335; reject that visual tradeoff without timed/device test. The
main route remained visible but the scene lost too much structure. A cap200
local frame is queued as the less aggressive alternative. No device write or
data check.

**Quartu fresh-index screen, 2026-11-07 09:55 UTC:** Same game/runtime,
LOD0/audio/pan as diagnostic093741, with only fresh world-index allocation
enabled, run095238 passed normal audit and measured27.03 FPS /59.388 actual
ticks/s. Pan/transition bins21.1/22.2/22.2/28.7 vs OFF
19.6/20.0/19.5/24.6; first-three means21.83 vs19.70 (+10.8% directional).
Held31.4/33.4 vs30.8/33.2. Audio23 ring underruns/0 PCM drops, no device
stream error; the OFF host audio audit failed after measurement. Peak
556,736,512B/failcnt0; image moved zero-copy094729→095238 and guarded095528
removed only image-free094729. Current image is
`/mnt/sdcard/rerac/lab/runs/20261107T095238Z-device-game-7c09e76a8926/runtime.squashfs`.
This single pair is encouraging but still far
below30 FPS, and its OFF audio failure limits attribution. No game publication,
new profiling or data recheck.

**Quartu terrain LOD1 physical screen, 2026-11-07 09:50 UTC:** Same game
a489/runtime1d4f, 192p/audio/serial/uncapped pan as host-audit-failed LOD0
control093741, LOD1 run094729 passed normal audit with zero terrain fallbacks
but measured24.52 FPS /55.733 actual Hz; moving bins19.4/19.6/18.0/23.2,
held30.3/33.1 vs LOD0 19.6/20.0/19.5/24.6 and30.8/33.2. No useful gain;
keep LOD0. Audio had51 cumulative ring underruns/0 PCM drops, no Rodio device
error in this run; peak557,907,968B/failcnt0. Image moved zero-copy093741→
094729; guarded095013 removed only image-free093741. Current image is
`/mnt/sdcard/rerac/lab/runs/20261107T094729Z-device-game-1352d985aa0b/runtime.squashfs`.
No game publication, profiling or data recheck. Quartu remains well below
target on this moving scene.

**Workflow-only review, 2026-11-07 09:46 UTC:** Keep benchmark acceptance
separate from image custody: Quartu's host audio audit failed while its device
controller and loop cleanup passed, allowing guarded reuse of the zero-copy
image rather than a ~55MB copy or a rerun. Include complete host/container
receipt paths in tickets; shorthand caused one pre-device launch failure.
Report visual similarity separately from pixel equality and use a saved pixel
comparison for numerical claims; no extra render is needed. Existing automatic
capture-pair boundaries were ~1.9s. Next workflow review10:16 UTC.

**Quartu LOD1 screen setup, 2026-11-07 09:42 UTC:** Existing093741 logs show
both world LOD caches evaluating every moving frame and approximately796–888
index-source evaluations per summary, then zero once held; this establishes
activity, not CPU attribution. Palette averages decline through the scene;
the Rodio device error was after measurement. Frozen-game local LOD1/LOD0
frame900 comparison is queued before any further device run. A native replay
switch `RERAC_NATIVE_TERRAIN_LOD1=1` was added for automatically chained visual
pairs; its focused harness check is queued. Current device image remains in
093741; device-side lifecycle passed despite the host audio audit failure.
Focused native replay switch harness094300 passed1/1. Frame900 ON094257 /
OFF094335 LOD1 pair passed, zero fallbacks, with coherent tower and platform;
29,191 pixels differ, mean absolute channel difference0.249. A 15s local
moving-work pair is queued before a possible physical test.
Timed same-candidate LOD1 ON094523/OFF094603 passed; first-six post-tick300
selected indices averaged154,425 vs180,586 (−14.5%), with322.85 vs319.17
native FPS and ~60Hz. An audio-on physical LOD1 comparison against the
host-audit-failed093741 control is queued, reusing its cleanly released image;
the old audio error remains a limitation, not a clean OFF pass.

**Quartu moving diagnostic, 2026-11-07 09:40 UTC:** Level15 run093741,
192p/audio/serial/planet preset and alternating pan, failed audit due to one
Rodio device buffer underrun/overrun. It measured19.6/20.0/19.5/24.6 in the
pan/transition bins, then30.8/33.2 held, with25.16 overall and56.654 actual
ticks/s, max80.98ms. Audio ring39 underruns/0 PCM drops; peak542,547,968B /
failcnt0. This is evidence of a slow workload, not a clean performance or audio
pass. The stream error was logged after measurement and screenshot, so its
cause cannot be assigned to the moving interval. The captured starting view
is coherent. Runtime image moved zero-copy093236→093741; guarded094052
removed only image-free093236 after terminal lifecycle receipts. No dataset
recheck.

**Gaspar cap200 physical screen, 2026-11-07 09:35 UTC:** Same game a489 and
runtime1d4f, 192p/audio/U16+parallel/LOD0 as uncapped control081630, with
cap200 and relevant-key cache explicitly enabled, run093236 passed at29.51
FPS /60.019 actual Hz. Moving bins26.9/26.8/29.1/29.3 vs control
28.0/27.1/29.4/29.1 show no useful gain; held29.4/32.3 vs30.5/31.0.
Audio16 underruns/0 PCM drops, peak464,007,168B/failcnt0. Reject cap200 for
this sample. Runtime image moved zero-copy092929→093236; guarded093505 removed
only image-free092929. No game/runtime publication, profiling or data recheck.

**Gaspar terrain combination, 2026-11-07 09:32 UTC:** Same game a489/runtime
1d4f, audio/192p/U16+parallel/planet cap as control081630, LOD1 run092929
passed with zero terrain fallbacks:29.59 FPS /59.987 actual ticks/s, pan bins
28.1/28.1/28.7/27.9 and held30.8/31.5 vs LOD0 control
28.0/27.1/29.4/29.1 and30.5/31.0. No useful moving gain; leave LOD1 off
for Gaspar. Audio15 underruns/0 PCM drops, peak484,941,824B/failcnt0.
Image moved zero-copy091403→092929; guarded cleanup of image-free091403 was
queued. No game publication, new profiling or data recheck.

**Eudora preset integration, 2026-11-07 09:23 UTC:** Local cap120/LOD1
captures at frame600 (091905/091934) and opposite-pan frame975 (092049/092128)
retain coherent factory, trees and route. Pixel-array comparison found roughly
2,751 and1,569 changed pixels respectively, correcting earlier incorrect
reports of pixel equality. Source now adds Eudora cap120 and terrain LOD1 to
the opt-in planet-performance policy, resolves terrain per level on every
load, preserves explicit on/off, and requires the Eudora activation markers.
The profile's auto sentinel distinguishes the preset from its default0; old
client reuse remains request-scoped. Three focused Rust policy checks and six
focused harness checks passed (092300/092532). Local end-to-end capture092643
passed with profile `fixed_baked_terrain_lod1=auto`, level04 cap120 marker and
LOD1 with zero fallbacks. This is not in deployed game a489; bundle it with a
later justified game build rather than writing ~84.6MB solely for the preset. Route quality
and FPS evidence is scoped to the sampled views, not the whole planet.

**Workflow-only review, 2026-11-07 09:16 UTC:** Use retained matching runtime
1d4f after removing cap100 source, avoiding a roughly468KB restoration write.
Put the enrolled host, pinned SSH context and container explicitly in each
deploy ticket: failed090227→corrected090249 was22.510s including recovery.
Visual→timed-render gaps56.180s (cap100) and80.477s (LOD1) include useful
review/preparation, recoverable share unknown. Cache-hit gating correctly
skipped OFF/publication. Next workflow review09:46 UTC.

**Eudora terrain LOD1 physical result, 2026-11-07 09:17 UTC:** With cap120,
relevant-key cache, serial poses,192p and audio on, same game a489/runtime1d4f,
run091403 passed at32.95 FPS /59.972 actual ticks/s. Post-marker bins were
30.6/31.2/31.1/32.0/35.5; the first three cover the pan and the fourth may
straddle its end. Cap120 LOD0 control084823 was30.1/29.7/28.7/31.1/35.9/37.4;
the different number of bins reflects logging/measurement boundaries. LOD1
had zero LOD0 fragment fallbacks,17 audio underruns/0 PCM drops, max66.49ms,
peak481,767,424B/failcnt0. Captured scene is coherent. This single starting
area/pan exceeds30 during its reported moving windows; it is not whole-planet
or temporal-quality proof. The gameplay clock stays at60Hz. Image moved
zero-copy090359→091403; guarded091649 removed only image-free090359.
Current image is `/mnt/sdcard/rerac/lab/runs/20261107T091403Z-device-game-2bc5a01e8149/runtime.squashfs`.
All releases, shared game data, user saves and disputed060123 remain.

**Eudora terrain LOD1 local visual, 2026-11-07 09:11 UTC:** Frozen native
candidate063043, level04 with cap120/audio and exact pan: frame900 LOD1 run
091040 passed, with zero LOD0 fallbacks. Its640×480 capture looks coherent but
differs from LOD0 control084256 at roughly74,699 pixels; an earlier statement
that these frames were pixel-identical was incorrect. This is one viewpoint.
Same-candidate 15s audio-on pan
LOD1 run091236 averaged90,019 selected indices over six post-tick300
summaries vs107,032 for LOD0 cap120 run084548 (−15.9%), with315.51 vs318.93
native FPS. Both audits passed. A physical LOD1 comparison against084823 is
queued using retained matching runtime080952/release1d4f and image090359;
no device publication or data check.

**Eudora cap100 physical screen, 2026-11-07 09:07 UTC:** Run090359 passed
with cap100 and relevant-key markers:33.15 FPS /60.003 actual Hz; moving bins
29.4/29.1/29.4/31.2 vs cap120 control084823 30.1/29.7/28.7/31.1 (means
29.78 vs29.90). Selected-index summaries averaged94,430 vs106,077, but there
was no FPS gain. Audio16 underruns/0 PCM drops, peak489,390,080B/failcnt0;
one capture is coherent. Reject cap100 and remove its typed host/client switch;
the restored current client matches frozen runtime080952 (release1d4f), which
should be selected for future runs without a runtime publication. Runtime
da207 remains an unused backup containing the experiment; 9d817 is the other
retained runtime. Image moved zero-copy084823→090359; guarded090646 removed
only image-free084823. Current image is
`/mnt/sdcard/rerac/lab/runs/20261107T090359Z-device-game-32ef95e933a7/runtime.squashfs`.
Preserve user files, shared data, games and disputed060123.

**Eudora cap100 runtime, 2026-11-07 09:03 UTC:** Focused harness090054
passed3/3 and runtime-only build090133 passed. Guarded090207 removed only
oldest runtime3612; deploy090249 published active runtime
`da2072907fa69426332fe13c36529cd3e69c661bb54a87400fb501908b5711db` from
1d4f:10,231B transferred,468,168B reconstructed. Backups1d4f and9d817; game
a489 unchanged with backups b22/7aaf. A first deploy request090227 failed
before device action because `RC_HANDHELD_HOST` was absent; the corrected
request succeeded. One cap100 physical benchmark is pending from cap120
OFF084823, with zero-copy image reuse. User data/shared files/disputed060123
remain; no game rebuild, game publication or dataset recheck.

**Eudora cap100 local screen, 2026-11-07 08:59 UTC:** Frame900 cap100
085639 retains the sampled factory, trees and route relative to cap120 and
uncapped views. Same-candidate15s audio-on pan085811 selected95,179 indices
on average over the first six post-tick300 summaries vs107,032 for cap120
084548 (−11.1%), clearing the predeclared10% work gate. Native FPS313.26 vs
318.93 is not a Mali prediction; both audits passed. A typed opt-in cap100
for level04 only is being added to the host/client runtime for one handheld
comparison; no game rebuild or publication. Focused harness090054 passed3/3;
runtime-only build090133 is active. If it passes, queued work removes only
oldest runtime3612 via deployment051141 receipt, delta-deploys from1d4f, and
runs one audio-on physical cap100 ON against cap120 OFF084823, reusing the
runtime image zero-copy. Retain user files/shared data/disputed060123.

**Eudora cap120 physical screen, 2026-11-07 08:51 UTC:** Game a489 and
runtime1d4f, serial poses/audio/192p, numeric cap120 and explicitly enabled
relevant-key cache. ON084823 passed with both markers and measured33.09 FPS /
59.948 actual ticks/s; first-four moving windows30.1/29.7/28.7/31.1 vs
uncapped OFF083830 27.8/28.7/28.3/31.3 (means29.90 vs29.03, +3.0%).
Held windows35.9/37.4 vs35.1/36.6. Audio18 underruns/0 PCM drops in both;
ON peak483,397,632B/failcnt0, coherent screenshot. Two moving bins remain
below30 and a single capture/route does not prove whole-level visual quality.
Keep this a route-qualified option pending further improvement, not target
acceptance. Runtime image moved zero-copy083830→084823; guarded085059 removed
only image-free083830. No game/runtime publication or data check.

**Private pose cache screen, 2026-11-07 08:54 UTC:** A default-off local
per-instance cache compared complete pose keys, bitwise modifier values and
snapshot content; focused input-validation and serial/parallel differential
tests passed2/2 in084731 with real fixture. Eudora audio-on pan085157 passed
audit with the option active but its required actual-cache-hit marker never
appeared across15 seconds. The gate stopped before OFF. Private evaluations
remained numerous but unchanged inputs were not observed in this sample.
Prototype code and native forwarding were removed; frozen085157 retains the
experiment. No ARM build, device publication or data check occurred.

**Workflow-only review, 2026-11-07 08:46 UTC:** Prepare the exact timed pair
while visual captures run, then start only if visual review passes. The
Eudora capture completion→timed request gap was97.340s including image review
and preparation; recoverable share is unknown. When safe and space permits,
batch exact image-free cleanup after a planned physical pair instead of between
legs: Eudora ON receipt→OFF connection was72.054s with cleanup between, but
the recoverable part is unmeasured. Automatic native chaining took1.920s for
the capture pair and2.153s for the timed pair. Direct-index local compile took
82.781s and usefully avoided an unsupported ARM write. Next review09:16 UTC.

**Eudora cap120 local screen, 2026-11-07 08:47 UTC:** Frozen candidate063043
frame900 captures ON084256/OFF084334 preserve the main factory, trees and
route at that viewpoint. Same-candidate 15s audio-on pan ON084548/OFF084627
passed; six post-tick300 selected-index samples averaged107,032 vs128,065,
about16.4% fewer. Native FPS318.93 vs312.91, not a Mali prediction. This
meets the visual/work screen for a same-game physical cap120 comparison;
numeric cap must explicitly enable relevant-key caching to match the planet
preset control083830. One frame does not prove whole-level quality.

**Eudora parallel-pose comparison, 2026-11-07 08:41 UTC:** Same game/runtime,
scene and pan, serial OFF083830 passed at32.33 FPS /59.933 actual Hz with
windows27.8/28.7/28.3/31.3/35.1/36.6 vs parallel ON083514's
27.1/28.3/28.4/31.1/35.6/36.8. Pan remains below30 and the FPS difference
is effectively neutral; existing per-evaluation summaries show ~1.02–1.09ms
parallel vs ~1.13–1.20ms serial. Audio18/20 underruns, zero PCM drops; serial
peak489,578,496B/failcnt0. Current runtime image moved zero-copy to
`/mnt/sdcard/rerac/lab/runs/20261107T083830Z-device-game-2d800085c5e1/runtime.squashfs`;
guarded084121 removed only image-free083514. No dataset check or publication.

**Eudora moving baseline, 2026-11-07 08:37 UTC:** Level04 audio-on pan
`20261107T083514Z-device-game-e76b874165bd` on game a489/runtime1d4f,
192p planet preset and parallel poses, passed at32.18 FPS /59.864 actual
ticks/s. Moving/transition windows27.1/28.3/28.4/31.1 are followed by held
35.6/36.8: the pan misses30 even though the overall average exceeds it.
Existing moby summaries show sustained parallel dispatch (141 batches at
tick300, 700 at1503), ~1.07ms per palette evaluation average (not per game
tick; the log's denominator is evaluation calls), and
considerable private evaluations. Audio20 underruns/0 PCM drops; peak
487,788,544B/failcnt0, coherent capture. Image moved zero-copy082952→083514;
guarded083755 removed only image-free082952. Current image remains in083514
until the requested parallel-OFF control moves it; preserve all releases,
shared data, saves and disputed060123. No new profiling or data check.

**SD2 run cleanup, 2026-11-07 08:32 UTC:** Guarded083228 removed only
image-free, host-backed run081630. Run082952 retains the current image;
releases, shared data, saves and disputed060123 remain.

**Gaspar 160p physical screen, 2026-11-07 08:32 UTC:** Same game/runtime,
U16+parallel poses, audio and camera pan as192p control081630, only height
changed to160. Run082952 passed at29.38 FPS /60.032 actual ticks/s; windows
27.6/28.2/28.1/28.9/30.6/30.6 vs192p28.0/27.1/29.4/29.1/30.5/31.0.
First four moving bins average28.2 in both, so160p gives no useful gain;
the capture is coherent but coarser. Audio14 underruns/0 PCM drops, peak
469,553,152B/failcnt0. Keep192p. Image moved zero-copy081630→082952; current
image is `/mnt/sdcard/rerac/lab/runs/20261107T082952Z-device-game-c456470285d3/runtime.squashfs`.
No build, publication or game-data check occurred.

**Direct world-index allocation screen, 2026-11-07 08:27 UTC:** A local
default-off prototype wrote compacted U16/U32 selected ranges into the final
immutable allocation, avoiding Vec→Arc copying while preserving order and
snapshots. Focused Rust test082111 passed1/1. Same-candidate Gaspar audio-on
pan ON082336 vs OFF082534 measured272.13/270.76 native FPS (~0.5%, below
the2% local gate), with similar selected-index totals and coherent frames.
The prototype and forwarding were removed; frozen run082336 retains source.
No ARM build, device write, new profiling or data check occurred.

**SD2 run cleanup, 2026-11-07 08:19 UTC:** Guarded081906 removed exactly
image-free, host-backed runs075048 and081304; run081630 retains the current
runtime image. Releases, user saves, shared game data and disputed060123 remain.

**Gaspar parallel-poses screen, 2026-11-07 08:19 UTC:** Same game/runtime,
U16 ON and pan as081304, `20261107T081630Z-device-game-e70829b085f7` added
parallel poses and passed:29.50 FPS,60.027 actual ticks/s, windows
28.0/27.1/29.4/29.1/30.5/31.0 vs26.7/26.4/28.2/28.6/30.7/33.0 OFF.
First four are pan/transition and remain <30. Existing cumulative summaries
show parallel batches3 at tick300,87 at601,93 at902 and still93 at1805;
most dispatches occurred early, not steadily. Audio had19 underruns/0 PCM
drops, peak472,985,600B/failcnt0. Image moved zero-copy081304→081630;
current image is `/mnt/sdcard/rerac/lab/runs/20261107T081630Z-device-game-e70829b085f7/runtime.squashfs`.
Do not infer a reliable causal gain from one pair or claim target met.

**Workflow-only review, 2026-11-07 08:16 UTC:** Continue reusing frozen games
and request-equivalent OFF controls; skipping an additional control saved an
estimated113s based on the prior device run, and the runtime-only deployment
reconstructed467,880B instead of ~84.6MB for a game. Capture-only pair gate
now needs only its marker, avoiding inappropriate performance-report validation:
manual ON→OFF gap34.840s versus1.752s for the later automatic timed pair;
the ~33s difference is an upper bound, not proven savings. Put the actual
container-qualified commands in test tickets and prepare deploy/launch before
prerequisites finish. Cleanup→deployment request60.482s and deploy result→
physical request71.411s include useful work, recoverable share unknown.
Next workflow review08:46 UTC.

**Gaspar U16 physical screen, 2026-11-07 08:15 UTC:** New runtime1d4f and
published game a489, `20261107T081304Z-device-game-03040c6f5d27` enabled
explicit U16 indices while otherwise matching OFF074221. Run passed with the
U16/fallback marker:29.19 FPS,60.017 actual ticks/s, windows
26.7/26.4/28.2/28.6/30.7/33.0 vs28.9/25.6/26.6/27.5/28.7/30.7 OFF.
First four are pan/transition; later two are held. Some moving bins improved
but the pair is mixed and remains below30. Audio had17 underruns/0 dropped
PCM frames; peak458,899,456B/failcnt0; screenshot coherent. Image moved
zero-copy075048→081304. Current image is
`/mnt/sdcard/rerac/lab/runs/20261107T081304Z-device-game-03040c6f5d27/runtime.squashfs`.
No game build/publication, OFF rerun or game-data recheck occurred.

**Gaspar U16 runtime publication, 2026-11-07 08:12 UTC:** Guarded081049
removed only oldest inactive runtime844621. Runtime-only candidate080952 was
deployed as release `1d4f5e8b5e07ab701d81bf4296cb838a3a37e726c36fd36f67805d9b1bc85bfd`
from9d817:10,193B transferred,467,880B reconstructed. Active runtime is1d4f;
backups9d817 and3612. Game remains a489, with prior backups b22/7aaf. Current
runtime image is in075048 until the pending Gaspar U16 run moves it; preserve
shared dataset, user saves and disputed060123. No game build/publication or
data check occurred.

**Gaspar U16 local screen and runtime scope, 2026-11-07 08:09 UTC:** Frozen
native candidate063043 with explicit fixed-prop U16 enabled passed audio-on
moving screen080540 and emitted its activation/fallback marker. Its first six
post-tick300 selected-index summaries averaged120,260 versus119,798 in
uncapped OFF080251; small movement-position differences are not an index
equivalence proof, and native FPS274.31 versus275.52 is secondary. Matched
frame900 ON080729 and OFF075817 are pixel-identical at640×480. U16 has a prior6.7%
physical Kalebo pan gain, but no Gaspar hardware result. The explicit
experimental host/client allowlist now accepts only levels09 and16 (preset
defaults unchanged); focused harness080906 passed three forwarding, client,
and command tests. Runtime-only build080952 passed. Gaspar ON is being prepared
with game063458 and image075048; existing OFF074221 is the control, whose
runtime-client differences are unreachable for the OFF request. No game build,
device publication or data check occurred as of the build result.

**Gaspar cap120 visual rejection, 2026-11-07 08:05 UTC:** Frozen
candidate063043 local frame900 run080439 passed and activated cap120, but
compared with uncapped OFF075817 it removes much of the central wall and
substantial dome detail. This breaks a major scene silhouette; reject cap120
without a timed/device screen. User permits reduced detail, not an overly
damaged scene. No game-data check or device write occurred.

**Gaspar cap200 local work screen, 2026-11-07 08:03 UTC:** Same frozen
candidate063043, level09 audio-on 15s moving pan, relevant-key selection ON,
fresh indices OFF: cap200 ON080217 and uncapped OFF080251 passed. First six
existing selected-index summaries after tick300 averaged113,086 vs119,798,
about5.6% fewer; this missed the predeclared10% device-follow-up gate. Local
FPS279.83 vs275.52 is secondary and cannot estimate Mali speed. Captured
frame900 pair075708/075817 retained major structures, but gives only one
viewpoint. No cap200 physical run or game-data check was performed.

**SD2 lab cleanup, 2026-11-07 08:00 UTC:** Guarded cleanup080022 removed
exactly the host-backed, image-free runs065129,074221 and074653. The current
runtime image and run075048, all releases, shared dataset, user saves and
disputed060123 remain. No broad inventory or game-data check occurred.

**Gaspar cap200 local visual screen, 2026-11-07 07:59 UTC:** Frozen native
candidate063043, level09, same frame900 and pan script, audio on and relevant
world-index keys enabled: cap200 ON075708 and uncapped OFF075817 both passed
their existing audits. The captures show the same coherent main wall, domes
and route at that viewpoint. Capture-only mode does not print the selected
world-index summaries, so this does not establish the predeclared10% work
gate or temporal/whole-level quality; no device publication followed. The
native-pair helper assumed a performance report even for its marker-only gate,
so OFF was run separately from the frozen candidate. Source now reads frame
intervals only for the timed early gate; focused harness080130 selected and
passed the single capture-pair test. An initial invocation accidentally used
host Cargo and failed before test selection; the authorized retry ran inside
`rerac-dev`. Future tickets must state the container on the actual invocation.

**Gaspar terrain LOD1 screen, 2026-11-07 07:53 UTC:** Same published
game/runtime and script as074221 with only fixed terrain LOD1 enabled,
`20261107T075048Z-device-game-83ff4da8d870` passed at28.922 FPS /
60.009 actual Hz, five-second windows27.6/27.2/28.2/27.1/29.3/31.8 versus
28.9/25.6/26.6/27.5/28.7/30.7 OFF. First four cover the pan, with possible
boundary overlap; the latter two are after it. The mixed, modest difference
does not reach target. Marker reports LOD1 with zero LOD0 fallbacks. Audio
reported20 underruns and zero dropped PCM frames; peak477,720,576B, failcnt0.
Captured view remains coherent; no whole-level quality claim. Runtime image
moved zero-copy074653→075048 and now resides in run075048 on SD2.

**Gaspar fresh-index comparison, 2026-11-07 07:49 UTC:** Same game/runtime
and moving script as074221 with only fresh world indices enabled,
`20261107T074653Z-device-game-3f5c5799c2ea` passed and measured28.095 FPS /
59.990 actual ticks/s, windows26.5/26.4/26.6/27.6/29.2/28.9 versus
28.9/25.6/26.6/27.5/28.7/30.7 OFF. The first/late windows may straddle
movement transitions; sustained middle windows are similar, so this pair
does not support a gain. Audio reported16 underruns and0 dropped frames;
peak478,556,160B, failcnt0. Captures are coherent. Keep fresh indices off
for the next Gaspar comparison. Runtime image moved zero-copy074221→074653.

**Workflow-only review, 2026-11-07 07:46 UTC:** Continue queuing neutral
local fixes for the next justified game publication (avoids an84.6MB game
reconstruction), and use the reviewed request-compatible runtime predecessor
where possible (avoids467.6KB runtime reconstruction). Prepare both legs of
already-decided local pairs in the initial ticket: local073021 result to
OFF073302 render took40.846s including interpretation, with recoverable share
unknown. Gaspar074221's113.134s launch/measurement/cleanup is contained in
its116.158s SSH wall, not additive; its image move was0.00137s and zero-copy.
No duplicate work was established. Next workflow review08:16 UTC.

**Gaspar moving baseline, 2026-11-07 07:45 UTC:** Audio-on level09 run
`20261107T074221Z-device-game-4a6ff3d8d3f8` uses published game063458 and
runtime064040, 192p Minimal, planet-performance preset (level09 props
uncapped), and alternating camera pan ticks300–1499. It passed normal audit,
but measured28.299 FPS and60.032 actual ticks/s. Its post-start five-second
windows were28.9/25.6/26.6/27.5/28.7/30.7; the first window may straddle
pan startup and the final windows include the held camera. Audio had13
cumulative underruns and no PCM drops; peak494,731,264B, failcnt0. The
capture shows a coherent starting area. Selected indices changed through the
pan (104,136–128,586 in logged summaries), supporting a same-binary screen
of fresh world-index allocation. The runtime image moved zero-copy from065129
to `/mnt/sdcard/rerac/lab/runs/20261107T074221Z-device-game-4a6ff3d8d3f8/runtime.squashfs`;
preserve saves/shared data/disputed060123. This is one route, not all Gaspar.

**Runtime reuse and historical tick correction, 2026-11-07 07:42 UTC:**
The new split-groups diagnostic field was the only client-source difference
from deployed runtime064040. `compatible_game_client` now accepts that exact
reviewed predecessor when the request omits the new field; an explicit true
or false value still requires the new client, and unrelated changes fail.
Focused harness074106 selected two tests and both passed. This permits reuse
of the already-deployed runtime for ordinary benchmarks without a runtime
reconstruction. The saved Hoven115813 result reports **59.881 actual Hz**;
the older handoff's 59.998 Hz is the nominal embedded value, not actual speed.

**Simplifier selection-group coalescing, 2026-11-07 07:35 UTC:** The
simplifier had split an original Tie(instance,LOD) selection into many groups
for material runs or even individual ineligible triangles. Source now keeps
one contiguous selection group per original group while preserving output
indices/order; `RC_PROP_SIMPLIFY_SPLIT_GROUPS=1` restores prior behavior for a
same-binary comparison. Focused Rust test passed (same indices, original group
boundaries); three forwarding/replay harness checks passed. Native073021
coalesced and same-candidate split control073302 both passed, with first-six
moving selected-index means177,562.5/177,399 and275.83/277.14 native FPS,
effectively neutral; the existing evaluated counters count sources, not group
predicates. Captures were coherent. Astra reviewed the neutral native result
and recommended retaining this exact cleanup for the next otherwise-justified
game build, not a standalone84.6MB reconstruction; root accepted. If later
screened on device, compare the two options in the same ARM binary with
simplification on. User data is untouched and current runtime image remains in
run065129.

**Local topology-changing simplifier screen, 2026-11-07 07:22 UTC:** A
temporary library wrapper tests pinned meshoptimizer `simplifySloppy` with
the existing material/mip/LOD/alpha grouping, quarter triangle target and
relative error scaled from0.5 world units. It chooses original representative
vertices, so the existing vertex-movement check is **not** a strict geometric
or seam bound for this variant. It can damage topology, UVs and thin rails.
Native .so compiled and frozen-game audio-on pan072157 passed audit. Its
post-tick300 first-six selected-index mean181,735 was above the ≤150,829
screen and about2.4% more than regular177,446, so no visual/control/device
work followed. Temporary wrapper and forwarding were removed; frozen072157
retains source. No ARM publication, profiling or data check occurred.
Current image065129 remains on SD2.

**Workflow review, 2026-11-07 07:16 UTC:** Dispatch already-authorized matched
OFF legs promptly after their prerequisites; ON device receipt→OFF connection
took70.423s and near-view ON→OFF render23.751s including interpretation and
preparation, recoverable share unknown. Treat the frozen executable and each
external native .so as one comparison package; retain exact libraries/build
commands. A library-only device update avoids an84.58MB game reconstruction
but still reconstructs the runtime (currently467.6KB). The library-dependent
grid test is ignored by default: tickets must enable ignored tests and supply
`RC_PROP_SIMPLIFY_LIBRARY`. Two unsuccessful local library screens used76.405s
rendering and avoided physical publication. Next workflow review07:46 UTC.

**Near-camera simplifier review, 2026-11-07 07:11 UTC:** The measured
all-distance `prop_simplify` remains default-off; its one device pair gained
~3.1% moving FPS with ~8.8MB lower observed peak but did not reach30 FPS.
Native replay now supports `--capture-frame` to replace a saved performance
window with a visual frame; its focused test passed. Same-candidate ON071035
is active for frame1020 on known short bridge route `600-630:stick 0 -1`,
with audio and cap200. ON071035 and same-candidate OFF071137 both passed
audit, with the exact route and no death/reload. Their frame1020 images retain
Ratchet, nearby walkway/rails, bridge and buildings coherently with modest
geometry differences. This is one local near view, not broad or temporal
quality proof. No game-data check, ARM build or device action occurred.
Image065129 remains on SD2, device idle; the option stays default-off.

**Baked-lighting-weight local screen, 2026-11-07 07:08 UTC:** After the
quarter-target-only variant removed just6.5% additional selected indices, one
new local-only wrapper tests RGB weights0.05 instead of0.5 together with that
quarter target; UV weighting, per-vertex movement/error limits, texture/mip
grouping and alpha restrictions remain unchanged. Native tuned .so compiled
without installation, and frozen-candidate replay070718 passed audit with the
same Kalebo pan/audio settings. Its post-tick300 first-six selected-index mean
166,019 versus prior simplified177,446 (−6.44%) missed the15% work screen;
no matched control, ARM/device work or data check followed. The temporary
wrapper/forwarding were removed; frozen070718 retains the source. Image065129
remains on SD2. The original simplifier stays optional and exploratory.

**Quarter-target library screen, 2026-11-07 07:04 UTC:** After the matched
device simplifier pair showed ~3.1% moving FPS gain, the existing game binary
is being reused for a local test of a smaller triangle target with unchanged
0.5-unit movement/error bounds and material/alpha guards. Local-only
`tools/handheld/meshopt_quarter.cpp` wraps the pinned library ABI; native
matched-base and quarter shared objects were built with identical compiler
flags, and the focused loader/grid test passed. Native replay070130 used the
same frozen candidate063043 and audio-on pan, only swapping the .so; it passed
audit, with first-six post-tick300 selected-index mean165,914 vs prior
simplified177,446 (−6.5%), short of the15% screen. No matched control,
ARM/device build or SD write followed; the local wrapper and forwarding were
removed. Frozen070130 retains source. Image065129 remains on SD2, device idle.
The shared-library-dependent Rust grid test is now explicitly ignored by
default; future focused runs must enable ignored tests and set
`RC_PROP_SIMPLIFY_LIBRARY`, rather than silently succeeding without a library.

**Opt-in simplifier physical pair, 2026-11-07 06:49 UTC:** Guarded064241
removed only oldest inactive game c6a348 and runtime b93d8a. Game deploy064445
published `a48923f73732757c60918f17f7612a9af42b66e50f53badd3aabda6709b125a0`
from b22 (8,433,871B transferred, 84,575,522B reconstructed); backups b22 and
7aaf remain. Runtime deploy064531 published
`9d817a7cbfb0e485f80523e95eda6f1b5b861e5312404f0eb0ee21a8a5b6176f`
from844 (40,437B transferred,467,579B reconstructed, including74,048B
optional library); backups3612 and844 remain. Audio-on Kalebo moving-pan
ON064812 passed audit with `prop_simplify=1` and a coherent frame: first
three moving windows24.6/24.2/24.9 FPS (24.57 mean), actual59.974Hz, 19
underruns/zero PCM drops, peak499,945,472B/failcnt0. Same-game/runtime OFF
065129 changed only the simplifier and passed: moving23.6/23.7/24.2 FPS
(23.83 mean), actual59.971Hz, 23 underruns/zero PCM drops, peak508,723,200B/
failcnt0. ON is +3.1% in this pair, not yet >30. The first six summaries
after each performance marker averaged167,075 vs220,465 selected indices;
tick300-aligned samples averaged169,111 vs219,444.5 (the OFF first sample may
straddle start). Single captures preserve recognizable buildings/route;
near-camera, temporal and other-level quality remain unproven. Image moved
zero-copy054810→064812→065129; guarded065611 removed only image-free064812.
Preserve saves/data/disputed060123. The option remains exploratory,
all-distance and excluded from playable target acceptance.

Workflow-only review06:46 recommends assessing PGO key impact before ARM
builds that add Cargo dependencies, predeclaring movement-phase extraction
using the tick300/input marker, and preparing receipt-derived publication
and ON/OFF commands during compilation. Static061823 and dynamic063458 took
326.448/309.239s; the former revealed the key loss and was never deployed.
Cleanup→game deployment request took122.957s including preparation and
interpretation; recoverable share unknown. Next workflow review07:16 UTC.

**PGO-key regression and dynamic-library pivot, 2026-11-07 06:27 UTC:** The
statically linked ARM candidate061823 built and its ABI closure passed, but
adding the `cc` build dependency changed rerac's compiler-unit identity. Its
build reported tens of thousands of zero-count missing-profile warnings,
including existing hot `update_tie_lods` and world-index paths; the old
candidate had matching profile keys with specific positive-count mismatches.
Zero discarded counts did not imply profile retention. The static candidate and
runtime062513 were not deployed. Cargo.toml/Cargo.lock and build dependency
were restored; the opt-in simplifier now uses `dlopen` only when enabled, with
the pinned MIT source compiled as an optional small runtime library. Focused
Rust and four harness tests passed. Native063043 passed audit with a coherent
scene and actual loader marker; six existing summaries after the logged tick300
pan start averaged177,446 vs221,666.5 after tick300 in older OFF060752, about
20.0% fewer selected indices. The earlier six stationary173,049 samples were
corrected, not used for the gate. ARM build063458 passed and restored compiler
unit `rerac.1cd8a0ea5baf1429`, with the same15 positive PGO mismatches/counts
as050129 and only three new zero-count simplifier setup warnings. ABI closure
passed without a new libstdc++ game dependency. Runtime064040 passed with a
74,048B optional AArch64 library and MIT license; neither is deployed yet.
One necessary
future game reconstruction remains, but later library changes can use a small
runtime update. No game-data recheck or device write occurred.

**Historical static-link simplifier integration, 2026-11-07 06:10 UTC:** The
same-candidate native OFF060752 measured first-six index mean218,192.5 vs
ON060447 178,646 (−18.1%); native FPS276.26 ON vs278.72 OFF, both ~60Hz.
This confirms work reduction, not Mali speed. The single captured view retains
the major structures/route, but near-camera, temporal and all-level quality
remain unknown. Source now vendors pinned meshoptimizer v1.3 MIT subset and
statically links its simplifier in Linux vertex-data builds. Default-off typed
`prop_simplify` is Kalebo-only and excluded from target acceptance. Focused
Rust and three harness tests passed; static-link native061520 passed audit,
activated the option and selected mean177,294 in its first six moving samples,
with coherent major structures. Conditional ARM PGO build061823 is active,
source archive frozen; its pending PGO/ABI result gates runtime build and the
preauthorized matched hardware pair. The
0.5-unit displacement rejection/radius expansion bounds culling only; relaxed
topology and triangle reordering can still affect seams, openings and alpha.
Current game b22, runtime844 and image054810 remain on SD2; device idle.

Workflow-only review06:16 recommends deciding one bounded follow-up before
removing a prototype, precomputing exact matched OFF commands during ON, and
publishing one game for both device legs. Previous result-to-next-compile was
296.541s including reapplication (its isolated cost unknown); the ON060447
receipt→OFF launch gap was61.844s including review. Each avoided game
reconstruction saves about84.6MB; no unnecessary publication was identified.
Next workflow review06:46 UTC.

**Aggressive local mesh simplification screen, 2026-11-07 06:05 UTC:** After
the locked-border screen055746 missed its work gate, the temporary bridge was
restored for one deliberately stronger variant: permissive seam/border
collapse with absolute0.5-unit error target, actual per-vertex movement capped
at0.5 and affected tie radii expanded outward by0.501. Texture/mip groups and
alpha eligibility remain separate; it can visibly damage seams and is local
only. The focused real-library grid test passed. Native Kalebo audio-on moving
pan060447 passed audit and activated the simplifier; first-six selected-index
mean178,646 vs older OFF053426 220,353 (−18.9%), below the original25% screen.
Root inspected the saved image: main building, openings and route remain
recognizable with small detail changes; this does not establish temporal or
broad-level quality. Because an ~19% work reduction could still matter on Mali,
root explicitly revised the coarse gate and requested a same-candidate OFF
for attribution before deciding whether significant ARM integration is
worthwhile. No ARM/device work or data check requested. Game b22/runtime844
remain published and the reusable image is in run054810; device idle.

**Vertex-moving prop simplification screen, 2026-11-07 05:58 UTC:** The
same-build cap120/cap200 pair confirmed +8.9% in the moving sample, but
cap120 removes a major building and still runs below30 FPS. A new default-off,
local-only meshoptimizer feasibility bridge tests `simplifyWithUpdate` with
interior seam relaxation, true border locks, texture/mip groups and resolved
color/UV attributes. It uses the already-local pinned library; there is no
device dependency. Unlike the prior endpoint-only simplifier, it can move
positions and interpolate UV/color; it is lossy and has no device-ready bounds
or transition policy. Its focused grid test passed with the actual library.
Native audio-on moving-pan055746 passed its audit and activated the bridge;
the first six existing post-start selected-index totals averaged216,946.5 vs
220,353 for saved different-build OFF053426 (−1.5%), well short of the25%
work screen. This cross-build comparison is a rejection screen, not a speed
claim. No matched OFF, ARM or device run followed; the temporary bridge,
forwarding and prototype were removed, and frozen055746 retains the source.
Game b22 and runtime844 remain published; runtime image is in run054810,
device idle. No game data recheck, new profiling or device build for the prototype.

**Workflow review, 2026-11-07 05:46 UTC:** Prepare matched controls before the
ON leg when older receipts differ in another option; native chunk ON result to
OFF launch took116.080s including interpretation/preparation, recoverable
share unknown. Start replay-option cases from complete existing fixtures; the
new `--unset` case initially lacked candidate directories. Chain already
authorized settings screens and image cleanup when feasible; 160p result to
cap120 request was134.030s including cleanup and the next decision. Skipped
physical controls avoided roughly120s estimated SSH wall each, based on two
observed runs. Next workflow-only review06:16 UTC.

**Kalebo resolution screen, 2026-11-07 05:42 UTC:** The no-build audio-on
160p run053836 used game b22/runtime844 with saved032717's moving pan and
other settings. Its first three windows were 23.0/23.2/23.2 FPS (23.13 mean),
below the 25.2 screen against the older 192p reference's 24.0; no same-build
control was run. Overall26.16 FPS /59.808 actual ticks/s, p95/max52.53/62.36ms,
20 cumulative underruns, zero PCM drops, peak501,637,120B/failcnt0; audit
passed. The frame retains structures and the character but small sign text
is softer. The older 160p/192p comparison was also neutral but used an older
build and ~50 actual Hz; neither establishes a display pacing ceiling.
`benchmark_command.py --height` and its single focused test passed. Runtime
image moved zero-copy052509→053836; guarded054121 removed only image-free052509.
No deployment, data check or SD1 writes occurred. A no-build, audio-on cap120
moving-pan screen054254 on b22/runtime844 then completed as a deliberately
incomplete visual upper-bound probe. First three moving windows were26.2/26.0/
26.1 FPS (26.10 mean), below the predeclared26.4 screen against different-build
cap200 reference032717's24.0; no same-game control was run. Overall28.81 FPS /
60.016 actual ticks/s, p95/max47.42/54.18ms, 19 underruns, zero PCM drops,
peak522,502,144B/failcnt0 and audit passed. The frame omits most of the large
connecting building. This is not a matched gain claim or a playable pass.
Image moved zero-copy053836→054254; guarded054530 removed only image-free053836.
After reviewing the result, root deliberately revised the initial cutoff: the
26.10 mean was only0.30 FPS short of an arbitrary 10% screen, and an ~8–9%
increment could matter toward30. Same-game/runtime cap200 control054810
measured first-three windows23.7/24.0/24.2 (23.97 mean), so cap120 is +8.9%
in this one pair. Actual rates60.016/59.933 Hz, audio both19 underruns/zero
PCM drops; peaks522,502,144/519,000,064B, failcnt0. The first-three selected
index counts were129108/123696/124290 vs220704/220704/219480. The cap120
image remains visibly unacceptable and neither result reaches30 moving FPS.
Image moved zero-copy054254→054810; guarded055048 removed only image-free
054254. No extra game write or dataset recheck.

**Aridia automatic preset and Kalebo chunk prototype, 2026-11-07 05:28 UTC:**
Audio-on physical Aridia02 run052509 used game b22, runtime844621 and
`planet-performance` with both explicit prewarm overrides omitted. The
level02 policy marker reported additive=true/fade=true/translucent=false;
all four exact AREF8 pipelines plus additive were ready before measurement.
Six windows were 33.3/33.1/32.6/32.7/33.1/33.0 FPS, actual 59.835Hz,
maximum frame63.72ms; 19 cumulative underruns, zero PCM drops, peak
480,145,408B/failcnt0. Normal audit passed. This confirms automatic activation
and absence of the former one-second hitch in this stationary sample, not an
all-level claim. The image moved zero-copy051805→052509; guarded052750 removed
only image-free051805. Game b22 and runtime844 were already published; no new
device writes were needed for deployment.

Default-off Kalebo fixed-prop chunk culling has been rebased from archived
Pokitaru work onto the U16 selection path. It keeps original triangle order,
uses conservative chunk spheres and fails open for invalid bounds or a
non-single/invalid view; camera frustum and view count invalidate its cache.
Two focused Rust tests passed, and native audio-on pan053029 activated chunk
culling with a coherent frame and clean audit. Same-candidate OFF053426 had
the same receipt except the cull option. First-six comparable selected-index
means were 204,667 ON vs 220,353 OFF (−7.1%); ON evaluated substantially
more selection groups and measured 278.06 vs281.06 native FPS. Both ~60Hz.
This missed the 20% local work gate and lost native speed, so the temporary
prototype was removed with no ARM/device work. Frozen source053029 retains it.
Replay
helper `--unset` now releases explicit prior options back to the automatic
preset; its targeted test passed after fixing a missing fixture directory.

**Kalebo cap result and workflow review, 2026-11-07 05:17 UTC:** Physical
aggressive selective-cap ON051339 on game b22/runtime3612 with audio and the
moving pan had first three windows 23.6/23.9/23.7 FPS (23.73 mean) versus
the earlier different-build baseline032717's 24.0, below the 24.5 screen.
Overall 26.609 FPS / 59.945 actual ticks/s; target unmet. No cap-OFF control
was justified; the aggressive-only source edit was removed after the game
was frozen. The optional shader packed-varying screen is queued on the same
game/runtime with selective cap OFF; its gate uses the prior run only for
screening and requires a same-game OFF for a gain claim. Image custody and
audio/memory details are being collected by the device agent.

**Packed-varyings hardware screen, 2026-11-07 05:22 UTC:** ON051805 used
game b22/runtime3612, selective distance OFF, U16/guard, audio and the same
moving pan. The private overlay and audit passed; first moving windows were
24.2/24.3/24.1 FPS (24.20 mean) against earlier different-build032717's 24.0,
below the 25.2 screen, so no same-build OFF was run. Overall 26.81 FPS /
60.008 actual ticks/s, p95/max 50.18/60.15ms, 20 cumulative underruns, zero
PCM drops, peak 536,301,568B and failcnt0. The single capture is coherent.
This is not a gain claim. The temporary shader overlay and its forwarding
plumbing were removed from the worktree; its frozen runtime and native source
archives retain the experiment. Guarded052140 removed only image-free051339;
the reusable image moved zero-copy to
`/mnt/sdcard/rerac/lab/runs/20261107T051805Z-device-game-ec434cf8cf9d/runtime.squashfs`.
Device idle; game b22 with backups 7aaf/c6a348, and runtime releases3612,
844621 and b93d8a. Prior runtime candidate034528 predates this overlay and
may be reusable with the restored source; check normal compatibility as part
of any next requested run, not by touching the game dataset. The Aridia preset
remains in game b22; its exact preset activation on device has not yet been
measured.

Workflow-only review05:16 recommends explicit test→render continuation with
the complete command, treating structural shader checks as preparation for
the same planned GPU screen, and preparing ready runtime work during ARM
compilation when source/Cargo ownership allows. The earlier test→render gap
was about three minutes, with its recoverable part unknown; the failed 4s
shader screen found a genuine interface defect. Next workflow review05:46.

**Kalebo stronger selective cap and shader screen, 2026-11-07 05:03 UTC:**
The default-off Kalebo cap now uses `clamp(45*radius,80,200)` instead of the
neutral moderate rule. Its focused bounds test passed 1/1. Native audio-on
continuous-pan045431 used the current U16/fresh/relevant/guard settings and
passed the normal audit; 280.60 FPS / 60.00 actual ticks/s on the host, not a
Mali estimate. Frame045431 retains the plaza, route and primary building;
prior archived views show a missing distant chimney top. This is an accepted
kind of visual tradeoff, but moving hardware performance is still unknown.
ARM PGO ThinLTO build050129 passed, batching this opt-in candidate with the
tested Aridia level02 preset change; its 18 PGO warning names/counts match
042328. Focused private-overlay/replay/acceptance/mount union050708 passed
4/4 and bridge runtime050742 built. Guarded050942 removed only oldest inactive
game497b4c and runtime842a. Game deploy051109 published
`b22a86f08c5da17a9f6055c90002bff7b08fa9f74fe86d89120db1ca749f8ef4`
(341,459B transfer, 84,562,464B reconstruction), with 7aaf and c6a348 as
backups. Runtime deploy051141 published
`3612fd4b890c21b40fa99d834a43078a00fb7882abf656ccd302f68398cc2433`
(17,182B transfer, 393,648B reconstruction), backups844621 and b93d8a.
Current reusable image remains at Kalebo044042; the agent is preparing the
authorized selective-cap moving pan with conditional same-game OFF, followed
by a packed-varyings ON screen. Preserve SD2 user data/saves/disputed060123.

A separate native-only packed flat-varyings shader overlay initially failed
because the fixed-prop define was vertex-only and its interfaces differed.
The corrected all-prop overlay passed same-candidate replay045935: 278.35 FPS
vs280.60 baseline, visually coherent, clean shader audit. This is locally
neutral and not a Mali prediction. Private-runtime plumbing for an optional
small-write hardware screen passed four focused cases and built as runtime050742,
now deployed as 3612fd. Fog is byte-clamped in
tie_lod.rs, K is signed 12-bit, tint is two-bit LOD. Keep the overlay
experimental and compare same-game/runtime with identical pan/audio settings.

**Aridia matched prewarm and Kalebo moving screen, 2026-11-07 04:45 UTC:**
On the same game7aaf/runtime844 with audio and additive prewarm, Aridia fade
ON043336 produced 33.063 FPS / 59.693 actual ticks/s, max frame 61.67ms,
with all four fade pipelines and additive ready before the measurement.
Fade OFF043608 produced 32.008 FPS / 57.755 ticks/s and a 983.64ms frame at
2.883s. ON/OFF recorded 20/19 cumulative underruns, zero PCM drops, peaks
477,368,320/506,302,464B and failcnt0; normal audits passed. This is one
stationary comparison, not a whole-level guarantee. The level-aware preset
now enables additive/fade for level02 in source, with matching host audit and
policy test edits. Focused Rust policy and host audit tests each passed 1/1;
ARM publication remains pending. The
device still uses game7aaf, where level02 fade is explicit-only.

Guarded043957 removed only image-free040641 and043336. Kalebo moving
selective-cap ON044042 completed with game7aaf/runtime844, U16 and audio:
the normal audit and selective marker passed, but first three moving windows
were 23.0/23.5/23.5 FPS (23.33 average) versus the different-game reference
032717's 24.0 average, below the 25.2 FPS screen; no OFF was run. Existing
first-six selected-index means were 211,986 versus 218,511 (−3.0%). Overall
26.313 FPS / 59.954 actual ticks/s, max 59.17ms, 21 cumulative underruns,
zero PCM drops, peak 496,021,504B and failcnt0. The runtime image moved
zero-copy to /mnt/sdcard/rerac/lab/runs/20261107T044042Z-device-game-c790c37d9306/runtime.squashfs;
guarded044414 removed only image-free043608. No dataset recheck.
Host-only workflow review found that the prior 24KiB changed-block estimate
requires consuming the active release; retained backups differ by 75.9MB or
more. Existing immutable vfat releases are unchanged; safe journaling and
recovery require separate design, so no in-place patch has been attempted.

Workflow-only review at 04:46 recommends pausing documentation edits until a
build runner confirms source archive completion, using native receipt replay
for saved-setting tickets, and batching changes in necessary game publications.
The archive retry stopped before compilation; recoverable delay is unknown.
The invalid native screen cost 31.838s, not its reused 84.987s compile; each
avoided game publication saves about 84.56MB reconstructed. The failed Kalebo
gate skipped a control estimated at 118s. Next workflow review 05:16 UTC.

**Aridia fade experiment and SD-write finding, 2026-11-07 04:34 UTC:**
An explicit-only level02 extension of the existing static-actor AREF8 fade
prewarm passed two focused policy tests and native041847: four AREF8 variants
and additive were exact-ready before measurement. The first ARM attempt
stopped before compilation because the owner changed a workflow note during
source freezing; retry042328 passed with the previous build's same15 nonzero
PGO mismatch names/counts. Guarded043053 removed only oldest game7ee6e2e5;
game-only delta043125 published
`7aaf2a695040e232fea5a3b313f0248fe9c813de341c4d9d427a175abd5ef20f`
from c6a348;7,923B compressed transfer reconstructed84,562,464B. Backups are
c6a348 and497b4c9d. Runtime844621 and its two backups are unchanged. Aridia
audio-on 30s ON043336 is active on image040641; OFF on the same build is
conditional on all queued pipelines ready and max frame <500ms. Then the
agent is authorized to screen existing moderate Kalebo selective prop distance
on the moving pan, with U16/audio/guard and same-game OFF only for >=5%
initial gain. Preserve SD2 user data/saves/disputed060123; no data recheck.

Host-only same-offset comparison of the preceding and this game executable
found6/20,579 changed 4KiB blocks (24,576B in those blocks), unlike earlier
game pairs where nearly every block changed. This suggests a potential
candidate-specific SD-write reduction, not a measured safe device method.
Existing immutable releases are not modified in place; a workflow-only review
is investigating crash recovery and backup/provenance requirements.

The native runner now records bounded supported `RERAC_NATIVE_*` inputs in
`native-input-options.json`; `tools/handheld/src/native_replay.py` replays a
receipt with explicit candidate and named overrides, scrubbing inherited
native switches. Three focused helper/integration tests passed. Older runs
without receipts fail closed; this did not rerun any game-data check.

**Level-aware preset published, 2026-11-07 04:00 UTC:** Both measured
promotions were batched in game034549; its ARM build passed with the same18
PGO mismatch names/counts as the previous physical candidate. Runtime034528
and game034549 were delta-published after guarded035200 removed only oldest
game361bf382 and runtime4653889d. Active game is
`c6a3483725769487d5965410ade3e56590406055c525c4fd812bf1deb25f7024`
(deployment035305;3,791,357B transferred/84,562,464B reconstructed), backups
497b4c9d and7ee6e2e5. Active runtime is
`8446214f8374b037cd6a5e4fb04fe43a67c104079de1c82dbc7b7a42399aec21`
(deployment035401;9,869B transferred/391,659B reconstructed), backups
b93d8a05 and842a7ca6. Preserve shared data/saves/disputed060123.

Batalia08 preset screen035542 passed:36.748 FPS /59.080 actual ticks/s,
max65.63ms, all five-second windows >30, all four AREF8 pipelines ready
before measurement; audio async,23 cumulative underruns, zero PCM drops,
peak464,736,256B and failcnt0. One stationary intro sample, not a whole
level guarantee. The existing image moved zero-copy032921→035542.
Kalebo16 preset moving screen035955 passed normal audit with U16 auto marker,
26.60 overall FPS /59.955 actual ticks/s, first three moving windows
23.7/24.1/23.8, p95/max52.01/64.34ms. Audio async,21 cumulative underruns,
zero PCM drops, peak528,314,368B and failcnt0; target_met=false because the
moving scene remains below30. Image moved zero-copy035542→035955 and
guarded040259 removed only image-free032921/035542. Aridia02 audio-on
stationary screen040333 reproduced a980.48ms stall about3.086s into its
measurement;32.08 FPS /57.80 actual ticks/s, windows32.6/27.1/32.8/33.1/
33.4/33.0, audio15 cumulative underruns and zero PCM drops, peak474,705,920B,
failcnt0. The preauthorized same-game additive-prewarm control040641 is now
complete: exact additive pipeline ready before measurement, but a948.79ms
stall still occurred about2.954s into the window. Control measured31.98 FPS /
57.667 actual ticks/s, windows32.8/26.6/33.0/33.3/33.2/33.0; audio18
cumulative underruns and zero PCM drops, peak476,319,744B, failcnt0. One pair
does not support additive prewarm as the fix. Image moved zero-copy to
`/mnt/sdcard/rerac/lab/runs/20261107T040641Z-device-game-7ff14c24c45e/runtime.squashfs`;
guarded040942 removed only image-free035955/040333. Device idle.

**Kalebo strip prototype in progress, 2026-11-07 04:07 UTC:** Original retail
tie strips are triangulated before batching. A default-off local prototype
reconstructs sequential U16 triangle strips per existing selection group,
with even degenerate-connector blocks, exact ordered/wound triangles,
same-flat-attribute checks and full-mesh fallback for malformed/unsuitable
or <10%-saving batches. No restart token is emitted; indices65535 and above
fall back. Two focused CPU tests passed. First native041146 omitted the
requested U16/audio/cap/script options and is invalid; corrected same-binary
ON041523 activated strips with the full intended workload and clean renderer
audit. Across70 existing selected-index summaries it averaged179,652 vs
198,728 for saved U16-list024837 (−9.6%), missing the predeclared20% gate.
Its scene was coherent, but no matched OFF, GPU correctness, ARM or device
test followed. Prototype and switch removed; frozen041146 retains source.
The comparison crosses builds and is an index-work screen, not an FPS claim.

**Preset integration and workflow review, 2026-11-07 03:47 UTC:** Batalia
fade prewarm and Kalebo U16 indices are now enabled in the level-aware
`planet-performance` game preset, with explicit overrides and reviewed
request-scoped runtime compatibility. Batalia's focused policy/audit tests
passed, and U16's preset policy test and four client/replay/compatibility
harness tests passed. These are source changes, not yet on the handheld.
Updated bridge runtime034528 passed; ARM PGO build034549 is running. One
runtime-only shortcut was rejected because process-start settings cannot
follow later planet travel; do not claim it supplies the preset on the
currently deployed game. Batch both promotions in the next game publication.

Workflow-only review found no material new waste: four physical legs spent
about532.2s in SSH, including524.3s remotely, with runtime images moved
zero-copy. Continue preparing receipt-derived retention/publication while a
build runs, batch ready promotions, and overlap ready host-only tests with a
frozen device OFF leg when Cargo/GPU ownership permits; actual time saved is
unknown. The failed prediction screen skipped an estimated39s OFF render and
an unsupported ARM/device cycle. Next workflow-only review04:16 UTC.

**Batalia hitch and Kalebo U16 physical pairs, 2026-11-07 03:33 UTC:**
Combined game030749/runtime030720, audio+async. Batalia08 60s stationary
intro, additive ON and fade-only ON031856: 36.78 FPS /58.956 actual ticks/s;
all four AREF8 fade pipelines and additive were ready before measurement;
maximum frame58.22ms, no interval >75ms. Same-game/runtime fade OFF032130:
35.97 FPS /57.063 ticks/s and two intervals940.90/947.10ms starting at
29.362/30.302s, roughly4–5s after scene control returned. First pair supports
prewarming the selected fade variants for this reproducible hitch; it does not
establish universal cause or whole-level performance. Audio on, zero PCM
frame drops;22/19 cumulative underruns; memory451,895,296/486,723,584B,
failcnt0. Both audits passed. The source now enables additive/fade prewarm on
Batalia in the existing `planet-performance` preset; this later source change
has focused policy/audit tests passed but is not in deployed game030749.

Same-game/runtime Kalebo16 30s moving pan, cap200, fresh indices, guarded hold
and audio: U16 ON032717 first three five-second windows23.8/24.1/24.1 FPS
versus OFF032921 22.1/22.8/22.6, or24.00 vs22.50 (+6.7% directional).
Whole windows23.8/24.1/24.1/24.1/29.2/29.7 vs22.1/22.8/22.6/22.7/28.6/29.6;
overall26.724/25.881 FPS and59.979/59.618 actual ticks/s. Audio on, zero PCM
drops,18/22 cumulative underruns; memory509,030,400/529,666,048B, failcnt0.
Both audits passed and captures retain scenery; one pair does not establish
whole-level performance. U16 remains an opt-in exploratory switch and target
acceptance remains false pending promotion/review. The build had PGO hash
mismatches, including world-index and tie paths; counts are not timings and
same-binary comparisons isolate the requested options.

Active game release `497b4c9dfedecdd75f9bc9a131a6000da6a4b844450a45d84308134cb2a94a8c`
(deployment031536;13,618,969B transferred/84,562,080B reconstructed), backups
7ee6e2e5 and361bf382. Active runtime
`b93d8a054b69bc828ebbb74e59916f071a31ae6b104efd44001a26715c76a6a6`
(deployment031651;9,864B transferred/391,496B reconstructed), backups
842a7ca6 and4653889d. Receipt031444 removed only oldest c9f708fc/80c6f157;
receipts032623 and033300 removed only image-free023805/031856 and032130/032717.
Reusable runtime image is
`/mnt/sdcard/rerac/lab/runs/20261107T032921Z-device-game-7c9c004186ed/runtime.squashfs`;
all moves copied zero bytes. User saves/data and disputed060123 preserved.

An optional bounded predicted-camera guard passed focused certificate tests
but missed its paced local eligibility gate: ON033901 reused30–33/60 moving
tie decisions against26–28/60 for the prior one-frame guard, below the
predeclared38/60, and selected geometry was not consistently lower. Its
predicted-anchor marker appeared and the scene was coherent; the normal audit
also failed because its existing tie-cache marker was absent. Local audio
reported948,800 dropped frames (no claim about handheld sound). The failed gate
made an OFF run, ARM build and device write unnecessary. The temporary
prediction code and native switch were removed; its frozen source remains
with033901. The U16 and Batalia fixes are being promoted in the performance
preset, with focused policy/forwarding tests pending for the U16 promotion.
No new profiling or dataset check.

**Workflow review, 2026-11-07 03:16 UTC:** Prepare conditional OFF before ON;
the last local result-to-control gap was77.3s including useful interpretation,
with recoverable share unknown. Include exact feature flags, filters and
nonzero expected test count and save output/exit status in the first ticket;
this prevents losing results at compaction and rerunning only for missing
output. Use direct documented `podman exec ... cargo` rather than a login shell
that resets PATH. ARM build315.554s served the batched candidate. Next
workflow-only review03:46 UTC.

**Batalia08 hitch and U16 index work, 2026-11-07 02:50 UTC:** Current
game230411/runtime021657, audio async, stationary intro and former221308
settings: physical023805 averaged35.60 FPS /57.263 actual ticks/s. The
post-start five-second windows were 36.1/37.3/38.1/40.5/38.1/40.9/22.2/
34.7/35.4/35.3/35.2/35.0; two pauses of938.46/975.13ms recurred at about
29.149/30.087s, adjacent to the scene's return to gameplay. Audio had20
cumulative underruns and zero dropped PCM frames, peak496,070,656B and
failcnt0. This reproduces the old hitch; FPS target_met alone does not mean
the pauses are fixed. Existing runtime image moved zero-copy to
`/mnt/sdcard/rerac/lab/runs/20261107T023805Z-device-game-43a3f5c996a9/runtime.squashfs`;
guarded024354 removed only image-free021818. No dataset check. An opt-in
Batalia extension to the existing static-actor fade prewarm is in the
worktree, untested and not yet built for ARM; compare explicit fade ON/OFF
on the same game with exact ready markers if local testing passes.

An optional fixed-prop U16 index experiment is also in the worktree. It
preserves logical indices/order and uses U32 fallback for oversized batches;
GPU writes and initial allocations pad odd counts without changing logical
draws. Two focused range/selection tests passed. Fresh native Kalebo screen
024837 compiled successfully and is running on its frozen candidate; an OFF
control is conditional on its predeclared screen. The Batalia edit above was
made after that compile completed and is not in the frozen024837 game. No
U16 performance or visual acceptance is established yet.

Native same-candidate pan024837/025154 measured279.315/278.213 FPS,
59.996/59.988 ticks/s (+0.40% ON); both audits passed and captures were
coherent, though sky/traffic motion prevents an exact image comparison. This
is effectively neutral locally, not a Mali result. The U16 path remains
default-off; a handheld screen may be batched with a needed Batalia game
publication to avoid a separate large reconstruction. Device-option plumbing
passed four focused harness checks; a direct-client restriction addition and
two Batalia eligibility cases also passed their changed filters. Both Batalia
policy tests passed (2/2). Native Batalia025747 queued four AREF8 variants,
all exact pipelines ready within39 frames, with additive ready at frame9 and
no timeout; audit passed. Two feature-enabled U32 selection/visibility tests
passed after a featureless invocation selected zero and a terminal result's
output was lost; recovery output is saved at
`work/handheld/20261107T030507Z-u32-index-regressions.log`.

Combined default-off game build030749 is running with the established ThinLTO
and explicit three-scene PGO profile; bridge runtime030720 passed. The
existing AREF96 switch now also permits Batalia for a possible later screen,
but remains off in the first comparison. Do not deploy before the build and
PGO warnings are reviewed. Before any publication, select the oldest inactive
game release using receipt `work/handheld/20261106T174920Z-deploy-5e5c79bc05e9/deployment.json`
and the oldest inactive runtime using
`work/handheld/20261107T015726Z-deploy-32a5e01e745f/deployment.json`;
the active game230411/runtime021657 and the other backups remain. This
corrects the historical ordering: runtime80c6 (015726), not4653 (021009),
is the older retained runtime. Shared data, user saves and disputed060123
must stay untouched.

**Workflow review, 2026-11-07 02:46 UTC:** Independent host-only tests can
overlap cleanup of a frozen device run when ready, with exclusive Cargo
ownership and no competing GPU work. A mistyped test filter selected only one
of two requested tests; select the missing test directly and copy exact names
and expected counts into future tickets. Keep resolved replay commands with
their receipts for equivalent workloads. The cleanup and selection delays'
recoverable shares are unmeasured; connection setup was 2.097s of145.937s SSH
wall on023805, so no transport redesign is justified. Next workflow-only
review03:16 UTC.

**20-byte fixed-tie vertex screen, 2026-11-07 02:33 UTC:** A temporary
Kalebo-only prototype used a shared 1/64-unit world-position grid and s16
XYZ/tag, exact s16 UVs, packed mip metadata and RGBA, retaining indices,
LOD, shader fog and draw order. Float fallback used the same position grid.
The focused packing/range test passed. Native pan022947 activated both compact
and fallback paths, showed a coherent endpoint and clean shader audit, and ran
275.51 FPS /59.995 actual ticks/s versus saved different-candidate OFF215351
272.02 FPS (+1.28%), below the predeclared +5% gate. Markers do not establish
visible packed coverage; the cross-build FPS is a screen, not a gain claim.
Review found the sphere-expansion guard needs actual baked/fixed eligibility
and outward rounding before any further use. The prototype and local switch
were removed without an OFF pair, ARM build, device write, new profiling or
game-data check; the ON source archive preserves the experiment.

**Workflow review, 2026-11-07 02:16 UTC:** Supported overlays continue to
reconstruct roughly0.39MB runtime rather than84.57MB game releases; use
receipt-derived retention and zero-copy image custody. Two neutral screens
skipped conditional controls, avoiding an estimated237s SSH wall based on the
observed118.667s control. Position ON result→control request took58.254s;
cleanup receipt→deployment request took47.083s and19.390s in two later cases,
with deployment itself about1.3–1.4s. Prepare already-authorized conditional
commands earlier, while noting these gaps include interpretation/preparation
and their recoverable portions are unknown. No new redundant verification
identified. Next workflow-only review02:46 UTC.

**Fixed-tie clip-depth screen, 2026-11-07 02:11 UTC:** A private shader mode
uses clip W for fixed-tie view depth under the tested GameProjection; other
projections still require a fallback before playable use. Seven focused
union-filter tests passed; no-build frame660 screen020749 showed a coherent
view and clean shader audit versus normal215111. Runtime-only build020904
passed. Guarded020949 selected oldest runtime from deployment receipt013153
and removed only that release. Runtime delta021009 passed; physical visible-
scene audio-on pan021040 has been dispatched on the same game, with a normal
same-runtime control conditional on >=5% moving-window improvement. Await
the agent's terminal result and custody receipts. No ARM game rebuild/deploy,
game-data recheck, full verification or new profiling.

021040 completed: first moving windows22.5/22.8/22.6 vs normal232003's
22.6/22.7/22.9, so it failed the +5% gate and no normal control ran. Overall
25.897 FPS /59.861 actual ticks/s; audio19 cumulative underruns, zero PCM
drops; peak539,963,392B and failcnt0. The read-only overlay and ordinary
audit passed, but this perspective-only diagnostic remains excluded from
playable acceptance. Runtime release021009 was
`4653889dbe898fa3e01e2451dba0553e1f9984863803634e35948c5dd07b91a9`,
delta transport50,084B and output389,203B. Runtime image moved zero-copy to
`/mnt/sdcard/rerac/lab/runs/20261107T021040Z-device-game-516a871ab557/runtime.squashfs`;
guarded021320 removed only image-free020100. Device idle.

Next local experiment in progress: a fixed physical atlas mip for fixed props
avoids their view-depth and mip-bias vertex calculations while preserving
geometry, lighting, fog, alpha equation and draw order. This changes texture
filtering/cutout coverage and remains diagnostic-only pending visual review.
Its use of a sentinel does not guarantee varying or attribute fetch removal.

Fixed-mip focused harness021528 passed7/7; no-build frame660 screen021551
preserved recognizable buildings, bridge and near rails with modest texture
differences versus215111 and clean shader audit. Runtime-only build021657
passed. The agent is proceeding with receipt-selected oldest-runtime fbb0
cleanup, small delta deployment and the audio-on visible-scene pan. A normal
same-runtime control is preauthorized only for >=5% moving-window gain. Await
its result and custody receipts; no game rebuild/deploy or game-data check.

Guarded021737 removed only runtime fbb0 via its deployment receipt. Runtime
delta021800 published `842a7ca68c8cfb0437af88f5a3b3b1965ea2a11a726ee17298f61a2facb4d3c1`;
prior4653889d and backup80c6 remain. Audio-on physical screen021818 has been
launched with zero-copy image source021040; await terminal result/cleanup.

Fixed-mip screen021818 completed: moving windows21.7/21.9/21.9 FPS versus
normal232003 22.6/22.7/22.9, so the +5% gate failed and no control ran.
Overall25.092 FPS /59.681 actual ticks/s, p95/max54.91/63.91ms; audio21
cumulative underruns, zero PCM drops, peak518,045,696B and failcnt0. The
private overlay and normal audit passed, but this approximate texture mode
is not promoted. Image moved zero-copy021040→
`/mnt/sdcard/rerac/lab/runs/20261107T021818Z-device-game-3293189cc657/runtime.squashfs`;
guarded022054 removed only image-free021040. Runtime delta transported52,045B
and reconstructed391,164B. Device idle. No game deployment, profiling or
game-data recheck.

**Fixed-tie position-only diagnostic, 2026-11-07 01:56 UTC:** Added a fourth
mutually exclusive private shader mode that transforms actual fixed-tie
positions then clips them, skipping remaining per-vertex inputs/outputs. CPU
selection/uploads/submission and background overdraw remain comparable to the
early/late clip experiments; compiler specialization and stale LOD backstops
still confound attribution. It is excluded from target acceptance. One
union-filter harness passed7/7; native no-build pan015403 passed shader audit,
showed fixed props absent and median193,827 selected indices versus the late
screen's same median. Runtime-only build015547 passed. The agent is preparing
receipt-based cleanup of oldest runtime ae6ae6, runtime delta publication and
the physical position-only screen against prior early/late comparisons. A
same-runtime late control is conditional on a >=5% gain over prior late.
No game build/deploy, new profiling or game-data check.

Receipt-based guarded015638 removed only runtime ae6ae6. Runtime-only delta
deploy015726 passed, publishing
`80c6f1570b5aa9ca8c2aa04598ee552ef4bcf2ec88fd2849b026aae61407fcfe`;
prior fbb0 and e41e remain. The agent is preparing the audio-on position-only
physical screen using the existing game and image source014712. Await its
terminal result and cleanup receipt; no new game release was deployed.

Position-only015802 and same-runtime late control020100 both completed cleanly:
first three moving windows25.1/25.4/25.5 versus22.1/22.5/22.7 (25.33 vs
22.43 FPS), actual59.866/59.926 ticks/s. Both omit fixed-prop raster and are
diagnostic-only. Position transform retains part of the early-vertex gain,
pointing toward other input/varying work but not isolating compiler/driver
behavior. Audio18/19 cumulative underruns, zero PCM drops; peaks522,739,712/
504,160,256B, failcnt0. Runtime image moved zero-copy014712→015802→020100;
the agent is performing the guarded cleanup of the two image-free predecessors.
Next in progress: a fixed-tie shader-only clip-W depth screen on normal visible
props, diagnostic until arbitrary-projection fallback is implemented. The
older guarded variant lost2.4% in a Pokitaru native screen; the new Kalebo
Mali signal motivates a no-game-copy device screen, not a speed claim.

The position/late control's image moved zero-copy to
`/mnt/sdcard/rerac/lab/runs/20261107T020100Z-device-game-c97c30a5e3bf/runtime.squashfs`.
Guarded020426 removed only image-free014712 and015802. Device idle. The
clip-W overlay is implemented and has been reviewed; focused local tests,
the normal-view screenshot and a runtime-only build are delegated.

**Iteration shortcuts, 2026-11-07 01:51 UTC:** The handheld harness accepts
repeatable `--harness-filter` options and selects their union once. The exact
retention launcher accepts `--release-receipt` for a user-selected completed
deployment and derives the full SD2 release path; its normal guard remains in
force. The union/filter and valid/invalid/failed/symlink receipt cases passed
in one focused harness invocation015055 (2/2 tests,0.84s test-runner time).
No device access, data recheck or broad test.

**Workflow review, 2026-11-07 01:46 UTC:** The early-mode runtime overlay
reconstructed386,495B instead of an84,567,200B game release; continue reusing
the frozen game and zero-copy image for supported diagnostics. Five separate
targeted harness invocation start times spanned32.759s, while their individual
request-to-result intervals totaled1.163s; the remaining31.595s included
orchestration/interpretation and is not all proven idle. The new union-filter
invocation ran eight focused tests in0.95s test-runner time; rerun only changed
or failed filters. Populate guarded retention targets directly from original
deployment receipts instead of transcribing long IDs from handoff prose: the
truncated-ID attempts did not reach the device, and their recovery time was
not isolated. Next workflow-only review02:16 UTC.

**Bank-free fixed-tie fog screen, 2026-11-07 01:44 UTC:** Added a third
private shader-overlay mode `approx_tie_fog`, mutually exclusive with the
early/late suppression diagnostics. Fixed props retain CPU-selected indices,
world geometry and alpha/depth passes; the shader skips the dependent fixed
LOD/fog bank and derives smooth fog from existing view depth and fog uniforms.
This is not a playable target pass: startup, missing selections, rebuilt
allocations and transitions need a Rust readiness guard before promotion.
Eight focused tests passed in one newly supported multi-filter harness run.
Native frame660 screen014224 on the frozen214635 binary preserved buildings,
bridge and foreground with subtle fog differences versus normal215111; the
shader audit was clean. Runtime-only build014342 passed. The test agent has
been instructed to remove oldest runtime140c44 under guard, delta-deploy this
runtime and run the audio-on visible-scene pan against normal232003, with a
same-runtime normal control only if the first three moving windows improve by
at least5%. Await terminal results and exact image/cleanup receipts. No game
build or deploy, data recheck, full verification or new profiling.

The first cleanup ticket had a truncated historical runtime ID and failed
locally before device access; a separate mistyped command was rejected by
auto-review before execution. The exact ID was recovered from deployment
receipt231738 and corrected above. Guarded014602 removed only that oldest
runtime140c…e4d8c. Runtime-only deploy014623 published
`fbb0adee884c4828ca770ca56d1d7306b82461cecc249c116e6c1e885bd8e9df`,
transferring48,790B and reconstructing387,909B. The agent is launching the
physical screen with current image source013548; wait for its terminal result.

Physical fog screen014712 completed with visible structures and a clean audit:
moving windows22.2/22.6/23.1 FPS versus normal232003 22.6/22.7/22.9, well
below the +5% gate; no same-runtime control followed. Overall25.893 FPS /
59.751 actual ticks/s, p95/max53.96/69.07ms. Audio18 cumulative underruns
stable from tick601 through2403, zero audio frames dropped; peak523,993,088B,
failcnt0. The overlay was read-only private tmpfs and target acceptance false.
This is a neutral combination of removing bank access and adding fragment fog,
not a proof that either cost is zero. Runtime image moved zero-copy to
`/mnt/sdcard/rerac/lab/runs/20261107T014712Z-device-game-5f1116df44f4/runtime.squashfs`;
guarded014952 removed only image-free013548. Device idle.

**Fixed-tie early-vertex diagnostic, 2026-11-07 01:32 UTC:** Extended the
private-tmpfs shader diagnostic with a separate, mutually exclusive
`suppress_tie_vertices` mode. Fixed-tie vertex processing returns the existing
clipped position immediately; CPU selection/uploads and draw submission remain.
The derivative is independently capability-gated and hash-bound to the frozen
base shader; it cannot satisfy the playable target. Focused transformation,
mount, target-exclusion, replay and runtime-delta checks passed. No-build
native012833 activated the early mode with clean shader audit, a comparable
missing-prop view,59.988 ticks/s and median193,827 selected indices, matching
late-clip011108's median; native FPS282.61 is not a Mali estimate.

Runtime-only build013038 passed; deployment013153 published
`e41e68c065c44db7be144ee15f1e0418f0e11ef29a3c3af51a12227e58f3635d`,
transferring47,376B and reconstructing386,495B. Guarded013128 removed only
oldest runtime de3ecf; prior ae6ae6 and backup140c44 remain. The test agent is
launching the 30s audio-on early-vertex physical screen against late011634's
22.6/22.6/22.7 moving windows. A same-runtime late control is preauthorized
only if early improves those first three windows by at least5%; await the
agent's terminal result and custody receipts. No game rebuild/deploy, game-data
recheck, full verification or new profiling.

The same-runtime control completed: early013240 first three moving windows
26.2/26.5/26.3 FPS versus late013548 22.5/22.7/23.1 (~15.7% higher), both
audio on with60.017/59.618 actual ticks/s. Both omit fixed-prop raster, so
this implicates vertex/resource/primitive work but does not isolate shader
arithmetic; driver optimization may contribute. Early/late cumulative audio
underruns18/20, zero PCM drops; peak519,913,472/510,849,024B and failcnt0.
Zero-copy image custody moved011634→013240→
`/mnt/sdcard/rerac/lab/runs/20261107T013548Z-device-game-c1068759e9e4/runtime.squashfs`.
Guarded013849 removed only the two image-free prior runs. Device idle.

The next in-progress experiment uses the same private shader mechanism to
retain scenery but remove its fixed-LOD/fog bank lookup and approximate fog
from shared depth coefficients. It is diagnostic-only because first-frame,
missing-selection, level-switch and rebuilt-allocation readiness have not
been guarded. A normal visible-scene baseline is required; do not compare its
FPS to the intentionally clipped early/late diagnostics as if equivalent.

**Workflow review, 2026-11-07 01:16 UTC:** Reuse the qualified private
shader overlay for its supported diagnostic: runtime reconstruction was
385,521B versus the prior84,567,200B game reconstruction; arbitrary shader
replacement is not established. Prepare receipt-dependent retention and
deployment commands ahead of time: oldest-runtime cleanup completion to
deployment start was39.062s, and physical result to run-cleanup receipt was
113.952s, both including useful preparation/reporting with avoidable shares
unknown. Physical SSH wall118.537s contained116.349s remote execution and
2.188s transport, so connection tuning has no demonstrated material benefit.
The failed geometry gate saved an estimated38s control render. No duplicate
verification identified. Next workflow-only review01:46 UTC.

**Fixed-tie raster sensitivity preparation, 2026-11-07 01:14 UTC:** Added a
diagnostic-only typed `suppress_tie_raster` request. The updated launcher
derives a bounded shader override from the selected uncompressed game's exact
`assets/shaders/tie.wgsl`, stages it in the worker's private IPC tmpfs, mounts
it read-only only in that worker, and records base/override digests and target.
The game binary and release assets remain unchanged; old runtimes and
compressed candidates fail closed. The host checks the base manifest and
derivative hash, and the result is excluded from playable target acceptance.
The shader clips fixed props after their vertex work, retaining CPU selection,
uploads and draw submission. Changed background overdraw and possible driver
optimizations mean this is not an isolated fragment time.

Focused transformation, scope/path, private-copy, benchmark replay and runtime
compatibility checks passed; the read-only mount and target-exclusion filters
also passed. The exact-pan no-build native screen011108 used frozen214635,
showed fixed props missing with clean shader audit and 59.990 ticks/s; moving
selected indices averaged198,294 vs OFF215351's198,389. Native FPS277.22 is
not a Mali prediction. Runtime-only build011330 passed; a guarded removal of
oldest runtime540e, delta deployment based on231239 and the single audio-on
physical suppression screen have been delegated. No ARM game rebuild, game
release deployment, runtime-image copy, new profiling or game-data recheck.

Runtime-only deployment011455 passed: release
`ae6ae6fab8750f45fe6eb277d9efcba49709197ec253475e41b22de21fdc15cc`
transferred46,402B and reconstructed385,521B. Guarded011415 removed only the
oldest runtime540e; prior runtime140c44 and backup de3ecf remain. The
physical diagnostic011634 has been dispatched with the existing game release,
audio and exact pan, and runtime-image reuse.

**Fixed-tie raster suppression physical result, 2026-11-07 01:23 UTC:**
011634 passed its diagnostic audit; the read-only private-tmpfs receipt names
base shader e6246381…a28d03 and override ff6e4c6a…25cb40b7. Its screenshot
shows fixed structures omitted, while selection, uploads and submissions
remain. Moving windows were22.6/22.6/22.7 FPS versus lit232003's
22.6/22.7/22.9; overall25.851 FPS and59.798 actual ticks/s. Thus no material
gain was observed from suppressing fixed-prop rasterization in this one pair.
Increased background overdraw and driver vertex optimization confound stage
attribution. Audio on,20 cumulative underruns already at tick600 and unchanged
through tick2402, zero audio frames dropped; peak514,093,056B/629,145,600B,
failcnt0. Runtime image moved zero-copy005625→
`/mnt/sdcard/rerac/lab/runs/20261107T011634Z-device-game-6485e0af386c/runtime.squashfs`.
Guarded receipt `work/handheld/20261107T012158Z-guarded-retention-797b444f67df/cleanup-receipt.json`
removed only image-free005625. No game deploy, new profiling or data recheck.

**Kalebo no-light physical sensitivity, 2026-11-07 01:02 UTC:** Existing
game230411/runtime231239 and 232003's exact 30s continuous-pan request, with
only `no_light` enabled, no rebuild/deployment/data recheck or new profiling.
Run005625 logged `unlit (RC_NO_LIGHT)`; moving post-start windows were
22.6/22.9/22.7 versus lit232003 22.6/22.7/22.9 (both average 22.73 FPS),
with whole-window 26.025 versus 25.906 FPS and actual game 59.848 versus
59.669 ticks/s. This one comparison shows no useful broad no-light gain;
normal lighting remains preferred. It is an unplayable diagnostic that also
changes world colors, not a per-stage cost isolation. Audio stayed enabled,
17 cumulative underruns already present at tick601 and unchanged through
tick2404, zero dropped audio frames; no separate PCM/WAV capture. p95/max
55.16/66.35ms, peak501,723,136B under629,145,600B and failcnt0, audit passed.
The runtime image moved from232207 to
`/mnt/sdcard/rerac/lab/runs/20261107T005625Z-device-game-a4c104e0c498/runtime.squashfs`
with copied_bytes=0. Guarded receipt
`work/handheld/20261107T010022Z-guarded-retention-24789d606f3e/cleanup-receipt.json`
removed only the now-image-free232207 run; saves, data, releases and the
disputed060123 run remain. Device idle and Cargo/GPU ownership released.

**Color-aware prop simplification screen, 2026-11-07 00:53 UTC:** A
temporary local-only variant simplified the existing minimum LOD per baked
instance and contiguous texture/mip group, with resolved RGB and UV error
weights, opaque vertex alpha, topology borders and existing GS pass order.
This removed the earlier categorical color-slot edge locks. The focused FFI
grid test passed. Exact pan-script ON005018 activated the color-aware path,
retained coherent buildings/bridge/fence and had a clean audit; moving selected
indices averaged 197,808.8 versus saved different-candidate OFF215351's
198,388.8 (−0.29%), missing the 25% reduction gate. Native FPS was 279.30
versus 272.02 and actual ticks were 59.992/s; the different-build FPS is not
a matched improvement claim. No OFF, ARM or device run. Removed the temporary
bridge and restored physical230411 sources; no data recheck or SD write.

**Workflow review, 2026-11-07 00:46 UTC:** Three local screens compiled for
243.116s and rendered for 114.411s; stopping at their failed gates avoided
three additional OFF renders, estimated at about 114s. Decide any immediately
bounded follow-up before removing a prototype: the opaque simplifier was
removed and then restored for the alpha-textured screen, causing unmeasured
reapplication and review work (the changed eligibility still required a
build). Review affected existing test callers during implementation to avoid
the extra compile attempt caused by the missed signature; its repair cost was
not isolated. No device writes. Next workflow-only review 01:16 UTC.

**Alpha-textured simplification screen, 2026-11-07 00:44 UTC:** Restored the
local meshoptimizer prototype for one broader eligibility test, allowing
textures with alpha≤0x80 while retaining opaque instance palette slots,
existing GS passes/order, original minimum LOD, texture/mip grouping, weighted
UVs and border/color locks. `AlphaRange` does not distinguish binary cutouts
from translucency, so this was a visual approximation. ON004122 used the
exact pan script, emitted the marker, retained recognizable bridge/buildings
and had clean audit/shader logs. Moving selected indices averaged198,463 vs
saved different-candidate OFF215351's198,389 (+0.037%); FPS277.09 vs272.02,
both ~60 actual ticks/s. This fails the25% selected-work gate; no matched OFF,
ARM or device run. Removed the local bridge and restored physical230411
sources; pinned helper/license remain only in ignored `work/`. No profiling
or game-data check.

**Opaque prop simplification screen, 2026-11-07 00:39 UTC:** Local-only
meshoptimizer v1.3 (`9e1f07b159d3cb777f1c67ed31fc11fd117986f4`, MIT license
and source retained in ignored `work/meshopt-prototype`) was loaded via a
temporary native bridge. It simplified only the existing minimum LOD within
contiguous same-texture/sampler/mip groups with all-mip opaque textures and
opaque instance palette slots, locked borders and color-discontinuity edges,
weighted UVs and retained original vertex data. A focused FFI grid test
passed after correcting an existing test call signature. The exact pan-script
ON003550 emitted the simplification marker, had a coherent bridge/buildings
view and clean shader/GL logs, but mean selected indices were198,610 vs saved
different-candidate OFF215351's198,389 (+0.11%); native FPS273.41 vs272.02,
both ~60 actual ticks/s. This misses the predeclared25% selected-work gate;
no matched OFF, ARM build or device test. The marker proves some setup groups
simplified, not visible savings. Removed temporary bridge and restored the
measured physical candidate source. No profiling or game-data recheck.

**Per-cell uniform GPU-prop screen, 2026-11-07 00:20 UTC:** A temporary
fixed-Kalebo path used a distinct vertex layout, up to512 packed32-byte
prop records in each16KiB cell uniform, explicit actual-geometry AABBs,
per-cell materials, and a shared192-byte fog/object-mask frame uniform. It
bypassed CPU tie decisions/compaction while retaining mask and ordered GS
passes; LOD/fog were approximate, distance rounded outward. A focused record
packing test and read-only review passed. The exact pan-script ON001639
activated the per-cell path, showed a coherent scene and no shader/GL errors,
but measured258.14 FPS / 59.986 ticks/s vs saved different-candidate
OFF215351's272.02 / 59.990 (−5.10%). The intentionally missing tie-cache
audit was the only harness failure. This misses the +5% positive gate; no OFF,
ARM or device run. Removed the prototype and restored measured one-frame
230411 sources. No profiling or game-data recheck.

**Workflow review, 2026-11-07 00:16 UTC:** State the exact decision and stop
condition before building a diagnostic; the two GPU texture screens compiled
for162.104s and rendered76.456s, but their negative results did not resolve
the different uniform-bank approach. Prepare the conditional OFF command while
the ON build runs and use the saved cross-build baseline only as a screen.
Skipping both OFF legs avoided roughly76s, estimated from observed render
duration. Result-to-next-build intervals included implementation/review and
are not established idle time. No SD writes or extra data checks. Next
workflow-only review00:46 UTC.

**GPU prop occlusion refinement, 2026-11-07 00:08 UTC:** The temporary local
GPU feasibility prototype was refined to reject the actual128-byte object
occlusion mask before per-vertex texture reads; minimum LOD and cell AABB
visibility remained approximate. A144-byte shared uniform carried the mask
and presence flag, preserving no-mask behavior. ON000428 used the exact saved
pan script, emitted setup/CPU-bypass markers, kept a coherent scene and had
no shader/GL errors. It measured270.72 FPS / 59.983 actual ticks/s vs saved
OFF215351's272.02 / 59.990 (−0.48%, different candidates). At uncapped
native cadence moving terrain reused46–48/60 in both, unlike paced runs; the
normal audit failed only because the deliberately bypassed tie cache cannot
exercise. This misses the5% positive screen. Removed the prototype and
restored measured physical230411 source. It does not disprove the separate
per-cell uniform-bank architecture, because per-vertex texture reads, full
indices and fixed minimum LOD still confound it. No ARM/device write, new
profiling or game-data check.

**GPU prop positive-feasibility screen, 2026-11-07 00:00 UTC:** A local-only
diagnostic bypassed fixed-prop CPU decisions and index compaction, used
existing instance textures for GPU centre/distance/fog, forced each baked
minimum LOD, omitted per-object occlusion, and used automatic cell-mesh AABBs.
It is deliberately incomplete and not playable acceptance. With the exact
saved continuous-pan script, markers and coherent capture, ON235708 measured
272.12 FPS / 59.997 ticks/s vs saved OFF215351 272.02 / 59.990, +0.04%
native, below the5% positive gate; no matched OFF was run. Shader/GL logs
were clean; the overall audit failed only because intentionally bypassed ties
cannot exercise the tie-LOD cache. This negative does not rule out the distinct
per-cell uniform-bank design: extra per-vertex texture reads, absent object
occlusion and fixed minimum LOD confound it. Removed the diagnostic and restored
the measured one-frame physical source. No ARM/device write, profiling or
game-data check.

**Workflow review, 2026-11-06 23:46 UTC:** Include the exact script in the
existing launch gate and require resolved `RC_PLAY_SCRIPT` plus moving terrain
summaries before accepting prop-cache reuse or chaining OFF. The missing-script
stationary ON/control consumed72.634s rendering; the82.533s compile remained
useful because the corrected run reused it. A cancellation request is not a
completed cancellation: control233709's terminal receipt says it completed
normally. Await the owned process's terminal receipt before transferring GPU
ownership. Derive comparable windows from the recorded tick/settling phase,
without rerunning; physical ON→OFF connection was0.720s. Next workflow-only
review00:16 UTC.

**Two-frame guarded prop hold, local rejection, 2026-11-06 23:40 UTC:** A
temporary mode retained the one-frame option while allowing up to two frames
against the last evaluated camera, with Frobenius≤0.07, eye shift≤0.25 and
matching `0.071*distance+0.251` visibility expansion. Both targeted bounds
and anchor/refresh tests passed. The first run233404 inadvertently lacked
`RC_PLAY_SCRIPT`; its stationary60/60 cache numbers are invalid for the moving
gate. The premature control233709 also completed without the script despite a
stop request. Corrected no-build run233743
confirmed the exact pan script and reached23.46 FPS / 60.04 ticks/s at40Hz,
but reused only28–30/60 moving tie decisions vs26–28/60 with one frame,
below the predeclared35/60 gate; terrain evaluated60/60. The screen showed a
coherent endpoint but more retained indices. Removed the two-frame mode and
restored the physical230411 candidate's one-frame source files. No new ARM
build, device write, profiling or game-data check.

**Guarded fixed-prop hold, physical pair, 2026-11-06 23:26 UTC:** Same
game230411/runtime231239, exact203039 continuous-pan script, audio async,
fresh indices, cap200 and normal clock. ON232003/OFF232207 averaged25.906/
25.488 FPS and59.669/59.638 actual ticks/s. The first three post-start present
windows were22.6/22.7/22.9 ON vs21.4/21.6/21.5 OFF (~22.73 vs21.50,
~+5.7%); the first window can straddle the start marker. Full windows were
22.6/22.7/22.9/27.5/29.7/29.5 vs21.4/21.6/21.5/21.6/29.1/30.1. Do not
average the fourth as equally moving: ON cache had begun settling while OFF
had not. ON reused21–25/60 tie decisions during movement vs0 OFF; marker and
skipped-state marker present. Both p95/max54.823/64.307 vs53.910/63.903ms;
audio on with21/17 cumulative underruns, zero PCM drops, peak489,365,504/
537,571,328B, failcnt0, no death/reset, endpoint scenes coherent. One pair is
directional and well below30 FPS; no claim of all-area or temporal visual
acceptance. Keep guarded hold opt-in with `target_met=false` pending review.
The build emits a PGO hash mismatch for the tie system wrapper (up to23,446,041
profile counts discarded); counts are not time. OFF first-three windows are
similar to older203039 but that cross-build comparison is context only.

SD2 game release `7ee6e2e5d746551e87f12514b49a6f22b2660cc44ec820ac7ad99c83db253abc`
was reconstructed84,567,200B after10,964,948B transfer; backups361bf382… and
c9f708fc…. Runtime release `140c44bda95ba1a1e4c4832d65a5018af3aab6198b02aa63cad2076b905e4d8c`
reconstructed382,568B after7,998B transfer; backupsde3ecf… and540e447e….
Guarded231704 removed oldest game3abb… and runtime3ec0800d…. Image moved
zero-copy222159→232003→`/mnt/sdcard/rerac/lab/runs/20261106T232207Z-device-game-83bd7ccb5768/runtime.squashfs`;
guarded232608 removed only image-free222159 and232003. User data/saves and
disputed060123 preserved. No data recheck or new profiling.

**Workflow review, 2026-11-06 23:16 UTC:** Before an uncapped native pair,
confirm it can exercise a cadence-dependent candidate: the guarded-hold
uncapped pair took76.106s to render but both legs already reused45–48/60
decisions, so it could not resolve the handheld-cadence question. Prepare
paired OFF and conditional capture commands while ON runs: paced ON result→
OFF render was249.949s and capture ON→OFF29.407s, with useful interpretation
and unknown avoidable shares; the prepared uncapped handoff was1.766s. The
ARM PGO compile took482.910s; proceed with the already-built same-candidate
physical pair rather than an unproven rebuild solely to alter the warning.
Next workflow-only review23:46 UTC.

**Guarded fixed-prop hold, local screens, 2026-11-06 23:03 UTC:** A
default-off Kalebo fixed-baked experiment holds tie decisions at most one
render frame when eye movement≤0.25 and view-row Frobenius difference≤0.05;
other keyed inputs and normal/special-view guards remain exact. Each refresh
expands tie culling radius and distance by `0.051*eye_distance+0.251`, so a
one-frame hold conservatively retains newly entering props. This trades extra
offscreen drawing and one-frame-old LOD/fog for fewer updates; terrain remains
unchanged. Mode changes invalidate the cache, and nonfinite/out-of-range inputs
disable the guard. Two focused geometric/cache tests passed.

40Hz local ON225712 achieved 23.483 FPS / 60.005 ticks/s, with26–28/60
moving tie decisions reused vs0/60 in OFF225022; terrain0/60 in both.
Selected indices averaged223,492 vs201,112 OFF (~11% extra), improved from
the first wider-guard ON224410's240,744. Matched moving frame660 ON230103 /
OFF230201 retained the central buildings, bridge and foreground with no
obvious holes; still images cannot rule out temporal artifacts. Earlier
wider-guard uncapped ON225159/OFF225240 measured270.181/274.703 FPS, but both
already reused45–48/60 tie decisions at that high cadence; it did not test the
physical-frame opportunity. One physical A/B is being prepared, with the same
game, audio and settings on each leg, PGO warnings reviewed before deployment,
and any observed gain/memory/visual limitation reported. The prior ON223813
failed activation with a0.05-unit translation bound; orbiting-camera source
evidence justified the single0.25 retry. No data rechecks or new profiling.

**Workflow review, 2026-11-06 22:46 UTC:** Include actual camera behavior in
the existing source review before building an activation-dependent experiment.
The first guarded screen compiled81.371s and rendered38.624s with almost no
reuse; earlier recognition of camera orbit might have saved some of that time,
though the run also established cadence. Prepare guarded retention, runtime
publication, benchmark and conditional cleanup together. Runtime build and
deploy took3.098s and1.456s, whereas deploy→benchmark connection was82.240s
and result→cleanup receipt174.842s, both including useful work with unknown
avoidable shares. Runtime-only publication reconstructed382,427B and image
reuse copied zero bytes. Next workflow-only review23:16 UTC.

**Physical no-props pan sensitivity, 2026-11-06 22:26 UTC:** Existing
game172913, audio-on 30s pan/settings of ON203039 with fresh indices and
cap200, changing only diagnostic `omit_ties=true`: run222159 averaged
32.92 FPS / 60.011 actual ticks/s; moving windows30.7/30.7/30.9/31.6 vs
21.6/21.6/21.3/21.6 with props. Last held windows36.8/36.6 vs29.5/30.3.
This deliberately omits essential scenery, all tie-LOD/selection/upload/draw
work, and changes depth/occlusion: it is not playable or an isolated cost.
Its `target_met` is false by design. Audio reached18 cumulative underruns,
zero PCM drops; peak460,890,112B, failcnt0, clean run. Existing logs showed
no tie spawn/LOD/baked summaries and `RC_NO_TIES=1`; terrain remained active.
This is a strong direction for a playable prop optimization, not a solution.

Runtime-only candidate221850 published SD2 release
`de3ecf406410b2680d1533f2f3f0b6cb77fb2a6580b3a789c6a50060f4f31abf`
from540e, transporting7,959B compressed and reconstructing382,427B; no game
binary copied. Runtime backups are540e447e… and3ec0800d…; guarded receipt
222016 removed only oldest09a8964e…. The runtime image moved zero-copy from
220011 to `/mnt/sdcard/rerac/lab/runs/20261106T222159Z-device-game-56d3d92c542e/runtime.squashfs`;
guarded receipt222650 removed only image-free220011. User data/saves preserved;
no profiling or game-data recheck. The temporary `omit_ties` launcher setting
is exploratory and cannot satisfy a playable FPS target.

**Workflow review, 2026-11-06 22:16 UTC:** Provide test tickets with the
frozen candidate, resolved options, script and single changed control, and
prepare conditional follow-on legs. The prior same-frame ON→OFF took27.264s,
OFF capture→pan ON91.231s including useful inspection; pan ON→OFF took1.905s.
Do not rerun an intentionally missing-family diagnostic merely to satisfy a
normal tie-cache audit, or troubleshoot native sound when WAV capture and the
handheld audio path are already understood. Runtime-only publication avoids
another ~84MB game reconstruction. Next workflow-only review22:46 UTC.

**Local no-props pan sensitivity, 2026-11-06 22:14 UTC:** No-build221323
reused candidate214635 and saved OFF215351's 15s continuous pan, audio-WAV,
fresh indices and shrub omission, changing only `RC_NO_TIES=1`. It measured
307.29 vs272.02 FPS (~13% native upper-bound signal), both ~60 actual ticks/s.
The deliberately incomplete scene removes tie rendering, decisions and uploads;
the local audio device was absent and output frames dropped. Renderer log was
clean, but the overall audit failed because intentionally absent ties cannot
exercise the requested tie LOD cache. This is diagnostic, not playable or a
handheld speed result. No game build, device write, profiling or data recheck.

**Kalebo physical pan/hold control, 2026-11-06 22:05 UTC:** Existing
game172913/runtime202940, level16, 45s, cap200, 192p Minimal, audio async,
fresh indices and relevant keys ON; no new build, profiling or data check.
Stationary hero script `300-599:rstick 0.35 0,1200-1499:rstick -0.35 0`
produced run220011: 31.62 FPS / 60.01 client actual ticks/s (host counter
59.86), p95/max46.59/63.39ms. Nine post-start five-second present windows
were27.4/34.0/34.3/21.8/31.0/31.7/33.6/33.7/34.1: tick logs approximately
align bin1 with the first pan, bins2–3 with hold, bin4 with reverse pan and
bins5–9 with hold/settling. Held 34 FPS bins showed 60/60 world-LOD reuse;
reverse pan's 21.8 had 0/60 and roughly839 selection evaluations per60 frames,
even as selected indices fell to ~122,751 from ~208,000. Camera-motion work is
strongly correlated with slowdown but its individual cost is not established.
Audio counter reached21 cumulative underruns, zero PCM drops, peak517,693,440B,
failcnt0; no death/reset and clean lifecycle. Runtime image moved with zero
bytes copied from203327 to `/mnt/sdcard/rerac/lab/runs/20261106T220011Z-device-game-cce7dba93451/runtime.squashfs`;
guarded receipt `work/handheld/20261106T220513Z-guarded-retention-3e03ac9cd9cd/cleanup-receipt.json`
removed only image-free203327. Existing releases, shared data and user saves
remain.

**Fixed-prop full-index screen, 2026-11-06 21:55 UTC:** An opt-in local
experiment left actual fixed-baked prop batches' original indices in place and
used the existing fixed shader LOD rejection, avoiding per-prop index uploads.
The initial bank marked all props culled until its first update; terrain and
nonfixed fallback remained unchanged. Same-candidate frame660 captures214635/
215111 were pixel-identical. Continuous-pan ON215311 measured 273.933 FPS /
59.985 ticks/s vs OFF215351 272.022 / 59.990 (+0.70% native). Both passed
ordinary audit with audio, no death/reset; tie LOD summaries matched. Existing
world-index totals omit Source-less props in ON and are not GPU geometry
counts. Given the small gain and potentially much higher submitted geometry,
the prototype and native switch were removed without an ARM build or device
write. No profiling or game-data check.

**Workflow review, 2026-11-06 21:46 UTC:** Finish known source corrections
before handing Cargo to the test runner; a non-std fix arrived after compilation
had read the prior file and required a focused repeat (cost not isolated).
Keep code changes separate from an in-progress build until its candidate is
frozen. Use prepared gated ON/OFF pairs: index-screen ON→OFF took47.874s versus
uniform-screen1.964s; the ~46s difference is an upper bound on possible savings,
since some interpretation was necessary. Two fresh dependency-changing builds
took220.947s and217.323s with the same 15 artifacts rebuilt; batch ready,
independently controlled experiments when convenient, without holding a ready
candidate for speculative batching. Next workflow-only review22:16 UTC.

**Fixed-tie uniform replacement screen, 2026-11-06 21:44 UTC:** A temporary
opt-in GLES experiment kept the 16KiB fixed-tie uniform's buffer identity and
replaced its storage only on complete writes. Focused GLES test passed for
queued/partial data and emitted the second-replacement marker. Same-candidate
Kalebo pan ON213941 measured 275.586 FPS / 59.982 ticks/s versus OFF214359
272.861 / 59.984, approximately+1.0% native with essentially neutral frame-time
tails. Removed the experiment and focused test; no handheld build, SD2 write,
profiling or game-data recheck. This doesn't establish Mali performance.

**Kalebo cap160 pan screen, 2026-11-06 21:34 UTC:** No-build local213158
reused the exact frozen170239 candidate, script and settings from cap200 pan
baseline194517, changing only the prop cap to160. It measured 30.782 FPS /
59.965 actual ticks/s versus baseline30.710 / 59.956. Eight post-start
60-frame index summaries averaged171,327 versus196,368 (−12.8%); the
endpoint visibly loses a prominent long central building/bridge span. This
one local screen provides no meaningful speed gain and an undesirable visual
loss; do not deploy it. Audio enabled, no death/reset; no profiling, game-data
check or device write.

**Mutable world-index buffer screen, 2026-11-06 21:26 UTC:** A temporary
opt-in GLES path used whole-capacity replacement of dedicated mutable world
index buffers, with initialized padding and unchanged draw counts. A focused
GLES test passed for queued data and partial updates, and the actual HAL marker
fired. The fresh-index baseline stayed ON in both same-candidate native Kalebo
pan runs: orphan ON212042 measured 275.942 FPS / 59.987 ticks/s, OFF212549
273.340 / 59.987 (+0.95%). Both passed ordinary audit and ON logged actual
buffer reuse; this is a small local-only difference, not evidence of Mali speed
or memory savings. Removed the prototype, focused test and native switch; no
ARM build, SD2 write, profiling or game-data check. Preserve the separate
fresh-index opt-in and earlier vendor changes.

Read-only follow-up found fixed-baked Kalebo ties read a 16KiB fixed LOD
uniform and shared fog, not the legacy LOD/instance textures; baked terrain
likewise bypasses its legacy modes/slots/vinfos. Replacing a GPU view or buffer
under an existing ShaderBuffer handle is unsafe without dependent material
rebinding; in-place replacement would preserve bindings. Legacy tie publication
suppression was already locally neutral on Pokitaru (02:35). These observations
are hypotheses, not measured costs.

**Workflow review, 2026-11-06 21:16 UTC:** Continue preparing the conditional
local ON/OFF comparison while the initial screen runs; one earlier screen's
result-to-ON interval was157.750s including interpretation and a reporting fix,
with the avoidable share unknown. Once started, the ON-to-OFF handoff was1.866s.
Use post-start windows for moving-camera FPS and label whole-window tick rates
and peak memory separately. Instruct the test agent to carry a passing focused
compile into the next screen unless relevant sources change. The last rejected
local prototype avoided an approximately84MB device reconstruction. Next
workflow-only review21:46 UTC.

**Completion-aware world-index pool screen, 2026-11-06 21:03 UTC:** A
temporary 4MiB/128-entry pool reused a dedicated index buffer only after a
deferred queue-completion callback, with fresh allocation as the nonblocking
fallback. A focused GLES test passed for pending/complete reuse, data
readback, capacity/alignment/usage and allocation installation; the vendor
patch reconstruction test passed. Local paced pan205448 logged actual reuse.
Same-candidate uncapped pan ON210136/OFF210216 kept fresh indices ON in both
and measured 272.593/275.379 FPS with ~60 actual ticks/s, so pooling was
~1% slower in this sample. This is not a Mali result or a physical memory
measurement; it does not justify an 84MB game write. The pool, vendor helper,
tests and native switch were removed; the separate fresh-index opt-in and
the original Bevy changes remain. No profiling, data check or device write.

**Workflow review, 2026-11-06 20:57 UTC (due20:46):** The current
`present_windows_fps` list includes warmup; derive an explicitly labeled
post-measurement-start view from the existing log, rather than accidentally
including pre-window bins. No extra run or instrumentation is needed. Prepare
conditional pair and cleanup commands while the prior leg is running: ON
result→OFF connection was42.463s and final result→cleanup request77.574s,
both including necessary interpretation/preparation; cleanup itself took
1.339s. Runtime-only publication reconstructed382,316B instead of a game
binary and the runtime image remained zero-copy. Dispatch the next scheduled
review during ongoing work at21:16 rather than shifting the cadence.

**Fresh world-index buffers, physical pan pair, 2026-11-06 20:36 UTC:**
An existing game-binary path allocates a fresh buffer for each changed,
nonempty world-index list instead of overwriting its current buffer. Added
typed opt-in `fresh_world_indices` / `RERAC_HANDHELD_FRESH_WORLD_INDICES`,
forwarding `RC_WORLD_INDEX_FRESH=1`; it remains default OFF. Focused client
and benchmark-replay checks passed; no-build local pan202816 was coherent,
with profile flag active and ~60 actual ticks/s. Runtime-only deploy203018
published the small client change; no game copy was needed.

Same-game/runtime Kalebo16 30s sustained-pan pair: ON203039 averaged
25.547 FPS / 59.720 actual ticks/s; OFF203327 averaged 24.340 / 57.570.
The four present windows **after the performance-window marker** during pan
were 21.6/21.6/21.3/21.6 ON vs20.0/20.4/20.1/19.9 OFF, means21.525 vs20.1
(+1.425 FPS, ~7.1%). OFF's earlier26.4 window is before the marker and is
not a measurement bin. One pair is directional and doesn't meet30 FPS; the
mechanism is consistent with reduced buffer contention but is not proven.
Both had audio async and zero PCM drops, coherent endpoint captures, no reset,
zero cgroup failcnt; peak567,611,392B ON vs513,478,656B OFF. The ON peak is
similar to the earlier568,500,224B pan baseline, but driver in-flight memory
and whole-level headroom remain unproven. Keep the setting opt-in pending
broader memory/scene evidence.

Current image is `/mnt/sdcard/rerac/lab/runs/20261106T203327Z-device-game-0871779d882c/runtime.squashfs`;
it moved zero-copy201753→203039→203327. Guarded cleanup203647 removed only
image-free201753/203039. Runtime release
`540e447e5d6d847d3a91849746cc19611dfe20630314bd9c6eca70f1dfebffaa`
is current, with backups
`3ec0800df7b1659f2bcb28d943ba2230ee5241b915610910e0522bc2b091aeca` and
`09a8964e263a6a30fa2a6e7f0163024884e1f005288b59bc825345f603668727`.
Guarded cleanup203004 removed only oldest runtime0eef before deploy. The
game releases in the historical19:38 ledger remain. Runtime deploy transferred
7,942B and reconstructed382,316B; no game copy, profiling or data recheck.

**Fixed terrain, sustained pan physical pair, 2026-11-06 20:20 UTC:** The
already-published185139/192641 candidates were compared on the 30s sustained
camera-pan workload, without another game/runtime deployment. ON201546
measured 24.211 FPS / 57.646 actual ticks/s, with 19.4/19.7/19.9/20.1 FPS
pan windows; OFF201753 measured 24.422 / 57.907, with 19.9/20.4/20.1/20.2.
Both had audio async, zero PCM drops, no reset and no memory-limit failures;
ON/OFF cumulative underruns19/21. This is neutral/slightly worse ON and does
not meet30 FPS. The native gain did not transfer; close this path and do not
re-enable it without materially new evidence. Temporary typed forwarding was
removed again. The image moved zero-copy201040→201546→
`/mnt/sdcard/rerac/lab/runs/20261106T201753Z-device-game-65d774904da9/runtime.squashfs`;
guarded cleanup202049 removed only image-free201040/201546. No new device
release, profiling or data check.

**Workflow review, 2026-11-06 20:16 UTC:** The tie-delta prototype spent
80.066s compiling and 114.428s rendering across three local runs; its paced
rescan gate passed but uncapped speed gate did not, so no ARM or SD2 work was
needed. Prepare the conditional uncapped comparison during the paced run;
100.481s elapsed from paced result to uncapped ON render, with interpretation
and preparation mixed. Once started, the native ON→OFF handoff was 1.939s.
Physical pan201040 exposed a slow new workload without deployment; because it
used a different game/runtime from the terrain candidate, it is context, not
that candidate's same-binary OFF control. Preserve the exact qualified script
and resolved options. Next workflow review 20:46 UTC.

**Kalebo sustained camera pan, 2026-11-06 20:14 UTC:** Physical run201040
reused existing game172913/runtime173900, with audio/async pipelines,
relevant-key cache, cap200, 192p Minimal, three-tick budget and the local
194517 right-stick sweep (ticks300–1499). It averaged 23.880 FPS / 57.185
actual ticks/s over30s, p95/max72.646/83.206ms. Measured five-second bins
were 19.5/19.6/19.4/19.8 while panning, then25.4/30.0 as the view settled.
Both world-LOD caches evaluated all60 decisions per60 frames during movement;
world selection evaluated841–865 and reused1–27 per60, falling to0/780 after
settling. These correlations do not isolate time or prove cause. Audio had
32 cumulative underruns and zero PCM drops; no death/reload, peak568,500,224B,
failcnt0. This is a stationary hero camera-pan scene, not whole-level
coverage; it is now the slowest tested workload and is a useful next target.
The image moved zero-copy from193334 to
`/mnt/sdcard/rerac/lab/runs/20261106T201040Z-device-game-e51bf4d97c16/runtime.squashfs`;
guarded cleanup201406 removed only the image-free193334. All three retained
game/runtime releases listed below remain; no new deployment, profiling or
data recheck.

**Changed-prop batch invalidation screen, 2026-11-06 20:05 UTC:** A
temporary default-off prototype compared successive tie-LOD snapshots and
skipped a tie-only batch's selection when no referenced prop changed. It
fell back for hidden missed transitions, new/replaced/missing banks, length
changes and rollover. The focused lifecycle test passed. In the paced
continuous-pan screen200016, existing selection evaluations fell by about
61% against corrected baseline194517; the capture looked coherent. However,
same-candidate uncapped pan ON200355/OFF200435 measured 280.642/278.524 FPS
(+0.76%) with ~60 actual ticks/s despite ~71.5% fewer evaluated selections.
This is too small to justify the complexity or another SD2 reconstruction;
the prototype and native forwarding were removed. No new profiling, game-data
check or device write.

**Corrected Kalebo pan baseline, 2026-11-06 19:45 UTC:** No-build local
194517 reused candidate170239 and the saved 300–1499 right-stick pan script,
with relevant-key cache ON, motion hold OFF, async audio/pipelines, 192p,
cap200 and three-tick budget. The 50Hz-vsync workload averaged 30.71 FPS /
59.956 actual ticks/s with no reset. During eight moving 60-frame summaries,
world-index selection evaluated/reused 831/27, 847/13, 845/16, 857/16,
851/17, 859/3, 848/13 and 812/40. This shows scans, not index uploads or
their cost. The capture/WAV and full options are in the run; this is a local
cadence-controlled workload, not a physical FPS result. No game rebuild,
device write, profiling or data check.

**Workflow review, 2026-11-06 19:46 UTC:** The physical pair supervisor
reduced ON-receipt→OFF-connection handoff to 0.812s. Predeclare the PGO gate:
distinguish correctness failure from a profile-comparability risk and decide
whether one physical pair is warranted before repeating a full ARM build.
Derive the entire local option bundle from the intended workload, changing
only named controls. Chain prepared retention/publication into launch: in the
last round, runtime completion→retention request took 101.303s, retention
completion→game deploy 68.192s, and final deploy→ON connection 60.158s;
these intervals include useful work and their avoidable shares are unknown.
Next review 20:16 UTC.

**Fixed terrain physical pair and historical SD2 ledger, 2026-11-06 19:38 UTC:**
Same game185139/runtime192641, Kalebo16, 45s moving route, cap200 and audio
async: ON193115 measured 29.815 FPS / 59.963 actual ticks/s; OFF193334
29.918 / 59.902. Slow logged windows were 26.3/28.6 ON and 25.9/28.9 OFF;
there is no meaningful improvement in this pair. Audio had 22/20 cumulative
underruns, zero PCM drops, no reset and no memory-limit failures. Compared
with historical OFF175357 (29.780/59.871), this crosses builds and cannot
attribute differences to PGO. The candidate had an `update_tfrag_modes` PGO
mismatch as documented below. Experimental code and switch were removed
from current source; do not repeat without materially new evidence. Runtime
image moved zero-copy 175958→193115→
`/mnt/sdcard/rerac/lab/runs/20261106T193334Z-device-game-43af5a237363/runtime.squashfs`;
guarded cleanup193818 removed only the two image-free runs.

All SD2 release paths are `/mnt/sdcard/rerac/lab/releases/sha256-` plus the
full ID. Current tested game
`361bf38224cd42bdb4dec6a780781d7157a3cea51214af5676899f6754d2a10b`,
backups `c9f708fc4ed127f3309a34064e46978bbe37561dc388a934e0421858b005c818`
and `3abb5bce5382c955c4e27eb04e8ad26bc5dd9e93aa3292c091d0dcda75837286`.
Current tested runtime
`3ec0800df7b1659f2bcb28d943ba2230ee5241b915610910e0522bc2b091aeca`,
backups `09a8964e263a6a30fa2a6e7f0163024884e1f005288b59bc825345f603668727`
and `0eef3c4db1fe008c35a49e331e7456f4d262ff39ac5c40d5f956facb76d465cf`.
The game delta192935 transferred 12,953,493B and reconstructed 84,567,780B;
runtime193013 transferred 7,940B and reconstructed 382,330B. Guarded
cleanup192826 removed only the two prior oldest backups. The tested game and
runtime retain the disabled experiment and its switch; source no longer does.
Preserve shared game data, saves and disputed060123.

**Wider rotation hold local gate, 2026-11-06 19:23 UTC:** A temporary
variant kept the one-frame cap, exact noncamera inputs and 0.05-unit
translation bound, but raised its rotation-row bound from 0.002 to 0.01.
Focused boundary test passed. Under the paced continuous-pan workload191953
it measured 30.726 FPS / 60.053 actual ticks/s but tie and terrain each
reused only 0–4 of 60 decisions in all eight moving summaries, below the
predeclared 20/60 gate. Stopped without OFF, visual comparison or device
write; the wider variant was removed. Do not increase the bound further
without new evidence. Original motion-hold option remains default OFF.

**Workflow review, 2026-11-06 19:16 UTC:** ARM builds185139/190111 took
309.141s/307.807s, with no build-lock wait; symbol extraction/stripping was
~1.8s each. When a disqualifying PGO warning appears in live build output,
stop the owned container process promptly; warning timestamps were not saved,
so possible savings here are unknown. Require a concrete mechanism for a
revised ARM retry and stop when that hypothesis fails. Frame-exact capture
ON/OFF renders took 28.490s/28.540s with 28.628s between ON result and OFF
render; predeclare and chain already-decided controls. Neither rejected ARM
candidate reached device publication or caused an SD2 reconstruction. Next
workflow review 19:46 UTC.

**Shader-only SD2 write reduction, design assessment, 2026-11-06 19:11 UTC:**
Current delta reconstruction copies even unchanged executable bytes, so an
asset-only derivative still writes ~84MB. A plausible narrowly scoped future
method is to retain the qualified executable/base release and bind individual
replacement shader files over their exact `assets/shaders/*.wgsl` paths only
inside the existing private worker mount namespace. `asset_dir()` resolves the
executable's real adjacent assets, so no ARM game change is needed. This is
not implemented or tested: it requires a small new runtime capability and
host staging/request/audit plumbing, limits to existing named shader files,
base-release binding and payload provenance, read-only remounts, isolated
cleanup/retention and fail-closed malformed-path handling. It cannot reduce
writes for changed executable code. No evidence-backed shader candidate is
currently selected, so do not publish an overlay runtime just for the idea.

**Workflow review, 2026-11-06 18:46 UTC:** Specify audio async and pipeline
async independently. Pan run183601 used synchronous pipelines despite async
audio; pair184259/184502 explicitly set `RC_PIPELINE_SYNC=0`. Carry its full
settings and the saved pan script into comparable tickets. The recent native
pair handoffs were 1.937s and 1.880s, so no new chaining machinery is needed.
Review activation markers and focused fixture scope before handing over a
build; avoid adding a separate broad verification phase. Next review 19:16.

**Fixed baked-terrain visibility experiment, 2026-11-06:**
For already-fixed LOD0/LOD1 only, an opt-in path preserves the original
sphere/clip visibility tests but returns once ordinary clip-plane flags AND
to zero, omitting remaining corners, guard-band classification and dynamic
LOD choices that the fixed-mode path discards. Other terrain keeps the old
path. Focused differential test over 8,000 generated cases passed; a one-time
marker proved real remaining corners were skipped. Same-candidate local
fresh-LOD continuous-pan ON184259/OFF184502 measured 281.185/274.392 FPS
(+2.48%), 59.997/59.984 actual ticks/s, async audio/pipelines, no reset;
both ended with 193,827 selected indices. Frame660 ON184745/OFF184842 were
pixel-identical and had identical terrain mode counts. This is one native
stress pair, not a handheld speed estimate. The PGO/ThinLTO ARM build185139
passed after two focused launcher checks, but introduced a new
`update_tfrag_modes` PGO control-flow mismatch (9,346,537 discarded profile
counts). A revised noinline-dispatch build190111 retained the same mismatch
and added a new unprofiled dispatch in the moving path. The counts are not
measured time. The already-built185139 was subsequently compared ON/OFF on
the device as recorded above, with no meaningful benefit. The experimental
code and typed switch were removed. No new PGO training was performed.

**Kalebo camera-pan local workload, 2026-11-06 18:38 UTC:** The previous
`600-630:stick 0 -1` moves for only ~0.5s within a 15s local measurement;
extending straight-forward movement to600–780 has caused death at tick882.
A no-build alternative183601 alternated `rstick 0.35 0` and `rstick -0.35 0`
in successive 75-tick intervals from300–1499, with no left-stick movement.
It passed a 15s local 50Hz-vsync screen, no death/reload, coherent different
endpoint and changing selected-index summaries (193,827 pre-window; varied
189,846–209,274 during measurement), at 29.793 FPS / 58.187 actual ticks/s.
It used audio WAV+async and three-tick budget, but **synchronous** pipelines;
future workload comparisons should explicitly set async pipelines. During
continuous panning, the opt-in motion hold showed mostly 0–1 reuse / 60
tie/terrain decisions, so do not assume it helps such camera movement.
This is a local camera-pan workload, not a gameplay/FPS acceptance result;
the exact script and environment are in its render-command.json. No device
write, new profiling or data check.

**World projection constants local screen, 2026-11-06 18:26 UTC:** A
temporary default-off path computed tie/terrain frustum factors and terrain
clip constants once per world-LOD refresh with unchanged arithmetic. Focused
tie-boundary and terrain-mode tests passed. Same-candidate full-refresh local
ON182329/OFF182526 measured 271.307/272.490 FPS, with equal final selected
indices, coherent captures and ~0.49s pauses in both. This does not establish
a device speedup; the experimental code and native forwarding were removed.
No device write, new profiling or data recheck.

**Tie fog coefficient local screen, 2026-11-06 18:18 UTC:** A temporary
default-off implementation computed the exact PS2 fog coefficients once per
world-LOD refresh, instead of once per visible tie. Focused differential
test passed; normal cached audio-on local ON181008/OFF181205 measured
274.083/271.158 FPS, with ~0.5s pauses in each run. The same-candidate
forced-refresh stress ON181519/OFF181552 measured 270.460/268.736 FPS
(+0.64%), with coherent captures and equal final visible-index totals.
This local result is below the predeclared 2% screen and does not estimate
device speed; temporary code and forwarding were removed. No device write,
new profiling, or data recheck.

**Workflow review, 2026-11-06 18:16 UTC:** Physical benchmark commands
require prior publication of new candidates. Make publication a dependency
of an already-prepared ticket, and chain its gated ON/OFF legs without
pausing to summarize ON first. ON175032 receipt to OFF175357 connection took
67.732s; the avoidable portion is unknown. Each physical run spent about
130–131s in launch/measurement/cleanup, while transport was ~2s and image
move ~0.001s; the saved phases do not show which startup work can be removed.
Reusing OFF175357 as the sparse comparison saved a complete control run.
For already-published candidates, run `tools/handheld/device_pair.py` inside
the device container to chain a predecided gated pair; do not run the host
`benchmark_command.py --run` inside that container, because it starts its
own Podman invocation. Reuse a suitable saved control instead of a pair when
only one new setting differs.
Next workflow review 18:46 UTC.

**Kalebo sparse attachments, 2026-11-06 18:03 UTC:** ON175958 reused the
same already-published game/runtime and changed only sparse attachment palette
uploads against OFF175357: 29.796 FPS / 59.859 actual ticks/s vs 29.780 /
59.871, effectively flat in one 45s audio-on moving sample. ON had zero PCM
drops, 21 cumulative underruns, peak 528,441,344B and failcnt0; the existing
activation marker appeared. No new deployment or data recheck. The image moved
zero-copy to `/mnt/sdcard/rerac/lab/runs/20261106T175958Z-device-game-1cbbe83d168a/runtime.squashfs`;
guarded cleanup180326 removed only image-free175357. Leave the option out of
the preset for this route.

**Kalebo world-LOD hold physical pair, 2026-11-06 17:58 UTC:** Same
game172913/runtime173900 and level16 audio-on 45s moving route, 192p Minimal,
cap200 and prewarms: hold ON175032 averaged 29.967 FPS / 59.913 actual
ticks/s; OFF175357 averaged 29.780 / 59.871. Slow early logged windows were
26.4/29.2 ON vs 25.5/28.5 OFF; bins are not frame-aligned and one pair is
directional. ON reused 30/60 tie and terrain LOD decisions in a moving
summary where OFF reused 0/60, but the first slow moving summary was 4/60 vs
0/60. Both had audio enabled, 18 cumulative underruns, zero PCM drops, no
reset, failcnt0 and coherent endpoint captures. This does not establish a
reliable whole-level speedup or strict >30 FPS, and one-frame visual delay
near the camera is not assessed by endpoints. Keep the mode opt-in and OFF
by default; do not loosen its bounds without stronger evidence. The image
moved zero-copy 163250→175032→
`/mnt/sdcard/rerac/lab/runs/20261106T175357Z-device-game-2efef036f88e/runtime.squashfs`;
guarded cleanup175816 removed only image-free 163250/175032. A separate
existing sparse-attachment option is being screened against OFF175357 with
the same candidates and no new deployment.

**Kalebo bounded world-LOD motion hold development, 2026-11-06:** Existing
physical run125125 showed both tie and terrain LOD decisions evaluated on
every frame during the 25.6/28.5 FPS moving windows, versus full reuse after
the camera settled. This correlation does not establish their cost. A
default-off experiment (`RC_WORLD_LOD_MOTION_HOLD=1`, with world LOD cache
enabled) holds a previous decision for at most one small camera-motion frame;
other input changes or larger/non-finite camera moves force a refresh. The
motion bound is not a universal visual guarantee near the camera. Focused
Rust test passed; local deterministic frame660 ON170239 and OFF170457 were
pixel-identical, and ON logged both tie and terrain held/skipped markers.
Native normal-clock moving ON170651/OFF170820 was neutral at 289.179/289.527
FPS: at that cadence a held render may merely postpone a game-tick camera
change, so this does not predict the handheld. The temporary local private
Weston25Hz/vsync screen171429 achieved only 13.748 FPS / 41.245 **actual**
game ticks/s, making it inapplicable to the handheld cadence; no OFF run was
performed. Separate 60Hz-vsync ON171857 measured 39.244 FPS / 59.966 actual
ticks/s, also outside the predeclared 23–32 FPS gate. The 50Hz local pair
ON172040/OFF172137 qualified at 30.742/30.710 FPS and 59.953/59.954 actual
ticks/s. In two moving 60-frame samples with matched selected-index totals,
tie and terrain each reused 30/evaluated 30 ON versus 0/60 OFF; the first
changed-index sample was 13/47 versus 7/53. These are existing summaries,
not a time-saving estimate. Both endpoint images appeared coherent, but do
not exclude transient near-camera holes. The ARM PGO candidate172913 and
small launcher173900 passed their build and candidate ABI checks; focused
client and benchmark-option tests also passed. The physical pair is recorded
above; no new profiling or data recheck was done.

**Workflow review, 2026-11-06 17:16 UTC:** Gate cadence-sensitive local
comparisons on actual presents and independent actual game ticks before
running the control. The embedded fixed-schedule rate can differ from real
game ticks. Prepare already-decided next legs while preserving these gates;
reuse frozen binaries and the existing image. The user's latest listening
feedback was that the sound was acceptable; audio remains required. Next
workflow review 17:46 UTC.

**ARM build setup correction, 2026-11-06 17:29 UTC:** Run172516 was stopped
because its invocation omitted `--thin-lto`, changing the baseline build
settings and rebuilding dependencies. Its owned orphan Cargo/compiler process
groups were stopped to release the build lock. Replacement172913 uses the
same ThinLTO, one codegen unit, opt-level3 and explicit combined PGO profile
as game124031. For future comparison builds, carry the baseline's explicit
`--thin-lto` as well as its PGO path; the PGO path alone does not reproduce
the baseline configuration. Neither attempt wrote to the handheld.

**Workflow review, 2026-11-06 17:46 UTC:** Carry the baseline's complete
build options, including `--thin-lto` and PGO, as one reusable command. Stop
an owned build through its container process group and wait for termination
before launching another Cargo job: stopping the host attachment left the
old process running, and corrected build172913 spent 156.6s overlapping it
while waiting for the build lock. Prepare exact retained-release paths from
publication/cleanup receipts during the build and maintain the compact
ledger below. Current workflow review is about iteration speed and storage,
not recommendations for the game code. Next review 18:16 UTC.

`benchmark_command.py --run` reuses already published immutable releases; it
does not publish a newly built candidate. In run174746 preflight therefore
failed before launch when the new game and runtime releases were absent.
Publish both once using the existing delta flow before running the pair.

**Historical SD2 release ledger, 2026-11-06 17:50 UTC:** All paths are under
`/mnt/sdcard/rerac/lab/releases/sha256-` followed by the ID. Retain at most
the active candidate and two older backups of each kind. Game: active
`c9f708fc4ed127f3309a34064e46978bbe37561dc388a934e0421858b005c818`
(deploy174920), backups
`3abb5bce5382c955c4e27eb04e8ad26bc5dd9e93aa3292c091d0dcda75837286`
(124817) and
`e9a5cbababa1c889a261ed6d69da21ec16d69a21f3544387c0f2913c82d8ff54`
(113853). Runtime: active
`09a8964e263a6a30fa2a6e7f0163024884e1f005288b59bc825345f603668727`
(174949), backups
`0eef3c4db1fe008c35a49e331e7456f4d262ff39ac5c40d5f956facb76d465cf`
(150844) and
`7f2fb5e6cb1a647b3967d62f83462c583263e81abe08eb4d10a650d99a6fec79`
(124807). Guarded receipt174649 removed only the two oldest former releases.
The new game delta transferred 12,891,798B and reconstructed 84,566,876B;
the runtime transferred 7,922B and reconstructed 382,165B. This ledger is
release-only, not permission to delete any other run or user data; update it
after future publication/cleanup and preserve disputed run060123.

**Host-only game write-granularity check, 2026-11-06 16:50 UTC:** Comparing
existing ARM game binaries locally by aligned 4KiB blocks found 20,570/20,578
different from102759→124031 (84,251,208/84,283,976 new bytes), 20,549/20,577
from102759→112803 (84,164,184/84,278,872), and 20,550/20,578 from112803→
124031 (84,169,288/84,283,976). This examines built executables, not game
data. A naive same-offset in-place patch would therefore write essentially the
whole game on these pairs despite small transfer deltas; actual flash wear is
not measured. Do not implement such a patch without a representation/layout
change or new evidence. No device access, game-data check or SD write.

The existing handheld ARM build cache has no Bevy dylib; the dev-container
cache has only x86-64 debug Bevy dylibs (265.8–291.7MB each), not directly
comparable to a stripped ARM release. `rc-engine/dev` enables Bevy dynamic
linking, but the handheld production build explicitly rejects that graph and
uses PGO/ThinLTO. A future trial requires an isolated ARM build, loader/ABI and
memory work, and an FPS comparison before claiming a benefit. A full 84MB
RAM-backed reconstructed executable would also require new memory evidence;
the previous compressed-image approach increased Rilgar memory and triggered
Hoven global OOMs. Neither route is established as a safe replacement. Reuse
unchanged binaries, conditional cleanup and batch already-decided comparisons
until a measured alternative exists.

**Kalebo aggressive selective-cap screen, 2026-11-06 16:47 UTC:** A temporary
cap applied `clamp(45*radius,80,200)` only to Kalebo props under the existing
200-unit cap, retaining the largest spheres. Same-candidate frame600 captures
164123 ON / 164346 OFF preserved the main building but ON omitted part of a
distant tower. Audio-on moving screen164601 had 159,123 early selected indices
vs193,827 in existing baseline142102, a 17.9% reduction; this missed the
predeclared ≥20% gate. It measured 280.727 native FPS /59.999Hz; no matched
timing claim. Stopped before OFF timing/device work and removed the temporary
code. No profiling, game-data check or SD2 write.

**Workflow review, 2026-11-06 16:46 UTC:** Carry audio/WAV flags in the
reusable native command; one omission cost a 27.2s no-build rerender. Prepare
already-decided physical ON/OFF legs together with existing conditional
cleanup; the 216s result-to-next-connection gap included unknown useful work.
Keep predeclared visual/work gates. Next review 17:16 UTC.

**Pokitaru matched recovery comparison, 2026-11-06 16:35 UTC:** Same
game124031/runtime150700, 45s audio-on route/cap120/prewarms/three-tick budget:
gentle ON163250 measured 37.121 FPS / 60.291 actual ticks/s and five-second
windows 29.5/31.3/35.6/37.1/39.8/40.0/39.1/38.7/39.2; OFF162655 measured
36.977 / 59.954 and 30.0/30.6/35.5/35.4/40.3/40.1/38.7/40.1/39.4. ON max
frame60.254ms vs OFF77.268ms; no death/reset or PCM drops, ON15 cumulative
underruns. ON adapted audio at up to1.10x; OFF did not. One pair favors OFF
for this opening but does not prove strict >30 or whole-level behavior; longer
stalls can still cause slowdown with recovery OFF. Image moved zero-copy to
`/mnt/sdcard/rerac/lab/runs/20261106T163250Z-device-game-f0b27ce901bc/runtime.squashfs`;
receipt163544 removed only image-free162655. No game/runtime deployment,
profiling or game-data recheck.

**Pokitaru recovery OFF current-build sample, 2026-11-06 16:31 UTC:** Physical
run162655 used level11, 45s, the saved 600–2100 route, cap120, audio/async,
three-tick budget and additive/fade/translucent prewarm, with gentle recovery
OFF. It measured 36.977 FPS / 59.954 actual ticks/s; measured five-second bins
were 30.0/30.6/35.5/35.4/40.3/40.1/38.7/40.1/39.4; max frame77.268ms.
No death/reset, zero PCM drops, 19 cumulative underruns; peak511,713,280B,
failcnt0. All six fade pipelines, including both AREF96 variants, and additive
prewarm were ready before the window. The first rounded window doesn't prove
strictly >30, and the older070132 recovery-ON run used different game/runtime;
do not attribute differences to recovery. Image moved zero-copy160800→
`/mnt/sdcard/rerac/lab/runs/20261106T162655Z-device-game-ed01918dfbb4/runtime.squashfs`;
guarded receipt163140 removed only now-image-free160800. No data recheck,
profiling or game/runtime deploy. The same-candidate recovery-ON comparison
is recorded above.

**Relevant-key cache in opt-in preset, 2026-11-06 16:24 UTC:** The
`planet-performance` policy now enables the existing exact static-world
selection cache globally, with explicit 0/1 override; the sampled Veldin,
Rilgar, Pokitaru, Umbris and Kalebo settings all used that cache. Sources with
shrubs retain camera keys; bank identities and revisions still invalidate.
Typed replay/client/native forwarding retains auto vs explicit off. The
request-scoped launcher compatibility accepts either or both of the two exact
reviewed absent grid/cache OFF branches only when the request cannot use them;
older data-checking sources and incompatible explicit-off requests fail closed.
One Rust policy test and nine focused harness filters passed. Audio-on local
Veldin162242, same candidate as161949, logged cap120 and cache activation
before measurement and showed a coherent view; 341.236 native FPS /59.989Hz.
The initial161949 screen omitted audio and is not an audio-on result; corrected
162242 used no rebuild. The host lacks an audio device and dropped output
frames. No new game/runtime deployment, data recheck or profiling; the physical
numeric cap/cache pair is recorded below.

**Workflow review, 2026-11-06 16:16 UTC:** For aggressive visual changes,
screen the already-available opening-view comparison before a longer moving
screen; cap100's later visual rejection could have avoided a 36.8s local run.
Include the exact predecessor cleanup as a conditional continuation of the
benchmark ticket once its zero-copy custody receipt exists. Guarded cleanups
themselves took about 1.14–1.21s; the result-to-request intervals include
unknown useful work and are not claimed idle time. Next review 16:46 UTC.

**Veldin relevant-key physical result, 2026-11-06 16:11 UTC:** Existing
option ON in160800, with the same cap120/audio/route/settings as OFF155409,
measured 34.234 FPS / 59.827 actual ticks/s vs 33.938 / 59.813. Measured
five-second bins were 30.6/31.7/34.0/35.4/34.9/34.9/35.5/34.9/35.2 vs
30.0/30.8/33.3/35.2/35.2/35.3/35.4/34.8/34.7. Existing moving selection
summaries showed substantially more reuse; early index totals were close but
not frame-aligned. No death/reset, zero dropped PCM, 17→18 cumulative
underruns, peak 532,664,320B and failcnt0. The single pair is directional and
does not establish whole-planet FPS or visuals. No game/runtime deployment,
profiling or data recheck. Guarded receipt 161215 removed only image-free
run155409; current image, releases, user data/saves and disputed060123 remain.
Runtime image moved zero-copy 155409→
`/mnt/sdcard/rerac/lab/runs/20261106T160800Z-device-game-44aec8d9420f/runtime.squashfs`.

**Veldin relevant-key local screen, 2026-11-06 16:08 UTC:** Existing option
`world_index_relevant_keys` was off in physical155409 while its moving
ordinary logs repeatedly evaluated 420 selections / 60 frames with no reuse.
No-build native audio-on screen160610 enabled the option with cap120 and the
same 600–780 route. Opening/final selected-index totals matched OFF155231;
several early summaries evaluated 7/14/23/37 vs 80/80/88/72, with sampling
cadence not exactly aligned. ON measured 369.133 FPS / 59.999Hz vs OFF
370.717 / 59.997; this local pair does not establish an FPS gain. Physical
run160800 against existing OFF155409 is recorded above.

**Veldin cap120 physical comparison, 2026-11-06 15:57 UTC:** Same game/runtime,
audio-on 45s movement and settings as no-cap154524, with only cap120 enabled:
155409 measured 33.938 FPS / 59.813 actual ticks/s, vs 32.912 / 59.540 without
the cap. Its measured five-second windows were 30.0/30.8/33.3/35.2/35.2/
35.3/35.4/34.8/34.7 vs 29.7/29.6/31.1/34.3/34.1/33.9/34.2/34.0/34.2.
The first rounded window does not establish strictly >30. Endpoint was coherent;
no death/reset, zero PCM drops, 14 cumulative underruns; peak 540,037,120B,
failcnt0. One pair is directional, not whole-level visual or FPS acceptance.
The opt-in planet policy now selects 120 for level18, alongside the other
previously sampled levels; the focused Rust policy and Python marker checks
passed. This source change is not yet on device. Image moved
zero-copy to `/mnt/sdcard/rerac/lab/runs/20261106T155409Z-device-game-b0759ddfc887/runtime.squashfs`.
Guarded receipt 155746 removed only the now-image-free run154524; current
image, releases, user data/saves and disputed060123 were preserved.
No data recheck, profiling, or game/runtime deployment.

**Veldin prop-cap local screens, 2026-11-06 15:54 UTC:** Same frozen native
candidate and 15s audio-on 600–780 movement: no-cap 154354 selected 109,818
world indices early / 74,364 late and measured 367.575 FPS; cap200 155026
selected 108,078 / 74,364 and measured 363.198, so it was rejected. Cap120
155231 selected 78,834 / 64,656, measured 370.717 FPS / 59.997Hz, and its
endpoint looked coherent against no-cap. This is a single local directional
screen, not a whole-level visual assessment. The matched physical cap120 run
155409 is recorded above; no data check, profiling or game deployment.

Follow-up no-build cap100 screen 155900 selected 67,494 indices early /
53,166 late versus cap120's 78,834 / 64,656; endpoint looked coherent and it
measured 367.325 local FPS / 59.999Hz versus 370.717 / 59.997 at cap120.
Same-candidate frame600 opening captures 160218 (120) and 160304 (100) show
that cap100 removes the prominent central elevated platform and its supports.
Reject cap100 for visual quality; no handheld cap100 run or launcher write.
These are local workload/visual samples, not a physical speed claim.

**Veldin18 moving physical sample, 2026-11-06 15:49 UTC:** Local route 154354
reached a distinct view without reset; physical 154524 reused game124031 and
runtime150700 with 45s, audio/async, 192p Minimal, one thread, parallel poses,
fast effects and `600-780:stick 0 -1`. It measured 32.912 FPS / 59.540 actual
ticks/s; five-second windows were 29.7/29.6/31.1/34.3/34.1/33.9/34.2/34.0/
34.2, so the first two miss >30. No death/reset, zero PCM drops, 18 cumulative
underruns; max frame 48.173ms, cgroup peak 536,748,032B, failcnt0. The older
201836 starting scene used a different game and trajectory, so this is not a
matched FPS improvement or whole-level result. The request-scoped launcher
compatibility avoided runtime publication; no data recheck. Runtime image
moved zero-copy from 151612 to `/mnt/sdcard/rerac/lab/runs/20261106T154524Z-device-game-78034f874e61/runtime.squashfs`.
Receipt 154902 removed only the now-image-free run 151612; current image,
releases, user data/saves and disputed 060123 were preserved.

**Workflow review, 2026-11-06 15:46 UTC:** Start new route qualification with
the shortest sufficient measurement window; route duration and measurement
duration are independent. Explicitly review unset/auto versus explicit-off
when adding preset options. Continue preplanned same-candidate comparisons,
single integrated guard, and zero-copy image reuse. Next review 16:16 UTC.

**Request-scoped launcher reuse, 2026-11-06 15:36 UTC:** The handheld runner
originally learned to reuse the immediately preceding client source when its
entire contents matched current source except the reviewed two-line planet-grid
explicit-OFF branch. The later entry above extends this to the equivalent cache
branch, still only for exploratory requests unable to take absent branches.
Both existing client/delta gates use the same rule; other launcher
files and lifecycle qualification remain unchanged. The old data-checking
client and a request needing explicit planet-grid OFF still fail closed. Five
focused fixture filters passed. Frozen runtime 150700 has exactly this client
difference and its launcher/squashfs match current source, so eligible runs can
avoid another runtime build and 381,678B SD2 reconstruction. This compares
small runtime source files, not game data; no device access or data recheck.

**Rilgar grid in opt-in planet policy, 2026-11-06 15:30 UTC:** The existing
`planet-performance` setting now enables the previously physically measured
live uniform-height liquid grid on Rilgar, with explicit `RC_GRID_HEIGHT_UNIFORM`
0/1 overrides. The choice remains level-gated across transitions. Replay,
typed device client and native forwarding preserve unset/auto versus explicit
off; the existing capture audit rejects a missing automatic Rilgar marker or
lost explicit-off override, including warmup overrides. One Rust policy test
and five focused handheld filters passed. Native audio-WAV screen 152710
logged cap120 and the live-grid marker before measurement, captured a coherent
view, and measured 314.744 FPS / 59.970Hz. The host has no audio device and
reported dropped output frames, so this is not physical audio evidence. No
device deployment, profiling, data check or new physical FPS claim; bundle the
change with a future material game build.

**Workflow review, 2026-11-06 15:16 UTC:** Benchmark tickets should specify the
execution location explicitly: `benchmark_command.py --run` runs on the host
and starts its own container; `device_pair.py` runs in the device container.
The same launcher-location error recurred before device access. The strict
current-client identity gate forced a 381,678B runtime reconstruction even
though that request used previously supported options; investigate a safe
request-scoped compatibility receipt before relaxing it, preserving the
no-game-data-recheck guarantee and typed option semantics. Prepare any already
decided exact retention/deploy paths during runtime build. Next review 15:46.

**Rilgar gradual-recovery OFF, 2026-11-06 15:20 UTC:** Settings-only physical
run 151612 matched 150910's 45s audio-on Rilgar movement and changed only
`recover_gentle` OFF, retaining three-tick budget. It measured 32.577 FPS /
59.999 actual ticks/s; five-second windows were 34.4/32.9/30.9/31.3/32.1/
33.5/33.1/33.5/33.1. No death/reset, zero PCM drops, 17 cumulative underruns;
max frame 65.798ms, peak cgroup 530,808,832B, failcnt0. Recovery ON 150910
measured 32.367 / 60.669, minimum window 29.9; this one same-settings pair
supports using recovery OFF for this sampled Rilgar route, not whole-level or
causal claims. Long stalls on other planets may still need recovery. No game or
runtime deployment or data recheck; runtime image moved zero-copy from 150910
to `/mnt/sdcard/rerac/lab/runs/20261106T151612Z-device-game-d7e8dc240d21/runtime.squashfs`.
Guarded receipt 151954 removed only the now-image-free run 150910; the
current image, releases, user data/saves and disputed 060123 were preserved.

**Rilgar movement physical sample, 2026-11-06 15:12 UTC:** No-build native
route 150115 showed a different view without a reset; physical run 150910 used
45s, `600-780:stick 0 -1`, audio/async, gentle recovery, 192p Minimal, cap120,
terrain LOD1 and grid uniform. It measured 32.367 FPS / 60.669 actual ticks/s,
with five-second windows 32.2/29.9/31.2/31.9/33.2/33.3/33.4/33.1/33.3.
No death/reload/reset, zero PCM drops, 15→16 cumulative underruns and 544,473,088B
peak under 600MiB. No independent speaker check or whole-planet claim; the
29.9 window misses the >30 goal. Different game/runtime/trajectory from the
earlier stationary 050147 prevents attributing the average difference.
Existing game 124031 remained active. Runtime-only 150700 was needed because
122901's client differed from the edited source; 150844 deployed release
0eef3c… with 7,852B transfer / 381,678B reconstruction after guarded receipt
150818 removed only old runtime 6e2d5c…. Image moved zero-copy from 125125 to
`/mnt/sdcard/rerac/lab/runs/20261106T150910Z-device-game-38a2fe3d1afa/runtime.squashfs`.
Guarded receipt 151425 removed only now-image-free run 125125. The disputed
060123 path, game data and saves were preserved; no data recheck.

**Future timing capture constraint, 2026-11-06 14:57 UTC:** Read-only
inspection found the existing handheld `--cpu-diagnostics` enables both
`RC_CPU_DIAGNOSTICS=1` and `WGPU_GLES_COMMAND_TIMINGS=1`, so it is broader
than a coarse CPU-only capture; it also emits existing scheduler diagnostics.
The existing whole-system switch is heavier, not a lightweight substitute.
The frozen game supports CPU-stage timings independently, but the device
harness has no coarse-only forwarding switch. No profiling was performed;
the earlier user-permission choice remains pending. If the user permits only
coarse CPU timing, first prepare a narrow runtime forwarding option and keep
GLES command timings off. Reuse the audio-on 125125 route and current image;
do not add counters or recheck game data.

**Umbris terminal-spark local screen, 2026-11-06 14:52 UTC:** An opt-in
prototype omitted selected distant additive terminal type-11 children while
preserving allocation, timer phases, RNG and retained slot bytes. The focused
pool/RNG/lifetime test passed. Audio-on same-candidate 60s movement pair ON
144607 measured 325.140 FPS / 59.245Hz, OFF 144927 327.160 / 59.232; late
five-second bins were similar and neither run had a reset. One ~400ms frame
occurred in each run. The option activated before measurement but showed no
local gain; prototype and its test were removed. This is not a physical-device
result. No profiling, game-data check or SD2 write.

**Workflow review, 2026-11-06 14:46 UTC:** Use distinct temporary output
directories per fixture case; chain already-decided comparison legs with the
pair supervisor and existing stop conditions; include retained-state and
lifetime assumptions in the normal first review. No extra review stage or
broader checks. Next workflow review 15:16 UTC.

**Actor texture mip local screen, 2026-11-06 14:30 UTC:** Temporary mip1
sampling activated in same-candidate Kalebo audio-on movement comparison.
ON 142545 measured 288.761 FPS / 59.999Hz versus OFF 142841 288.859 /
59.998; corresponding five-second bins were essentially unchanged. This
local result is neutral, not a handheld performance measurement; the
experimental shader and native toggle were removed. No device writes or data
rechecks. Do not repeat without new evidence of a device texture bottleneck.

**Opt-in planet prewarm integration, 2026-11-06 14:24 UTC:** The
`planet-performance` setting now also chooses additive/fade prewarming on
Umbris07, Pokitaru11 and Kalebo16 and translucent prewarming on Pokitaru11;
explicit 0/1 prewarm switches override the preset. Systems are registered
once and resolve on each level load. Typed benchmarks preserve auto versus
explicit off; explicitly enabled child switches still require explicitly
enabled parents. The existing capture audit checks the resolved policy marker.
The Rust policy filter and four focused harness filters passed. Audio-on local
Kalebo run 142102, with no explicit prewarm overrides, logged additive/fade on,
translucent off and the 200-unit cap; additive and four fade variants were
ready before measurement. It showed a coherent view and measured 287.185 FPS /
59.976Hz locally. This is an integration screen, not a physical FPS gain or
whole-level result. No ARM build, deployment, data recheck, or profiling.

**User audio feedback, 2026-11-06:** The user says the recent audio test
sounded fine, including the pitch tradeoff they were asked to listen for.
Audio remains required; this feedback is not a whole-game audio assessment.

**Workflow review, 2026-11-06 14:16 UTC:** Batch already-selected focused
filters in one runner ticket; prepare all planned native screens before the
first build and reuse its candidate; settle preset scope and explicit override
precedence before freezing the next candidate. Do not add profiling or broader
checks. Next workflow review 14:46 UTC.

**Opt-in per-planet prop caps, 2026-11-06 14:05 UTC:**
`RC_TIE_MAX_DISTANCE=planet-performance` resolves per level load: Rilgar05,
Umbris07 and Pokitaru11 use the previously sampled 120-unit cap, Kalebo16
uses 200, and other levels remain uncapped. Numeric, zero, empty, invalid and
absent values retain prior behavior; this is not a default and does not claim
whole-planet playability. Typed exploratory forwarding is `tie_cap_planets` /
`RERAC_HANDHELD_TIE_CAP_PLANETS`; it conflicts with numeric caps. Device audit
requires the level-specific policy marker, so older binaries cannot silently
pass. The focused Rust policy test and four handheld harness filters passed.
Native Kalebo screen 140154 logged the 200-unit marker before measurement,
showed a coherent bridge/buildings view, and measured 289.371 FPS / 59.994Hz
with audio and short movement. No-build Rilgar05 screen 140711 logged the
120-unit policy marker, retained a coherent starting view, and measured
313.242 native FPS / 59.989Hz with audio. This checks the level-specific paths,
not handheld FPS or entire-level visuals. No ARM build, handheld deployment,
profiling, or dataset recheck; bundle this with a future meaningful candidate.

**Workflow review, 2026-11-06 13:46 UTC:** The no-build Kalebo translucent
activation screen took 27.123s and answered an untested level-specific question;
an OFF run would not be needed merely to establish readiness. For research
tickets, state the decision and stopping condition so an idea stops once its
eligibility or cost objection is clear. No-build lazy-focus ON→OFF boundary was
1.903s; the preceding preparation interval includes unknown useful work.
Next workflow review 14:16 UTC.

**Kalebo translucent prewarm local screen, 2026-11-06 13:49 UTC:** Frozen
102212 candidate, audio-WAV/async, cap200, short movement, additive and fade
prewarm plus translucent option: no-build run 134725 queued six fade variants;
both AREF96 exact main-view pipelines were ready after six frames before the
window, with no timeout or death/reload. Capture looked coherent. The 10s
screen measured 288.488 native FPS / 59.997Hz. This establishes that Kalebo
can prepare the additional variants locally, not that gameplay uses them or
that sustained physical FPS improves; do not deploy on this evidence alone.

**Current decision, 2026-11-06 13:42 UTC:** Kalebo fade prewarm remains an
opt-in candidate; its single moving pair eliminated two multi-second frames,
but the best recent slow five-second window is still about 26 FPS at ~60Hz.
The latest scheduler shortcut, tie-index deferral, dormant-actor shortcut,
rigid-low lighting, FP64 multiply and local lazy-focus screens did not produce
a supported handheld improvement and were removed. Existing saved evidence
does not isolate the current moving-scene bottleneck. The user has been asked
whether to allow one short targeted timing capture or keep the no-profiling
constraint; no answer or approval is assumed. Do not profile while pending.

**Explicit PGO launch guard, 2026-11-06 13:00 UTC:** ARM build lane accepts
`--pgo-profile <workspace-profile>` and validates the requested mode before
freezing source or compiling. Conflicting generation/manual profile flags and
`RUSTFLAGS`/`CARGO_ENCODED_RUSTFLAGS` (which shadow target flags) fail early.
Existing environment-based PGO remains supported. Focused harness test passed
125832. Use the explicit argument in future prepared PGO build commands.

**Actor draw-batching assessment, 2026-11-06 13:38 UTC:** Static fixed world
geometry is already retained; saved whole-scene mesh extraction/queue costs do
not support a large fixed-world rewrite. Cross-class exact rigid-low mesh
deduplication may reduce draws only for byte-identical meshes with matching
texture/pass bindings; five Kalebo traffic classes cap a single matching part
at four saved class draws, not 90. Actor texture arrays use per-class atlases,
and actual compatible co-visible batches are unproven. Naive handle aliasing
can change opaque equal-depth ordering and affect fades. A phase-level coalescer
would need adjacent compatible draws, contiguous instance ranges and the same
dynamic offset to preserve ordering. No implementation or new instrumentation
was justified; do not infer a 10% gain from instance counts.

**Kalebo lazy camera-focus local screen, 2026-11-06 13:26 UTC:** Reused frozen
082056 candidate (which predates Kalebo fade prewarm), audio-WAV, cap200,
movement600–630. ON 132431 activated before measurement and measured 276.779
FPS / 57.296Hz, OFF 132500 275.125 / 57.384; each had a ~0.5s maximum frame.
Single +0.6% local result is not a device gain; no rebuild or SD2 write, and
temporary native forwarding was removed. This follows the previous neutral
Pokitaru screen and does not establish a hitch fix.

**Exact FP64 multiplication feasibility, 2026-11-06 13:15 UTC:** A temporary
PS2 multiply alternative used exact f64 products for ordinary finite f32
operands, retained integer handling of zero/extended inputs, and passed the
existing independent arithmetic/truncation filters. Local Kalebo 131125
measured 288.878 FPS / 59.995Hz vs frozen 102212 candidate control 131454
288.784 / 59.976; different binaries, one directional neutral comparison.
Audio-WAV, short movement and fade prewarm used; no death/reload. The temporary
implementation was removed; no device write or new profile. Saved CPU samples
do not establish this primitive as a dominant current cost.

**Scheduler broad interior physical pair, 2026-11-06 12:56 UTC:** Same PGO
game 124031/runtime 122901, audio/async, Kalebo fade prewarm, cap200, short
movement. ON 124905 activated the shortcut and measured 29.733 FPS / 59.933Hz,
bins 30.0/26.0/28.4/29.3/30.6/30.8/30.3/30.9/30.7; OFF 125125 measured
29.746 FPS / 59.869Hz, bins 30.0/25.6/28.5/29.7/30.4/30.7/30.7/30.7/30.9.
Both had no death/reset or PCM drops, fade ready, clean audit and failcnt0.
One pair is neutral; the experimental scheduler path and forwarding were removed.
Image moved zero-copy to `/mnt/sdcard/rerac/lab/runs/20261106T125125Z-device-game-118187bc2ac7/runtime.squashfs`;
image-free 114805/124905 removed by receipt 125615; 060123 is preserved.
Inactive game bef39a and runtime d705 were removed by exact receipt 124743;
new runtime/game deployed via 124807/124817. Build122914 accidentally omitted
the requested PGO option, costing 573.849s compile and 99.497s to restart; it
was never deployed. Corrected 124031 used the saved profile and passed.

**Scheduler broad interior, 2026-11-06 12:29 UTC:** Default-off
`RC_ACTIVITY_BROAD_INTERIOR` accepts an activity-cache miss only when all
ordinary bounded coordinates are strictly well inside the update sphere;
boundary/exceptional inputs use the exact PS2 calculation. Signed zero and
subnormal coordinates remain safe; differential boundary/random and full plus
projected ordered-list mutation tests passed. Local 121945 ON activated a real
cache miss before measurement and measured 287.785 FPS (5s 292.6/282.8) versus
122214 OFF 280.694 (287.2/274.2), one same-binary pair. The marker did not
establish moving-window frequency. Both ~60Hz with audio-WAV. Physical 45s
Kalebo short-moving pair is prepared with audio, fade prewarm and zero-copy
runtime reuse after ARM PGO game 122914 and bridge runtime 122901 builds.
Oldest inactive game bef39a and runtime d705 were identified from prior receipts
for guarded retention before new releases; preserve image-free 060123.
Correction: 122914 built without the requested PGO environment and was not
deployed; a corrected PGO-use build is running before the prepared comparison.

**Workflow review, 2026-11-06 12:16 UTC:** Establish exactly what a marker
proves before scheduling a performance control; the approximate-lighting
marker proved selection but not visible GPU-lit execution. Its 27.128s OFF
render was directional only; the 99.597s ON→OFF gap included necessary image
review, with avoidable time unknown. When bundling independent switches,
preplan every contrast needed to attribute effects: the both-off control took
133.691s SSH and answered a real gap, with 172.786s result→connection including
unknown preparation. The retained-world proposal was ruled out by read-only
source investigation without a build. Next workflow review 12:46 UTC.

**Kalebo approximate rigid-low lighting screen, 2026-11-06 12:05 UTC:** A
temporary shader replaced directional lighting with ambient plus averaged
light colors for rigid low-LOD actor vertices, preserving texture/alpha/glow.
Local ON 115955 captured a coherent view and measured 286.483 FPS; OFF 120325
on the same frozen binary measured 293.005 FPS, both ~60Hz and audio-WAV.
The activation marker established logical rigid-low selection but did not
prove a nonhidden GPU-lit actor actually executed the shader branch, so this
single negative comparison is inconclusive about the shader's performance.
The experimental shader, marker and forwarding were removed; no device build
or SD2 write. Broader no-light was previously neutral on Pokitaru and dark.

**Kalebo hidden-actor / fixed-tie removal experiments, 2026-11-06 11:52 UTC:**
Same 112803 game/112710 runtime, audio/async, fade prewarm, cap200 and short
movement: tie deferral ON with hidden shortcut ON 114034 measured 29.776 FPS /
59.842Hz, bins 30.1/25.8/28.4/29.5/30.6/30.9/30.7/30.8/30.7; tie OFF with
hidden ON 114254 29.753 / 59.906Hz, bins 30.3/25.8/28.5/29.3/30.8/30.7/
30.5/30.9/30.7. Both shortcuts OFF 114805 29.893 / 59.897Hz, bins
30.0/26.3/28.8/29.5/30.8/30.9/30.7/30.8/30.7. Both shortcuts activated when
requested; fade pipelines ready, no deaths, zero PCM drops. One comparison each
is neutral; both experimental implementations were removed from source. Do
not repeat the tie-removal idea without new evidence: a Nov 5 attempt named
`RC_WORLD_TIE_INDEX_HOLD` was inconclusive, and this one reached the device.
The ARM build discarded substantial PGO counts from changed hot actor and world
selection systems; recorded counts are not a measured time cost. Audio stayed
enabled; peaks below cgroup limit and failcnt0. Runtime image moved zero-copy
to `/mnt/sdcard/rerac/lab/runs/20261106T114805Z-device-game-eef9ed0bfdc9/runtime.squashfs`;
image-free prior pair removed by guarded receipt 115110; 060123 preserved. Current game/runtimes were published by
113853/113840; exact old game/runtime backups removed by guarded receipt 113811.
The device candidate still contains the disabled experiments until next publish.

**Workflow review, 2026-11-06 11:46 UTC:** Prepare exact retention targets and
publication/pair commands while compilation runs, conditional on the decision
about PGO warnings. 4m53s elapsed from build result to retention, and 78.379s
from publication to first connection; useful review vs avoidable delay unknown.
State which options vary in paired tests; the prior pair isolated tie deferral,
not the common hidden shortcut. Physical auto-pair boundary 0.722s; no transport
redesign or additional checks needed. Next workflow review 12:16 UTC.

**Workflow review, 2026-11-06 11:16 UTC:** Search prior mechanism/option
aliases independently and read enclosing entries before proposing a supposedly
untested comparison; the Nov 4 Kalebo heading and neutral LOD1 result appeared
on different lines and were missed. The repeat used 27.129s local render and
270.767s from first physical connection to OFF result. Prepare a known physical
continuation while the local result is in flight; 205.651s elapsed from local
completion to connection, with useful review and avoidable delay not isolated.
Automatic ON-to-OFF boundaries were 0.689s physical and 2.035s native. Next
workflow review 11:46 UTC.

**Local Kalebo experiments, 2026-11-06 11:23 UTC:** Optional already-dormant
actor shortcut was active and locally 289.096 vs 286.394 FPS (110858/111048,
one pair). Optional fixed-baked-tie removal deferral was active and locally
289.986 vs 284.314 FPS (112058/112250), with dormant shortcut off; both kept
audio and coherent captures. These local gains do not establish handheld gains.
Tie deferral is strictly limited to fixed baked ties, keeps newly needed groups
immediate and order intact, bounds removal retention and resets on bank change,
hide/reveal and expiry. Baked terrain does not have the same shader rejection.
Focused tests and client-option checks passed; a single new ARM build 112803
and updated lightweight runtime 112710 are being prepared for a physical pair.

**Kalebo fixed terrain LOD1, 2026-11-06 11:02 UTC:** With fade prewarm ON,
same 102759 game/runtime, audio and short movement, local frame1020 LOD1
105215 retained the bridge/buildings and activated fixed LOD1 with no fallback.
Physical pair ON 105609 29.757 FPS / 59.781Hz, bins
29.8/25.6/28.7/29.1/30.6/31.0/31.0/30.7/31.0; LOD0 OFF 105824
29.802 FPS / 59.848Hz, bins 29.9/25.6/28.4/29.6/30.7/30.9/31.1/30.8/30.4.
No >100ms frames, deaths or resets; fade variants ready in both. LOD1 is
neutral and does not meet target; do not repeat. An older Kalebo-only pair
115454 on Nov 4 (28.141 vs 28.076 FPS) was already neutral but missed in
our initial history search. Runtime image moved zero-copy to
`/mnt/sdcard/rerac/lab/runs/20261106T105824Z-device-game-cf1aa1630b90/runtime.squashfs`;
image-free ON 105609 removed by cleanup receipt 110153, 060123 preserved.

**Kalebo fade-prewarm pair, 2026-11-06 10:46 UTC:** One new ARM game
candidate `20261106T102759Z-build-812fd14c5ea4/candidate`, existing runtime
`6e2d5cd4`, level16 audio/async cap200 and movement `600-630:stick 0 -1`.
Fade ON 103852 had all four AREF8 variants ready before measurement and
measured 29.817 FPS / 59.900 actual game Hz, max 77.794ms, measured 5s bins
26.1/28.7/28.8/31.0/30.6/30.9/30.9/30.6/30.8. OFF 104231 with additive
prewarm only measured 28.041 FPS / 56.148Hz, max 1,935.241ms and bins
16.3/23.1/29.1/30.3/31.0/30.8/30.9/30.9/30.7, with two frames over 100ms.
No deaths/reloads; audio enabled, zero PCM drops, cumulative underruns 25/20;
peak cgroup 502,366,208/529,780,736B and failcnt0. One pair supports a stall
improvement, but ON still misses the >30 FPS window goal. Current runtime image
is `/mnt/sdcard/rerac/lab/runs/20261106T104231Z-device-game-77d70ab2310b/runtime.squashfs`,
moved zero-copy; image-free ON run removed with receipt
`20261106T104632Z-guarded-retention-79b2c4a29e8c/cleanup-receipt.json`.
Game-only deploy `20261106T103708Z-deploy-ffec0f496028`, oldest inactive game
backup removed by receipt `20261106T103649Z-guarded-retention-25b9af9b7115`;
preserve image-free 060123. No game-data rechecks.

**Workflow review, 2026-11-06 10:46 UTC:** Use the existing physical pair
supervisor for predecided control runs; this pair had an 82.034s result-to-next
connection gap, with the recoverable portion unknown. Track the original build
session/container until completion; host PID absence missed a live container
build and a queued retry was cancelled before compiling. `benchmark_command.py
--run` runs on the host, while `device_pair.py` runs in the device container.
Next workflow review 11:16 UTC.

**Workflow review, 2026-11-06 10:16 UTC:** Read the existing local run's
gameplay death/reload lines when deciding whether a movement script is usable;
095309's screenshot showed a post-reload scene, and its log already exposed
the death that made physical 095522 unnecessary (126.009s SSH wall time).
No additional run or data check is needed. The later physical comparisons had
1.87–1.91s transport overhead and about 1ms zero-copy image reuse; keep batching
independent, ready changes into one candidate while evaluating them separately.
Next workflow review 10:46 UTC.

**Kalebo additive prewarm screen, 2026-11-06 10:12 UTC:** Existing game and
runtime, same 600–630 movement/audio/cap200 settings as 100410, with only
`moby_prewarm` enabled. ON 100941 reached its exact main-view additive
pipeline ready after 29 frames, before measurement; it still measured
27.848 FPS / 2,522 actual ticks / 56.006Hz with consecutive 2,042.624ms and
958.573ms frames. Post-marker present bins 15.9/23.0/28.6/30.0/30.6/30.8/
30.9/31.0/31.1, vs OFF 100410's 30.2/12.0/28.4/29.0/30.4/31.1/30.9/
30.7/30.7. Both logs place tick600 immediately before measurement, so route
timing was comparable. No deaths/reloads, 16 cumulative underruns, zero PCM
drops, peak 513,699,840B, failcnt0, audit passed. One pair does not establish
the stall cause; additive prewarm is not a useful fix here. Image moved
zero-copy 100410→
`/mnt/sdcard/rerac/lab/runs/20261106T100941Z-device-game-b7fd2aff1c92/runtime.squashfs`.
Pinned cleanup receipt
`work/handheld/20261106T101327Z-guarded-retention-f625713678ac/cleanup-receipt.json`
removed only image-free 100410; current image and 060123 remain. No game-data
check or deployment.

**Kalebo short moving route, 2026-11-06 10:07 UTC:** Local frame1020 100238
with `600-630:stick 0 -1` showed Ratchet on the bridge with no death. Physical
45s audio+async cap200 run 100410 also logged no death/reload: 28.000 FPS /
2,528 actual ticks / 56.178Hz, p95/max 40.421/1,916.440ms. Post-marker 5s
present bins were 30.2/12.0/28.4/29.0/30.4/31.1/30.9/30.7/30.7. Two long
frame intervals, 1,916.440ms and 965.157ms, ended roughly 4.676s/5.679s
after measurement start; frame/present timestamp alignment is approximate.
Existing logs show no death, scene transition or explicit shader compile near
them; a fade/translucent actor appeared afterward, so a first-use pipeline is
only a hypothesis. There were zero sampled upload allocations/evictions and
604 reused/0 new framebuffer sets in adjacent existing logs. Audio on, 19
cumulative underruns, zero PCM drops, peak 514,928,640B, failcnt0, clean
audit. Runtime image moved zero-copy 095522→
`/mnt/sdcard/rerac/lab/runs/20261106T100410Z-device-game-7f448fe01730/runtime.squashfs`.
Pinned cleanup receipt
`work/handheld/20261106T100704Z-guarded-retention-68efbbc99275/cleanup-receipt.json`
removed only image-free 095522. No game-data recheck.

**Kalebo long movement / death confound, 2026-11-06 09:58 UTC:** Local
frame1020 095309 showed the `600-1020:stick 0 -1` route on the bridge, but
physical 45s cap200/audio+async run 095522 drove Ratchet off and logged deaths
at game ticks 883 and 282 with a reload/counter reset. Overall 27.102 FPS,
maximum frame 1,018.896ms and bins 30.3/10.4/27.1/28.6/27.4/30.2/30.1/
30.0/30.1; the 10.4 bin coincided with the first death/reload. The reported
1,123 Game::counter ticks / 24.948Hz is invalid as a continuous-gameplay rate
because the counter reset; fixed-schedule sampler was 2,424 / 53.850Hz and is
not a substitute. No first-use pipeline compilation was logged near the stall.
Audio on, zero PCM drops, 22 cumulative underruns, peak 509,812,736B,
failcnt0; result/audit/lifecycle passed. Runtime image moved zero-copy
093932→`/mnt/sdcard/rerac/lab/runs/20261106T095522Z-device-game-9e568a3ccd62/runtime.squashfs`.
The no-build local `600-780` route 100107 also logged death at tick882 after
input stopped, so it was not sent to the device; `600-630` is being screened.
Don't characterize the death-containing run as ordinary sustained gameplay. Pinned launcher cleanup
receipt `work/handheld/20261106T100040Z-guarded-retention-1722d71b9f32/cleanup-receipt.json`
removed only image-free 093932; the active image and 060123 remain.

**Workflow review, 2026-11-06 09:46 UTC:** Use the pinned cleanup launcher
for future exact-path retention; the failed and successful Umbris cleanup IDs
were 5m26s apart, with avoidable delay unknown. Amortize game publication
across already-ready independent comparisons: each avoided current game
reconstruction saves about 84.55MB of SD2 output (flash wear not measured).
Keep uncompressed packaging: the earlier compressed image saved ~51.2MB per
publication but had higher memory and Hoven global OOMs. The Umbris physical
pair's result→OFF-connection boundary was 0.713s; visual-pair boundary 24.600s
included unknown useful work. Next workflow review 10:16 UTC.

**Pinned cleanup launcher, 2026-11-06 09:52 UTC:** Added
`tools/handheld/retain_device.py` to stream the existing exact-path SD2 guard
through the established enrolled-key SSH helper. It records host/key receipt
and prints its run directory before SSH, bounds the owned process group, and
treats interrupted/incomplete output as failure. It does not select targets,
inspect game data or add a separate status lane; choose image-free paths from
existing custody receipts. Focused fake-key/target and mocked timeout tests
passed one each; workflow review found no blocker. Use for the next already
authorized cleanup, not a separate test run.

**Umbris cap120 moving route, 2026-11-06 09:43 UTC:** Local frame3000
093443 with `2100-3000:stick 0 -1` moved Ratchet from the starting position
to the nearby crate/edge, changing the camera view. Same deployed game/runtime
and 092018's 90s audio+async/gentle/prewarm cap120 settings, physical movement
run 093932 passed: 35.371 FPS overall / 5,383 actual ticks / 59.800Hz,
p95/max 36.992/58.503ms, no frames >100ms. Measurement-relative 5s bins
49.5/39.9/46.3/44.5/41.4/34.4/31.0/30.7/31.4/31.5/32.2/32.0/32.1/
32.3/32.3/32.5/31.9/32.4 were all >30. Audio on, 18 cumulative underruns,
zero PCM drops; peak 410,009,600B, failcnt0, audit clean. This one short
route does not establish whole-planet performance or fix the intermittent
hitch. Image moved zero-copy 092319→
`/mnt/sdcard/rerac/lab/runs/20261106T093932Z-device-game-954b0d95d752/runtime.squashfs`.
Guarded cleanup receipt
`work/handheld/20261106T094342Z-umbris-off-retention-5bad78daa959/cleanup-receipt.json`
removed only image-free 092319; 060123 and the current image remain. No data
recheck or deployment.

**Umbris cap120 physical pair, 2026-11-06 09:30 UTC:** Same deployed game
bef39a885c/runtime 6e2d5cd4, 90s level07, saved 025010 audio+async/gentle/
prewarm settings, no game/runtime deploy. Cap120 ON 092018 measured 36.148
FPS / 5,384 actual ticks / 59.810Hz, p95/max 35.950/58.350ms; cap200 OFF
092319 34.936 / 5,383 / 59.796Hz, 38.618/64.425ms. Measurement-relative
5s bins ON 49.2/39.9/46.5/45.5/41.2/34.3/33.1/33.1/33.2/33.2/33.7/
33.0/33.2/32.3/32.4/32.8/32.7/32.2 vs OFF 49.5/39.6/45.9/43.9/40.9/
33.4/31.7/31.3/32.1/31.7/32.0/31.2/31.7/31.3/30.8/31.0/30.8/31.0.
This single pair favors cap120 by 1.212 FPS overall; all measured bins were
>30, but neither run reproduced 025010's intermittent 338.63ms spike, so it
does not establish that the hitch is fixed or whole-level coverage. Audio on,
zero PCM drops, 20/28 cumulative underruns (sound playing at final tick was
zero; speaker audibility not newly checked). Memory peak 442,494,976/
408,272,896B, failcnt0. Both audits/teardown passed. Runtime image moved
070352→092018→092319 with zero copies, now at
`/mnt/sdcard/rerac/lab/runs/20261106T092319Z-device-game-5bad78daa959/runtime.squashfs`.
ON-only cleanup 093205 failed before any remote guard/deletion because its SSH
invocation omitted the established pinned known-hosts file. Retrying with the
existing pinned settings succeeded: receipt
`work/handheld/20261106T093731Z-umbris-on-retention-6db58a0ebc02/cleanup-receipt.json`
removed only 092018; 060123 and current image 092319 remain, host-key records
unchanged. Local frame3000 cap120 091409 vs cap200
091603 omitted a distant tower/background details but kept the nearby route;
selected ties 121 vs212. User permits distant scenery reduction; this is one
view, not a whole-level quality check. No dataset recheck.

**Workflow review, 2026-11-06 09:16 UTC:** Convoy visual builds took
80.325/81.374s, renders 37.510/37.564s; subsequent images and 45s pair reused
frozen binaries. Pair renders were 66.907/67.008s with 2.094s handoff. The
visual-result→control gap was 50.078s and control→performance 54.368s,
including necessary review; avoidable time unknown. Prepare continuation
commands before visual review, retaining visual rejection as the stop. The
chained Umbris images already do this. No new verification stage. Next
workflow review due 09:46 UTC.

**Pokitaru cap115 visual screen, 2026-11-06 09:12 UTC:** Frozen candidate
064034 frame1020 capture 091112 passed and confirmed cap115, but the prominent
towers remain absent relative to accepted cap120. Reject this setting alongside
100/110; no hardware test, rebuild, SD write or data recheck.

**Pokitaru textured convoy-grid local pair, 2026-11-06 09:06 UTC:** Default-off
local prototype snapped rigid low-LOD class1265 mesh positions to a shared
integer grid and removed collapsed triangles, retaining UVs, materials,
lighting attributes and index order. Same-candidate frame1020 ON 085859 and
OFF 090148 looked coherent at that one viewpoint. 45s audio-WAV ON 090320
activated early and measured 410.375 FPS / 59.9996Hz vs OFF 090429 405.589 /
59.9983 (+1.18%); first 5s 372.32 vs 367.58 FPS (+1.29%); both audits passed.
This one local pair misses the ~2% gate; close-range/jet visuals, displaced
render bounds and lifecycle were not established. Removed temporary code;
no device write or data recheck.

**Pokitaru convoy proxy visual screen, 2026-11-06 08:54 UTC:** A deliberately
crude local-only grey cuboid replaced rigid low-LOD dynamic class1265 cars;
normal simulation/collision/audio and high LOD were untouched. Frame1020
capture 085155 passed with the visible-proxy marker, but shows a large grey
block intruding into the view relative to accepted cap120 180659. Reject this
representation as too ugly. No matched OFF/timing, device write or data
recheck; temporary code removed. The captures used different candidates.

**Workflow review, 2026-11-06 08:46 UTC:** Use `followup_task` for each new
assignment to an existing agent, including one that has completed;
`send_message` alone does not restart it. An estimated five-minute delay
followed this mistake (exact timestamps unavailable). Ask the reviewer to
check that synthetic fixtures reach their intended branch; rerun only a
corrected focused test. Camera pair build/ON/OFF took 119.925/67.359/67.061s;
back-face visual build/render took 118.373/37.564s. Visual gates avoided
unnecessary device/timing runs. Next workflow review due 09:16 UTC.

**Pokitaru prop back-face visual screen, 2026-11-06 08:36 UTC:** Fresh
local-only fixed-prop pipeline omitted back faces at cap120; frame1020
capture 083353 passed with its specialization marker and nonempty ties.
Compared with accepted cap120 frame180659, obvious holes appear in the
foreground dock/pillar structure. Retail draws both sides, so broad culling
fails the visual gate; experiments were removed without OFF timing, device
write or data recheck. The captures used different candidate builds.

**Pokitaru lazy camera-focus local pair, 2026-11-06 08:26 UTC:** Opt-in
live-table predicate avoided the per-tick whole-table focus projection and
preserved ordered collision pose-cache touches, including separately excluding
canonical hero and current body. Three focused tests passed after correcting
a one-sided test fixture. 45s moving cap120/audio-WAV ON 082056 activated
before measurement and measured 409.844 FPS / 60.022Hz vs OFF 082405
408.521 / 59.998 (+0.323%); both audits passed. First five-second bin was
367.9 vs 367.2 FPS. The small local signal does not justify deployment.
Public/debug focus snapshots and alternate fly-away camera transitions also
need a larger lifecycle design before promotion. Temporary code and tests
were removed; no device write or game-data recheck.

**Workflow review, 2026-11-06 08:16 UTC:** Coarse-grid compile/render took
80.669s/32.088s; selective-small-prop took 83.779s/32.587s, both reusing
431/432 Cargo artifacts. The frozen-candidate cap110 capture took 37.367s.
When a fallback is already decided and independent of interpretation, include
it in the original execution ticket; the earlier 4m28s gap included useful
review and its avoidable portion is unknown. Batch compilation only for
already-ready independent experiments; potential one 81–84s compile saved,
net savings unmeasured. Short numeric gates avoided unnecessary OFF/device
runs. Next workflow review 08:46 UTC.

**Pokitaru selective small-prop local screen, 2026-11-06 08:10 UTC:**
An opt-in on top of cap120 shortened small-prop distance using
`clamp(65.5*radius,80,120)` while retaining large structures. The focused
boundary test passed and 10s audio-WAV run 080732 passed with the setup
marker, but the first 12 selected-index summaries all matched cap120 064941
exactly (91,092/906,768). The experiment failed the early-work gate and was
removed without an OFF pair, device write or data recheck.

**Pokitaru cap110 visual screen, 2026-11-06 08:00 UTC:** Reused native
candidate 064034 for frame1020 capture 075917. Cap110 removes the same
prominent towers as rejected cap100 and leaves floating-looking scenery,
unlike the accepted cap120 180659. Reject cap110 as well; no hardware test,
rebuild, SD write or data check.

**Pokitaru coarse-grid local screen, 2026-11-06 07:56 UTC:** A deliberately
lossy fixed-prop prototype snapped world positions to a 0.5-unit grid and
removed newly degenerate triangles while padding tie spheres. Single 10s
cap120/audio-WAV run 075256 passed with selected-group activation. First 12
visible-index samples were 87,357/707,079 vs cap120 baseline 91,092/906,768:
only 4.1% fewer selected indices despite 22% fewer level-wide indices. This
misses the predecided 25% selected-work gate. It was not a quality-approved
LOD or true simplification upper bound; the local-only patch was removed,
with no OFF pair, device write or game-data recheck.

**Workflow review, 2026-11-06 07:46 UTC:** 071747 and 073353 compiled in
80.331s/84.592s and rendered in 32.388s/32.391s; each reused 431/432 Cargo
artifacts, so cache repair is unsupported. The frozen-candidate visual run
took 37.765s. Request an interim actionable lead or explicit no-lead answer
from the ideas agent after a bounded investigation, and return activation/gate
results promptly before deeper interpretation; time savings are unmeasured.
Keep short screens and predefined rejection gates. Next workflow review 08:16.

**Pokitaru prop-chunk local screen, 2026-11-06 07:36 UTC:** Default-off fixed
prop prototype split tie/LOD index ranges into <=128-triangle chunks with
conservative world-space sphere/frustum culling and relevant-key invalidation.
Two focused range/bounds and cache tests passed. 10s cap120/audio-WAV native
screen 073353 activated and passed its audit. First 12 selected-index samples
were 81,528/906,768 vs 91,092/906,768 in 064941 (10.5% fewer, below the
predecided 25% gate); it also caused more selection reevaluations. Sampling
uses one scene and frame timing, not a formal matched image or handheld
comparison. The temporary code/switch were removed without an OFF performance
pair, device write or data recheck.

**Pokitaru cap100 visual screen, 2026-11-06 07:24 UTC:** Existing native
candidate 064034, weld OFF, frame1020 gameplay-follow capture 072234 passed
and confirmed cap100. Compared with previously accepted cap120 180659 at the
same scripted viewpoint, cap100 removes several prominent towers and leaves
more floating-looking pieces in the water. Reject this more aggressive
setting under the user's playable/not-too-ugly constraint; it was not deployed
or benchmarked on device. Captures used different candidate builds. No
game-data recheck or SD write.

**Pokitaru exact-degenerate local screen, 2026-11-06 07:21 UTC:** An opt-in
removed only fixed prop triangles with two bit-identical finite world positions
and matching LOD tags. 10s audio-WAV native screen 071747 activated on a
selected nonempty group and passed its audit, but the level-wide source index
total fell by only three indices (906,768→906,765), and the first 12 existing
selected-index summaries matched cap200 065050 exactly (182,784). The images
are at different route/camera positions and cannot establish visual equality.
Local audio had no underruns but dropped frames without a local audio device.
The negligible geometry reduction fails the prior 25% gate; the temporary
experiment was removed, with no OFF run, device write or data recheck.

**Workflow review, 2026-11-06 07:16 UTC:** Physical pair ON result to OFF
connection took 0.739s, versus the previous 113.350s boundary (112.610s
observed reduction). Prepare exact cleanup targets using saved removal and
individual image-move receipts; exclude already-removed or insufficiently
supported targets and keep one integrated guard. Supply baseline, candidates,
common overrides and both settings in the execution ticket; the roughly 90s
readiness-to-launch interval includes unknown useful work. Return key results
as soon as saved, then prepare eligible cleanup alongside independent work.
The cleanup-preparation interval's avoidable portion is unmeasured. Next
workflow review due 07:46 UTC.

**Pokitaru cap120/cap200 device pair, 2026-11-06 07:08 UTC:** Same deployed
game bef39a885c/runtime 6e2d5cd4, 45s moving +600 route, audio+async and
prewarm settings, 192p Minimal. ON cap120 070132 measured 37.125 FPS /
60.432 actual ticks/s, p95/max 46.785/77.229ms; OFF cap200 070352 measured
37.288 / 60.310, 38.624/69.480ms. Measurement-relative 5s windows ON
29.9/32.1/35.5/36.6/40.3/40.1/38.9/38.1/39.8 vs OFF
27.9/30.6/34.3/35.3/40.4/39.9/40.1/40.4/40.5. One matched pair suggests
the shorter cap helps the opening but not average FPS; neither proves all
routes or stable >30 in the first window. Audio enabled, zero PCM drops,
20/18 cumulative underruns; peaks 471,429,120/464,396,288B, no cgroup
failures. Audits passed. Image moved 060123→070132→070352 with zero copies;
no game/runtime deployment or data recheck. User accepted cap120's visual and
audio tradeoff. The device_pair helper now supports `--opposite` for mutually
exclusive options; its existing focused test passed. Combined cleanup for
060123 and 070132 was rejected before SSH because automatic review could not
establish 060123 image-free. A narrower guarded cleanup succeeded and removed
070132 only: `work/handheld/20261106T071518Z-cap-pair-retention-056bc018/cleanup-receipt.json`.
060123 remains; the reusable image remains in 070352.

**Pokitaru cap120 local pair, 2026-11-06 06:52 UTC:** Reused native candidate
064034 with its vertex-weld option OFF, avoiding a rebuild. Moving audio-WAV
45s cap120 064941 measured 410.74 FPS vs cap200 065050 406.17, both ~60Hz;
derived first five measured seconds were 365.0 vs 361.4 FPS. First 30 existing
post-window index summaries averaged 113,368 vs 189,806 (40.3% fewer), but
lack tick timestamps so route alignment is approximate. Both audits passed,
audio telemetry had zero underruns but local speaker output was unavailable.
This ~1% native signal does not establish handheld performance; Mali differed
materially from native on Rilgar, so a matched physical settings-only pair on
the already-deployed build is being considered. No data recheck or SD write.

**Workflow review, 2026-11-06 06:46 UTC:** Saved receipts attribute the two
recent native ON runs to 121.078s/117.624s compilation and 67.259s/67.060s
rendering; staging took 0.330s/0.333s. Cargo reported 430 of 432 artifacts
fresh; only rc_game and rerac rebuilt, so dependency-cache repair is not
supported. When two independent experiments are ready together, putting both
behind default-off switches in one frozen candidate could avoid one roughly
two-minute compile, but combined-build and net savings have not been
measured. Keep adaptive ideas separate and reuse an existing candidate when
only settings change. Next workflow review due 07:16 UTC.

**Pokitaru fixed-prop weld screen, 2026-11-06 06:45 UTC:** Local-only exact
full-payload vertex sharing within each fixed prop reduced setup vertices from
290,337 to 282,666 (2.64%); a marker proved an actual stored duplicate, not
necessarily a visible one. Same-candidate moving audio-WAV 45s ON 064034
measured 407.48 FPS / 59.998Hz versus OFF 064341 402.93 / 59.996Hz (+1.13%);
both audits passed and local WAV telemetry had no underruns. Local speaker
playback was unavailable. The small single-pair difference does not justify
device deployment; experimental changes were removed. OFF chained after
2.054s, with no game-data recheck or SD write.

**Pokitaru shadow-probe local screen, 2026-11-06 06:37 UTC:** An opt-in,
shadows-OFF probe guard skipped only when the live moby cell contained no
possible posed collision candidate, preserving the history-sensitive pose
cache. Same-candidate moving 45s audio-WAV ON 063201 measured 407.57 FPS /
59.999Hz versus OFF 063512 409.19 FPS / 59.996Hz; marker proved a real skip,
both audits passed, and neither had a local audio underrun. A local audio
device was unavailable, so the WAVs do not prove speaker output. The slight
negative difference does not justify device deployment; experimental changes
were removed. Reenabling shadows would also have required slab refresh before
any promotion. Native OFF chained after 2.046s; no data recheck or SD write.

**Physical pair supervisor, 2026-11-06 06:25 UTC:**
`tools/handheld/device_pair.py` runs inside `rerac-handheld-device`, prepares
ON and OFF from the same baseline/candidates, and starts OFF only after the
existing ON result/audit and a supplied client-log activation marker pass.
It reuses `native_pair.run_harness` for process cleanup and the existing
per-run integrated guards; it adds no data check. Focused device-pair and
shared lane-result tests passed one each, and the workflow reviewer found no
blocker. Use for the next predecided physical ON/OFF pair; its actual boundary
saving is not yet measured. Preserve a manual visual decision when required.

**Pokitaru fixed-prop blend upper bound, 2026-11-06 06:14 UTC:** Local-only
diagnostic disabled blending on all fixed prop depth-tested fragments while
preserving phase, AREF96 and depth; fractional-alpha colors could change,
so this was not a playable preset. The focused state test passed. Matched
moving Pokitaru 45s 061102 ON measured 411.81 FPS vs 061336 OFF 407.69
(+1.01%), both 60Hz; p95 4.002/3.950ms. All 27 tie LOD summaries matched;
both audits passed with WAV capture. This broad upper bound is too small to
justify a more selective implementation or device write; experiment removed.
No device/SD writes, profiling or game-data rechecks.

**SD2 run cleanup, 2026-11-06 06:05 UTC:** Integrated guarded receipt
`work/handheld/20261106T060532Z-run-retention-c5611134610c/cleanup-receipt.json`
removed only completed image-free runs 050147 and 055730. Current image is in
060123; game/runtime releases, saves and shared data were preserved.

**Kalebo selective-cap physical pair, 2026-11-06 06:04 UTC:** New game
`bef39a885cbbe4cab70231483db3c442a852c4d9535171d526a13d3aa648250c`
and runtime `6e2d5cd4bdab9b0c2d624da101655406d86868d18fd5951a0105172b1c276dd6`,
audio+async, cap200, 192p Minimal, 30s stationary. ON 055730 averaged
**30.476 FPS / 59.986 actual ticks/s**, measured present windows
30.2/30.4/30.4/30.6/30.7/30.6, p95/max 37.291/47.820ms. Same-candidate
OFF 060123 averaged **30.361 / 59.988**, completed measured windows
30.5/30.7/30.2/30.4/30.1 (next window after measurement end), p95/max
40.254/51.002ms. The +0.38% average is not a reliable speed gain; retain
the experimental selective option OFF by default. Both samples were only the
starting view, with audio enabled; ON/OFF underruns 13/18 cumulative, zero
PCM drops, no client errors; speaker playback was not newly assessed. Peaks
514,166,784/513,433,600B, zero failcnt; lifecycle clean. Runtime image moved
zero-copy from 050147→055730→`/mnt/sdcard/rerac/lab/runs/20261106T060123Z-device-game-86a5ca2f3f5a/runtime.squashfs`.
Game delta transferred 10,250,633B and reconstructed 84,549,196B; runtime
delta transferred 7,760B and reconstructed 381,451B. Retention receipt
055349 removed old game 50905a2b and runtime 2039a496; current game + backups
d2a84926/bd2ffbee, current runtime + backups d705bec3/8a0fcba4. No data check.

**Workflow review, 2026-11-06 05:46 UTC:** Prepare exact retention paths and
next commands during an existing build/render, but execute cleanup only with
its integrated fresh guard and device ownership. The 05:17–05:20 preparation
interval mixes useful work with unknown overhead; no saving is measured.
Carry one complete known-good comparison environment, including explicit
`RERAC_NATIVE_ASYNC_PIPELINES=1`, and change only the experiment variables;
define candidate/release IDs once. The omitted native setting and mistyped
release ID were caught before action, so no wasted run is demonstrated.
Next workflow review due **06:16 UTC**.

**Rilgar memory interpretation, 2026-11-06 05:33 UTC:** Saved 050147 cgroup
peak 581.7MiB versus 030221 492.0MiB includes startup, compositor and teardown.
After all charged processes exited, retained file cache was 131.4MiB versus
56.0MiB and RSS was zero; first controller membership after reboot was also
different. First-touch cache charging plausibly contributes to the peak
difference, but these snapshots are not synchronized and cannot isolate peak
application memory. Both had zero memory/memsw failures. Keep the existing
600MiB cap; the 18.3MiB measured margin is narrow, not full-stack headroom.
No extra memory/profile run or cache flush is justified.

**Kalebo selective-cap local screen, 2026-11-06 05:33 UTC:** A Kalebo-only
candidate keeps cap200 for larger props and applies `clamp(65.5*radius,
120,200)` to smaller props. Same-candidate audio-on 30s 052633 ON measured
335.772 FPS / 59.995 ticks/s, 178,563 selected indices versus 053113 OFF
332.175 / 59.996, 193,827 indices (+1.08% FPS, −7.9% indices). The large
opening connecting building remains intact. Existing rail viewpoint at
frame300 053311 also preserves nearby route geometry relative to 042200.
Small distant collision-bearing pieces may still disappear; two viewpoints
do not establish whole-level playability. Consider one bounded physical
Kalebo screen, with audio, the existing 600MiB cap and zero-copy image.

**SD2 run cleanup, 2026-11-06 05:20 UTC:** Integrated guarded cleanup receipt
`work/handheld/20261106T052013Z-run-retention-7c7936a156cd/cleanup-receipt.json`
removed exactly completed, host-backed, image-free runs 025010 and 030221.
Current runtime image remains in 050147; game/runtime releases, shared data,
and saves were preserved. No data/content recheck.

**Workflow review, 2026-11-06 05:16 UTC:** State the exact container in the
initial ticket: build the target runtime in `rerac-handheld-device`, prepare
and deploy deltas in `rerac-dev` with zstd; no extra dependency probe. Failed
044939 and successful 045047 IDs are 68s apart, but avoidable retry time was
not isolated; actual successful transfer took 0.7s. Supply the complete
scene settings, candidate, route, audio, duration, and ON/OFF environment in
the first benchmark ticket. Kalebo preparation occupied about five minutes,
with useful vs avoidable time unknown. Keep the zero-copy workflow; recovery
and its focused image-selector fix addressed real blockers. Next workflow
review due **05:46 UTC**.

**Kalebo cap120 visual rejection, 2026-11-06 05:16 UTC:** Same frozen native
candidate, 30s audio+async, cap120 051323 measured 335.751 FPS / 59.997 ticks/s
versus cap200 051416 330.328 / 59.999 (+1.64%); selected world indices fell
193,827→105,402. The cap120 frame loses most of a large connecting building
and leaves floating pieces, unlike cap200. This fails the user's not-too-ugly
constraint for Kalebo; do not deploy this global cap there. Both native audits
passed. No device/SD write or data check for the comparison.

**Rilgar cap120 physical result, 2026-11-06 05:04 UTC:** Runtime-only
candidate d705bec3 / unchanged game d2a84926, audio+async, gradual recovery,
192p Minimal, grid uniform: 050147 measured **34.399 FPS / 60.642 actual
ticks/s**, p95/max 33.213/43.504ms. The nine completed measured five-second
present windows were **33.5/34.7/34.8/34.6/34.7/34.5/34.0/34.6/34.1**;
earlier 1.8/1.9/29.5 bins preceded pipeline readiness and the 45s measurement.
Saved cap200 030221 measured 30.057 / 60.780, with its completed measured
windows 29.2/29.7/30.2/29.9/30.5/30.4/30.0/30.4. Different reboot/runtime
state and a single pair limit attribution. Audio was enabled; 15 cumulative
underruns appeared by tick600 and did not increase, no PCM drops or client
stream error. Speaker playback was not newly checked. Peak cgroup was
609,951,744B (~581.7MiB), leaving ~18.3MiB of the 600MiB cap; failcnt/OOM
zero. Prior 030221 peak was 515,915,776B; cause of the difference is unknown.
`target_met=false` because gradual recovery remains excluded from formal
acceptance; do not call all-level or formal target complete. Image moved
from 030221 to `/mnt/sdcard/rerac/lab/runs/20261106T050147Z-device-game-f4ff252d7631/runtime.squashfs`
with **zero copied bytes** and no data/content check. Foreground/loop/memory
teardown passed. Game d2a84926, runtimes d705bec3/8a0fcba4/2039a496 remain.
Explore Kalebo cap120 next locally; its prior cap200 scene measured 30.211 FPS,
first bin29.6, with 193,827 indices and 843 visible ties. Avoid assuming the
Rilgar visual/performance tradeoff generalizes.

**Workflow review, 2026-11-06 04:46 UTC:** Device tickets must specify the
exact operation with its single integrated fresh guard and explicitly forbid
substituting a separate `device-status` lane. The unnecessary 044212 lane
sampled at :14/:16/:18 and spent 4.8s in SSH; its two repeated snapshots
account for 4s observed waiting, with other recoverable delay unknown. The
absent menu was real and its focused inspection/recovery was useful. Chain
recovery, runtime deployment and benchmark in one conditional runner job;
do not insert another preliminary status lane. The native pair boundary was
2.062s. Next workflow review due **05:16 UTC**.

**Rilgar 120-unit prop cap local screen, 2026-11-06 04:35 UTC:** Same frozen
game candidate, audio+async, grid uniform and otherwise matching settings:
043308 cap120 measured 281.551 FPS / 60.930 actual ticks/s versus 043359
cap200 276.233 / 60.900 (+1.93%). Existing world indices fell 212,601→124,725;
visible ties fell 195→95. The 120 frame loses distant city buildings but
retains the nearby area and coherent main skyline; the user permits reduced
detail and previously accepted this distance on Pokitaru. Both local audits
passed with PCM capture. Hardware cap200 030221 was only 30.057 FPS with two
early sub-30 windows. Three focused option tests and runtime-only candidate
`work/handheld/20261106T044022Z-build-bridge-runtime-5326a7fc29da/candidate`
passed. The handheld was reachable with SD2 mounted but status 044212 found
no native frontend and `act_go=app`; one focused inspection found no active
application. Guarded transient `appmenu`/`safe_quit` recovery returned the
menu. Deploy 044939 failed locally before SSH because it ran in the handheld
container without zstd; rerac-dev deploy 045047 then published runtime
`d705bec3…` (7,649B transferred / 381,009B reconstructed). The integrated
guard of run 045128 found the recovered frontend absent again. Display CMA
allocation errors appeared nearby, but attribution is unproven; a guarded
normal reboot restored the menu and SSH (boot `48366715…`). Run 045629 then
stopped because the clean runtime image's vfat inode changed across reboot
(lease 119262, current 59240, same SD2 device 45841); no image or game bytes
were read. A host-side selector fix now permits explicit recorded-provenance
reuse on confirmed reboot and SD2 vfat while retaining the clean historical
lease and current loop checks; tests and retry are pending. The deployed game
and image in 030221 remain unchanged. This changes rendered
content, so performance gain is a quality tradeoff, not same-content speed.

**Rilgar rider path cache, 2026-11-06 04:28 UTC:** A temporary opt-in used
endpoint-validated direction reuse and avoided cloning the rider spline. Its
focused live-roll/endpoint-mutation test passed and an exact segment-hit
marker activated in warmup. Native 30s 042335 ON measured 272.697 FPS /
60.992 actual ticks/s versus 042630 OFF 273.182 / 60.796 (−0.18%); both
passed audits and captured PCM. Removed the experiment; no device/SD writes,
profiling or game-data rechecks.

**Rilgar rider glow-joint batching, 2026-11-06 04:19 UTC:** A temporary
opt-in used the existing exact chain evaluator for the three visible rider
glows. The focused independent-chain test passed and a real shared-ancestor
marker activated during warmup. Same-candidate native 30s 041336 ON measured
272.795 FPS / 60.999 actual ticks/s versus 041632 OFF 272.765 / 60.966,
effectively unchanged. Both passed audits with PCM capture; the experiment
was removed. No device/SD writes, profiling or data rechecks.

**Workflow review, 2026-11-06 04:16 UTC:** Include the final edited block in
the existing pre-ticket review before handing source ownership to the test
runner. A missing delimiter caused one failed test/redispatch; recoverable
time is unmeasured. Do not add a separate syntax or broad-test stage. Keep
activation semantics first: the fence gate skipped the scheduled 30s OFF
measurement when ON did not activate (full avoided process duration is
unknown). The spark pair spent 122.378s compiling, 83.343s/83.193s rendering,
and 2.158s between renders; no transport bottleneck is established. Continue
automatic pairing, concurrent read-only review, and explicit source/Cargo
ownership. Next workflow review due **04:46 UTC**.

**Umbris shared spark-curve screen, 2026-11-06 04:08 UTC:** A temporary
exact-key, bounded cache reused type-11 spark size results before per-particle
camera adjustment. Its focused bit-equivalence test passed; a one-time cache
hit proved activation during warmup. Native 65s 040148 ON measured 328.495
FPS / 59.782 actual ticks/s versus 040516 OFF 324.849 / 59.767 (+1.12%);
p95 was 5.248/5.205ms and later particle occupancy differed. Both native
audits passed with PCM captured. This weak, variable result does not justify
device deployment; the experiment was removed. No device/SD writes, data
rechecks or profiling.

**Rilgar fence upper-bound gate, 2026-11-06 03:56 UTC:** A temporary,
local-only switch omitted class-838 fence callbacks after confirming nonempty
quads and a present texture. The focused routing test passed, but Rilgar05
035258 produced no activation marker in the 30s opening; the requested gate
stopped without running OFF. This does not establish whether fences draw in
other areas. The temporary switch was removed; no device/SD writes, game-data
rechecks or profiling.

**Workflow review, 2026-11-06 03:46 UTC:** Before issuing a native-pair
ticket, ask the existing reviewer to check first that its marker proves a
change to nonempty work the baseline actually performs; state the exact
predicate and test tag/count in the ticket. This reorders existing review,
not another run. The earlier Umbris 2→0 marker did not meet that criterion;
rejecting it would conditionally have avoided the 82.996s OFF render, though
the first ON was useful and the subsequent rebuild's recoverable portion is
unknown. ON-render-end to OFF-render-start was 2.130s for Rilgar and 2.252s
for Umbris (the ~0.5s figures measured supervisor dispatch), so no pair
tooling change is warranted. Next workflow review due **04:16 UTC**.

**Umbris compact particle depth screen, 2026-11-06 03:49 UTC:** An opt-in
depth-only compact list preserves ordered encoded sprite records and leaves
the color pass and simulation unchanged. Focused test passed. Native 65s
033539 ON measured 326.946 FPS / 59.783 actual ticks/s versus 033903 OFF
321.960 / 59.783 (+1.55%). Both passed existing audits with PCM captured;
native has no playback device. The once-only marker was only 2→0 sprites,
already skipped by the baseline, and late sprite occupancy differed
substantially between runs (ON normal/additive 208/705, OFF 148/396). Thus
neither actual saved active draw work nor a reliable matched gain is shown.
The follow-up 034409 ON versus 034659 OFF used a stricter marker and showed
an active group of 34→1 sprites during warmup; it measured 323.131 versus
327.631 FPS (−1.37%), both 59.783 actual ticks/s, with later occupancy closer
than the first pair. Both passed native audits. The experiment was removed;
no device build, SD write or data recheck.

**Audio feedback and Rilgar ribbon screen, 2026-11-06:** The user reports
that the recent audio sounded fine; audio remains required in every playable
configuration. A local diagnostic omitted Rilgar rider ribbon quads entirely:
same-candidate 031333 ON ran 282.70 FPS versus 031545 OFF 275.02 FPS, with
actual ticks 60.966/60.798 Hz and an active 90-quad batch. This 2.79% is an
upper bound, not a playable setting or a handheld result. The opt-in retail
sphere cull's focused tests passed, but 032527 ON measured 274.611 FPS versus
032816 OFF 273.209 FPS (+0.51%) with 60.995/60.861 actual ticks/s. Its
activation marker reported a 36-quad batch; both runs passed the native audit
with audio WAV. The small gain does not justify a device build, and the
experiment was removed. Its per-tick visibility cache also needed camera and
scene transition handling before any promotion. No SD writes or game-data
rechecks occurred.

**Workflow review, 2026-11-06 03:16 UTC:** Use the established approved
Podman/LAN invocation immediately in the initial ticket, avoiding the known
unprivileged socket failure; keep one fresh idle/SD2 guard. The prior failed
and successful cleanup attempt directories were 121s apart, but avoidable
delay was not isolated. Pre-fill decided candidate IDs, scene settings, host
and reusable-image path while another workload runs; preparation savings are
unmeasured. Existing SSH overhead was 2.235–2.349s, zero-copy image moves
~1.06–1.11ms, and native-pair boundary 2.082s, so no transport change or extra
check is justified. Next workflow review due **03:46 UTC**.

**Rilgar live-height current-build result, 2026-11-06 03:02 UTC:** Replaying
024409 with only `RERAC_HANDHELD_GRID_HEIGHT_UNIFORM=1`, 030221 measured
**30.057 FPS / 60.780 actual ticks/s**, p95/max 39.35/71.07ms; measured 5s
windows 29.4/29.6/30.2/30.0/30.6/30.4/30.0/30.2/30.2. Both the option and
changed-height mesh-reuse markers appeared; audio async was enabled, with no
Rodio/client stream error and zero PCM drops; peak cgroup 515,915,776B, clean
foreground/loop/memory teardown. The prior OFF 024409 averaged 29.611/60.777
with one audio stream error and early 28.4/29.2 windows. The ON's +0.446 FPS
is directional but aligns with the older +0.477 FPS pair; two early windows
remain below 30, so the goal is not met. Keep this useful option available and
consider bundling it as the level05 handheld default with the next meaningful
candidate; do not rebuild solely for the setting. Runtime image moved without
copy to `/mnt/sdcard/rerac/lab/runs/20261106T030221Z-device-game-2bea42e206ce/runtime.squashfs`.
No game-data recheck or new game/runtime deployment.

**Rilgar next experiment and SD2 cleanup, 2026-11-06 03:00 UTC:** 024409 did
not select `grid_height_uniform`; the deployed game/runtime support it.
Prior same-binary 050611 ON versus 050919 OFF was 30.593 vs 30.116 FPS with
both live-height markers, a directional ~0.52ms/frame difference. One current
Rilgar ON run with the 024409 settings is being requested; no build or repeat
OFF. Even the prior average gain would not by itself establish >30 FPS in the
current 28.4 FPS opening window. Guarded cleanup receipt
`work/handheld/20261106T025936Z-device-runs-cleanup/cleanup-receipt.json`
removed only the host-backed image-free 222921 and 024409 run directories.
Current image stays in 025010; shared data/saves and retained releases stay.

**Current-build slow-planet samples, 2026-11-06 02:50 UTC:** Existing game
d2a84926/runtime 8a0fcba4, audio+async and gentle recovery, 192p Minimal,
shrubs omitted, AA/shadows/water disabled. Rilgar05 024409 measured **29.611
FPS / 60.777 actual Game::counter ticks/s**, p95/max 40.29/77.27ms and 5s
windows 28.4/29.2/29.6/29.6/30.2/29.8/30.0/29.8/30.0. One Rodio stream
underrun/overrun made its host audio log audit fail; device exit and cleanup
passed, 0 PCM drops, peak cgroup 511,164,416B. Umbris07 025010, additive/fade
prewarm, measured **34.605 FPS / 59.701 actual ticks/s** across 90s; late
windows generally 31.0–32.0 with one 27.8, maximum frame 338.63ms, clean
host/device audit, 0 PCM drops, peak 482,668,544B. Both are starting-scene
samples, not whole-planet coverage; audio was enabled but speaker playback
was not newly assessed. Runtime image moved 222921→024409→025010 with zero
bytes copied and remains at the following SD2 path (55,398,400B):
`/mnt/sdcard/rerac/lab/runs/20261106T025010Z-device-game-862b257f235a/runtime.squashfs`.
Existing game and
runtime releases were reused; no dataset recheck. Rilgar is below 30 FPS and
the Umbris outlier remains below target; focus next on Rilgar's sustained gap.

**Fixed-tie legacy publication screen, 2026-11-06 02:35 UTC:** An opt-in
suppressed legacy LOD/light-buffer writes only while all meshes for that
state used the compact fixed bank. The targeted fixed-bank/nonfixed-fallback
test passed, and startup confirmed a changed legacy update was skipped.
Same-candidate moving Pokitaru 023124 ON measured 406.709 native FPS / 60.022
ticks/s versus 023355 OFF 406.283 / 59.999, a +0.105% difference in one pair.
Both passed their existing audits with audio enabled. This is too small to
justify a physical build; the experiment, test and forwarding were removed.
No device writes or game-data rechecks occurred.

**Workflow review, 2026-11-06 02:27 UTC:** The 020934/021210 native-pair
boundary was 2.068s; compile start through OFF completion was 222.996s,
of which compile and render children used 220.607s. No further pair-tooling
saving is established. Put the established +600 Pokitaru route and preset in
the original ticket, with the new switch, activation gate and focused-test
count, so the test runner can prepare while the required build compiles;
any time saved is unmeasured. The ~160s focused test compiled the feature
graph once, with no evidenced retry. No extra checks or data revalidation.

**Fixed-prop clip-depth screen, 2026-11-06 02:15 UTC:** A temporary
default-off shader reused clip-space W for view depth with a runtime projection
guard, only for fixed-baked props; arbitrary projections kept the old path.
Same-candidate moving Pokitaru native pair 020934 ON measured 405.607 FPS /
59.998 ticks/s versus 021210 OFF 415.685 / 60.018, ~2.4% slower ON. Both
passed their existing audits with audio enabled. Native results do not prove
Mali performance, but do not support a device build; the experiment and
forwarding were removed. No device writes or game-data rechecks. The marker
proved specialization, not that every visible vertex used the guarded path.

**Sky/main pass assessment, 2026-11-06 02:04 UTC:** Arm's
[framebuffer guidance](https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/mali-performance-2-how-to-correctly-handle-framebuffers)
motivated checking the separate sky/main cameras. Existing GLES framebuffer
reuse keeps identical draw attachments bound; neither the render-pass end nor
camera ordering requires a flush or resolve in ordinary MSAA-off gameplay.
Whether this particular driver nevertheless stores tiles is unknown. At
256×192, one uncompressed RGBA8+D32 store/reload is ~768KiB/frame; the
previous 160p comparison was neutral and full sky omission saved only ~0.057ms
per native frame. Consolidation therefore lacks evidence for the remaining
2–3ms gap and was not implemented. It would require preserving sky-before-world
ordering, GS alpha/depth and special-camera behavior.

**Prop interior-fan bound, 2026-11-06 01:58 UTC:** A setup-only, deliberately
generous upper bound for constant-color complete interior-vertex fan removal
counted 21,662 / 215,942 retained Pokitaru fixed-baked triangles (10.03%),
10,831 candidate vertices in 015426. It ignores planarity, seams, winding,
UVs and alpha; achievable savings would be smaller. This is below the 25%
stop threshold, so no simplifier or speed benchmark was pursued. The temporary
counter/forwarding were removed; no device write or data recheck occurred.
The bound does not cover welding or boundary-collapse algorithms.

**Workflow review, 2026-11-06 01:56 UTC:** Brief the ideas agent on the
relevant already-implemented optimizations, rejected experiments and source
locations before requesting a new lead; ask it to check the proposed mechanism
against those references. This prevents repeating suggestions such as the
existing `hidden_world.rs` dormant-mesh path without a broad audit. The time
spent on that particular rediscovery was not measured. The current geometry
upper-bound screen has an explicit 25% stop rule.

**Guarded three-lane NEON screen, 2026-11-06 01:38 UTC:** The test-only
prototype adds exact zero-product and ±ONE fast paths and measures complete
three-lane multiply/add with a cached-flag dispatch. A53 memfd run passed
100,000 randomized cases and edge/gap checks. Representative scalar vs guarded
ON times (ms, three rounds): dynamic 95.5–96.6 vs 104.4–105.2; zero multiplier
31.4–31.5 vs 35.5–35.6; +ONE 95.7–96.0 vs 80.0–80.4; axis-aligned
49.6–49.7 vs 104.4–104.7; shuffled mix 75.7–76.9 vs 74.8–75.9; all-zero
vector 28.8–29.0 vs 37.2–37.3. These scenarios are synthetic; they do not
establish game-frame costs. The guarded path still regresses several cases,
so it is not integrated. Prototype and receipts live only under
`work/simd-mul4-screen/`; no device or SD file was created.

**Composed NEON arithmetic, 2026-11-06 01:28 UTC:** Test-only exact PS2
four-lane add and multiply-add passed focused native tests and 100,000 raw
random/edge/gap cases on A53 from memfd. A53 scalar/NEON timings (ms) were
119.1–119.5/74.9–75.4 for ordinary dynamic inputs; 31.2–31.3/74.9–75.0 for
zero/identity inputs; 78.2–78.6/74.9–75.0 for large exponent gaps. Thus the
vector kernel materially regresses simple cases despite its ordinary-input
win; do not integrate without a cheap exact scalar fast path and representative
combined benchmarks. Receipt
`work/simd-mul4-screen/device-receipt-20261106T012818Z-composed-0a756ca6.json`.
Both memory-only device runs left SD cards untouched.

**Workflow review, 2026-11-06 01:26 UTC:** Include the proven handheld
container/toolchain PATH and writable `/tmp` output in A53 tool tickets; avoid
login shells that reset PATH. The failed pre-compiler invocation's retry cost
was not measured. Native-pair boundaries of 2.03–2.27s are ~39–50s shorter
than the earlier 40.8–52.2s gaps; frozen-candidate reuse also avoided the
Kalebo rebuild (duration not measured). No extra checks or device writes.

**Workflow review, 2026-11-06 00:55 UTC:** Disposable AArch64 binaries should
compile to container `/tmp` because the checkout is read-only in the handheld
toolchain; copy the small artifact to host work only after a successful build.
For a memory-only device tool, specify one fresh immediate idle/ownership guard
and execute, rather than invoking the three-snapshot status lane. The observed
status lane took 5.35s, so it does not explain the longer preparation interval;
the compile retry's cost is unmeasured. Record actual ON-to-OFF boundary time
from the first ordinary native_pair job before claiming workflow savings.

**Exact SIMD multiply, 2026-11-06 00:52 UTC:** A test-only PS2 raw-word
four-lane SSE2/NEON multiply passed 100,000 random inputs and edge cases on
native x86. Optimized x86 standalone rounds were 50.9–63.7ms scalar vs
27.4–35.6ms SIMD. The same focused differential and three-round benchmark
ran once on RG40XX H A53 from memfd (no SD writes): 100,000 random cases and
edges passed; scalar 228.9–229.1ms vs NEON 111.5–111.6ms. Receipt
`work/simd-mul4-screen/device-receipt-20261106T005206Z-83d2a945.json`.
These measure dynamic four-lane arithmetic, not game FPS. Opt-in integration
of exact products into collision/vector helpers and hero vscale was screened;
packing, constants, flag overhead and PGO can erase the kernel win.
Both focused SIMD-enabled tests passed. Same-candidate moving Pokitaru native
pair 005811 ON measured 405.51 FPS / 60.02Hz versus 010311 OFF 407.80 / 60.00;
no local gain. `native_pair.py` chained OFF 2.27s after ON, versus previous
40–52s boundaries. No-rebuild Kalebo 16 010924 ON measured 332.78 FPS /
59.996Hz versus 011017 OFF 330.42 / 59.992, only +0.71% in one pair. The
runtime opt-in and forwarding were removed; the SIMD kernel is preserved under
`work/simd-mul4-screen/` for future research. No game candidate or large
file was written to the device for either local pair.

**Native pair runner, 2026-11-06 00:32 UTC:**
`tools/handheld/native_pair.py` runs a gated ON/OFF comparison in one process
inside rerac-dev: it consumes the ON run path printed by the existing harness,
requires its existing audit and requested activation marker, then passes that
exact frozen candidate to OFF. Specify the experiment via `--switch`, a
nonempty `--marker`, `--gate any|early`, then `--` and ordinary native-render
arguments. Optional `--candidate` reuses an existing frozen native candidate
for both runs. The `early` gate also needs a known *continuous* 60-frame summary
prefix via `--frame-summary`; intermittent summaries cannot support that
timing estimate. The runner preserves unrelated environment, rejects managed
candidate/repeat options including abbreviations, and cleans its owned harness
group on interruption. Six focused harness tests passed; independent review
found no blocker. No additional dataset checks or device writes.

**Workflow review, 2026-11-06 00:21 UTC:** HAL ON-result-to-OFF-request gaps
were 52.2s and 40.8s despite instructions to chain; make each gated ON/OFF
pair one executable test-runner job, with the exact candidate/run paths and
acceptance rule passed into it, so the OFF starts automatically on success.
The 93s total boundary time is an upper bound on recoverable time. HAL
compiles took ~218s versus ~116–120s for recent game-only builds; this is a
known cost, not evidence of duplicated work. Prioritize experiments
accordingly; do not add extra checks or game-data revalidation.

**GLES texture/sampler cache screen, 2026-11-06 00:15 UTC:** Temporary
default-off per-render-pass cache retained texture-unit bindings, preserved
active-unit side effects, invalidated texture aliases on full binds and cached
final samplers. Both reuse markers appeared during warmup. Same-candidate
moving Pokitaru ON 000711 measured 406.161 native FPS / 59.998 ticks/s versus
OFF 001239 403.155 / 60.000; ~0.75% is too small to justify production GPU
tests or a device build. Captures were identical; p95/max were slightly worse
ON. Restored all three HAL sources and removed forwarding; vendor patch
unchanged. No device writes or data checks. No comprehensive GLES correctness
claim.

**GLES indexed-buffer cache screen, 2026-11-06 00:05 UTC:** Temporary
default-off HAL experiment avoided duplicate indexed UBO/SSBO binding commands
within each render pass, keyed on namespace, slot, buffer, offset and size.
Read-only review found no local-screen blocker; activation marker appeared
during warmup. Same-candidate moving Pokitaru ON 235737 measured 401.747
native FPS / 60.043 ticks/s versus OFF 000317 404.208 / 59.998: ~0.61%
slower, no local gain. Restored the pre-experiment HAL source and removed
forwarding; vendor patch unchanged. No device writes or data checks. No claim
of a production-ready cache or comprehensive GLES correctness test.

**Workflow review, 2026-11-05 23:51 UTC:** For a focused rc-engine test of a
`vertex-data-textures`-gated module, include `--vertex-data-textures` and the
expected test count in the original test ticket; zero selected is incomplete.
State the activation gate's exact interval and how to interpret untimed log
markers before dispatch, so the runner can chain or stop without an extra
handoff. The observed retry/handoff delays were not timed. Recent ~67s OFF
renders and the fixed-frame visual rejection show no further proven waste.

**Prop-distance visual gate, 2026-11-05 23:47 UTC:** Frozen candidate 233317
at matched Pokitaru dock-approach frame 1020 with cap80 234558 versus cap200
234655 loses most mid-distance shoreline buildings and leaves terrain visibly
floating. Nearby dock survives, but cap80 fails the user's not-too-ugly
constraint here, so no performance pair or device action. The earlier cap120
image was acceptable to the user, but its early hardware gain was unproven.
No code change or game-data check.

**Empty world camera-entry screen, 2026-11-05 23:40 UTC:** A temporary opt-in
removed explicitly empty compacted world meshes from per-camera lists after
selection, keeping visibility components and unknown/NoCpuCulling entries.
The focused reveal/fallback test passed with `--vertex-data-textures`. The
233317 ON marker showed one removed camera entry roughly 4.3s into the
measurement, based on intervening 60-frame summaries; this does not prove a
physical draw was issued. Same-candidate native Pokitaru pair ON 405.790 FPS /
59.999 ticks/s versus 233833 OFF 403.996 / 59.999 gave ~0.44%, too small to
justify pursuing first-reveal pipeline handling or a device build. Experiment,
test and forwarding removed. No device writes or game-data checks.

**Type-02 particle RGB screen, 2026-11-05 23:26 UTC:** A temporary opt-in held
equal RGB endpoints during a particle color tween while retaining exact PS2
alpha, positions, timers and RNG. Focused alpha/RGB/fallback test passed; local
same-candidate moving Pokitaru audio-WAV ON 232114 measured 403.417 FPS /
60.021 ticks/s versus OFF 232458 402.794 / 59.999. This ~0.15% difference is
not meaningful; the experiment, test and forwarding were removed. Captures
were broadly similar but not identical. No device writes or data checks.

**Workflow review, 2026-11-05 23:21 UTC:** Existing native HUD and sphere
comparison receipts show 66.9–67.1s per 45s render process and 68.5–68.7s
per frozen OFF request; ON compiles took 81.2s and 120.0s. The 43.6s and
35.8s result-to-next-request gaps are the only demonstrated avoidable delay:
ask the test runner to chain the OFF control immediately after the specified
ON acceptance gate and include existing phase timings in its summary. The
79.4s combined gap is an upper bound on savings, not a measured gain. No
additional tests, data checks or device writes are warranted for this change.

**Moby sphere-cache screen, 2026-11-05 23:18 UTC:** A temporary opt-in
cached the pure PS2 bounding-sphere transform by exact resolved sphere, scale,
final rows and position while retaining every matrix/grid side effect. The
focused differential test passed; read-only review found no correctness blocker
for the local screen. Same-candidate moving Pokitaru pair 231211 ON measured
399.049 native FPS / 59.997 ticks/s versus 231556 OFF 402.637 / 59.999.
This ~0.89% slowdown provides no local performance evidence, so the cache,
test and forwarding were removed. No device build, writes or data checks.

**Main HUD composite screen, 2026-11-05 23:07 UTC:** A temporary native-only
experiment detached the main HUD material when its primitive list was empty,
while preserving the node, children and strong asset handle. Global pipeline
readiness was a provisional local screen, insufficient for device use. The
marker appeared at game tick 67, before measurement. Same-candidate moving
Pokitaru audio-WAV pair 230202 ON measured 409.347 native FPS / 59.999 ticks/s
versus 230516 OFF 405.828 / 59.998; final captures were identical. This single
~0.87% difference is too small to warrant the exact UI-pipeline readiness work
and device build, so the experiment and native forwarding were removed. No
device writes or game-data checks. Native WAV ring drops are not evidence of
physical audio quality.

**Parallel-main local screen, 2026-11-05 22:38 UTC:** Runtime-only opt-in
`parallel_main` forwards `RC_MAIN_SINGLE_THREAD=0`; default remains the frozen
serial-main profile, and GL schedules are unchanged. Native override
`RERAC_NATIVE_MAIN_SCHEDULE=serial|parallel` supports same-game comparisons.
Three focused forwarding filters passed. Same-binary 4-thread moving Pokitaru
native pair 224520 parallel 363.045 FPS vs 224721 serial 390.796 FPS favored
serial by ~7.65% (native only); captures were coherent. Experiment and
forwarding were removed; client restored from runtime 220053. No game rebuild,
device action or data check for this screen.

**Main-thread affinity screen, 2026-11-05 22:20 UTC:** A runtime-only opt-in
`pin_main_cpu` / `RERAC_HANDHELD_PIN_MAIN_CPU=1` waits for the existing
performance-policy startup log, then pins only the game main thread to the
second-highest currently allowed CPU and records original/effective masks
before measurement. `waitid(WNOWAIT)` keeps a finished child unreaped during
activation to prevent PID reuse; on failure the runtime attempts restoration.
Existing workers remain unpinned, though later children can inherit the mask.
No claim of core reservation or performance benefit. Four focused tests,
runtime packaging and independent read-only review are assigned; no game
rebuild or device action yet. The boundary fix drains existing log output
before/after applying and rejects an observed measurement start; focused test
222322 and runtime package 222333 passed, with no practical review blocker.
Guarded cleanup `work/handheld/20261105T2224-affinity-retention/cleanup-receipt.json`
removed only oldest runtime de7edab7. Runtime-only delta deployed a6b45695
(14,482 B transferred / 383,617 B reconstructed); game unchanged. Pokitaru ON
222653 passed at 36.702 FPS / 60.585 measured ticks/s, first bin 26.4 FPS;
OFF 222921 measured 37.097 / 60.466, first bin 27.6, but failed its log audit
on a Rodio underrun/overrun. Neither had >250ms pauses or PCM drops. This pair
does not support main-thread pinning, and the experiment/forwarding were
removed; client and launcher were restored from runtime 220053 (8a0fcba4).
Image moved with zero bytes copied to 222921. Guarded cleanup receipt
`work/handheld/20261105T2230-affinity-retention/cleanup-receipt.json` records
removal of a6b45695 and the four named host-backed image-free runs. Retain
runtimes 8a0fcba4/2039a496, games d2a84926/bd2ffbee/50905a2b and image 222921.
No new game build or dataset check.

**Pokitaru translucent prewarm screen, 2026-11-05 21:52 UTC:** Local-only
`RC_MOBY_TRANSLUCENT_PREWARM=1` under the existing moby/fade prewarm flags
derives up to two AREF96 translucent actor passes from already-built static
parts and cached alpha ranges. Existing zero-area proxies and exact main-view
readiness checks are reused; the latter now also checks display blend mode.
No data scan or gameplay/RNG mutation. Native forwarding is
`RERAC_NATIVE_MOBY_TRANSLUCENT_PREWARM=1`. Three focused filters, a local
Pokitaru smoke 215345 passed: both AREF96 variants and existing AREF8/additive
proxies reached exact main-view ready, with no timeout; three focused filters
passed. Typed physical forwarding and marker gate were added; three focused
handheld harness filters and runtime 220053 passed; fresh-profile ARM build
220110 passed; it adds startup/group-creation `MatCache::spawn` profile
mismatch (272,057 discarded counts) and smaller prewarm-path warnings, with no
new steady per-frame mismatch. The host helper was tightened to reject
translucent prewarm for levels other than Pokitaru; one focused filter followed
by runtime/game deltas and a conditional same-binary Pokitaru pair was run.
Runtime 220827 deployed 8a0fcba4 (7,615 B transferred / 380,810 B rebuilt),
game 220849 deployed d2a84926 (13,021,206 B / 84,547,020 B). ON 221004
prepared both AREF96 variants and measured 37.170 FPS / 60.462 measured Hz,
first 5s 28.0 FPS, maximum 73.50ms and no >250ms intervals. Same-binary OFF
221233 measured 35.908 / 60.462, first 5s 26.2 FPS, one 971.8ms pause. Both
had audio, zero PCM drops and clean teardown. The pause improvement is one
directional pair, not proof of cause; the opening remains below 30 FPS. Image
moved without copying to 221233. Retain games d2a84926/bd2ffbee/50905a2b and
runtimes 8a0fcba4/2039a496/de7edab7, shared data and user content.
Guarded cleanup receipt
`work/handheld/20261105T2201-translucent-retention/cleanup-receipt.json`
removed only oldest game 969ab9aa and runtime bcbd0d9a; retain games
bd2ffbee/50905a2b, runtimes 2039a496/de7edab7, image 214207 and user data.
The remaining physical pause has not been attributed to these variants.

**Tie index hold experiment, 2026-11-05 21:12 UTC:** Local-only opt-in
`RC_WORLD_TIE_INDEX_HOLD=1` keeps departed groups for up to four frames for
tie-only sources, admits new groups immediately, keeps original index order
and lets the existing live-LOD shader reject retained hidden/wrong-LOD ties.
It never applies to terrain, shrubs or mixed sources. Hidden mesh / tie-bank
replacement resets history; pending removals flush even on unchanged inputs.
Native forwarding `RERAC_NATIVE_WORLD_TIE_INDEX_HOLD=1`; focused test passed,
and native ON 211250 passed at 423.811 FPS. Its first 57 index samples and all
27 tie histograms matched prior OFF 205642. Later index differences could be
route timing; the activation gate was inconclusive, so no OFF or handheld run
was made. The experiment and forwarding were removed; frozen artifacts retain
the evidence. Ordinary evaluated-decision counts do not prove upload churn.

**Small-prop distance screen, 2026-11-05 20:51 UTC:** Local-only opt-in
`RC_TIE_SMALL_PROP_CAP=1` applies a setup-time approximate angular-size cap
to finite positive-radius props: near-extent distance is `clamp(65.5*radius,
100, 200)`, only when below 200, using the existing outward-radius margin.
Large props keep their existing distance; gameplay/collision remain unchanged.
Native forwarding is `RERAC_NATIVE_TIE_SMALL_PROP_CAP=1`. Small collision-bearing
rails/signs may still disappear. Focused boundary test passed; native ON 205247
changed 509 setup distances and early selected indices 164,388 vs OFF 205642
182,784, but ON 429.210 vs OFF 430.000 FPS showed no gain in one pair. Final
captures did not show the dock. The experiment and its forwarding were removed
without an ARM build/device write; frozen host artifacts retain the evidence.

**Attachment palette experiment, 2026-11-05 20:40 UTC:** The equipped-item
renderer rebuilds its whole palette even when most equipment is hidden. An
opt-in `RC_SPARSE_ATTACH_PALETTE=1` now enables the existing sparse texture
upload implementation for that palette only, at startup; native forwarding is
`RERAC_NATIVE_SPARSE_ATTACH_PALETTE=1`. No gameplay/pose changes. A local
same-binary Pokitaru ON/OFF screen passed: 204241 ON 433.729 native FPS vs
204610 OFF 428.706, both 59.999 ticks/s and coherent captures. The ON marker
confirmed a 30,528-byte palette. This single +1.17% native pair does not
establish a handheld gain, and the palette is smaller than the earlier dynamic
actor palette. As Kalebo's first 5s window is 29.6 FPS, a controlled physical ON/OFF
screen is now being prepared rather than assuming the small local signal is
irrelevant. Typed handheld forwarding and activation audit were added; three
focused harness filters passed and runtime 212052 passed. Fresh-profile ARM
build 212118 passed, with one new startup-only `moby_attach::build` profile
mismatch (7,614 discarded counts) and no new hot mismatch. A same-binary
30s Kalebo 16 ON/OFF audio-on comparison and game/runtime deltas were requested.
Runtime 212803 deployed 2039a496 (7,573 B transferred / 380,492 B reconstructed);
game 212833 deployed bd2ffbee (11,191,719 B / 84,563,916 B). ON is being
prepared with image initially in 203448. Preserve game backups 50905a2b and
969ab9aa and runtime backups de7edab7 and bcbd0d9a. Kalebo 16 same-game
audio-on pair passed: ON 213212 30.490 FPS / 60.014 measured ticks/s,
first 5s 30.4 FPS, versus OFF 213435 30.211 FPS / 59.955 measured ticks/s,
first 5s 29.6 FPS; no >250ms frames or PCM drops, clean teardown and zero-copy
image reuse. This ~0.9% average difference is directional; the OFF's later
log counter is outside the exact measurement window. The reusable image is
in 213435. Same-binary moving Pokitaru pair passed: ON 213944 34.391 FPS /
60.939 measured Hz, early bins 27.8/26.2/25.0 FPS, 263/1043ms pauses; OFF
214207 36.262 / 60.525, bins 27.0/25.6/32.6, one 977ms pause. Different
route timing and a single pair limit attribution; the small Kalebo benefit is
not a general win. Both had zero PCM drops and clean teardown. Runtime image
moved without copying to 214207. Keep sparse attachments opt-in.
Guarded cleanup `work/handheld/20261105T2145-sparse-retention/cleanup-receipt.json`
removed 12 completed host-backed device runs, preserving 214207 and its image,
all three game/runtime releases, shared dataset and user content.
Exact cleanup receipt
`work/handheld/20261105T212118Z-game-retention-e136/cleanup-receipt.json`
removed only oldest game e136f923; retain games 50905a2b/969ab9aa, runtimes
de7edab7/bcbd0d9a and image in 203448. The host lacks audio output, so native
ring drops do not establish physical speaker quality.

**User feedback, 2026-11-05 19:05 UTC:** The user listened to the Pokitaru
gentle-recovery fade-prewarm ON run 190341 and said it sounded fine. This is
subjective feedback for that run, not evidence for every scene. They accept the
shown shorter prop distance, including missing distant foliage and connecting
structures, if it helps FPS. The single cap120 sample did not establish a
reliable early-scene gain, so that setting is not yet a demonstrated win.

**PGO retraining started, 2026-11-05 19:20 UTC:** Instrumented ARM build
`20261105T192008Z-build-c3f94ef11225` passed from the current frozen
source. The test runner owns source/Cargo/device for a three-scene training
ticket (Pokitaru, Kalebo, Umbris), with old profile preserved, owned tmpfs
profile capture and zero-copy runtime image reuse. Guarded cleanup receipt
`work/handheld/20261105T192008Z-pgo-generation-retention/cleanup-receipt.json`
records removal of only oldest game backup 2e09cac7, leaving 969ab9aa and
e136f923. Trainer deployed by delta 193339 as game release 3b6579d7, sending
63,218,017 B and reconstructing 215,056,807 B on SD2; staging was cleaned.
The reusable image remains in run 191451 until the next run.
Training is diagnostic and its frame rate is not an acceptance result.
First training launch 193608 stopped at ABI before app launch because an
instrumented version check tried to write its default profile. Instrumented
ABI 193645 passed with `LLVM_PROFILE_FILE=/dev/null`; Kalebo 16 training
193704 then failed before creating a profile (client -9, app 137). Its peak
cgroup was 544,694,272 / 629,145,600 B with failcnt 0, which does not establish
the reason for the kill. Foreground, loop and cgroup teardown passed; the image
moved from 191451 without copying. Exact owned scratch
`/run/rerac-pgo-20261105T193704Z-device-game-c4f0995d674f` remains. Remaining
training is stopped pending review of existing failure evidence; no retry.
The saved lifecycle receipts show the runtime loop, frontend and cgroup were
released, but the reuse helper required `game_image_clean` even for this
uncompressed trainer, which never had a game-image lease. A narrowly scoped
request-based uncompressed case and focused custody regression were added to
the host-side helper. Focused test 194715 passed and a read-only review found
no blocker; loop/inode, memory and foreground checks remain. A single Umbris
07 training attempt was requested because prior Umbris training used less peak
memory than Kalebo; first inspect the exact failed-run scratch under an idle
guard and remove only if empty, then require the normal image selector to
accept run 193704. It contained a zero-byte `game.profraw`; exact guarded
cleanup 195330 removed that file and directory. Umbris 07 training run 195414
completed 45s and wrote a ready 43,288,088-byte profile; it failed its playable
log audit on one Rodio underrun. App/foreground/loop/memory cleanup passed,
peak cgroup 575,483,904 B, image moved from 193704 with zero bytes copied.
The profile is diagnostic, like prior training samples with the same audit
failure. It was retrieved once (9,084,272 B gzip), parsed successfully with
LLVM 23, and remains at `work/handheld/20261105T195414Z-device-game-ae428ce2df48/device/game.profraw`;
exact guarded cleanup receipt `.../device/pgo-cleanup-receipt.json` records
removal of the tmpfs copy. A single Pokitaru 11 training sample is being
prepared on the same trainer and runtime; no new deployment or image copy.
Pokitaru training run 201113 also exited 0, produced a ready 43,285,928-byte
profile and failed only on one Rodio underrun; foreground/loop/memory cleanup
passed and image reused zero-copy. Profile retrieval (8,611,472 B gzip), LLVM23
parse and exact scratch cleanup succeeded. Fresh Pokitaru and Umbris plus the
older individual Kalebo raw profile were merged with LLVM23 and failure-mode
any as `work/handheld/20261105T201720Z-pgo-merge-three-scene/combined.profdata`.
Normal PGO-use ARM build 201828 passed with zero profile mismatch warnings,
including neither previously unmatched actor function. Game-only delta deploy
and same-settings Pokitaru 191451 comparison, followed on clean completion by
an audio-on Kalebo 16 benchmark, were requested. Deploy 203059 published game
50905a2b (19,151,607 B transferred; 84,562,508 B reconstructed); no runtime
deployment. Pokitaru 203221 passed at 36.272 FPS / 60.549 actual Hz, first
measurement-relative 5s bin 27.4 FPS and one 989ms pause; PCM drops 0,
underruns 22→25, peak cgroup 478,830,592 B. Prior same-settings 191451 was
36.036 / 60.541, first bin about 27 FPS and one 967ms pause: no material gain
established. Kalebo 16 run 203448 passed at 30.063 / 60.059, bins
29.6/30.4/30.0 FPS, no >250ms pause, underruns constant at 15, PCM drops 0,
peak 510,881,792 B; earlier same-settings 152020 was 30.148 / 59.962.
Both used audio and cleaned up. Runtime image moved with zero copies and is
now in 203448. Retain games 50905a2b/969ab9aa/e136f923 and runtimes
de7edab7/bcbd0d9a. Slow windows and stalls remain unsolved.
The disposable trainer release 3b6579d7 was removed
during the build; its direct cleanup receipt was lost to a host filename
collision, so exact-path existence receipt
`work/handheld/20261105T201828Z-pgo-trainer-retention/release-existence-receipt.json`
confirmed absence. Preserve games 969ab9aa/e136f923, runtimes
de7edab7/bcbd0d9a and the image in 201113.

**Pokitaru prewarm build, 2026-11-05 18:55 UTC:** Native moving-route smoke
`20261105T185138Z-vertex-data-render-30adb4105c87` passed at 432.676 FPS /
59.998 actual ticks/s; all four queued fade variants reached exact main-view
pipeline readiness, as did the additive proxy. This is startup coverage, not
evidence of handheld performance. ARM PGO ThinLTO build
`20261105T185525Z-build-0eab0ea7cbfa` passed with the existing profile.
Relative to 174047 two newly positive profile mismatches discard 43,593,513
counts for `update_moby_occlusion` and 3,901,646 for `moby_proc_prepared`;
both are hot actor paths, so compare absolute FPS to the prior build cautiously.
Guarded SD2 cleanup `work/handheld/20261105T185525Z-early-low-retention/cleanup-receipt.json`
removed only game backup 2e4e9145, preserving active game e136f923, backup
2e09cac7, runtimes de7edab7/bcbd0d9a and the reusable image in run 181705.
Game delta 190228 deployed release 969ab9aaab19 (11,519,238 B transferred;
81,670,843 B reconstructed on SD2). ON run 190341 passed with all four fade
proxies and the additive proxy reaching exact main-view readiness: 35.533 FPS,
60.510 actual ticks/s, one 974.281 ms pause, 21→22 audio underruns, zero PCM
drops and max adapter rate 1.100. Peak cgroup was 467,595,264 B; cleanup
passed and the image moved with zero copied bytes. The user heard it and said
it sounded fine. Same-binary OFF run 190722 passed at 34.038 FPS / 58.834
ticks/s, with three >250ms pauses (max 979.922 ms), 9→13 underruns, zero PCM
drops, max adapter 1.100, and peak cgroup 495,517,696 B. Both cleanly tore
down and moved the runtime image without copying; it is now in 190722. This
one pair suggests fewer stalls with prewarm, but does not establish cause or
solve slow sections. Both candidates share the hot-path PGO mismatches above.
Native terrain LOD1 screen 191253 reused frozen candidate 185138, reached the
activation marker with zero LOD0 fallbacks, and showed the dock, shoreline and
walkable surfaces without obvious seams against older reference 180756. Their
binaries differ, so image differences are not an isolated LOD comparison. A
single same-game handheld LOD1 screen 191451 passed at 36.036 FPS / 60.541
actual ticks/s vs LOD0 190341's 35.533 / 60.510. Measurement-relative first
stall-free 5s bins were 27.3 vs 24.7 FPS; the second bins included a ~0.97s
pause. The single comparison is directional and still below target. LOD1 had
zero fallback fragments, no obvious missing geometry in its capture, zero
PCM drops, 20→21 audio underruns and 492,187,648 B peak cgroup. Cleanup passed
and the reusable image moved without copying into run 191451. Retained game
releases are 969ab9aa/e136f923/2e09cac7 and runtimes de7edab7/bcbd0d9a.

**Pokitaru fade-pipeline prewarm in progress, 2026-11-05 18:47 UTC:** The
existing `RC_MOBY_PREWARM=1` + `RC_MOBY_FADE_PREWARM=1` previously built
AREF8 fade proxies only for Umbris class 13. The startup-only proxy system now
also derives unique candidate fade passes from Pokitaru's already-built
static class parts, using cached alpha ranges or a conservative fallback;
no game-data scan or gameplay mutation. Sorted class keys preserve order and
the existing per-proxy exact main-view readiness checks remain. Astra reviewed
the design: at most four unordered AREF8 variants; ordered effects, AREF96,
metal, other views and classes not in built static parts are not covered.
Four focused tests passed. This is a stall hypothesis, not a known cause or
an established FPS fix.

**Missing actor low-LOD fallback, 2026-11-05 18:30 UTC:** Source review found
that quality-scaled static actor selection could scale the `0xff` no-low-LOD
sentinel into range and choose an empty low group. `moby_lod.rs` now keeps
0xff as never-low; `moby_render.rs` also falls back to high if the selected
class has no renderable low parts. That fallback occurs before group,
visibility, tint and palette selection, and class swaps use their current
class key. Three focused non-data-dependent LOD/fade tests passed; Astra
reviewed the class-swap path. There is no dedicated integration test for
empty-low class swap/hide/reveal. This correctness change is local only and
may increase rendering work or invalidate hot-function PGO counts; it is not
yet included in the deployed e136f923 game. Do not count it as an FPS gain.

**Earlier actor LOD local screen, 2026-11-05 18:43 UTC:** Default-off
`RC_MOBY_EARLY_LOW=1` selects a nonhero static actor's low geometry beyond
32 units only when LOD is enabled, the 0xff sentinel is absent, the depth and
radius are valid, and built low parts have strictly fewer nonzero triangles.
Eligibility is prepared for current/swap-target classes; one corrected pick
drives render group, tint and palette. Tests cover guards, missing-low fallback
and rigid-palette restoration passed. Same-candidate Pokitaru frame1020 ON
`20261105T183900Z-vertex-data-render-e52ee02cc994` and OFF
`20261105T184201Z-vertex-data-render-ba9aaf55bfc9` produced identical frames
and the same latest counts (10 high / 12 low); ON's enable marker appeared
but the selection marker did not. The experiment did not activate in this
route segment and was removed without an ARM build; the correctness fallback
above remains. No FPS gain is claimed.

**Pokitaru short-prop-cap screen, 2026-11-05 18:10 UTC:** Existing saved
gentle-ON 175144 had ~27–28 FPS in its first two five-second bins with no
>250ms pause. Slow views logged ~183–193k selected world indices and ~45
visible mobys; the later ~40 FPS view had ~14.6k indices and ~6 mobys. This
is correlation, not a measured subsystem attribution. Native frozen-game
cap120/200 ship-view frame180 captures 180256/180325 were pixel-identical.
Scripted gameplay-follow frame1020 cap120 180659 versus cap200 180756 showed
nearby dock intact but removed distant foliage and connecting structures;
latest tie counts were 117 vs253 visible. User visual preference was asked
as optional; no reply yet. Temporary `tie_cap_120` runtime forwarding requires
explicit opt-in, conflicts with cap200 and excludes the unreviewed setting
from target acceptance. Five focused Python checks passed and runtime
candidate `20261105T181319Z-build-bridge-runtime-4b473af2c84a/candidate`
passed. Guarded cleanup
`work/handheld/20261105T1814-tie-cap-retention/cleanup-receipt-retry.json`
removed only oldest runtime 21daf2fa; its first timeout-wrapped attempt
stopped without deleting anything. Preserve games e136f923/2e09cac7/2e4e9145,
runtimes de7edab7/bcbd0d9a and image in 175507. Runtime-only delta 181641
deployed b9e63eb6 (7,583 B transferred / 380,530 B reconstructed). Audio-on
cap120 Pokitaru diagnostic `20261105T181705Z-device-game-9c88629e7011`
passed at **33.884 FPS / 58.858 actual ticks/s**, p95/max 49.694/1010.174ms,
with three ~941–1010ms stalls, zero dropped PCM, 14→21 underruns and no client
errors. A no-long-stall first five-second bin contained 127 frames (~25.4 FPS),
versus 139 (~27.8 FPS) for the prior cap200 gentle run; different trajectories
and one sample mean the average +1.30 FPS does not establish a reliable gain.
The shorter cap selected at most 128,484 world indices in its saved samples,
versus ~193k in the prior slow segment. User visual preference remains
pending. Temporary forwarding was removed and the client restored to the
retained de7edab7 source; cleanup of b9e63eb6 and completed run 175507 is
complete: `work/handheld/20261105T181705Z-cap120-retention/cleanup-receipt.json`
removed b9e63eb6 and run 175507. Preserve the image now in 181705, games
e136f923/2e09cac7/2e4e9145 and runtimes de7edab7/bcbd0d9a.

**Gradual recovery under development, 2026-11-05 17:21 UTC:** A separate
default-off `RC_RECOVER_GENTLE=1` paces repayment at at most ~10% extra
simulation ticks while keeping the existing three-step cap, 60-tick debt
bound and gameplay/scene/level/pause resets. Focused clock tests passed. A
conditional post-mix stereo linear resampler now ramps to at most 1.10x when
recent tick repayment and buffer pressure coincide, sharing state across the
sync/async audio paths; normal audio bypasses it. It can raise pitch by up to
~1.65 semitones and needs meaningful audio, scene/level-transition and device
evaluation. Focused clock, stereo resampler, sync/async scene, drop counting
and output-capture tests passed; the updated gameplay option requires audio,
rejects the aggressive policy, and is excluded from target acceptance.
Native run `20261105T173347Z-vertex-data-render-b5dd09421c61` passed at
410.328 FPS / 59.999 actual ticks/s with a 210ms maximum; no long stall, so
it is a smoke rather than a recovery result. The host has no audio device.
A focused synthetic 20s consumer test at 30 FPS / 66 ticks per second passed
with no ring drops or underruns and confirmed the adapter reached 1.10x;
this idealized test does not establish physical speaker quality. Runtime
candidate `20261105T173947Z-build-bridge-runtime-cde7860a9c1f/candidate`
passed. ARM PGO build `20261105T174047Z-build-350e65015049` passed. Relative
to 165053 it has three newly positive profile-mismatch entries totalling
145,692 discarded counts, including a gameplay tick closure (61,382); compare
ON/OFF using this same binary.
Guarded cleanup `work/handheld/20261105T174047Z-gentle-retention/cleanup-receipt.json`
removed old backups ba6fece3 and 1ab1c249, leaving game 2e09cac7/2e4e9145,
runtime bcbd0d9a/21daf2fa and the image in 170534. ABI 174858 passed.
Runtime delta 174911 deployed
`de7edab733376fcbf7afc0f3a61faf8d6710af94444c493cdc1581e5c6695ac1`
(7,547 B transfer / 380,331 B reconstruction), and game delta 174932 deployed
`e136f923574ed84b3cc737ab583c7fe8cf582c80968d0ea81cebd69f4b9fa2fd`
(12,563,219 B transfer / 81,665,851 B reconstruction). Retain games
e136f923/2e09cac7/2e4e9145 and runtimes de7edab7/bcbd0d9a/21daf2fa.
The conditional audio-on Pokitaru moving-route gentle ON/OFF pair is active;
ON `20261105T175144Z-device-game-eb10adbdf52b` passed at **32.588 FPS /
58.978 actual ticks/s**, p95/max 41.846/996.922ms, with three ~954–997ms
pauses and windows down to 21.9 FPS. Audio underruns rose 14→17, but dropped
PCM stayed at zero; 1,342,268 output frames were processed through the recovery
adapter with maximum rate 1.100. This is ~28 seconds of adapted output, not
proof that all of it was at maximum rate or that it sounds acceptable. No
client/server audit errors; teardown passed and image moved from 170534 with
zero copied bytes. OFF `20261105T175507Z-device-game-a0344e4365a7` passed at
**33.740 FPS / 56.129 actual ticks/s**, p95/max 41.009/994.561ms, with three
~974–995ms pauses and windows down to 21.1 FPS. Its audio dropped zero PCM,
adapted zero frames, and underruns rose 22→31; no client/server errors.
Teardown passed and the image moved from ON to OFF with zero copied bytes.
ON advanced 128 more ticks (~2.85Hz) while averaging ~1.15 fewer FPS. This is
one scripted pair, not whole-level proof; the adapted sound still needs human
listening and the FPS/pauses remain unsolved. Guarded cleanup
`work/handheld/20261105T1800-gentle-cleanup/cleanup-receipt.json` removed
completed runs 170534/175144; image in 175507 and retained releases remain.

**Experimental frame-debt recovery in progress, 2026-11-05 16:35 UTC:**
`RC_RECOVER_FRAME_DEBT=1` in `frame_pace.rs` retains up to 60 delayed ticks
while ordinary gameplay remains eligible, advances at most three fixed steps
per rendered frame, and clears debt on scene/menu/fade eligibility edges,
level-generation changes, and >2s gaps. It enables the existing three-tick
gameplay budget; deterministic captures retain their original policy. The
default-off path keeps the old accumulator behavior. Bevy's installed
`FixedTimesteps(n)` advances Real, Virtual and fixed clocks together; the
port's own `Pace.acc` clamp, not just Bevy's virtual-time cap, had discarded
most long-stall debt. Focused accumulator, transition and tick-budget tests
passed in rerac-dev. This is a time-recovery experiment, not a stall
or FPS fix: fast catch-up repeats sampled input/last-rendered visibility,
can change RNG/render interleaving and can discard queued PCM above the
250ms audio ring cap. Recovery is also disabled while virtual time is paused
or not at 1x. Audio now reports the number of PCM frames discarded at its
existing ring cap; a focused overflow test passed. Native run
`20261105T164348Z-vertex-data-render-b47a77b2f4d3` passed 45s at 438.820
native FPS / 59.9997 actual Hz, with a 201.975ms maximum; both recovery and
three-tick selection markers appeared. It had no one-second stall and does
not establish recovery effectiveness. WAV was non-silent, but the host had
no audio device and consequently its ring overflow counts cannot establish
handheld sound quality. Typed device forwarding and a classification that
keeps recovery `target_met=false` pending play/audio review passed four
focused Python filters; runtime candidate
`20261105T165004Z-build-bridge-runtime-e90879028c71/candidate` passed.
ARM PGO ThinLTO game build `20261105T165053Z-build-fa2099e75386` passed.
Against 140315 it added six positive mismatch warnings totalling 282,929
discarded counts, including items_update 179,811, audio run 56,151,
advance_ticks 39,472 and frame_pace steps 7,432; the opt-in recovery path
has no training counts. Performance needs device measurement.
Guarded cleanup `work/handheld/20261105T1650-frame-debt-retention/cleanup-receipt.json`
removed old game backup 6e0706ee and completed run 152020, preserving games
2e4e9145/ba6fece3, runtimes 21daf2fa/1ab1c249 and the image in 160512.
Scene/menu transitions inside a three-step batch and audio quality remain
open. ABI 165902 passed. Runtime delta 170013 deployed release
`bcbd0d9ad03563a6df637a0b0dd613be62257e2105c3676639addee612ea1df0`
(7,496 B transferred / 380,037 B reconstructed) and game delta 170034
deployed release `2e09cac7df72d5f4913db0e6183c48fae145b84d9af2fa4cefc108ff1858e444`
(11,694,703 B transferred / 81,650,747 B reconstructed). Retain games
2e09cac7/2e4e9145/ba6fece3 and runtimes bcbd0d9a/21daf2fa/1ab1c249.
A conditional two-run audio-on Pokitaru moving-route ON/OFF comparison is
active. ON `20261105T170158Z-device-game-e504d3a356e7` measured **34.279 FPS /
58.939 actual ticks/s**, but individual windows fell to 21.3 FPS and three
~953–962ms pauses remained. Ring dropped PCM increased from 39,938 to 114,368
frames across logged checkpoints (48kHz; ~2.38s total), underruns 14→17;
this is not an accepted playable result. Recovery and 3-tick markers appeared,
cleanup passed and runtime image moved from 160512 with zero copied bytes.
OFF `20261105T170534Z-device-game-b47952735719` measured **33.807 FPS /
56.308 actual Hz**, p95/max 39.720/959.005ms, with three similar long pauses;
its ring dropped zero PCM frames and underruns rose 17→22. OFF failed its log
audit after performance completion due to a Rodio buffer underrun/overrun,
but app/controller, loop, memory and foreground teardown passed. It reused
the image from ON with zero copied bytes, now in 170534. ON advanced 118 more
ticks (~2.63Hz) but discarded ~2.38s of audio; neither establishes the full
target or acceptable sound. Guarded cleanup
`work/handheld/20261105T1710-debt-cleanup/cleanup-receipt.json` removed
completed runs 160512/170158; image in 170534 and retained releases remain.

**Hero clone removal in progress, 2026-11-05 16:14 UTC:** The on-foot
HeroGlow callback registration and four alternate-body synchronous world
calls now borrow the existing hero instead of cloning it. The callbacks see
the same state at the same point; Astra reviewed the body paths, including
snapshot, disguise glow, antenna point and queued attacks. Prior CPU samples
suggest only a small possible saving; alternate-body calls were not shown to
be active in the Pokitaru/Kalebo samples. Seven focused existing hero/item,
glow, Clank scene, stance and registry tests passed in rerac-dev; no existing
test directly exercises queued body sphere/punch hits. No new game build or
device deployment has occurred. Preserve the separate Clank clone in
`clank.rs`: it intentionally holds a snapshot across later hero mutations.

**Sharp HUD comparison, 2026-11-05 16:05 UTC:** Existing game setting
`RC_GFX_HUD=sharp` uses one texture load instead of four for each HUD
composite sample, preserving HUD and menu logic while changing filtering.
Typed `sharp_hud` forwarding, activation audit and three focused harness
filters passed; Astra found no blocker. Runtime-only candidate
`20261105T155910Z-build-bridge-runtime-f36c06e788bd/candidate` deployed as
release `c7c15ba5b5705150bfb8b45624b34d44e139c64204b0e418e65be5dfb66ba28e`
from 21daf2fa (7,501 B transfer, 380,003 B reconstructed). One audio-on
Pokitaru dock comparison `20261105T160017Z-device-game-fa894fb44a2b` passed
using unchanged game 2e4e9145: **32.438 FPS / 56.077 actual ticks/s**, p95/max
40.060/974.564ms, with two ~0.95–0.97s pauses and several sub-30 windows.
The older original-filter run 142910 measured 31.618 / 55.349; a single
pair cannot establish a gain. Sharp setting appeared in environment and
graphics startup log; audio underruns rose 18→20, with no client errors.
Lifecycle cleanup passed and the image moved from 155249 with zero copied
bytes. The capture has no visible HUD, so thin-text and menu legibility
remain unreviewed. Kalebo 16 sharp-HUD comparison
`20261105T160512Z-device-game-6a3ec963a213` passed at **30.204 FPS / 60.009
actual ticks/s** versus 152020's 30.148 / 59.962; max 57.889ms, no >250ms
frames, audio underruns constant at 17 and no client errors. Its coherent
capture also lacks visible HUD text. The negligible difference gives no
compelling device speedup; temporary sharp-HUD forwarding was removed and
client restored to runtime 21daf2fa. Image moved from 160017 to 160512 with
zero bytes copied. Guarded cleanup
`work/handheld/20261105T1609-sharp-hud-retention/cleanup-receipt.json`
removed sharp runtime c7c15ba5 and old runs 155249/160017; the image in
160512 and the other releases remain.

**Fixed-prop omission diagnostic, 2026-11-05 15:56 UTC:** Temporary
typed `omit_ties` forwards `RC_NO_TIES=1`, checks activation and excludes
missing fixed scenery from playable `target_met`. Four focused Python
filters passed. Runtime-only candidate
`20261105T155156Z-build-bridge-runtime-7f97e2a68049/candidate` deployed as
release `32218b346e59cf5bb641caa92cf7c334eb78406329622202fd59d8767809aa92`
from 21daf2fa, transferring 7,489 B and reconstructing 379,999 B. One audio-on
Pokitaru dock diagnostic `20261105T155249Z-device-game-4729ea893da2` measured
**37.289 FPS / 57.055 actual ticks/s**, p95/max 33.686/942.634ms; two ~941ms
pauses still occurred. It FAILED its log audit: Rodio logged an audio stream
buffer underrun/overrun; ring underruns rose 12→14. The capture has major
missing/floating geometry, so this is not a playable result. `RC_NO_TIES=1`
reached the game, showing fixed-prop rendering is not required for the pauses
in this sample. Controller, foreground, loop and memory teardown passed;
image moved from 153941 to 155249 with zero bytes copied. Game 2e4e9145
unchanged. Temporary forwarding is removed and the client matches retained
runtime 21daf2fa. Guarded cleanup
`work/handheld/20261105T1602-omit-ties-retention/cleanup-receipt.json`
removed diagnostic runtime 32218b34 and prior runs 153124/153941. Image in
155249 and the game/runtime backups remain.

**Empty HUD static composite, 2026-11-05 15:51 UTC:** A default-off native
experiment hid the static/noise UI composite when all three primitive lists
were empty. Same-candidate moving Pokitaru audio-WAV 45s ON
`20261105T154615Z-vertex-data-render-3e4d744f12f5` measured 416.996 FPS /
59.444 actual Hz; OFF `20261105T154930Z-vertex-data-render-6314a87c665c`
measured 417.417 / 59.422. Both passed with coherent captures. The native
difference was negligible and does not establish Mali performance. Hiding
from startup could also delay compilation of the static UI pipeline until
the first menu, so the source and native switch were removed without an ARM
build or SD2 game write. The frozen candidate remains in host evidence only.

**Pokitaru delayed-dock timing, 2026-11-05 15:43 UTC:** Audio-on HUD-on
run `20261105T153941Z-device-game-37f71c8bea13` used game 2e4e9145,
runtime 21daf2fa and the saved 142910 dock settings, except its control
segments were delayed 600 game ticks to `1200-1440:stick 0 -1,1441-1620:stick
1 0`. It measured **30.787 FPS / 55.444 actual ticks/s**, p95/max
41.529/981.653ms; adjacent 981.653/958.274ms intervals occurred at
22.041–23.981s. The HUD-on 142910 pair was at 19.969–21.942s: only ~2.1s
later despite the 600-tick input delay, a weak indication against a strict
dock-arrival trigger. Timing variation and untimestamped mission markers
prevent a firm causal conclusion; the HUD-off 153124 pair was at 13.520–
15.400s. Its coherent final capture shows the dock, audio underruns rose
22→24, no client errors, and all cleanup passed. The reusable runtime image
moved from 153124 to 153941 with zero copied bytes; game/runtime versions
unchanged. No dataset recheck occurred.

**Pokitaru HUD diagnostic, 2026-11-05 15:35 UTC:** SSH to 192.0.2.6
worked again after the user re-enabled it. Audio-on dock-route run
`20261105T153124Z-device-game-458680acdbf0`, with the same game 2e4e9145
and the HUD temporarily disabled, measured **34.679 FPS / 56.962 actual
ticks/s**, p95/max 37.621/947.048ms, with two adjacent 947/932ms pauses.
The comparison audio-on HUD-enabled dock run 142910 measured 31.618 FPS /
55.349Hz with two adjacent 1009/964ms pauses; these single runs are
directional, not identical-state evidence. The HUD workload is not required
for the pauses in this sample. Audio underruns rose 16→18, no client errors;
the capture showed the scene without its HUD, so this is a diagnostic, not
a playable preset. Runtime f1ed0ef9 was deployed via a 7,478-byte delta;
the existing runtime image moved from 152324 to 153124 with zero bytes
copied, and lifecycle cleanup passed. The temporary HUD-switch plumbing was
removed and the workspace client restored to the retained 21daf2fa source.
Guarded cleanup `work/handheld/20261105T1536-hud-retention/cleanup-receipt.json`
removed only diagnostic runtime f1ed0ef9 and completed run 152324. The image
in 153124 and other retained versions remain; SD2 was mounted read/write.

**Kalebo three-tick comparison, 2026-11-05 15:26 UTC:** Same game 2e4e9145,
restored matching runtime 21daf2fa, audio+async starting scene, 45s ON
`20261105T152020Z-device-game-08ebe0ac70e3` measured **30.148 FPS / 59.962
actual ticks/s**, p95/max 37.881/79.248ms, underruns 19→20; OFF
`20261105T152324Z-device-game-de7f28fbd562` measured **30.396 / 58.904**,
p95/max 38.516/56.058ms, underruns 16→18. No >250ms frames or client errors;
both cleaned, and runtime image moved via ON to OFF with zero copied bytes,
now in 152324. ON's budget-selection marker doesn't prove a third tick ran;
the single pair advanced 48 more game ticks with ~0.8% lower FPS. Some
individual present windows remained below 30; this is not whole-level proof.

**Mapped staging rejected, 2026-11-05 15:15 UTC:** Same-game/runtime,
audio-on Pokitaru dock pair: mapped-staging request ON
`20261105T150929Z-device-game-5035452b99e6` showed the explicit environment
and effective profile at cpu_staging=0, but measured **23.098 FPS / 44.687
actual ticks/s**, p95/max 62.023/986.058ms and 11 intervals over 250ms.
OFF `20261105T151248Z-device-game-f91b7d333315` used cpu_staging=1 and
measured **32.695 / 56.194**, p95/max 39.149/988.838ms, with the usual paired
near-one-second pauses. Audio underruns rose 17→24 ON and 19→24 OFF; no client
errors. Both cleaned and moved the runtime image without copying, now in
151248. Saved GL_EXT_buffer_storage evidence supports the alternate path, but
the profile line alone does not prove a mapped buffer was used. The alternate
setting is strongly negative in this sample; its temporary flag plumbing was
removed from active source. Guarded cleanup receipt
`work/handheld/20261105T1516-staging-retention/cleanup-receipt.json` removed
runtime 5e1ec1cc and completed runs 145621/150929; runtime 21daf2fa and backup
1ab1c249 plus image 151248 remain. No game deployment or game-data recheck
occurred.

**Mapped upload staging comparison active, 2026-11-05 15:09 UTC:** The
runtime-only typed `mapped_staging` experiment sets
`WGPU_GLES_CPU_STAGING=0`; absence retains the profile default. Focused
client/forwarding tests passed; a first false-valued design was corrected
before deployment because the launcher omitted false options. Saved Mali-G31
r20p0 capabilities list `GL_EXT_buffer_storage`, needed for this path. Runtime
`5e1ec1cc738ef1b515bede8edefdbd88ff0260e13b106fb07178a9cf2bbf0e21`
deployed from 21daf2fa as a 7,496-B transfer / 380,025-B reconstruction.
Game remains 2e4e9145, backups ba6fece3/6e0706ee; runtime backups
21daf2fa/1ab1c249. Audio-on Pokitaru dock-route ON
`20261105T150929Z-device-game-5035452b99e6` is active, with OFF queued only
after clean ON. Runtime image starts in 145621. Do not duplicate the run.

**Buffered-log pair, 2026-11-05 15:01 UTC:** Same game and runtime on the
audio-on dock route, buffering ON `20261105T145334Z-device-game-7112adeace64`
captured 69,344 B entirely in memory and measured **31.627 FPS / 55.458 actual
ticks/s**, with adjacent 980/953ms pauses. OFF
`20261105T145621Z-device-game-db621f03987c` measured **31.657 / 55.561**,
with adjacent 948/943ms pauses. Both cleaned, no client errors, zero runtime
image copies; this strongly weakens game-stdout SD2 blocking as the cause but
does not rule out other device I/O. The experimental log-buffer code and flag
were removed. Guarded cleanup
`work/handheld/20261105T1501-log-retention/cleanup-receipt.json` removed its
runtime a6454e5c and completed runs 143521/145334. Current runtime 21daf2fa,
backup 1ab1c249 and the reusable image in 145621 remain; game releases are
2e4e9145/ba6fece3/6e0706ee. No game-data rechecks occurred.

**Buffered log isolation in progress, 2026-11-05 14:49 UTC:** Runtime-only,
default-off `buffer_client_log` captures game stdout/stderr in bounded RAM
and writes the owned SD2 client log after process exit. Overflow spills
losslessly to that same log and invalidates the diagnostic; incomplete EOF
and I/O errors fail the run. This tests possible in-play SD2 log blocking,
but existing ~70KB logs provide no direct evidence it caused stalls, other
runtime logs still write to SD2, and a worker crash can lose buffered output.
Focused overflow/EOF/error and option-forwarding tests passed; runtime candidate
`20261105T144836Z-build-bridge-runtime-ac6695c69c91/candidate` is awaiting
same-game dock-route ON/OFF testing after runtime delta deployment
`20261105T145301Z-deploy-62c8ff26adfe` published release
`a6454e5c917191f892aa9ddad1abc1864795f0c7afefbef14541b6ddd0164819`
(14,870 B transferred / 384,483 B reconstructed). Guarded cleanup receipt
`work/handheld/20261105T1449-log-retention/cleanup-receipt.json` removed
completed runs 141643/141904/142120/142910 and old runtime 26cb61a7. Retained
game 2e4e9145/ba6fece3/6e0706ee, runtime 21daf2fa/1ab1c249 and image 143521.

**Pokitaru dock-route audio isolation, 2026-11-05 14:38 UTC:** Diagnostic
audio-off/async-audio-off `20261105T143521Z-device-game-cc794fe8b8aa`, all
other settings and the shortened script matching audio-on 142910, measured
**33.037 FPS / 56.010 actual ticks/s** with two adjacent 954/961ms pauses.
The final capture again shows Ratchet on the dock; mission markers appear.
Audio disabling can change RNG/game behavior, so this is directional, but the
sound system is not required for the paired stalls in this sample. Audio-off
is diagnostic only, not a playable preset. No client errors, peak cgroup
487,952,384 B, clean teardown; runtime image moved from 142910 to 143521
with zero copied bytes.

**Pokitaru dock route, 2026-11-05 14:33 UTC:** Same game/runtime and
audio-on settings as budget OFF 141904, but script stops after
`600-840:stick 0 -1,841-1020:stick 1 0`, 45s
`20261105T142910Z-device-game-08952ca293d5` measured **31.618 FPS / 55.349
actual ticks/s**, p95/max 40.449/1,008.852ms, with two adjacent 1,009/964ms
pauses. The mission-complete message appears; the final capture shows Ratchet
on the dock rather than in water. Thus water-entry effects are not required
for the recurring paired stall. Audio ring underruns 18→23, no client errors;
the run passed and cleaned. Runtime image moved from 142120 to 142910 with
zero copied bytes and is now in 142910.

**Pokitaru standard-effects comparison, 2026-11-05 14:24 UTC:** Same game,
runtime, delayed route and audio as budget OFF 141904, with fast effects OFF,
`20261105T142120Z-device-game-16ed02998e4b` measured **32.943 FPS / 54.246
actual ticks/s**, p95/max 42.59/962.043ms and three 937–962ms pauses. Ring
underruns 17→20, no client errors, peak cgroup 504,680,448 B. Thus the fast
effects path is not required for the stalls. Cleanup passed; the runtime
image moved from 141904 to 142120 with zero copied bytes. The three-tick
option remains an opt-in directional game-speed improvement, not a complete
fix; input/last-rendered-camera staleness across three ticks needs play review.

**Three-tick physical pair, 2026-11-05 14:22 UTC:** Same new game 2e4e9145,
runtime 21daf2fa, audio+async and delayed Pokitaru route, 45s ON
`20261105T141643Z-device-game-1891e744bd29` measured **33.824 FPS / 56.366
actual ticks/s**, p95/max 40.84/966.882ms, three 940–967ms pauses, ring
underruns 18→21, peak cgroup 483,008,512 B. OFF
`20261105T141904Z-device-game-4b15cf8fd7a5` measured **32.200 / 53.889**,
p95/max 42.07/965.014ms, three 940–965ms pauses, ring underruns 18→24,
peak 497,750,016 B. Both had no client errors, cleaned and reused the image
without copying. ON's budget-selection marker
does not by itself prove a third tick executed, but actual counter advanced
113 more ticks. Since the same tick-indexed script consequently runs at
different wall times, this is directional rather than identical-state evidence.
The target is still unmet; stalls and sub-30 windows remain. The third run,
budget OFF plus fast-effects OFF, 142120, is active; do not duplicate.

**Three-tick physical comparisons active, 2026-11-05 14:16 UTC:** New
uncompressed game release
`2e4e91450486dbf3860797888fd30dccb77b6f3e329bc11a4a287102c3b58b42`
(10,444,600 B transferred / 81,643,195 B reconstructed) and runtime
`21daf2fa20de23a5a68d2e1df2c65986f3cb4f9579b99529a4d28e22df3399bd`
(7,476 B transferred / 379,888 B reconstructed) are deployed. The same-build
audio-on delayed-route ON/OFF budget pair started with
`20261105T141643Z-device-game-1891e744bd29`; fast-effects OFF follows only if
both cleanly complete. Reusable runtime image starts in 134436. Game backups
ba6fece3/6e0706ee, runtime backups 1ab1c249/26cb61a7 remain. Do not launch a
duplicate while the original chain is active.

**Three-tick candidate ready, 2026-11-05 14:11 UTC:** ARM PGO build
`20261105T140315Z-build-f8fadcccaf57/candidate` and bridge runtime
`20261105T140829Z-build-bridge-runtime-19e88193b07e/candidate` passed. The
only new positive PGO mismatch vs 105056 and 124825 is the changed per-frame
`TickBudget::set_budget` (9,862 discarded counts); existing hot tick/render
warning counts are unchanged. Guarded SD2 cleanup receipt
`work/handheld/20261105T1411-budget-retention/cleanup-receipt.json` removed
the rejected particle-prewarm game 9d9de7d1 and runtime 9d323a93. Retained:
game ba6fece3/6e0706ee, runtime 1ab1c249/26cb61a7, and reusable image in
134436. Publication and same-candidate audio-on moving-route budget ON/OFF
pair are next, followed if clean by fast-effects OFF with budget OFF.

**Three-tick budget experiment, 2026-11-05 14:04 UTC:** Default-off
`RC_THREE_TICK_BUDGET=1` permits at most three already-due fixed-schedule
gameplay ticks on a rendered frame longer than two fields; deterministic mode
still permits one, default remains retail's maximum two, and no time debt or
new fixed ticks are created. This targets 22–29 FPS sections' tick deficit,
not the separate near-one-second pauses. In 122827 the fixed schedule itself
was 56.055Hz, so removing all budget rejections alone could not reach 57Hz.
Focused budget and typed forwarding tests passed. Native moving Pokitaru
`20261105T140013Z-vertex-data-render-96c02800ccca` passed with the option and
budget-selection marker; its high FPS does not establish a third tick actually
executed. ARM PGO build/runtime package are underway. Accept only if a matched
physical pair improves actual ticks without degrading moving-section FPS,
audio or responsiveness. Fixed-step physics remains, but input and last-rendered
camera are shared across up to three ticks and rendering/game RNG interleaving
may differ from retail.

**Pokitaru sea-omission physical bound, 2026-11-05 13:49 UTC:** Same game
124825/runtime 105057 and delayed 45s route as 130255, audio/async ON, but
RC_SEA=0 for a diagnostic only, `20261105T134436Z-device-game-b0de9c98c1b3`
measured **31.967 FPS / 53.567 actual ticks/s**, p95/max 47.50/994.467 ms,
with three 943–994ms pauses. Sea-on 130255 reported 33.610/54.602 and also
three near-one-second pauses; these are not identical trajectories. Audio
ring underruns 17→21, no client errors, peak cgroup 501,403,648 B, clean
teardown. The runtime image moved from 132723 to 134436 with zero copies.
Removing all sea did not eliminate the stalls or improve this hardware sample;
sea omission remains diagnostic only and is not a playable preset.

**Ocean surface bank native screen, 2026-11-05 13:43 UTC:** A former default-off
surface-only translation bank retains the two Ocean surface meshes across
camera movement while rebuilding horizon/wall live. Focused reuse tests passed;
same-candidate native moving Pokitaru/audio ON
`20261105T133738Z-vertex-data-render-c7ac4bc062e3` measured **417.64 FPS /
59.400 Hz**, OFF `20261105T134032Z-vertex-data-render-7b9894840966`
**414.67 / 59.375**, a directional +0.72%. ON's movement-reuse marker appeared;
both captures show water and look similar. This is not a device result and
does not address the repeated one-second stalls. The experiment and forwarding
were removed from active source; its frozen candidate remains under work/.
No ARM build or SD2 write was made for it.

**Pokitaru audio-worker and sea bounds, 2026-11-05 13:31 UTC:** Existing
game 124825 and retained runtime 105057, same delayed route/audio-on and async
pipelines, but synchronous audio mixing (`audio_async=false`), physical run
`20261105T132723Z-device-game-a16ec430febb` measured **32.075 FPS / 54.177
actual ticks/s**, with 954/993/961ms stalls, audio ring underruns 17→22 and
no client errors; peak cgroup 504,528,896 B. Cleanup passed and runtime
image moved from 131047 to 132723 with zero copied bytes. The audio worker
wait is not required for these recurring stalls. Native same-candidate 45s
sea-omission upper bound `20261105T132458Z-vertex-data-render-fb223a1ecd41`
measured **428.30 FPS / 59.376 Hz** versus sea-on 131846 **417.05 / 59.375**
(~2.7%); audio on, RC_SEA=0 confirmed. This omits all water only for an
upper bound and is not a playable preset or an Ocean-only attribution.

**Bounded ocean drift screen, 2026-11-05 13:24 UTC:** An experimental
four-tick Ocean hold allowing up to 0.5 game units of horizontal camera drift
passed its focused tests and native moving Pokitaru run
`20261105T131846Z-vertex-data-render-3c4743d81746` (417.05 FPS / 59.375 Hz).
The required drift-specific activation marker did not appear, so this result
does not measure the proposed path; only the original exact-camera hold
activated. No OFF run or device build was made, and experiment/forwarding
were removed. Saved run remains useful as a same-route sea-on reference for
a sea-omitted upper bound; that omission is not a playable preset.

**Moving Pokitaru synchronous pipeline comparison, 2026-11-05 13:15 UTC:**
Same game candidate 124825, retained matching runtime 105057, 45s delayed
route/audio, async pipelines OFF `20261105T131047Z-device-game-f131bc8c6720`
measured **31.765 FPS / 53.911 actual ticks/s**; max 1,850.485ms with separate
969.3ms and 1,850.5ms intervals. Audio ring underruns 5→8, no client errors;
peak cgroup 511,180,800 B. RC_PIPELINE_SYNC=1 confirmed, clean teardown and
zero-copy image moved from 130531 to 131047. This did not remove route stalls.
First prelaunch attempt 130954 stopped without device writes because runtime
125659's client contained the removed particle experiment; the retained
105057 runtime matches current client source and was reused, not rebuilt.

**Moving Pokitaru late-trim comparison, 2026-11-05 13:08 UTC:** Same frozen
particle candidate with particle and moby prewarm off, the 122827 route and
audio-on settings, late pipeline heap-trim deferral ON
`20261105T130531Z-device-game-5fda3ffae38d` measured **31.702 FPS / 53.162
actual ticks/s**, max 1,015.927ms, with 976/1,016/937ms intervals. Deferral
markers confirmed batches were skipped; peak cgroup 501,686,272 B, ring
underruns 16→25, no client errors. OFF `130255` measured 33.610/54.602 and
also had three near-one-second intervals; route timing makes this one pair
directional, but deferral did not solve the stalls. Cleanup passed, runtime
image moved from 130255 with zero copied bytes and is now in 130531.

**Particle prewarm rejected, 2026-11-05 13:07 UTC:** Same-build audio-on
moving Pokitaru 45s pair: ON `20261105T130036Z-device-game-dd3d73580086`
reached both exact particle pipeline-ready states before measurement but
measured **32.176 FPS / 54.108 actual ticks/s**, with three 947–969 ms
intervals. OFF `20261105T130255Z-device-game-d7619e87e632` measured
**33.610 / 54.602**, also with three 932–980 ms intervals. Both cleaned and
reused the runtime image with zero copies. ON ended at 20 ring underruns,
OFF 22; no client errors. This one matched pair shows no benefit from the
particle prewarm. Experimental source, flag plumbing and switch documentation
were removed; candidate snapshots remain in work/. A separate same-route
late-heap-trim-deferral ON run `20261105T130531Z-device-game-5fda3ffae38d`
is already active; do not launch a duplicate.

**Particle prewarm physical pair, 2026-11-05 13:00 UTC:** ARM PGO build
`20261105T124825Z-build-9c998a399955` passed; versus accepted 105056 it has
two new positive mismatch warnings, startup-only `particle_render::setup`
488,937 counts and per-frame `particle_render::build_sprites` 99 counts.
New active uncompressed game
`9d9de7d1ba162643d7c163ac90966f8baeb2af5bdffc7a6ff005c54a2a32dfe0`
(11,870,846 B transferred / 81,714,995 B reconstructed) and runtime
`9d323a9367042b6ee8a08eaea1860d088e62fcabeee52ecb3b4e874289c53c21`
(7,454 B transferred / 379,884 B reconstructed) are deployed. Backups remain
game ba6fece3/6e0706ee and runtime 1ab1c249/26cb61a7. Chained Pokitaru 11
45s audio-on moving-route pair started at
`20261105T130036Z-device-game-dd3d73580086`: particle prewarm ON then OFF
only after ON activation and teardown, with moby prewarm off. The reusable
image started in 123336. Do not duplicate the active run.

**Particle prewarm in progress, 2026-11-05 12:49 UTC:** Opt-in
`RC_PARTICLE_PREWARM=1`, restricted to Pokitaru with fast effects, creates
zero-fragment proxies for the two real particle depth variants and waits for
their exact main-view pipelines. Focused lifecycle/client/forwarding tests
passed. Native moving run `20261105T124427Z-vertex-data-render-8a1982b3e6e4`
observed both variants ready before measurement (17/19 frames), no errors;
this establishes activation, not the cause or elimination of device stalls.
ARM PGO build 124825 is underway. SD2 cleanup receipt
`work/handheld/20261105T1249-particle-retention/cleanup-receipt.json` removed
only old backup game 155c14af; active ba6fece3 and backup 6e0706ee, runtime
1ab1c249/26cb61a7, and the reusable image in 123336 remain. No dataset scan.

**SD2 run cleanup, 2026-11-05 12:42 UTC:** Guarded cleanup receipt
`work/handheld/20261105T1242-run-retention/cleanup-receipt.json` records the
11 exact completed lab-run directories removed, with host evidence retained.
SD2 was mounted rw and the launcher idle. Active game ba6fece3, backups
6e0706ee/155c14af, active runtime 1ab1c249, backup 26cb61a7, shared data,
saves, and the runtime image in 123336 were preserved. Earlier automatic
review had incorrectly treated Hoven 112912 custody as uncertain; the saved
released-loop and subsequent zero-copy transfer receipts resolved that concern.

**Moving Pokitaru additive-prewarm comparison, 2026-11-05 12:38 UTC:** Same
uncompressed game, settings and delayed route as 122827, with only additive
moby prewarm enabled, `20261105T123336Z-device-game-5f75ccb5e354` measured
**31.618 FPS / 53.370 actual Game::counter ticks/s**, p95/max 43.10/965.71ms.
The proxy reached exact main-view readiness before measurement, yet three
near-one-second intervals recurred at ~15.67/22.66/23.62s, and audio ring
underruns rose 18 to 24. Peak cgroup was 509,124,608 B; clean teardown and
zero-copy runtime image now in 123336. The separate 56.014 Hz report counts
fixed-schedule ticks, not actual Game::counter advancement. Prewarming this
actor pipeline did not solve the movement-route stalls. An older 071939
moving result traversed much of its slow section before measurement; do not
use its faster measured window as proof of hitch-free traversal.

**Moving Pokitaru sample, 2026-11-05 12:32 UTC:** Existing uncompressed game
ba6fece3/runtime 1ab1c249, audio+async and 092310 settings, with the known
route shifted by 600 gameplay ticks, 45s
`20261105T122827Z-device-game-075ed9f8dafd` reported **31.749 FPS / 53.478
actual ticks/s**, failing the tick-speed target. Present windows were 29.4,
29.8, 25.9, 22.0, 26.6, 26.2, then 39.4–41.2 FPS; three intervals were
941/942/966 ms at ~15.495/21.946/22.912s. Audio ring underruns rose 18 to 27,
without client errors; peak cgroup 518,397,952 B. Script forwarding logged;
the final capture shows Ratchet in the water instead of the stationary dock,
though no coordinates or per-tick trace were collected. All teardown passed;
runtime image moved from 121752 with zero copied bytes and is now in 122827.
This moving sample exposes a real timing problem despite the average FPS.
Route reference (level 11, uncompressed game, 092310 audio-on settings,
additive moby prewarm off):
`600-840:stick 0 -1,841-1020:stick 1 0,1021-1500:stick 0 -1,1501-1700:stick -1 0,1701-2100:stick 0 -1`.

**Rilgar terrain LOD screen, 2026-11-05 12:21 UTC:** Same uncompressed game
ba6fece3/runtime 1ab1c249, audio and async pipelines. Level 05 fixed terrain
LOD1 ON `20261105T121525Z-device-game-c7071b756cb6` measured **30.450 FPS /
59.435 actual Hz**, p95/max 36.301/52.010 ms, peak 543,145,984 B, 20 audio
underruns and clean audit. Existing log confirms LOD1 with zero fragment
fallbacks. OFF `20261105T121752Z-device-game-04c0370055ad` measured **30.503 /
59.441**, p95/max 36.485/48.275 ms, peak 542,052,352 B, 21 underruns and one
Rodio stream underrun/overrun error, so its host audio audit failed. Both
device teardowns passed and the runtime image moved with zero copied bytes to
121752. The pair shows no useful FPS gain and isn't a clean audio comparison;
do not promote LOD1 based on it. Captures show similar starting views with
different character animation moments; neither establishes whole-level quality.

**Audio pitch-table cache screen, 2026-11-05 12:15 UTC:** A default-off
experiment cached the unchanged 140-entry pitch table. Focused pitch test
passed; same-candidate native Rilgar/audio ON 120926 measured 385.072 FPS
versus OFF 121300 387.575 FPS, both ~59.996 actual ticks/s. Recorded async
WAV data differed, so audio equivalence was not established. No gain was
observed; experiment and native forwarding were removed without a device build.

**Hoven uncompressed success, 2026-11-05 12:02 UTC:** Same executable from
105056 published uncompressed as game release
`ba6fece35f15c69711c9148fe01cf50183f9375c3c51198497ca5ae3bb3564c1`;
deploy 115704 reconstructed 81,641,907 B on SD2 (32,853,148 B transported).
Runtime remains 1ab1c249, and compressed game 6e0706ee plus 155c14af are
backups. Hoven 12 audio+async-pipeline run
`20261105T115813Z-device-game-309023dcaeef` passed at **35.572 FPS / 59.998
actual ticks/s**, late windows 34.0–36.2 FPS, p95/max 38.335/74.038 ms,
no >250 ms intervals, and peak cgroup 519,217,152 B (~495 MiB), failcnt 0.
Audio underruns reached 22 by tick 601 and stayed there; client audit found
no errors. Starting-area scope only. All cleanup passed. The 55,398,400-B
runtime image moved from 115422 with zero copied bytes and is now in 115813.
This one same-executable test supports uncompressed packaging as a solution
for Hoven startup; retain the SD2 write/memory tradeoff in future deployment.

**Hoven startup investigation, 2026-11-05 11:52 UTC:** The handheld's kernel
log identifies all three Hoven deaths as global out-of-memory kills of
`rerac.aarch64` (11:30:44, 11:40:50 and 11:49:14 UTC); cgroup fail counts
were zero because the global OOM killer acted first. Anonymous RSS was
453–458 MB and file RSS 167–169 MB in those kernel messages. The earlier
successful Hoven used an uncompressed game; a separate Rilgar pair measured
~31 MiB higher cgroup peak with compression, though it does not isolate the
cause here. Same-build level 12
`20261105T114740Z-device-game-a0ca2dd6e27d` changed only fast effects to off,
matching the old successful Hoven's setting. It still received SIGKILL at
tick 2 before measurement; cgroup peak 581,410,816 B of 629,145,600 B,
zero fail counts. Thus fast effects alone does not explain the failure.
All loops, cgroup and foreground cleaned; runtime image moved from 114131
with zero copied bytes and is now in 114740.
Subsequent same-build synchronous-pipeline Hoven 12 run
`20261105T115422Z-device-game-b4fcc3134b1f` also received SIGKILL at tick 2;
peak cgroup 582,041,600 B, zero fail counts, clean teardown. The image moved
to 115422 with zero copied bytes. Next comparison uses the exact current
executable uncompressed; prior Rilgar evidence showed ~31 MiB lower peak than
its compressed equivalent. This requires one larger SD2 write, not a rebuild.

**Gemlik and Hoven retry, 2026-11-05 11:45 UTC:** SSH is reachable again.
The Hoven 12 retry `20261105T113917Z-device-game-6c21990bff60` was again
SIGKILLed after tick 2 before measurement, without a recorded cgroup OOM;
peak was 574,656,512 B of 629,145,600 B. Cleanup completed. The runtime-image
selector now permits this exact killed-client case only after clean loop,
memory and foreground receipts, with its existing inode/attachment safeguards;
focused harness 113831 passed. This avoided a 55,398,400-B copy. Independent
Gemlik Base 13 `20261105T114131Z-device-game-3386466aaf18` measured
**36.630 FPS / 58.495 actual ticks/s**, post-startup windows 36.1–38.2,
audio enabled with 25 underruns by tick 1200 and no client audit errors,
and 580,861,952 B peak cgroup usage. It covers the starting scene, not the
entire level. All cleanup completed; reusable runtime image is now in 114131
after zero-byte moves. The later kernel-log finding above identifies the kills
as global OOM.

**Latest starting-area samples, 2026-11-05 11:33 UTC:** With the active
compressed game 6e0706ee and runtime 1ab1c249, audio enabled, Veldin 18
`20261105T112651Z-device-game-1a24d97ebe71` measured **31.093 FPS / 59.754
actual ticks/s**; its final gameplay windows were 30.9–31.3 FPS, with no
audio errors or underruns and 565,690,368 B peak cgroup usage. This is one
starting-area sample, not whole-level coverage. Hoven 12
`20261105T112912Z-device-game-413949897341` received SIGKILL at startup before
producing a performance result; the cause is unknown. Its cgroup peak was
583,593,984 B of 629,145,600 B, with zero cgroup fail counts and no recorded
OOM. Both loops and cgroup were cleaned and the foreground restored. The
55,398,400-B runtime image moved to the Hoven run with zero copied bytes and
is reusable there; Gemlik 13 did not run because the chain stopped at Hoven.
Active and backup releases remain those recorded in the Umbris entry below.

**Grid-height bank screen, 2026-11-05 11:23 UTC:** A default-off Rilgar
experiment moved live grid height from per-material updates to the existing
shared uniform bank. Focused tests/review passed. Same-candidate native/audio
ON 111824 measured 379.053 FPS vs OFF 112036 376.580 (+0.66%), both ~60
actual Hz. It was removed without a device build; no gain is established for
the handheld. The ON source snapshot preserves the experiment.

**Umbris fade-prewarm experiment, 2026-11-05 11:07 UTC:** Working source has
an opt-in `RC_MOBY_FADE_PREWARM` requiring existing `RC_MOBY_PREWARM=1`. On
Umbris it derives the already-built class-13 actor's actual fading GS passes,
creates zero-area proxy draws, and waits for each exact main-view pipeline or
timeout. This addresses a known prewarm-coverage gap, not an identified stall
cause. Independent review and focused lifecycle, pass-selection and multi-proxy
tests passed. Native Umbris `20261105T104455Z-vertex-data-render-01785e81b3c1`
queued two class-13 variants: ColorOnlyLowAlpha AREF8 was ready after 7 frames,
OpaqueTested AREF8 after 21; neither timed out and no render errors were logged.
This establishes startup coverage only. Typed-device checks and ARM build
105056 passed; versus good build 091243 the sole new
positive PGO mismatch is startup-only `moby_render::spawn_mobys` (2,741,817
counts), with no new per-frame/tick mismatch. Runtime 105057 passed. Compressed
game `6e0706ee3be9b56aba088f2e822487f4eca8b687c4c4441cd16bd9c20a9d601f`
and runtime `1ab1c24971048ee8d34388afb4e7c3e6423e7bd040e53ad5f7b19ff48697cf67`
are published; game wrote 30,340,691 B and runtime delta sent 7,429 B.
Backups are game 332dc604/155c14af and runtime 4bd75f49/26cb61a7. Prequeued
90s Umbris audio+async, additive-prewarm ON in both: fade ON
`20261105T110007Z-device-game-dfafecb19961` **35.233 FPS / 58.577 actual Hz**,
p95/max 37.99/54.72ms, no interval >250ms, late windows 31.4–32.3, 19 audio
underruns, peak cgroup 516,452,352 B. Both AREF8 variants were ready after
11/34 frames. Fade OFF `20261105T110314Z-device-game-e222aab0a9a0`
**34.410 / 57.199**, p95/max 37.77/1,011.17ms, with two consecutive
1,011/982ms intervals at ~43.97/44.95s and one 18.8 FPS window, 21 audio
underruns, peak 518,819,840 B. Both cleaned; runtime image moved with zero
copies from 103139 through ON and is now in OFF 110314. This single pair is
strong directional evidence, not proof that all such stalls are fixed.
Guarded SD2 cleanup `20261105T1109-umbris-retention/cleanup-receipt.json`
removed rejected audio releases 332dc604/4bd75f49 and completed runs
103139/110007. Active 6e0706ee/1ab1c249, retained good backup 155c14af/26cb61a7
and image 110314 remain.
Guarded SD2 cleanup `20261105T1043-fade-retention/cleanup-receipt.json` removed
old backups 5020b9ee/03323563 and completed runs 101020/102918. At cleanup,
then-active 332dc604/4bd75f49, retained 155c14af/26cb61a7 and image 103139
remained.

**Audio-distance experiment, 2026-11-05 10:34 UTC:** The former default-off
`RC_AUDIO_REUSE_DISTANCE` reused the reverse PS2 length when positions were
finite; nonfinite inputs retained the original calculation. Randomized bitwise/fallback
tests passed and review found no gameplay/RNG change. Same-candidate native
Pokitaru audio ON 100925 measured 377.39 FPS vs OFF 101350 373.40 (+1.07%).
Typed-device option checks passed. ARM
build `20261105T101712Z-build-fedf86981c81` passed, with a new hot PGO hash
mismatch in `SoundSlots::update` (1,977,464 discarded counts); sea/world-index
mismatches are unchanged. Compressed game
`332dc6043d1efb72feca5b835b25f7f21b3b9889900ad7efce76969e6e69b40e` and
runtime `4bd75f49a46b5c26e55505fe74a26145ca99773324490090e7be9801d5e9a8ea`
are active; backups are game 155c14af/5020b9ee and runtime 26cb61a7/03323563.
The 30,320,211-B game and 379,665-B runtime releases were published to SD2.
Audio distance ON `20261105T102918Z-device-game-8aeda3c97be1` measured
**31.249 FPS / 58.699 actual Hz**, p95/max 40.67/60.71ms, audio 18→19
underruns, peak 538,591,232 B, clean cleanup and zero image copies. Matched
OFF `20261105T103139Z-device-game-0d4c6fe057a2` measured **31.064 / 58.684**,
p95/max 40.28/216.73ms, 16 audio underruns, peak 544,460,800 B and clean
cleanup. The ON gain was ~0.59% with negligible tick difference; both were
slightly below prior build 155c14af's 31.406 / 58.791, and the new PGO mismatch
affects both. Experiment removed from working source and switches; prefer the
retained 155c14af/26cb61a7 candidates for further work. Runtime image copied
zero bytes and is now in 103139. Earlier SD2 cleanup
`20261105T1016-audio-retention/cleanup-receipt.json` removed completed runs
093917 and 095957 only; at that time game 155c14af/runtime 26cb61a7, their
backups 5020b9ee/03323563 and the reusable image in 101020 remained.
Separately, Umbris prewarm ON `20261105T101020Z-device-game-e634eaa36054` is
completed against prior OFF 095957 using the same game/runtime: ON averaged
**34.344 FPS / 58.013 actual Hz**, p95/max 36.98/962.91ms, with one 19.5
FPS window; OFF was 34.201 / 57.54, max 1,015ms. The additive pipeline was
ready after 38 frames ON. Audio reached 20 underruns, peak cgroup 523,378,688 B,
clean teardown. Prewarming did not eliminate the pause. The image moved from
095957 with zero copies and is now in 101020. Existing raw intervals show two
consecutive pauses in both runs: ON 943/963ms near 58.8–60.7s and OFF 986/947ms
near 67.8–69.7s; OFF also had a separate 1,015ms pause near scene return.
Coarse existing logs correlate both later pairs with actor-atlas and HUD activity,
but do not establish a cause.

**Umbris starting-scene sample, 2026-11-05 10:05 UTC:** Current compressed game
155c14af/runtime 26cb61a7, audio+async, 192p combined preset, 90s
`20261105T095957Z-device-game-a2e35299bd61` averaged **34.20 FPS / 57.54
actual Hz**, including intro. After scene return, present windows were mostly
31.4–33.9 FPS, with one 19.4 window; p95/max 38.20/1,015.00ms. Audio
underruns accumulated 16→21, no client errors, peak cgroup 527,798,272 B,
failcnt 0 and clean teardown. Image moved from 093917 with zero copies and is
now in 095957. This run inherited `moby_prewarm=false` from the Kalebo
baseline, whereas prior Umbris 042900 had it true; do not attribute the stall
difference solely to the new build. One starting-area run is not whole-level
coverage.

**Explicit sampler reuse screen, 2026-11-05 10:02 UTC:** A default-off Bevy
renderer experiment reused an existing explicit sampler only when image ID,
live sampler identity and exact descriptor matched; defaults remained live.
Focused metadata tests passed. Same-candidate native Rilgar ON 095552 measured
376.65 FPS vs OFF 100005 377.18 (-0.14%); both had audio WAV. The experiment
was removed without a device build; ON source remains in the native snapshot.

**Rilgar and Kalebo starting scenes, 2026-11-05 09:43 UTC:** Same current
compressed game 155c14af/runtime 26cb61a7, audio+async, 192p combined preset,
world-index and Pokitaru sea options ON (the latter are level-11-only).
Rilgar05 30s `20261105T093655Z-device-game-f83adce1c10a`, grid-height ON,
measured **30.312 FPS / 59.458 actual Hz**, p95/max 36.56/42.43ms, final
windows 30.6/30.3/30.0/30.3, 19 audio underruns, peak 572,833,792 B. Kalebo16
45s `20261105T093917Z-device-game-c8f93353bfea` measured **30.501 / 59.202**,
p95/max 37.88/50.03ms, final windows 30.3/30.3/30.6/30.5/30.6, 16 audio
underruns, peak 556,056,576 B. Both cleaned, with zero runtime-image copies;
image now resides in 093917. Rilgar's target flag was false due a 30.0 window;
Kalebo's was true. Kalebo logged repeated missing fleet-glass labels, whose
returned audit is being checked. These are starting-scene samples, not full
planet playthroughs. An experimental Rilgar eight-tick grid-texture cadence
passed its focused test but was only +0.88% in the native A/B (ON 094604
380.52 FPS, OFF 094933 377.19); it was removed without a device build because
it also reduces texture animation rate.
SD2 cleanup `20261105T0945-grid-retention/cleanup-receipt.json` removed old
game 798c1f86, runtime f92db9c3 and completed runs 092529/093655; active
155c14af/26cb61a7, backups 5020b9ee/03323563 and image 093917 remain.

**Y-rotation shortcut screen, 2026-11-05 09:32 UTC:** An exact default-off
zero-X shortcut for the PS2 Y rotation passed differential raw-bit tests,
including subsequent Z rotation and unusual angles. Same-candidate stationary
Pokitaru local/audio ON 092601 measured 376.23 FPS vs OFF 093029 375.55
(+0.18%), both ~59.8 actual Hz. No meaningful local gain; the experiment and
switch were removed with no ARM build or SD2 write. Source is in ON snapshot.

**Shared pool animation experiment, 2026-11-05 09:29 UTC:** Working source has
an experimental, default-off `RC_POOL_MOTION_BANK` for Pokitaru on the
vertex-data-texture path. Stable Pool meshes retain their base ST/colors; one
shared uniform bank carries each slot's scroll and optional alpha at the
existing four-tick cadence. The prior per-slot-uniform experiment was neutral;
this is a distinct shared-bank experiment and is not yet built or measured on
device. Focused tests and independent review passed; same-candidate native
stationary ON 090315 measured **376.396 FPS** vs OFF 090522 **371.725**
(+1.26%), audio WAV in both. Matched shoreline frame-300 captures 090730 and
090752 were pixel-identical. Working source now additionally falls back for
exceptional base UV/scroll values; updated focused test passed, and native
frame-300 ON `20261105T091009Z-vertex-data-render-b878e2cb8ff3` activated the
bank and matched the prior OFF image pixel-for-pixel. ARM PGO build
`20261105T091243Z-build-870e015bffc6` and runtime package 091242 passed, with
no new positive-count PGO mismatches. Compressed game
`155c14af47448feeddaf7ed47cb5efb61a11c06af9227d703cb54df30b8ba775` and
runtime `26cb61a7eed2b67b04b9785c5ae72d071aedb83a9af14d13b29cffbf623a5ef9`
are deployed; game wrote 30,357,075 B and runtime delta sent 7,397 B. Backups
are game 5020b9ee/798c1f86 and runtime 03323563/f92db9c3. Chained physical
stationary Pokitaru audio+async, world-index/ocean-hold/L2-skip ON in both:
bank ON `20261105T092310Z-device-game-d83b29030d2e` **31.406 FPS / 58.791
actual Hz**, p95/max 40.56/48.68ms, final windows 30.9/30.3/31.4/32.2/31.5,
19 audio underruns, peak cgroup 538,521,600 B, target flag true; OFF
`20261105T092529Z-device-game-351ddea85ce4` **30.564 / 57.863**, p95/max
42.13/220.67ms, final windows 31.7/30.6/30.0/30.8/31.8, 16 audio underruns,
peak 544,624,640 B, target flag false. The single pair favors ON by 0.842 FPS
and 0.928 actual Hz; this is a starting-area result, not whole-planet proof.
Both cleaned and copied zero runtime-image bytes; the image is now in 092529.
Cleanup `20261105T0933-planet-retention/cleanup-receipt.json` removed completed
runs 084718/092310 only, preserving release backups and image in 092529.
Next are chained audio-enabled Rilgar05 30s and Kalebo16 45s starting-scene
samples on this same build; these cover previously slow scenes, not all areas.
Guarded SD2 cleanup `20261105T0907-pool-retention/cleanup-receipt.json` removed
old backups e556b786/1ac3643d and completed runs 081257/083837/084338; the
then-current releases 5020b9ee/03323563, backups 798c1f86/f92db9c3, and image
084718 remained at cleanup time.

**Ocean reuse physical pair, 2026-11-05 08:51 UTC:** New compressed game
`5020b9ee3d581430edc0ea1291412c12c91b836a7eaaa5f95ed13aa3e9e42399`
(`20261105T082930Z-pack-game-9c61cb3154c4`) and runtime
`03323563ff97b385b67123a9db4fe7f33ab8c1ef18aa86cbe395650b4f9ff378`
(`20261105T083241Z-build-bridge-runtime-5e07a0118842/candidate`) are active;
backups are game 798c1f86/e556b786 and runtime f92db9c3/1ac3643d. Game
publication wrote 30,340,691 B and runtime delta sent 7,368 B. Stationary
Pokitaru audio+async, world-index ON, L2 skip OFF, ocean hold ON
`20261105T083837Z-device-game-a3f8c8f24089` measured **30.395 FPS / 58.235
actual Hz**, p95/max 40.81/217.68ms, 16 stable audio underruns, peak cgroup
538,456,064 B and clean dual-loop/foreground cleanup with zero image copies.
Same-build OFF control `20261105T084338Z-device-game-7342963ae70f` measured
**30.227 FPS / 58.034 actual Hz**, p95/max 41.41/226.87ms, audio 18→19
underruns and no client errors. This is a small directional +0.168 FPS / +0.201
Hz for ON, not robust headroom. Combined hold+L2-omission run
`20261105T084718Z-device-game-2b75d5c0f40a` measured **30.641 FPS / 57.683
actual Hz**, p95/max 42.11/212.82ms, late windows 30.3–31.7, audio 16 stable
underruns, peak 543,608,832 B and clean teardown. This does not isolate L2 or
solve tick-speed headroom. Runtime image copied zero bytes and is now in
084718; preserve this run until it moves again.
An independent one-ocean-surface experiment passed its focused texture-fallback
test but was neutral locally: ON 084337 373.410 FPS vs OFF 084654 373.036.
It was removed from the working tree without a device build; source is retained
in the ON snapshot.

**Pokitaru sea cost, 2026-11-05 08:30 UTC:** Existing compressed game/runtime,
same stationary/audio setup as 075253, sea-rendering omitted only for a
directional upper bound, `20261105T081257Z-device-game-fd5476fccd65` measured
**32.550 FPS / 59.057 actual Hz**, p95/max 39.12/49.77ms, audio 22 underruns,
peak 551,170,048 B and clean cleanup. Sea-on 075253 was **30.182 / 57.632**;
the pair suggests meaningful potential but sea omission is not a playable
preset. Runtime image moved to 081257 with zero copies; preserve it there.
Experimental Pokitaru-only L2 additive-layer omission screened locally, same
candidate: ON 080554 374.281 FPS vs OFF 080919 374.030; essentially neutral.
Matched frame-300 starting images 081119/081157 differ in 13 pixels and
shoreline images 081237/081325 in 309 pixels, with visible continuous water;
two views do not establish whole-level coverage. The L2 omission remains
default-off and unmeasured on device. Investigate how to retain the sea while
capturing more of the upper bound; current profile already retains pool meshes
for four ticks. A separate default-off Pokitaru Ocean mesh hold now retains
its four passes within that cadence when camera, pvars and surface topology
match. Its focused key/slot tests passed; same-candidate stationary local
ON 082306 measured 372.245 FPS vs OFF 082542 367.979 (+1.16%), audio WAV in
both. Matched moving frame-300 ON 082705/OFF 082741 images were identical.
An independent review found no correctness blocker; bob/scroll/color can lag
up to three ticks, not a bounded spatial displacement. Subsequent source removes
a per-hit descriptor allocation and adds shifted/surface tests; those are
awaiting a focused compile and device measurement. No additional device game
or dataset writes.
Subsequent SD2 cleanup `20261105T0830-ocean-retention/cleanup-receipt.json`
removed old game 20520d11, runtime 7bd66380 and completed runs 064924,
071939, 074513, 074852 and 075253. Current game 798c1f86 and backup e556b786,
runtime f92db9c3 and backup 1ac3643d, and image run 081257 remain at that
point. Frozen game `20261105T082930Z-pack-game-9c61cb3154c4` (30,339,072-B
image) and runtime `20261105T083241Z-build-bridge-runtime-5e07a0118842` are
being published for a same-candidate physical hold ON/OFF pair. PGO warnings
for `sea_render::draw` and `world_indices::compact` are unchanged from 073438.
After that game build froze, a separate single-ocean-surface experiment was
screened locally and removed, as recorded above; the device binary lacks it.

**Chain quaternion screen, 2026-11-05 08:02 UTC:** A default-off experiment
skipped nonplain interpolation for joints not consumed by the requested chain,
including unusual raw-parent/return cases. Its focused bitwise differential
test and review passed. Same-candidate moving Pokitaru native/audio ON
`20261105T075549Z-vertex-data-render-f857b8c3d023` measured 423.272 FPS vs OFF
`20261105T075922Z-vertex-data-render-ab193cde4aad` 429.715; both ~60 actual Hz.
No directional gain; the experiment and switch were removed with no ARM build
or SD2 write. Its frozen source is retained in the ON run.

**World-selection experiment, 2026-11-05 07:58 UTC:** A default-off cache key
uses only the LOD banks or camera inputs consumed by each static-world source,
including bank identity. Focused selection tests passed. Same-candidate moving
Pokitaru native/audio-WAV 30s ON `20261105T072811Z-vertex-data-render-84d52ca177a2`
measured 430.177 FPS vs OFF `20261105T073045Z-vertex-data-render-a80aa7e1d4d5`
418.661, about +2.75%, with identical captured frames and ~60 actual Hz. This
is local directional evidence, not an ARM speed estimate. Typed handheld option
tests passed. ARM build `20261105T073438Z-build-2e8d56cd1b66` has a new PGO
mismatch in the per-frame `world_indices::compact` wrapper (20,081,892 discarded
counts), a promotion risk: same-build ON/OFF isolates the switch, but OFF is
not equivalent to the older build. Moving Pokitaru compressed/audio physical
ON `20261105T074513Z-device-game-491ff0942005` averaged **39.199 FPS / 59.499
actual Hz**, p95/max 34.91/49.64ms, audio 22 underruns, peak 539,910,144 B;
OFF `20261105T074852Z-device-game-90c04479b1dd` averaged **36.053 / 57.212**,
p95/max 37.53/998.81ms, audio 23 underruns, peak 554,287,104 B. Both cleaned
and copied zero runtime-image bytes. The one-second OFF hitch confounds the
aggregate comparison; late windows converge near 40 FPS. The image moved to
074852, then to stationary sample 075253, and must be preserved until moved
again. Stationary Pokitaru ON `20261105T075253Z-device-game-9bd4c890c777`
measured **30.182 FPS / 57.632 actual Hz**, p95/max 41.50/236.62ms, audio
14 underruns, peak 547,983,360 B, and cleaned with zero image copies. Earlier
stationary compressed run 064924 was 30.084 / 57.723 on an older build:
this provides no demonstrated headroom improvement. The whole planet has not
been demonstrated above target.

Active SD2 game release
`798c1f862f8eecaa06b0b21ae3f0db231f076c3ea9e937c75e3a353df21dd3d3`
is compressed candidate `20261105T073438Z-pack-game-2e8d56cd1b66`; runtime
`f92db9c3eac182cf1e65a5e037edcb210a3befb1f09ff1fa3fe7d4c3323af49d`
is `20261105T074101Z-build-bridge-runtime-16ddc5b0d3ac/candidate`. Backups
are game e556b786/20520d11 and runtime 1ac3643d/7bd66380. Game publication
wrote 30,307,923 B; runtime delta sent 7,312 B and reconstructed 379,109 B.
SD2 guarded cleanup
`20261105T0734-world-key-retention/cleanup-receipt.json` removed old game
bcaa9022, runtime fde761df and completed run 071520, retaining game e556b786
and 20520d11, runtime 1ac3643d and 7bd66380, and the reusable image in 071939.

**Moving Pokitaru physical baseline, 2026-11-05 07:24 UTC:** Compressed game
e556b786 and runtime
`1ac3643dfc85f4a2f1966809ffeaeede39e58f2ac6a3732a1d74e37523e6843f`
(`20261105T071346Z-build-bridge-runtime-e66bbc48dcbe/candidate`) ran the
scripted route from the preparation below, audio+async and 192p, in 30s
`20261105T071520Z-device-game-f47c537baa0d`. It passed the numerical target
at **35.996 FPS / 57.360 actual Game::counter Hz**, last windows 38.7–40.6,
but one early measured frame took **987.815 ms** (elapsed ~1.078s); an earlier
present window was 24.6 FPS. P95 38.23 ms; audio underruns rose 19→20, no
client errors, peak cgroup 542,584,832 B, both loops/memory/foreground cleaned.
Screenshot shows Ratchet at the waterline. This is a new moving-route baseline,
not an A/B against the stationary 45s run. Exact script is retained in the
requested settings and `benchmark_command.py --play-script`; replay preserves
it. Scripted input begins at level tick 0, before the benchmark's readiness and
warmup; only part of its movement occurs inside the measured 30 seconds.
Runtime delta sent 7,266 B, reconstructed 378,932 B, and copied no image.
The same-script uncompressed executable run
`20261105T071939Z-device-game-ac292e744e63` averaged **38.892 FPS / 59.437
actual Hz**, p95/max 34.77/52.43 ms, with no interval over 250 ms, audio
active (17→19 underruns), peak cgroup 552,083,456 B and clean cleanup. The
single pair suggests compressed execution may contribute to the earlier
stall but does not establish its cause. The reusable runtime image moved to
071939 with zero copied bytes; preserve that run until it moves again.
Runtime backups are 7bd66380/fde761df, game backups 20520d11/bcaa9022.

**Moving Pokitaru benchmark preparation, 2026-11-05 07:14 UTC:** Existing
game script input is now forwarded by native render and isolated exploratory
device benchmarks. The local no-timing route scout
`20261105T071007Z-vertex-data-render-98846beddac2` used
`0-240:stick 0 -1,241-420:stick 1 0,421-900:stick 0 -1,901-1100:stick -1 0,1101-1500:stick 0 -1`;
trace showed ~81.4 units traveled with no death/teleport, ending at the
waterline. Earlier straight-ahead scout 070703 stuck after ~25.4 units. These
traced local runs are route discovery, not FPS measurements. Focused script
forwarding/replay and ordinary runtime-image reuse tests passed; a small
runtime-only package is being prepared for a 30s physical moving sample.
Guarded SD2 cleanup `20261105T0712-moving-retention/cleanup-receipt.json`
removed old runtime 85ff8877 and completed runs 053243/064208, retaining
active compressed game e556b786, game backups 20520d11/bcaa9022, current
runtime 7bd66380, runtime backup fde761df, and reusable image run 064924.

**Small cap screen and runtime-image recovery, 2026-11-05 07:00 UTC:**
Same-frozen-candidate Kalebo16 native/audio-WAV 30s cap160
`20261105T065731Z-vertex-data-render-cf31e1a9562d` measured 338.623 FPS vs
cap200 `20261105T065838Z-vertex-data-render-7b83794a4acf` 339.984, both
~60 actual Hz. Cap160 culled more props and showed fewer distant structures,
with no meaningful local gain; it was not deployed. Working host orchestration
now includes bounded receipt-chain recovery for a runtime image moved before
an otherwise-clean compressed game failure, including repeated failures;
partial runtime-loop attempts are rejected. It checks only exact ownership
receipts/paths and current attachment, not game data. Focused tests and
independent review passed, including malformed receipts and changing FAT inode
identities; incomplete journals and nested SIGKILL cases remain fail-closed.
The additional ordinary-reuse malformed-receipt guard passed its focused test
in `20261105T072731Z-harness-47a519370257`.

**Compressed Pokitaru sample, 2026-11-05 06:52 UTC:** Same compressed
game/runtime, 45s audio+async combined preset
`20261105T064924Z-device-game-77455f8a87a3` completed at **30.084 FPS /
57.723 actual Game::counter Hz**, gameplay windows 29.9–30.9 FPS; the target
flag was false because a last-three present window was exactly 30.0. P95/max
41.02/221.71 ms, no >250ms interval. Audio stayed active with 17 stable
underruns, no client errors, peak cgroup 558,567,424 B and clean dual-loop,
memory and foreground cleanup. The reusable runtime image moved here from
064208 with zero copied bytes. Earlier Pokitaru 042603 measured 30.386 /
58.706 on a different game build; this comparison is directional only.
Pokitaru needs more headroom, and this starting-area sample is not a whole
planet pass. Active release IDs remain e556b786/7bd66380, backups
20520d11/bcaa9022 and fde761df/85ff8877.

**Compressed game on handheld, 2026-11-05 06:48 UTC:** One same-executable
Rilgar05 30s audio+async/grid-height ON trial
`20261105T064208Z-device-game-5d8920463060` passed at **30.371 FPS / 59.443
actual Game::counter Hz**, late windows 30.1–30.5, p95/max 36.74/46.69 ms,
no >250ms frames. Uncompressed control 053243 was 30.480 / 59.594, one
directional pair. Audio stayed active with 18 stable underruns, no client
errors, both game and runtime loop leases released, memory cleanup passed and
the native menu returned. Runtime image copied zero bytes and was then in this
run. Worker cgroup peak was **570,003,456 B** vs 537,341,952 B in the
uncompressed control: ~31.15 MiB higher, leaving ~56.4 MiB under the
629,145,600-B ceiling in this sample. Do not assume other scenes fit.

Active compressed game release
`e556b786eac0a33ce8bbd38978a1031b201d50b8c4d9e7b78489a9dd616caabb`
is `20261105T063938Z-pack-game-90d3fdd51d35`; uncompressed game backups
20520d11 and bcaa9022 remain. Runtime
`7bd66380422ea8b81ad51b41d25a79c944590cbb67afa530b12be20425fb604b`
is `20261105T064009Z-build-bridge-runtime-27d05c4b5a95/candidate`, with
backups fde761df/85ff8877. The game publication sent 30,170,151 B and wrote
30,328,403 B vs the preceding 81,555,222-B game reconstruction: 51,226,819 B
less logical SD2 writing. Runtime delta sent 13,893 B and wrote 378,637 B.
The compressed candidate uses frozen game 052256, with rejected packed
vertices OFF; no game rebuild or game-data recheck. Normal compressed launch
is proven in this one scene; nested SIGKILL cleanup and whole-game memory/FPS
remain open. A completed failure after the journaled runtime-image move but
before any runtime-loop attempt can recover custody from the exact recorded
chain without copying; incomplete journals or partial loop attempts remain
fail-closed. Never automatically copy or re-extract an image.

**Compressed SD2 game candidate, 2026-11-05 06:39 UTC:** The host-only gzip
image measured 30,326,784 B vs 81,555,222 B uncompressed. Working source now
has a host packer, typed compressed deployment candidate, exact SD2 release
image lock/loop lease, private read-only game mount, deferred zero-copy runtime
image checkout and explicit two-image cleanup acceptance. Initial focused
packaging, path/lock/attachment, mock failure, compressed bootstrap and normal
uncompressed-reuse tests passed. Mount failure keeps the runtime image in its
prior run; a termination after its journaled rename can still quarantine that
image and needs exact guarded recovery. Nested hard-kill watcher timing has not
been established. The same-executable, audio-on Rilgar physical trial is
recorded above. Before that launch, SD2
cleanup `20261105T0635-compressed-retention/cleanup-receipt.json` removed old
game 59c3bbcf and runtime fa99194b and completed runs 050919/053008; current
game/runtime were 20520d11/fde761df, with one backup each bcaa9022/85ff8877,
and the reusable runtime image was in run 053243. Preserve all data/saves.

**Guarded fixed-prop fog experiment, 2026-11-05 05:55 UTC:** A default-off
variant used guarded CPU-selected indices and approximate flat per-triangle
depth fog instead of the fixed-prop LOD/fog-bank shader lookup. Focused
selection and missing-index guard tests passed; a reviewer identified the
LevelStartup-after-PostUpdate gap and the implementation suppressed draws
without selected indices. Same-candidate Rilgar native audio-WAV ON
`20261105T054949Z-vertex-data-render-d94bae95f5d3` measured 367.983 FPS vs
OFF `20261105T055242Z-vertex-data-render-e676f5d3e56b` 369.279; both actual
ticks ~60 Hz. This one pair is neutral, and per-triangle fog could introduce
seams. The experimental source and switch were removed without a device
build or write; its source snapshot is retained in the ON run.

**Packed fixed-prop device result, 2026-11-05 05:35 UTC:** Same-candidate
Rilgar audio+async/grid-height ON, packed ON
`20261105T053008Z-device-game-9deb5daebd65` measured **29.229 FPS / 58.058
actual Hz**, windows 28.3–30.2; OFF
`20261105T053243Z-device-game-a93cb3fe203f` measured **30.480 FPS / 59.594
Hz**, windows 30.3–30.6. Both had stable 18 audio-ring underruns, no client
errors, no cgroup failures and clean teardown. One pair favors OFF by 1.251
FPS (~4.1%); do not promote the experiment. Its source and switches were
removed from the working tree; the test snapshot remains in run 051438.
Active game remains deployed `20520d11daa05e201eea13e67aa7ce2e2736d082ab4a8d24dbfc3c630bef1eb5`
(`20261105T052256Z-build-90d3fdd51d35/candidate`) and runtime
`fde761dfed10253f5375806fab9fe7ed229f7b444601f9bab63306f14f4a5fae`
(`20261105T052233Z-build-bridge-runtime-1203a7885e9e/candidate`); use the
packed option OFF. Prior game backups bcaa9022/59c3bbcf and runtime backups
85ff8877/fa99194b. The reusable image now resides in run 053243; copied
zero image bytes in both runs. Game/runtime wire deltas were 11,955,805/7,130
B and reconstructed 81,555,222/368,003 B on SD2.

**Packed fixed-prop experiment, 2026-11-05 05:22 UTC:** Default-off
`RC_PACKED_FIXED_PROP_VERTICES=1` stores fixed baked-prop UVs as exact signed
1/4096 integers and packs the signed mip bias into unused metadata bits.
Unrepresentable UVs or occupied reserved bits fall back per mesh. Focused
round-trip/guard test passed. Same-candidate Rilgar native audio-WAV 30s ON
`20261105T051438Z-vertex-data-render-66bffd630709` measured 374.392 FPS /
59.999 Hz versus OFF `20261105T051730Z-vertex-data-render-8fb40d5f93b7`
363.678 / ~60 Hz, one directional +2.95% pair. ON packed 42/42 meshes and
both retained 602,109 vertices and 42 draws. Frame-300 board-approach ON
`20261105T051935Z-vertex-data-render-fd18131cf248` and OFF
`20261105T052017Z-vertex-data-render-bd163ad6ff81` had identical 640x480
pixels, a single-view result. Focused device-option harness cases passed;
ARM build and handheld A/B are recorded above. Guarded SD2 cleanup
`20261105T0522-packed-retention/cleanup-receipt.json` removed oldest game
ac6ead06 and runtime f09b2908 plus host-backed runs 042900/050611, retaining
the reusable runtime image in run 050919 and all shared data/saves. Until a
new publication, the single older game/runtime backups are 59c3bbcf/fa99194b.

**Rilgar live water-height on device, 2026-11-05 05:13 UTC:** Same game,
runtime and 192p combined preset (cap200, scene/text trim, fast effects,
simple sea, audio+async ON), 30s ON
`20261105T050611Z-device-game-68f4def33788` measured **30.593 FPS / 60.020
actual Game::counter Hz**; gameplay windows 30.3–30.9. OFF
`20261105T050919Z-device-game-172d3cd63855` measured **30.116 FPS / 59.367
Hz**, windows 29.9–30.4. ON is +0.477 FPS (~1.6%) in one directional pair;
it is not whole-level or repeatability proof. Both completed cleanly, with
no client errors or cgroup failures; audio ring underruns were stable at 18
and 17 respectively. The activation and live-height reuse markers appeared
ON only. The runtime image copied zero bytes and is now in the OFF run.
Active game is `bcaa9022d084f3d02cdce3ddada766537f07c1f6b3764aca46efa064a0d46406`
(`20261105T044925Z-build-5e16be85aef6/candidate`), active runtime is
`85ff8877495447aa157ed9eb30a6c4c96e4703136b8b6014492d2065a4099517`
(`20261105T050116Z-build-bridge-runtime-2fb3749e6c72/candidate`). Game and
runtime wire deltas were 12,400,502/7,105 B; reconstructed SD2 releases
81,552,307/367,822 B. Game backups are 59c3bbcf/ac6ead06 and runtime
fa99194b/f09b2908. The new build's PGO lost 2,400,646 counts in per-frame
`sea_render::draw` and 58,892 in an FxPrim material-key comparison relative
to the prior build; counts are not timings. `spawn_ties_on` remains the
previous startup-only mismatch. The new OFF result is near the prior
30.110/59.454 combined-preset result, but these single samples do not prove
there is no build-related regression.

**Rilgar live water-height experiment, 2026-11-05 04:48 UTC:** Default-off
`RC_GRID_HEIGHT_UNIFORM=1` reuses the liquid grid's horizontal mesh when the
visible blocks are unchanged, while passing the live height to its specialized
vertex shader before clip and fog. The focused grid-reuse test passed. Same
new native binary, 192p combined preset/audio-WAV: ON
`20261105T043637Z-vertex-data-render-5a133010d75b` 224.596 FPS / 59.999
actual Hz, OFF `20261105T044012Z-vertex-data-render-cda975620de5` 220.851 /
60.020; the live-change reuse marker appeared only ON. One directional pair
is not a handheld result. Matched frame-300 close-water captures ON
`20261105T044235Z-vertex-data-render-88be5f66b7e7` and OFF
`20261105T044324Z-vertex-data-render-a4937c412c62` had identical pixels, but
cover one view and water phase only. The much higher earlier local Rilgar
rates were not reproducible under current conditions: old frozen candidate
`20261105T032121Z-vertex-data-render-8426fb24c198/candidate`, with the same
effective settings as the new OFF sample, measured 206.384 FPS / 60.019 Hz
in `20261105T044617Z-vertex-data-render-5abf642d347c`. Reuse this matched
control instead of assuming the old ~362 FPS is comparable. The grid change
was subsequently deployed and measured as recorded above.
Guarded SD2 cleanup `20261105T0448-grid-retention/cleanup-receipt.json`
removed the older game 5f45dc7d and runtime 3c94275c plus six completed,
host-backed runs, preserving the 042900 image, dataset and user content.
Remaining older game/runtime backups are ac6ead06/f09b2908 respectively;
the next published candidate will restore two backups of each kind.

**Umbris combined preset, 2026-11-05 04:33 UTC:** Current game/runtime,
200-unit prop cap, scene-plugin/text trim, fast effects and audio+async ON,
90s `20261105T042900Z-device-game-d063480a2630` passed. Overall 35.677 FPS
includes the intro; after scene return, windows were 32.3–33.0 FPS and
actual Game::counter was 59.421 Hz across the measured window. P95/max
36.71/56.38 ms, no >250ms intervals in this sample. The exact additive
prewarm was ready after 36 frames. Audio loaded, 18 ring underruns stayed
unchanged through sampled ticks and no client errors; cgroup peak 472,788,992
B, failcnt zero and teardown clean. Runtime image copied zero bytes and now
resides in this run. Earlier runs had intermittent ~1s paired pauses, so one
clean sample does not establish that those are fixed, nor a whole-level pass.

**Pokitaru combined preset, 2026-11-05 04:29 UTC:** Current game/runtime,
200-unit prop cap, scene-plugin/text trim, fast effects and audio+async ON,
45s `20261105T042603Z-device-game-fdd060108faa` passed at **30.386 FPS /
58.706 actual Game::counter Hz**; later windows 29.8–31.2 FPS, p95/max
40.60/52.85 ms. Audio ring underruns remained 16 at sampled checkpoints,
no client errors, peak cgroup 516,411,392 B and clean teardown. This is one
starting-area sample with little margin, not a whole-planet guarantee. The
runtime image copied zero bytes; an Umbris run using the same preset follows.

**Targeted cap visuals, 2026-11-05 04:25 UTC:** On the revised frozen native
candidate, identical frame-300 camera/hero captures at the Kalebo rail
(hero 115,264,133; camera 115,256,137 → 115,270,133) passed ON
`20261105T042200Z-vertex-data-render-ad879dd71dae` and OFF
`20261105T042243Z-vertex-data-render-5f8adf69a9f2`. The nearby route remains
visible, but the cap removes a prominent distant triangular mountain.
Rilgar board approach (hero 272,333,74; camera 275,340,79 → 272,333,74)
ON `20261105T042347Z-vertex-data-render-399780605ca1` and OFF
`20261105T042420Z-vertex-data-render-50cee5b8c861` passed and appeared
identical; nearby track/obstacles remained visible. These are fixed local
views with audio-WAV, not moving-camera or whole-level playability proof.

**Rilgar combined preset, 2026-11-05 04:20 UTC:** On the same deployed game
and runtime, cap 200 and scene-plugin trim ON with text trim and fast effects
also ON, audio+async 30s `20261105T041533Z-device-game-c9e4e369e508` passed
at **30.110 FPS / 59.454 actual Game::counter Hz**, post-intro windows
29.9–30.2 FPS, p95/max 36.10/41.28 ms. Text/cap markers present; requested
fast effects reached the client, but no separate activation marker appeared.
Audio underruns rose 19→20, no client errors, peak cgroup 540,065,792 B,
failcnt zero and clean teardown. Runtime image copied zero bytes and now
resides in this run. Compared with cap+scene-trim control 040731 (29.891 /
59.149), the combination is +0.219 FPS / +0.304 Hz; this does not isolate
the two changes and offers little margin. One starting-area run does not
establish 30 FPS across Rilgar or subjective quality/audio reliability.

**200-unit static-prop cap on handheld, 2026-11-05 04:14 UTC:** Same revised
game/runtime, 192p Minimal and audio+async, Kalebo16 cap ON
`20261105T040200Z-device-game-e9271e2a1b4b` passed at **30.231 FPS / 58.996
actual Game::counter Hz**, late windows 30.1–30.5 FPS; OFF
`20261105T040448Z-device-game-041d744504f6` passed at 29.201 / 57.836,
late 28.9–29.5. Both had no >250ms intervals, audio ring underruns stable
at 15/17, no client errors, failcnt zero and clean teardown. ON selected
193,827 world indices vs 224,391 OFF, 81 batches both. This is one
starting-area pair with a noticeable distant-mountain loss, not proof of
whole-planet 30 FPS or acceptable visuals everywhere.

Rilgar05 cap ON `20261105T040731Z-device-game-991e433084b4` passed at
29.891 FPS / 59.149 actual Hz, late 29.8–30.1, versus OFF
`20261105T041039Z-device-game-657016bc4985` 29.765 / 58.597, late 29.7–29.8.
The +0.126 FPS is a small directional difference and still below target.
ON/OFF selected 158,568/169,932 indices (43 batches each); audio underruns
18/16 stable, no client errors, failcnt zero, no >250ms intervals and clean
teardown. All four runs copied zero runtime-image bytes; the image now resides
in the Rilgar OFF run. Retain the targeted motion/camera quality checks below.

Delta runtime `fa99194b73ac0d63a0888f938c3e24bd8db06e86868d27652f480498995b5ab5`
transferred 7,074 B / reconstructed 367,669 B; game
`59c3bbcfb8c7910bd4e97fb64e86726110e3366e254637387d7d76865f9ed7d0`
transferred 11,177,502 B / reconstructed 81,563,243 B. Active game candidate
`20261105T035340Z-build-21ab0a48dfd2/candidate`, runtime candidate
`20261105T034358Z-build-bridge-runtime-3074a6c6cb92/candidate`; previous
game backups ac6ead06/5f45dc7d, runtime backups 3c94275c/f09b2908.

**Setup-only tie cap and PGO, 2026-11-05 04:00 UTC:** The first cap put a
branch in the per-frame tie update and PGO build
`20261105T033710Z-build-d0b798126766` discarded 12,939,481 profile counts in
`update_tie_lods`; it was not deployed. The revised cap adjusts immutable
per-instance distances once in `TieLodState::new`, adding two outward ULPs to
preserve spheres touching the boundary; `record` and `update_tie_lods` are
unchanged. The focused boundary test passed. Same-binary Kalebo16 native
audio-WAV ON `20261105T034836Z-vertex-data-render-4de84e5a05c3` measured
350.30 FPS / 59.9998 actual Hz and 193,827 indices vs OFF
`20261105T035202Z-vertex-data-render-94a914d9a102` 329.26 / 59.9993 and 224,391
indices. Both passed; one pair is directional and the ON screenshot visibly
omits a distant triangular mountain. PGO game build
`20261105T035340Z-build-21ab0a48dfd2/candidate` passed with no mismatch in
`update_tie_lods`, but lost 17,976,538 profile counts in startup-only
`spawn_ties_on`; counts are not times. Since the frame path is intact, the
game is selected for device A/B, not assumed fast. Matching runtime candidate
`20261105T034358Z-build-bridge-runtime-3074a6c6cb92/candidate` is reusable.
Cleanup `20261105T033710-tie-cap-retention/cleanup-receipt.json` already
removed oldest named releases/runs, preserving the image in run 025221.

**Audio wall-occlusion local experiment, 2026-11-05 03:27 UTC:**
An opt-in variant retained sound, music, mixing and gameplay collision but
omitted sound-only wall-occlusion rays. A focused synthetic blocked-wall test
passed for sound command identity/lifecycle and RNG equality (allowing volume
changes), as did the existing one-shot/loop PCM test. Same-binary Kalebo16
audio-WAV ON `20261105T032121Z-vertex-data-render-8426fb24c198` measured
324.844 FPS / 59.996 actual Hz versus OFF
`20261105T032446Z-vertex-data-render-9f764d05ae09` 323.663 / 59.999. Both
passed with non-silent WAVs; +0.36% is directional, and no speaker/audio
quality acceptance or handheld gain is established. The option and temporary
test were removed from active source rather than adopting the loss of wall
occlusion; its source is retained in the ON run archive. Tie cap was OFF.

**Distant static props local quality screen, 2026-11-05 03:19 UTC:** An
opt-in 200-unit view-depth cap omits a static prop only when its entire finite
bounding sphere is beyond the cap; collision and mobys are unchanged. A
focused boundary test passed. Same-binary native Kalebo16 192p/audio-WAV 30s
ON `20261105T031310Z-vertex-data-render-2f24624fea82` measured 335.527 FPS /
59.999 actual Hz versus OFF
`20261105T031647Z-vertex-data-render-4dd84d6b29b6` 328.654 / 59.998.
Both passed; selected world indices were 193,827 vs 224,391, ~13.6% fewer.
The ON screenshot retained main structures but visibly omitted some distant
skyline spires; both captures were coherent. This is a ~2.1% directional
native result, not a device gain or whole-level playability proof. The option
is default-off; evaluate other camera positions and levels before promotion.

Further same-candidate screens used the frozen audio experiment's binary with
its audio option OFF. Kalebo cap 250
`20261105T032709Z-vertex-data-render-6e5713aec499` measured 328.379 FPS /
59.996 Hz and 215,319 indices; cap 300
`20261105T032933Z-vertex-data-render-7d0b81408f1d` 328.151 / 59.997 and
216,453 indices; uncapped
`20261105T032446Z-vertex-data-render-9f764d05ae09` 323.663 / 59.999 and
224,391 indices. Captures were coherent but the skyline still lost some
distant structures at 250/300. Rilgar cap 200
`20261105T033104Z-vertex-data-render-3af3d8314bc9` measured 367.86 FPS /
59.999 Hz and 158,568 indices vs uncapped
`20261105T033343Z-vertex-data-render-c9206c18803b` 362.43 / 59.999 and
169,932. Both audio-WAV runs passed and screenshots looked similar, though
the gameplay frame differed. These are directional native samples only; a
200-unit physical A/B on both slow planets is the next candidate.
Before calling the cutoff playable, check a Kalebo spawn camera turn toward
the disappearing spires and the long-rail approach (documented mount
115,264,133), plus Rilgar's board approach 272,333,74 and a brief jump.
Look for popping and missing navigational geometry; unchanged collision is not
proof that the visual tradeoff is acceptable.

**Reusable SD2 retention guard, 2026-11-05 03:11 UTC:**
`tools/handheld/guarded_retention.py` consolidates the established single-pass
SD2/idle-frontend/owned-worker/loop checks and deletes only explicitly named
lab release or run directories. It accepts implicit executable RW vfat,
recognizes BusyBox SSH shell transport, rejects nested mounts overlapping a
target, and includes completed paths in a partial-failure receipt. It is
streamed over pinned SSH and is not copied to SD2. Focused offline harness
`20261105T031808Z-harness-f714872bef2c` passed including BusyBox
recognition. Its first device cleanup passed while the ARM build ran; receipt
`20261105T033710-tie-cap-retention/cleanup-receipt.json` records the two
specified obsolete releases and two run directories removed. See the Kerwan
loop for usage and retained-image
selection; do not use it to recheck dataset contents.

**Rejected-bound cache screen, 2026-11-05 03:03 UTC:** An opt-in, per-query
16-entry cache reused only identical raw-bit moby bounding-sphere rejections,
preserving source reads and stamp/pose order. Three focused tests passed,
including mutable far→same far→near bounds and posed actors. Same-binary
native Kalebo16 audio-WAV 30s ON
`20261105T025714Z-vertex-data-render-d16752c4d9e2` measured 327.387 FPS /
59.998 actual Hz versus OFF
`20261105T030034Z-vertex-data-render-0ed22d9fabf7` 330.994 / 59.999; p95
4.842/4.843 ms. Both passed and ON was ~1.09% slower; the OFF branch also
contains cache-selection overhead, so neither rate is a clean comparison to
older binaries. No handheld deployment is justified. The temporary source
and focused tests were removed from active source and remain in the ON run's
source archive. No collision census or profiler ran.

**Text-system trim on Kalebo, 2026-11-05 02:54 UTC:** Same deployed game,
new runtime, scene-plugin trim ON and audio+async ON in both, 30s text-trim
ON `20261105T024937Z-device-game-388a5c93724b` measured 29.629 FPS / 58.258
actual Game::counter Hz versus OFF
`20261105T025221Z-device-game-896d71a1a672` 29.490 / 58.613. Both passed,
with 14/16 stable audio-ring underruns and no client errors; peak cgroup
528,838,656/523,038,720 B and clean teardown. The +0.14 FPS direction with
lower actual tick rate does not establish a reliable gain or >30 pass. This
is a starting-area sample; text trim remains default-off and full menu
compatibility has not been established. Zero runtime-image bytes were copied;
the OFF run now holds the reusable image.

Guarded cleanup `20261105T024244Z-trim-text-retention/cleanup-receipt.json`
removed the named oldest runtime release and four host-backed runs. A first
guard wrongly required an explicit `exec` mount option and removed nothing;
the established guard accepts RW without `noexec`. Runtime delta
`20261105T024849Z-deploy-a6e3b50b18d5` published
`3c94275c4c8bbe7fa90d082e06e33816280e04eb02e3974a6c9d2ddcc669f592`
(7,030 B wire, 367,541 B reconstructed). Its host candidate is
`20261105T024244Z-build-bridge-runtime-0990d1327c86/candidate`. No game
executable was rebuilt or rewritten; game release remains ac6ead06 and its
candidate is recorded below. Runtime backups f09b2908/e0723c3a remain.

**Static publication overlap screen, 2026-11-05 02:35 UTC:** A default-off
native experiment overlapped the animation-state part of static publication
with visual record publication in one scoped worker, joining before ordered
class updates and downstream consumers. A focused fixture-backed test of
animation/class update commutation passed; an Astra review identified a
single-worker nested-pool starvation risk, addressed for the screen by
allowing the waiting scope to tick the global executor. Same-binary Kalebo16
192p/audio-WAV 30s ON `20261105T023023Z-vertex-data-render-6e00889d908d`
was 311.745 FPS / 59.996 actual Hz versus OFF
`20261105T023305Z-vertex-data-render-65bb9298711e` 314.396 / 59.993.
Both passed with clean logs; ON was ~0.84% slower, so no device build or
write is justified by this screen. Experimental source is preserved in the
ON run's source archive and removed from active source.

**Late pipeline trims and scene plugins on hardware, 2026-11-05 02:27
UTC:** Same new binary/runtime, audio-on Umbris07 90s deferred-trim ON
`20261105T021402Z-device-game-14d62a2e4b40` passed at 33.610 intro-mixed
FPS / 57.168 actual Game::counter Hz. Late preparation/ready-batch deferral
markers appeared, but two intervals still lasted 972.163/1024.912 ms;
memory peak 432,238,592 B. OFF
`20261105T021801Z-device-game-0f07e2d39959` passed at 34.366 / 59.101,
max 73.047 ms, peak 463,257,600 B. The triggering late actor/atlas event
did not appear in OFF, so this pair does not isolate the cause; deferral is
not a demonstrated fix and remains default-off. Audio on both, no client
errors, ring underruns stabilized at 20/21, no failcnt and clean teardown.

Same new binary/runtime Kalebo16 30s scene-plugin trim ON
`20261105T022128Z-device-game-fda3871b3286` passed at 29.430 FPS / 58.327
actual ticks/s versus OFF `20261105T022352Z-device-game-b251ee982525`
29.250 / 57.933. This single pair's +0.18 FPS is directional, below target;
plugin and audio switches reached the client. Audio underruns 16/15 stable,
no client errors, peaks 510,185,472/520,114,176 B, no failcnt and clean
teardown. Runtime image copies were zero in all four runs; image now resides
in the OFF Kalebo run. These are starting-area samples, not full-level proof.

The exact cleanup receipt `20261105T020522Z-scene-plugin-retention/cleanup-receipt.json`
removed two oldest backups and two host-backed runs while the ARM build ran.
Runtime delta `20261105T021304Z-deploy-7e3f7ebd8075` published
`f09b29089542cb3d4387e10f15856d4913500c01fd857938ae346ecd9a6f1480`
(7,018 B transferred); game delta `20261105T021315Z-deploy-b998ef15b438`
published `ac6ead06fe39fdd400afb11f2fa343f2aedc67fbde14c119bf142a9f9159235a`
(12,106,033 B transferred). Game backups 5f45dc7d/7c505e17, runtime backups
e0723c3a/3047bf0b retained. Current ARM candidate is
`20261105T020522Z-build-15ed7f369fed/candidate`; current runtime candidate is
`20261105T021134Z-build-bridge-runtime-560723b52a35/candidate`.

**Scene-plugin trim local screen, 2026-11-05 02:01 UTC:** Opt-in
`RC_TRIM_UNUSED_SCENE_PLUGINS=1` removes Bevy animation, GLTF, scene and
world-serialization plugins; PBR remains with GLTF integration disabled.
Kalebo16 same-binary native audio-WAV 30s ON
`20261105T015747Z-vertex-data-render-73a325d3f2a2` measured 329.201 FPS /
59.994 actual Hz versus OFF
`20261105T020043Z-vertex-data-render-e7e2d266a09d` 321.423 / 59.998. Both
passed, with coherent captures; native had no audio device, so no speaker
claim. The ~2.4% result is directional and needs a hardware A/B; menu and
transition compatibility remain unproven. It is default-off. A later source
candidate combines this option with the separate default-off late heap-trim
experiment to avoid repeated large SD2 deployments.

**Umbris bolt-sharing hardware comparison, 2026-11-05 01:54 UTC:** Same
game/runtime, audio-on 90s ON `20261105T014721Z-device-game-b81ae7f6a3af`
and OFF `20261105T015059Z-device-game-869be90ec3f4` both passed. ON/OFF
were 33.607/33.616 intro-mixed FPS, 57.194/57.112 actual Game::counter Hz,
and 29.708/29.692 mean across 12 post-scene windows. ON proved class-13
dynamic use of the shared static mesh/image; nevertheless its two longest
intervals were 995.810/972.635 ms, versus 1013.771/979.247 ms OFF. Both
still have the paired pause; sharing did not establish a performance fix.
Audio+async enabled, no client/Rodio error; ring underruns grew to 21 in
both, and sampled class-sound slots were inactive. Peak cgroup 436.9/437.4
MiB; clean teardown; the reusable runtime image moved from ON to OFF with
zero copied bytes. This is a starting-area sample, not all of Umbris.

Cleanup receipt `20261105T014441Z-umbris-seed-retention/cleanup-receipt.json`
records removal of two oldest backups and five host-backed run directories,
with SD2/idle checks; the prior false busy guard is explained in the Kerwan
loop. Runtime delta `20261105T014619Z-deploy-4b0da623fb53` published release
`e0723c3a625cfac2e3ded92a38da9e81b08c1879192c3302fa6cd0b5563744dd`,
6,949 B transferred. Game delta `20261105T014637Z-deploy-4150d64b6288`
published `5f45dc7d84673e8bf62920e97fb60a5f26d463ba7b895848f98a45f3466ab623`,
12,232,470 B transferred / 81,549,147 B reconstructed on SD2. Game backups
7c505e17/5f8bdca5 and runtime backups 3047bf0b/5cb5e278 remain.

Plausible next stall lead: `heap_reclaim.rs` synchronously calls
`malloc_trim(0)` both before and after each new pipeline batch, and global
pipeline readiness also forces retained HUD redraws. This shared trigger may
explain a HUD burst without making HUD itself causal; neither the trims nor
pipeline compilation are established as the cause. The default-off ON/OFF
option retains reclamation through the first fully-ready pipeline batch and
the existing memory limit, but later startup batches can still be deferred;
compare peak memory explicitly in a bounded run.

**Umbris shared bolt assets, 2026-11-05 01:28 UTC:** Default-off local
`RC_SEED_UMBRIS_BOLT_PARTS=1` shares the current level's already-loaded
static-high class-13 meshes and images with its dynamic cache, while keeping
dynamic materials and instance buffers separate. A vacancy check preserves
the normal first-use path when sharing is unavailable. Native 75s screen
`20261105T012516Z-vertex-data-render-0f3ec4aa01b1` passed with audio WAV and
a coherent capture. It logged seeding and, after scene return, a dynamic
high slot using those same mesh/image handles; no later texture-array
creation was logged. 355.71 FPS / 59.600 actual ticks/s is a native-only
result. This proves reuse, not that the physical stalls were caused by the
duplicate array or that dynamic pipelines are ready. The later physical A/B
above found no meaningful FPS or pause improvement. The option remains
default-off and is not a demonstrated stutter fix.

**Pokitaru retry, 2026-11-05 01:24 UTC:** After the user restored SSH,
audio-on run `20261105T012204Z-device-game-53818c7bce1f` passed with the
existing game/runtime, gizmo disable and postprocess trim enabled. It measured
30.19 FPS / 58.43 actual Game::counter ticks/s over 45s; later windows were
30.0–31.1 FPS, with p95/max frame times 39.74/233.72 ms. No client errors;
18 audio ring underruns remained unchanged at the sampled checkpoints. The
client/controller and foreground/loop/memory cleanup passed. Peak cgroup
481,083,392 B. The runtime image was reused with zero copied bytes; this run
now holds the reusable image. This single starting-area sample has little
headroom and is not evidence that all of Pokitaru sustains over 30 FPS.

**Umbris late-atlas identity, 2026-11-05 01:18 UTC:** One local 75s
identity-only screen `20261105T011330Z-vertex-data-render-43980018b0f0`
passed with audio-WAV capture. After scene return, exactly one actor atlas
was built: class 13, `slot-high` route, immediately after the two-texture,
two-layer 174,760-byte array log. Earlier in the run the same class had a
separate static-high atlas. Class 13 is the bolt; `show_slot` is used by the
gameplay dynamic cache and afterimage cache, whose only owners are Ratchet
and the wrench. This makes the gameplay dynamic cache a strong owner
candidate, not direct proof. A matching-size late atlas appeared in the
current physical Umbris pause window, but this is correlation, not proof
that atlas creation or any associated GPU preparation caused the pause.
Do not conflate the separately observed arrays-OFF stalls at other times.
The local 348.69 FPS is not a device result. Temporary identity logging is
saved under `work/handheld/20261105T0118-atlas-owner-screen/` and removed
from active source; no device write or new timing profiler was used.

**Combined candidate on Umbris, 2026-11-05 01:08 UTC:** Audio-on 90s
`20261105T010152Z-device-game-8f557c2e8795` passed with gizmo disable,
postprocess trim, async pipelines and additive prewarm active. Overall
intro-mixed FPS 33.476 / 57.408 actual Game::counter Hz; after the logged
scene return, 12 windows were 30.3, 30.8, 30.9, 30.9, 30.7, 30.9, 30.6,
18.7, 30.6, 30.5, 30.2 and 30.7 FPS. Two consecutive intervals were
972.06 / 957.81 ms in the HAL window ending 01:04:26.943, roughly 35–42 s
after the untimestamped scene return based on surrounding log windows. An
earlier 26.8 s estimate incorrectly included warmup windows. Thus pauses remain; do
not call this a sustained >30 pass. Audio assets loaded and async mode was
on, with 1–2 SPU voices but no class-sound slots active in sampled log rows;
audibility was not established for this run. Ring underruns rose 18→20,
client error audit was empty; peak cgroup 481,034,240 B and cleanup clean.
Runtime image was reused with zero bytes copied and is now in this run.

**Combined candidate on Rilgar and Pokitaru, 2026-11-05 01:01 UTC:** Existing
001953 game / 002640 runtime, gizmo disable and postprocess trim ON, audio
and async on, no new deploy: Rilgar05 30s
`20261105T005251Z-device-game-9ebdbef9a649` passed at 29.412 FPS / 58.124
actual ticks/s, late windows 29.3–29.5 FPS, p95/max 36.74/41.87 ms. Audio
loaded, 17 ring underruns unchanged after the first checkpoint, no client
errors; peak 534,667,264 B, clean teardown, image copied zero bytes. The prior
different-binary gizmo-only sample was 29.448 / 58.197: no demonstrated gain
on this pair.

Pokitaru11 45s `20261105T005647Z-device-game-3ce4b749f6bc` measured 30.603
FPS / 57.563 actual ticks/s, post-startup windows 30.1–31.6 FPS and max frame
51.78 ms. Audio was enabled, with 15 ring underruns stable at logged samples;
after `performance complete` the client logged a Rodio device buffer
underrun/overrun ERROR. The host lane FAILED and must not be presented as a
clean audio pass, despite a coherent capture, no >250 ms frames, successful
client/controller/foreground/loop/memory cleanup and image copied zero bytes.
The device-side result and controller both passed; the run now holds the
reusable runtime image. The previous different-binary gizmo-only sample was
29.943 / 57.709, a directional comparison only. No automatic retry.

**Sky-view opportunity bound, 2026-11-05 00:50 UTC:** A local-only option
disabled the sky camera while retaining sky/star simulation, restored the
main colour/depth clears and deliberately displayed the level's flat
background. Same-binary native Kalebo16, audio-WAV: sky-view disabled ON
`20261105T004438Z-vertex-data-render-041c96b1ab1e` 349.47 FPS / 59.9999 Hz;
normal sky OFF `20261105T004721Z-vertex-data-render-147a2265238a` 342.67 /
59.9955. Both passed with coherent captures and WAVs. The ~1.98% directional
upper bound removes all sky drawing, so it overstates what a playable merge
could recover; the old physical sky batching comparison was neutral. No sky
merge or device claim is justified by this alone. A real merge would also
need early transparent-phase ordering, correct clears/MSAA and fallback for
travel, title, flight and Visibomb views. Experiment files are preserved under
`work/handheld/20261105T0050-sky-view-bound/`, removed from active source.

**Postprocess candidate physical result, 2026-11-05 00:43 UTC:** The local
Kalebo16 same-binary audio-WAV screen, postprocess trim ON
`20261105T001157Z-vertex-data-render-f5ad8b32707a`, measured 321.95 FPS /
59.997 actual Hz; OFF `20261105T001511Z-vertex-data-render-0ad547106300`
measured 308.95 / 59.996. ON logged activation, both passed with coherent
captures. Focused native run `20261105T001723Z-vertex-data-render-af0ef6cba71c`
successfully switched to 4× MSAA with the trim active; HUD text capture
`20261105T004249Z-vertex-data-render-1e89b17705b8` was coherent. These do
not establish all menus or every graphics configuration.

`20261105T0025-postprocess-retention/cleanup-receipt.txt` records removing
two old backups and four host-backed lab runs, preserving the 233230 runtime
image. An initial cleanup attempt removed nothing because the menu process's
comm was `muxapp`; the corrected single guard confirmed its exact frontend
identity and idle state. Runtime delta `20261105T003449Z-deploy-4fe0a8372f11`
published `3047bf0b8e2d8169db647e88902e8c48e95ff7840ca057deaa963460364f0405`
(6,898 B sent, 366,902 B reconstructed). Game delta
`20261105T003505Z-deploy-042266f21098` published
`7c505e17421c2a84a39d1fbb3e13c0b3f2b29172b7e18048d153ceb8e86ff24c`
(10,101,484 B sent, 81,536,091 B reconstructed). Tmpfs stages cleaned; game
backups 5f8bdca5/2ad2c50d and runtime backups 5cb5e278/16aa0028 retained.

Same new binary/runtime Kalebo16 audio-on 30s, gizmo disable ON for both:
postprocess trim ON `20261105T003610Z-device-game-9c080d2d814e` 29.096 FPS /
58.058 actual Hz, late 28.9–29.4; OFF
`20261105T003848Z-device-game-a62636be6642` 28.839 / 57.446, late 28.6–29.0.
ON marker appeared, OFF absent; audio active, 15 ring underruns each, no client
errors or >250 ms intervals, clean teardown and zero runtime-image copies. The
one-pair ~0.26 FPS gain is directional; >30 FPS is still unmet. Both used the
new `benchmark_command.py --run` preset successfully. The OFF run now holds
the reusable runtime image. In source only, postprocess trimming is now the
AArch64 Linux vertex-data-textures default with explicit `0` override; the
deployed game remains the prior opt-in candidate. Text trim remains opt-in
and native-only.

**Distant spark-size local screen, 2026-11-05 00:11 UTC:** An experimental
Umbris-only visual hold retained a distant additive child spark's size for at
most one tick, with matching prior key/counter/timer, first-use, near-camera,
exceptional and terminal-smoke guards. Two focused behavior tests and the
existing curve-equivalence test passed. Same-binary native Umbris07 audio-WAV
65s, hold ON `20261105T000432Z-vertex-data-render-5323bf165f4a` measured
354.305 FPS / 59.643 actual Hz; OFF
`20261105T000820Z-vertex-data-render-571ed7f92abb` 351.822 / 59.645. ON
activation marker appeared, both captures were coherent, no >250 ms intervals,
and log audits passed. The ~0.7% native difference is directional; the OFF
path also carried experimental stamp bookkeeping, so the comparison may
overstate benefit versus the original code. Culling/FLAG_DRAWN could differ
visually. Full experiment files are under
`work/handheld/20261105T0013-spark-size-screen/`; the experiment was removed
from active source without an ARM build or SD2 write.

**Unused-text local screen and benchmark launch preset, 2026-11-04 23:51
UTC:** Default-off `RC_TRIM_UNUSED_TEXT=1` removes 11 public Bevy PostUpdate
text/editing systems while retaining Bevy text resources, UI layout and
ReRAC's own glyph renderer. Same-binary Kalebo16 native audio-WAV screen,
gizmo-disable ON: text-trim ON
`20261104T234435Z-vertex-data-render-16c97b704fab` 314.18 FPS / 59.996 Hz;
OFF `20261104T234754Z-vertex-data-render-15ca3ab4ffa3` 311.90 / 59.999.
Both passed with coherent screenshots and audio captures; ON confirmed 11
removed systems. The ~0.7% native difference is directional and no handheld
gain or menu compatibility is established. Do not publish another 81 MB
game just for this small screen; batch with a stronger candidate. The option
is currently native-screen-only and default off.

`benchmark_command.py --run` now launches its existing prepared plan in
`rerac-handheld-device` with the repository working directory, avoiding another
wrong-container runtime-mount failure. It forwards only named SSH/image
environment variables by name; credentials are not printed or put in argv.
The focused launch-envelope harness passed in
`20261104T235050Z-harness-326122b81ee2`.

**Collision pose-touch screen, 2026-11-04 23:43 UTC:** A default-off local
experiment avoided cloning an entire pose-cache slot when the empty-focus
collision path needs only its lookup/replacement side effects. Direct edge
cases and the existing whole-cache equivalence test passed with the option
enabled. Kalebo16 native ON run
`20261104T233829Z-vertex-data-render-eef2159d4173` passed, but the path's
one-shot activation marker was absent; its 311.23 FPS cannot measure this
change. No OFF control, ARM build or SD2 write was performed. Full experiment
files are saved under `work/handheld/20261104T2344-pose-touch-screen/` and
removed from active source. Revisit only with evidence the path activates in a
relevant scene.

**Gizmo candidate physical results, 2026-11-04 23:37 UTC:** The exact-path
cleanup receipt `20261104T2318-gizmo-retention/cleanup-receipt.json` removed
the two old backups and eight host-backed run directories (one planned run
was already absent), preserving the current reusable image and user data.
Runtime delta `20261104T231947Z-deploy-2dbb64004c30` published
`5cb5e278ded4b83375b4e6ab598992c8036a131fc04cd989ef6483117709927d`,
transferring 6,822 B and reconstructing 366,688 B. Game delta
`20261104T232003Z-deploy-36db18ac75eb` published
`5f8bdca5d9caf64f4f3a0c8d425445d0d8e859b3df8720880952a3f9f6385e2a`,
transferring 11,595,836 B and reconstructing 81,508,315 B. Both temporary
stages used tmpfs and were removed. The preserved game backups are 2ad2c50d
and aa6d2a4a; runtime backups 16aa0028 and 8cd365c3.

Same new binary/runtime, Kalebo16 30s with audio/async: disable_gizmos ON
`20261104T232320Z-device-game-a6bd357125e2` measured 29.068 FPS / 57.869
actual ticks/s, final windows 28.8–29.3 FPS; OFF
`20261104T232600Z-device-game-1216f2fffea2` measured 28.670 / 57.007,
final windows 28.4–28.8 FPS. The ON marker was present, OFF absent, audio
active, no client errors or >250 ms intervals, 16/17 stable ring underruns,
and both lanes/cleanup passed with zero image-copy bytes. One pair indicates
~+0.40 FPS directionally, not a >30 result. The initial
`20261104T232224Z-device-game-2c5b29ea4e48` attempt failed before device
launch because it used a container without `/runtime`; the successful pair
used `rerac-handheld-device`.

Separate ON samples, audio/async and no runtime-image copy: Rilgar05 30s
`20261104T232949Z-device-game-aa9e4e826e93` passed at 29.448 FPS / 58.197
Hz, late 29.4–29.5, peak 540,618,752 B, audio ring underruns 19→21;
Pokitaru11 45s `20261104T233230Z-device-game-08a6c8d87fdb` passed at 29.943
FPS / 57.709 Hz, late 29.8–30.4, peak 521,818,112 B, 16 underruns. Both
logged the ON marker, had no client errors or >250 ms intervals and cleaned
up. These are separate starting-area measurements, not matched controls or
whole-level results. The 233230 run now holds the reusable runtime image.
The measured gizmo change has since been made the AArch64 Linux
`vertex-data-textures` default in source, with an explicit `RC_DISABLE_GIZMOS=0`
override; the deployed game is still the earlier opt-in candidate. The >30 FPS
goal remains open.

**Gizmo-plugin candidate, 2026-11-04 23:17 UTC:** Experimental default-off
`RC_DISABLE_GIZMOS=1` removes unused Bevy GizmoPlugin and GizmoRenderPlugin
before they build. LightPlugin separately registers a light gizmo group, so
`GizmoAsset` is initialized for its remaining maintenance systems. No current
ReRAC source uses gizmo drawing. The initial local attempt without that asset
resource failed on a missing Bevy resource and its control was not run.
Corrected same-binary native Kalebo16 30s, audio-WAV/async and async pipelines:
disable_gizmos ON `20261104T230159Z-vertex-data-render-a11c0553c503` 317.50
FPS / 60.000 actual Hz; OFF `20261104T230442Z-vertex-data-render-b9f8848affb1`
301.26 FPS / 59.999 Hz. ON emitted its marker; both lanes passed with coherent
screenshots and WAV captures, though the host had no live audio device. This
single +5.4% directional native comparison is not handheld evidence.

The boolean is forwarded and checked through the handheld runtime, with three
focused client/device/replay harness filters passing. PGO ARM game candidate
`20261104T230847Z-build-7c8250276172/candidate` and runtime candidate
`20261104T231522Z-build-bridge-runtime-9a6ae1bc6661/candidate` passed builds.
All 14 profile mismatch discarded-count totals match the previous 170544 build,
including the same pre-existing display-blend mismatches; these are profile
counts, not time. No new candidate has been deployed or tested on the device.
Next: keep game/runtime current + at most two backups on SD2, preserve the
reusable image from 223447, delta-deploy once, and compare Kalebo16 audio-on
with gizmos disabled versus enabled using the same new binary and runtime.

**ARM synthetic static-key SIMD gate, 2026-11-04 22:55 UTC:** A standalone
synthetic benchmark using the current `Moby` type, a separately compiled
`StaticRenderKey`, AArch64 Cortex-A53 release and the real handheld compared
the scalar check with a bitwise NEON row comparison; it used no game data or
game process. Six alternating pairs at 2,048 records averaged 126.689 ns per
record scalar versus 117.198 ns NEON; at 16,384 records, 686.619 vs 669.714
ns. The synthetic layout reported Moby 312, key 88, Option key 92 bytes;
the frozen release's private type layout was not present in its DWARF and
cannot be inferred solely from this separate compilation. All constructed
record results matched. The microbenchmark has no gameplay/PGO context; at
1,500 comparisons the measured per-record differences suggest only roughly
14–25 microseconds for this synthetic workload, not a claimed frame-time gain.
No game change or release deploy is justified by this alone. Build and result
artifacts are under `work/handheld/20261104T2248-neon-static-gate/`; the
701,248-byte executable ran once from a guarded /run tmpfs directory, which
was removed. Device RW SD2, idle foreground and tmpfs guards passed; no SD2
write occurred. An initial attempt used the wrong container and failed before
device access because it lacked the ARM target; the successful build used
`rerac-handheld-device`. The device execution took 78.7 seconds, so shorten
future synthetic screens when a smaller sample is sufficient.

**Archived static-matcher comparison clarified, 2026-11-04 22:38 UTC:** In
the 081132/081341 local Kalebo pair, the render commands show the fixed-index
switch OFF at 314.610 FPS and ON at 308.660 FPS, respectively. The earlier
entry gave the numbers without option labels. The fixed-index version was
slower in that native sample; do not treat it as a +1.9% gain or deploy it on
that basis.

**Current-build Orxon10 audio-on sample, 2026-11-04 22:37 UTC:** Existing
170544 game / 194337 runtime, Rilgar baseline settings, serial poses, audio
and async, 192p Minimal, 30s
`20261104T223447Z-device-game-e90b654860dc` passed at 36.018 FPS / 59.975
actual Game::counter Hz. Startup windows were 2.9 and 10.4 FPS, followed by
35.9, 36.2, 36.1, 36.2, 36.1 and 35.7 FPS. p95 33.20 ms, maximum 54.38 ms;
no intervals exceeded 250 ms. Audio was active with 16 stable ring underruns
at ticks 601/1201/1801 and no client/rodio errors. Level10 loaded; peak
cgroup 485,629,952 / 629,145,600 B, and controller, native handoff,
foreground, loop and memory cleanup passed. The existing runtime image was
reused from run 221308 with zero bytes copied. This is one starting-area
sample, not a whole-level result. No game data recheck or release deploy.

**Kalebo animation-payload gate, 2026-11-04 22:34 UTC:** Local count-only
screen `20261104T223117Z-vertex-data-render-7b26db67da91` passed. At one
palette evaluation, skip-advance instances totaled 1,500; 26 had nonempty
modifiers (2,592 bytes), and one had a snapshot. Of these, 1,492 were not
current palette consumers, including 25 modified instances (2,544 bytes)
and the snapshot. This is a single local instant, not a timing or proof that
all inactive payloads are safe to defer: attachment consumers need protection,
and visibility/reveal ordering matters. Most instances carry no payload, so
the count does not support a broad delayed-copy rewrite on its own. The
temporary one-shot instrumentation was removed; no game deployment or data
verification occurred.

**Rilgar texture-cache gate and connection retry, 2026-11-04 22:25 UTC:**
SSH to 192.0.2.6 succeeded again. Local Rilgar05 probe
`20261104T222339Z-vertex-data-render-dadc285ba106` passed and reported
`GridAnim { tex: 43, frames: 16, period: 15 }`, 16 loaded frames, four-tick
publication. That gives 60 nominal phases at fixed four-tick intervals, so a
16-entry exact-image cache would churn; actual publication cadence and f32
rounding can produce additional distinct keys. No cache was implemented or
device write performed. The temporary probe and its forwarding were removed.

**Native handoff JSON race, 2026-11-04 22:20 UTC:** The app-exit receipt is
created before its JSON write finishes, while the observer previously parsed as
soon as the file appeared. `wait_for_complete_json` now tolerates an incomplete
write briefly within the existing deadline, while retaining malformed receipt
errors. Focused exit-receipt and graphics handoff harness cases passed. This is
a plausible cause of the earlier Aridia JSON decode error, not proof of it.

**Batalia additive prewarm comparison, 2026-11-04 22:17 UTC:** Same 170544
game/194337 runtime and 220612 Batalia08 settings, except additive moby
prewarm ON, 60s `20261104T221308Z-device-game-0f3c5eb0d6d7` passed at
intro-mixed 35.202 FPS / 57.242 actual Game::counter Hz. The exact main-view
additive pipeline was ready after 18 frames. Nevertheless two 971.79/975.86 ms
intervals ended at 30.413/31.389s, close to the OFF run's 970.76/962.92 ms
at 30.538/31.501s; both appear shortly after scene return by tick progression,
without an exact scene timestamp proving causality. Final gameplay windows
were 34.6–35.1 FPS. Audio active, ring underruns 15→17, no client errors,
peak cgroup 473,636,864 / 629,145,600 B, coherent screenshot, native
handoff/teardown clean, image copied zero bytes. This prewarm did not resolve
the paired pauses. It does not warm particle shaders or every actor pass.

**Batalia08 audio-on baseline and runtime-image recovery, 2026-11-04 22:10
UTC:** Aridia's 215546 native UI-handoff failure left the 55,398,400-byte
runtime image detached with clean controller/loop/foreground/memory receipts;
a fresh read-only inspection found muxfrontend running. The initial Batalia
attempt `20261104T220014Z-device-game-f57e5ef05be8` failed before game launch
because the existing reuse rule rejected that handoff failure and refused a
new image copy. `presentation_run.py` now permits reuse for that exact JSON
handoff-observation failure only when the app/controller/foreground/memory
cleanup is clean, image device/inode match the lease and cleanup, and the
image is detached; the next run still checks live frontend. The prior failed
result is unchanged. A focused harness passed including damaged receipts,
symlink and same-size replacement-inode cases. Batalia then reused the exact
Aridia image with zero copied bytes; no dataset verification occurred.

With restored 170544 game / 194337 runtime, serial poses, audio+async, 192p
Minimal and baseline settings, Batalia08 60s
`20261104T220612Z-device-game-d29ebfbb6cba` measured intro-mixed 35.520 FPS /
56.979 actual Game::counter Hz. Later gameplay windows were 35.1, 35.0, 34.4,
34.9, 34.9 FPS, but two consecutive intervals were 970.76 and 962.92 ms at
30.538/31.501s. Audio active, ring underruns 17→20; a rodio device-stream
underrun/overrun ERROR immediately after performance/screenshot caused the
lane to FAIL. Level08 loaded, screenshot coherent, peak cgroup 478,949,376 /
629,145,600 B, no OOM, client/native handoff/foreground/loop/memory cleanup
passed. Its latest run now holds the reusable runtime image. The two pauses
resemble Umbris's earlier paired pauses, but the common cause is unproven.

**Aridia02 audio-on baseline and UI handoff failure, 2026-11-04 22:00 UTC:**
Restored 170544 game / 194337 runtime, serial poses, audio+async, 192p
Minimal and baseline settings, 30s
`20261104T215546Z-device-game-0f0bda8aa003` measured 31.881 FPS / 57.832
actual Game::counter Hz. After startup, windows were 33.0, 33.0, 32.9, 32.3,
27.0, 32.9 FPS; one 968.85 ms interval occurred at 19.596s. Audio active,
ring underruns 17→18, no client error, coherent capture, peak 504,049,664 /
629,145,600 B, no OOM, image-copy bytes 0. Client and owned runtime/loop/memory
cleanup completed, but the lane FAILED: native handoff recorded a JSON decode
error and did not observe the prior muxfrontend process after the app. A
subsequent read-only SSH inspection found frontend.sh PID 2147 and a new
muxfrontend PID 25710 running with foreground `muxfrontend`; no recovery action
was issued. The failed handoff and single long frame remain unexplained. Do
not treat this run as a clean performance or UI-lifecycle pass.

**Current-build Kerwan03 audio-on baseline, 2026-11-04 21:56 UTC:** Restored
170544 game / 194337 runtime, serial poses, audio+async, 192p Minimal and
baseline settings, 30s `20261104T215237Z-device-game-1f1a8c0f3268` passed at
32.932 FPS / 59.964 actual Game::counter Hz. After startup, windows were 26.8,
32.7, 33.3, 32.9, 32.8, 33.1, 32.9 FPS; p95 34.11 ms, max 56.51 ms, none
>250 ms. Audio was active with 20 ring underruns stable across logged samples
and no client errors. Level03 loaded, coherent screenshot, peak cgroup
554,217,472 / 629,145,600 B, no OOM, clean teardown and zero image-copy bytes.
Final six present windows exceed 30 with correct ticks in this starting-area
sample; this is not a whole-level guarantee.

**Current-build Nebula G34 / Blarg Station06 audio-on baseline, 2026-11-04
21:52 UTC:** Restored 170544 game / 194337 runtime, serial poses,
audio+async, 192p Minimal and baseline settings, 30s
`20261104T214913Z-device-game-9a45547d046a` passed at 32.064 FPS / 59.733
actual Game::counter Hz. After startup, six present windows were 32.1, 32.2,
32.0, 32.0, 32.1, 32.0 FPS; p95 35.10 ms, max 44.54 ms, no interval >250 ms.
Audio active, 19 ring underruns unchanged across logged samples, no client
errors. Level06 loaded, coherent screenshot, peak cgroup 574,930,944 /
629,145,600 B (~548 MiB / 600 MiB), no OOM, clean teardown; runtime image
copied zero bytes. This is one starting-area sample and leaves ~52 MiB of
cgroup headroom.

**Rilgar grid-height hold set aside, 2026-11-04 21:48 UTC:** Same-candidate
Rilgar05 30s control `20261104T214340Z-device-game-9f544d82e86b` with hold
OFF passed at 29.290 FPS / 58.046 actual Game::counter Hz, final windows
29.1–29.4 FPS, versus hold ON 29.395 / 58.324. Both had audio and clean
teardown; OFF logged 17 stable ring underruns, peak 552,349,696 B, zero
runtime-image copied bytes. The ~0.105 FPS difference is directional and
neither reaches 30 FPS. The experiment and its option/temporary tests were
removed from active source; full changed files are saved under
`work/handheld/20261104T2146-rilgar-grid-experiment/`. Active `sea_render.rs`
matches the pre-experiment 170544 frozen source and client.py matches the
194337 runtime. Select the previous game 2ad2c50d
(`20261104T170544Z-build-de944158bff1/candidate`) and runtime 16aa0028
(`20261104T194337Z-build-bridge-runtime-493cd914d025/candidate`) for future
work. The trial game aa6d2a4a/runtime 8cd365c3 remain on SD2 as backups along
with game 6551cd99/runtime ccbde43e; no further SD2 write or removal occurred.
The latest 214340 run holds the reusable runtime image. The measured profile
mismatch in `sea_render::draw` applies to the set-aside build, not the
restored source. Do not infer a full-game pass or gain from this experiment.

**Rilgar grid-height hold first hardware run, 2026-11-04 21:43 UTC:** The
new game is release
`aa6d2a4ac146baa897098b25908036a45e1dfe2cd1cec0f80e6f4504eb233884`
(`20261104T212010Z-build-43b9e2fb7c53/candidate`), backups 2ad2c50d and
6551cd99. New runtime is
`8cd365c37ecb6057e59cb42cedfadb31026a42f30dc026a901e45c76b883a2c3`
(`20261104T213222Z-build-bridge-runtime-e6494e81ecfc/candidate`), backups
16aa0028 and ccbde43e. One guarded cleanup removed the nine exact releases/
completed run paths listed under `work/handheld/20261104T2134-rilgar-retention/`.
Runtime delta transferred 6,823 B and reconstructed 366,696 B; game delta
`20261104T213846Z-deploy-7b59b97a54fc` transferred 11,811,184 B and
reconstructed 81,435,763 B on SD2. Tmpfs stages were cleaned.

Rilgar05 30s audio+async with height hold ON
`20261104T213959Z-device-game-372be2191fcb` passed at 29.395 FPS / 58.324
actual Game::counter Hz. Final windows 29.3–29.5 FPS, p95 37.48 ms, max
44.75 ms; actual visible-mesh reuse marker present. Audio active with 18
ring underruns unchanged in samples, no client errors, peak 526,561,280 /
629,145,600 B and no OOM, coherent screenshot, clean exit/teardown and zero
runtime-image copied bytes. Prior different-game baseline was 29.247 / 58.194;
this is a small directional difference, below target, and the game's changed
sea renderer discarded profile counts. A same-candidate OFF comparison can
isolate the toggle without another game write.

**Rilgar visible-grid height hold candidate, 2026-11-04 21:34 UTC:** Local
probe `20261104T210725Z-vertex-data-render-bee61774bb38` established a
visible 10-block Rilgar liquid grid whose height changes. The experimental,
default-off `RC_RILGAR_GRID_HOLD=1` holds only that displayed grid height
within its four-tick publication bucket, bounded to 0.125 game units; it
uses live height for large changes, first/revealed/missing meshes, incompatible
geometry, changed culling and bucket transitions. Level-owner changes and
rewinds clear retained keys; callback gating, game water/collision state,
audio, material/fog updates and draw order stay live. The visible surface
depth and height-dependent fog can differ slightly. The focused cadence,
discontinuity and cull-boundary test passed, as did client/forwarding/replay
harness filters. Native same-binary 30s ON
`20261104T211318Z-vertex-data-render-6e26fea6ba01` vs OFF
`20261104T211557Z-vertex-data-render-5ad2669f265d` measured 346.15 vs
341.12 FPS; ON logged actual visible-mesh reuse. A deterministic close-water
frame 300 ON/OFF (`20261104T212941Z-vertex-data-render-d521c9b7a1ac` /
`20261104T213038Z-vertex-data-render-0c4840991c9e`) was pixel-identical;
this does not prove equality at every motion phase.

ARM PGO game `20261104T212010Z-build-43b9e2fb7c53/candidate` passed build
and ABI `20261104T213201Z-abi-893c8be81b7b`; small runtime
`20261104T213222Z-build-bridge-runtime-e6494e81ecfc/candidate` passed build.
The changed `sea_render::draw` discarded 2,400,646 prior profile counts;
counts are not time, and drive_statics/scheduler/tick retained their profile.
At that point no physical result or deployment existed; the later deployment
and first hardware run are recorded above.

**Rilgar sea-omission upper bound, 2026-11-04 21:07 UTC:** Same 205200 game,
runtime and settings except sea drawing disabled, diagnostic-only 30s
`20261104T210304Z-device-game-0c823a1c7ff5` passed at 29.865 FPS / 59.164
actual Game::counter Hz versus sea ON 29.247 / 58.194. Final windows were
29.7–29.9 FPS; p95 36.710 ms, max 41.835 ms; audio active, 18 ring
underruns, no client errors, peak 564,707,328 / 629,145,600 B, no OOM, clean
teardown and zero image-copy bytes. The client environment had `RC_SEA=0`,
which disables `SeaRenderPlugin`; the screenshot does not establish visible
water in this camera. One directional ~0.62 FPS difference bounds omitting
the entire sea system in this sample; it does not attribute a gain to grid
rebuilding and is not a playable setting or sustained >30 pass. Class 879
updates Rilgar's water height, and the grid geometry cache key includes that
height; determine whether a changing visible grid is actually built before
implementing a surface-preserving cache change.

**Current-build Quartu15 audio-on baseline, 2026-11-04 21:03 UTC:** Existing
170544 game / 194337 runtime, serial poses, audio+async, 192p Minimal and
fast effects OFF, 30s `20261104T205950Z-device-game-8c762b737287` passed at
31.812 FPS / 59.293 actual Game::counter Hz. After startup, final windows were
31.6, 31.6, 32.0, 31.8, 32.1, 31.8 FPS; p95 39.230 ms, max 51.905 ms,
none >250 ms. Audio active, 18 ring underruns stable across logged samples,
no client errors. Level 15 loaded, coherent screenshot, peak cgroup
550,256,640 / 629,145,600 B, no OOM, clean teardown and zero image-copy bytes.
This is a starting-area sample, not a whole-level result.

**Rilgar fast-effects comparison, 2026-11-04 20:59 UTC:** Same game/runtime
and settings as the Rilgar 205200 serial baseline below, except fast effects
ON, 30s `20261104T205525Z-device-game-8e2b8c4dcb4e` passed at 29.331 FPS /
58.629 actual Game::counter Hz versus 29.247 / 58.194 OFF. Final present
windows were 29.2–29.4 FPS; p95 36.612 ms, max 42.926 ms. The existing
`effects: experimental linear-light blending enabled` log is emitted when
`fast_effects()` is true and establishes selection; captures were coherent
and compositionally similar but not frame-exact. This small difference is
directional/flat and not a sustained >30 pass. Audio active, 19 ring
underruns, no client error, peak cgroup 563,531,776 / 629,145,600 B, no OOM,
clean teardown; reusable runtime image copied zero bytes.

**Current-build Gaspar09 and Rilgar05 audio-on baselines, 2026-11-04
20:55 UTC:** Existing 170544 game / 194337 runtime, serial poses, audio+async,
192p Minimal and fast effects OFF. Gaspar 30s
`20261104T204915Z-device-game-5acfd2b08d4e` passed at 31.090 FPS / 58.882
actual Game::counter Hz; after startup windows were 29.8, 29.7, 31.8, 30.4,
32.2, 30.7 FPS. Max 43.534 ms, 18 ring underruns unchanged across logged
samples, no client error, peak cgroup 481,112,064 B. Its latest windows
exceed 30 but the whole level is unmeasured.

Rilgar 30s `20261104T205200Z-device-game-50e7cca0d6fd` passed at 29.247 FPS /
58.194 actual Hz; after startup windows were 28.9, 29.3, 29.3, 29.2, 29.3,
29.3 FPS. Max 46.345 ms, 15 ring underruns unchanged across logged samples,
no client error, peak cgroup 530,341,888 B. Rilgar is still below target and
is a current priority alongside Kalebo and Pokitaru. Both levels loaded,
captures coherent, no >250 ms intervals, clean teardown; both reused the
runtime image with zero copied bytes. These are starting-area samples.

**Current-build Eudora04 audio-on baseline, 2026-11-04 20:49 UTC:** Existing
170544 game / 194337 runtime, serial poses, audio+async, 192p Minimal and fast
effects OFF, 30s `20261104T204554Z-device-game-a86f42bc3ec0` passed at
34.036 FPS / 59.979 actual Game::counter Hz. After startup, present windows
were 34.5, 34.5, 33.7, 34.3, 33.7, 33.9, 34.1 FPS; p95 35.339 ms, max
41.917 ms, none >250 ms. Audio was active with 17 ring underruns unchanged
across logged samples and no client error. Level 04 loaded, screenshot was
coherent, peak cgroup 514,306,048 / 629,145,600 B, no OOM, clean teardown;
runtime-image copied zero bytes. This is one starting-area sample.

**Current-build Gemlik Base13 audio-on baseline, 2026-11-04 20:45 UTC:**
Existing 170544 game / 194337 runtime, serial poses, audio+async, 192p
Minimal, fast effects OFF and Pokitaru baseline settings, 45s
`20261104T204149Z-device-game-7d6b30b47480` passed at intro-mixed 35.774
FPS / 59.283 actual Game::counter Hz. After three startup windows, present
windows were 30.7, 46.8, 35.0, 34.3, 34.4, 34.5, 34.0, 34.3, 34.2 FPS;
max 97.084 ms, p95 38.247 ms and none >250 ms. Audio was active with 27
game-ring underruns already logged at tick 600 and unchanged through tick
3000, with no device-stream error. Screenshot coherent, peak cgroup
551,264,256 / 629,145,600 B, no OOM, clean teardown, image-copy bytes 0.
This is one current-build starting-area sample, not a whole-level guarantee.
The first host launch failed before device access because Podman's runtime
directory was read-only; the escalated retry produced the single device run.

**Current-build Hoven12 audio-on baseline, 2026-11-04 20:40 UTC:** Existing
170544 game / 194337 runtime with serial poses, audio+async, 192p Minimal,
fast effects OFF and Pokitaru baseline settings ran Hoven12 for 45s in
`20261104T203607Z-device-game-785b0ca2f390`. The gameplay window measured
34.884 FPS / 59.858 actual Game::counter Hz; after initial 4.9/11.1 startup
windows, present windows were 34.3–35.4 FPS. p95 36.75 ms, max 50.754 ms,
no interval above 250 ms. This is a current audio-on sample, distinct from
the older audio-off sweep; it is not a whole-level result. The host lane
FAILED because rodio logged a device buffer underrun/overrun before the
performance-window marker. Audio data loaded, later counters reported 17
ring underruns, and no other client error was identified. Screenshot coherent,
peak cgroup 531,197,952 B / 629,145,600 B limit, no OOM, client exit and
teardown clean; reusable runtime image copied zero bytes. Do not call this an
unqualified audio-reliable pass.

**Older SD2 run cleanup, 2026-11-04 20:35 UTC:** One guarded SD2/idle SSH
operation removed the 30 older, host-backed run directories listed in
`work/handheld/20261104T2031-older-run-cleanup/cleanup-plan.txt`; its journal
and receipt are in that directory. The latest 202223 run retains the reusable
runtime image. All releases, shared dataset, saves, OS and unrelated content
were preserved. No dataset scan or image copy occurred.

**Completed-run SD2 cleanup and audio review, 2026-11-04 20:30 UTC:** A
single guarded operation removed exactly the eight host-backed run directories
listed in `work/handheld/20261104T2027-completed-run-cleanup/cleanup-plan.txt`;
the host journal/receipt are in that directory. The latest run
`20261104T202223Z-device-game-988e942550a5` retains the reusable runtime image;
all releases, shared dataset, saves and unrelated content remain. No data
verification or large copy occurred.

The repeated rodio device-stream underrun/overrun errors are distinct from the
game's ring-buffer underrun counter. The latest Pokitaru error appeared after
the screenshot/performance report while the game ring count was stable; an
earlier Umbris error also occurred at startup. The cause is unproven. Existing
100 Hz Kalebo sample `20261104T071314Z-device-game-cca48c88d5b4` recorded
54 samples in the complete `cpal_alsa_out` thread over 20 seconds and four
in `MixerDecoder::next`; this is weak sampling evidence, not a latency bound.
Ring preallocation only removes initial queue growth and is not supported as
a standalone performance or audio-error fix. Decoder batching also needs to
preserve drop-old semantics and the movie clock's queued-audio count. No audio
code, device build or runtime behavior was changed from this review.

**Pokitaru hidden-hero palette comparison, 2026-11-04 20:25 UTC:** Same
serial game/settings as 172656, plus `skip_hidden_hero_palette=1`, Pokitaru11
45s `20261104T202223Z-device-game-988e942550a5` measured 29.87 FPS / 57.007
actual Game::counter Hz versus baseline 30.09 / 57.159. Final windows were
28.8–30.3 FPS; max interval 230.78 ms. The lane FAILED: rodio logged a buffer
underrun/overrun ERROR after the performance report. Audio was active and its
counter stayed at 13 through sampled ticks. The option was requested but no
marker established that the skip was exercised, so activation is unknown.
Peak cgroup 501,297,152 B, capture coherent, client/foreground/memory/loop
cleanup passed, runtime image copied zero bytes. No gain established.

**Veldin parallel plus hidden-palette skip, 2026-11-04 20:22 UTC:** Same
deployed game/runtime and 195046 parallel-pose settings, plus guarded
`skip_hidden_hero_palette=1`, Veldin18 30s
`20261104T201836Z-device-game-73ec12b02e97` passed at 30.651 FPS / 59.669
actual Game::counter Hz. Final six present windows were 30.3, 30.9, 30.7,
30.8, 30.5, 30.7 FPS; preceding windows included 28.8 and startup. The
parallel path continued executing (1,203 batches / 5,706 worker jobs by tick
2405). The skip was requested and forwarded, but no log marker established
that it was exercised: the difference from 30.212 FPS parallel-only cannot
be attributed to it. p95 36.24 ms, max 43.13 ms, audio active with 16
underruns, no client errors, peak 508,174,336 B, coherent capture, clean
teardown and zero image-copy bytes. This establishes the specified 30-second
sample's final present windows above 30, not a whole-area or all-planet pass.

**Umbris synchronous-pipeline comparison, 2026-11-04 20:18 UTC:** Same
game/settings as async `20261104T184143Z-device-game-c754dbe3fe1e` except
`async_pipelines=0`, new runtime with parallel poses OFF, Umbris07 90s
`20261104T201355Z-device-game-e2c43fdda988` passed at intro-mixed 33.75 FPS /
56.596 actual Game::counter Hz. Late present windows were 28.0–30.5 FPS with
one 19.0 window and a 1,911.79 ms frame at 63.279s. Prewarm was ready after
six frames. Audio+async active, underruns 4→5, no client errors; peak
454,311,936 B, coherent capture and clean teardown; image copied zero bytes.
The long stall persists with synchronous compilation, so async compilation is
not necessary for a similar pause. The triggering events are unidentified;
these runs do not prove a common cause or resolve the hitch.

**Grouped parallel-pose local screen, 2026-11-04 20:13 UTC:** An opt-in
variant replaced one future per uncached pose with two weighted caller/worker
jobs, joining and sorting by original index before cache/palette writes. The
real-fixture test passed for 192 live snapshot/modifier/visibility/overlap
frames, with byte-identical serial/parallel results and actual worker use.
Same-binary native Veldin18 30s ON
`20261104T200719Z-vertex-data-render-be6e5e770c73` vs OFF
`20261104T201031Z-vertex-data-render-f59339e87ea0` measured 349.39 vs 350.07
FPS and 0.296 vs 0.268 ms mean pose-evaluation per publication. Both passed
with coherent captures and non-silent WAVs (no host audio device). This is a
neutral/slower local screen, not an ARM measurement. The temporary grouping
variant was removed from active source and full files saved under
`work/handheld/20261104T2007-coarse-pose-screen/`; no device write.

**Umbris parallel-pose comparison, 2026-11-04 20:02 UTC:** Same game/settings
as `20261104T184143Z-device-game-c754dbe3fe1e`, new runtime with parallel
poses ON, 90s Umbris07 `20261104T195824Z-device-game-508b2b6fe0ad` passed
at intro-mixed 32.87 FPS / 56.506 actual Game::counter Hz. Gameplay windows
ranged 18.0–30.9 FPS and included a 2,127.11 ms interval at 61.656s; another
303.91 ms interval occurred at 27.407s. Worker dispatch continued during
gameplay: tick 5110 had 1,603 batches / 6,454 worker jobs and tick 5410 had
1,753 / 7,054. Audio+async active, underruns 16→22, no client errors; peak
466,644,992 B, coherent capture, clean teardown and zero image-copy bytes.
The comparison does not resolve the Umbris hitch or establish sustained >30.

**Pokitaru parallel-pose comparison, 2026-11-04 19:59 UTC:** On the same game
and settings as serial `20261104T172656Z-device-game-69e1c4a1546b`, with the
new runtime and parallel poses ON, Pokitaru11 45s
`20261104T195459Z-device-game-e30128c3b6f6` passed at 29.990 FPS / 56.849
actual Game::counter Hz versus serial 30.09 / 57.159. Gameplay present
windows were 28.6–30.7 FPS. Startup reported 120 batches / 611 jobs / 464
worker jobs, but those totals stopped increasing after tick 901 through tick
3005. The steady scene therefore did not dispatch worker jobs: its three fresh
poses per publication were below the four-job threshold. p95 42.02 ms, max
240.41 ms, audio active with 14 underruns stable across reported samples,
no client errors, peak 500,076,544 B, coherent capture and clean teardown.
Runtime image copied zero bytes. This pair is flat to slightly slower and
does not support enabling parallel poses for Pokitaru.

**Veldin parallel-pose handheld comparison, 2026-11-04 19:53 UTC:** The
deployed game remains `2ad2c50d4fb034a49899508e35465f99823dbfc02dbdc5990d1707ad70904f6a`
(`20261104T170544Z-build-de944158bff1/candidate`), with game backups
6551cd99/55b1b56b. New runtime release
`16aa0028722e06fe40c143ebb3c0701440bb51ee7a096f4446fa12201e233179`
(`20261104T194337Z-build-bridge-runtime-493cd914d025/candidate`) exposes the
experimental `parallel_poses` boolean, default off, while retaining the
unchanged game. Runtime backups are ccbde43e and 4aafc436; exact guarded
cleanup of oldest 64029dde is recorded under
`work/handheld/20261104T1944-parallel-pose-retention/`. Runtime delta
`20261104T194946Z-deploy-fe115c3ca3a1` transferred 6,787 B, staged 19,413 B
in tmpfs and reconstructed 366,555 B on SD2. Runtime image copied zero bytes.
Three focused client, forwarding and replay harness filters passed.

With the same Veldin18 game/settings as the 192618 serial baseline, except
parallel poses ON, 30s `20261104T195046Z-device-game-e99c0c6edd5e` passed at
30.212 FPS / 59.725 actual Game::counter Hz, versus serial 29.828 / 59.257.
After startup the reported windows were 21.2, 28.8, 30.2, 30.5, 30.2,
30.0, 30.0, 30.4 FPS. The run therefore does not establish sustained >30.
At tick 1802 there were 885 parallel batches / 9,325 jobs / 4,927 worker
jobs, and the activation marker was present. p95 36.57 ms, max 45.30 ms,
audio active with 15 underruns unchanged from tick 601 through 2402, no
client errors, peak cgroup 526,839,808 B, coherent screenshot, clean exit and
teardown. The +0.384 FPS difference is one directional physical pair, not an
all-area or all-planet result. No dataset verification or game write.

**Veldin parallel pose native pair, 2026-11-04 19:41 UTC:** The deployed
170544 game already contains opt-in `RC_PARALLEL_POSES`, though the device
client lacks a typed override. Same frozen native candidate `192011` Veldin18
30s with parallel `20261104T193823Z-vertex-data-render-156e6f34816b` versus
serial `20261104T193953Z-vertex-data-render-a6f1bdb95f02` measured 351.92 vs
356.29 FPS; both were about 60 actual ticks/s. Parallel was activated: at
1,800 ticks 1,773 batches / 16,606 jobs / 8,291 worker jobs, and mean native
animation evaluation was 0.226 vs 0.334 ms per publication. Both passed with
coherent captures, non-silent WAV and no host audio device. The pair matched
internally but used additional prewarm, half-spark, index-reuse and hidden-hero
settings absent from physical 192618; it is not a handheld measurement. The
physical serial log reported ~1.6 ms per palette publication, so worker
overhead/contention and a possible ARM benefit remain unmeasured. No device
write was made for the native experiment.

**Veldin effects comparison, 2026-11-04 19:39 UTC:** Same deployed candidates
and 192618 settings except fast effects OFF, Veldin18 30s
`20261104T193443Z-device-game-bde92aaa8eb9` passed at 29.743 FPS / 58.887
actual Game::counter Hz; gameplay present windows were 28.8–29.8 FPS. The
ON baseline was 29.828 / 59.257: effectively flat, with no demonstrated
speed benefit from disabling. The screenshot was coherent; effect differences
were not conspicuous in these non-frame-exact captures. Audio underruns 18,
no client error, peak 528,576,512 B, clean teardown, image-copy bytes 0.

**Veldin terrain LOD1 comparison, 2026-11-04 19:34 UTC:** Same deployed
game/runtime and settings as the 192618 run below, except `terrain_lod1=1`,
30s Veldin18 `20261104T193026Z-device-game-090ecba05bf6` passed at 29.819
FPS / 59.405 actual Game::counter Hz, with gameplay present windows
28.9–30.0 FPS. Fixed retail terrain LOD1 had zero LOD0 fallbacks; captures
looked compositionally similar but were not frame-exact. p95 36.48 ms, max
43.61 ms, audio 15 underruns without client errors, peak 527,224,832 B, clean
teardown and zero runtime-image bytes copied. Against 29.828 / 59.257 with
LOD0 this was essentially flat; retain LOD0 as baseline.

**Current-build Veldin finale, 2026-11-04 19:30 UTC:** With the deployed
170544 game/170351 runtime and the Kalebo 172303 settings (audio+async,
fast effects, async pipelines, 192p Minimal, one thread), Veldin18 30s
`20261104T192618Z-device-game-4afcdbf2bd9f` passed at 29.828 FPS and
1,778 actual Game::counter ticks / 59.257 Hz. Steady successful present
windows were 28.8, 29.7, 29.7, 29.8, 29.9, 30.1, 29.8 FPS; earlier 3.3/9.0
windows were startup. p95 was 36.77 ms and max 42.81 ms. Audio had 4–7 SPU
voices, 4–5 sounds and 15 underruns, with no client errors. Peak cgroup was
520,392,704 B; client and cleanup passed, and runtime image copied zero bytes.
This is below the sustained >30 FPS target. The older 27.52-FPS Veldin
baseline used another game and settings and is only directional context.

**Umbris class-880 cache preparation screen, 2026-11-04 19:25 UTC:** A local
opt-in one-shot prepared class 880's high-LOD parts, actual images and additive
materials in `Play.dynamic.extra` after gameplay setup, without allocating a
gameplay slot or altering RNG, sound or visibility. Native Umbris07 65s
`20261104T192011Z-vertex-data-render-d77b1892270f` passed with a coherent
capture and non-silent WAV (host had no audio device). It reported 349.75 FPS
and 59.537 actual ticks/s. A single class-880 build trace immediately preceded
the one-part prewarm marker; there was no later build trace. This establishes
preparation only, not that a later instance used the cache or that GPU upload
or view-specific pipeline work completed. The physical stalls are not
attributed to this class. No hardware result or fix is claimed. The experiment
was removed from active source and its full files saved under
`work/handheld/20261104T1920-umbris-shot-prewarm/`; no device write.

**Borrowed partial-pose records local screen, 2026-11-04 19:15 UTC:** An
opt-in decoder avoided allocating scale/translation record vectors. Its
focused truncation and pose-bits test passed, and the required activation
marker appeared. Same-binary native Kalebo16 audio+async ON
`20261104T190945Z-vertex-data-render-56abc3f0b05e` and OFF
`20261104T191311Z-vertex-data-render-fb9ddc7e6313` measured 313.76 and
311.71 FPS respectively, with actual ticks at 59.999 and 59.996 Hz. This
single ~0.66% difference is only directional native evidence, and the host
had no audio device. Specializing the hot evaluator also risks losing PGO
coverage. The experiment was removed from active source and full files saved
under `work/handheld/20261104T1909-borrow-chain-screen/`; no device write.
If revisited, add blended nonempty A/B duplicate-record coverage.

**Umbris late first-use investigation, 2026-11-04 19:02 UTC:** Current
effects ON/OFF runs below both created a two-layer actor texture array near
their long-stall window; the older 125352 run without long stalls did not
create that late array. This is a correlation, not proof of cause or class.
Frozen native 90s Umbris trace
`20261104T185318Z-vertex-data-render-083129820d19` showed class 1143 asset
build at the scene camera cut and class 880 at ~46s, but the existing marker
does not cover every atlas builder; its absence is inconclusive.

Same-current-game 90s actor-arrays-OFF run
`20261104T185742Z-device-game-0e3a7deff9fa` passed, reused the image with
zero copied bytes and logged `RC_ACTOR_TEXTURE_ARRAYS=0`. It measured
intro-mixed 32.767 FPS / 56.711 actual Game::counter Hz; most gameplay
present windows were ~29.3–29.9 FPS. Consecutive pauses of 988.12 and
1,030.48 ms occurred at elapsed 73.743/74.773s, later than in the arrays-ON
runs. Audio underruns rose 12→15; no rodio ERROR, cleanup clean. Disabling
actor arrays did not prevent a visually similar pair of long pauses, but the
unidentified first-use event means the runs do not establish a common cause.
The host runner initially appeared finished without receipts, but later returned
its normal result after 173s; do not label this run incomplete or repeat it.

**Current-build Umbris pair, 2026-11-04 18:50 UTC:** With the deployed
170544 game/170351 runtime, audio+async, async pipelines, additive prewarm,
192p Minimal and no runtime-image copy, 90s fast-effects ON
`20261104T184143Z-device-game-c754dbe3fe1e` completed at intro-mixed
33.21 FPS and 56.990 actual Game::counter Hz. Late/gameplay windows ranged
24.3–30.8 FPS, with 1,035.85 and 970.92 ms intervals at ~45.20/46.24s.
Audio underruns rose 17→23; no audio ERROR. Same-candidate OFF
`20261104T184606Z-device-game-56e2abf437c9` measured intro-mixed 32.725 FPS /
56.997 actual Hz with late windows 17.0–30.5 and 1,002.71/967.75 ms pauses at
~48.93/49.94s. Its lane FAILED on rodio buffer errors at startup before the
measurement window and after the screenshot; underruns rose 13→17. Both
clients exited and cleaned up. The repeated pauses occur with both effects
settings; causation is unknown. The earlier different-game 90s async run
`20261104T125352Z-device-game-9eedf2f42425` had no >250 ms interval, so do not
assume the prior Umbris stall mitigation still holds. No data was rechecked.

**Hover-trooper exhaust pose reuse local screen, 2026-11-04 18:35 UTC:**
An opt-in Kalebo-only variant reused jet transforms for at most one tick,
following actor translation while preserving random draws and particle pool
allocations. Two focused tests passed for freshness/discontinuities and for
RNG, pool occupancy and nonvisual particle state, but used fallback rather
than real animated chains. Same-binary native ON
`20261104T182949Z-vertex-data-render-fca46f8291cb` and OFF
`20261104T183312Z-vertex-data-render-9ad979e8b7e8` measured 315.31/315.39
FPS with audio+async and fast effects enabled. Both completed, but no usage
marker established cache-hit frequency; live captures and WAVs differed and
the host had no audio device. This is a neutral screen, not proof of a device
gain. The experiment and tests were removed from active source; full changed
files are saved under `work/handheld/20261104T1829-hover-jet-screen/`. The
native switch was RERAC_NATIVE_REUSE_HOVER_JETS. No device write was made.

**Parallel pose activation screen, 2026-11-04 18:20 UTC:** The frozen native
candidate `20261104T180619Z-vertex-data-render-3f130073d33c/candidate` ran
Kalebo with `--pose-executor parallel`, async pipelines and audio enabled in
`20261104T181702Z-vertex-data-render-38637364192e`. Its 30s window completed,
but the lane FAILED because all reported pose samples had zero parallel
batches/jobs, despite `parallel_poses=1`. The 312.48 FPS reading does not
measure an exercised parallel-pose optimization; no retry or device work was
performed. Investigate activation/workload before proposing another run.

**Dense static publication keys local screen, 2026-11-04 18:11 UTC:** An
opt-in variant indexed publication keys in driven-object order instead of
table ID, appending fresh keys on promotion and rebuilding after death. Live
moby/visibility/animation work still ran each frame. Four existing focused
`static_render` tests passed. Same-binary, async, audio-on native Kalebo ON
`20261104T180619Z-vertex-data-render-3f130073d33c` and OFF
`20261104T180901Z-vertex-data-render-74a83a07a100` measured 313.00/313.03 FPS
with identical captures and WAVs; there was no host audio device. No useful
gain was demonstrated. The experiment was removed from active source and its
full gameplay file saved in `work/handheld/20261104T1806-dense-static-keys-screen/`.
Its native harness used RERAC_NATIVE_DENSE_STATIC_KEYS. A future revival needs
a focused promotion/ship/death lifecycle test and PGO retraining if it changes
the hot publication function. No device write occurred.

**Stock GPU frequency-floor comparison, 2026-11-04 18:02 UTC:** GPU devfreq
reported simple_ondemand, min/max both 0, and stock operating points from
420 to 648 MHz. A guarded temporary `min_freq=648000000` request left the
governor, max and thermal policy untouched; a watchdog and 80°C stop restored
the old value if needed. Same-game audio-on Kalebo16
`20261104T175852Z-device-game-58e78588d0aa` passed at 28.766 FPS / 57.031
actual Game::counter Hz, p95 40.02 ms, late 28.6–28.9, 13 audio underruns,
no audio error, 511,328,256 B peak and zero runtime-image bytes copied. Prior
ondemand fast-effects run was 28.809 / 57.018: no demonstrated benefit.
The guard reported `RESTORED min_freq=0` and exited 0. Do not repeat without
new evidence; the separate CPU governor test below was also neutral.

**Stock CPU governor comparison, 2026-11-04 17:54 UTC:** The shared CPU
policy covered cores 0–3, with ondemand 480–1512 MHz and hardware maximum
1512 MHz; performance governor was available. A guarded, temporary change
selected performance without changing frequency limits, affinity or GPU
policy. Same-game, audio-on, fast-effects Kalebo16
`20261104T175021Z-device-game-652131d59de7` passed at 28.788 FPS / 57.076
actual Game::counter Hz, p95 39.11 ms, late 28.6–28.9, 15 audio underruns,
no audio error and 500,277,248 B peak cgroup. Prior ondemand fast-effects run
measured 28.809 / 57.018: essentially neutral. Runtime image copied zero
bytes. The temporary guard printed `RESTORED ondemand` and exited 0; its
600-second watchdog would also restore the original governor. The device
remains at stock limits. Do not repeat this comparison without new evidence.

**Unused PBR scheduling local screen, 2026-11-04 17:45 UTC:** The first
opt-in variant removed an ExtractSchedule system using `remove_systems_in_set`
at startup; native run `20261104T173657Z-vertex-data-render-0617cc376645`
failed because initializing Extract systems requires Bevy's MainWorld, which
is absent then. The revised variant left ExtractSchedule intact and removed
two previous-frame PreUpdate and two prepass Render systems under the existing
GL no-light/no-prepass invariants; whole-system diagnostic mode retained the
original schedules. Same-binary, audio-on, async native Kalebo screens
`20261104T174007Z-vertex-data-render-4b133c629b40` ON and
`20261104T174249Z-vertex-data-render-beb170eca295` OFF passed at 314.56 and
317.70 FPS, respectively. PNGs differed at 159 pixels by at most one channel
value; WAVs matched, but no host audio device was available. The result was
neutral/slower ON, so no device write was made. The optional source change was
removed and saved as `work/handheld/20261104T1736-pbr-trim-screen/prepass-trim.patch`;
the native harness had forwarded RERAC_NATIVE_TRIM_UNUSED_PBR.

**Direct effects on Kalebo and Pokitaru, 2026-11-04 17:33 UTC:** Current
game on SD2 is
`2ad2c50d4fb034a49899508e35465f99823dbfc02dbdc5990d1707ad70904f6a`
(`20261104T170544Z-build-de944158bff1/candidate`), with 6551cd99/55b1b56b
backups. Current runtime is
`ccbde43e019da6c57bff96f1354c453c25e49123c1c945bcab7099dfaed1dd6c`
(`20261104T170351Z-build-bridge-runtime-d1fc0fa7cbb9/candidate`), with
4aafc436/64029dde backups. The guarded cleanup receipt
`work/handheld/20261104T1706-effects-retention/cleanup-receipt.json` removed
only old game c6e26bfa and runtime 80738fd6. Game delta transferred
11,980,751 B and reconstructed 81,445,083 B on SD2; runtime delta transferred
6,757 B and reconstructed 366,422 B. Tmpfs staging was cleaned. All four
following runs reused the existing runtime image with zero copied bytes.

Same-candidate 30s Kalebo16 OFF `20261104T172006Z-device-game-593997600600`
measured 28.57 FPS / 56.605 actual Game::counter Hz, p95 40.81 ms, late
28.2–28.7 FPS, 16 audio underruns. ON
`20261104T172303Z-device-game-038d0bce5716` measured 28.81 / 57.018,
p95 39.54 ms, late 28.5–29.0, 15 underruns. Both completed cleanly and
their captures were coherent. The ~0.24 FPS gain is one directional pair;
neither meets sustained >30. Peak cgroup was 491,929,600 B OFF / 511,004,672
B ON. Effects ON changes glow/blending and is still experimental/default off.

Same-candidate 45s Pokitaru11 OFF
`20261104T172656Z-device-game-69e1c4a1546b` passed at 30.09 FPS /
57.159 actual Hz, late 29.4–30.7, 17→18 audio underruns. ON
`20261104T172939Z-device-game-bc8d7e76156e` measured 29.87 / 58.082,
late 29.9–30.4, 16 logged underruns, but lane FAILED on a rodio buffer
underrun/overrun ERROR at 17:31:45 UTC, after the performance report and
screenshot. The cause is unproven. Both clients
exited and restored foreground/cgroup; their peak cgroups were 495,747,072 B
and 479,952,896 B respectively. Do not call Pokitaru a sustained >30 pass.
All runs used audio+async, async pipelines, Minimal, 192p, one thread and
traffic reduction off; no blocking draw profile or command timing was enabled.

**Direct-effects device candidate, 2026-11-04 17:05 UTC:** The optional
linear effects experiment has been restored and wired to the handheld runtime.
Fast mode avoids allocating conversion targets and uses the actual view format
for the optional additive pipeline prewarm. Three focused harness filters and
the snapshot transition test passed. Runtime candidate
`20261104T170351Z-build-bridge-runtime-d1fc0fa7cbb9/candidate` passed.
The initial game `20261104T165638Z-build-506eaec7ff9c/candidate` built but
discarded 73,938,972 `drive_statics` PGO counts due to the bundled snapshot
change, plus 687,787 `prepare_targets`, 170,103 `effect_pass` and smaller
counts. Counts are not measured time. Do not deploy that candidate. The
snapshot change was removed from active source and its full file versions saved
under `work/handheld/20261104T1705-snapshot-candidate/` for later retraining.
The rebuild, ABI, deployment and results are recorded above. The option is
off by default; glow and alpha composition differ.

**Native-float visual-pose screen, 2026-11-04 16:52 UTC:** An opt-in
experiment used native f32 matrix arithmetic for static GPU palettes while
keeping gameplay, collision, attachment and culling evaluation exact. Its
focused parent/post-scale/modifier test passed; non-finite final poses fell
back to exact math, although that did not cover every exceptional subnormal
case. Same-binary 30s async-pipeline, audio-on native Kalebo screens measured
313.36 FPS ON `20261104T164550Z-vertex-data-render-8912774d7394` vs 317.46
OFF `20261104T164919Z-vertex-data-render-413cb59d2411`. Both returned coherent
but different captures and non-silent 10s WAVs; the host had no audio device.
The directional native result was slower, not a hardware measurement. No
device write occurred; the experiment and its temporary test/option were
removed from active source. Full experimental versions of the format and
engine files are retained under
`work/handheld/20261104T1645-fast-visual-pose-screen/`.

**Serial executor metadata local screen, 2026-11-04 16:39 UTC:** An
experimental local Bevy ECS 0.19.1 copy cached ApplyDeferred marker identity
and deferred-buffer flags on schedule initialization, skipping deferred calls
for systems without buffers. A focused serial-schedule command ordering and
schedule-rebuild test passed. The dependency rebuild took 4m25s in the test
profile, followed by a fresh release build. Same-binary audio-on native
Kalebo screens with explicitly async pipelines measured 311.35 FPS ON
`20261104T162846Z-vertex-data-render-518aa255dcdb` and 311.71 OFF
`20261104T163515Z-vertex-data-render-2ebf50adf3c4`, effectively neutral.
Screenshots matched byte-for-byte; both WAVs were non-silent with no logged
underruns but differed in PCM, and native sound was not played through a host
device. No handheld write occurred. The experimental crate is preserved in
`work/handheld/bevy-ecs-experiment`; its Cargo path patch, native switch and
temporary test were removed from active source. No ARM benefit is established.

**Snapshot publication batch candidate, 2026-11-04 16:13 UTC:** Read-only
resolution of existing Kalebo PGO sample `20261104T095835Z-device-game-b4e26da43aba`
found 143 samples in `drive_statics`: 69 in its inlined static-key comparisons,
17 loading source snapshot discriminants, nine in destination snapshot handling,
12 in modifier equality, and 36 elsewhere. ARM disassembly shows the common
None-to-None path writing the 112-byte snapshot option payload. Sample counts
are not savings measurements. Current source now avoids the lookup for ordinary
sequences, leaves None-to-None unchanged, and reuses modifier Vec capacity;
Some-to-None and changing snapshots still work. Focused
`driven_snapshots_follow_live_sequence_and_clear_on_reveal` passed with
vertex-data-textures. An earlier native screen of the snapshot portion was only
+0.27%, and changing this hot function discards its current PGO profile. Batch
with a stronger change and retrain PGO before spending training/final binary
writes on SD2; current device release remains 6551cd99.

**Direct linear effect blending local screen, 2026-11-04 16:06 UTC:** An
experimental path draws the existing effect phase directly into the main
target and converts its colors to linear light, skipping the two full-frame
conversion draws at the cost of different glow/translucency. Same-binary,
audio-on native Kalebo screens measured 313.177 FPS ON
`20261104T160032Z-vertex-data-render-3f7dcfd8bd49` versus 312.327 OFF
`20261104T160313Z-vertex-data-render-a2a3a4a57690`, a weak +0.27% directional
result. Both had coherent captures and non-silent WAVs, but no host audio
device. Both inadvertently used synchronous pipelines; the paired comparison
is valid within that mode but does not match the asynchronous device profile.
Native performance does not establish Mali performance. No device write was
made. The experimental renderer/shader changes were removed from active source
and retained as `work/handheld/20261104T1600-fast-effects-screen/fast-effects.patch`;
the native harness had passed RC_FAST_EFFECTS when
`RERAC_NATIVE_FAST_EFFECTS=1`. If revisited, the optional moby prewarm's
EFFECT_FORMAT predicate must support the actual main-target format, and unused
intermediate targets/conversion pipelines should not be prepared in fast mode.

**Post-profiler-fix Kalebo, 2026-11-04 15:55 UTC:** ABI
`20261104T154904Z-abi-91f451080310` passed and game release
`6551cd996254668526256bb3907b2196894a7b025f8cd115c7a7f0f9d34b71f2`
is active on SD2; game backups are 55b1b56b and c6e26bfa. Runtime
4aafc436 and its two backups are unchanged. The single guarded cleanup
removed only old game 14761cea; receipt
`work/handheld/20261104T1542-profile-fix-retention/cleanup-receipt.json`.
Game delta `20261104T155108Z-deploy-b1182f85df2c` transferred 8,956,092 B,
staged in tmpfs, and reconstructed 81,437,372 B on SD2. The benchmark reused
the runtime image with zero bytes copied.

Traffic-ON Kalebo `20261104T155227Z-device-game-042f968f82bb` passed at
28.626 FPS and 56.419 actual Game::counter Hz; final windows were
28.7/28.6/28.6 FPS, p95 41.06 ms, maximum 55.29 ms. Audio was enabled, with
16 logged underruns; the previous post-window rodio error did not recur.
`detailed_gl_timings=0` and no blocking draw profile marker appeared. The
run exited and cleaned up normally. This remains below both targets and is
essentially flat relative to the earlier traffic comparison; do not infer
that disabling the profiler caused the clean audio shutdown.

**Unexpected post-window profiler and fix, 2026-11-04 15:49 UTC:** Normal
performance runs set `WGPU_GLES_TIMINGS` for present-rate counting, but
`performance::measure` also unconditionally requested a blocking `glFinish`
draw profile after the saved measurement whenever that variable was present.
That extra profiler ran despite no-profiler test tickets. It was outside the
immutable FPS window, but could affect screenshot/teardown/audio. It now
requires explicit `RC_DRAW_FINISH_PROFILE=1`; normal present counting no
longer enables it. Do not request profiling until separately authorized.
Focused opt-in test passed, and 10s native Kalebo
`20261104T153858Z-vertex-data-render-c43370a33808` had normal present logs,
coherent capture and no blocking-profile marker. ARM PGO build
`20261104T154138Z-build-fb29034cb704` passed; a new `performance::measure`
hash mismatch discarded up to 10,236 profile counts, and the traffic plugin
setup mismatch discarded 69. No new hot spawn, occlusion, tick, scheduler,
animation or audio mismatch appeared. ABI and device results are above.

**Kalebo traffic physical comparison, 2026-11-04 15:33 UTC:** Revised
traffic candidate `20261104T151327Z-build-a3217562ed02` preserved hot spawn
and occlusion profiles and was deployed as game 55b1b56b… with runtime
4aafc436…. Traffic OFF `20261104T152617Z-device-game-bef2e7a1b589` measured
28.538 FPS / 56.610 actual Game::counter Hz. Traffic ON
`20261104T152924Z-device-game-8cf6952f09ac` measured 28.676 / 56.452,
late 28.7/28.7/28.5: a small, uncertain 0.48% FPS difference, not a target
pass. ON logged a rodio buffer underrun/overrun after the performance report
and screenshot, so its host lane failed despite clean device teardown; the
automatic blocking profile described above ran before that error. The cause is
unproven. Keep the traffic reduction experimental/default off. Both runs
reused the runtime image with zero copied bytes. Runtime delta transferred
6,732 B and game delta 10,021,116 B, both staged in tmpfs; game reconstruction
wrote 81,437,074 B to SD2. Cleanup receipt
`work/handheld/20261104T1454-traffic-retention/cleanup-receipt.json` removed
only old game 4809e09a and runtime 019104d5. At that time game backups were
c6e26bfa/14761cea and runtime backups 64029dde/80738fd6.

**Kalebo cosmetic traffic reduction, 2026-11-04 15:13 UTC:** Opt-in
`RC_REDUCE_KALEBO_TRAFFIC=1` hides a stable half of level16 decorative
traffic meshes (classes 1667–1671), without changing logical visibility,
movement, RNG, animation, exhaust or sound. It may leave floating exhaust or
sound without its craft. The initial implementation changed hot spawn and
occlusion functions; PGO build `20261104T145331Z-build-f1ce5f872b53` passed
but discarded up to 2,741,817 and 43,593,513 profile counts in those functions,
respectively, so it was not deployed.

The revised implementation runs a separate PostUpdate visibility system after
logical culling; the original spawn and occlusion bodies match the frozen PGO
source. It handles existing and possible class-swap candidates and level
generation, reads the currently shown group/metal every frame and avoids
dirtying already-hidden visibility. The focused selection test passed.
Same-binary 30s native Kalebo audio-on screens measured 317.247 FPS ON
`20261104T150612Z-vertex-data-render-ccfdd095f521` vs 313.575 OFF
`20261104T150846Z-vertex-data-render-f75dc52ff251` (~1.17% directional).
Frame-exact300 captures `20261104T151102Z-vertex-data-render-62ce2b6904f3`
and `20261104T151136Z-vertex-data-render-457b3a0eadb2` had 302 identical
gameplay trace lines including RNG and sound counters; the screenshot change
was 1,396 pixels / 0.45%, mainly small sky vehicles. Captures were coherent.
An ARM profile-use rebuild/audit is next; do not infer a hardware gain from
the native result or deploy if it discards critical hot profiles.

**Kalebo four-thread comparison, 2026-11-04 14:33 UTC:** On the deployed PGO
game/runtime with audio+async, Minimal, 192p and async pipelines,
`20261104T142914Z-device-game-7dd193fe0a1f` changed only requested Bevy
threads from 1 to 4. It measured 27.843 FPS / 55.519 actual Game::counter Hz,
late windows 27.9/27.8/28.1/27.8/27.7, versus the one-thread
`20261104T125731Z-device-game-93396202daf4` at 28.596 / 56.292. Audio was
active with 15 underruns by tick 600 and no later increase; image and cleanup
were clean, runtime image copied zero bytes, no data check or deployment.
Retain one thread. In Bevy 0.19.1 requested budgets 1–3 give the same
1/1/1 IO/async-compute/compute pool sizes; 4 gives 1/1/2.

**Vendor beam scan experiment, 2026-11-04 14:24 UTC:** A temporary opt-in
cache refreshed class-11 beam candidates every eight frames, rechecking each
known vendor's class/state/position and hologram live and inserting an active
menu vendor immediately. New background vendors could wait up to seven frames
for their beam and could shift the shared beam/scan phase; gameplay and audio
were unchanged. Focused slot/state, active-vendor, same-size reload, reset
and seven-frame-boundary tests passed. Same-binary native 30s Kalebo screens
measured 311.463 FPS ON `20261104T140121Z-vertex-data-render-2f085921a33d`
versus 310.550 OFF `20261104T140622Z-vertex-data-render-8b6f7d3e12b5`;
the ~0.29% difference is only directional. The ARM PGO-use build
`20261104T141151Z-build-ba0a644ea453` and ABI `20261104T141953Z-abi-e46d2cc9da1f`
passed, but LLVM reported `vendor_render::draw` control-flow mismatch with up
to 2,775,027 profile counts discarded and a related closure with 39,200.
These are counts, not measured lost time. No warning named the game tick,
static publication or scheduler. Given the weak native signal and profile
risk, do not spend a game write on this candidate alone. Its source is retained
in the build's source archive and `vendor-beam-experiment.patch`; its game and
runtime candidates are host-only. The active source/runner were restored to
the prior PGO baseline; no SD2 files were changed for this experiment.

**GLES texture mip cache screen, 2026-11-04 13:49 UTC:** A temporary opt-in
per-command-buffer cache skipped redundant BASE/MAX mip parameters for the
same texture object while retaining binds and other state. A focused real GLES
test passed expected pixels across mip-view changes and a texture upload, and
proved an actual cache hit. Same-binary 60s native Umbris audio-on screens
measured 351.214 FPS ON `20261104T134430Z-vertex-data-render-0888b7685b0d`
and 354.743 OFF `20261104T134610Z-vertex-data-render-8365faf28424`; ON had a
198 ms interval, OFF max 8 ms. This did not show a gain, so the temporary
backend, option and test were removed without an ARM build or SD2 write.
Native FPS is not handheld performance evidence.

An interrupted earlier native attempt left its container-side processes alive
after host Ctrl-C and overlapped `20261104T133816Z-vertex-data-render-ccf7913f73ac`;
that run's timing is invalid. Only its exact owned stale processes were
stopped, and the clean A/B above used the same frozen candidate after they
exited. Hold Cargo/GPU ownership until cancelled container children actually
exit, as recorded in the optimization loop; never stop a user game.

**Pokitaru async compilation, 2026-11-04 13:23 UTC:** With audio, async
audio, Minimal detail and guarded hidden-hero palette skip, 45s normal
Pokitaru11 `20261104T132001Z-device-game-f7a12077d276` measured 30.088 FPS /
57.444 actual Game::counter Hz. Post-startup present windows were
30.0/30.3/30.3/30.9/30.2/29.9/30.0/30.5; the 29.9 and 30.0 windows mean the
sustained >30 FPS requirement is not established. The biggest frame was
245 ms. Audio loaded 299 sounds/277 samples with active voices and logged
16 underruns at tick 601, then 17 from tick 1201 onward. The image was
coherent, teardown clean, image reuse copied zero bytes, and no data check or
deployment occurred. The earlier 30s sync comparison was 29.888 / 58.809;
the durations differ, so the difference is only directional.

**Quarter distant sparks screen, 2026-11-04 13:19 UTC:** A temporary nested,
stable selector retained one quarter rather than one half of the same distant
translucent type-11 child sparks; focused selection and protected-particle
tests passed. Same-binary 60s native Umbris audio-on screens measured 347.97
FPS with quarter retention `20261104T131355Z-vertex-data-render-b13b3331a151`
versus 353.58 FPS with existing half retention
`20261104T131650Z-vertex-data-render-5cd3679277ad`; quarter had a 197 ms
local frame interval versus 8 ms maximum in its control. The quarter setting
reduced sampled additive sprites (~302 vs ~402 mean) but did not show a
performance gain. It was removed without an ARM build or SD2 write. Native
FPS does not establish handheld performance.

**Particle bucket-sort screen, 2026-11-04 13:10 UTC:** An opt-in exact sort
used reusable scratch and the original 1,024 depth buckets while preserving
descending bucket/pool-index draw order; focused reference-order tests passed.
On the same newly frozen native binary with audio, prewarm and async pipelines,
60s Umbris screens measured 356.989 FPS with the bucket sort
`20261104T130512Z-vertex-data-render-ed6acfde7d00` and 357.797 FPS with the
existing comparison sort `20261104T130812Z-vertex-data-render-64e276d09fae`.
Both captures were coherent with active particle workloads and 3,600 game
ticks. The difference was neutral, so the experimental sort and its option
were removed without an ARM build or SD2 write; these are native FPS only.

**Asynchronous pipeline compilation, 2026-11-04 13:01 UTC:** The opt-in
`async_pipelines` handheld option selects existing `RC_PIPELINE_SYNC=0`.
With prewarm, Minimal, reduced distant sparks, audio+async and 192p,
Umbris07 `20261104T125352Z-device-game-9eedf2f42425` ran for 90s. Its last
nine present windows were 30.3/30.2/30.2/30.1/30.6/30.5/29.9/30.3/29.5 FPS;
actual Game::counter was 58.317 Hz over the intro-mixed run, and its largest
frame was 80.0 ms. Prewarm became ready after 36 frames. Audio underruns rose
from 13 to 14 between ticks 1800 and 2402 and did not increase through tick
5405. The ordinary lane passed, screenshot was coherent and teardown clean;
asynchronous pipelines can temporarily omit not-yet-ready draws, which a
single screenshot does not rule out. This is not a sustained >30 FPS pass.

An earlier 75s async run `20261104T124614Z-device-game-3d708ed9b5e3` had
30.0–30.5 late windows, no interval above 250 ms, max 57.5 ms and 58.682 Hz,
but its host lane failed because it erroneously required the synchronous
compilation log marker. Preserve that original failed result. The host check
now requires the synchronous marker only for synchronous runs, and checks the
explicit environment and absence of the contradictory marker for async; its
focused test passed. A native frozen-candidate smoke passed with a coherent
capture and prewarm ready after 35 frames; the host had no audio device.

Kalebo16 `20261104T125731Z-device-game-93396202daf4` measured 28.596 FPS /
56.292 actual Hz with Minimal and async pipelines, close to the synchronous
28.579 / 56.759. It recorded 17 audio underruns by its first audio report,
unchanged afterward. Async mainly addresses observed Umbris hitches, not the
Kalebo sustained-speed deficit. Both latest runs kept audio enabled, reused
the runtime image with zero bytes copied and cleaned up.

Current SD2 runtime release is 64029ddeab980e25c4f20498618dec090b26e3ea0867e5c27c7ffb4dbaffe9e3
(`20261104T124155Z-build-bridge-runtime-758a8448e509/candidate`), backups
80738fd6 and 019104d5. Delta `20261104T124531Z-deploy-5eb171337262` sent
6,688 B and staged 18,994 B in tmpfs, reconstructing 366,136 B on SD2.
Cleanup `work/handheld/20261104T1234-sd2-retention/cleanup-receipt.txt`
removed only 253ac0fc. Game releases remain c6e26bfa/14761cea/4809e09a.

**Kalebo audio interpolation, 2026-11-04 12:30 UTC:** With the current PGO
game, async audio, Minimal detail and otherwise the same normal settings as
`20261104T115225Z-device-game-4cb269f73940`, enabling linear audio
interpolation in `20261104T122757Z-device-game-aab1a14d5692` produced
28.502 FPS / 56.437 actual Game::counter Hz, versus 28.579 / 56.759 in the
baseline. Late windows were 28.6/28.6/28.5 and audio logged three underruns.
The measured difference is neutral, so retain normal interpolation. The
runtime image was reused with zero bytes copied; no new release or data
check occurred and teardown was clean.

**Umbris distant-spark tradeoff, 2026-11-04 12:27 UTC:** With actor texture
arrays enabled and otherwise the same 75s, audio-on, Minimal/prewarm settings
as `20261104T120659Z-device-game-1a01b935ca13`, enabling the existing distant
cosmetic spark reduction in `20261104T122348Z-device-game-e281b4151871`
gave post-return present windows 29.9/30.1/30.1/30.4/30.0/17.9/29.9/30.0/29.9
FPS. The 1,987 ms pause occurred at elapsed 57.575s, about 23.7s after scene
return; audio logged nine underruns. Intro-mixed actual Game::counter was
56.814 Hz; average 34.499 FPS includes the faster intro and is not gameplay
acceptance. The reduction appears directionally useful versus the baseline's
late 29.3–30.1 FPS but does not establish >30 FPS or fix the late stall. The
capture is coherent, no data was rechecked, no new release was deployed,
the runtime image was reused with zero copied bytes, and cleanup was clean.

**Umbris actor texture comparison, 2026-11-04 12:22 UTC:** The existing game
was run for 75s with actor texture arrays explicitly disabled using the new
typed `disable_actor_arrays` handheld option, audio on and all other settings
matching `20261104T120659Z-device-game-1a01b935ca13`. The uninstrumented
`20261104T121915Z-device-game-1e03c907c0fd` logged
`actor_texture_arrays=0`, the prewarm-ready marker, 29.2–29.4 late gameplay
FPS and one 1,882 ms frame at elapsed 36.645s; actual Game::counter was
56.563 Hz across the intro-mixed run, with six audio underruns. Disabling
actor arrays therefore does not eliminate long pauses or reach the target.
The comparison's stall occurred at a different time from the 1,967 ms stall
below, so the two cannot be assumed to have the same cause. Both screenshots
show coherent scenes. The focused client, forwarding and replay option tests
passed; no game rebuild, game deploy, profiler or data check occurred.

Current SD2 runtime release is 80738fd677d55ba1b5b837d0606d7c0bc87f9e0eeb4876296dedf70f22bf5cf4
(`20261104T121712Z-build-bridge-runtime-47ce03c07038/candidate`), with backups
019104d5 and 253ac0fc. Runtime delta `20261104T121841Z-deploy-cbb7e49552fb`
transferred 6,678 B, staged 18,859 B in tmpfs and reconstructed 366,001 B on
SD2. Cleanup receipt `work/handheld/20261104T1217-sd2-retention/cleanup-receipt.txt`
removed only obsolete b56d8762. Game releases remain c6e26bfa/14761cea/4809e09a;
the most recent run reused the runtime image with zero copied bytes.

**Longer Umbris gameplay, 2026-11-04 12:10 UTC:** Uninstrumented 75s
audio-on current PGO game with additive prewarm, Minimal detail and guarded
hidden-hero palette skip `20261104T120659Z-device-game-1a01b935ca13` loaded
Umbris07, confirmed the prewarm ready after six frames, and reused the runtime
image with zero copied bytes. The last nine present windows were
29.8/30.1/29.7/17.5/29.6/30.0/29.7/29.5/29.3 FPS. A 1,967 ms frame occurred
at elapsed 48.321s, about 14.5s after scene return; this later pause is not
resolved by the prewarm's successful suppression of the original transition
shader stall. Intro-mixed overall was 34.110 FPS / 56.797 actual
Game::counter Hz. Audio logged seven underruns, peak cgroup 461,479,936 B,
and exit/teardown were clean. Do not treat the intro-mixed FPS as gameplay
acceptance or assume the later stall's cause.

**Pokitaru quality comparison, 2026-11-04 12:06 UTC:** Same current PGO
game/runtime, 192p, normal audio and async worker, 30s, no diagnostics:
Reduced/hidden-hero skip OFF `20261104T120114Z-device-game-f433779881ee`
measured 29.534 FPS / 58.101 actual Game::counter Hz, last windows
30.1/30.2/29.8; Minimal plus guarded hidden-hero palette skip ON
`20261104T120331Z-device-game-07677e2e89dd` measured 29.888 / 58.809, last
windows 30.3/30.6/30.0. Both logged five audio underruns, reused the runtime
image with zero copied bytes, and exited/cleaned up. The combined result is
directionally higher in this pair but aggregate FPS remains under 30 and is
close to the earlier 29.858 / 58.950 PGO baseline. No deployment or data
recheck occurred.

**Kalebo quality comparisons, 2026-11-04 11:57 UTC:** Same deployed PGO
game/runtime as the baseline below, 192p, audio and async worker on, no
profilers or data recheck. Minimal actor detail alone
`20261104T115225Z-device-game-4cb269f73940` measured 28.579 FPS / 56.759
actual Game::counter Hz, late windows 28.6/28.7/28.6, four underruns. The
Reduced baseline was 28.076 / 56.085, four underruns. The Minimal screenshot
is coherent in this starting area; the ~0.50 FPS gain is a single comparison,
not a target pass. Terrain LOD1 alone
`20261104T115454Z-device-game-8246edd1d111` measured 28.141 / 56.116, late
windows 28.3/28.2/28.2, three underruns: effectively neutral. Both runs reused
the runtime image with zero bytes copied and cleaned up. Do not repeat 160p:
earlier Kalebo and Pokitaru comparisons were neutral.

**Physical additive prewarm result, 2026-11-04 11:48 UTC:** Same ARM PGO
candidate `20261104T112357Z-build-cbf1f182fd58/candidate` and runtime
`20261104T113106Z-build-bridge-runtime-3dd159ae6c3a/candidate`, audio on,
Umbris07 45s shader-trace prewarm OFF
`20261104T113656Z-device-game-c0bc2f101722` had 981 ms and 1,877 ms frame
pauses and generated/linked additive moby shaders at scene return. With
prewarm ON `20261104T114031Z-device-game-296ecc5e3d3e`, the exact main-view
additive pipeline was ready after six loading frames, no additive moby shader
was compiled after scene return, and the maximum measured frame was 64 ms.
The ON run's last windows were 28.9/29.2/29.0 FPS: the stall improvement is
not a sustained 30 FPS pass. Both runs logged six audio underruns. The
prewarm remains opt-in; its client log records readiness but not a separate
component-removal event. Compare visuals and other scene transitions before
making a broader claim.

Same-candidate Kalebo16 audio-on, prewarm OFF
`20261104T114510Z-device-game-f251bf7b3be8` measured 28.076 FPS and 56.085
actual Game::counter Hz, close to the previous PGO 28.153 / 56.106; four
audio underruns. The new ARM build's six PGO hash mismatches discarded
178,514 counts across main/material/extract and other functions, but did not
name `drive_statics` or `tick_with_hero_sounds`. ABI passed. All three device
runs reused the existing runtime image with zero copied bytes and cleaned up.

SD2 active game release is c6e26bfaa0892e87c2ecff9390186fbbd014c85ecbde63ed1cbf37ec8ed44d7f;
backups are 14761cea… and 4809e09a…. Active runtime is 019104d5…; backups
are 253ac0fc… and b56d8762…. Cleanup receipt
`work/handheld/20261104T1124-sd2-retention/cleanup-receipt.txt` removed only
the planned obsolete a3e2… runtime. The game delta transferred 13,240,325 B,
staged 13,269,323 B in tmpfs, and reconstructed 81,425,026 B on SD2; runtime
delta transferred 6,637 B and staged 18,702 B in tmpfs. Keep image reuse,
SD2-only writes, and active plus at most two backups.

Automatic review rejected an appended 20s handheld CPU/GLES timing diagnostic
before launch, interpreting the earlier no-profiler instruction as excluding
it. Do not retry or bypass that rejection. The workflow review found roughly
79–82s of avoidable handoff gaps: prepare and chain successful serial runs,
analyze evidence during later runs, and perform already-planned guarded SD2
cleanup during the ARM build when the device is idle. Continue without game
data re-verification or broad verification.

**Additive pipeline prewarm, 2026-11-04 11:23 UTC:** The opt-in
`RC_MOBY_PREWARM=1` prototype creates a temporary zero-area render-only moby
with private records and no MeshTag, then removes its drawing components only
after its own additive pipeline is ready for the main view. It keeps the marker
entity until level unload and does not touch gameplay or RNG. Three focused
geometry/lifecycle tests and two option harness checks passed. Native Umbris07
`20261104T111758Z-vertex-data-render-70ea42b60957` showed the exact proxy
pipeline ready before the first scene tick, removed it after six frames, and
created no new additive moby pipeline at scene return. The captured scene was
coherent. Its two early additive descriptors both exactly matched the prior
late descriptor `20261104T102843Z-vertex-data-render-bbad89263ebe`; pipeline
IDs alone differ. Physical Mali and no-visible-difference checks remain open.
The normal PGO binary remains deployed; do not claim the stall is fixed yet.

**Umbris shader stall and image-reuse fix, 2026-11-04 11:08 UTC:** The
already-deployed PGO game `20261104T092018Z-build-a9693819d46a/candidate`
ran Umbris07 with audio and a small runtime-only GLES shader-log option in
`20261104T105807Z-device-game-d755623d0fdc`. Immediately after scene return,
Mali generated and compiled an additive moby shader and linked its program
over about 0.907s; the measured frame pause was 0.981s. This confirms a late
shader-compilation cause for that pause, without another game-binary write.
The previous longer 1.931s pause has not been independently attributed.
The new runtime release is 253ac0fc… from
`20261104T105353Z-build-bridge-runtime-dc24931898ae/candidate`; its delta sent
6,614 B and reconstructed 365,719 B. The obsolete instrumented game and
oldest runtime were removed under `20261104T105353Z-sd2-retention/`.

That run unexpectedly copied the 55,398,400 B runtime image: the prior
diagnostic's oversized log marked its result incomplete despite clean
controller and loop teardown, causing image reuse to skip it. The reuse selector
now accepts that exact evidence-only failure when controller/loop ownership and
cleanup succeeded, and recorded game runs refuse an automatic image copy if
no clean reusable image is available. Two focused synthetic checks passed;
`20261104T1105-runtime-image-cleanup/` records removal of only the detached
duplicate. The current clean image remains in the 105807 run. Next work:
prewarm the confirmed additive moby variant during loading without changing
simulation, then measure its transition and the audio-on FPS on the handheld.

**PGO planet results and transition investigation, 2026-11-04 10:38 UTC:**
With the same deployed PGO game/runtime and audio on, Pokitaru11
`20261104T094737Z-device-game-bbaafa0a4352` measured 29.858 FPS / 58.950
actual Hz, late present windows 30.3/30.5/29.9, four audio underruns and
clean teardown. Umbris07 `20261104T095102Z-device-game-016103b975fb` had an
intro-mixed 36.132 FPS / 54.054 actual Hz; the last present window was 28.6
FPS and stalls of 0.978 s and 1.931 s occurred near scene-to-gameplay return.
These are starting-area observations, not an all-level or full-playthrough pass.

Fresh 20s/100Hz Kalebo PGO CPU sample
`20261104T095835Z-device-game-b4e26da43aba` recorded 3,855 samples, no loss;
main had 1,743 including 143 in `drive_statics`, and camera focus still
showed 49 sampled PCs. A camera-prefetch experiment was removed: native FPS
was neutral and its changed tick function discarded PGO profile counts. An
exact animation snapshot lookup/None→None optimization also passed focused
tests and a native screen (309.490 versus 308.654 FPS, directional only), but
was removed because its changed `drive_statics` discarded substantial PGO
profile data; its focused transition regression remains. A 75s Umbris diagnostic
`20261104T100408Z-device-game-6d566b346032` reproduced a 0.980s transition
pause and showed pipeline-queue work rising to 15.539 ms/frame in its nearby
60-frame window. Its 8.6 MB client log exceeded the evidence return limit;
the exact log was gzip-retrieved, and the original incomplete lane status is
preserved. Native opt-in pipeline tracing found an additive `moby.wgsl`
variant immediately after scene return. Retryable shader-not-loaded states are
now labeled `waiting_shader`; a short native screen passed. Physical pipeline
identity remains unconfirmed; trace is off in normal runs.

**PGO physical result, 2026-11-04 09:35 UTC:** Profile-guided game
`work/handheld/20261104T092018Z-build-a9693819d46a/candidate` passed ARM ABI
and matched Kalebo III level 16 audio-on run
`20261104T093216Z-device-game-dbdcec92f2a1`: **28.153 FPS / 56.106 actual
Game::counter Hz**, late presents 28.1/28.2/28.1 FPS, four audio underruns,
470.0 MiB peak and clean teardown. Prior same-settings physical baseline
`20261104T080413Z-device-game-dd7201c5c367` was 26.569 FPS / 53.137 Hz.
The goal remains >30 FPS and 57–63 actual Hz across slow planets, audio on.
The 81,071,272-byte game binary was deployed as release 14761cead536…;
25 MB of delta payload staged on SD2 plus 81 MB reconstructed. Current
runtime release b56d8762… reuses the 55 MB runtime image without copying it.
The preceding normal game release 4809e09a… and instrumented training
release f4353af7… remain; shared data, saves and runtime backups are retained.

The PGO generation build was trained with audio on in Kalebo, Pokitaru and
Umbris; profiles and matching LLVM 23 tool are recorded in
`work/handheld/pgo-training-20261104/manifest.json`. Pokitaru and Umbris
instrumented runs logged rodio underruns and are diagnostic, not acceptance
passes. Their temporary `/run` profiles were retrieved and cleaned. The final
43 MB profile streamed as 9 MB gzip in 6.3 s. PGO-use build/ABI passed with no
profile mismatch warnings. An in-progress scan optimization should build from
this frozen PGO candidate; don't claim the training FPS as normal performance.

**Prefetch device result and workflow fix, 2026-11-04 08:19 UTC:**
`20261104T080138Z-device-game-e6671eb5db9d` (prefetch off) measured
26.271 FPS / 52.542 actual Hz, 3 underruns, 475.85 MiB peak; same-game
`20261104T080413Z-device-game-dd7201c5c367` (on) measured 26.569 FPS /
53.137 Hz, 4 underruns, 473.79 MiB peak. Both used audio and async worker,
and cleaned up normally. The ~0.30 FPS difference is directional, not a 30 FPS
pass. Game delta `20261104T075932Z-deploy-5ebae2a3f74a` transferred 9,238,744 B
and wrote 90,973,839 B; runtime delta `20261104T075917Z-deploy-7fc37ba54f11`
transferred 6,519 B and wrote 362,671 B. Runtime image copied 0 B. This game
includes shared audio sample RAM. Determine current release IDs from these
recorded deploy receipts, retain current + at most two backups, and journal
exact oldest paths before any next publication.

The alternative fixed-index static comparison passed its bit-exact test but
native A/B `20261104T081132Z-vertex-data-render-250b60b4f8dc` /
`20261104T081341Z-vertex-data-render-9a3f403be452` measured 314.610 / 308.660
FPS; PNG/WAV matched. It was removed, with no device write. `validate_lab`
previously rehashed the complete mounted runtime and SDK on every build and
ABI; it now reuses recorded provenance and checks only receipt/root existence.
The two focused no-hash/no-walk and missing-input harness tests passed.
A tiny local AArch64/QEMU PGO plumbing smoke is next; it is not game training
or a performance result. Game data and lab trees were not rechecked.

**Scheduler prefetch candidate, 2026-11-04 07:51 UTC:** Optional
`RC_MOBY_PREFETCH=1` hints the in-bounds state field eight Moby slots ahead in
the full and projected scheduler scans; all actual reads/order remain live.
Its focused list-equivalence test passed. Same-candidate native audio-on A/B
was neutral: 309.368 FPS off (`20261104T073710Z-vertex-data-render-c906b3d2ee25`)
and 308.540 on (`20261104T073959Z-vertex-data-render-48088964a490`), with
matching PNG/WAV. A small synthetic 312-byte-stride gate probe on the actual
handheld, run only from an owned tmpfs directory and then removed, measured
steady ~22.1us plain versus ~17.3us prefetched over alternating rounds; it is
not gameplay. Host receipt `work/handheld/20261104T074509Z-prefetch-gate-111615bd75e0/`.
Current source includes the worker's immutable sample-RAM sharing plus typed
handheld prefetch switch. Retention cleanup
`work/handheld/20261104T0751-sd2-retention/` removed exact obsolete game 5e803
and runtime 8f38, retaining current cff6778a/1a4bd81b plus backups 860f/01131
and shared files. Queue a single ARM game/ABI/runtime build after focused option
harness checks, delta deploy from the current frozen candidates, then same-game
Kalebo16 audio-worker ON prefetch OFF/ON runs. Reuse the runtime image and do
not recheck the dataset.

**Worker-on CPU sample and compact-header probe, 2026-11-04 07:30 UTC:**
Physical Kalebo16 `20261104T071314Z-device-game-cca48c88d5b4` reused the
deployed worker game/runtime and sampled 20s at 100Hz: 3,884 samples, no loss
or attach errors. Main-thread hot lines included scheduler activity gate
`scheduler.rs:392` (53 full + 20 projected), `triggers.rs:175` (51), vendor
object scan `vendor_render.rs:337` (41), target-decoy scan `services.rs:1609`
(27), and `static_render_matches` (~44). The worker ran separately (158
samples), and the 45s run measured 25.972 FPS / 51.922 actual Hz with 5 audio
underruns; sampler FPS is diagnostic. `cpu-samples.jsonl`,
`cpu-profile-resolved.json` and `cpu-main-lines.json` are in that run.

Temporary native probe `20261104T072413Z-vertex-data-render-a6e103a6396b`
compared five simplified gate scans of 1,790 live-scene entries: 11.451us raw
versus 4.772us on 6-byte headers plus 5.509us to construct the snapshot. This
is x86, warmed-cache gate-only timing; derived focus flags were cached and live
mutations between real scans were not modeled. No broad Moby split is justified
by that alone. The probe was removed. Earlier scheduler-time decoy pre-seeding
can be stale if an earlier update changes an END state before the first lazy
query, so do not make it unconditional. No data was rechecked.

**Cull-cache screen, 2026-11-04 07:08 UTC:** A scoped exact culling cache
activated on 97.5% of native decisions and preserved the captured PNG/WAV, but
matching Kalebo16 audio-on screens were essentially flat: 312.470 FPS off
(`20261104T070220Z-vertex-data-render-150daef3f490`), 311.735 on without
counters (`20261104T070649Z-vertex-data-render-276262228e89`). The cache and
temporary census were removed; no ARM build or SD2 write was made for it.
The optimized audio worker remains, with sample RAM shared in current source;
the deployed binary is the earlier worker implementation before that RAM fix.
The >30 FPS / 57–63 Hz objective remains unmet.

**Audio worker on hardware, 2026-11-04 06:49 UTC:** Kalebo16 matching
audio-on runs using game cff6778a4ad4f1d1d20fb25139e06b2d3904e77c83c749d341027f763a21b953
and runtime 1a4bd81b8e7c496242315c23ee0869e0fbc66bfc12466b228f2ca625bfd3bb27:
worker off `20261104T064016Z-device-game-e44fe9124836` **25.388 FPS / 50.775
actual ticks/s**, 5 underruns, peak 486,617,088 B; worker on
`20261104T064228Z-device-game-5b10cca17cef` **26.169 / 52.272**, 3 underruns,
peak 499,994,624 B. Matching worker timing run
`20261104T064445Z-device-game-61a3f0fcb2bb` averaged 1.629ms render and
0.042ms join wait per sound frame, with one 12.160ms max join and 6 underruns.
The target remains unmet. All had active audio and clean teardown. Runtime
delta transferred 6,506 B / wrote 362,542 B, game delta transferred
11,491,230 B / wrote 90,967,039 B, runtime image copied 0 B. Keep current
releases plus backups game 860f/5e803 and runtime 01131/8f38; journal and
remove the exact oldest before another new release. The worker's spare system
now shares immutable sample RAM, rather than duplicating it, pending screening.

Native view census `20261104T064814Z-vertex-data-render-cd5b90df9458` sampled
at most once per two game ticks: after initial camera settling, all 480
samples had unchanged camera and occlusion mask in this stationary scene.
Expanded census `20261104T065418Z-vertex-data-render-ec6f7e34784c` counted
~108,000 potentially reusable of ~121,000 sampled actor culling decisions per
120-sample steady window, ~24,000 visible. These are matching sampled
endpoints, not consecutive-frame cache hits, and a moving camera is unmeasured.
Review identified the Visibomb short-distance cap as a necessary cache key. The audio
worker's sample-RAM sharing and focused transition/identity test passed.
No data was rechecked.

**Experimental audio worker, 2026-11-04 06:39 UTC:** `RC_AUDIO_ASYNC=1`
overlaps the existing 48kHz sound backend with the next game tick. Frontend
class/hero sounds remain on the game thread; general backend accesses, scene,
menu, movie, reset and level changes drain the outstanding work. It is off by
default. The worker publishes PCM directly to the existing ring. A focused
engine test covers PCM and a pending render through a scene pause; a focused
game test covers exact render samples and Play/Poll reply ordering. Both
passed, as did three focused client/benchmark harness checks. A native
same-candidate A/B (`20261104T061655Z-vertex-data-render-e6efce426077`,
`20261104T062003Z-vertex-data-render-536974606ce8`) had byte-identical 10s
WAVs, zero underruns, and 301.159/305.424 FPS; both had extraction profiling
on and are directional only. Native worker diagnostic
`20261104T062620Z-vertex-data-render-f3c2e5215952` measured steady 0.296ms
render / 0.004ms join wait per sound frame, zero underruns; x86 only.
`RC_AUDIO_ASYNC_PROFILE=1` reports worker render and join time. SD2 retention
`work/handheld/20261104T0631-sd2-retention/` removed exact obsolete d031e
game and 40d8 runtime releases. ARM build `20261104T063111Z-build-3258513f0704`,
ABI `20261104T063832Z-abi-23d12e658f61`, runtime package
`20261104T063851Z-build-bridge-runtime-fe9911306cc8` passed. Their delta deploys
and three Kalebo16 audio-on runs (worker off, on, and on with timing) are queued.
Reuse the runtime image and prior dataset provenance; no game-data recheck.

**Physical extraction/layout result, 2026-11-04 06:08 UTC:** New runtime
01131fca… and game 860f3b83… were deployed to SD2. The runtime delta sent
6,428 B and wrote 362,113 B; the game delta sent 10,569,424 B and reconstructed
90,920,191 B. Both reused the runtime image (zero image bytes copied), and
temporary staging was cleaned. Kalebo16, audio on, default extraction:
`20261104T060514Z-device-game-04144b140c5d`, 25.395 FPS / 50.790 actual Hz,
late presents 25.7/25.6/25.4. Same candidate with serial extraction:
`20261104T060737Z-device-game-69a7a6b13752`, 25.085 FPS / 50.171 actual Hz,
late 24.9/25.4/25.2. Both cleaned up normally and neither met the target.
The `repr(C)` Moby experiment was removed after showing no useful physical
benefit and increasing size; leave experimental single-thread extraction off.
The deployed game is still the frozen experimental binary; its current source
differs by that removed annotation. Game backups are 5e803 and d031e, runtime
backups 8f38 and 40d8. The next new releases require the usual exact SD2
retention cleanup; do not touch shared data or reverify it.

**Extraction and moby layout candidate, 2026-11-04 05:59 UTC:** The handheld
is reachable at 192.0.2.6. Guarded SD2 cleanup removed only obsolete game
fb0a872a and runtime 36d34a42; exact paths and receipt are recorded in
`work/handheld/20261104T0548-sd2-retention/`. Shared data, runtime image,
saves and the current plus remaining backup releases were retained. CPU
sampling `20261104T052855Z-device-game-d792217cdbca` recorded 3,582 samples
with no loss; main-thread hotspots included audio interpolation, active-list
scans, static publication, occlusion, and the camera focus scan. Its 25.286 FPS
is diagnostic. Sample resolution is in that run directory; no data recheck.

The source now has opt-in aggregate extraction timing and single-threaded
`ExtractSchedule`, and an experimental `repr(C)` layout for the live `Moby`
(not a PS2 serialized layout). Two focused game tests and two handheld harness
tests passed. Matching native Kalebo16 audio-on screens measured 291.020 FPS
default extraction (`20261104T054750Z-vertex-data-render-bbd244bac8e2`) and
305.638 FPS single-threaded (`20261104T055054Z-vertex-data-render-c209282b9b94`),
with about 60 actual ticks/s and zero audio underruns. These are directional
host results, not handheld claims. ARM build `20261104T055209Z-build-f9b7c64bb394`,
matching ABI d52935132680 and runtime package 182c9abbdfdd passed. Runtime/game
delta deployment and same-candidate audio-on Kalebo16 A/B runs are queued; the
first measures layout against the prior 25.50 FPS / 51.00 actual tick baseline,
and the second changes only the extraction schedule. Reuse the shared runtime
image and do not reverify the dataset.

**CPU sampling run, 2026-11-04 05:28 UTC:** Current game remains
5e803b3d2354a3e83fe1b51c404b9509aa682941e555de41097715dd118c64f2; a small
client-only delta `20261104T052809Z-deploy-b14d798ae58d` published runtime
8f38a452bab4eda435b6ba00a394ad269533e5b0d533c7e45c23e7461f11ef8f, transferring
6,420 B and reconstructing 361,815 B on SD2. `work/handheld/20261104T0525-sd2-retention/`
records removal of only obsolete b2d903; retain runtime 40d8/36d34 and game
d031/fb0a as backups. A 45s audio-on Kalebo run with bounded, read-only 100Hz
CPU samples is being launched using the existing game binary and host-only
matching debug symbols. The sample is diagnostic, not an acceptance FPS run;
it uses no game-data recheck or new game write.

**Audio device A/B and extraction screen, 2026-11-04 05:23 UTC:** With game
5e803 and runtime 40d8, Kalebo16 normal audio
`20261104T050811Z-device-game-79dd1d5c712c` measured **25.50 FPS / 51.00
actual ticks**, vs previous 25.06 / 50.11; linear audio
`20261104T051039Z-device-game-3ed05dabc25b` measured **25.607 / 51.21**,
too close to claim a useful gain. Keep normal audio as the preferred setting.
Both had 3 underruns, ~470MiB peak and clean teardown. The audio-profile run
`20261104T051303Z-device-game-4d15197ec273` found 1.09–1.72ms per render
call, including 0.80–1.30ms mixing, 0.097–0.154ms IOP and 0.16–0.25ms
commands; EE sound work was 0.39–0.52ms per call. Calls are not frames and
times are wall, not CPU; ~100–104 EE calls / 120 renders. Runtime delta
transferred 6,395 B and wrote 361,815 B; game delta transferred 9,440,105 B
and reconstructed 90,912,965 B on SD2; all runtime images reused (0 copied).

New opt-in aggregate extraction timer `RC_EXTRACT_PROFILE=1` does not use the
heavy whole-system wrappers. Its vendor patch and client harnesses passed;
native screen `20261104T051717Z-vertex-data-render-0df2f70e2e56` measured
0.610ms/frame extraction and 1.237ms/frame receive/executor (wall, steady),
not a handheld result. Current source includes this timer and client switch,
but current deployed 5e803/40d8 does not. No game-data recheck.

**Audio interpolation/profiling candidate, 2026-11-04 05:05 UTC:** Optional
`RC_AUDIO_LINEAR=1` keeps 48kHz output and voice/IOP timing while using cheaper
two-tap interpolation. Three focused audio correctness tests passed; a
23-voice local mixer timing measured 15.094ms normal vs 11.412ms linear per
48,000 samples. Same-candidate native Kalebo audio-on screens measured
313.614 FPS normal (`20261104T044641Z-vertex-data-render-319827213203`) vs
317.992 linear (`20261104T044952Z-vertex-data-render-2840b77a40df`), with
900 ticks in both; physical gain and speaker quality are not yet established.
`RC_AUDIO_PROFILE=1` adds opt-in coarse EE/control, rendering, IOP and mixing
wall-time measurements. Native profile `20261104T045409Z-vertex-data-render-d4d20942df9b`
passed; profiled scopes do not cover class/hero sound requests and the timings
are per call, not per displayed frame. Current ARM candidate
`20261104T045719Z-build-d593ac03276b/candidate`, ABI
`20261104T050454Z-abi-42a2e62c494d` and runtime
`20261104T050528Z-build-bridge-runtime-6fcd5f698eea/candidate` passed; deploy
and Kalebo same-candidate normal/linear/profile runs are queued. Before this,
`work/handheld/20261104T0458-sd2-retention/` removed exact obsolete f53d game
and fb651 runtime, retaining d031/fb0a and 36d34/b2d903 plus shared files.
Runtime deployment `20261104T050618Z-deploy-8718aa507806` published
40d8d34ea3a8e1b8ab4f35a2ff4657af93236ae256374adba9b179bb8594194b;
game deployment `20261104T050658Z-deploy-02d4eea26ad9` published
5e803b3d2354a3e83fe1b51c404b9509aa682941e555de41097715dd118c64f2. The
default-audio Kalebo run `20261104T050811Z-device-game-79dd1d5c712c` is live.

**Audio envelope screen and Umbris correction, 2026-11-04 04:33 UTC:**
An exact phase-rate precomputation in `audio.rs` passed two focused tests,
including samplewise reference over phase/rate/threshold cases and existing
voice-major reverb ordering. Native Kalebo audio-on screen
`20261104T042954Z-vertex-data-render-b90dc50e5c30` measured 309.58 FPS vs
312.66 in the previous screen; no demonstrated overall gain, not deployed.
Umbris run `20261104T042313Z-device-game-e108510f04e2` measured late gameplay
~26.1–26.5 FPS but omitted the baseline's direct-present, metal-off,
shrub-omission and simple-sea environment settings, so it is not comparable
to the earlier ~28 FPS run. It had 2.12s/1.01s intro pauses, audio enabled and
clean cleanup. Corrected 75s run `20261104T043323Z-device-game-97980ba07bcc`
used the full baseline settings plus sky batching and reduced sparks. Its late
gameplay presents were 28.2/28.1/28.5/28.3/28.1/28.1/27.9/28.0 FPS,
essentially the earlier ~28; whole-run actual ticks were 4,218/75.008s =
56.23 Hz, including the intro and not isolating gameplay. One 1,007.1ms pause
occurred in the intro. Audio was enabled (1–2 active voices, zero sampled
playing sounds, 4–5 underruns), peak cgroup 447,221,760 B, clean teardown,
runtime image reused with zero copied bytes. Game data was not rechecked.
Benchmark requests must carry the baseline's `performance-result.json`
`requested` options as well as argv; several options come from environment.

**Traffic cache and CPU census, 2026-11-04 04:21 UTC:** The combined local
`20261104T040441Z-vertex-data-render-68d2755064f7` census found 1.86–2.65
zero-volume voices among 19.65–20.61 active voices, and per frame 488 watched
statics, 1,047 driven records, ~110 changed records and 1,012 animation
publications. Timing clocks perturb the per-object animation scope. Temporary
probes were removed. Kalebo traffic now has an endpoint-validated path
direction cache, capped at 4,096 allocated slots and empty on clone, and reuses
the existing rotation cache for exhaust. The exact differential test passed
including mutations, bounds and clones. Native screen
`20261104T041550Z-vertex-data-render-739d0117805e` was 312.66 vs 311.73 FPS
before the cache cap; this small result alone does not justify another device
write. No claim of handheld improvement. A same-candidate Umbris07 audio-on
run with reduced distant sparks is next; no deployment or game-data recheck.

**Bundled sky/trooper physical result, 2026-11-04 04:01 UTC:** Kalebo16
`20261104T035851Z-device-game-c311a342c2e6`, audio on and `RC_SKY_BATCH=1`,
measured **25.056 FPS / 50.112 actual ticks/s**, late windows 25.0/25.4/24.9,
versus 25.043 / 50.09 baseline. The 2048x196 atlas activated (5 sky draws,
1,088 triangles), so the combined changes were neutral on device despite the
positive native screen. Audio 51→84 plays, 4 underruns, peak cgroup
493,924,352 B; clean teardown and zero runtime-image bytes copied. Runtime
delta `20261104T035753Z-deploy-1b7088b205a5` transferred 6,305 B and wrote
361,451 B; game delta `20261104T035809Z-deploy-44b150e1dce4` transferred
9,596,563 B and reconstructed 90,905,397 B on SD2. Temporary stages cleaned.
Current game release is d031e18b5d5cfc7a370b9989b37f4e4a66acac57026a7eb8dfa9db500c084608;
runtime is 36d34a42cfc0d70fad4916293af868fe440f451c9566ae4c484ebfb52275c1fe.
Keep game fb0a/f53d and runtime b2d903/fb651 as the two backups of each.
Same candidate on Pokitaru11 `20261104T040105Z-device-game-88de55ec2dfe`
measured 28.71 FPS / 56.82 actual ticks, late 27.3/29.0/29.8, vs earlier
28.58 / 56.22. Atlas activated, audio 16 plays and 4 underruns, peak cgroup
484,532,224 B; clean teardown and zero runtime-image bytes copied. Both scenes
remain under target. A combined temporary local audio-voice/static-publication
census follows; no game-data rechecks.

**Sky batching local result, 2026-11-04 03:49 UTC:** Bordered,
2048-limit atlas `20261104T034708Z-vertex-data-render-5f24787995f2` retained
all 1,088 sky triangles and reduced Kalebo's 28 sky draws to 5, measuring
311.73 FPS / 59.999 Hz versus the 302.62 FPS native control. The captured
scene retains visible clouds; no device speed claim yet. The atlas packs a
one-texel duplicated border and falls back to original draws if it cannot fit;
`RC_SKY_BATCH=1` is an experimental opt-in. Focused typed-client harness
checks passed. A bundled ARM game build/ABI and updated small runtime are
being prepared. SD2 cleanup `work/handheld/20261104T0349-sd2-retention/`
removed only obsolete game 5704 and runtime ef017; retained game fb0a/f53d,
runtime b2d903/fb651, shared runtime image, data and saves.

**Kalebo sky probe, 2026-11-04 03:40 UTC:** Temporary local diagnostic
`20261104T033719Z-vertex-data-render-1206d34982e6` omitted textured shells but
retained the gouraud dome; 1 sky draw vs 28 and 321.43 vs 302.62 native FPS
for the preceding current-source control. This is a cost bound, not an
acceptable visual setting. The probe was restored. Textures were 512x64,
512x128, 512x128, 512x64 and 64x64 with varied alpha. An experimental
`RC_SKY_BATCH=1` atlas is being screened locally to preserve the clouds, face
order and sampling while reducing per-shell draws. It is not yet device-tested.

**Kalebo retained FX device comparison, 2026-11-04 03:37 UTC:** With unchanged
game fb0a and client-only runtime b2d903f35001563292ee25fb2238834b1f3f1a9b1aad1c8e6300868a04ac0d2f,
audio-on 192p `20261104T033438Z-device-game-c8e2fb922372` measured 25.018 FPS /
50.04 actual ticks, late presents 25.1/25.3/24.8. Four 52/52/104/104-vertex
effects activated the 320-vertex retained tier; performance was neutral versus
25.043 FPS / 50.09 ticks baseline, so leave it off. Audio had 51→84 plays,
4 underruns; peak cgroup 506,122,240 B; unforced cleanup; runtime image reused
with zero copied bytes. Runtime delta `20261104T033349Z-deploy-17f1af8770f8`
transferred 6,293 B, reconstructed 361,338 B on SD2, and cleaned 16,861 B
tmpfs staging; the game executable was not recopied. Retain runtime b2d903,
fb651 and ef017 and the existing game releases. No game-data recheck.

**Kalebo local screens, 2026-11-04 03:29 UTC:** The same frozen native
audio-on candidate at 192p, large retained FX off/on, measured 296.65/300.33
FPS (`20261104T032357Z-vertex-data-render-21beef60c17b` and
`20261104T032443Z-vertex-data-render-05c95bf38d92`). The large tier activated
four 52/52/104/104-vertex callback slots; the subsequent device comparison was
neutral, above. Removed only obsolete SD2
runtime 8a04a10a4813b0ad3e1b280e750ca99049fb08d987b64f04f697261d4cbf2328;
host journal/receipt are in `work/handheld/20261104T0328-sd2-retention/`.
At that point retained runtime fb651 and ef017, game releases and shared data. Native audio
trace `20261104T032227Z-vertex-data-render-9b1dffdb92ff` found no non-OFF
reverb command in this scene; game audio remained on.

Kalebo hover-trooper profiling found the two jet matrices share 12 of 14
ancestor joints. A scoped batching change preserves the particle/RNG order;
the level16 fixture test passed bitwise comparisons including missing-list
fallback. Screen the current-source change locally before an ARM rebuild.

**Kalebo 160p comparison, 2026-11-04 03:14 UTC:** Same fb0a/fb651 binary,
audio-on options and 15s protocol as 192p baseline, except 160p:
`20261104T031126Z-device-game-ed3e59c72477` measured 24.90 FPS / 49.80
actual ticks/s, late presents 24.9/25.2/24.8, 4 audio underruns, versus
25.04 / 50.09 at 192p. Reducing resolution did not help; retain 192p. The
192p index-reuse-only comparison `20261104T031337Z-device-game-269dfbd95949`
measured 25.00 FPS / 50.00 actual ticks/s, late presents 25.1/25.3/24.8,
6 audio underruns. Index reuse was neutral. Vertex reuse alone at 192p,
`20261104T031623Z-device-game-7edbbca091db`, measured 25.02 FPS / 50.05
actual ticks/s, late presents 24.9/25.4/24.8, with 4 audio underruns. It was
also neutral. Both runs reused the runtime image; no deployment or data check.

**Kalebo III physical profile, 2026-11-04 03:10 UTC:** Same fb0a/fb651
candidate and audio-on baseline settings, with whole-system instrumentation,
`20261104T030718Z-device-game-54858d3fb602` measured 21.66 diagnostic FPS;
do not compare that FPS directly with the uninstrumented 25.04 baseline.
Late per-tick CPU: mobys 3.11–3.16ms, camera update .91ms, camera finish
(including sound) 1.65–2.31ms, scheduler list .90–.92ms and class638
.62–.65ms/5 calls. Per-frame inclusive/overlapping scopes: static publication
2.09–2.19ms, vertex preparation 1.22–1.27ms, mesh allocator ~1.3ms, render
system ~17ms wall/~16.5ms CPU. Audio active with 23 voices/4 underruns; peak
cgroup 514,789,376 B, clean teardown, runtime image reused without copying.
One 160p same-binary diagnostic comparison and one 192p index-reuse
comparison are queued with audio, both uninstrumented. No game-data checks.

**Veldin finale device baseline, 2026-11-04 03:07 UTC:** Physical level18
`20261104T030422Z-device-game-566dea806fe2` on deployed fb0a/fb651 with the
same audio-on 192p Reduced/direct/simple-sea/shrub-omitted settings measured
**27.52 FPS / 55.05 actual ticks/s**, late presents 26.5/27.6/27.5 and p95
39.31ms. Fixed-schedule ticks 901 / 60.04Hz are not actual game speed. Audio
active, 12→18 plays, 5 underruns; peak cgroup 526,942,208 B, clean teardown,
runtime image reused with zero copied bytes. No data checks. Across four
sampled audio-on scenes, Kalebo16 is slowest at 25.04/50.09; Pokitaru11 is
28.58/56.22, Veldin18 27.52/55.05 and late Umbris07 ~28 FPS (whole-run ticks
include its intro). Profile Kalebo16 on this same candidate before choosing
the next change; these four starting scenes do not cover every planet/area.

**Kalebo III device baseline, 2026-11-04 03:04 UTC:** Current fb0a/fb651
candidate, audio-on 192p Reduced/simple visible sea, no shrubs/AA/shadows/
metal/ripple, one thread and direct present: 15s physical run
`20261104T030158Z-device-game-9545dbe7d440` measured **25.04 FPS / 50.09
actual Game::counter ticks/s**, late presents 25.1/25.2/24.9, p95 44.41ms,
no intervals over 250ms. Fixed-schedule count was 901 / 60.01Hz; it must not
be mistaken for the actual game-counter speed. Audio active (51 then 84 plays,
22 then 21 busy slots), 3 underruns. Peak cgroup 491,696,128 B, clean teardown,
runtime image reused with zero copied bytes. Among tested audio-on scenes this
is slower than Pokitaru 28.58 and late Umbris ~28; prioritize Kalebo after the
serial Veldin 18 baseline. No game-data checks or new game deployment.

**Umbris device baseline, 2026-11-04 03:01 UTC:** Same deployed fb0a/fb651
game/runtime as Pokitaru, audio-on 192p Reduced/simple sea, no shrubs and no
optional reuse/spark switches: 75s physical run
`20261104T025705Z-device-game-a778588049c2` had late gameplay present windows
28.0/28.0/28.0 FPS and a 1,298.5ms interval at 30.51s during the intro.
Whole-run FPS 32.94 includes intro; actual counter was 4,198 / 75.007s =
55.97Hz, which does not isolate gameplay ticks (fixed-schedule count 4,429 /
59.05Hz). Audio route active with 1–2 SPU voices, zero sounds reported and
5 underruns; speaker audibility here not independently confirmed. Peak cgroup
459,956,224 B, clean teardown, runtime image reused with zero copied bytes.
No game-data checks. Kalebo III 16 and Veldin finale 18 follow serially on
the same deployed candidate.

**Pokitaru device baseline, 2026-11-04 02:55 UTC:** Current game candidate
`20261104T024017Z-build-5a6dc03e181d/candidate`, ABI `024736Z-abi-3dcbba11ca12`
and runtime `20261103T084822Z-build-bridge-runtime-0eb70131681b/candidate`
ran audio-on Pokitaru 11 at 192p Reduced with simple sea, no shrubs, 1 thread,
no AA/shadows/metal/ripple and direct present. Physical 15s run
`20261104T025152Z-device-game-5f2d532143fc` measured **28.579 FPS / 56.224
actual ticks/s**, last successful present windows 27.0/29.1/29.5, 4 audio
underruns; the >30 FPS and 57–63 tick goals remain open. Old comparable result
was 28.568/56.604. Current game release fb0a872a8856b11c52b2a66d633911a03725d9bd1f7149ef001c24997d6069d5,
runtime fb651f48e6f16689251ad034e87934c850095a1bf07e182cbf1d2741470d7eed;
backups f53d/5704 and ef017/8a04 remain. Game delta transferred 12,075,729 B
and reconstructed 90,889,180 B on SD2; runtime delta transferred 6,250 B and
reconstructed 361,193 B. Tmpfs stages cleaned, runtime image moved with zero
copied bytes, foreground/loop/cgroup cleanup passed; no game-data rechecks.
Next run same candidate audio-on Umbris 07 (75s), Kalebo III 16 (15s), Veldin
finale 18 (15s) with the same base options. Umbris's full-run actual Hz includes
the long intro and does not independently establish gameplay-only tick speed.

**Device reconnected, 2026-11-04 02:42 UTC:** SSH at 192.0.2.6 accepts the
established credentials. SD2 `/dev/mmcblk1p1` was mounted read/write and muOS
was in the foreground with no ReRAC/display worker. Under one guarded cleanup,
obsolete game 5c04… and runtime b566… were removed; interrupted transfer run
054044 was already absent. The exact plan and receipt are in
`work/handheld/20261104T0242-sd2-retention/`. Retain current f53d/ef017 and
older 5704/8a04, the shared dataset and saves. No data checks or runtime-image
copy. Current-source ARM build `20261104T024017Z-build-5a6dc03e181d` and
target ABI `20261104T024736Z-abi-3dcbba11ca12` passed. Deployment of that
batch and the 084822 runtime, followed by one audio-on Pokitaru run, is in
progress; do not recheck game data or copy the runtime image.

**Single-cell line allocation experiment dropped, 2026-11-03 11:53 UTC:**
Temporary 114229 Umbris census counted 56,436 one-cell and 23,875 multi-cell
cached misses among 90,000 computed lists (9,689 uncached). A transient/cached
inline-one-cell implementation passed five focused cache tests and independent
review. In matched 60s native Umbris, current 114911 versus baseline 113626
showed class-882 .1954 vs .1938 ms/tick at the same 29.1 calls, moby stage
.6355 vs .6140, and 330.56 vs 331.73 FPS; cache counts matched. No gain was
established, so the implementation and its experiment-specific test were
removed. Retain the earlier line-pass allocation removal and use the pretrial
113626 candidate as local reference. No device writes or game-data checks.

**Line collision allocation removal, 2026-11-03 11:40 UTC:** Current source
streams mapped XY collision cells without allocating the temporary list and
calculates the ray's normalized direction only when a moby passes the same
eligibility gates. Consecutive deduplication, first-cell/terminator behavior,
candidate order and pose-cache accesses remain unchanged. Independent review
and three focused traversal, mesh and primitive-hit tests passed. Matched
audio-on native Umbris 60s screens 113455 (frozen pre-change) and 113626
(current) had identical intro lengths, 29.1 class-882 calls/tick across 16
post-intro windows, and byte-identical captured PCM. Mean class-882 time was
.2008 vs .1938 ms/tick and moby stage .6401 vs .6140; FPS 331.39 vs 331.73,
both ~59.85 actual ticks/s. These are directional native measurements; the
host lacked an audio device and physical Umbris audio/performance remain
unmeasured. This change, the audio mixer and focus scan postdate ready ARM
104043; batch them at the next device-access build. No SD2 writes or game-data
rechecks were made.

**Umbris projectile collision census, 2026-11-03 11:30 UTC:** Temporary
native audio-on `20261103T112550Z-vertex-data-render-bd5afb97af08` sampled
11 windows of 5,000 class-882 shot updates each. The line queries produced
zero hits and cost 14.45–17.12 ms per window; the conditional sphere queries
ran 5,000 times/window, hit 75–155 times and cost 9.30–12.12 ms/window.
Class 882 averaged 0.163 ms/tick across its 21 reported windows. The probe was
removed. Neither query may be skipped solely because the sampled lines missed:
wall/actor hits and pose-cache side effects remain game behavior. This run had
1–2 active SPU voices and zero underruns but did not establish audible speaker
playback; physical audio-on Umbris still needs measurement. No device or game
data check occurred. Investigate exact query work only if its likely saving
justifies another local screen; the bounded-LRU improvement is already pending.

**Empty camera-focus scan, 2026-11-03 11:20 UTC:** Kalebo's temporary native
profile `20261103T111101Z-vertex-data-render-9ea377645e33` found the focus
set empty in all 1,200 sampled type-0 updates and its sphere query cost
~0.158–0.163 ms/tick; avoidance cost ~0.118–0.122. The first probe build
111001 failed because its setup was inserted in the wrong function; the
corrected probe was removed after measurement. Current source skips only
unused hit geometry when the focus set is empty, while retaining the original
grid traversal, broad phase, ordered pose-cache accesses and all normal work
when focus targets exist. A focused synthetic test compared the entire pose
cache, including round-robin eviction, preseeded stale entries, slot tails,
different flags, ignored mobys, invalid bounds and a subsequent real query;
it passed. Independent review found no blocker. Audio-on native Kalebo
`20261103T111701Z-vertex-data-render-3f522d5d5942` vs 105843 measured
camera update .188–.192 vs .309–.312 ms/tick and 289.98 vs 285.16 FPS;
10-second PCM, captured frames and reported cache activity matched. Native
data is directional only; neither this change nor the audio block mixer is in
the ready ARM candidate 104043. Batch both for the next device-access build.
Frozen-current Pokitaru screen `20261103T112027Z-vertex-data-render-f2afca6bb788`
versus 110219 also reduced final camera-update windows from .102–.105 to
.072–.077 ms/tick; native FPS was 339.59 vs 335.92, with 895 ticks and
18/5 active voices in both, zero reported underruns. Device effect is unknown.

**Exact audio block mixer, 2026-11-03 11:02 UTC:** Current source accumulates
independent SPU voices in order within each 200-sample IOP interval, then
applies reverb and master in sample order. Partial calls stop at the next IOP
boundary and the unusual >48-voice case keeps the original scalar path.
Focused tests passed for uneven interval sizes, stream transitions, voice
stops/restarts and a 12,000-sample reverb glide with an audible tail. Independent
review found no correctness blocker. Local Kalebo audio-mixing runs with frozen
pre-change `20261103T105801Z-vertex-data-render-9c6e932a4ea7` and current
`20261103T105843Z-vertex-data-render-2a457d406710` produced byte-identical
10-second PCM and matching captured frames, with 17/23 active voices at
ticks 600/1200 and zero underruns. Last-three `camera_finish` windows fell
from .543/.524/.541 to .457/.426/.450 ms/tick; overall native FPS was flat
(284.84 vs 285.16). Device impact remains unknown. The native performance
summary incorrectly reports `audio_enabled:false` because its shared checker
was not given the native audio setting; actual `RC_AUDIO=1`, WAV output and
voice activity are in the render command/log. The native renderer now passes
its requested audio setting into that report; the handheld lane is unchanged.
This mixer postdates 104043 and is not on device.
Pokitaru frozen native screen `20261103T110219Z-vertex-data-render-ed977bfe801d`
versus 104933 measured 335.92 vs 338.66 FPS and last-three sound/camera-finish
windows .108/.096/.101 vs .118/.105/.110 ms/tick; both had active audio and
zero reported underruns. Their realtime WAVs differed while game activity also
varied; a deterministic frame-660 comparison 110514/110556 produced byte-identical
10-second PCM, resolving the uncontrolled comparison for that fixed scene.

**Latest ready ARM batch, 2026-11-03 10:48 UTC:** The stabilized pending
source batch built successfully as
`20261103T104043Z-build-1516128ec2da/candidate` (vertex-data textures,
ThinLTO), and target ABI `20261103T104757Z-abi-fbf45537b2c9` passed. It
includes the Veldin collision LRU and hopper batching, Kalebo traffic change,
and previously locally screened Pokitaru/Umbris options described below.
Build took 412 seconds, ABI about 8 seconds. Pair with the already-built
`20261103T084822Z-build-bridge-runtime-0eb70131681b/candidate`; retain
092529/093241 as host-side fallback. It has not been deployed or measured on
the handheld. SSH at 192.0.2.6 reported no route at 10:40; no SD2 writes,
runtime copy or game-data checks were made for this build.
Frozen-native Pokitaru level-11 comparison, 15 seconds with audio mixing:
pre-LRU `20261103T104833Z-vertex-data-render-cb20dc5c872d` and post-LRU
`20261103T104933Z-vertex-data-render-f69c1e4bc3b3` measured 334.18 and
338.66 FPS respectively, both 896 actual ticks; 5 voices and zero reported
underruns at tick 1200. The last three cache hit/miss/eviction windows matched
exactly, while moby scheduler means were .344/.345/.336 vs .343/.350/.341
ms/tick, so there is no clear native tick-cost improvement in this scene.
These local rates do not establish device performance.

**Veldin collision LRU, 2026-11-03 10:29 UTC:** An eviction probe
`20261103T101819Z-vertex-data-render-46fc7a78a5cd` found about 5,935–6,046
static-line cache evictions per 120 ticks, with 9.3–9.4 ms spent selecting
victims by scanning 512 entries. Current source replaces that scan with an
indexed, bounded least-recently-used list; world results and the fresh dynamic
moby pass are preserved. Focused `immutable_line_cache` (4 tests) and
`moby_mesh_line_hits_top_face_after_the_world` (1 test) passed, including
multiple cell-budget evictions, recycled slots and mesh-owner replacement.
Audio-mixing native screen `20261103T102627Z-vertex-data-render-16e8e26ef125`
versus 100142 measured 332.54 vs 328.12 FPS; last-three-window class-749
means were 0.370 vs 0.451 ms/tick and moby tick stage 0.914 vs 1.002.
Cache hit/miss/eviction counts matched across those windows. These are native
directional results, not handheld measurements. This change, Veldin hopper
batching and Kalebo traffic are pending the next batched ARM build. No device
write was made; SSH at 192.0.2.6 currently reports no route.
The earlier audio-on Pokitaru physical diagnostic 063051 also reported 2,023
and 2,194 cache evictions in its last two 120-tick windows; the same LRU change
is therefore activated there, although its device-side saving is unmeasured.

Follow-up temporary ground-moby census
`20261103T103136Z-vertex-data-render-e85f4248010a` sampled two sets of
10,000 flags-0x22 calls. Of 47,210 and 45,952 candidates, 41,831 and 42,314
had no collision mesh and could potentially be rejected before broad phase.
However, the entire instrumented moby pass cost only 11.5–11.7 ms per 10,000
calls on native, including census overhead. The probe was removed; do not
prioritize this small opportunity without device evidence.

**Veldin hopper joint batching, 2026-11-03 10:08 UTC:** Current source combines
the three joint evaluations used by each class-1906 hopper only when every
chain is nonempty and independently contains all earlier ancestors; partial,
malformed, missing and otherwise unsafe chains fall back to separate calls.
The normal scale/rows/position transform is unchanged. One-shot probe
`20261103T095341Z-vertex-data-render-777fc9b6046a` found the actual chains
eligible, with identical joint bits and 350 vs 236 microseconds per 24
isolated rounds. Synthetic malformed/partial/snapshot/modifier differential
tests and a real level-18 test of 18 hoppers across 16 ticks (including a
missing-list fallback) passed. Audio-mixing native diagnostic
`20261103T100142Z-vertex-data-render-e7238de64b86` versus 094701 measured
class 1906 at 0.204 vs 0.359 ms/tick (18 calls) and total moby scheduler
0.982 vs 1.133; native FPS 328.12 vs 324.69. Directional native data only;
this change is pending alongside Kalebo traffic, not in ARM candidate 092529.

Temporary Veldin class attribution `20261103T100542Z-vertex-data-render-46842959d65a`
found all 1,920 sampled toad updates in wander state, with wander ~0.366
ms/tick, post-wander ground ~0.053–0.067, pre ~0.012 and target ~0.0026.
No sampled toad `walk` calls. Hopper joint work after batching was ~0.19–0.20
ms/tick. Values include timer overhead and nested scopes; the probe was removed.
Focus next on the wander collision path, not target/region caches. The ready
device build remains unmeasured; keep current source changes in a pending batch.
Follow-up temporary `20261103T101057Z-vertex-data-render-9976f03e04d2` broke
1,920 toad moves per window into first ground 15.7–17.1ms, line 7.55–7.70ms,
sphere 6.42–6.67ms and second ground 0.49–0.76ms (totals per ~120 ticks;
timers add overhead). Sphere made 1,920–1,957 calls with 1,913–1,920 misses
and no stationary world/moby hits. The repeated-sphere early-exit idea has no
measured applicability here; the existing second-ground reuse covered
1,651–1,671 moves. All 1,920 line checks ran, so deferring their setup also
has no observed benefit. Probe removed; no behavior change or device access.

**Kalebo traffic path borrowing, 2026-11-03 09:45 UTC:** Level 16's 90 air
vehicles formerly cloned their entire spline in every flight update. Current
source borrows it briefly for initialization and each pose; mutation, audio,
RNG and invalid/empty-path behavior remain unchanged. Independent review and
the real level-16 `air_traffic_groups_spread_along_their_paths_and_keep_their_spacing`
fixture passed (90 vehicles, sounds, spacing and exhaust). An additional
synthetic test forced both accepted and rejected offscreen repositioning with
a real view and checked sound-active behavior and RNG order; it passed.
Audio-mixing native whole-system diagnostic
`20261103T094233Z-vertex-data-render-dec4689c2c94` vs frozen baseline
`20261103T093546Z-vertex-data-render-bad2ce8fbbf4` showed combined classes
1667–1671 approximately 0.126 vs 0.135 ms/tick across the final six windows;
FPS 164.29 vs 161.70 (high-overhead native measurements, directional only).
This change and the small smoke-threshold change below postdate ready ARM game
092529. Keep that device candidate as fallback and batch pending changes while
SSH is unavailable; no additional SD2 writes or game-data verification.

The same Kalebo local baseline found sea/reflection work (~0.044 ms/frame) and
the current upload pool had no late allocations. Omitting sea in diagnostic
`20261103T093737Z-vertex-data-render-0a8268c53489` reduced changing meshes
but showed no useful local FPS gain; this is not a playable preset and is not
a device timing. Audio mixed into a non-silent WAV; the host had no playback
device. The historical 22.13 FPS / 44.27 ticks/s level-16 device result was
audio-off and predates recent optimizations.

**Exact smoke thresholds, 2026-11-03 09:33 UTC:** Current source replaces two
PS2 multiply/convert operations for a byte-sized type-11 smoke life with
integer `3*N/4+1` and `N/4+1`. Independent review and exhaustive comparison
for all 256 inputs passed. This small change was made after ARM snapshot
092529, has not been benchmarked, and remains pending for the next source
batch; do not rebuild or rewrite the device executable for it alone.

**Exact type-11 curve cache, 2026-11-03 09:25 UTC:** Temporary count-only
probe `20261103T091203Z-vertex-data-render-93594df94895` found 1,098,005 hits
in 1,200,000 calls (91.5%) for repeated raw `(size, life)` values by particle
slot. The probe was removed. The current implementation caches only the exact
PS2-bit intermediate coefficients independent of the timer, preserving the
original discriminant, square root, divisions and root selection. Keys are
rechecked each call, including after slot reuse; cost is about 56 KiB per
particle system, no per-update allocation. Independent review, raw-bit
differential test and real pool-slot/level-reset wiring test passed. Native
deterministic Umbris frame 3000 `20261103T092003Z-vertex-data-render-e1824cef550b`
was pixel-identical to 083849. Audio-mixing native 60s
`20261103T092340Z-vertex-data-render-0d68619f7543` versus 090210 showed
0.2833 vs 0.3126 ms/tick particle stage across post-intro windows (~9.4%
lower), with essentially unchanged sprite counts; FPS 336.07 vs 328.74.
This is directional native evidence, not a device result. The combined game
`20261103T092529Z-build-b899220db99f/candidate` and
matching ABI `20261103T093241Z-abi-c728a298e1a8` passed; this is the latest
ready device game, paired with unchanged already-passed runtime 084822. The
previous ready game/ABI 090433/091146 remain usable as host-side fallbacks.

**Selective Umbris sparks, 2026-11-03 08:47 UTC:** The local 60s gameplay
census `20261103T082937Z-vertex-data-render-b593d8f233ad` averaged roughly
1,399 additive and 507 normal sprites per frame, mostly types 11 and 15. A
temporary visible-particle census `20261103T083225Z-vertex-data-render-411fc717ecc7`
found ~660–770 distant, translucent additive type-11 children per frame;
the probe was removed. Default-off `RC_REDUCE_DISTANT_SPARKS=1` now omits a
stable half only when type 11, child generation, sprite, additive, alpha <127
and camera depth >=60. Selection happens after normal culling, FLAG_DRAWN and
sorting; simulation/RNG, nearby/root effects, normal particles, all other
types and depth-writing particles remain intact. Focused predicate test and
independent review passed. Deterministic gameplay captures 083849 on vs
084153 off were coherent, with 1,286 pixels (0.42%) changed, localized to
distant battlefield effects. Same-binary 60s audio-mixing native runs
`20261103T084358Z-vertex-data-render-bb299be2558c` on vs
`20261103T084524Z-vertex-data-render-4a3f7e4d09f3` off averaged ~820 vs
1,183 additive sprites over 158 gameplay windows (~31% less); normal ~425
in both. Overall intro-mixed native FPS 326.51 vs 327.77 was flat; device FPS
and subjective motion quality remain unknown. New handheld switch is
`RERAC_HANDHELD_REDUCE_DISTANT_SPARKS=1`. Pair this
with the earlier reviewed options in one ARM deployment to avoid a second
~90MB SD2 write; benchmark Pokitaru and audio-on Umbris separately, with
and without the option as appropriate. No physical access or data rechecks.
The focused handheld client and forwarding tests passed. New runtime package
`20261103T084822Z-build-bridge-runtime-0eb70131681b/candidate`, ARM game
`20261103T084837Z-build-cbf05d5f5c33/candidate`, and target ABI
`20261103T085440Z-abi-bdbfd2ab0a53` all passed. That build includes both the
Pokitaru options and selective Umbris sparks. An exact type-11 CPU shortcut
was written after that snapshot: after the original PS2 subtraction, any coordinate
magnitude >=16 proves length >=10 and skips the unused distance square root.
The original calculation and returned bits remain for all nearer positions.
Independent review and a focused differential test (ordinary multi-axis,
10/16-bit boundaries, exponent-255 and 40,000 random raw inputs) passed.
Native deterministic Umbris frame 3000 `20261103T085832Z-vertex-data-render-d5d8c301f57b`
was pixel-identical to 083849. Audio-on native 60s
`20261103T090210Z-vertex-data-render-17ffb0243827` vs 084358 showed 0.3126 vs
0.3360 ms/tick in particle update across 16 post-intro windows (~7% lower),
with essentially unchanged sprites. This is directional, not device timing;
the combined ARM build `20261103T090433Z-build-51b315c91de2/candidate` and
matching ABI `20261103T091146Z-abi-ccffb505179d` passed. That game includes
the shortcut and is superseded by 092529 above; both use runtime 084822.
No repackaging or data recheck.
Current client differs from frozen runtime 075802; for a physical run of the
older candidate, temporarily restore that candidate's exact client and then
restore current source, or use the new runtime when its build succeeds.

**Experimental larger FX banks, 2026-11-03 08:25 UTC:** A temporary local
topology census `20261103T081504Z-vertex-data-render-40ee866aaf39` found
1174/1200 and 1168/1200 same-topology comparisons for list-1 callback slots
1 and 2, respectively, with zero >320 samples. The probe was removed. Current
source has default-off `RC_LARGE_RETAINED_FX=1`: a lazy separate 320-vertex
uniform tier, retaining the original 16-vertex tier and normal large fallback.
Independent review and two focused synthetic word/slot transition tests
passed. Frozen native captures 082121/082304 were pixel-identical. Same-binary
Pokitaru screens `20261103T082352Z-vertex-data-render-8439539a2368` on and
`20261103T082430Z-vertex-data-render-35c5659ce9ae` off measured 321.60 vs
322.15 FPS (no meaningful difference); late modified meshes averaged 1.1 vs
1.4 per native frame. The large tier did activate: on-log's old misleading
"retained small FX" messages show callback slots with 40 and 32 vertices;
the message now includes capacity. Local results don't establish Mali speed,
and this change is absent from ARM 075813. Avoid another ARM build/device
write for it until there is a reason to test; prioritize the already-built
candidate's audio-on Pokitaru result when SSH returns.

**Changed-mesh owners, 2026-11-03 08:15 UTC:** Existing diagnostics now
annotate mesh-change reports with up to three entity names and FX retained
status; local probe `20261103T081126Z-vertex-data-render-8b52d2b2dfbf` passed.
In late 300-frame native samples, sea draws 5/6/7 had 650/560/798 vertices and
14 changes each; list-1 callback draws 0/1/2 had ~400–440/200/120 vertices
and 54–57 changes. All used nonretained FX materials. At 48 bytes/vertex and
a 16KiB uniform limit, callbacks 1 and 2 fit a possible larger retained bank,
while callback 0 and sea meshes do not. Larger banks need separate tiers to
avoid inflating uploads for 4/16-vertex effects. Applicability and Mali speed
are not yet measured. Diagnostic is local only and absent from ARM 075813.

**Umbris hitch investigation, 2026-11-03 08:07 UTC:** The audio-off sweep
`20261103T024138Z-device-game-9962397ecdcf` recorded 1,011.74ms ending at
30.801s (near intro→gameplay) and 2,037.97ms ending at 60.710s; two events do
not establish a periodic cause. The final interval was recorded before report
I/O, screenshot and diagnostic glFinish. A newly created texture array appears
in the nearby log, but neither causality nor its time is established; first-use
render asset/pipeline work is a hypothesis. The old upload pool was also
allocating heavily and has since changed. The quickest discriminator is one
75-second audio-on Umbris level 07 run using existing whole-system timings,
which gives a former-endpoint hitch time to appear in a completed timing batch;
this is attribution, not acceptance FPS. No new instrumentation or dataset
reverification is needed first.

**Index-retention experiment, 2026-11-03 07:55 UTC:** Pokitaru local probe
`20261103T073949Z-vertex-data-render-5322df83d676` found 99% of compared
modified dedicated indices unchanged in its final ten samples (83–93
comparisons per 60 frames). New default-off `RC_MESH_REUSE_INDEX=1` keeps a
dedicated index allocation only for identical source bytes and layout with
matching resident BufferId/range and sufficient capacity. Source snapshots
are bounded; removed, modified-without-extraction and nonindexed cases evict.
Changed or externally replaced buffers take Bevy's existing allocation path;
unchanged GPU contents may be compacted and must not be overwritten. Focused
GLES test passed with same-buffer compaction, external smaller allocation,
changed indices, changing vertices, resize and empty mesh. Native same-binary
15-second screens `20261103T075110Z-vertex-data-render-b00883b6defc` on vs
`20261103T075509Z-vertex-data-render-e5b50eab0735` off measured 320.10 vs
314.42 FPS (noisy). Deterministic same-frame captures
`20261103T075625Z-vertex-data-render-f3498ef22002` on and
`20261103T075648Z-vertex-data-render-eb5cbbe5a5ce` off were pixel-identical;
the small differences in real-time performance captures reflected timing.
Not included in ARM candidate 072939; new ARM snapshot
`20261103T075813Z-build-b412c6abfd73` and runtime snapshot
`20261103T075802Z-build-bridge-runtime-ada8421af5a9` passed packaging/build;
target ABI `20261103T080719Z-abi-cd751dd3d6ce` and focused client, device
forwarding and vendor-patch provenance tests passed. The device switch is
`RERAC_HANDHELD_REUSE_MESH_INDICES=1`. No physical result, dataset rechecks or
device writes. The oldest authorized runtime cleanup path is
`/mnt/sdcard/rerac/lab/releases/sha256-b566a2906bd2196ff53f9241c3bd9f5c568c2679d8323bb91425a2b2b22bd69e`,
and the oldest authorized game cleanup path is
`/mnt/sdcard/rerac/lab/releases/sha256-5c04d99d5aada58776ae3efaf690bf6659a78fa98c5b40ebe3909723c30539a2`.
Apply the SD2/idle guard, journal and delete those exact paths together before
publishing the replacement releases; retain current f53d/ef017 and 5704/8a04.

**New candidate ready, 2026-11-03 07:39 UTC:** ARM game
`20261103T072939Z-build-21b8527428f1/candidate`, runtime
`20261103T072925Z-build-bridge-runtime-8cdf0ee90fbe/candidate`, and target ABI
`20261103T073859Z-abi-fc6d7cf8ce44` passed. The bundled game adds the guarded
hidden-hero and rigid low-LOD pose improvements below, plus opt-in dedicated
vertex-buffer reuse (`RERAC_HANDHELD_REUSE_MESH_VERTICES=1`). The hidden-hero
option is `RERAC_HANDHELD_SKIP_HIDDEN_HERO_PALETTE=1`; both default off.
Native opt-in vs control measured 316.79 vs 309.52 FPS (noisy), and profiling
showed allocation scope 0.0618 vs 0.0737ms/frame locally. A focused real GLES
test covered updated vertices, changed indices, resize and empty-mesh fallback;
the vendor patch provenance test passed. Overwriting buffers can stall Mali,
so compare enabled and disabled on the actual device before choosing it. No
physical result yet. SSH to 192.0.2.6 returned no route; MTP was available
previously. Reconnect, use the SD2/idle guard and existing USB delta staging,
then benchmark Pokitaru level 11 with normal audible audio and simple sea.
Before publication delete only the oldest authorized game 5c04… and runtime
b566… after the guard, retaining current f53d/ef017 and older 5704/8a04.
Do not recheck game data; staged game delta still reconstructs a full ~90MB
SD2 executable. Do not copy a new 55MB runtime image for each run.

**Guarded hidden-hero palette experiment, 2026-11-03 06:55 UTC:** In sampled
Pokitaru native runs the generic gameplay hero's static palette was active
11/11 times (111 joints; 8 cached, 3 uncached), while the visible hero uses
a separate palette. Opt-in `RC_SKIP_HIDDEN_HERO_PALETTE=1` now skips that
generic palette only when the selected group's entities are all actually
SpawnHidden and no metal pass reads it; new/untagged groups and metal keep
their poses, and state/snapshots remain available to attachments. Independent
review and existing pose restore test passed. Same frozen binary native
`20261103T065102Z-vertex-data-render-bcc141dc729a` vs
`20261103T065322Z-vertex-data-render-32933954372a` measured palette means
0.0224 vs 0.0268ms/frame; FPS 314.25 vs 310.60 (noisy). Deterministic frame180
captures `20261103T065436Z-vertex-data-render-b3af2e58ff85` and
`20261103T065503Z-vertex-data-render-612019e12906` were pixel-identical.
Also hold the exact rigid dynamic low-LOD pose skip: native
`20261103T064022Z-vertex-data-render-026aa05fcffe` skipped 9–25 poses/frame
and reduced dynamic upload ~0.0121→0.0104ms/frame, with total FPS noisy.
Neither change has been measured on handheld; bundle them, do not rewrite a
90MB game for either alone. Current deployed f53d/ef017 remains 28.568 FPS /
56.604 actual ticks with normal audio and simple sea. No data rechecks.

**Current-device profile, 2026-11-03 06:30 UTC:** Whole-system diagnostic
`20261103T063051Z-device-game-0376a9d7a6e1` used current f53d game, normal
audio and simple sea; profiling overhead reduced it to 24.12 FPS, not an
acceptance result. Late per-frame CPU/wall inclusive scopes: static publication
1.45–1.57ms, dynamic upload 1.15–1.23ms, moby visibility 1.00–1.03ms, palette
0.58–0.90ms, vertex prepare total 1.40–1.44ms, render prepare-assets 4.45ms,
render-submit 15.9–16.2ms CPU / 17.0–17.5ms wall; scopes overlap and profiler
adds overhead. Audio had five underruns, peak cgroup 480,923,648 B, teardown
clean; no game data recheck or runtime-image copy. Local cleaned client no
longer matches deployed ef017 runtime's optional linear flag, so the runner's
strict current-client gate requires temporarily restoring the client from
runtime candidate 055345 for another same-runtime physical run, then restoring
the cleaned client, until a future runtime deployment supersedes it. This is
not a reason to rebuild or recheck game data.

**Minimal-detail comparison, 2026-11-03 06:26 UTC:** Same f53d game and ef017
runtime, normal audio and simple sea, `20261103T062641Z-device-game-80870e2f371f`
measured 28.48 FPS / 56.77 actual ticks vs 28.57 / 56.60 at Reduced detail;
last present windows 27.2/28.7/29.5. High-detail actors fell 22→12 but no
material speed benefit, so retain Reduced. Terrain LOD remained default.
Four audio underruns, 470,454,272 B peak cgroup, clean exit, no data recheck
or runtime-image copy. Linear audio was neutral and was removed from current
source; the already-deployed candidate still contains the disabled option.
Five old host-backed SD2 run directories were deleted in one guarded operation
with `20261103T062525Z-device-status-8605e9c7fb2b/cleanup-journal.jsonl`.

**Linear-audio device comparison, 2026-11-03 06:22 UTC:** Same game/runtime
and simple sea `20261103T062254Z-device-game-7d59431c7577` with game audio and
experimental 48kHz linear interpolation measured 28.527 FPS / 56.12 actual
ticks, final present windows 27.6/28.6/29.3. Normal interpolation immediately
before measured 28.568 / 56.604; no meaningful benefit here. Four audio
underruns, no ALSA/PipeWire errors, 481,226,752 B peak cgroup and clean exit;
runtime image copied zero and no dataset recheck. Subjective linear-audio
quality remains unconfirmed; keep normal audio for subsequent experiments.
The MTP archive stage was removed; exact-path cleanup is journaled in
`20261103T061441Z-device-status-71cfe77a869c/cleanup-journal.jsonl`.

**Bundled simple-sea result, 2026-11-03 06:18 UTC:** Physical audio-on
Pokitaru `20261103T061837Z-device-game-8a15d86c40a7` measured 28.568 FPS /
56.604 actual ticks/s, final present windows 27.1/29.0/29.5, versus 27.583 /
54.90 for the prior visible-water build. Below the >30 / 57–63 target. Four
audio underruns, no ALSA/PipeWire errors, peak cgroup 478,351,360 B, unforced
clean exit. User-confirmed sound in earlier audio-on runs. Active game release
f53d7870edd6372fb933ed7c92dd04f9c50bf2c0b80a995f4283bf6acf5096e0 is
`20261103T055404Z-build-4fa1df850fb0/candidate`, backups 5704… and 5c04…;
runtime ef0175a90a1f151dd3e89d15edb8b382bf241ae5852587c0d79a7a48baf266dd
is `20261103T055345Z-build-bridge-runtime-365d0308f20a/candidate`, backups
8a04… and b566…. MTP archive wrote 7,401,707 B to SD2 at ~3.7MB/s and
publication reconstructed 90,793,864 B; runtime image copy zero, no data
recheck. Exact failed-run/runtime removals are journaled in
`20261103T061441Z-device-status-71cfe77a869c/cleanup-journal.jsonl`; cleaning
the published USB stage and a same-binary audio-linear comparison are pending.

**SpawnScene split, 2026-11-03 06:09 UTC:** One extra diagnostics marker and
the focused clock-preservation test passed. Native audio-on Pokitaru
`20261103T060919Z-vertex-data-render-0f4d6484f3ab` with whole-system wrappers
off measured steady SpawnScene 0.021ms and PostUpdate 0.764ms wall/frame.
SpawnScene is negligible locally; much of the previous whole-system residual
is likely profiling overhead, not a justified optimization target. No device
or dataset access. The new marker is absent from already-frozen ARM candidate
055404 and is only active during CPU diagnostics.

**Local whole-system attribution, 2026-11-03 06:03 UTC:** Frozen Pokitaru
`20261103T060311Z-vertex-data-render-7504ee60eb72` with normal audio and
whole-system instrumentation measured 1.845ms/frame in spawn/post locally;
PostUpdate body/deferred sum was ~1.201ms, leaving an approximate 0.645ms
residual (inclusive timings do not partition strictly and SpawnScene is not
wrapped). Top local bodies: gameplay.upload 0.0718ms, moby occlusion 0.0655,
world-index compact 0.0555, mark-dirty 0.0542, palette upload 0.0523. This
high-overhead x86 diagnostic is not handheld timing or an FPS acceptance run.
MTP exposes SD2 with writable access flags and existing staged deployment
support, so when SSH returns consider USB staging for the ~6MB game delta
instead of repeating the failed Wi-Fi stream; preserve SD2 wear accounting.

**Bundled ARM candidate ready, 2026-11-03 06:01 UTC:** Game
`20261103T055404Z-build-4fa1df850fb0/candidate` and matching target ABI
`20261103T060123Z-abi-c9cc0065f726` passed. The small runtime candidate is
`20261103T055345Z-build-bridge-runtime-365d0308f20a/candidate`. The game
combines simple sea, exact convoy path borrowing, optional linear audio and
default-off actor-build tracing. Its physical FPS and subjective audio quality
are not yet established. SSH remains unavailable; the older failed transfer
is confirmed incomplete by MTP below. On reconnect clean only that exact owned
run after the SD2/idle guard, retain 5704… and 5c04… game backups, and publish
the bundled game via delta from 043108; retain 8a04… and b566… runtimes after
removing oldest 1cc5… before the small runtime delta from 050732. Reuse the
detached runtime image, never recheck dataset, and measure audio-on Pokitaru
with simple sea; leave audio-linear off pending subjective evaluation. No
physical run of this candidate has been made.

**Interrupted transfer status via MTP, 2026-11-03 06:00 UTC:** USB MTP is
connected and exposes SD2. The exact failed run's `result.json`, retained as
`work/handheld/20261103T054044Z-deploy-077f30744c91/mtp-device-result.json`,
reports unexpected end of data, cleaned tmpfs delta stage, and failure. Its
SD2 `incoming/` directory is empty and intended f6bcc… release is absent.
The exact SD2 run directory remains to clean after SSH/SD2/idle recovery;
MTP cannot launch the game. No shared data or user files were read or changed.

**Bundled candidate in progress, 2026-11-03 05:54 UTC:** Frozen small runtime
`20261103T055345Z-build-bridge-runtime-365d0308f20a/candidate` packages the
optional linear audio mode with an audio-required guard; its two focused
harness checks passed. ARM game `20261103T055404Z-build-4fa1df850fb0` is
building from a frozen snapshot combining simple sea, optional linear audio,
convoy borrowing and the default-off class-build trace. These options do not
turn off audio. User listening response is pending; physical impact is
unknown. Native audio trace `20261103T055131Z-vertex-data-render-0d3788aad5e0`
had active voices but no non-OFF reverb command, so reverb-off has no measured
Pokitaru benefit. SSH recovery for interrupted deployment is pending. Failed
deployment's intended release ID is f6bcc51658e839dacefa2e59b6361358792681a884f12076f67938ea66c69fe9;
inspect only owned staging and that exact release when device returns.

**Fighter math local screen, 2026-11-03 05:48 UTC:** Bounded per-simulation
raw-key endpoint/orbit cache passed the exact/collision test and independent
review. Native Pokitaru `20261103T054537Z-vertex-data-render-c395246cf7fb`
measured 314.856 vs 314.434 FPS for 053554 (no material change). Class 1319
averaged 0.1056 vs 0.1071 ms/tick; 48 path calls/tick, warm orbit hits 100%,
endpoint hits ~40–48%, with conflicts and normal path progression both possible.
The cache was removed after this neutral screen; its handheld effect is unknown. Audio-linear
focused tests passed after moving the option branch outside the voice loop;
latest local mixer 6.486→5.819ms/48k samples (5 voices) and
14.534→12.172ms (15 voices). Local 10-second comparison WAVs are
`20261103T052701Z-vertex-data-render-a8a262c470e3/audio.wav` (default) and
`20261103T052438Z-vertex-data-render-c01cd3afe14b/audio.wav` (linear). They
contain non-silent audio but have not been heard in this environment.

**Interrupted Pokitaru deployment, 2026-11-03 05:44 UTC:** After the user
restored access, SD2/idle preflight `20261103T053851Z-device-status-19ff660baca5`
passed and exact game release 73139… was removed with host journal there. The
delta publication `20261103T054044Z-deploy-077f30744c91` authenticated then
lost SSH (`Candidate transport failed (255)`, server not responding); no game
run started. Its exact owned staging/publication state is unknown until access
returns; inspect and clean only its paths after SD2/idle guard, preserving game
5704… and 5c04…, runtime image, dataset and saves. Do not recheck game data.
User was asked to reconnect. Local convoy borrowing test passed and screen
`20261103T053554Z-vertex-data-render-3122d6f50374` was 314.43 vs 311.99 FPS;
class1264 timings 0.039–0.041 vs 0.038–0.043ms/tick show no clear gain.

**Umbris local hitch investigation, 2026-11-03 05:33 UTC:** Local 60-second
`20261103T053018Z-vertex-data-render-e346143a350a` had one 211.9ms interval at
27.22s. A dynamic class 880 was built in the corresponding wall-time bracket,
but its CPU build took 0.098ms, so that operation does not explain the local
pause; this does not identify the separate 2.038s handheld hitch. Added
opt-in `RC_MOBY_BUILD_TRACE` timing on dynamic class-cache misses and a scoped
native runner option; no per-frame clocks. Pokitaru convoy source now borrows
raw path points rather than copying full paths on each update; a focused
raw-bit/wrapping test and local screen are pending. Independent review found
no spline mutations in the intervening operations. Device SSH remains refused;
the user was asked to restore it. No data rechecks.

**Built candidate / device offline, 2026-11-03 05:21 UTC:** ARM build
`20261103T051231Z-build-0adaf481177e/candidate` and matching ABI
`20261103T051942Z-abi-31059844c859` passed; the intended audio-on Pokitaru
simple-sea run could not start because SSH at 192.0.2.6 twice returned
connection refused. No device deletion, deployment or data check occurred.
When access returns, retain current 5704… and 5c04… game releases, remove
only 73139… after SD2/idle guard with journal, and delta from 043108 candidate;
reuse active runtime 8a04… and its image. Source now also contains a separate,
not-yet-device-tested opt-in linear audio interpolator, absent from this frozen
candidate. Focused timing/state test passed and local mixer timings were
6.929→5.232ms/48k samples (5 voices), 14.909→10.942ms (15 voices); these are
not handheld timings. Local audio capture is pending.

**Pool visual comparison, 2026-11-03 05:11 UTC:** Frozen candidate 050230
with QA hero/camera at the Pokitaru pool shows a full visible surface with the
explicit simplified layers (`20261103T051049Z-vertex-data-render-5677de41a262`)
and the original (`20261103T051132Z-vertex-data-render-6f9b67aa3839`). The
simplified water is somewhat smoother/less shimmery; both images are coherent.
The camera is a local visual check, not a performance comparison, and Batalia's
pool appearance remains unchecked. An ARM build combining the option with the
focused-tested NTSC and bubble changes is in progress for a single physical
audio-on Pokitaru comparison. No data rechecks.

**Physical no-light upper bound, 2026-11-03 05:08 UTC:** Audio-on Pokitaru
`20261103T050839Z-device-game-a928cd3d1d4d` measured 27.768 FPS / 55.204 actual
ticks, versus 27.583 / 54.90 with normal lighting. This is no meaningful gain;
global no-light is visibly dark and diagnostic only. Five audio underruns,
no client/ALSA/PipeWire errors, peak cgroup 474,071,040 B and clean teardown;
no data check, game copy or runtime-image copy. The current pool-focused native
visual capture uses the unchanged `20261103T050230Z-vertex-data-render-bb5938c1e9e7/candidate`.

**Pool and lighting screens, 2026-11-03 05:08 UTC:** Current-source native
`20261103T050230Z-vertex-data-render-bb5938c1e9e7` tested explicit
`RC_SIMPLE_SEA=1`: 316.31 vs 311.99 FPS (+1.38%, uncertain), with fewer pool
overlays but no useful view of the pools in its screenshot. It retains L0 and
L2 when gated on and one L1 always, omitting shimmer and the second L1; it also
affects Batalia pool ports and is not yet visually accepted. Native frozen
no-light `20261103T050450Z-vertex-data-render-e17ad69637a0` measured 309.58 vs
311.99 FPS and looked dark. Physical Mali no-light diagnostic
`20261103T050839Z-device-game-a928cd3d1d4d` is active with audio and the prior
game; it is not a playable result. Runtime 8a04a10a… is active, backups b566…
and 1cc5…; deploy transferred 6,052 B with no game or runtime-image copy.
Removed 274959… per `work/handheld/20261103T050747Z-device-status-81748da970e3/removed-releases.jsonl`.
An explicit native QA camera/hero hook is available for pool-focused captures.

**Sea-omission device diagnostic, 2026-11-03 04:59 UTC:** Same-game audio-on
Pokitaru `20261103T045958Z-device-game-ab58a77f3325` with sea hidden measured
29.264 FPS / 58.328 actual ticks/s, versus 27.583 / 54.90 with the sea visible.
This is a diagnostic upper bound, not a playable result: sea is invisible and
even its average remains below 30 FPS. Audio ran with five underruns, peak
cgroup 480,727,040 B and clean teardown. Runtime `b566a290…` is active, with
backups 1cc5d935… and 27495996…; removal of 10f5… is journaled at
`work/handheld/20261103T045846Z-device-status-dd242a62859d/removed-releases.jsonl`.
Its delta transferred 6,002 B and reused the runtime image without copying;
game releases are unchanged and game data was not rechecked. NTSC timer and
bubble-cache focused tests passed; their combined native effect was unclear.
The old wrapper-count note below is historical: `vertex-data-native` now expects
the ten tests it actually runs.

**Sea uniform experiment, 2026-11-03 04:52 UTC:** A locally screened variant retained pool meshes and updated scrolling/alpha through per-slot uniforms. `20261103T045233Z-vertex-data-render-84b6bd3c32cb` measured 313.68 FPS versus the earlier 325.29 control and 311.99 immediate pre-change screen; mesh modifications fell 1.5→1.3/frame but vertex-buffer modifications rose 2.4→3.5. Images were coherent and focused tests passed, but the gain was not established, so the variant was removed without an ARM build/device write. Keep the simpler 4-tick pool reuse in the active 5704… release.

**Pokitaru retained-pool device result, 2026-11-03 04:39 UTC:** Audio-on 192p `20261103T043937Z-device-game-927ed966eef4` measured **27.583 FPS / 54.90 actual ticks/s**, late windows **26.6/27.7/28.5**, versus 26.630 / 53.13 before retaining Pool effects. Four audio underruns, no ALSA/PipeWire errors, peak cgroup 471,519,232 B and clean teardown; user previously confirmed sound. Still below >30 FPS / 57–63 ticks. Active game `5704a17803b3ee5c8070c4d75e13250962333c672189eaa300fa190bc5b00c36` is `20261103T043108Z-build-d92722adb7a4/candidate`; backups 5c04d99d… and 73139e49…. Runtime 1cc5d935… with backups 27495996… and 10f5f9a8…. Delta transferred 7,120,085 B and reconstructed 90,790,664 B; runtime image copy zero. Exact removed c012… journal is `work/handheld/20261103T043753Z-device-status-c4af5109ff74/removed-releases.jsonl`. No game data rechecks. Local particle census `20261103T044210Z-vertex-data-render-92e8e5aa8056` found up to 460 live including 60 type-34 bubbles at tick720, drained by tick1200. An NTSC timer shortcut and raw-yaw bubble trig cache are in the working tree; focused tests pending.

**Retained pool effects candidate, 2026-11-03 04:28 UTC:** Native Pokitaru screen `20261103T042835Z-vertex-data-render-4065903557c8` with sea enabled measured 325.29 FPS vs 314.74 control `20261103T041827Z-vertex-data-render-68fe4ad41cb0` (+3.35%) with visually similar image; last-window mesh modifications fell 2.2→1.5 per frame. `RC_HALF_RATE_SEA_ANIMATION=1` now also retains each Pool pass for up to four ticks, preserving every-tick callbacks/visibility/material order while intentionally holding UV scroll/alpha for up to three ticks. Owner/pass/bucket/level and rewind guards plus one focused test and independent review cover reuse; a handheld measurement is pending. A prior frozen-binary `RC_SEA=0` diagnostic reached 348.52 vs 314.74 FPS and almost removed mesh modifications, but sea omission is diagnostic only. No game data recheck.

**SD2 run cleanup, 2026-11-03 04:18 UTC:** Removed seven completed, host-backed run directories from SD2 and retained the latest `20261103T041525Z-device-game-63f6f1562e5a` with its reusable runtime image. Exact paths: `work/handheld/20261103T041525Z-device-game-63f6f1562e5a/sd2-cleanup.jsonl`. Release/data/user content was untouched.

**Pokitaru combined low-LOD/audio improvement, 2026-11-03 04:15 UTC:** Physical audio-on 192p `20261103T041525Z-device-game-63f6f1562e5a` measured **26.630 FPS / 53.13 actual ticks/s**, last windows **25.6/26.4/27.8**, versus 25.630 / 51.260 for the prior candidate. Audio mixed with four underruns; no ALSA/PipeWire errors. User confirmed hearing device audio earlier. Candidate combines conservative low LOD for eligible dynamic actors, exact inactive-voice skipping in audio and fighter path-copy elimination. Local 5-voice mixer timing improved 9.061→6.039ms/48k samples with exact output; low-LOD screenshot was coherent and differed in 337/307,200 pixels locally. Physical peak cgroup 475,164,672 B, lifecycle clean. Active game `5c04d99d5aada58776ae3efaf690bf6659a78fa98c5b40ebe3909723c30539a2`, candidate `20261103T040518Z-build-042784206616/candidate`, backups 73139e49… and c012bee4…. Runtime 1cc5d935… with backups 27495996… and 10f5f9a8…. Delta transferred 9,767,578 B and reconstructed 90,792,968 B on SD2; runtime image copied zero bytes. Removed 30371… after SD2/idle check, journal `work/handheld/20261103T041318Z-device-status-40e2bda8a3cb/removed-releases.jsonl`. No data recheck. A count-only sparse-upload rectangle diagnostic in `20261103T041827Z-vertex-data-render-68fe4ad41cb0` found no merge opportunities (121 spans → 121 writes; large dynamic 11 → 11 in the last 60 frames), so the temporary instrumentation was removed; no device write was made.

**Pokitaru post-fix profile, 2026-11-03 03:49 UTC:** Audio-on 192p diagnostic `20261103T034934Z-device-game-53269c2c3969` measured 25.07 FPS / 50.14 actual ticks/s with profiling overhead. Last-window CPU means: main state/fixed 18.01 ms/frame and spawn/post 12.13; render prepare-assets 5.03, resources 1.88, render-submit 18.76 CPU ms/frame (21.51 wall); threads can overlap. Per game tick: mobys 3.184 ms, camera_finish including sound 1.479, particles 0.608; scheduler class 1319 0.752 ms/52 calls. Audio had five underruns. Retained no repeated data check or runtime-image copy. A diagnostics-only dynamic-LOD counter and the tested fighter path change are in the working tree; local counter screen pending.

**Pokitaru speaker confirmation and 160p comparison, 2026-11-03 03:48 UTC:** The user confirmed hearing game sound from the handheld during the audio-enabled work. Same-binary 160p run `20261103T034655Z-device-game-8b01b69a7074` measured 25.557 FPS / 51.115 actual ticks/s, versus 25.630 / 51.260 at 192p; late windows 24.9/25.5/26.2. Lower resolution did not help, so retain 192p. Audio logged six underruns; no ALSA/PipeWire errors. Data provenance reused, runtime image copied zero bytes. Do not repeat game-data checks. Fighter path-copy change passes its focused test and local screen: class 1319 cost about 0.104–0.110 vs 0.116–0.121 ms/tick locally, and FPS 319.68 vs 315.41; effect on device is unmeasured, so bundle it with the next material optimization to avoid another 90 MB executable write.

**Focused test wrapper note:** `vertex-data-native` currently expects six tests, but Cargo runs ten; all ten passed on the sparse-palette change. Do not mistake the stale wrapper count for failed tests. Editing `tools/handheld/src/main.py` invalidates reuse of an already-built candidate’s ABI receipt; defer a wrapper-count fix until the next build rather than forcing a redundant target ABI run.

**Pokitaru audio-on sparse dynamic palette, 2026-11-03 03:39 UTC:** Physical run `20261103T033940Z-device-game-38f2b71baf2a` measured **25.63 FPS**, late present windows **25.0/25.5/26.4**, and **51.26 actual game ticks/s**, compared with 20.593 FPS / 41.185 ticks/s for `20261103T031718Z-device-game-55ebfeb1fdf2` under the same audio-on settings. This is meaningful progress but does not meet 30 FPS or normal tick speed. Audio loaded and mixed, with four underruns by tick 1202; physical speaker audibility remains unconfirmed. The change streams dirty dynamic-moby palette ranges and raises bounded upload/snapshot-recycling limits. Late upload pool: zero allocations/evictions; sparse uploads: 5,230,656 B written vs 165,150,720 B full over 60 frames, 180 matching hints, zero hint fallbacks. Worker cgroup peak 478,556,160 B; lifecycle clean. Active game `73139e49cd32eef783faaafb9b28d36099a510bd072bbe69b504711a77f5a39f` is `20261103T033144Z-build-d92ffc83bf79/candidate`; backups c012bee4… and 30371f56…. Active runtime 1cc5d935… with backups 27495996… and 10f5f9a8…. Delta transfer was 6,657,525 B and reconstructed a 90,530,096 B executable on SD2; existing runtime image copied zero bytes. Old 7d2b… removal journal: `work/handheld/20261103T033803Z-sd2-retention-audio-pool/removed-releases.jsonl`. No data recheck. A separate untested fighter path-copy optimization is in the working tree.

**Pokitaru audio-on detail comparison, 2026-11-03 03:20 UTC:** Same binary/runtime with Minimal detail and fixed terrain LOD1 (`20261103T032023Z-device-game-c93193b60e31`) measured 20.884 FPS, 41.768 actual ticks/s and late windows 20.7/20.9/21.1, versus 20.593/41.185 and 20.5/20.7/20.6 for the audio-on Reduced/LOD0 baseline. The image remains coherent, actor high LOD fell about 22→12, terrain had no LOD1 fallback, but the small FPS difference does not establish a useful improvement. Audio counters reported nine underruns versus five. Same provenance reused, no large copy or data recheck.

**Audio-enabled Pokitaru baseline, 2026-11-03 03:17 UTC:** `20261103T031718Z-device-game-55ebfeb1fdf2` measured 20.593 FPS, late present windows 20.5/20.7/20.6, and 41.185 actual ticks/s. Audio was enabled and loaded 299 sounds/277 samples; engine counters reported active sounds and five underruns by tick 1202, with no logged ALSA/PipeWire errors. Speaker audibility is not confirmed. Peak worker cgroup was 474,447,872 B; exit and cleanup were clean. Same game c012bee4…; audio-capable runtime 1cc5d935… with backups 27495996… and 10f5f9a8…. Runtime delta transferred 5,989 B and reused the existing image with zero image-copy bytes. The oldest runtime 7ea6… was removed on SD2; exact cleanup journal: `work/handheld/20261103T031252Z-sd2-retention-audio/removed-releases.jsonl`. Reuse `kerwan-20261020-nohash`; do not recheck game data.

**Audio requirement, 2026-11-03 UTC:** The user requires audible game audio for playable performance on every planet. Reduced audio quality is acceptable, as are reduced visual detail and omitted shrubs. Audio-off measurements are diagnostic only and cannot establish the playable FPS target. Prioritize an audio-enabled Pokitaru baseline, retain 60 FPS as the longer-term target, and investigate the separate Umbris stall. Speaker playback and runtime namespace audio access were not yet established by the earlier connection-only probe.

**Planet sweep, 2026-11-03 UTC:** All 19 level IDs were sampled on the physical handheld using the same exploratory reduced-detail, audio/water-off, shrub-omission configuration. Umbris had the slowest final ~15 seconds at 19.37 FPS, including a 2.038-second stall; its preceding five-second windows were 22.4/22.3/22.4 FPS. Pokitaru was slowest sustained at 20.95 FPS and 41.90 actual ticks/s, followed by Kalebo III at 22.13 FPS. These are short starting-area samples, not a whole-game guarantee. Six intro-heavy scenes received longer gameplay follow-ups; their gameplay-only tick rate was unavailable. See [the complete sweep](../plan/planet-performance-sweep-2026-11-02.md) for all results, settings, limitations and paths. Do not recheck game data.

**Kerwan >30 FPS experiment, 2026-11-02 16:27 UTC:** The physical RG40XX H
met the current scene FPS/tick objective with the explicit shrub-omission
option: `20261102T162434Z-device-game-7ee3a37d71c0` measured **32.459 FPS**,
late present windows **32.3/32.3/32.6**, and **59.919 actual game ticks/s**
over 15.004 seconds. Peak worker cgroup was 509,784,064/629,145,600 B, failcnt
zero, with clean unforced exit and lifecycle cleanup. The capture is
`device/frame.png` under that run: small shrub/flower clusters are absent,
while large trees and overhead greenery remain. The option hides all shrub
meshes and billboards; other areas may lose different decorative objects.

This is a **15-second audio-off exploratory result for the tested scene**,
not proof of an all-level 30 FPS floor or 60 FPS. Internal resolution was
256×192, detail Reduced, direct present on, AA/shadows/water/moby metal off,
one thread; no CPU diagnostics. The current runtime accepts the explicit
benchmark-only environment option `RERAC_HANDHELD_OMIT_SHRUBS=1`; it is not
enabled by default or exposed in an in-game menu. To reproduce, use that
option with `RERAC_HANDHELD_DIRECT_PRESENT=1`,
`RERAC_HANDHELD_DISABLE_MOBY_METAL=1` and the remaining arguments recorded in
the run's `request.json`, reusing the existing provenance without a data check.
Active game c012bee4… is `20261102T160209Z-build-47977808befa/candidate`;
active runtime 27495996… is
`20261102T162322Z-build-bridge-runtime-9a7c6c0f9365/candidate`. Game backups
are 7d2b7faa… and 30371…; runtime backups are 10f5f9a8… and 7ea6f757….
Runtime publication transferred 5,973 B, staged 15,656 B in tmpfs, and
reused the game release and runtime image without copying. Continue to keep
ReRAC reads/writes on SD2 and preserve user data. The previous game and runtime
deployment staging files were removed with exact-path journal
`work/handheld/20261102T1623-sd2-retention/staging-cleanup.jsonl`.

**Next physical comparison, 2026-11-02 16:23 UTC:** Small non-billboard shrub
distance cap was slower locally (316.30 vs 323.75 FPS) and was dropped. A
frozen-binary `--omit shrubs` upper-bound screen measured 340.23 vs 317.16 FPS
and removed small flowers/side foliage while large trees stayed visible
(`20261102T155323Z-vertex-data-render-957037db7d14`, frame
`20261102T155414Z-vertex-data-render-12640ddaa0f1`). A typed exploratory-only
runtime option `RERAC_HANDHELD_OMIT_SHRUBS=1` is now implemented and passed
three focused harness tests and independent review; default still draws shrubs.
Build only the small client runtime and run one physical comparison with the
existing c012bee4… game; do not rebuild/copy the game or recheck its data.
Active runtime 10f5f9a8… has backups 7ea6f757… and cf609287…; remove the
oldest cf609 before publishing another runtime, retaining 10f5. Game releases
are c012, 7d2b, and 30371. The next test is a visual tradeoff experiment, not
an all-level quality decision.

**Latest Kerwan benchmark, 2026-11-02 16:13 UTC:** Exact yaw-only rotation
candidate `20261102T161012Z-device-game-9e7666194bc2` measured 30.0317 FPS,
late windows rounded 30.0/30.0/30.1, and 58.399 actual ticks/s. The strict
>30-each-window target remains unmet. Lifecycle/logs were clean, peak memory
530,784,256/629,145,600 B, no failures. Active game release c012bee4… is
`20261102T160209Z-build-47977808befa/candidate`; 7d2b7faa… and earlier-best
30371… are backups. Runtime remains 10f5f9a8…, reused with 0-byte image copy.
Delta transferred 4,782,366 B through 4,882,471 B of cleaned tmpfs staging.
Game-data provenance was reused without rechecking. Need more FPS margin;
consider selective small distant shrub reduction after local screening.

**Next physical candidate, 2026-11-02 16:03 UTC:** Exact yaw-only PS2 rotation
fast path passed 100,000 random raw-yaw differential comparisons, edge cases,
and independent review. Native `20261102T155841Z-vertex-data-render-d4383d52945a`
measured 323.75 vs 317.16 FPS; matrix update fell 0.1932→0.1735 ms/tick,
and the fast path handled ~152–156 cache misses/tick. Physical profile
`20261102T145035Z-device-game-f7687ac1ab13` measured 0.94 ms/tick in matrix
work, so the target is active; physical effect remains unmeasured. Active SD2
game is 7d2b7faa… (`20261102T153832Z-build-42f744e2ae53/candidate`), backups
1688d0c7… and prior-best 30371…. Remove 1688 before publishing, preserving
7d2b as delta base and 30371 as best backup. Runtime remains 10f5f9a8…. Reuse
game-data provenance without rechecking. A frozen native `--omit shrubs` upper
bound reached 340.23 vs 317.16 FPS but visibly removed foreground flowers;
do not ship total omission without a deliberate quality decision.

**Latest Kerwan benchmark, 2026-11-02 15:49 UTC:** Combined target-list,
conservative scheduler and static-key candidate
`20261102T154712Z-device-game-f982bf58aa19` measured 29.783 FPS, late
29.9/29.7/29.8 and 59.233 actual ticks/s; strict >30 remains unmet. Frame
was coherent and teardown clean; peak cgroup 524,734,464/629,145,600 B,
failcnt zero. Native active-gameplay frame matched the prior reference exactly.
SD2 active game release 7d2b7faa… (`20261102T153832Z-build-42f744e2ae53/candidate`),
backups 1688d0c7… and prior-best 30371…. Runtime 10f5f9a8… and its image
were reused; delta 8,166,477 B transferred, 8,244,282 B staged in tmpfs and
cleaned. Dataset provenance was reused without rechecking. Continue pursuing
larger measured gains; the latest result is within normal run-to-run variation.

**Next physical candidate, 2026-11-02 15:37 UTC:** Batches exact target-list
preparation, conservative far-x scheduler rejection and direct matching of
unchanged static render keys. Focused tests and independent reviews passed.
Native sample `20261102T153326Z-vertex-data-render-e8b1e36a49f1` measured
317.16 vs 314.53 FPS and last-five static-publication samples averaged
0.0136 ms/60 frames at 11.6 calls vs 0.0152 ms at 11.4 calls, roughly 10%
less per update. Device `20261102T145035Z-device-game-f7687ac1ab13` measured
static publication at 1.42 CPU ms/frame; the combined physical effect is
unmeasured. The active game is 1688d0c7… (next delta base); 24b4a075… and
30371… are backups. Remove 24b4 before publishing a candidate, preserving
30371 as prior best. Runtime remains 10f5f9a8…. No game data rechecks.

**Current local work, 2026-11-02 15:24 UTC:** The hero target-list change
preserves target ordering, duplicates and record behavior, and reduced native
hero preparation by about 0.004 ms/tick (`20261102T150538Z-vertex-data-render-dfdbc53ff9e2`
versus `20261102T143016Z-vertex-data-render-79b280cd8bd8`). The scheduler's
conservative x-distance rejection passed edge/random differential, cached
visibility/unlimited-distance and projected-list tests. Native diagnostic
`20261102T151122Z-vertex-data-render-61f583bb794c` found 92 broad rejects per
tick out of 555 misses; per-tick builder timings improved only slightly, with
no meaningful total FPS difference. Neither is physically measured. A local
same-binary full framebuffer-cache trial `20261102T151900Z-vertex-data-render-74a870512321`
measured 309.08 vs 313.65 FPS for its frozen control; no new device write was
made, the temporary runner switch was removed, and its lack of reuse counts is
inconclusive because the native log filter suppressed them. Do not promote on
this evidence. The fresh physical profile `20261102T145035Z-device-game-f7687ac1ab13`
identifies scheduler 9.38 ms/frame (inclusive), static publication 1.42, moby
visibility 1.27 and render submission 16.16 thread-CPU ms/frame (overlapping
the main thread); game data was not rechecked.

**Current investigation, 2026-11-02 14:50 UTC:** Native diagnostic
`20261102T144647Z-vertex-data-render-daa301c0568b` found only 21 line and 14
sphere moby triangles/tick after culling, all repeated, with 0.027–0.029
ms/tick face-loop time including diagnostic hashing. Another triangle cache is
not justified; the temporary counters were removed. A same-executable physical
CPU profile on the already-deployed 1688 release is in progress to locate
current bottlenecks. It is diagnostic, not an FPS acceptance run, and reuses
the existing release, runtime and dataset provenance without rechecking.

**Latest Kerwan benchmark, 2026-11-02 14:46 UTC:** The collision-transform
cache `20261102T144335Z-device-game-b41f01382c85` measured 30.020 FPS, late
30.1/29.9/30.1, and 57.177 actual ticks/s. One late window still missed strict
>30; the tick rate passed but has limited margin. Runtime lifecycle was clean,
peak cgroup 530,522,112/629,145,600 B with zero failures. The physical gain is
not clearly separable from normal variation. SD2 has active 1688d0c7… (build
`20261102T143540Z-build-88298ab9030c/candidate`), 24b4a075… and prior-best
30371…; retain 1688 as the next delta base, retain 30371, and remove 24b4
before publishing another game release. Runtime remains 10f5f9a8…. Data
provenance was reused without rechecking. Continue optimization.

**Next experiment, 2026-11-02 14:34 UTC:** The exact bounded collision
transform cache passed two focused cache tests, two synthetic mesh collision
tests, and independent review. Matched native Reduced-detail samples measured
311.707 FPS / 59.995 Hz (`20261102T142927Z-vertex-data-render-5b56818050df`)
versus 313.647 FPS / 59.996 Hz (`20261102T143016Z-vertex-data-render-79b280cd8bd8`).
Tick-stage means also fell about 0.03–0.05 ms/tick in moby and camera updates.
Native renders ~5 frames/tick, whereas the handheld runs ~2 ticks/frame; the
small native FPS gain therefore understates the per-device-frame weight of tick
work. This is an inference, not an ARM measurement. The cache targets consumers
measured on device; promote one physical run without another capture. SD2 game
releases are 38ba (the neutral smoke trial), 24b4 (next delta base), and 30371
(prior best). Remove 38ba during the ARM build. Runtime remains 10f5f9a8;
reuse dataset provenance without rechecking.

**Latest experiment, 2026-11-02 14:26 UTC:** Reduced distant smoke physically
measured 29.897 FPS, late 29.9/29.9/29.9, and 58.263 actual ticks/s at
`20261102T142313Z-device-game-fa0c2a9aa109`; the fidelity tradeoff was dropped.
Native diagnostics `20261102T140056Z-vertex-data-render-4bc08cfb8180` found
8 repeated collision mesh transforms / 1,114 vertices per tick, around
0.093–0.096 ms/tick on native including query-specific work that cannot be
cached. The next source trials a bounded thread-local cache of exact transforms;
focused tests, review, and local performance are in progress. Active SD2 game
release is 38ba5314…, with 24b4a075… and 30371… as backups; before publishing
another candidate remove neutral 38ba, preserving 24b4 as the delta base and
30371 as prior best. Runtime 10f5f9a8… remains. Data has not been rechecked.

**Next experiment, 2026-11-02 14:15 UTC:** Reduced/Minimal detail omits a
stable half of type22 normal-blend smoke beyond camera-space depth 64, after
original culling and `FLAG_DRAWN` updates; game simulation and full-detail
modes remain unchanged. The focused test and independent review passed. Native
Reduced-detail gameplay frame `20261102T141115Z-vertex-data-render-b3ccb41bcbc4`
differs from `20261102T140727Z-vertex-data-render-5febd38023c1` in 89/307,200
pixels and looks coherent; matched sample `20261102T141331Z-vertex-data-render-e4c46c55968a`
measured 313.394 versus 311.530 FPS, with roughly 100–125 fewer normal sprites
per frame. Physical performance is unmeasured. Temporary native counters were
removed after recording their evidence. Before publishing, remove backup 92f01,
retaining 24b4a075 as delta base and 30371 as prior best. Runtime remains
10f5f9a8; data provenance must be reused without rechecking.

**Latest Kerwan benchmark, 2026-11-02 13:59 UTC:** Particle A-draw omission
candidate `20261102T135629Z-device-game-cfdc0cba87b7` measured 29.996 FPS,
late windows 29.9/30.0/30.0, and 58.660 actual ticks/s; strict >30 remains
unmet. Device run and lifecycle were clean, peak worker memory 532,295,680 B
of 629,145,600 B, no allocation failures. Active game release is 24b4a075…;
92f01… and prior best 30371… are the two backups. Delta deployment staged
8,383,274 B in tmpfs and reconstructed the game release on SD2; runtime image
10f5f9a8… was reused without copying. The data provenance was reused without
rechecking. Further work is needed; identify measured costs locally before new
SD2 writes. The handheld is at 192.0.2.6.

**Current experiment, 2026-11-02 13:44 UTC:** Physical scheduler and particle
shader candidate `20261102T133941Z-device-game-d04db252cb0c` measured 29.948
FPS, late windows 30.0/30.0/30.0, and 59.762 actual ticks/s. Strict >30 in
all windows remains unmet. The next source hides a particle depth draw only
when its actual sprite buffer and shader parameters match the guarded group
and every sprite is rejected; its color draw remains. Local active-gameplay
capture `20261102T134434Z-vertex-data-render-ebc7b496c6cd` matched the prior
gameplay image pixel-for-pixel with active particles. The matched native run
`20261102T134651Z-vertex-data-render-584f7c0241ad` measured 321.161 FPS versus
313.365, skipping the normal A draw in every one of the last six 60-frame
windows; physical performance remains unmeasured. SD2 game releases are active
92f01 and prior best backup 30371. The
neutral e408 backup was removed with an exact-path journal under
`20261102T1345-sd2-retention`, leaving room for the next publication. Runtime
remains 10f5f9a8. The handheld IP is 192.0.2.6. No game data was rechecked.

**Current experiment, 2026-11-02 13:31 UTC:** Same-executable thread
comparisons of game `e408a3e3…` measured 29.967 FPS / 58.003 actual Hz
(1 thread), 29.993 / 59.054 (2), and 29.890 / 58.449 (3); no late window
series exceeded 30. Baseline remains LOD0, 1 thread, 29.966 FPS / 59.600 Hz.
The next source batches exact early-axis PS2 scheduler rejection with a
particle shader A-pass rejection limited to alpha ≤126 when AREF ≥128; color
pass and game state are unchanged. Both focused tests and independent review
passed. Deterministic gameplay frame 1200 with active particles
`20261102T132740Z-vertex-data-render-5da5c23dd716` matched reference
`20261102T132335Z-vertex-data-render-8e1f09a992ca` pixel-for-pixel. In native
timed `20261102T133033Z-vertex-data-render-a4c9fca2bbed`, the shader rejected
about 394–484 normal and 40 additive quads per frame from the depth pass;
native FPS was 313.365 versus 309.779 for the earlier candidate. No data was
rechecked. The physical effect is unmeasured. SD2 currently has 30371, f193,
and e408 game releases; remove oldest f193 before the next publication, retaining
e408 as the delta base and 30371 as the prior best.

**Current experiment, 2026-11-02 13:04 UTC:** Physical world-marker/hidden-slot
batch `20261102T124208Z-device-game-4a94bfb09649` was neutral at 29.954 FPS,
late 30.0/29.8/30.1, actual 57.645 Hz; baseline remains 29.966 FPS /
59.600 Hz. The world marker was dropped to avoid a future mesh-alias invariant;
the local hidden-slot skip remains. Exact row-merge diagnostics found no
matching rows and only 11–12 possible 1.5x unions per 60 native frames, so the
upload-batching experiment was dropped without another SD2 game write.
The next source retains particle-sort scratch storage and uses the same total
ordering with an unstable sort. Its ordering test and independent review passed;
native capture `20261102T130117Z-vertex-data-render-3f41346fe395` was pixel
identical, while timed `20261102T130304Z-vertex-data-render-692daf9ad27a`
measured 319.859 versus 309.779 FPS with 404–482 normal and 48 additive
sprites/frame. Physical effect is unmeasured. SD2 still has 30371, f193 and
neutral e58a game releases; remove e58a before the next publication.

**Latest Kerwan/Metropolis (level 03), 2026-11-02 12:34 UTC:** The combined
display-pass and empty-index candidate
`20261102T122322Z-device-game-6aa3ecc344fe` measured **29.966 FPS**, late
29.9/30.1/30.0 FPS, and **59.600 actual ticks/s**. All late windows >30 remain
unmet. Same-binary terrain LOD1 `20261102T122559Z-device-game-320e34c0bf9e`
was slower at 29.864 FPS / 58.529 Hz, so retain LOD0. The active game release
is `30371f56…`; f193 and 8db are backups. Runtime is `10f5f9a8…`.

The next source narrows the world-visibility scan to every marked GS pass of
compacted world meshes and avoids redundant work for dynamic slots that remain
hidden. The shared-mesh visibility test and independent review passed; native
capture `20261102T123223Z-vertex-data-render-cbe092ff46fa` was pixel-identical
to the prior reference. Matched native performance
`20261102T123412Z-vertex-data-render-29bee0eaf707` measured 316.150 versus
309.779 FPS for the immediately preceding candidate; physical effect is not
yet measured. Game data was not rechecked.

**Latest experiment, 2026-11-02 12:16 UTC:** Actor LOD dirty-range candidate
`20261102T120417Z-device-game-d60f9f306e55` measured 29.818 FPS, late
29.7/29.7/30.0, actual 57.307 Hz: no useful FPS gain over the 29.824 FPS
baseline. Its source change was dropped and its b3a9 device release removed;
f193 and 8db game releases remain on SD2. The next source combines display
effect pass fusion and a safe empty-world-index fast path; independent review
and the focused selection test passed. Native Kerwan capture
`20261102T121346Z-vertex-data-render-ec63f346efe3` matched the prior capture
pixel-for-pixel; `20261102T121534Z-vertex-data-render-50875de6ffe1` measured
309.779 versus 306.097 FPS with active particles and no GPU validation errors.
Physical effect is unmeasured. Runtime candidate remains
`20261102T114328Z-build-bridge-runtime-2d440aa0cdda/candidate` (10f5f9a8…).

**Current optimization, 2026-11-02 11:56 UTC:** Targeted current-build
diagnostic `20261102T114823Z-device-game-d269f5ff552c` identified 1.287 ms
CPU/frame in actor occlusion and 1.407 ms in static publication under
instrumentation. Its 25.139 FPS is diagnostic only, not a normal benchmark.
The next source retains exact actor LOD records and publishes only changed
ranges, while preserving visibility, animation, lighting and the zero-instance
case. Its focused byte-equivalence test passed, as did native capture
`20261102T115422Z-vertex-data-render-50fe5f94c1ba` (pixel-identical to the
previous capture). Native sample `20261102T115614Z-vertex-data-render-d65be699dedd`
measured 307.857 versus 306.097 FPS; 60 upload hints matched with zero fallbacks
in its final window. This source has not yet been measured on the handheld.

**Kerwan/Metropolis (level 03), 2026-11-02 11:46 UTC:** The same-executable
fixed-terrain-LOD1 comparison `20261102T114403Z-device-game-0d449a61ddce`
measured 29.831 FPS, late 29.7/30.0/29.8 FPS and 59.330 actual ticks/s.
That is effectively unchanged from the 29.824 FPS LOD0 baseline, so retain
more detailed LOD0. All 252 visible terrain fragments used LOD1 with no
fallback; the physical frame was coherent, memory peak 540,426,240 bytes,
failcnt 0 and lifecycle clean. Only the runtime was republished, as candidate
`20261102T114328Z-build-bridge-runtime-2d440aa0cdda/candidate`, device release
`10f5f9a8…`; 5,947 bytes were transferred and 360,014 bytes reconstructed on
SD2. Game release `f193d309…` and the runtime image were reused. Current SD2
games are f193, 8db and b749; runtimes are 10f5, 7ea6 and cf609. Remove the
oldest game or runtime before adding another of that type.

**Latest Kerwan/Metropolis (level 03), 2026-11-02 11:38 UTC:** Physical run
`20261102T113606Z-device-game-dd83c6d97798` measured **29.824 FPS**, with
29.8/29.8/29.8 late presents and **59.048 actual ticks/s**. Tick speed is in
range; the >30 FPS goal remains open. Peak cgroup was 528,957,440 bytes of
629,145,600, failcnt 0; application, loop, cgroup and foreground teardown were
clean. Compared with the Reduced-detail 29.607 FPS baseline, this candidate
batches liquid-grid geometry retention, four-tick texture cadence and exact
weighted palette blending. Candidate `20261102T112926Z-build-365aa6e31ba6/candidate`
is SD2 release `f193d309…`; runtime remains `7ea6f757…`. Its delta staged
9,459,705 bytes in tmpfs and cleaned them; the runtime image was reused without
copying or rechecking game data. Three game releases are on SD2: f193, 8db and
b749. Remove the oldest b749 before publishing another game candidate.

**Kerwan/Metropolis (level 03), 2026-11-02 11:23 UTC:** Same-executable
Minimal-detail run `20261102T112105Z-device-game-6899b5605fce` measured
29.556 FPS, late 29.4/29.5/29.7 and 58.712 actual ticks/s, essentially no
gain over Reduced detail. Keep Reduced. Only the small launch runtime changed:
`20261102T111849Z-build-bridge-runtime-7f56a4f6064e/candidate`, SD2 release
`7ea6f757…`; transport 5,918 bytes, reconstructed 359,885 bytes. Game release
`8db60fab…` was reused without a large write. Game candidates on SD2 are 8db
and b749, with obsolete eba removed under `20261102T1104-sd2-retention/`.

The next source batches exact liquid-grid geometry retention with an optional
four-tick liquid texture cadence and exact weighted-palette calculations.
Six targeted sea tests passed, including visibility boundaries and reload
identity; native Kerwan capture `20261102T112612Z-vertex-data-render-72d60465aa4d`
matched the prior frame exactly. Matched native performance
`20261102T112807Z-vertex-data-render-002a9154456c` was 306.097 versus 311.121
FPS, inconclusive for ARM; no physical result for this source yet.

**Latest Kerwan/Metropolis (level 03), 2026-11-02 11:02 UTC:** Physical run
`20261102T110033Z-device-game-aebcbd0cc826` measured 29.607 FPS, late present
windows 29.5/29.8/29.5 FPS, and 58.749 actual game ticks/s. The tick target is
met; >30 FPS remains open. Peak worker cgroup was 539,639,808 bytes of
629,145,600, failcnt 0; controller, loop and foreground teardown passed.
Candidate `20261102T105254Z-build-daf18f913614/candidate` is device release
`8db60fab…`. The 8,704,899-byte delta was staged in tmpfs and cleaned; the
runtime image was reused without copying or rescanning the game data. SD2 has
three game candidates; delete the oldest (`eba602f9…`) before publishing the
next. Host source includes the exact particle-angle and shrub-sway caches.

**Latest Kerwan/Metropolis (level 03), 2026-11-02:** Physical run
`20261102T104502Z-device-game-2d927363d842` measured 29.603 FPS, late present
windows 29.5/29.5/29.8 FPS, and 57.808 actual game ticks/s. The tick target is
met but >30 FPS remains open. Peak worker cgroup was 543,981,568 bytes of
629,145,600, failcnt 0, with clean controller, foreground and loop teardown.
The latest game candidate is `20261102T103813Z-build-6a258552b094/candidate`,
device release `b7491480…`; runtime candidate is
`20261102T102356Z-build-bridge-runtime-030cf0ec7c09/candidate`.
Deployment staged 7,062,601 bytes in tmpfs and cleaned them; the existing
runtime image moved without copying. The run reused dataset provenance without
rechecking game data and omitted repeated system inventories. SD2 retains this
game candidate and one prior backup; the oldest backup was removed under
`work/handheld/20261102T1048-sd2-retention/`. Current device address is 192.0.2.6.
The next source caches the 256 possible particle angles and shrub-sway values
using the original expressions. Focused exhaustive tests passed; native Kerwan
capture `20261102T104919Z-vertex-data-render-a098e0104947` was pixel-identical
to the prior capture. Matched native performance
`20261102T105146Z-vertex-data-render-d6d0e7e14e83` measured 311.121 versus
302.060 FPS (+3.0%); the physical effect is not yet measured.

**Scene correction, 2026-11-02:** Level 01 is Novalis; Kerwan/Metropolis is
level 03. Earlier entries below that call level 01 Kerwan are mislabeled.
The actual level-03 physical baseline `20261102T060419Z-device-game-ae6618679eb7`
measured 21.933 FPS, 22.0/22.0/21.9 late present windows and 43.865 actual
game ticks/s. The recent 30.114/30.798 FPS runs are Novalis, not Kerwan.
The user-requested Kerwan >30 FPS and 57–63 Hz target remains open.

Best actual Kerwan 192p physical run `20261102T095239Z-device-game-916f5087d59d`
measured **29.40 FPS**, 29.1/29.5/29.6 late windows and **57.544 actual
ticks/s**. The tick gate is met; every late FPS window remains below 30. Peak
cgroup was 513.83 MiB against a 600 MiB limit, failcnt 0. Candidate
`20261102T094447Z-build-325c0b0d5386/candidate` includes the typed target-list
group pruning, folded caster ordering and air-traffic allocation reduction.
Deployment `20261102T095209Z-deploy-0afae1a5a156` staged 9,493,650 bytes in
tmpfs and cleaned it; output and the reused runtime remain on SD2.

Earlier actual Kerwan 192p physical run `20261102T092913Z-device-game-142578f7d2b2`
measured **29.02 FPS**, 29.0/29.1/29.0 late windows and **56.982 actual
ticks/s**. Peak cgroup was 517.28 MiB against a 600 MiB limit, failcnt 0.
Candidate `20261102T092218Z-build-afe7ee7ad50b/candidate` reuses safely retired
palette snapshots by repairing chunks changed since each buffer's publication;
539 buffers were reused over nine measurement windows, with no hint fallbacks.
Native capture `20261102T091930Z-vertex-data-render-03649e7f855c` matched its
reference pixel-for-pixel. Deployment `20261102T092844Z-deploy-3b7b6bc5c25b`
staged 8,734,961 bytes in tmpfs and cleaned it; output and the existing runtime
remain on SD2. The >30 FPS and 57–63 actual ticks/s gates remain open.

Earlier actual Kerwan 192p physical run `20261102T091019Z-device-game-b8f8c86d5d38`
measured **28.50 FPS**, 28.4/28.4/28.6 late windows and **56.925 actual
ticks/s**, with CPU/GL timing diagnostics disabled. Peak cgroup was 516.04 MiB
against a 600 MiB limit and failcnt 0. Game candidate
`20261102T090338Z-build-f0b656cd26be/candidate` is release `44644c3c…` on SD2.
The deployment `20261102T090953Z-deploy-57640ca7a79b` staged 5,602,757 delta
bytes in tmpfs and cleaned them, retaining the 90.74 MB reconstructed release
on SD2 and reusing the existing runtime image without copying it. It includes
guarded world-index publication and per-view projection constants. The >30 FPS
and 57–63 actual ticks/s gates remain open.

Earlier actual Kerwan 192p physical run `20261102T083957Z-device-game-aba8d945227b`
measured **28.40 FPS**, 28.3/28.3/28.6 late windows and **56.127 actual
ticks/s**, using the same candidate as the run below with detailed CPU and GL
diagnostics disabled. Independent present and game-counter measurements remain
enabled. It reused the deployed game and runtime without new device writes.
Diagnostic run `20261102T085013Z-device-game-3dec560329ad` fixed missing
PostUpdate timings: inclusive CPU/frame was 1.56 ms publishing static objects,
1.24 ms object occlusion, 1.07 ms gameplay upload, 1.00 ms palette upload and
0.48 ms world-index compaction. Its instrumented FPS is not comparable.

Earlier actual Kerwan 192p physical run `20261102T083047Z-device-game-79066e1f9368`
measured **27.51 FPS**, 27.4/27.5/27.6 late windows and **55.015 actual
ticks/s**; engine fixed-schedule ticks were 60.01 Hz and are not the gameplay
counter. It used direct presentation, no moby metal, and the producer dirty
ranges for animation, actor records and particle buffers. Its sparse hints
matched on 240 updates per 60 frames with zero fallbacks; the frame capture is
coherent. Candidate `20261102T082358Z-build-97a1a4ac2f11/candidate`, runtime
`20261102T080434Z-build-bridge-runtime-fdf63970ea52/candidate`. SD2 delta
transport was 9,463,447 bytes; the resulting device release is 90,734,624
bytes. The existing runtime image was reused with zero bytes copied.

Previous actual Kerwan run `20261102T075815Z-device-game-18d23e2f8a4f`
measured **27.117 FPS**, 27.1/26.9/27.3 late windows and **54.233 actual
ticks/s**, using `RERAC_HANDHELD_DIRECT_PRESENT=1` and
`RERAC_HANDHELD_DISABLE_MOBY_METAL=1`. The direct present path retains matching
native HUD/text pixels; disabling metal removes reflective highlights. Runtime
candidate `20261102T080434Z-build-bridge-runtime-fdf63970ea52/candidate` and
game candidate `20261102T074322Z-build-c08c43ad278f/candidate` support this run.
The shared device runtime image was reused without copying. Diagnostic-only
run `20261102T080540Z-device-game-8611d2427e45` found 2.832 ms CPU/frame in
vertex-data changed-row scanning; its FPS is not comparable to normal runs.
New guarded producer dirty ranges for palettes and actor records gave matching
native capture `20261102T081540Z-vertex-data-render-7d54fb23f1b3` and native
295.728 versus 287.378 FPS in the same screen; the subsequent handheld result
above also includes particle-buffer hints.
The following paragraphs retain earlier evidence in chronological context.

Earlier actual Kerwan 192p physical run `20261102T072609Z-device-game-d37c35df03bb`
measured **26.448 FPS**, 26.4/26.3/26.6 late windows and **52.697 actual
ticks/s**. Retained HUD reuse and the wrench target-list reduction produced a
meaningful gain. Same-binary 160p `20261102T073047Z-device-game-174baed8a771`
measured 26.453 FPS / 52.839 Hz, effectively unchanged; keep 192p.
The next candidate contains an opt-in single-pass presentation experiment.
Native 4:3 HUD/text capture `20261102T073705Z-vertex-data-render-05fab98d0f90`
was pixel-identical to the prior path; native FPS 287.378 vs 281.448, with
physical effect unmeasured. The explicit exploratory option is
`RERAC_HANDHELD_DIRECT_PRESENT=1` and requires the client-only runtime candidate
`20261102T074229Z-build-bridge-runtime-72b1d582bb4d/candidate`.

Latest actual Kerwan physical run `20261102T070157Z-device-game-d3473def2d42`
measured **24.450 FPS**, 24.4/24.5/24.6 late windows, **48.900 actual ticks/s**
and 521.83 MiB peak cgroup. Long vertical ground probes now reuse their bounded
cache and offscreen object records are deferred until visible. Next source
avoids the wrench's unused target-list build and narrows retained HUD image
invalidation; retained cameras remain active during visibility before the
Last-stage render decision. Focused tests passed. Native level-03 HUD captures
`20261102T071154Z-vertex-data-render-19c0983d3bf7` and
`20261102T071508Z-vertex-data-render-7e5cdd0561d6` were pixel-identical.
Native performance `20261102T071657Z-vertex-data-render-0f9ef5156188` measured
281.448 FPS vs 271.850, with 120/120 retained HUD views reused in steady state.
These changes remain unmeasured on the handheld.

Latest actual Kerwan physical run `20261102T064129Z-device-game-4b95b9a5ab5b`
measured **24.227 FPS**, late windows **24.1/24.3/24.3 FPS**, **48.455 actual
ticks/s** and 522.74 MiB peak worker cgroup. It includes the indexed class
dispatch and shared exact flyer rotation cache. The next source adds bounded
long-vertical collision caching and deferred offscreen GPU-record publication;
focused tests passed. Level-03 native captures `20261102T064952Z-vertex-data-render-eed19b5c41ec`
and `20261102T065018Z-vertex-data-render-7834932ccbdb` were byte-identical.
Native run `20261102T065233Z-vertex-data-render-a0c1891be3e2` measured 276.518
FPS versus 266.845 baseline; no physical result exists for these latest changes.

Latest Kerwan candidate `20261102T062237Z-device-game-6e151982a663` measured
22.157 FPS, 22.2/22.1/22.2 late windows, 44.315 actual ticks/s and 522.21 MiB
peak worker cgroup; its reusable runtime image copied zero bytes. It includes
the packed fixed-prop bank and exact help/traffic changes. The next source adds
an indexed class-update lookup and shared flyer rotation cache: focused tests
passed, and native level-03 comparison `20261102T062941Z-vertex-data-render-1a202f3771ed`
versus `20261102T063021Z-vertex-data-render-49d46e60a9ec` reduced dispatch
from 1.350 to 0.514 ms/tick and raised native FPS 253.587 to 266.845. Physical
effect is still unmeasured. Keep level names and IDs together in test tickets.

SD2 cleanup removed 115 obsolete releases and 20 duplicate runtime images,
preserving the two previous game candidates, the current candidate, required
runtimes, shared dataset and user content. Both latest runs moved the existing
runtime image without copying it. Current device IP is 192.0.2.6, pinned to
the previously known handheld SSH key. No repeated dataset hash is authorized.

Updated 2026-11-02 05:08 UTC. Read [AGENTS.md](../../AGENTS.md) first. The complete commands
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

**Resumed loop, 2 November:** the device is reachable at `192.0.2.6`. Follow
the SD2 retention and low-write policy in `kerwan-optimization-loop.md`:
active candidate plus at most two older backup candidates, one needed runtime
image, shared dataset and user content preserved. Historical inventories below
do not describe the current device.

The retained small-FX path now uses explicit mesh-local vertex IDs, so shared
mesh slabs cannot shift uniform-bank indexing. The focused feature test passed.
Matched deterministic GLES captures of the prior frozen candidate and current
source, `20261102T050536Z-vertex-data-render-a9d589f5ad85` and
`20261102T050611Z-vertex-data-render-c48532abb51a`, passed with four retained FX
meshes active; five of 307,200 pixels differed by at most one channel step.
The prior timed native screen `20261021T052933Z-vertex-data-render-bd620b6ce4e5`
showed mesh changes falling from 3.9 to 3.0 per native frame; no handheld
result exists for this FX change. A safe owned-runtime image rename is now
implemented in `tools/handheld/src/presentation_run.py` and passed three focused
synthetic harness cases in `20261102T050512Z-harness-4694e61c56c5`. It still
needs its first physical use. The new `harness --harness-filter` option selects
focused synthetic tests; no dataset rehash was performed.

**Current Kerwan physical result (21 October, 05:23 UTC):**
`20261021T051836Z-device-game-6554e89e97e8` ran at **29.85 presented FPS**
and **56.973 actual Game::counter ticks/s**. Final five-second windows were
**29.1/30.0/30.3 FPS**; both the all-late-windows >30 FPS requirement and the
57..63 Hz tick band remain open. This candidate combines the lean filtered moby
run-list builder with a 16-KiB uniform bank of each fixed baked prop's LOD/fog
word, replacing a per-vertex texture read. The focused tie-LOD test and native
GLES screen `20261021T050719Z-vertex-data-render-d1a450afb1d5` passed; its
capture was exactly pixel-identical to the prior screen. ARM build
`20261021T051012Z-build-b88fb40e8500`, pinned-image ABI
`20261021T051715Z-abi-f9c446dcccec`, delta deployment
`20261021T051751Z-deploy-00eef58ebd4f`, and device lifecycle passed. The
transfer was 9,970,152 bytes. Peak cgroup use was 553,828,352/629,145,600 B;
SD2 remained mounted read-write with 2,747,465,728 B free after cleanup. Data
reuse was metadata-only, with no full rehash. Late main state/fixed and
spawn/post averaged 13.405/11.215 ms per frame; render prepare-assets and
submit averaged 4.520/18.985 ms on the overlapping render thread. The
run-list builders consumed 0.786 ms/tick full and 0.391 ms/tick filtered.
The exact-output uniform change yielded only a small physical FPS gain.

**Prior Kerwan result (21 October, 04:46 UTC):** the preceding
physical 192p candidate, `20261021T044344Z-device-game-6a9d6a9d362d`, ran at
**29.652 presented FPS and 57.971 actual game ticks/s**. Final five-second
present windows were **28.6/30.0/30.1 FPS**, so the user's requirement of
>30 FPS across late windows is still open. The candidate disabled unused Bevy
pointer picking and iterated only visible, palette-reading mobys during pose
evaluation. Three focused animation tests and the metadata-only native GLES
screen `20261021T043445Z-vertex-data-render-a8ee5598262c` passed; its
capture was pixel-identical to the prior control. ARM build
`20261021T043705Z-build-2de0fc3c8881`, ABI
`20261021T044303Z-abi-b8b837b9a694` and delta deploy
`20261021T044319Z-deploy-ddbfb81f7f88` passed. Physical image/logs, memory
(552,513,536/629,145,600 B cgroup), SD2 mount, native-menu and owned-run
cleanup passed. Data reuse was metadata-only, with no full rehash. Late
main state/fixed and spawn/post averaged 14.979/10.527 ms per frame;
render prepare-assets/resources/bind/submit averaged
4.717/1.793/1.170/18.254 ms on the render thread. These stages overlap.
Static moby publication was 1.50–1.58 ms/frame, palette upload
0.82–0.91 ms/frame. The preceding cold-polling candidate
`20261021T042327Z-device-game-93f5b0ab2cdd` ran at 29.419 FPS /58.705 Hz
with final 28.3/29.7/30.1 windows, but raised physical static publication
to 1.66–1.74 ms/frame; that polling change was reverted before the latest
build. The engine's `HeroWorld` wrapper was then found to omit delegation of
`projected_run_list`; its default rebuilt the full list twice per tick. A
focused test and local screen found that lazy per-group relevance scanning
regressed builder time, so it was removed. The lean filtered builder and
corrected delegation passed focused tests and native GLES screen
`20261021T045855Z-vertex-data-render-1d80abfebcff`, with an exact prior
capture and no errors. Native builder time fell from 0.059–0.062 to
0.053–0.054 ms/tick; this is directional and too small alone to close the
physical late-window gap. It was subsequently combined with the prop uniform
bank and tested physically in the current result above.

The September [orchestration handbook](../plan/orchestration.md) is historical,
including its model names, macOS paths, no-commit claim and fixed build rules.
This work used GPT 6.1 Sol xhigh for planning/coding and GPT 6 Luna for independent
verification at the user's request. Current session/user instructions govern
future model roles, delegation and commits; inspect Git state rather than
assuming the older uncommitted snapshot.

## RG40XX H / muOS port

Updated 2026-10-20 18:43 UTC. **The >30 FPS physical feasibility milestone
passes**, including a strict 45-second run and the same-candidate 90-second
confirmation. Goal controller marked this feasibility objective complete at
06:11 UTC after the final evidence check. **60 FPS remains the optimization target.** The user accepts graphical
tradeoffs and prioritizes memory/performance before remaining controls/audio/
packaging. The [performance report](../plan/rg40xxh-performance-2026-10-20.md)
owns exact results and reproduction; use the [iteration workflow](handheld-iteration.md)
and [process review](../plan/development-process-review-2026-10-19.md).
For the current Kerwan >30 FPS objective, the user's agent roles and
no-repeat-full-verification rule are in the
[Kerwan operating model](kerwan-optimization-loop.md). Follow that file before
running another device benchmark.

**Latest Kerwan control, 23:05 UTC:** borrowed pre-hero scene and lazy indexed
carrier lookups passed focused tests, a pixel-identical native screen, and one
physical run `20261020T230534Z-device-game-4490d7814ba1`. The device measured
**26.382 FPS / 52.764 actual game Hz**, with final successful-present windows
25.4/26.5/27.2 FPS. Hero scene/carrier preparation fell from 0.592/0.538 to
0.000/0.001 ms per tick; main state/fixed fell from 20.176 to 17.321 ms per
frame. Render submit remained 19.326 ms, so the >30 FPS / 57..63 Hz goal is
still open. The run had a coherent image and clean memory/menu/lifecycle,
using metadata-only dataset reuse. ARM build
`20261020T225739Z-build-2fe00afd6a45`, ABI
`20261020T230445Z-abi-ea9a6b369874`, and 8,993,974-byte delta deploy
`20261020T230503Z-deploy-d876e14ccbda` passed. SD2 had 214,171,648 bytes
free after this run; preserve all user data and reclaim only exact duplicate
completed runtime images when space is needed.

The optional 160p resolution (213×160 on the 640×480 display) passed focused
display tests, a coherent native GLES screen
`20261020T231202Z-vertex-data-render-e20292073211`, and physical run
`20261020T232836Z-device-game-596ef4a8a3e8`. It measured **26.396 FPS /
52.793 actual game Hz**, effectively unchanged from the same-source 192p
control above (+0.015 FPS / +0.029 Hz), with final present windows
25.2/26.7/27.2 FPS. The image is coherent but softer; main state/fixed and
spawn/post were 17.550/11.453 ms, render prepare/resources/bind/submit
4.633/2.323/1.299/18.926 ms. Lowering resolution alone is not a useful
Kerwan performance lever. Build `20261020T231533Z-build-58f2e58e1a5f`, ABI
`20261020T232237Z-abi-d78b176eb7d8`, game delta deploy
`20261020T232250Z-deploy-e57126f498cb`, refreshed runtime client
`20261020T232423Z-build-bridge-runtime-f14d267bb57e`, scoped client delta,
and runtime-only deploy `20261020T232552Z-deploy-26d682a882e3` passed.
The physical run has clean image, logs, memory, loop/foreground and native-menu
lifecycle; SD2 had 279,183,360 bytes free afterward. Dataset reuse was
metadata-only. Before that run, cleanup
`20261020T232736Z-runtime-copy-cleanup-cbbbb438ec28` reclaimed four exact
finished runtime-image copies (221,593,600 bytes), preserving all releases,
metadata, captures, dataset and saves. The next effort targets shared CPU work
in simulation/PostUpdate; retain 192p as the performance/quality control.
The workflow reviewer stays strictly on iteration process, separate from code
optimization ideas.

**Latest Kerwan 192p candidate, 23:49 UTC:** an upload-pool admission change
retained large returned buffers and eliminated the prior one allocation per
frame. The physical run `20261020T234946Z-device-game-1ed9e932f3eb` passed
at **26.611 FPS / 53.221 actual game Hz**, only +0.229 FPS / +0.458 Hz over
the 192p control. The final present windows were 25.5/26.8/27.5 FPS.
Late upload-pool counters were 540 reuses, zero allocations or evictions, and
655,360 retained bytes over 60 frames. Late main state/fixed and post were
17.751/10.583 ms; render prepare-assets and submit were 4.468/18.956 ms.
The new moby-loop split found 0.112 ms/tick in animation advance, **3.024 in
class dispatch**, 0.336 in matrix rebuild, and 0.061 in grid update. Exact
world-line repeats accounted for 0.427 ms/tick of the 0.440-ms world walk;
any result cache needs explicit lifetime/mutation safety. The next code effort
should target dispatch/collision and renderer CPU work, not matrix/grid or
another resolution cut. Build `20261020T234120Z-build-0afe3a794209`, ABI
`20261020T234825Z-abi-db50e48bf0b6`, and game delta deploy
`20261020T234846Z-deploy-86c82cfac6b6` passed. Runtime release was reused.
Focused feature-matched tests passed. Image, logs, memory and menu/loop
lifecycle were clean; data reuse was metadata-only. SD2 had 121,241,600 bytes
free afterward, below the next run's 122,507,264-byte run-image-plus-reserve
guard. Before another physical run, use the existing guarded exact-duplicate
runtime-image cleanup on one or more completed owned runs; preserve releases,
dataset and user files. The ARM build requires the actual inspected existing
`rerac-handheld-device` Podman image ID passed as
`RERAC_HANDHELD_IMAGE_ID`; the first build invocation stopped at provenance
preflight because the older container did not carry that variable.

**Latest Kerwan 192p device result, 00:07 UTC October 21:** lazy per-tick
decoy-class target indexing passed its feature-matched focused test, ARM build
`20261020T235922Z-build-774b93e59327`, ABI
`20261021T000627Z-abi-49d7dfcc73bb`, 9,227,320-byte game delta
`20261021T000639Z-deploy-54139500a8b2`, and physical run
`20261021T000734Z-device-game-2d1d72698140`. The 15-second level-1 sample
measured **26.518 FPS / 52.970 actual Game::counter Hz**; the last three
successful-present windows were 25.4/26.8/27.4 FPS. Compared with the
same-settings 23:49 control, moby dispatch fell from 3.024 to 2.831 ms/tick,
but frame rate changed by -0.092 FPS; other CPU stages rose within run noise.
Late main fixed/post were 17.772/10.803 ms per frame, render
prepare-assets/submit 4.419/18.817 ms. The image was coherent; cgroup peak
552,751,104 B of 629,145,600 B, with clean app/menu/loop lifecycle. SD2 had
182,845,440 B free after the run. Dataset check remained metadata-only.
The next frozen candidate is a fixed baked terrain LOD1 experiment, selectable
through the renderer profile; validate its native image before ARM promotion.
Native LOD1 screen `20261021T001220Z-vertex-data-render-f43f7d667a59`
passed at 192p with all 150 visible terrain fragments on LOD1 and zero
fragments requiring LOD0 fallback. The same-binary LOD0 control
`20261021T001656Z-vertex-data-render-f25eb449a387` used the explicit
`--baked-terrain-lod 0` runner option and showed 150 LOD0 fragments. Both
images were coherent without obvious gaps; 96,081 of 307,200 pixels differed,
confined to the lower scene, with mean absolute RGB deltas under two levels.
The first attempted environment override was cleared by the native runner and
produced an identical LOD1 image; it is not a control. The explicit option
records and applies the override after environment isolation.

The LOD1 ARM candidate `20261021T001812Z-build-b84a3b69cd2e` passed target
ABI and an 8,113,953-byte delta deploy. Its first device request stopped before
launch because the ABI receipt omitted the inspected build image ID; a second
ABI receipt with the same ID enabled reuse without rebuilding or redeploying.
The successful physical run `20261021T002728Z-device-game-f27ea418f1d8`
measured **26.750 FPS / 53.499 actual Game::counter Hz** over 15 seconds, with
late present windows 25.5/27.1/27.6 FPS. All 150 visible terrain fragments
used LOD1, reducing the level's terrain triangles from 61,919 to 18,113, but
the end-to-end change from the LOD0 control was only +0.232 FPS / +0.529 Hz.
Its image and lifecycle were clean; cgroup peak was 550,219,776 B, and SD2
had 245,530,624 B free after the run. Data reuse remained metadata-only.

A same-executable asset-profile A/B turned off sparse palette and actor
updates. Build `20261021T003055Z-build-cde9fa572128` had the exact same
`rerac.aarch64` SHA as LOD1 and deployed with just 3,343 bytes transferred.
The matched physical run `20261021T003200Z-device-game-a462539a9e3e`
measured **25.308 FPS / 50.617 actual Hz**, with late windows 24.4/25.6 FPS.
Texture-upload calls fell from 15.46 to 9.42 per present, but upload CPU time
rose from 2.483 to 4.707 ms/present. The image/lifecycle were clean; peak
554,082,304 B with no cgroup failures. SD2 free fell to 94,896,128 B, below
the next run's 122,507,264-byte guard. The source profile now restores sparse
updates and LOD0; the device's latest lab release still contains the losing
sparse-off experiment until a new frozen release is published. The next
candidate adds opt-in Render whole-system and vertex-asset preparation clocks
to attribute the remaining ~8.2 ms/frame in PrepareAssets, Resources and
BindGroups. That diagnostic run's FPS will have instrumentation overhead and
must not be treated as a performance win/loss against uninstrumented controls.

The first opt-in timing build `20261021T003705Z-build-7692b4374f0f` passed
focused testing, target ABI, a 7,170,835-byte delta deploy and physical run
`20261021T004353Z-device-game-25565678c310`. Its 23.570 FPS / 47.140 actual
Hz is instrumented and **not comparable** with the normal controls. Late
Render markers remained PrepareAssets 4.490, Resources 2.344, BindGroups
1.339 ms/frame. Within PrepareAssets, vertex-data preparation cost 2.944
ms/frame, including 1.567 ms comparing changed rows across three sparse
assets, 0.359 ms packing and 0.889 ms submitting texture writes. The upload
pool had 596 reuses and zero late allocations; peak cgroup was 547,897,344 B.
Lifecycle was clean, SD2 free 157,384,704 B, and data reuse metadata-only.
The second physical diagnostic `20261021T005550Z-device-game-9f7eada79d5c`
again reported 13 Render systems, despite moving the wrapper to a last main
plugin. Its instrumented 23.550 FPS / 47.100 actual Hz is not comparable to a
normal run; PrepareAssets/Resources/BindGroups were 4.609/2.340/1.331
ms/frame. Vertex-data preparation cost 2.980 ms/frame, including 1.632 ms
in changed-row comparisons, 0.346 ms packing, and 0.876 ms texture writes.
Image, memory (549,367,808 B peak), and lifecycle were clean; SD2 free was
218,628,096 B, with metadata-only data reuse. The missing system names were
caused by `view_bindings::install` initializing Render early while replacing
unused Bevy lighting systems. Bevy moved most systems into its executable;
`graph().systems.iter()` at the late hook saw only later additions.

The corrected diagnostic wraps the initial Render graph immediately before
that compatibility cleanup, then later additions in the render sub-app's last
plugin finish. Native coverage screen
`20261021T011003Z-vertex-data-render-b1b0b0f01d16` passed with metadata-only
fixtures and actual Mesa GLES 3.2: 257 initial and 14 later Render systems,
including `prepare_assets<GpuVertexData>` at 0.090 ms/frame on native. The
first native attempt `20261021T010326Z-vertex-data-render-60606bffc06b` had
only 14 and was rejected before ARM promotion. The native harness now has an
explicit `--whole-system-timings` option and coverage gate. Next run one
physical diagnostic to rank expensive Render systems, then disable whole-system
timing for performance candidates. Native FPS is directional only.

Physical full-Render trace `20261021T012200Z-device-game-927bbc2a158a`
passed on Mali-G31 after ARM build `20261021T011316Z-build-58c8a615f590`,
ABI `20261021T011916Z-abi-3d8d0c07b305`, and 8,771,214-byte delta deploy
`20261021T011926Z-deploy-7eb82e13c6fc`. Its **instrumented** 23.413 FPS /
46.825 actual game Hz are not a normal-clock optimization comparison. In the
last 60-frame window, `render_system` cost 18.292 ms/frame wall, vertex-data
asset preparation 2.957, applying extracted commands 2.109, mesh allocation
0.816, and CPU light-cluster preparation 0.630. Broad stages were extract
commands 2.153, PrepareAssets 4.685, Resources 3.619, BindGroups 1.899,
render submit 18.369 ms/frame. The full trace covered 257 initial and 13 later
Render systems. Image and menu/loop/memory lifecycle passed; cgroup peak was
550,305,792 B, SD2 free 279,052,288 B. The first attempt stopped before
launch at the SD2 space guard; cleanup
`20261021T012131Z-runtime-copy-cleanup-e6c4662bad61` reclaimed only four
verified duplicate runtime images (221,593,600 B) with a retrieved journal.
No data rehash occurred.

The next normal-profile candidate keeps sparse uploads, replaces the costly
16-byte row-boundary scans with exact 256-byte block comparisons, and skips
Bevy CPU light-cluster preparation on ReRAC's no-Bevy-light GL views. The
`whole_system_timings` profile flag is now false. Qualify exact sparse span
parity and a coherent native scene, then build one ARM candidate and compare
against the same-settings `20261021T000734Z-device-game-2d1d72698140` control
(26.518 FPS / 52.970 game Hz). Only the physical normal-profile run can
establish an FPS improvement; the 0.630-ms cluster and 1.632-ms changed-row
figures are instrumented ceilings, not promised gains.

That normal candidate passed focused sparse-span parity tests and native GLES
screen `20261021T012851Z-vertex-data-render-020db26f0a02`. Its physical run
`20261021T013753Z-device-game-48752bf9f45e` measured **27.146 FPS / 54.159
actual Game::counter Hz**, final present windows 25.8/27.3/28.0 FPS, versus
26.518/52.970 for the same-settings control. The image, memory and lifecycle
passed; peak was 562,778,112/629,145,600 B, with metadata-only data reuse.
Late render resources fell to 1.746 ms/frame; PrepareAssets was 4.782,
render submit 17.667 and gameplay tick 14.894. Build
`20261021T013114Z-build-7555132e11c0`, ABI
`20261021T013704Z-abi-f695a54496cd`, and 8,258,511-byte delta deploy
`20261021T013719Z-deploy-8cbbc5616181` passed. A guarded cleanup
`20261021T014320Z-runtime-copy-cleanup-098a5b4969dd` then reclaimed four
exact duplicate finished runtime images (221,593,600 B), with retrieved
receipts; SD2 free rose to 341,606,400 B. All releases, data, saves, logs and
captures were preserved.

The filtered hero/item run-list and no-screen vendor-copy candidate passed
focused tests, native GLES screen
`20261021T014424Z-vertex-data-render-4e49f4f8ff26`, ARM build
`20261021T014717Z-build-935dd14abc26`, ABI
`20261021T015425Z-abi-63df6be83d73`, and 6,990,461-byte delta deploy
`20261021T015442Z-deploy-69fa80c67a42`. Its normal 192p physical run
`20261021T015541Z-device-game-f70715eca24a` was effectively flat at
**27.204 FPS / 54.208 actual Game::counter Hz**, final windows
25.9/27.4/28.1. Image, memory, lifecycle and metadata-only dataset reuse
passed; SD2 had 183,959,552 B free. Late render prepare-assets/resources/
bind/submit were 4.896/1.771/1.113/18.047 ms/frame. The next candidate
reused identical ground probes, read class-6 particle owner pvars directly,
and opted particle sprite buffers into sparse GPU updates while removing their
intermediate 98,320-byte clone. It records normal/additive sprite occupancy
every 60 frames. Focused creature/type-6/sky-star tests and metadata-only
native GLES screen `20261021T020203Z-vertex-data-render-39b305817bc5`
passed. ARM build `20261021T020511Z-build-03b233f04974`, ABI
`20261021T021214Z-abi-b7cc321d5689` and 8,027,909-byte delta deploy
`20261021T021230Z-deploy-1e25d047729e` passed. The normal 192p physical
run `20261021T021332Z-device-game-5e19ded6eb28` improved to **28.034 FPS /
55.802 actual game Hz**, final windows 26.7/28.2/28.9, versus the prior
27.204/54.208. It passed image, memory, menu/lifecycle and metadata-only
dataset checks. The additive particle group averaged 401.2 sprites and peaked
at 555; the normal group was empty, while each group still owns a 2048-quad
mesh. Sparse uploads wrote 6,419,840 B versus 58,982,400 B of full payload
over 60 frames. Late render prepare-assets/resources/bind/submit were
4.633/1.641/1.122/18.983 ms/frame; moby dispatch 3.259 ms/tick. The
guarded cleanup `20261021T020514Z-runtime-copy-cleanup-ec74d0bbb627`
removed three exact finished-run duplicate runtime images (166,195,200 B)
with retrieved receipts; SD2 ended at 191,266,816 B free. Next: use measured
particle occupancy to trim unused quad processing and pursue the remaining
roughly 2.34-ms/frame gap. The >30 FPS / 57..63 Hz goal remains open.

The particle-mesh/half-density candidate passed all eight type-6 particle
tests, both profile tests, and metadata-only native GLES 3.2 screen
`20261021T022619Z-vertex-data-render-65323f63a706`. ARM build
`20261021T022930Z-build-4e4832f4e264`, ABI
`20261021T023636Z-abi-7e517160a131` and 8,953,915-byte delta deploy
`20261021T023652Z-deploy-3c4fe471a381` passed. Physical level-1 run
`20261021T024056Z-device-game-86aa16601e21` measured **28.767 FPS /57.068
actual Game::counter Hz** with final present windows 27.8/29.0/29.4 FPS.
The tick band now passes; final windows and overall FPS remain below 30.
Image, memory (561,238,016/629,145,600 B), menu/cleanup and metadata-only
data checks passed. Early additive occupancy peaked at 1062, growing its mesh
to 1536 quads; late mean/max were 222/299, but the level-lifetime high-water
policy kept 1536. Late normal occupancy was zero on a 384-quad mesh. Sparse
particle writes were 5,816,736 B versus 58,982,400 B full over 60 frames;
late render prepare/resources/bind/submit were 4.737/1.781/1.153/17.641 ms
per frame. The capture retains recognizable terrain and models. The current
source candidate shrinks each mesh after a complete 60-frame quiet window and
skips expensive class-27 math for dropped sprites while advancing exactly
eight RNG steps per skipped sprite. All eight focused type-6 tests pass; the
metadata-only native GLES 3.2 screen
`20261021T024903Z-vertex-data-render-16b57a8b93fb` passes with a coherent
640×480 frame and no client errors. ARM build
`20261021T025158Z-build-c71011762670`, ABI
`20261021T025907Z-abi-43f61538c225`, and 4,302,521-byte delta deploy
`20261021T025922Z-deploy-e6df075324bd` all passed. The exact 192p physical
run `20261021T025957Z-device-game-7850e62e8ccd` improved only slightly to
**28.895 FPS / 56.991 actual game Hz**, with final present windows
27.7/29.1/29.6. It passed image (Mali-G31 GLES 3.2 coherent 640×480),
menu/lifecycle, metadata-only dataset reuse and memory
(562,647,040/629,145,600 B). SD2 free was 3,606,085,632 B. The late additive
group mean/max 214/291 used a 384-quad mesh; a blocking profile counted two
particle draws and 4,608 elements. Late render prepare/resources/bind/submit
were 4.931/1.765/1.176/17.867 ms/frame. Sparse updates still made 606 row
spans per 60 frames. The particle mesh shrink works but gains only 0.128 FPS
overall versus the previous 28.767/57.068 candidate. The >30 FPS goal and
57..63 Hz band remain open.

A bounded adjacent-row texture upload coalescer passed focused reconstruction
and native GLES screen tests, then failed its native measurement gate:
`20261021T031121Z-vertex-data-render-c7586383fadb` recorded 9,493 changed
row spans and exactly 9,493 texture writes over 75 diagnostic windows. No
driver calls were removed under the bounded byte policy. The experiment was
reverted before ARM promotion; the last physical candidate remains the source
baseline. The rejected five-second native request exited at argument parsing;
one actual ten-second native measurement ran. Next investigate a higher-impact
render cost without repeating this no-benefit coalescing path.

A metric-only native screen found 43 nonempty baked-prop cells and 26
size-safe, consecutive, neighboring edges. Exact visibility over three
60-frame windows identified six co-visible fixed pairs
(`20261021T031713Z-vertex-data-render-feebe7d60f87`). The six-pair
implementation passed its focused test and coherent native GLES screen
`20261021T032111Z-vertex-data-render-1fb0d5195539`: only 51 capture pixels
differed from the unpaired scene, by at most five channel levels. ARM build
`20261021T032338Z-build-1bee84f12935`, ABI
`20261021T032940Z-abi-e9a707642b02`, and 9,101,739-byte delta deployment
`20261021T033001Z-deploy-40e196a6a895` passed. Physical run
`20261021T033045Z-device-game-b3ac8c7cf717` drew 37 rather than 43 baked
meshes but measured **28.818 FPS / 57.437 actual game Hz**, with final
successful-present windows **27.6/29.1/29.5**. This is indistinguishable from
the unpaired 28.895 FPS and 27.7/29.1/29.6 windows. Late render
prepare/resources/bind/submit were 4.681/1.637/1.070/17.160 ms/frame; main
state/fixed and spawn/post were 16.041/10.540. Image, log, cgroup
(560,971,776/629,145,600 B), loop/menu cleanup, and metadata-only dataset
reuse passed. SD2 free was 3,446,308,864 B. The pairing code and its test
were restored to active source for the next combined candidate because render
stage time fell by about 1.2 ms while the paired-only main stage remained the
bottleneck; do not repeat pairing as a standalone experiment.

The combined six-pair and immutable static-line cache candidate passed focused
tests, native GLES, ARM build `20261021T034515Z-build-642e36c41e04`, ABI
`20261021T035217Z-abi-71d557c5d125`, and 9,515,709-byte delta deployment
`20261021T035232Z-deploy-afb84ec13677`. Physical run
`20261021T035340Z-device-game-0e3d9e0abfd1` measured **29.153 FPS / 58.107
actual game Hz**, final windows **28.0/29.5/29.8**: still below the >30 FPS
goal. The final cache window had 2,889 hits, 1,143 misses and 63 evictions;
static line-world walk cost was 0.027 ms/tick. Late main state/fixed and
spawn/post were 15.897/10.266 ms; render prepare/resources/bind/submit were
5.193/1.760/1.135/16.822 ms. Image, log, cgroup
(559,251,456/629,145,600 B), loop/menu cleanup and metadata-only data reuse
passed. The next source candidate moves game-backed attachment publication
after the fixed loop and removes the two unused Bevy light-visibility systems.
Its native GLES screen `20261021T035852Z-vertex-data-render-af84bfddbc58`
passed; physical performance remains unmeasured. A device-only 160p resolution
probe against the combined deployed binary
(`20261021T040212Z-device-game-ac8c0f753924`) measured 29.215 FPS and
58.097 actual game Hz, final 28.1/29.5/29.8 windows. This is indistinguishable
from 192p; do not repeat resolution reduction as a performance route for this
scene. A diagnostic-only split of static moby publication is in active source
and passed native GLES screen `20261021T040630Z-vertex-data-render-1da9e20c223e`.
Its last three publication windows had 18 watched and 912 driven mobys per
publication, with only 55–58 changed. Native per-publication cost split:
watched promotion ~0.001 ms, render key/publication ~0.095–0.101 ms,
animation drive ~0.050–0.052 ms. These native times are directional only;
the physical total was ~1.45–1.48 ms/frame. Keep the next optimization focused
on unchanged driven render keys, and preserve timely changes to moving objects.

SD2 had 86,867,968 B free after the latest run and no more eligible duplicate
transport archives. Guarded cleanup
`20261021T025008Z-data-stage-cleanup-80ef5ba93eaf` removed only the
3,674,438,545-byte *published duplicate fixture transfer archive* from its
owned SD2 stage, after checking its original completed checksum receipt,
manifest, host backup, published dataset, mounted SD2 and idle menu. Its four
receipts were retrieved/hash-verified; SD2 free is now 3,761,176,576 B. The
published dataset, stage metadata, all releases, user files and the original
host archive remain. This cleanup reused the existing complete data proof and
did not rehash the fixture archive or dataset.

**Kerwan changes the scope of that milestone:** a second strict 45-second
physical trace at level 1, same ARM engine/runtime and 192p settings, measured
17.744 FPS and 35.487 actual game ticks/s. Veldin's >30 FPS result is a
single-level feasibility pass, not a cross-level performance floor. The full
comparison and evidence are in the performance report. Prioritize Kerwan's
renderer/scene cost and memory before claiming broader 30 FPS playability.

**Previous Kerwan control, 21:28 UTC:** the physical candidate
`20261020T212352Z-device-game-19cfeab6b942` completed at **24.049 FPS and
48.098 actual `Game::counter` Hz**, with late 5-second present windows
24.3/24.7 FPS. This is only +0.161 FPS/+0.322 Hz over the prior completed run
`20261020T205748Z-device-game-29808ad58300` (23.888/47.776). The current
candidate added sparse placed-actor uploads and an exact-key rotation-row
cache: 10,601 nonzero-angle cache hits of 16,320 calls in the last 120 ticks;
the aggregate sparse vertex-data counter wrote 5.35 MB versus 51.12 MB full
payload per 60 frames. The last main state/fixed and PostUpdate costs were
21.729 and 11.569 ms/frame (the prior costs were 22.779 and 10.617), so the
main-stage total barely changed. Render prepare_assets/render_submit were
4.813/18.552 ms, versus 4.727/19.054 prior. Build
`20261020T211520Z-build-17b3fa398979`, ABI
`20261020T212232Z-abi-8bcd138cf2df`, and 8,882,235-byte delta deployment
`20261020T212245Z-deploy-ad2f4f4ad383` passed. The physical run's own
result and game-scope pass, with clean memory/loop/foreground/menu lifecycle,
Mali-G31 capture and metadata-only dataset reuse.
The previous run's successful remote evidence required host-only recovery from
a duplicate timing-file write; its original host `result.json` remains failed.
The target remains **>30 FPS and 57..63 actual game Hz** in Kerwan. The owner
is prioritizing a larger main-thread optimization. The
[operating model](kerwan-optimization-loop.md) keeps the workflow agent strictly
on build/deploy/benchmark process, separate from the shipped-code ideas agent.
One local Kerwan screen with Minimal geometry detail
`20261020T213121Z-vertex-data-render-e7e856592621` passed visually but ran
278.984 FPS versus 280.983 at Reduced, with no useful main/render-stage gain;
do not spend a physical run on that setting alone. The next code candidate
borrowed the live collision scene for the camera instead of projecting the
full table again after hero write-back. Focused rc-game tests and a matched
native scene passed. Its physical run
`20261020T214855Z-device-game-d5e6f585d41b` passed at **24.959 FPS and
49.918 actual game Hz**, versus 24.049/48.098 for the prior control. Camera
preparation fell from 0.865 to 0.280 ms/tick; main state/fixed fell from
21.729 to 20.305 ms/frame. Late successful present windows were
23.9/25.3/25.7 FPS. A diagnostic-only same-executable whole-system run
`20261020T215356Z-device-game-fdae3aea853d` attributed PostUpdate chiefly to
palette upload 1.660, gameplay static publication 1.476, moby occlusion 1.058,
and several smaller upload/particle systems; its instrumented FPS is not a
speed comparison. Same-executable parallel-main parameter runs with two and
four configured threads measured 23.811/47.621 and 24.089/48.179, both below
the serial control. Do not retry those scheduler parameters without new reason.
All these runs used metadata-only dataset reuse and passed memory, cleanup and
native-menu checks. The hero-preparation diagnostic and two safe data-walk
changes passed focused tests and a matched native scene, then physical run
`20261020T222429Z-device-game-1ba6646e2209` at **25.052 FPS and 50.103
actual game Hz**. Late hero preparation was 1.519 ms/tick: scene projection
0.578, carriers 0.533, remaining setup 0.398, pre-scene 0.010. This is only
a 0.093-FPS improvement over the prior control; late successful present
windows ended at 24.1/25.2 FPS. Build
`20261020T221603Z-build-9af5be081934/candidate`, ABI
`20261020T222308Z-abi-5c90f97cd401`, and 6,555,625-byte delta deployment
`20261020T222321Z-deploy-d2686164bba8` all passed. The captured scene,
memory, lifecycle and native-menu return were clean. The compact baked-prop
shader/vertex path, enabled by `fixed_baked_props=true` in schema 21, passed
focused tests and a matched native Kerwan screen
`20261020T223214Z-vertex-data-render-1ad8360fe084`. Its physical run
`20261020T224331Z-device-game-bd11cfe82645` passed at **25.131 FPS and 50.262
actual game Hz** with late successful present windows 24.1/25.4/25.9 FPS.
The change was only +0.079 FPS/+0.159 Hz over the prior physical control;
main state/fixed and PostUpdate remained 20.176/11.423 ms per frame, with
hero scene/carrier projections 0.592/0.538 ms per tick. Build
`20261020T223546Z-build-3b483122f67e`, ABI
`20261020T224138Z-abi-9a05abd28824`, and 7,468,172-byte delta deploy
`20261020T224149Z-deploy-93da40a1d515` passed. Captured scene, memory,
lifecycle and native-menu return were clean, with metadata-only dataset reuse.
The next candidate targets the two hero preparation walks. The >30 FPS and
actual 57..63 Hz Kerwan objective remains open.

### Current device and access

- SSH root/root at 192.0.2.11 works. The user restored access on October 20.
  Latest verified boot `99e94825-1813-45d5-a069-b86f862371ac`; actual official muOS
  launcher script hashes still match. Screensaver remains 0.
- Latest integrated inventory/menu proof is in
  `20261020T224331Z-device-game-bd11cfe82645`: real SD2
  `/dev/mmcblk1p1` vfat/rw, native menu stable, same boot, no owned processes
  or loops. Earlier guarded cleanup
  `20261020T213200Z-runtime-copy-cleanup-865148bb7a04` then reclaimed four
  exact finished runtime image copies (221,593,600 bytes), leaving
  **323,387,392 SD2 bytes free** at that point. Later exact-copy cleanups
  `20261020T215249Z-runtime-copy-cleanup-115a2ee3c796` and
  `20261020T215855Z-runtime-copy-cleanup-7b0fcfdc7dd9` reclaimed four more
  finished images each (221,593,600 bytes per batch). The latest threads=4
  run had **246,317,056 SD2 bytes free** before its own duplicate is reclaimed.
  The newest guarded cleanup
  `20261020T222822Z-runtime-copy-cleanup-f9eb5f964432` removed four more
  completed exact duplicate images (221,593,600 bytes), leaving **310,575,104
  SD2 bytes free** after the earlier physical run. The latest guarded cleanup
  `20261020T224619Z-runtime-copy-cleanup-2953cfe4ee6d` removed four exact
  finished runtime copies (221,593,600 bytes) after the compact-prop run,
  leaving **373,850,112 SD2 bytes free**.
  All cleanups preserved run metadata/captures, releases, dataset and saves. The prior
  `20261020T204930Z-runtime-copy-cleanup-e076e97a15be` reclaimed another four
  exact copies while the ARM build ran.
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
- Historical cold/warm exploratory sessions053011/053328 took183.693s/0.984s.
  The former two-hour expiry is removed. Current exploratory sessions reuse the
  prior verified run's receipts without rechecking dataset contents or file
  metadata. Keep prior receipts as provenance, not evidence of a new check.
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

Current Kerwan experiment: use the latest physical stage timings and the focused
native whole-system result to pick one high-payoff code change, screen it locally,
then run one matched physical sample on a frozen candidate. Do not repeat a
passing benchmark solely for confirmation or rehash the unchanged dataset.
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
