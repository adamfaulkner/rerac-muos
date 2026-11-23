# RG40XX H / muOS port plan

Status: M0/M1 complete for their stated scope; M2/M3 in progress, 2026-10-20 UTC.
The physical >30 FPS Veldin feasibility gate passes; 60 FPS remains the target.
Repository initially inspected at `dbace41`. ARM release build and startup/ABI
checks passed; a full Veldin drawable has been captured on actual Mali hardware.
Memory, complete lifecycle and M3–M6 acceptance remain open.
Follow [AGENTS.md](../../AGENTS.md), the [current handoff](../workflows/codex-handoff.md),
and [testing policy](../workflows/testing.md) during implementation. Exact
working hardware procedures and observed inventory are in the
[hardware-access workflow](../workflows/handheld.md).

## Current position and task queue

**2026-11-16:** Restored Umbris barbed-wire fences and installed render-only
child-spark reduction. Native TNT p99 81→66ms, worst101→71ms; recurring spikes
improved, not eliminated. [Evidence](umbris-fences-tnt-2026-11-16.md).

**2026-11-16:** Four loading optimizations built for ARM and installed in Ports,
with precomputed portable lookup tables for all19planets on SD2. One native menu
smoke passed; saves/settings preserved, temporary files cleaned, two game backups
retained. [Installation record](loading-production-2026-11-16.md).

**2026-11-14:** Captured transition panic and muOS Ports return-action failure
fixed and installed as SD2 release124a0. Comprehensive render-owner audit also
fixed deferred retirement races and a cutscene simulation-slot leak. Six focused
Rust tests and four local ship routes pass; user hardware playtest remains.
See [lifecycle sweep and installation](render-lifecycle-sweep-2026-11-14.md).

**Current user priority, 2026-11-09:** Prepare an interactive muOS Ports
build for human playtesting, including normal front end, new game, persistent
SD2 save/load, audio and controls, and address the reported dark display. See
the [concise performance handoff](handheld-performance-handoff.md). Earlier
instructions to defer packaging/audio are historical. Completion of sampled
performance routes is not a full-game playthrough or a locked 30 FPS guarantee.

**Current user requirement, 2026-11-03:** Optimize all sampled scenes toward at least 30 FPS with appropriate game ticks; 60 FPS remains the longer-term target. Playable measurements must have audio enabled. Reduced audio quality, reduced graphics detail and omitted shrubs are acceptable. The earlier audio-off planet sweep is diagnostic only. Start with Pokitaru’s sustained performance and track the separate Umbris hitch. This supersedes the older instruction below to defer audio bring-up.

**2026-10-20 06:10 UTC: first physical >30 FPS feasibility milestone passes.**
Strict full-byte 45-second and same-candidate 90-second runs average
**30.789563 / 30.467341 FPS**, actual game clocks58.202494/57.735778Hz, fixed
clocks60.002Hz, final successful presents30.7/30.4/30.4 and30.3/30.5/30.3.
Veldin at256×192 scaled640×480, Reduced0.5/coarse props, AA/shadows/audio off,
one thread, stock clocks. All measured stalls retained. Both scene/full-log/
memory/unforced-cleanup/exact-inventory/delayed-stable-menu gates pass. Sampled
HWM561.340/561.063MiB and minimum MemAvailable352.395/351.469MiB; memory failcnt0.
See the [performance evidence and reproduction](rg40xxh-performance-2026-10-20.md).
The margin above30 is small; this is not a locked30FPS floor,60FPS, all-level,
audio, broad controls or provisional650MiB whole-stack memory acceptance.

The user-requested iteration improvements are implemented and qualified:
actual engine delta4.093MB for90.509MB output (38 reused files/one patch/one copy),
runtime update5,863B, target decoder1.084s for139.93MB output, cold/warm exploratory
dataset checks183.693s/0.984s, normal-clock native screening/repetition, stable
Cargo feature selection, phase timings and reusable final inventory/menu checks.
Harness225passes; four ARM startup cases and18ARM/FAT runtime cases pass.
Native192p scene and regular-font text samples reviewed; lower fidelity is visible.
Native240p/192p comparison gives overlapping samples and does not predict Mali FPS.
Strict engine/game lint retains documented preexisting unchanged-file warnings.

Access works over SSH on new boot03d6df2e...; stale MTP was bypassed for small deltas.
All jobs terminal. Final post-cleanup060804inventory/status verifies stable native
menu/sameboot/no owned resources, SD2rw,135,561,216Bfree,294lab runs/87releases.
Only verified host-backed duplicate transport/runtime files were reclaimed;
shared releases/dataset/user files/logs/captures/metadata and old incident evidence
remain. The handoff owns exact identities, cleanup receipts and current state.
Next performance experiment: CPU/driver/render overlap and threading, using the
accepted candidate as control and local qualification before physical comparisons.
Subsequent snapshots are historical.

**Current priority: HH-04/M3 memory and progress from the >30 FPS feasibility pass toward 60 FPS.**
User clarified **60 FPS remains the optimization target**, with >30 FPS on the
device as the first feasibility milestone; consider substantial renderer
changes and deliberate visual tradeoffs when measurements support them.
User explicitly reprioritized work after the viewing demo: de-risk memory and
performance before completing M2 or M4–M6. Use the working native display path
to profile and optimize the real device. Defer further controls/audio bring-up
and packaging unless needed to measure these risks. User subsequently explicitly
authorized sacrificing graphical fidelity for speed, provided the result stays
playable and visually acceptable. Keep a full-quality baseline, compare lower
internal resolutions/effects/detail with retained images, and preserve correct
60 Hz game time and readable UI; report any diagnostic audio-off
scope explicitly. Establish normal-clock frame/present timing and memory
headroom for each claimed performance setting; the scoped192p feasibility pass is above. The 650-MiB whole-stack target and
600-MiB test containment cap are provisional engineering choices, not hardware
capacity; revise them from observed peak usage and documented reserves.

Previous status snapshots below are historical; this priority supersedes their
paused state and controls-first ordering for the newly authorized work.

**2026-10-19 05:08 UTC feasibility:** Arithmetic240p045946 completed30.120162
meanFPS/actual57.908011Hz/late29.9,30.0,30.2 FAIL; no useful FPS gain. Full scene/
log/memory/unforced lifecycle/inventory/delayedmenu pass; HWM544.44MiB/minavailable
347.84MiB. Same-binary480p resolution diagnostic050643 ACTIVE, all otherinputs
unchanged; check resolution sensitivity and LOD/geometry effects before next
change. No nativeGPU/new deployment while active. GoalACTIVE;60FPS remains target.

**2026-10-19 05:00 UTC historical:** Arithmetic ThinARM/ABI/SD2stage/USB/
publication pass. Physical045946 ACTIVE under unchanged45s/240p/stockclock
protocol. Need full strict performance/actualclock/latepresent plus scene/log/
memory/lifecycle/inventory/delayedmenu review.90s samecandidate confirmation
follows a strict pass with headroom; GoalACTIVE, no new speed claim.

**2026-10-19 04:53 UTC historical:** Exact CPU normalization passes5wide-
reference CPU checks,5realNovalis hero regressions, cleanClippy, exact native
late1200/HUD references and full-log/visual review. ThinARM045056 active; ABI/
SD2deployment/physical measurement pending. No gain claim; GoalACTIVE.
SD2 free458,850,304B after6archive/3runtime-copy exact guarded cleanups; all
host backups/device logs/captures/metadata/releases/user content retained.

**2026-10-19 04:49 UTC historical:** Cache recheck044150 completed29.922233
meanFPS/actual57.423142Hz/late29.7,29.8,30.5 FAIL. Full scene/log/memory/unforced
lifecycle/inventory/delayedmenu pass; cache flag returnedOFF. Next exact PS2
mul/div/sqrt normalization removes generic CLZ for bounded significands;5CPU
independent-wide-reference cases (all exponents/sign/edges +1Mrandom),5Novalis
hero regressions and clean Clippy pass. Native late1200 compile044826 active;
HUD/ARM/physical pending, no new speed claim. GoalACTIVE;60FPS remains target.

**2026-10-19 04:43 UTC historical:** Cache-only comparison044150 ACTIVE on
physical device, same ARM executable as043032. Native late1200/HUD/GPU3/ABI/
SD2 stage/USB/publication pass. Need new speed AND memory/lifecycle evidence.
No gain claim yet. GoalACTIVE; no nativeGPU/new deployment while active.

**2026-10-19 04:41 UTC historical:** Existing immutable per-submit
framebuffer cache recheck enabled only via profile asset, identical ARM
executable043945/042313. GPU3/exact native late1200/ABI/SD2 staging pass; HUD
andUSB pending, physical next. Earlier small gain/higher peak motivates new
speed AND memory comparison against current renderer. No gain claim. GoalACTIVE.

**2026-10-19 04:39 UTC historical:** Window-policy043032 completed30.191283
meanFPS, actual56.983548Hz, late30.1/30.0/30.0 FAIL. Actual focus becomesFALSE
but forcedContinuous gives no useful gain. Full scene/log/memory/unforced
lifecycle/inventory/delayedstablemenu pass; HWM546.43MiB/minavailable347.45MiB.
No active workload. Investigating measured framebuffer driver cost next.
GoalACTIVE; >30 with correct game time and sustained headroom remains unmet.

**2026-10-19 04:32 UTC historical:** ThinARM/ABI/SD2 staging/USB/publication
all pass; physical window-policy043032 ACTIVE under unchanged45s protocol.
Need actual window focus/policy and full strict performance/clock/presents,
scene/log/memory/unforced lifecycle/exactinventory/delayedmenu review. GoalACTIVE;
no gain claim yet. No nativeGPU/new deployment while physical benchmark active.

**2026-10-19 04:29 UTC historical:** World LOD cache physically reuses all
late decisions but040900 measures30.163331FPS/actual56.284153Hz; actualclock and
late30.0/30.0/29.9 present gates FAIL. Full scene/log/memory/unforced lifecycle/
inventory/delayedmenu pass. No useful FPS gain. Next window-policy experiment
passes20CPU/bothlints/209harness, exact native default/continuous late1200 and
HUD references. ThinARM042313 active; working continuous_updates TRUE
experimental, no gain claim. Actual focus/effective/default update mode will
be logged on physical device; all strict gates unchanged. GoalACTIVE.
Second guarded runtime cleanup042058 removed9 exact host-backed image copies,
498,585,600B; receipts/hashchecks pass, SD2 free708,771,840B. Metadata/logs/
captures/releases/data/saves retained. Same45s physical then90s confirmation
only after a strict pass with headroom;60FPS remains target.

**2026-10-19 04:00 UTC historical:** Sparse uploads cut final-window palette
traffic78.66%, mean30.197196FPS/actual57.661313Hz, but late presents30.0 still
fail strict >30 headroom. Scene/log/memory/unforced lifecycle/exactinventory/
delayedstablemenu pass; HWM563.30MiB/minavailable333.49MiB. Next exact CPU
world LOD cache passes19cases/fresh-reference fixtures, bothlints and209harness.
Native same-binary fresh/cached comparison pending; flagOFF until validated.
No fidelity/physics change; goalACTIVE,60FPS remains target.

**2026-10-19 03:45 UTC historical:** Exact sparse-palette candidate passes
CPU16, realES GPU3inbothresetmodes, bothlints,209harness, pixel-identical native
full/sparse late-frame1200 and HUD reference. ThinARM/ABI/SD2 staging/USB/
publication pass; physical034435 active with unchanged45s/240p/stockclock
protocol. Need actual byte savings plus strict FPS/gameclock/presents and full
scene/memory/lifecycle/inventory/delayedmenu acceptance. No measured gain yet.
GoalACTIVE; best30.062187 mean still fails sustained >30.

**2026-10-19 03:40 UTC historical:** Exact sparse bone-palette uploads share
immutable source bytes across extraction, update changed texture-row spans and
retain full initialization/resize/dense fallbacks. CPU16, bothlints,209harness,
realES GPU3withresetON/OFF and same-binary native late-frame1200 pixel identity
pass. Actual partial writes confirmed. No fidelity/physics/timing change.
ThinARM033703 active with experimental flag enabled; ABI/deployment/physical
pending. No gain claimed before hardware measurement. GoalACTIVE; sustained
>30 remains unmet despite30.062187 uninstrumented mean.

**2026-10-19 03:19 UTC historical:** Same-binary coarse-timing physical
DIAGNOSTIC031542 active; full-system/detailedGL wrappers OFF, CPU markers ON
only in frozen candidate. Build/ABI/SD2 stage/USB/publication pass. Prior raw
thread samples show main andrender each near one full core; need phase timings
before choosing another change. Twelve exact finished-run runtime-image copies
reclaimed664.78MB with hostSHA/cleanreceipts/idle guards and verified removal
journals; shared releases/data/saves/logs/captures preserved. GoalACTIVE,
30.062187 mean still fails last3 sustained present windows.

**2026-10-19 03:14 UTC historical:** Parallel pose run030257 averages30.062187,
actual57.924702gameHz, but later29.9/29.8/29.9 presents still fail sustained >30.
Real worker execution confirmed, no useful FPS headroom; flag returned OFF.
Scene/log/unforced lifecycle/exactSD2inventory/delayedstablemenu pass; HWM546.04MiB/
minavailable345.84MiB. Same-binary coarse-timing diagnostic031249/ABI031335 pass,
whole-system wrappers OFF to avoid distorting bottleneck attribution. Deployment/
physical next after exact host-backed duplicate runtime-copy cleanup. GoalACTIVE.

**2026-10-19 03:03 UTC historical:** Exact parallel-pose native QA, ThinARM,
ABI, SD2 staging, USB transfer and publication pass. Physical030257 active under
unchanged45s/240p/stockclock protocol; no measured gain yet. Need real worker
counts, full strict FPS/gameclock/presents, scene/memory/lifecycle/inventory and
delayed stable-menu checks. GoalACTIVE; best30.041960 mean still fails sustained.

**2026-10-19 02:56 UTC historical:** Exact parallel CPU pose batches pass15
CPU cases, bothlints,209harness and same-binary late-frame1200 native image
identity with real worker jobs confirmed. ThinARM candidate025506 building,
experimental profile flag enabled for physical measurement. No fidelity,
animation-rate or game-clock change; no performance gain claimed before device
measurement. Best30.041960 mean still fails sustained >30, goalACTIVE.

**2026-10-19 02:48 UTC historical:** Larger exact pose cache/direct allocation
measures30.024890 meanFPS/actual57.695757gameHz, later29.9/30.0/29.8 presents;
still fails sustained >30, with no meaningful gain versus30.041960 repeat.
Scene/log/lifecycle/inventory/delayedmuOS pass; sampledHWM562.32MiB/minavailable
345.94MiB. Immediate/interval0 confirmed, swaps about0.2ms. Next scoped CPU
pose batches pass15cases (serial-exact live inputs/overlaps and real worker)
and bothlints; experimental flag stillOFF, late native/ARM/device gates pending.
No fidelity/physics/animation-rate change. Goal active,60FPS target remains.

**2026-10-19 02:27 UTC historical:** Exact pose serialization/cache change
passes14CPU checks, bothlints,209harness and pixel-identical native Veldin/HUD
comparisons. ThinARM/ABI/SD2 staging/USB/publication pass; physical022637 now
active with unchanged45s protocol. No performance result yet. 4MiB payload/
4096entry cache stays bounded; no fidelity/animation-rate/physics change.
SD2 free space recovered to586,874,880B by removing5 exact SHA-verified
host-backed published archives; all evidence/releases/user content retained.
Uninstrumented best30.041960 mean still fails sustained >30 presents. Goalactive.

**2026-10-19 02:14 UTC historical:** Fresh diagnostic profile completed, with
overhead and a2.17s stall retained; main CPU path about32..33ms, gameplay.tick
13.576ms and bone-palette preparation1.652ms/mainframe. Reset commands only
0.07ms/frame. Next exact pose serialization/bounded-cache improvement passes14
CPU cases including bit preservation and real eviction pressure; lint/native/
ARM/device pending. Complete scene/log/lifecycle/SD2 metadata/delayedmuOS review
passes, after preserving and recovering a2MiB metadata-fetch limit failure.
Uninstrumented best30.041960 mean still fails sustained >30 presents. Goal active.

**2026-10-19 01:56 UTC historical:** Repeat crosses30.041960 averageFPS/
actual57.750780gameHz, but late presents29.8/29.8/29.7 still fail sustained >30.
Requested threads1 and2 produce identical actual Bevy pools; no scheduling-gain
claim. Scene/log/unforced cleanup/inventory/delayedmuOS pass, sampledHWM545.78MiB/
minavailable349.24MiB. Fresh same-binary CPU/GL profiling candidate passes build/
ABI/stage; USB transfer active, no physical profiling result yet. Diagnostic
overhead will be labeled. Goal active;60FPS target and strict acceptance intact.

**2026-10-19 01:50 UTC historical:** Exact decision reuse reaches29.916622FPS,
actual57.434583gameHz; late presents29.8/29.8/29.7 remain below >30. Actual reuse
confirmed; scene/log/unforced cleanup/exactSD2inventory/delayedmuOS pass,
24samples HWM544.21MiB/minavailable349.32MiB. Same frozen release now tests
two-worker scheduling, with no graphics/code changes. Same-binary profiling
backup prepared on host only if needed; working diagnostic flags remain OFF.
Goal active;60FPS remains target. Exact active handles/evidence in handoff.

**2026-10-19 01:40 UTC historical:** Transfer-only reset suppression measures
29.655336FPS/actual56.622811gameHz, no worthwhile gain over29.726927; default
returned OFF, evidence preserved. Scene/logs/unforced cleanup/exact SD2 inventory/
delayed stablemuOS pass;24samples HWM545.55MiB/minavailable346.90MiB. Next exact
CPU visibility-decision cache passes13checks, including reference index streams
and camera/frustum/detail/LOD/replacement invalidation. Both lints,209harness
cases and exact native scene/HUD comparisons pass; ThinARM/ABI/USB/publication
pass, physical014017 active with unchanged45s protocol. No fidelity change;
strict >30/correctclock/presents still unmet. Inspect actual cache-reuse counters.
Exact artifacts and active handles in handoff; goal active and60FPS target.

**2026-10-19 01:19 UTC historical:** Coarsest existing static props plus
half-detail reaches29.726927FPS/actual57.276545gameHz; last present windows
29.5/29.3/29.5/s. Still below >30 with correct game speed and sustained presents.
Scene, complete logs, unforced lifecycle, exact SD2 inventory and delayed stable
muOS pass. Quarter-detail29.386442 offered too little gain for extra detail loss
and returned OFF. Next exact GLES transfer-only reset suppression passes CPU12,
both lints, vendor roundtrip, realES GPU ON/OFF3 each and exact fullscene/HUD
native comparisons/default-setting check. Experimental profile enabled;
ThinARM/ABI/staging/USB/publication pass, physical011914 active with the same
45s protocol. No speed claim yet. An added GPU scissor case also failed with optimization OFF; original
MSAA coverage retained alongside passing single-sample boundary coverage. Exact
candidates/evidence/live handles in handoff; goal active and60FPS target intact.

**2026-10-19 00:40 UTC historical:** Exact index-scratch reuse and reduced
diagnostic work measure29.258505FPS/actual56.073248gameHz (small single-run
change, still below>30/correct60). Reviewed scene/log/lifecycle/delayedmuOS pass;
24samples HWM546.84MiB/minavailable347.18MiB. Optional quarter-distance detail
passesCPU/lint/ARM/ABI/nativeVeldin+HUD quality/default-setting checks; only1.85%
of Veldin comparison pixels change. Frozen Minimal candidate003739 now running
on handheld under the same other settings. No performance claim yet. SD2 has
space after59 exact SHA-verified host-backed transferarchives were removed;
all host evidence/releases/data/saves retained. Exact status/handles inhandoff.

**00:19 UTC historical:** Spatial ThinLTO reaches28.383646FPS;
same-candidate worker-count-one reaches29.013150FPS/actual56.049141gameHz.
Later presents28.6..28.9/s, so>30/correct60 remains unmet. Reviewed scene, full
logs, unforced lifecycle and delayedmuOS pass;24samples HWM547.47MiB/
minavailable346.98MiB. Next exact CPU index-scratch reuse and reduced diagnostic
work pass12CPU checks, bothlints and pixel-identical native Veldin/HUD controls;
ThinARM001358 building, physical measurement pending. No new fidelity change.
Exact candidates/evidence/current handle inhandoff; Goalactive.

**00:03 UTC historical:** Combined global-batch/ThinLTO comparison
regresses to20.620519FPS/actual41.041054Hz, sampledHWM611.24MiB. Visual/lifecycle/
cleanup pass, but the batching setting is reverted. Isolated spatial ThinLTO
control000106 now active, with five-second read-only threadCPU counters alongside
memory/thermal samples. Best27.411331FPS still below>30/correct60. Seehandoff for
exact immutable candidates, results and active handles; no binding cache/PGO
or new bone compaction implemented.

**23:53 UTC historical:** Profiling-off comparison measures27.411331FPS,
actual53.556499gameHz, later presents27.0..27.2/s. The previous two-second stall
did not recur; higher mean alone does not establish instrumentation savings.
Scene/log/lifecycle/delayedmuOS pass,25samples HWM568.27MiB/minavailable345.68MiB.
Global static batches pass native scene/HUD visual checks (416/307200changed
Veldin pixels), retain per-instance visible indices and reduce prop/shrub draws
to one each. Combined global+ThinLTO candidate passesARM/ABI/staging/publication;
physical235154 is active. Goal>30/correct60 still open; exact evidence inhandoff.

**23:42 UTC historical:** Retained HUD targets measure25.861197FPS, later
successful presents27.0..27.1/s, actual50.455996gameHz. This improves the preceding
23.672989FPS run but remains below>30/correct60Hz; single-run comparison only.
Reviewed scene, full logs, unforced lifecycle and delayed stablemenu pass.
24samples HWM594.03MiB/minavailable331.27MiB. Next isolate detailed CPU-profiling
overhead, keeping raw intervals/actualgame ticks/presents unchanged; ARM/ABI and
11CPU cases pass. Separate ThinLTO compiler comparison building. Goalactive.

**23:33 UTC historical:** Reduced detail measures23.672989FPS/actual47.013gameHz,
below>30/correct60Hz. Intact reviewedscene, cleanlogs, unforcedcleanup and delayed
stablemuOS pass;24samples HWM571.96MiB/minavailable352.58MiB. CPU remains dominant.
Retained offscreen HUD targets pass CPU events/readiness, real GLES readback,
pixel-exact visible nativeHUD comparison, lint, ARM/ABI and209harness cases;
physical measurement pending. SD2 space recovered by removing32 exact SHA-matched
host-backed transfer archives only; all release/data/save/metadata retained.
Exact cleanup inventory and current handles inhandoff. Goalactive,60FPS target.

**22:58 UTC historical:** performance remains around23–24FPS, below>30/correct60Hz.
Exact normal/pose candidate224611 measures23.493283FPS/actual46.609gameHz, intact
scene/clean unforced cleanup/stablemuOS.24samples HWM574.87MiB/minavailable336.33MiB.
Actor uniform-prefix experiment23.321937 showed no gain and was removed; frozen
evidence preserved. Next reduced-detail mode (draw-only existing LOD distances
halved) is implemented and CPU checked, native comparison pending. Retained HUD
targets are an unimplemented next idea. Exact handles/artifacts inhandoff.

**21:57 UTC feasibility:** optional coarsest static props measure23.517628 FPS,
actual46.680 gameHz, versus preceding23.360125 FPS. This small single-run change
does not establish a worthwhile fidelity trade: canonical option returned OFF.
Scene/logs/unforced cleanup/delayed native menu pass; exact SD2 inventory and
metadata retained. No observer samples on this run; cgroup peak428.570313 MiB
is a separate measurement. Scalar/vector shader reads pass CPU/realES GPU/lint;
native fullscene in progress, no physical result yet. Still below30/correct60Hz.

**21:09 UTC feasibility:** record-reader candidate205904 measures23.360125FPS,
steady24.2..24.7 successful presents/s, actual46.321gameHz. Same45s/240p/stockclock
workload; reviewedscene intact, cleanlogs, unforcedcleanup and delayedstablemuOS
menu.25samples: processHWM576.04MiB/minavailable352.35MiB; fullbudgetstillopen.
Exact48SD2files/SHAverifiedmetadata retained,196runs/62sharedreleases/onedataset.
Still below30/correct60Hz. Optional coarsest existing prop LOD is implemented,
CPUfixture/profile/lintchecked; nativeOFF/ON images and physical measurement next.
Goalactive,60FPS target; exact provenance/handles inhandoff.

**20:44 UTC feasibility:** physical upload-pool203140 measures20.716913FPS,
actual41.145gameHz, with intact scene and unforced cleanup/stable native menu.
596..598bufferreuses/0new over60frames;25samples HWM593.95MiB/min available325.96MiB.
Highest single-runFPS, still below30/correct60Hz and not a repeatability claim.
Exact48-file SD2 inventory/SHAverified metadata retained. Shader record-reader
optimization subsequently passes CPU/realES3.2 GPU/native exact-image/lint/ARM/ABI;
first physical attempt fails preflightSSH beforelaunch. Validated keepalive
reliability fix passes209harnesscases; samecandidate205904 retry isactive, no
physical result yet. Goalactive,60target. Seehandoff for exactIDs/activehandles.

**20:30 UTC recovery:** user reconnected; SSH works and three read-only samples
verify new boot, stable native muOS menu, saver0, SD2 rw and no owned resources.
Earlier automatic menu-return failure remains a failure. Validated191929 upload
pool candidate is staged; transfer/publication/physical measurement next. Access
block resolved, performance work resumed; >30/60FPS still open.

**Historical feasibility, 2026-10-18 19:32 UTC:** view-binding cache works on-device
(0new/120reused sets over60frames), but ordinary release190433 is19.947311FPS,
actual39.606Hz; best remains20.603198FPS. Actual image intact. Later native UI
exits after initially returning; independent menu check and guarded recovery
fail alongside kernel contiguous-display allocation failures. Exact50-file SD2
inventory and failure receipts retrieved/SHAverified. Normal reboot requested
19:26:48 with no active UI/game/owned loop; USB/MTP returned, SSH currently
refused at priorIP. New boot/menu recovery still requires verification.
Bounded2MiB upload-byte pool passes5CPU+2pipeline cases,2realGPU cases and exact
native image; ARM191929 and ABI192322 pass. Not deployed/measured yet. Waiting
for Wi-Fi/SSH before new device runs. Memory/performance and>30/60 remain open;
this is manual recovery evidence, never automatic lifecycle acceptance.

**Historical feasibility, 2026-10-18 18:59 UTC:** subsequent CPU-copy/arithmetic/idle-menu/
offscreen-index candidate184955 measures20.213406FPS, so **no end-to-end gain**;
best remains20.603198FPS. Some CPU stages improved, rendering remains dominant.
Actual game40.138Hz, fixed schedule55.642Hz. Image and unforced cleanup intact;
25 samples show processHWM569.98MiB/min available333.75MiB. Exact SD2 metadata
retrieved/hashverified,186runs/59releases/one dataset; native menu clean. Next
GL view-binding cache passes Clippy and native exact-image checks; ordinary ARM
build185837 in progress. No physical cache result yet. >30/60 and correct60Hz
remain unmet; continue performance work. Exact evidence/current handles in handoff.

**Historical feasibility, 2026-10-18 18:25 UTC:** compiler-only Thin LTO comparison
`181621-device-game-fc784bbd339e` reaches **20.603198 FPS**, with steady successful
presents 22.7–22.9/s. Actual game counter 40.962 Hz; correct 60 Hz and >30 FPS
remain unmet. Same 45-second, 240p, AA/shadows/audio-off workload and stock
governors. Actual image reviewed intact; unforced lifecycle/menu gates pass.
25 memory samples: process HWM 571.38 MiB, minimum available 331.94 MiB; not
full-stack accounting. Exact 48-file inventory and independent clean-menu check
complete, 183 runs/58 shared releases/one dataset retained on SD2. Next: measured
CPU reductions, with arithmetic equivalence and collision snapshot ownership
tests before native/ARM/device verification. Goal remains active; 60 FPS target.

**Historical feasibility, 2026-10-18 18:01 UTC:** latest fixed-camera physical Veldin
is **20.299656 FPS**, steady present windows22.1/s. The shadow-off fast path,
bounded immutable-pose cache and coarse opaque-distance-fade tradeoff are CPU/
lint/native/device validated; this is a modest gain, still below30. Actual
simulation40.333Hz vs fixed-schedule55.635Hz; correct60Hz remains unmet. Reviewed
native coarsefade image changes1426/307200pixels; actualdevice image intact,
all unforced cleanup/menu gatesPASS.25 recovered memory samples: processHWM
594.52MiB/min available331.65MiB; original auxiliarySSHtimeout preserved.
Physical controls/live gameplay also confirmed by user in separate interactive
171657, not a fixed-camera benchmark. Next: explicit provenance-recorded Thin
LTO compiler experiment, with graphics/runtime settings held fixed. Goalactive.

**Historical feasibility, 2026-10-18 16:55 UTC:** best completed physical Veldin
run is **19.737373 FPS**, steady successful present windows21.3–21.7/s,
45-second window at320x240/AA+shadows+audio off/default threads/stock governors.
Hidden equipment work, actor texture arrays and dormant hidden meshes are
implemented; actual640x480 image reviewed intact and unforced cleanup/menu
return pass.25 memory samples: processHWM580.43MiB/min available339.79MiB,
not whole-stack accounting. The older performance JSON's55.59Hz counts fixed
schedule invocations; **actual Game::counter is39.231Hz**, so neither correct
60Hz simulation nor>30FPS has been demonstrated. Preserve both measurements.
Separate inclusive CPU-system diagnostic165258 is active to locate remaining
parameter/body/deferred costs. No further controls/audio/package work. Exact
candidates, validation, device inventories and current handles are in the handoff.

**Historical feasibility, 2026-10-18 14:30 UTC:** actual handheld Veldin
improves from **7.08 to18.72FPS**, with latest steady present windows20.5–20.6/s.
World texture arrays/packed reads reached9.10; after baking regressed to~5FPS,
dedicated mesh buffers removed long shared-buffer upload waits. Still fails
>30FPS/correct game speed (latest55.61ticks/s, including a3.20s shader stall). Internal
320×240, AA/shadows/audio off, real640×480 output; native and actual-device
screenshots reviewed. Independent successful presents corroborate. Actual draws
fall~1306 to~415/frame. Subsequent baked geometry/CPU-visible indices, simplified
prop colours and actor-read changes regress to~5FPS; they are experiments,
not accepted speed improvements. Latest101307 is4.978FPS, with all unforced
lifecycle/menu/runtime/loop gates passing. Post-window synchronized draws and
CPU upload waits guide investigation, but are not hardware GPU timestamps.
Power-of-two data addressing, shared fog uniforms and dedicated allocation
preserve the native comparison PNG exactly. Latest105907 all unforced cleanup/
menu/runtime/loop gates PASS; actual image reviewed. Dedicated buffers measured
HWM607.55MiB/minimum available286.67MiB; the subsequent cache run113907 measured
HWM687.33MiB/minimum available225.59MiB for only a small speed gain. Cache is now
opt-in; full-stack accounting remains open. Candidate121153 adds skipped
empty-buffer resets and a packaged renderer profile; its low-alpha world-pass
tradeoff changes<1% of the reviewed native Veldin image. Physical122223 reaches
12.70FPS. Candidate122542 spatial batches reaches14.94FPS; actual image intact,
all unforced cleanup/menu gates pass. Seven late observer samples show559.58MiB
process HWM/min available377.07MiB; not whole-run/whole-stack acceptance. Exact
completed inventories/metadata:152run dirs/48shared releases/one dataset. Physical
125828 original-FBO binding/attachment reuse reaches16.77FPS with intact image,
unforced cleanup and no extra FBO objects.25 samples: process HWM563.45MiB/min
available363.11MiB/max72.881C. Actor alpha-pass reduction132225 reaches17.91FPS,
with17pixels changed in the reviewed native frame; actual image/cleanup intact.
25samples: HWM560.18MiB/min available351.22MiB/max72.962C. Conservative billboard
CPU rejection133255 preserves the native image exactly and reduces135→114draws/
frame, but17.81FPS shows no end-to-end gain. Disabling detailed command clocks
134508 gives17.97FPS: profiling overhead is not the major blocker. Latest25samples
HWM559.97MiB/min available365.86MiB/max73.448C, all unforced cleanup/menu gatesPASS.
Parallel preparation135714 reaches17.83FPS/59.96gameHz, with instrumentation
dispatch overhead. Serial main/fixed execution141620 reaches18.72FPS with intact
native/actual images and unforced cleanup. Corrected main CPU shows~20ms fixed
work and~17ms post-update per frame; palette evaluation only~1.3ms. New sparse
system scopes will locate that cost. All remain experiments, not30/60FPS acceptance.
No clocks changed. The goal is
active,60FPS remains the target; older paused milestones below are historical.
See the handoff for candidates and active work.

**User viewing complete, 05:03 UTC:** user confirmed the persistent 045950
Veldin still image “looks good”, then requested close. App/fbv exit 0, no force,
native muOS menu restored, no owned processes/loops. Final exact SD2 inventory:
13 files/350,014 B, all metadata retrieved/hash-verified; 76 runs/22 releases/
one dataset. Direct framebuffer RGB pixels exactly equal the original rendered
frame; human LCD observation confirms this image. Live controls/audio, normal
performance and complete acceptance remain open. Broader work remains paused.

The explicit user-requested demo 043904 holds Veldin on the device from
04:44:53 to 04:46:53 UTC. Direct framebuffer capture at 04:44:58 is visually
reviewed: Ratchet/wrench and world are on the actual scanned display buffer.
Previous 041732 completed all unforced lifecycle, menu return and exact SD2
inventory checks. This latest demo's bounded final collection is running;
see the handoff and its result files. Controls/audio work remains paused.

**Update 04:24 UTC:** fixed Veldin 041732 now appears in a direct physical
framebuffer capture, visually reviewed at 640×480 (Ratchet/wrench, robot/world),
04:23:26/SHA 160e16b9... . Active display layer scans that buffer; independent
human LCD reply pending. Existing 90-second viewing hold resumes at 04:24:51,
then finish its frame-180 capture, lifecycle and exact SD2 inventories before
controls/audio work. No normal performance/memory or full acceptance claim.

Earlier diagnosis: final LCD output had a
confirmed thread-binding defect. Physical strengthened probe 040610 fails with
SDL's exact current-window error on the render worker; its cleanup is unforced.
Veldin drawable captures remain valid, but they do not establish LCD output.
Corrected scoped runtime 040852 builds; all 206 harness tests 040849 and native
worker-swap/pixel control 040911 pass. All 18 ARM/FAT integration cases 040909,
independent verification 041644 and corrected physical swap/pixel/cleanup probe
041652 pass. New Veldin viewing **041732 is active**, LCD observation pending.
Keep controls/audio
work behind this presentation fix. See the handoff for live handles/inventories.

This table is the authoritative handheld progress record. Milestones below
describe the destination; a proposed command, an installed library or an
available device is not evidence that a milestone has passed.

| Task | Milestone | Status | Scope / next deliverable |
|---|---|---|---|
| HH-00: establish remote access | Before M0 | Complete, frontend only | SSH, system inventory, visually checked 640×480 framebuffer capture, Down/Up event injection with original selection restored; procedures recorded in the workflow |
| HH-01: freeze the target | M0 | Complete | User confirmed official 2601.0 image provenance; pinned image/runtime/SDK/device inventory and 1,146-test native baseline passed the target gate. Derived runtime preserves the original image and adapts only hash-verified os-release metadata. Graphics/runtime execution claims remain in later gates. See implementation evidence below. |
| HH-02: cross-build and CPU lab | M1 | Complete, portable CPU scope | Four portable crates/ten binaries passed 989 fixture-backed ARM tests using pinned PRoot 5.5; all 19 levels, Gemlik, cache/UI/movie cases, 2,800 exact ARM/native hero ticks, A53 ABI/ISA negative probes and recursive ELF audits. Expanded harness: 52 passed. No engine or rendering claim. |
| HH-03: engine and presentation probes | M2 | In progress; game/display/lifecycle verified, broad controls/audio pending | Real Mali Veldin/LCD presentation and native muOS handoff are verified. User confirmed live gameplay using controls on October18; complete button/axis and audio acceptance remain open. October20 strict45/90 runs also pass unforced cleanup and independently stable delayed menu return. Current evidence and immutable inputs are in the handoff. |
| HH-04: first real level and budgets | M3 | In progress; >30 FPS Veldin feasibility passes, whole-stack budget open | October20 strict45/90 same-candidate192p Reduced/audio-off runs pass30.790/30.467FPS with accepted game clocks/presents, scene/log review, memory headroom, exact SD2 inventories and unforced lifecycle/menu return. Sampled process HWM~561MiB, minimum available~351MiB, cgroup failcnt0. See the performance report. 60FPS, whole-stack PSS/GPU accounting, broad levels/controls/audio/save-load/transitions and long-soak acceptance remain open. |
| HH-05: package and integration lab | M4 | Not started | PortMaster staging/launch plus VM integration; install/update/failure/cleanup/persistence scenarios use the same candidate artifacts |
| HH-06: broad coverage and optimization | M5 | Not started | All-level and long-transition regressions, low-memory soak, required optimizations; reviewed images and complete lane reports |
| HH-07: final hardware acceptance | M6 | Not started | Pinned device/software, real controls/audio, capture of the presented game, sustained timing/thermals/memory, release candidate evidence |

Future tasks should name their HH task/milestone, inspect its prerequisite
evidence, and keep unrelated lanes out of scope. At completion, update this
table with the achieved scope, exact checks, artifact paths and next unresolved
step; update the handoff's short pointer if the next task changes. Leave a row
partial when its exit evidence is incomplete. Keep proposed tooling visibly
separate from commands actually implemented and exercised.

Audio connection prerequisite, 2026-10-18 03:51 UTC: **035048 PASS**. Stock
ALSA default fails with private XDG alone (-112) and opens/closes with 0/0 when
only `PIPEWIRE_RUNTIME_DIR=/run` is added. Actual stock PCM/PipeWire libraries,
unchanged daemon/hardware format/configuration and zero samples written are
recorded. This is neither namespace/game audio nor physical playback acceptance.
Unbuilt runtime source now adds this measured route and strips foreign audio
overrides; all 206 harness tests **035820 PASS**. New runtime candidate, VM
coverage and device playback remain pending. Routing-lane harness/check-all/
Clippy **035012 PASS**; exact SD2 metadata/inventory
retrieved, ledger 67 completed runs/19 releases/one dataset. Additional requested
viewing run **035338** is active; final state belongs in the handoff.

User-requested viewing run, 2026-10-18 03:46 UTC: **033716 scene/lifecycle PASS**,
same verified engine/runtime/data and exact prior image. The owned game was held
for 75 seconds after real rendering, then resumed and returned cleanly to muOS.
User was notified during the hold; physical LCD observation requested but not
yet received. Keep that acceptance open. No normal memory/performance claim for
this deliberately paused run. Exact ledger 66 runs/19 releases/one dataset,
all metadata retrieved and independent menu/SD2/no-owned-resource check passes.
Controls work has current unbuilt mapping/diagnostic changes; see the handoff.

Continuation, 2026-10-18 03:26 UTC: **031733 game/lifecycle PASS**, exact actual
pixels equal 024323; all exits 0 and unforced cleanup/menu return. Source-data
lifetime fix evicts cache-only lumps once per generation and removes a duplicate
static core owner. Actual/native release 18,408,832 payload bytes; live Arcs,
per-root isolation, exact reload and disk cache tested natively and on A53.
Native units/checks/Clippy, source-matched ARM build and four ABI cases pass.
Peak memory does not improve in this observation: process PSS 638.08 MiB,
cgroup 537.30 MiB, zero failures at unchanged 600-MiB limit. Process + native
driver estimate 749.24 MiB; full accounting/budget and normal audio/input play
still open. Current desktop scene passes, strict paired comparison retains
known 1,442-pixel mode variation. Exact ledger 65 runs/19 releases/one dataset,
metadata retrieved/hash-verified; independent clean menu/SD2/resources check
03:24:09. All jobs terminal. Next: HH-03/M2 controls/audio, then normal-play,
PCM and unique-card coverage with complete memory observations. Do not introduce
more allocator tuning without ownership evidence or claim payload bytes as
peak RSS savings.

Historical 02:59 UTC snapshot: **uninstrumented 024323 game/lifecycle PASS**,
fixed initial glibc mmap threshold with unchanged full content/runtime/600-MiB
limit; exact actual pixels equal pre-policy 021618, matching native comparison.
Zero memory/memsw failures, kernel cgroup max 535.24 MiB, sampled process PSS
633.78 MiB. Driver pages at that sample 110.62 MiB; undiscounted sum 744.40 MiB
is not an exact total, complete GPU overlap/coverage remains open. Minimum
sampled MemAvailable 239.16 MiB. No full budget/audio/controls/performance pass.
Exact ledger 62 runs/18 releases/one dataset, all metadata retrieved; independent
normal-menu/SD2/saver/no-owned-resource check passes. No live jobs remain.

Historical 02:33 UTC snapshot: **uninstrumented 021618 game/lifecycle PASS**,
full Mali Veldin/frame 180/91 pipelines and all unforced cleanup. Zero memory/
memsw failures, cgroup max 598.34 MiB, but sampled process PSS 681.70 MiB exceeds
650 before complete GPU accounting. Reviewed image differs from prior Mali by
1,509 pixels; no strict fidelity pass. Exact ledger 59 runs/17 releases/one
dataset, all metadata retrieved and independent clean menu/SD2/resources check.
Process-local fixed initial 128-KiB glibc mapping policy now passes native checks
and zero changed pixels versus pre-policy 020330 (022901/022908). ARM 023259
building for unchanged-limit/workload verification; no target saving yet.

Historical 02:05 UTC snapshot: **diagnostic 015415 completes full actual
Mali Veldin/lifecycle PASS**, 91 active pipelines/frame 180, clean exits/all
unforced cleanup/menu return; reviewed image exactly equals actual 000244.
GDB confirms main waiting for rendering/render thread inside opaque Mali driver,
no allocation owner proven. Actual reclaim observes 215-MiB point RSS reduction.
Debugger intervention excludes memory/timing acceptance; sampled process peak
701.88 MiB still exceeds 650. Exact inventory 56 runs/16 releases/one dataset,
metadata retrieved, no deletion. Earlier preparation-boundary reclaim is now
implemented; corrected checks 020312 pass compile/lint/units/shader gates, native
capture building. New uninstrumented ARM verification is next; M3–M6 remain open.

Historical 01:56 UTC snapshot: **013801 fails at 300-s deadline**,
before pipeline-completion reclaim; no frame/complete pipeline marker. Initial
reclaim releases 63.54 MiB; sampled process PSS 712.07 MiB already exceeds 650.
All runtime/memory/loop cleanup and native menu return are unforced. Exact
inventories/metadata retrieved; no deletion. Bounded debugger attach/detach on
owned sleep passes. **015415 is active solely for userspace backtrace diagnosis**,
same frozen game/runtime/full content/ceiling, not a budget/performance run.
Separate AppExit fix passes native exact-image/log/exit checks (013923); not yet
ARM-built. Backtrace evidence is next before further memory implementation.

Historical 01:40 UTC snapshot: ARM build/audit **013454** and four
ABI cases **013640 PASS**, SD2 USB stage **013651** and publication **013743 PASS**.
Full physical Veldin **013801** is active with the new memory reclaim, unchanged
runtime/full dataset/600-MiB ceiling and read-only observer. Target results and
new exact inventories pending. Separate engine AppExit propagation fix passes
compile/lint, native capture pending; it is not part of frozen ARM 013454.

Earlier 01:35 UTC snapshot: **recovery verified**, new boot,
normal muOS menu/saver 0, real SD2 rw, no owned processes/loops (013230);
pinned inventory 013346 passes. Phase-completion heap reclaim passes compile,
lint, units and vertex-data-native checks (013034/013128). New full native
Veldin 013232 passes and exactly matches preserved 233701 pixels; four pipeline
batches reclaim unused pages, first point RSS falls 224.14 MiB. This is native,
not target budget evidence. ARM build 013454 is active before ABI/device replay.
No content or ceiling change. The broad goal and M3–M6 remain open.

Earlier resumed snapshot: **001544 is terminal failed**, with kernel-confirmed
memory-cgroup OOM after 91 pipelines became ready, client -9/worker 137 and no
frame-180 image. The corrected menu recorder passes actual ownership; automatic
loop cleanup fails. Guarded manual CLR_FD did not release the exact read-only
loop0. A guarded normal reboot was requested at 00:40 UTC after evidence retrieval;
post-reboot and resumed inspection `20261018T012908Z-resume-inspection-6786b1031f72`
both find SSH unreachable. Recovery is unverified; no further device graphics
run has started. Exact retained inventory is **51 runs/15 releases/one dataset**,
retrieved in 001544. Local pipeline-completion heap reclaim is implemented and
under validation; target memory improvement is unproven. Diagnostic-only native
003617 is complete but differs in 1,442 pixels from profiled 233701; investigate
with the preserved binary before asserting equivalence. See the handoff.

Historical 2026-10-18 00:17 UTC continuation: **first full actual Mali game image is captured**.
Veldin 000244 reaches frame 180/91 active pipelines and exits cleanly. Actual
640×480 PNG is visually reviewed; full SD2 data and 600-MiB ceiling unchanged.
Overall host command remains failed for a menu-readiness snapshot race. Recorder
now retains the validated observation and separately records later state;
202 harness controls pass, including ready→D and never-ready rejection. Fresh
physical replay 001544 (70485/observer 50890) is active. Prior run's independent
post-cleanup menu/resources/saver check passes; exact SD2 inventory is 50 runs,
15 releases, one dataset, all new metadata retrieved. No deletion. Sampled
process PSS 692.50 MiB plus driver pages 110.78 MiB is not a full settled/peak
budget; process-only target already fails. This is rendering progress, not
controls/audio/persistence/performance/650-MiB or final acceptance.

Previous continuation (00:04 UTC): shared animation keys pass full ARM portable
coverage **234155: 990 tests/ten binaries**, canonical Clippy, engine build/ELF
audit **235744**, and four ABI cases **000023**. Current ARM 2,800-tick hero output
also matches the preserved pre-edit native reference exactly; manual receipt
retains source differences and does not create the missing canonical baseline.
All 1,232 compiled inputs match native Veldin control 233701. SD2 USB stage
000041/MTP and publication 000147 pass. **Full physical Veldin 000244 is active**
(exec 61571, observer 15138), complete dataset/unchanged runtime 221724 and
600-MiB ceiling; no new device image/result yet. GPU-counter investigation
234618 now establishes page units with matching module/DWARF/disassembly and
4-KiB device pages. Process PSS alone is insufficient: prior sample's 704.38 MiB
plus 110.22 MiB driver pages gives 814.60 MiB before overlap discounts, not an
exact total/acceptance. Audit game mappings/pools/imports before claiming the
complete memory gap. New SD2 exact inventories are pending; prior 47/14 snapshot
is historical, and all new paths are registered in the handoff/workflow.

Previous continuation (2026-10-17, 23:43 UTC): animation sequence copies now share immutable
keyframes while sequence slots/headers and playback stay independent. Native
Veldin 233701 passes capture/log audit and exact pixel comparison with 230640.
Preserved old-candidate profile 234018 also passes: same-scene requested malloc
peak falls 31.63 MiB (569.99 -> 538.36 MiB); frame-clone allocations at each global
peak fall 39.17 MiB -> 2,424 B. These are native allocation measurements, not
handheld/full-stack acceptance. Check-all, feature/all-target check, canonical
Clippy, fixture regressions, guards and all-level/Gemlik smoke pass; historical
hero digest baseline remains missing. Full ARM portable suite 234155 is active,
with engine build queued only after it passes (serial job 68103). No new device
run/usable handheld game image yet; SD2 inventory remains 47 runs/14 releases.

Previous continuation (23:30 UTC): allocator page reclaim releases 71.16 MiB
point RSS on the actual handheld, but Veldin 231941 still hits the unchanged
600-MiB ceiling and is kernel-OOM-killed before a usable frame. Sampled process
PSS for game/helpers reaches 704.38 MiB, already 54.38 over the 650-MiB target;
true peak/remaining startup/GPU accounting remain unresolved. Native controls
230640/231032 match exactly; ARM build/audit 231547 and ABI 231746 pass. New
allocation ownership/backtrace evidence is needed rather than unchanged retries.
The user's apparent normal UI was its retained image: live 23:26 inspection
finds no frontend process while game is foreground. No game scene is claimed.
Clean unforced shutdown/menu return and post-cleanup no-owned-process/mount
check pass. Exact retained SD2 inventory: 47 runs/14 releases/one dataset.
Check-all/canonical Clippy, units/guards/all-level smoke/vertex-data-native pass;
strict Clippy warns on unchanged existing code and historical digest baseline
is absent, so the overall shared command still fails. No active jobs remain.

Previous continuation (23:04 UTC): actual native application handoff and physical
threaded EGL 225549 pass. The user's quick Veldin sample 225632 failed before
a usable image: 600-MiB ceiling reached, client -9/controller 137, memsw failcnt
8,087. Native UI ownership, unforced cleanup and menu return pass. Do not repeat
unchanged runs or claim a game scene. Memory profiling/lifetime work is next;
full content and limits remain unchanged. Two fbgrab reads show a stale menu,
not the Mali plane. Harness 230228 passes 201; full canonical 230251 log passes.
Fresh exact SD2 inventory/metadata covers 44 runs, 13 releases and one dataset;
all retained, user screensaver preference 0 preserved.

2026-10-17 20:37 UTC continuation (historical): HH-03's scoped memory prerequisite now
passes six actual ARM/FAT allocation/OOM/controller-death cases (201210) and
two physical stock-kernel allocation/OOM cases (201353), with unchanged parent
limits and complete owned cleanup. Runtime 201532 adds owned-memory-limit-v1;
all sixteen 256-MiB controller cases pass (201554), independently reverified
202355. Harness 203634 passes 179 cases; eight repository guards pass 202440.
These ceilings are containment, not acceptance of the 650-MiB full-stack budget.
Complete data passes fresh validation, but its first direct stream fails SSH
255/ReadError (202551); no dataset is published. Prepared stage 203451 is now
receiving the preserved 3.67-GB archive via guarded resumable host rsync.
Finish local-SD2 decoding/hash verification/publication before the distinct
device-game lane. Full game execution/materials, memory feasibility and M3–M6
remain open. Exact evidence/active job pointers are in the handoff.

Hardware access has been verified. Run capability and presentation probes on it as soon
as those candidates exist, rather than waiting for M6. Preserve the original
requirement for repeatable iteration without hardware; early device feedback
does not replace the CPU/ABI/render/VM lanes or their acceptance criteria.

## 1. Outcome and approach

Ship an AArch64 ReRAC package that launches from PortMaster on the Anbernic
RG40XX H with a pinned firmware/runtime baseline, uses hardware GLES, supports
the built-in controls and audio, and preserves settings and memory cards between
launches. The connected bring-up device currently reports **MustardOS 2601.0
Jacaranda**; reconcile that observation with the earlier 2601.1 label as described
below before freezing build inputs.
Match the existing game's behavior and supported data format. Desktop builds
remain regression controls.

Build the development lab first, then make the port pass its tests. Use fast
native tests for iteration, Cortex-A53 CPU emulation for ARM correctness, and an
isolated target filesystem for ABI and packaging checks. Add a small system VM
for process, input, audio and launch integration. A single emulator cannot prove
all of these things, and none of these layers proves Mali driver behavior or
physical performance.

The preferred initial delivery path is:

```text
PortMaster launch script
  -> Westonpack GLES/X11 bridge, if its prototype passes
    -> existing Bevy + winit + patched wgpu GLES renderer
      -> muOS-provided Mali EGL/GLES driver
```

Use a native cross compiler for the normal build loop. Preserve the current
renderer and portable game libraries. Replace a dependency only after a concrete
build, ABI, capability, memory or integration failure identifies the need.

## 2. Target contract and unresolved facts

The user initially identified the firmware as **2601.1 Funky Jacaranda**. Direct
SSH inspection subsequently found **2601.0 Jacaranda**, build `bc38efa0`, in both
`/etc/os-release` and `/opt/muos/config/system/version`; no 2601.1 update marker
was observed. Use the measured device baseline for initial bring-up and record
the discrepancy in HH-01. Do not silently upgrade the device or call a 2601.1
rootfs an exact match. If the firmware later changes, re-inventory and repin it;
2601.1 can have its own explicit compatibility profile.

Observed userspace facts include glibc 2.38, PortMaster `2026.06.23-0015` and an
installed `weston_pkg_0.2.squashfs`. The versioned profile
`.devcontainer/handheld/target.json` now pins the official firmware image,
device inventory, runtime/SDK indexes and native fixture baseline. The original
image tree is preserved; a derived runtime adapts only hash-verified os-release
metadata. The SDK is an explicitly compatible Debian build sysroot, separate
from target libraries. See implementation evidence below and the
[hardware workflow](../workflows/handheld.md). Never substitute a moving latest
release. Runtime hashes establish identity, not graphics compatibility.

Anbernic specifies four Cortex-A53 cores at 1.5 GHz, a Mali-G31 MP2, 1 GB RAM,
a 640×480 display and 64-bit Linux. These constraints make both memory and CPU
cost first-class requirements. [Anbernic specifications](https://anbernic.com/en-gb/products/rg40xx-h?variant=45377777860865).

Use `aarch64-unknown-linux-gnu`: little-endian ARMv8-A with GNU libc. Rust
distributes this target and supports cross compilation. AArch64 is the first
target; an ARM hard-float build would add a separate ABI and test matrix without
an established need. [Rust target documentation](https://doc.rust-lang.org/rustc/platform-support/aarch64-unknown-linux-gnu.html).

PortMaster's device database lists the RG40XX H on muOS as primarily `aarch64`,
with two sticks and glibc 2.38. The actual device's libc version was independently
checked over SSH. HH-01's library/symbol inventory is now pinned in the target
profile; the engine and runtime-loaded library closure needs the M2 probes.
[PortMaster device database](https://github.com/PortsMaster/PortMaster-Info/blob/main/device_info.json).

Before implementation depends on them, record the following in a machine-readable
target manifest, with origin, version, SHA-256 and whether each fact is observed
or inferred:

| Contract | Required evidence |
|---|---|
| Firmware | Match observed RG40XX H 2601.0 Jacaranda build `bc38efa0` with image/rootfs hashes; record any later explicit target change and kernel version/config |
| CPU ABI | ELF machine/interpreter, libc/libstdc++/libgcc symbol versions, supported instruction baseline |
| Graphics | Driver libraries and symlinks, EGL native platform, GLES version/extensions, formats and resource limits |
| Platform | PortMaster control/mod scripts, runtime squashfs hashes, helper versions, search paths and environment |
| Devices | Expected controller mapping, audio configuration, screen orientation, device-node access and foreground process handling |
| Storage | Script/data locations on both cards, case sensitivity, executable bits, free space and persistence paths |

Obtain the rootfs from an official image without booting hardware. Extract image
partitions and squashfs in containers with userspace tools; keep the original
read-only. Verify that the filesystem matches the target manifest and observed
device rather than relying on a download label. Headers and cross-link libraries
come from a matching SDK or a compatible, explicitly audited build sysroot.
Keep an unmodified target runtime
rootfs separate from that development sysroot.

Unknowns that image inspection cannot settle remain open: usable RAM after
firmware/GPU reservations, actual driver capabilities, wrapper compatibility,
physical control quirks, sound latency, thermal behavior and sustained speed.
Device access is now available, but the inventory and frontend-control check
did not exercise GLES, game controls or audio. Prepare a small capability probe
early and run it on the device as well as in the surrogate environments.

## 3. Repository findings and dependency decisions

The current Linux GLES reference is Bevy 0.19.1 / wgpu 29.0.4 with focused,
vendored Naga and HAL patches. It passed the documented desktop GLES checks;
that is a useful control, not an RG40XX H result. See the
[backend guide](../workflows/render-backends.md) and [vendor provenance](../../vendor/README.md).

| Component found in the checkout | Initial decision | Work and evidence required |
|---|---|---|
| `rc-formats`, `rc-game`, `rc-data` | Keep | Mostly Rust with small Rust dependencies; cross-build and run parser, PS2 arithmetic, gameplay, cache and save tests |
| `rc-video` | Keep | Already a pure Rust MPEG-2/PSS implementation; no FFmpeg port is required by the current game; check decoded frames and A53 CPU cost |
| Bevy 0.19.1 | Keep; audit features | `rc-engine` currently enables Bevy defaults; inventory the target-resolved feature graph and remove unused platform/plugins only after establishing equivalent desktop behavior |
| wgpu/Naga/HAL 29.0.4 | Keep exact patched versions | Test GLES context, shaders, limits, formats, uploads, readbacks, shadows and presentation; keep `vendor/gles.patch` reconstructible |
| winit 0.30.13 | Keep for the Westonpack experiment | Current renderer explicitly takes `bevy::winit::DisplayHandleWrapper`; direct framebuffer presentation is not currently implemented |
| rodio 0.22.2 → CPAL 0.17.3 → ALSA | Keep first | Cross-link ALSA, audit its configuration/runtime loads, test actual output separately from mixer correctness; use SDL audio only if the existing route fails |
| gilrs 0.11.2 → gilrs-core 0.6.8 → libudev | Keep first | Check libudev ABI, evdev enumeration and permissions; SDL's controller database is not automatically consumed by this path |
| X11/Wayland/xkbcommon and related libraries | Conditional runtime set | Determine the recursive shared-library and `dlopen` closure for the chosen window path; do not ship every desktop library from the build container |
| `rerac-extract` | Host preparation initially | Reuse the existing supported-disc extraction/verification workflow; copy validated data to the SD card. Target extraction is optional later |
| Desktop launcher | Outside initial port | PortMaster supplies launch/install integration; no sibling launcher changes are needed for the first working handheld package |

Lockfile presence is not evidence that a crate ships on Linux/AArch64. Save
`cargo metadata` and `cargo tree --target aarch64-unknown-linux-gnu -e features`
for the actual product configuration. Inventory native build scripts, assembly,
CPU dispatch, unsafe casts, alignment and endian assumptions. The initial source
search found no game-wide x86-only SIMD implementation; compilation and execution
still have to establish portability.

Bevy feature pruning must be deliberate: Cargo features are additive. A new
`handheld` feature cannot subtract Bevy defaults. Introduce explicit equivalent
desktop features and a handheld selection, then verify both resolved graphs and
all plugins the game uses. In particular, disabling this crate's default `gles`
feature today does not disable Bevy's defaults. Never ship the `dev` feature or
`bevy_dylib` as an accidental result of reusing the desktop test configuration.

## 4. Reproducible cross compilation and ABI checks

Create a separate rootless Podman build image and Cargo target volume. Keep
`rerac-dev`, `rerac-play`, frozen binaries and the desktop Bevy cache intact.
Pin the compiler, Rust toolchain, container digest, sysroot, dependency sources
and runtime inputs. Start with the project's documented Rust 1.99.1 toolchain
unless an observed problem requires a change.

PortMaster documents ARM64 container/chroot build environments; use their ABI
conventions as a reference, while adapting orchestration to this workspace's
rootless Podman rules. [PortMaster build environments](https://portmaster.games/build-environments.html).

The normal path is an x86_64 build container with an AArch64 GNU compiler and
Rust target standard library. A QEMU-driven ARM64 builder is a fallback for an
uncooperative native build system, not the default for every Rust compilation.

1. First compile a tiny C/Rust probe, then `rc-formats`, `rc-game`, `rc-data` and
   `rc-video`, then the engine. Build the existing graph before pruning it so a
   failure has a clear cause.
2. Set target-specific Rust flags to `-C target-cpu=cortex-a53`, or use generic
   ARMv8-A as a compatibility control. Never use `target-cpu=native`. Do not
   unconditionally enable LSE, SVE, dot-product or optional crypto instructions.
   Apply matching C/C++ flags to native dependencies; keep host build scripts and
   proc macros compiled for the host. Audit runtime-dispatched instructions
   rather than rejecting safe dispatch helpers merely for containing them.
3. Use a linker wrapper that always passes the chosen sysroot. Configure
   target-specific `CC`, `CXX`, `AR` and `pkg-config` search/sysroot variables;
   prevent host headers, `.pc` files and `/usr/lib` from leaking into the target
   build. Record compiler invocations for the first successful build.
4. Build release binaries with `--locked` and without `dev`. Keep symbols in a
   separate debug artifact. Try LTO/codegen-unit changes only after correctness
   and memory baselines exist; avoid fast-math changes to PS2 behavior.
5. Audit every shipped ELF: AArch64, interpreter path, `DT_NEEDED`, RPATH/RUNPATH,
   symbol-version requirements and recursive dependencies. Verify that required
   `GLIBC_*`, `GLIBCXX_*` and `CXXABI_*` versions are supplied by the target or
   explicitly bundled libraries. Resolve runtime-loaded libraries as well.
6. Execute the staged binary's `--version-json` and error paths with the target
   loader/libc. A successful link or version query alone is not the ABI gate;
   also exercise threads, allocation, filesystem access and the product paths.

Prefer dynamic GNU libc plus a small audited private library set. Keep the
firmware's compatible EGL/GLES driver. Do not bundle a random desktop Mesa or
Mali driver into the production package, replace the firmware libc, or make
static musl the initial solution to platform-library compatibility.

## 5. Resolve presentation before committing to a platform rewrite

The code presently creates a winit display and window. The vendored EGL HAL
accepts X11/Wayland handles on Linux, but has no direct muOS framebuffer surface
path. Therefore an ARM build can succeed and still fail before the first frame.
Relevant code: [renderer initialization](../../crates/rc-engine/src/render_compat.rs),
[application setup](../../crates/rc-engine/src/main.rs), and
[EGL HAL](../../vendor/wgpu-hal/src/gles/egl.rs).

Westonpack documents muOS support and a `headless noop kiosk crusty_x11egl` mode
for GLES/X11-EGL applications. Its bridge uses SDL2 for presentation, advertises
GLES through 3.2, and documents special handling for environment variables and
wrapped library paths. That makes it the first candidate, not a proven solution
for this wgpu version. [Westonpack modes and integration](https://github.com/binarycounter/Westonpack/wiki).

Run three increasingly representative probes through a pinned runtime:

1. Native EGL/GLES triangle: create the requested ES context, log vendor/version,
   clear, draw, swap repeatedly, read back and terminate cleanly.
2. Minimal winit + the exact patched wgpu: exercise ReRAC's display-aware adapter
   setup, surface formats, acquire/present, resize/reconfigure, upload/readback
   and FIFO. This catches extension/platform and external-context assumptions.
3. Minimal Bevy app using ReRAC's rendering initialization and representative
   materials, then one real level at 640×480 with audio and input added.

Prefer a genuine ES context. The current HAL may try desktop GL first, so make
the API selection explicit if the bridge needs it; verify logs instead of
assuming `backend: Gl` means ES. The desktop Mesa version-cap workaround belongs
only in the established Mesa test environment, not in the muOS launch script.

Capability checks must cover the actual linked shaders: at least eight storage
buffers per shader stage in the current renderer, total binding limits, storage
block sizes/alignment, texture dimensions/arrays, vertex attributes, relevant
texture/render-target formats, sRGB behavior, depth/stencil, sample counts and
required extensions. If the driver is short of a limit, design a bounded
resource-layout fallback or report a blocker; do not bypass validation or invent
capabilities. Defer optional 2×/4×/8× AA support until the base path passes.

If the bridge fails, record whether the failure is in context creation, driver
capabilities, HAL assumptions, input, memory or overhead. Fix a small bridge/HAL
incompatibility if maintainable. Otherwise prototype a direct SDL2/EGL platform
backend. This fallback requires an event loop, Bevy window/render-target glue,
explicit EGL context/surface ownership and version-specific wgpu HAL integration.
SDL framebuffer windows do not become supported wgpu surfaces just by replacing
winit. Never fabricate X11 handles or let two owners independently swap or modify
the same GL context. Make this larger change only after the small probe shows
why it is needed.

## 6. The hardware-free test lab

Each lane has a distinct claim. Record the renderer and runtime actually used in
every result, and expose untested target behavior instead of reporting a blanket
"muOS passed".

| Lane | Environment and purpose | What a pass establishes | What it cannot establish |
|---|---|---|---|
| A: native regression | Existing container; current Vulkan/GLES reference, deterministic fixtures | Game/render behavior stays consistent; fast feedback | ARM execution or muOS integration |
| B: ARM CPU | Explicit `qemu-aarch64 -cpu cortex-a53` with target loader/rootfs in isolation | Exercised A53 instructions, target binaries/libraries, parsing, gameplay, video, mixer and persistence | Target kernel, Mali ioctls, physical timing or complete instruction-path coverage |
| C: target ABI/package | Unmodified muOS userspace plus staged production package | Library closure, loader/symbol compatibility, data/error contracts and target userland tools | Successful proprietary GPU initialization without the GPU |
| D: software GLES | Private native display with Mesa software GLES; short ARM/software-Mesa cases where practical | Real GL resource/shader/readback behavior, deterministic captures, target render code on selected cases | Mali compiler/driver equivalence or H700 speed |
| E: system integration | QEMU `virt`, Cortex-A53, four vCPUs, 1 GiB, generic Linux kernel, muOS userspace where viable | Guest process lifecycle, real launch scripts, filesystem persistence, synthetic devices, low-memory behavior | An H700 board boot, stock kernel equivalence, real controls/audio/display |
| F: device acceptance | Actual RG40XX H on pinned software; access verified, game probes pending | Physical driver, performance, controls and lifecycle claims exercised by the relevant probe/suite | Other firmware/device variants not tested |

QEMU user mode translates syscalls onto the host kernel; even using the real
rootfs does not make it a muOS kernel test. QEMU's `virt` board is explicitly a
generic virtual platform and supports Cortex-A53; it is not the RG40XX H.
[QEMU user mode](https://www.qemu.org/docs/master/user/main.html),
[QEMU ARM virt platform](https://www.qemu.org/docs/master/system/arm/virt.html).

### Lab mechanics

- Install build/test tools only in dedicated containers. Run QEMU explicitly;
  do not require privileged host binfmt registration or copy PortMaster's
  privileged Docker setup verbatim. System emulation can use TCG on this x86
  host; ARM KVM is not available simply because x86 KVM is installed.
- A `-L` loader prefix is not a filesystem sandbox. Use an isolated rootfs and
  explicit guest mounts. Make subprocess execution deliberate: a single ELF
  runner does not automatically make an ARM shell's children work without
  binfmt support. Run the complete guest process tree in the system VM, or use
  a verified userspace exec-translation wrapper.
- Keep the exact-runtime lane separate from a software-rendering overlay.
  AArch64 Mesa libraries and a virtual display can replace graphics only in the
  surrogate lane. Neither an x86 GPU driver loaded into an ARM process nor
  arbitrary `libMali` execution without its kernel device is a viable substitute.
- Start with existing private Weston validation helpers for native rendering.
  Add pinned software Mesa and bridge probes on that private display. An x86
  build of a bridge can test its contract, but is not evidence for its shipped
  ARM binary. Do not spend the first milestone emulating the Mali GPU or booting
  the untouched H700 firmware image.
- In the VM, use a known virt-capable kernel with virtio storage, serial console,
  virtual input and a dummy/virtual ALSA device. Add the muOS launch userland
  through an explicit adaptation layer; firmware-specific services and devices
  that are stubbed must be listed. Test the real shell scripts beyond the mocks.
- Cache read-only base filesystems and create disposable writable overlays per
  run. Give each run unique cards, settings and logs. Snapshot installation
  state; test a cold install and an update retaining a separate test card.
- Configure bounded timeouts, signal escalation only within the run's process
  group, serial/log collection and teardown verification. No test may stop an
  unrelated game, compositor or user container.

### Coverage and failure detection

| Area | Automated scenarios and assertions |
|---|---|
| CPU/data | Synthetic parsers/cache tests; fixture-backed PS2 math and gameplay; all 19 level-load/tick smokes; selected long replays; cold and warm data/cache paths |
| Cross-architecture behavior | Exact integer, asset-decoder and save/CRC comparisons; deterministic gameplay digests against the native reference; investigate float/order divergence before allowing narrow documented tolerances |
| Video/audio | Decoder frame checks, movie transitions, deterministic mixer PCM, 48 kHz stereo output path, startup/shutdown and underrun accounting; test audio enabled as well as disabled |
| Rendering | Shader interface tests, all-level captures, water/effects/shadows/skinning/menu composition, boot movies/title/card prompts, offscreen and primary-window capture, repeated surface lifecycle |
| Controls | Both sticks including diagonals/center, d-pad, face/shoulder/trigger buttons, Start/Select and available stick clicks; disconnect/reconnect and focus; inject input at the platform boundary and assert the resulting PS2 pad bytes |
| Lifecycle | Launch, clean quit, exit hotkey, launch again, crash during gameplay, missing runtime, missing data, unsupported data format and initialization failure; correct return status and no leftover helpers |
| Persistence | Save in one process, load in another, CRC validation, settings changes, interrupted/full-disk writes and read-only data; retain test saves across a simulated package upgrade |
| Memory/storage | Largest level, movie→game, travel with old/new assets overlapping, repeated level cycles, cache eviction and disk-full handling; detect growing resident/asset counts and OOM events |

Scripted gameplay input alone does not test evdev/gilrs or SDL enumeration. Use
unprivileged adapter tests for mappings and VM virtual devices for OS integration;
reserve the final button/axis acceptance for hardware. Likewise PCM correctness
and an ALSA null sink do not prove physical playback quality.

Include targeted D-pad mapping, hotkey cleanup, suspend/resume and persistence
cases on the observed firmware. If adding a 2601.1 profile, its release notes
specifically describe changes in those areas and native exFAT handling; test
those differences rather than attributing them to the current 2601.0 device.
[2601.1 changes](https://muos.dev/release/current/2601_1).

Rendering success requires complete error-log checks, the expected completed
capture, decoded PNG dimensions and image inspection. Combine image-difference
thresholds and region checks with initial human review; account for expected
driver rasterization differences without silently approving blank or missing
draws. Reject shader/device/readback errors even if the process exits zero.
Add harness fault cases such as a missing shader, insufficient capability profile
and a missing library so the lab demonstrates that it detects failures.

Missing fixtures must fail fixture-required lanes, with an explicit inventory
and exercised level/test counts. Public CI may run synthetic tests without game
data; private local/runner jobs mount the user's extracted data read-only. Never
commit or upload disc assets, personal saves or raw fixture-containing artifacts.

Use actual GLES limits for execution. A constrained adapter profile is useful
for checking our requirements and fallback decisions, but cannot simulate Mali
behavior by changing a version string. Separate audio-enabled references from
audio-disabled ones: `RC_AUDIO=0` changes this game's RNG consumption.

## 7. Memory and performance are feasibility gates

Measure memory early, before treating compilation as the hard part. The existing
[performance notes](performance.md) mention roughly 1 GB as a historical,
unprofiled concern, already near the device's entire RAM. That is a reason to
measure, not a current handheld measurement.

Start with 640×480 physical output, 4:3 and the Original graphics behavior. The
window currently defaults to 1024×768; avoid allocating that size before the
handheld configuration applies. Use native/window resolution initially and
evaluate the existing 416-line option separately. Do not make hidden gameplay,
shadow, detail or audio reductions to produce a benchmark result.

Record game/helper PSS/RSS, allocation high water, retained CPU data, estimated
GPU allocations, render targets, draw counts, upload bytes, decode/mixer cost and
transition peaks. `rc-data` already has `forget_level`, called by `level_switch`;
audit remaining references and asynchronous old/new-level overlap rather than
assuming there is no eviction. If peak loading exceeds the budget, introduce a
bounded/sequential load path and verify its transitions and failure recovery.

Set a provisional 650 MiB budget for the entire port stack, including accounted
graphics allocations, leaving the rest of nominal RAM to firmware and reserves.
Replace that number with observed available RAM and a documented safety margin
when target evidence exists. Apply cgroup memory limits in the lab and a 1 GiB VM
with no swap; account separately for driver allocations omitted from cgroups.
Software Mesa's memory overhead is not a measurement of Mali's. A quota or four
virtual CPUs is also not a Cortex-A53 performance model.

Optimize measured costs in order: retained/duplicated level data and texture
copies, transition peaks, excess engine features, render targets/passes and
uploads, draw submission, task scheduling, then video/mixer hotspots. Evaluate
thread counts on the target profile; do not reuse an old desktop thread cap as a
universal fix. Keep the existing PS2 arithmetic and game tick semantics.

Aim for 60 rendered FPS with audio at 640×480; establish feasibility on hardware
before promising it. If necessary, evaluate 30 rendered FPS while preserving
60 Hz gameplay and correct audio/wall-clock speed, and explicitly document the
tradeoff. Verify that the current catch-up/drop policy does not mask persistent
slow simulation. QEMU speed and the Radeon reference cannot predict H700 FPS.
Record p50/p95/p99 frame times and stalls on representative CPU, GPU, movie and
travel workloads, including a sustained 30-minute device run and repeated boots.

## 8. PortMaster package and user flow

Build one package from the same staged artifacts used by the lab. PortMaster
requires metadata, a launch script, game directory, README, screenshot and
license files; it also defines platform/control/cleanup helpers and per-architecture
private library directories. Pin the actual control scripts used for testing.
[PortMaster packaging guide](https://portmaster.games/packaging.html).

Proposed submission source layout:

```text
rerac/
  port.json
  README.md
  screenshot.png
  gameinfo.xml
  ReRAC.sh
  rerac/
    rerac.aarch64
    assets/shaders/...
    libs.aarch64/...
    licenses/...
    gamedata/             # supplied separately by the player
    conf/                 # settings and memory cards
```

This is a source/package layout, not a hard-coded installed SD path. muOS can
place menu scripts separately from game data and can use either card. For the
user's connected device, **SD2 (`/mnt/sdcard`) is the required main drive for
ReRAC reads and writes**. Keep bring-up files under `/mnt/sdcard/rerac/`, verify
the card is mounted before writing, and retain manifests for exact cleanup;
follow the [storage policy](../workflows/handheld.md#device-storage-and-cleanup).
Resolve package/menu locations using the pinned PortMaster integration, keeping
the user's installation on SD2. Test other card configurations in the lab;
do not move this user's files onto SD1 to exercise them.
The muOS documentation describes its PortMaster setup and per-game data-copy
instructions. [muOS PortMaster integration](https://muos.dev/installation/portmaster).

The launch script must:

1. Locate and source PortMaster controls and the muOS module, resolve the data
   directory, check architecture and runtime availability, and create only its
   own configuration/log directories.
2. Validate the provided data before launching. Initially instruct players to
   extract/verify their supported disc on a desktop and copy the output; show a
   useful controller-readable message for missing/wrong-version data. Document
   required SD space, including optional prepared cache and staging overhead.
3. Pass an absolute `--data-dir`, `WGPU_BACKEND=gl`, the handheld display defaults,
   a persistent `RC_SETTINGS_FILE` and a persistent `RC_SAVE_DIR`. Keep shaders
   beside the executable. Respect saved options after first-run defaults.
4. Supply runtime/library variables through the wrapper's supported environment
   interface. Avoid replacing system graphics libraries globally. Preserve
   timezone context for save timestamps.
5. Use native analog controls through gilrs if validated. PortMaster's
   `SDL_GAMECONTROLLERCONFIG` alone cannot configure gilrs; add a tested mapping
   or an SDL input adapter if needed. Use `gptokeyb` for the exit chord and only
   necessary mappings; prevent double input and choose an exit chord that does
   not consume normal game controls.
6. Call the appropriate foreground/platform helper for the actual executable,
   retain the game exit status, clean up only helpers it started and restore the
   menu on success, error and signals. Use scoped cleanup/traps compatible with
   the pinned control scripts rather than broad `killall` commands.

Publish no extracted game data. Include project, vendored patch and all shipped
library licenses/provenance. Resolve whether a shared Westonpack runtime is
declared or privately included using the current PortMaster metadata conventions.
Mark only tested architectures/device capabilities; PortMaster catalog submission
and acceptance are separate from producing a locally installable package.

The existing [desktop packager](../../tools/package/package.sh) derives the CPU
from `uname`, reads `target/release`, executes the product directly, and has a
desktop-only allow-list. Add a separate handheld packaging mode/tool using an
explicit target and staging manifest. Do not relax the desktop allow-list or
label a cross-built file using the build host's architecture. Validate staged
version output through the ARM runner and include a reproducible build manifest.

## 9. Milestones, order and exit criteria

Keep each milestone reviewable. Estimates are engineer time after dependencies
and images can be obtained, not delivery promises; display and memory failures
can add substantial work. Re-estimate after M2 and M3.

| Milestone | Depends on | Work / approximate effort | Exit evidence |
|---|---|---|---|
| M0: freeze target and baseline | — | Match the observed device's image/runtime inventory, hashes, native baseline and fixture contract; 1–2 days | Target manifest; known/unknown list; reproducible baseline artifacts |
| M1: build lab and portable ARM tests | M0 | Cross image/sysroot, A53 runner, ELF audit, xtask target support; 2–4 days | Clean cross-build of portable crates; real fixture-backed ARM tests and failure-detection checks |
| M2: engine ABI and display experiment | M1 | Full graph build, three graphics probes, Westonpack assessment; 3–6 days | Staged ARM engine with valid ABI; bridge/HAL prototype evidence, actual device capability/probe results and explicit display decision |
| M3: one-level end-to-end / memory gate | M2 | Boot/title/level, input/audio adapters, memory inventory and initial fixes; 3–7 days | ARM surrogate captures, controls/PCM, unique-card save/load, bounded memory; revised feasibility assessment |
| M4: package and system integration | M3 | PortMaster launch path, VM userland adaptation, install/update/error/lifecycle tests; 3–5 days | Installable private archive; automated real-script runs and clean return to test frontend |
| M5: broad regressions and optimization | M3–M4 | All-level render/tick coverage, long transitions, low-memory soak, required dependency changes; 5–10 days initially | Complete lane report with fixture counts, image review, memory bounds, no unexplained regressions |
| M6: target acceptance and release candidate | M5 + device access | Run the prepared probe/suite on hardware; fix driver, controls, timing and thermal issues; 2–5 days plus findings | Exact device/software report, acceptable sustained performance and memory, persistent saves, release archive |

A straightforward path is approximately 4–8 engineer-weeks. A direct SDL/HAL
backend or major memory/render changes require a new estimate. Hardware-free work
can complete M0–M5 and prepare the full candidate; M6 remains explicitly pending
until measured on the device. Hardware access now exists, so use it for early
feedback while keeping the hardware-free lanes reproducible. Do not mark
emulated or frontend-only success as game/device acceptance.

Prioritize the cheap decisions: target identity → portable ARM execution →
minimal presentation → memory feasibility → full integration. Do not cross-port
the desktop launcher, rewrite the renderer, or broaden to other handhelds before
these gates justify the cost.

## 10. Proposed repository work and repeatable commands

This section describes the intended complete interface. The hardware workflow,
target inventory, fixture/baseline/harness gates, image/runtime tools and portable
CPU/ABI bring-up now exist; see `tools/handheld/README.md`. Engine build, rendering,
packaging and VM integration commands below remain proposed until exercised.

| Location | Planned responsibility |
|---|---|
| `.devcontainer/handheld/` | Pinned cross-build and lab images, target manifest, sysroot preparation and host orchestration |
| `tools/handheld/` | ELF/runtime inventory, QEMU runner, VM recipe, capability/bridge probes and package staging rules; dev-only |
| `tools/xtask/` | `build-handheld`, `package-handheld` and `test-handheld` orchestration, explicit target/profile/runner support |
| `crates/rc-engine/` | Equivalent explicit Bevy feature groups, display/input integration only where required, handheld defaults and diagnostics |
| `crates/rc-data/` and level loading | Measured lifetime/peak-memory fixes if required |
| `packaging/portmaster/` | Launch script, metadata, data-install instructions and license manifest |
| `docs/workflows/handheld.md` | Exists: verified SSH/frontend capture/input procedures and inventory; extend as the build/lab workflow is implemented |
| `work/handheld/<run-id>/` | Ignored immutable candidate binaries, manifests, logs, images and metric reports |

Proposed container-side interface:

```text
cargo xtask build-handheld
cargo xtask test-handheld abi
cargo xtask test-handheld cpu
cargo xtask test-handheld render
cargo xtask package-handheld
cargo xtask test-handheld package
cargo xtask test-handheld vm
cargo xtask test-handheld all
```

Keep every test invocation behind `cargo xtask test-*`. The current runner
hard-codes `--workspace --features rc-engine/dev`; extend it with a separate
target configuration so ARM tests do not require a dynamically linked Bevy build
or change the desktop cache. Host xtask/proc macros run natively; test binaries
run through the selected target runner. Do not pass a global build target that
accidentally makes the orchestration executable ARM-only.

Every job records source revision/dirty state, exact command/environment,
toolchain/image/sysroot/runtime hashes, binary/shader/data-manifest hashes,
renderer identity, scenario/seed/ticks, fixture counts, resource peaks and result.
Keep target-independent references reviewable in source; retain private assets
and candidate evidence under ignored `work/`. Never overwrite the reference on
an ordinary test run.

For each edit, run the existing relevant native xtask tier and the affected
handheld lane. Before a candidate, run `test-handheld all`, the required native
full suite, `cargo check-all` and `cargo clippy-all` inside development containers.
Schedule broad jobs locally or on a private runner initially; adding public CI
is optional and must retain the fixture separation. Serialize competing Cargo
and GPU workloads. Preserve and report the existing personal-path guard baseline
and unrelated warnings rather than weakening checks.

Automated runs explicitly set `RC_SETTINGS_FILE=0 RC_SAVE_DIR=0 RC_CACHE=0`;
persistence/cache scenarios replace these only with unique test-owned paths.
Audio-output scenarios must opt into `RC_AUDIO=1` in their dedicated child run,
since the current generic test runner sets audio off. Normal PortMaster launches
use persistent paths and enabled audio, so both configurations need coverage.

## First implementation batch

1. Continue HH-01: freeze the observed 2601.0 Jacaranda device identity, record
   runtime/graphics hashes, acquire a matching image/rootfs/SDK, and capture the
   native fixture baseline. Keep any prospective 2601.1 profile separate.
2. Add the isolated cross image, target manifest and explicit A53 runner. Prove a
   small probe and portable-crate fixture tests, including a deliberate failure.
3. Cross-build the unchanged engine graph; preserve the compiler and ELF reports.
4. Run the tiny EGL and exact winit/wgpu probes against the available surrogate
   bridge environments and on the connected handheld. Preserve the probe archive,
   exact runtime identity and remaining unverified behavior.
5. Measure one-level/transition memory with the existing engine and choose the
   next work from evidence: dependency fix, bridge fix or memory reduction.

Initial planning-session limit: container status inspection was blocked by Podman's
attempt to chmod a read-only `/run/user/1000/libpod` in this tool sandbox. No
container, build, test or dependency-install operation was performed. Resolve
container orchestration access at implementation time without modifying active
play containers or installing host build packages.

## Implementation evidence (2026-10-17 UTC)

Shared controller/device EGL lane (12:58 UTC): `handheld/launch.py` now composes
the tested ownership helpers into a supervised runtime, preserving application
status and recording complete process/namespace/cleanup receipts. Immutable
candidate `20261017T123748Z-build-bridge-runtime-da798a84a8fe/candidate` contains
the shared source, unchanged upstream seatd and ISC/MIT licenses; manifest SHA
`551a2924be0832bed45ebd71876b84c465a13d2df4691d4e2121ba0e04a723ad`.
Earlier candidate/failed strict VM evidence is retained. The failure identified
duplicate group TERM delivery and an outer cleanup budget shorter than the
inner sequence; leader-first signaling and 2/15-second app/worker budgets fixed
it. Owned path text no longer produces false error matches; diagnostics remain
strict and original logs remain intact.

Final generic ARM/FAT pass `20261017T124458Z-bridge-vm-3fd34ebfa64e` exercises six
controller cases and two additional deadline repetitions, alongside all earlier
storage/runtime/foreground checks. Every deadline returns 124 without forced
teardown, restores foreground state and releases owned loops/processes. The
exact candidate runs on a new 512 MiB virtual SD2; guest SD2/root unmount cleanly.
Independent source/candidate/receipt/log verification passed
`20261017T125453Z-verify-runtime-708c61c12cec`. No GPU or physical frontend is
initialized by this generic-kernel lane.

`device-egl --candidate EGL_DIR --runtime-candidate RUNTIME_DIR` now checks
transport/platform/idle frontend, verifies ABI, streams immutable SD2 releases,
uses a unique owned runtime copy, supervises the real window probe and retrieves
bounded hash-checked bytes. Host validation requires actual Mali identity, exact
pixels, lifecycle/ownership receipts and clean logs. It does not establish
physical scanout, input/audio or later wgpu/Bevy/game acceptance. Attempt
`20261017T122905Z-device-egl-f8ca17bc016d` stopped at refused SSH before uploads.
121 harness tests and eight repository guards passed; exact commands, hashes,
failed-run details and next steps are in the lab README/current handoff.
The Rust bridge lane still needs explicit X11 selection: its pinned winit
prefers an advertised Wayland backend, while the C probe explicitly uses Xlib.
M2–M6 and the full goal remain incomplete; no new device files were created.

Crusty loader/FAT storage (12:04 UTC): production client environment and optional
private `/tmp` view now accommodate Crusty 0.4's two fixed library symlinks while
binding all ordinary temporary/home/cache/config/data locations to the owned
run disk. Actual ARM loader interposition and OS Mali/SDL symbol loading passed
`20261017T114914Z-bridge-vm-e51ce11e9e39`; no GPU/context initialized. New FAT/NLS
VM inputs: `20261017T115423Z-vm-prepare-97f0b9faaa47`. The dosfstools 4.2-1
formatter is pinned from official Debian package metadata and extracted per run,
without host installation or access to host block devices.

Final full FAT pass `20261017T115909Z-bridge-vm-50e4cac976ff` uses a new 256 MiB
virtual SD2 mounted at `/mnt/sdcard`. The actual filesystem rejects symlinks;
private loader aliases work and independently checked bytes prove all five
ordinary locations reach the run disk. Normal runtime/foreground/loader files
stay in the named ReRAC tree, with a manifest and append-only evidence export.
The existing protocol, read-only runtime, loop death/preservation and ten
foreground cases also pass; both virtual SD2 and root unmount cleanly. Separate
fault/sentinel fixtures use the lab share. This is generic 6.1 ARM userspace,
not stock 4.9, physical frontend recovery or GPU/presentation acceptance.

Harness: 111 passed `20261017T120342Z-harness-02c53f7330f8`; native scope/lifecycle
passed `20261017T120128Z-bridge-scope-c05830f9db75`; eight guards passed
`20261017T120238Z-repo-guards-3cc0e62c7726`. Deployment now rejects FAT case
aliases/trailing-dot components before extraction. Inspection reads bounded SDL
settings/display mode; the fixture's `muxplore` is not a device observation
(the pinned firmware script launches `muxfrontend`). Device retry
`20261017T120241Z-device-platform-67ea5d3934c9` still refuses SSH; no device files
were created. Next: compose device probe staging/controller/evidence retrieval
using these helpers, then run physical graphics/foreground gates. M2–M6 remain
incomplete. See the lab README for exact artifacts, hashes and commands.

Scoped foreground adapter (11:42 UTC): production `handheld/foreground.py`
uses the unmodified pinned 863-byte MIT `mod_muOS.txt`, SHA-256
`fb5da57e28bd9bf2a5826a1a280dd16a44e614da8aed7f71b310bb819f3b0b5f`.
It verifies existing frontend state, records the actual executable basename and
owns registration/restoration in a separate watcher. Private mount views bind
only captured state inodes; optional fields remain absent in the helper's view
even if another owner creates them globally. Cleanup restores exact bytes only
while its path/inode/value still match, preserving foreign/replaced state.
All ordinary snapshots/logs/receipts belong on SD2; only the necessary fixed OS
protocol fields and ephemeral private mounts are exceptions. The full control
script and installed helpers remain untouched.

Final combined `bridge-vm --runtime-image --foreground` pass:
`20261017T114019Z-bridge-vm-763f97f0e51a`. Actual headless ARM Xlib client plus
Weston/seatd, read-only runtime, loop death cases and ten foreground cases all
passed, with clean guest unmount/poweroff. Foreground cases cover each optional
field alone, application status/body failure, controller SIGKILL during/after
registration, foreign value, replaced path, busy frontend, actual partial helper
failure and a newly appearing field. Strict host checks require complete
statuses, bytes, field coverage and cleanup actions. Initial bind failure and
both earlier passing runs are preserved. This uses simulated OS fields on the
generic 6.1 ARM guest, not a physical frontend or stock 4.9 kernel.

Final harness: 104 passed `20261017T114210Z-harness-8e1b2eba483d`;
eight guards passed `20261017T114222Z-repo-guards-27e16802d240`.
Read-only device retry `20261017T113907Z-device-platform-4fed28f2ffd0` still
refuses SSH, with no device writes. Next: compose/exercise the scoped device
adapter and actual EGL/word/surface/Bevy/game gates when transport returns.
M2–M6 and the full port goal remain incomplete.

Native EGL window probe (11:15 UTC): standalone Xlib/EGL/GLES implementation now
explicitly requests/queries ES 3.2 and a real 640×480 back-buffered single-sample
window, checks advertised swap interval 1, draws changing triangle colors for
16 successful swaps, checks all 307,200 pixels, and requires clean GL/EGL/X11
teardown. Host independently rechecks raw pixels and exports a reviewed PNG.
This checks the drawable before the final swap; it does not prove scanout.
Native Radeon pass `20261017T110902Z-egl-native-276c2b7d7b5a`; actual llvmpipe
pass `20261017T110850Z-egl-native-f6a67d8fac97`; real invalid-shader rejection
and clean teardown `20261017T110751Z-egl-fault-568b3d5e878b`. The negative control
creates no success report/image and classifies only its exact shader diagnostic.

Frozen ARM candidate `20261017T110911Z-build-egl-46549681ce96/candidate`,
102,032-byte `egl-probe.aarch64`, SHA-256
`ef040ee280fc8c1c21fc48dbd31b4009c7fc8a20a738ee7c2f0f754e53eb0b99`.
Exact SDK/source/license and recursive ELF receipts are retained. A53 loader
version/usage passed `20261017T111052Z-egl-abi-ae0fa56eab1d`; no ARM graphics
initialized. Its distinct kind is accepted by `deploy` for verified SD2 staging,
without automatic execution. Harness: 97 passed
`20261017T111144Z-harness-5d2f5f2aebe3`; eight guards passed
`20261017T111401Z-repo-guards-bb14976fc886`.

Native Xwayland uses an owned inherited abstract socket, preserving the read-only
host X11 socket mount; its server/helpers terminate and reap cleanly. The software
display uses pixman and SHM with GLX disabled; hardware errors in earlier
attempts remain failed evidence. New container-only Xwayland 24.1.13 dependencies
did not upgrade existing graphics libraries; the recipe/receipts are recorded.
Latest read-only hardware retry `20261017T111307Z-device-platform-b327f5a223f0`
still refuses SSH. No device files were created. The remaining M2 work is scoped
foreground integration and actual target EGL/word/surface/Bevy/game execution;
native and loader results do not complete physical presentation acceptance.

Read-only runtime mount (10:48 UTC): production `handheld/squashfs.py` verifies
a unique owned image copy and leases it using Linux 4.9-compatible ioctls plus
an ownership watcher started before SET_FD. It clears only the recorded backing
inode, including controller death before AUTOCLEAR, and mounts the read-only
filesystem only in the fresh worker namespace. This avoids unpacking symlinks
onto SD2 vfat or attaching the shared installed archive. New generic guest
module inputs: `20261017T103552Z-vm-prepare-a745e375b60a`.

Final `bridge-vm --runtime-image` pass:
`20261017T104336Z-bridge-vm-f42a0cbb6431`. EROFS write rejection and flags prove
read-only mounting; actual Xlib/Weston/seatd lifecycle and guest unmount/poweroff
pass. Pre/post-AUTOCLEAR SIGKILL (observed flags 1/5), body exception, and
controller death while mounted release the exact image and reap all descendants.
Caller loop/mount state and another mounted runtime's binary hash stay intact.
No host loop devices are exposed to QEMU and no hardware files were created.
Generic 6.1 ARM kernel evidence does not prove stock 4.9/Mali behavior.

Final harness: 92 passed `20261017T104611Z-harness-b338b897791e`; real namespace
contract passed `20261017T104658Z-bridge-scope-785ed857101f`; eight repository
guards passed `20261017T104741Z-repo-guards-d2268ded7c41`. Read-only hardware
retry `20261017T104554Z-device-platform-8863251d46d3` still refuses SSH.
Inspection now includes filesystem/loop and bounded foreground state. Actual
foreground/PortMaster integration still needs scoped adaptation: the pinned
module writes OS state and full control script renames installed helpers and
has framebuffer/fixed-temp side effects. M2–M6 remain incomplete. See lab README
for commands, exact scope and ownership assumptions; earlier evidence is intact.

Scoped bridge continuation (10:29 UTC): production namespace/Weston helpers live
under `crates/rc-engine/handheld/`, independent of dev tools. The separate rootless
lab passed the actual device-prerequisite wrapper and six namespace/lifecycle
cases under `20261017T102843Z-bridge-scope-6257ce07c031`. Exact ARM runtime CLI
startup passed `20261017T094231Z-bridge-abi-9c9932a04270`; pinned wp_weston is
13.0.90, Xwayland 21.1.0 and seatd 0.8.0. The current SDK's missing
all-architecture X11 headers are supplied by a recorded per-run overlay; the
Docker recipe is fixed for future builds, with the existing image preserved.

Generic QEMU virt inputs `20261017T102114Z-vm-prepare-3b56e186104b` pin Debian
6.1.0-50/6.1.176-1 kernel, initrd and exact module package, plus a new immutable
muOS base disk. Each guest uses four A53s, 1 GiB, no network/GPU and a private
qcow2 overlay/run-only share. The bundled daemon's client-link double removal
also crashes in the full ARM guest (`20261017T102132Z-bridge-vm-f035290d67c8`),
independently of PRoot. Unmodified MIT upstream seatd 0.8.0, source commit
`3e9ef69f14f630a719dd464f3c90a7932f1c8296`, built/passed all three upstream A53
tests and ABI closure under `20261017T102530Z-build-seatd-01b12aa74dd9`.
Its private candidate replaces only that run's daemon; original runtime and
device files remain intact.

With that candidate, `20261017T102710Z-bridge-vm-0300d9eac53f` passed actual Xlib
map/resize/sync/disconnect, clean Weston/seatd exits, IPC teardown and guest
unmount/poweroff. Exact post-stop Xwayland disconnect/software-glamor messages
are narrowly classified; assertions/other errors fail. All earlier failures
remain. This is headless protocol/lifecycle on a generic kernel, not H700/Mali,
presentation, input/audio, or M4 package acceptance. Latest harness: 86 passed
under `20261017T102904Z-harness-e36e9a640846`. Latest read-only device prerequisite
attempt `20261017T102310Z-device-platform-c20afa6fb53c` still refused SSH port 22;
no device files created. SD2 remains required for ordinary payloads/logs/data,
with scoped tmpfs only for IPC. M2–M6 remain incomplete. Reproduction and exact
source/binary checksums are in [the lab README](../../tools/handheld/README.md).
Final harness passed 86 again under `20261017T103108Z-harness-7e8df110806c`;
all eight repository guards passed under
`20261017T103054Z-repo-guards-8a2c9de23f36`. Source diff/Bash syntax checks passed;
all owned test/VM/namespace jobs are terminal, with no new device files.

The session's permission policy changed to allow execution approvals/automatic
review; container and SSH access subsequently succeeded. The original failed
SSH attempt remains under `work/handheld/20261017T051859Z-inventory-99d9f456ea18/`.
No firmware/settings/card changes were made.

- Fresh inventory: `work/handheld/20261017T052037Z-inventory-fedd5f7f13dc/`;
  48 hashed inputs, 14 ELF reports, exact identity matches the target profile.
  Westonpack SHA-256 is
  `0bccaeebc11296bb1fe4278c9677cb82965c5a04bcd63745fa09d78228bc1a93`.
- First synthetic harness: 19 passed, under
  `work/handheld/20261017T052054Z-harness-3dacf1c1afb6/`; later tree/image
  additions require the updated harness run.
- Cross image built from the pinned Rust base and Debian snapshot
  `20261016T000000Z`: local image ID
  `b3fa50d0f3b69800b4da87c7e677fac5a42f93f745caf42d7f244292f6395de3`.
  This is build-tool availability, not an ARM binary or ABI pass.
- Candidate disk image SHA-256:
  `e9cc2fabf6e51a401197af6c9fe5e8e69906dd4b5cd0d9b68bcd8c5d2e872540`;
  userspace extraction of partition 5 is under
  `work/handheld/20261017T052745Z-image-6adde8996350/`. Its official-download
  provenance was confirmed by the user as the official muOS 2601.0 release image.
  Runtime comparison under
  `work/handheld/20261017T052955Z-index-0b0b884324f6/` found only
  `/etc/os-release` different among collected rootfs inputs: the image retains
  a 2410 label despite matching 2601.0 version/build files. Keep this discrepancy
  explicit; do not mark M0 passed from labels or library agreement alone.
- First native baseline under
  `work/handheld/20261017T052110Z-baseline-224a06dbb116/` verified the fixture
  archive, then reported a registry assertion and hung on Eudora at tick 137.
  Debugger evidence is in `hang-diagnosis.json`: the smoke omitted the engine's
  gait records, producing infinite class-563 animation speed. Only this owned
  test process group was stopped. The smoke now loads the same gait records;
  the corrected baseline subsequently passed 1,146 tests in
  `work/handheld/20261017T053444Z-baseline-df38785f369c/`, including every level
  and Gemlik 3,000 ticks. Class 530's existing code-based ship port also needed
  an explicit assertion in the legacy class-number test. Product arithmetic is
  unchanged.
- The derived runtime under
  `work/handheld/20261017T053513Z-runtime-1d7ccc076883/` preserves the original
  tree and adapts only `/etc/os-release`, with exact bytes hash-verified from
  device inventory. All collected runtime inputs now match. The SDK index is
  under `work/handheld/20261017T053244Z-index-8d97452cbd13/`; its Debian build
  libraries remain separate from the muOS runtime.
- A53 ABI/child-exec and deliberate LSE rejection passed under
  `work/handheld/20261017T053855Z-cpu-probe-8ae54458949d/`. The full portable
  cross-build succeeded under
  `work/handheld/20261017T054305Z-cpu-fac6536eae69/`, with frozen ARM binaries
  and named-provider ELF/symbol closure audits. The initial PRoot 5.1 lane is
  incomplete/failing: six cache integration cases cannot inspect/enumerate paths
  correctly. Do not mark CPU acceptance from its other passing tests. The
  candidate PRoot 5.5 lab image uses upstream binary SHA-256
  `db185300a9daabbce86aca7632d8c7fdc4249f6f153171954013b70c5f491ec0`;
  its runner behavior is still to be validated.
- Resumed validation: 39 synthetic harness cases passed under
  `work/handheld/20261017T060436Z-harness-c911537d2308/`. M0's complete target gate
  passed under `work/handheld/20261017T060620Z-target-373033e549c3/`.
- The identical cache test ELF that failed with PRoot 5.1 passed all six cases
  with PRoot 5.5 under `work/handheld/20261017T060521Z-cpu-bef9fc29d060/`.
  The strengthened stat/readdir/statx probe passed; the LSE negative probe now
  records its actual SIGILL rather than relying on PRoot's changing diagnostics.
  The full corrected portable suite is running under
  `work/handheld/20261017T060645Z-cpu-c3b50929c714/`; inspect its final result.
- Fresh native NO_IDLE/audio-off hero reference:
  `work/handheld/20261017T060554Z-native-compare-dfd88774bf0d/`. Comparison with the
  completed first ARM replay matched all 2,800 digest lines exactly under
  `work/handheld/20261017T060612Z-compare-c4fd70c5a669/`.
- Full corrected CPU gate passed under
  `work/handheld/20261017T060645Z-cpu-c3b50929c714/`: 989 passed, six explicitly
  ignored surveys/cases across ten executables; no failures or fixture skips.
  All 19 levels ran 600 ticks and Gemlik ran 3,000. Its hero replay matched the
  fresh native reference under `work/handheld/20261017T062425Z-compare-eff8cd02c169/`.
  Expanded harness: 52 passed under
  `work/handheld/20261017T062255Z-harness-94ebfbc78fba/`.
- Runtime inputs fetched with matching hashes under
  `work/handheld/20261017T061421Z-fetch-runtime-adeec2ca0a1f/`; original partial
  transfer evidence is preserved. Userspace inspection found Westonwrap 0.2.7.1
  with global cleanup/fixed IPC paths; see the hardware workflow before execution.
- First actual graphics observation:
  `work/handheld/20261017T062328Z-device-gles-12f20f4a8f49/` and the matching
  manifested SD2 run under `/mnt/sdcard/rerac/lab/runs/`. ARM EGL 1.4 created
  an ES 3.2 pbuffer; driver `Mali-G31`, `v1.r20p0-01rel0.8ec337de4ddab3365a32cff58063a9da`.
  Reported SSBO counts: vertex 0, fragment/compute 35, bindings 70; texture size
  8192, array layers 256. The advertised-limit gate correctly failed before drawing.
  No presentation/input occurred; the owned directory is retained for cleanup.
  A read-only diagnostic will test behavior without changing advertised limits.
- Unchanged engine release cross-build passed under
  `work/handheld/20261017T062433Z-build-0f27ed158fd7/`. Source archive SHA-256:
  `269d55a770a399a978d7d9c8242c40fae99a3350ba050e43b565b058c573e55f`.
  Candidate SHA-256:
  `acc3e8af71f28e8cfcdaaac9fed1a0782dc70193ffebfbacc9059a73626b1e26`.
  All four target startup/ABI cases passed under
  `work/handheld/20261017T063500Z-abi-8d00eb6f5413/`; no GPU was initialized.
- The driver rejected eight read-only vertex SSBOs at link under
  `work/handheld/20261017T063413Z-device-gles-503e30775c47/`. Eight integer
  vertex textures with exact bit decoding/readback passed under
  `work/handheld/20261017T063849Z-device-gles-79030fcfdba0/`. These offscreen
  results do not establish game presentation. Their exact SD2 run directories
  under `/mnt/sdcard/rerac/lab/runs/` retain cleanup manifests and logs.
- Optional `vertex-data-textures` now uses an independent source asset and
  custom RGBA32Uint RenderAsset, preserving static/dynamic extraction policies;
  all nine materials and WGSL readers are converted. Native all-target compile
  passed; three packing/bounds/Naga GLES writer tests passed under
  `work/handheld/20261017T065153Z-vertex-data-native-1aef627b1526/` before final
  material integration. First native game run
  `20261017T072131Z-vertex-data-render-c964bfd77d42` failed a missing metal
  lighting field; its owned group was stopped and complete evidence retained.
  The next native run under
  `work/handheld/20261017T072655Z-vertex-data-render-0a46b4edd28c/` timed out;
  later diagnosis and successful captures are recorded below.
- Subsequent native validation passed actual-game zero-storage ES 3.2 captures
  under `20261017T073525Z-vertex-data-render-154aa8248be1` and
  `20261017T074210Z-vertex-data-render-b4d13bc14410`: 97 active pipelines ready,
  clean logs, visually inspected 640×480 frame 180. A narrowly checked disabled
  Bevy null sparse-compute placeholder no longer blocks capture forever; other
  pending/failed shaders still do. Shared shader import retention on both paths
  fixed the ordinary renderer regression found by the reference run.
- Initial strict matching-source/frame comparison **failed**, retained under
  `20261017T074431Z-render-compare-5640af53d674`: 1,369 pixels differ, max channel
  difference 39. No-wind diagnosis still differs (1,340/max 44), so wind alone
  is not the cause. Native diagnosis retaining supported storage limits is
  isolated data decoding from Bevy's mesh fallback. The canonical-order fix and
  exact native comparisons below supersede this native parity failure; they do
  not establish Mali acceptance.
- Updated native packing/bounds/Naga writer and capture-predicate tests passed
  (3 + 1) under `20261017T074442Z-vertex-data-native-2df47322fb7d`. Expanded
  handheld harness: 59 passed under `20261017T074004Z-harness-3f5aa9cba6dc`.
  Streamed immutable SD2 deployment has synthetic traversal/link/duplicate/
  size/hash/reuse coverage but no hardware execution yet. SSH now refuses port
  22 (read-only inspection attempts at 07:29 and 07:40 UTC); no device writes
  occurred in those attempts.
- Final native GPU word regression passed under
  `20261017T075946Z-vertex-data-gpu-3cce4d1b5562`: 8,192 exact words across rows,
  matrix/float/packed-light bits, length/bounds and a second update reusing its
  allocation, with zero requested storage. Gemlik's star-bearing native capture
  passed under `20261017T080101Z-vertex-data-render-7face67d93e1`, with 91 active
  pipelines, a clean log audit and visual review. Default workspace units passed
  1,037/four ignored; check-all and default/feature Clippy completed. Native
  keep-storage diagnosis still differs in 1,225 pixels/max 39, so neither sway
  nor the Bevy mesh path alone explains the failed exact scene comparison.
- Optional ARM renderer build passed under
  `20261017T080343Z-build-ce8f5469e51a`; 200,645,880-byte binary SHA-256
  `713ebe601f886684cd20539d0b236c21aeca2aea4cfccf5db8ba04cac94ebee0`.
  Matching shaders/licenses/symbols and full source/toolchain receipts are frozen.
  All four startup/ABI cases passed under `20261017T080617Z-abi-d8a85a2c23a0`.
  Latest harness: 59 passed under `20261017T080734Z-harness-8e1753a4b9d2`.
  SSH retry at 08:07 UTC also received connection refused before device writes;
  actual ARM rendering/presentation and later acceptance remain pending.
- Native replay now verifies frozen binary/assets against their original
  source/profile; changed shader assets cannot be relabelled as original inputs.
  Factorial alpha/storage controls narrowed the foliage discrepancy to ordering.
  `mask_order.rs` now orders depth-writing blended alpha-mask bins by their
  minimum scene entity after Bevy's sort, retaining instancing and pipeline
  blend/depth state without a dependency patch. Default is on; the old GPU
  resource order remains available as a diagnostic opt-out. Full Novalis strict
  comparison passed exactly under `20261017T085600Z-render-compare-590b2ae8f212`.
  Final default-order Gemlik pair (`20261017T085721Z-storage-render-8dc721fa0151`,
  `20261017T085908Z-vertex-data-render-6999d503777d`) also passed exactly under
  `20261017T090047Z-render-compare-78d4870d5215`: zero changed pixels, genuine
  ES 3.2, zero requested storage on the texture feature, clean logs and visual
  review. This orders bins, not every original PS2 packet or GPU indirect instance.
- The real wgpu/RenderAsset word test now reads a 128×64 integer target, keeping
  the source-row boundary, bit-exact float/matrix/light/bounds checks and
  same-allocation update. Native pass:
  `20261017T082215Z-vertex-data-gpu-8b04e08cdf55`. Its distinct ARM GPU probe built
  under `20261017T082321Z-build-probe-0780678aa0ba`, 98,230,648 bytes, SHA-256
  `f5821a03ca6a288c5205b3b488175c557aa0ec948af037e3b32f6e53c233deea`;
  exact A53 test discovery passed under `20261017T082849Z-probe-abi-c32914036761`.
  `device-vertex-data` has bounded owned execution, complete immutable-release
  checks, exact test/GPU/result gates and SD2-isolated caches. Its SSH preflight
  failed before archive/upload, so no new device files or GPU execution occurred.
  Latest read-only retry also refused port 22 under
  `20261017T085539Z-device-platform-26ed44b40225`. The user wake/SSH/IP question
  remains pending; sandbox auto-review is functioning.
- Updated harness passed 69 cases under
  `20261017T090048Z-harness-a28b42c807ee`, including SD2/release/probe integrity,
  original native replay receipts and canonical-order CLI defaults/opt-out.
  `cargo check-all` and default/feature all-target Clippy passed after the final
  ordering change; only established save chunks/view-query/trace warnings remain.
- Updated optional ARM release with canonical batch ordering passed under
  `20261017T090203Z-build-a188283932fa`, 201,408,632 bytes, SHA-256
  `50cf87babbef1136d837a7dd8b3e8132a5c4e95dfedae8a906215516d2232a82`.
  Matching assets/licenses/separate symbols, image/toolchain receipts and the
  complete 1,434-file source archive are preserved. Archive SHA-256:
  `ea1e1eeb85383daac3333076f8e4f3b18a4063cf53a064b309536b059b6c0d11`.
  All four A53 startup/ABI cases passed under `20261017T090349Z-abi-6b0274336fe2`.
  No ARM renderer/game presentation occurred. All owned Cargo/GPU jobs are
  terminal; overall M2–M6 work remains active.
- Added the dev-only `tools/handheld/surface` workspace crate: exact game winit
  0.30.13/wgpu 29.0.4 and root HAL/Naga patches, owned-display setup, actual ES
  3.2 validation, zero storage, supported sRGB/FIFO, 16 presents at each of
  640×480 → 320×240 → 640×480, changed padded uploads and 4,096 exact offscreen
  RGBA pixels per stage. CPU independently verifies the preserved bytes and
  exports reviewable PNGs. This is one surface probe with three resize stages,
  not all three planned graphics probes or physical scanout proof.
  Native GPU pass: `20261017T091535Z-surface-native-1a02eea14869`; actual software
  llvmpipe pass: `20261017T091230Z-surface-native-b4d3273bba15`, clean logs and
  visually reviewed readbacks. Initial no-dump native pass is also retained under
  `20261017T091015Z-surface-native-b95b73664d7c`.
- ARM surface probe built/audited under
  `20261017T091340Z-build-surface-162d0209f0dc`, 11,252,008 bytes, SHA-256
  `0befd6b296a93db0ab7a115fb7f2340f1f96afd3a1068826c2ff1341b25b2a8a`.
  Source archive (1,439 files) SHA-256
  `9a333b387afbe9c80c6dad287c318a8e8a4243f4b0fb1b44421cac330bdad701`;
  separate symbols/licenses and toolchain/image receipts retained. Its version/
  usage cases passed in the pinned A53 runtime under
  `20261017T091501Z-surface-abi-48ad4a9ef2f8`. It is a distinct probe kind;
  deployment only marks its exact root executable and performs no execution.
  Latest harness: 76 passed under `20261017T091645Z-harness-57af967d3299`;
  surface tool all-target Clippy passed with warnings denied, and check-all passed.
  SSH retry `20261017T090449Z-device-platform-4ba26dd016a7` refused before writes.
  Native EGL through the bridge, ARM windowed probes and Bevy/game presentation
  remain unverified. No new device files were created in this continuation.
- Final harness passed all 76 cases under
  `20261017T092418Z-harness-5214b0a961a5`, including append-only GPU exports.
  Workspace units passed 1,037/four ignored under
  `20261017T091940Z-repo-units-c2173c336fb3`. That command's guards failed two
  pre-existing HEAD debug-text references to local scratch paths; generic probe
  descriptions now replace them without changing gameplay. The new tool is
  protected by the product/tool dependency guard. All eight guards passed under
  `20261017T092341Z-repo-guards-5a1b47fedc3d`. Final workspace Clippy completed
  with only existing save chunks/view-query/trace warnings; final check-all also
  passed. All owned build/test/GPU jobs in this continuation are terminal.
