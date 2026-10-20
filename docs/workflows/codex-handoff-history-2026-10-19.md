# Historical handheld development handoff

Archived 2026-10-19. This is historical evidence, including superseded live-job
and paused/active snapshots. Read [the current handoff](codex-handoff.md) for
current state and actions. Do not append new status here.

## RG40XX H / muOS port

**Current status, 2026-10-19 06:29 UTC: goal ACTIVE; improve the process first.**
The user resumed the goal and explicitly requested implementing the discussed
workflow improvements before returning to FPS optimization. Start with verified
delta deployment, reuse of unchanged benchmark inputs, local cost screening and
timed/repeatable experiments. These now exist; see the
[iteration workflow](handheld-iteration.md). Harness062558 passes220 cases;
14 xtask feature-graph checks and clean Clippy pass. Warmed arithmetic5-case
check takes0.79s including orchestration. Native series061659-33883c9e6378
passes3 same-binary measurements333.164..337.037FPS/CV0.582%; all captures/full
logs reviewed, genuine Radeon GLES3.2/zero SSBO, not physical acceptance.
All native/Cargo jobs are terminal. No device benchmark is active.

Guarded recovery `20261019T061239Z-device-recover-09cb61d5782a` requested a
normal reboot after same-boot/firmware/framework/SD2/idle/no-queued-app guards.
Both actual launcher script hashes match official firmware. SSH now refuses
connections at192.0.2.11; independent new-boot/menu verification and exact
recovery-receipt retrieval are pending. A concise async question requests SSH
reenabling; do not reboot again or describe recovery as verified. Last SD2 free
was160,464,896B/vfat/rw before reboot; no files have been reclaimed this turn.

Real delta `20261019T062724Z-delta-verify-9a60c9f7e0b7` is terminal failed only
at SSH transport. Its frozen archive9,268,074B and recipe remain reusable via
--resume-from with the exact base.38reuse/1smallcopy/1patch reconstruct the
139,930,257B full candidate; no device upload or ARM decode was verified.
First device work after reconnection: device-status; delta-verify with preserved
archive; device-session cold/warm timing; reclaim only verified disposable
archives/runtime copies for space; then repeated exploratory physical controls.
Ordinary full-byte acceptance and all strict clock/present/lifecycle gates remain.
The [process review](../plan/development-process-review-2026-10-19.md) records
the measured audit, offline delta/stripping results and implemented workflow
changes plus limits. Previous paused/ACTIVE snapshots below are historical.

Latest completed same-binary comparison: 240p run 045946 averaged 30.120162 FPS
with actual game 57.908011 Hz and late present windows 29.9/30.0/30.2; 480p
run 050643 averaged 16.604196 FPS with actual game 33.030808 Hz. Sustained >30 FPS
is still unmet. The 480p run's independent native-menu postchecks failed after
initial readiness. Its original failure remains recorded; the final guarded
stock quit acknowledgment at 05:25:07 has **no verified recovery result**.
Preserve `work/handheld/20261019T050643Z-device-game-9cc03604c91e/` incident
evidence and its SD2 run. Do not claim the native menu is restored.

The subsequent exact `collision_query::line_tri` early rejection source change
passes 17 collision unit checks, 5 real Novalis world/moby checks, 5 hero checks
and clean rc-game Clippy. It has no frozen native/ARM/device validation yet.
A possible 192p experiment is only a proposal; it is not implemented.

**Latest steering, 2026-10-18 05:53 UTC: prioritize memory and >=30 FPS.**
Goal is now explicitly active: demonstrate **>30 FPS on the physical handheld**;
user emphasizes 60 FPS remains possible/the target and authorizes broader
renderer changes plus acceptable graphical tradeoffs. The earlier paused
controller state is superseded; no controls/package-first detour.
User explicitly authorized memory/performance work ahead of further M2 and
M4–M6 bring-up. Begin with profiling on the real handheld, then measured fixes;
defer controls/audio bring-up and packaging unless measurement requires them.
User also explicitly accepts graphical-fidelity reductions if the game remains
playable and visually acceptable: evaluate internal resolution/effects/detail,
retain comparison images and preserve correct game time/readable UI. Treat 650 MiB as provisional
and distinguish the self-imposed 600-MiB cgroup ceiling from physical capacity.
The goal controller is active. Older paused/status
paragraphs and controls-first ordering below are superseded by this instruction.

**2026-10-19 05:12 UTC current:** 480p diagnostic050643 ACTIVE75974/
observer70322/finalizer61371, client13079 attached05:10:40. Same arithmetic
binary/release/runtime/dataset; only internal height480 vs240. No nativeGPU/
newdeployment while active. Need all strict gates/full review.
Independent new CPU source change in collision_query::line_tri moves existing
signed-facing/crossing rejection before direction-dot/PS2div; same survivor
arithmetic/no approximation. NOT in active immutable480p candidate.17existing
collision unit regressions pass23311 (world/moby/edges/signed one/twosided).
Real Novalis world/moby integration ACTIVE (logaccess/line-rejection-world-
20261019.log); no FPS claim. CPU Rust compilation owns Cargo until terminal;
no compiled-input edits or competing compilation. No new renderer candidate
frozen yet; resolution result will inform further work. GoalACTIVE.

**2026-10-19 05:08 UTC historical:** Same-binary resolution DIAGNOSTIC
`20261019T050643Z-device-game-9cc03604c91e` ACTIVE75974/observer70322/finalizer61371.
Same immutable arithmetic candidate045056/releasec6bc82a1/runtime/data as045946;
only internal resolution480p versus240p changes.45s/AA+shadows+audioOFF/
threads1/stockclocks/Reduced0.5/coarseprops unchanged. Goal is still >30 physical;
this measures resolution sensitivity, not an isolated fragment benchmark
(check LOD/geometry/mip implications). No nativeGPU/new deployment while active.
No Rust compile active. All strict speed/clock/presents/lifecycle gates preserved.

Arithmetic240p045946 completed30.120162FPS/1356/45.019678s, fixed59.973774Hz/
2700, actual57.908011Hz/2607 PASS but last29.9/30.0/30.2 FAIL; max65.256018ms
retained. No useful FPS gain versus04303230.191283, no milestone. Full495-line
baseline-only log;640x480 scene reviewedSHA3a36a98611456dd1d301f6eb30ebedbe1c29f01877e120f0477f116ea2f478a7.
25samples HWM544.441406MiB/minavailable347.835938MiB/max74.015C. Allunforced
exits0/runtime/memory/loopcleanup pass. Exact05:05:55 inventory48files/56,289,000B,
277runs85releases,17metadata rehashed; post05:06:01 native9379. Delayed6002
passes05:06:07..11 stable9379/S/start3473327/sameboot/saver0/SD2rw/noowned.
All045946 handles terminal. Arithmetic retained as exact simplification; don't
claim measured speedup. Current profile cacheOFF/continuous+sparse+worldLOD ON.
GoalACTIVE; diagnostic result decides next optimization direction.

**2026-10-19 05:05 UTC historical:** Arithmetic physical045946 still ACTIVE9393/
observer73834/finalizer61659; client7744 attached05:03:46. No other physical/
nativeGPU/Rust compile workload. All strict gates remain required. GoalACTIVE.
Read-only pinned SDL/Crusty policy investigation retained underaccess/
muos-{presentation-policy-review,egl-interval-review-disassembly,mali-blitter-disassembly}-20261019.*:
Crusty forwards EGL interval directly while SDL has a separate cached interval
used by Mali display thread; however SDL_EGL_CreateContext initializes it0,
and no direct Crusty SDL_SetSwapInterval call found. No live cached-state probe
and no evidence for a30FPS limiter or adapter change. Runtime left unchanged.

**2026-10-19 05:00 UTC historical:** Physical exact-arithmetic benchmark
`20261019T045946Z-device-game-84be64778605` ACTIVE9393, observer73834/finalizer61659.
ThinARM045056 passes23468/ABI045808 passes1867/stage045834 passes27243/
USB39,962,861B passes9004/publication045920 passes2415; immutable release
c6bc82a1bc066b4331e2474a65f9489e8bba05238e7aee51ebdac36331b1b6e8.
Same45s/240p/AA+shadows+audioOFF/threads1/stockclocks/Reduced0.5/coarseprops;
framebuffer cacheFALSE, continuous/sparsepalette/worldLODcacheTRUE, diagnostics/
parallel/transfer skipOFF.5CPU independent-wide-arithmetic/5realNovalis hero/
cleanClippy/exact late1200/HUD/full-log/visualQA pass. Need all strict meanFPS/
actualgameclock/latepresents plus scene/log/memory/unforced lifecycle/exactSD2
inventory/delayedmenu gates. No nativeGPU/new deployment while physical active.
No Rust compile active. If strict45passes with headroom, repeat same immutable
candidate90s with all stalls included. GoalACTIVE; no new physical gain claim.

**2026-10-19 04:58 UTC historical:** ThinARM045056 passes23468. Executable
139,683,512B/SHA8437d9cd5e2f6a5a9f760b58b69eef8335b91ab64d47b7de9594d167fcdcdb54,
24,576B smaller than043032 control, not an FPS claim. ABI045808 ACTIVE1867.
5CPU wide-reference/5realNovalis hero/cleanClippy/nativeexact late1200/HUD
allpass and visually/full-log reviewed. No active Rust compile/physical/GPU
workload. SD2stage/USB/pub/45s physical next; stock clocks/240p/quality/threads1
and strict speed/actualclock/latepresents/full lifecycle gates unchanged.
Framebuffer cacheFALSE, continuousTRUE same as043032control; no other source
changes after ARMfreeze. GoalACTIVE.

**2026-10-19 04:53 UTC historical:** Exact PS2 normalization native QA complete:
late1200 `044826-vertex-data-render-c45b2fc4581e` passes73131 EXACTff4d472e,
reviewed640x480/full394-line baseline-only log. Same candidate HUD
`045125-vertex-data-render-0e572ee4b7ee` passes34828 EXACTf15520dc, reviewed/
full296-line baseline-only log.5independent-wide-oracle CPU/5realNovalis hero/
clean rc-formats Clippy pass. ThinARM `20261019T045056Z-build-f7f828111e78`
ACTIVE23468/source archive complete. Native Rust compile ended before ARM start;
no compiled-input edits/competing compilation. Framebuffer cache FALSE, continuous
updates TRUE (same as043032 control), sparsepalette/worldLODcache TRUE,
parallel/diagnostics/transfer skipOFF. No physical/nativeGPU workload active.
ABI/stage/USB/pub/same45s physical next; no CPU-speed gain claim. GoalACTIVE.

Sixth archive cleanup044848 passes82220;3 exact backed/published transport
archives119,929,425B removed, free228,327,424->348,192,768B; fourreceipts8785B
retrieved/hashverified39210. Cumulative71archives/3,295,787,696B across6cleanups.
Third runtime-copy cleanup `20261019T045004Z-runtime-copy-cleanup-0fd34e3c7ee2`
passes95434;2 exact clean independently-postchecked image copies043032/044150,
110,796,800B removed, free348,160,000->458,850,304B. Fourreceipts4919B retrieved/
hashverified67095, host/device manifests/results identical. Cumulative23runtime
copies/1,274,163,200B across3cleanups. All host images/backups, device logs/
captures/metadata/shared releases/data/saves retained. Both run inventories are
historical after intentional runtime-image cleanup; exact journals retained.

**2026-10-19 04:49 UTC historical:** Cache-only044150 completed29.922233FPS/
1347/45.016693s, fixed59.999964Hz/2701, actual57.423142Hz/2585; last29.7/29.8/30.5
FAIL, max72.006261ms retained. Cache really creates~1043..1071 FBOs/5s and
reuses~745..765 attachment sets; no useful gain. Profile framebuffer_cache
returned FALSE. Full493-line baseline-only log,640x480 scene reviewed SHA
68d8821bfa88a2465e1d72dbbd70f0eb98f0681de3c692828a0ee912f8b6dc5c.
24samples HWM554.957031MiB/minavailable337.468750MiB/max74.096C. Allunforced
exits0/runtime/memory/loopcleanup pass. Exact04:47:54 inventory48files/56,288,359B,
272runs84releases,17metadata rehashed; post04:47:59 menu28390. Delayed46158
passes04:48:30..34 stable28390/S/start3365076/sameboot/saver0/SD2rw/noowned.
Allphysical handles terminal. No active physical benchmark.
Arithmetic native late1200 `20261019T044826Z-vertex-data-render-c45b2fc4581e`
ACTIVE73131/source archive complete; native Rust compile owns Cargo.5CPUoracle/
5realNovalis hero/lints pass; native exact scene/HUD then ARM remain pending.
No compiled-input edits/competing Rust compile. continuous_updates remainsTRUE
so next arithmetic comparison is isolated against043032; no window gain claim.
Archive cleanup044848 planned3 exact backed stages119,929,425B, execution active;
all host evidence/releases/data/saves retained. GoalACTIVE.

**2026-10-19 04:48 UTC historical:** Exact PS2 normalization CPU QA passes:
27913 test-quick tfrag_light all5, including independent wide arithmetic oracle
(all256x256 exponent pairs/sign/mantissa edges +1Mrandom, now sqrt of BOTH
inputs). rc-formats all-target Clippy22871 passes clean. Real-data Novalis hero
module99411 passes (no skipped fixture), logs retained under
access/ps2-normalization-{tfrag-tests,clippy,hero}-20261019.log. No approximation,
physics or game-clock change; no measured gain claim. No Rust compile active.
Native exact-frame/HUD verification and new ARM build remain pending; don't
start nativeGPU until physical044150 completes.
Cache-only044150 ACTIVE83039/observer26758/finalizer16968, client26736 began
04:45:46 and is now in scene measurement. Same immutable engine as043032;
new arithmetic source is NOT in that candidate. Need all gates and delayedmenu.
GoalACTIVE.

**2026-10-19 04:44 UTC historical:** Cache-only physical044150 remains ACTIVE
83039/observer26758/finalizer16968; no nativeGPU/new deployment. Independent
CPU-only exact arithmetic optimization now implemented in tfrag_light::ps2:
normalized mul/div significands need only bit24 shift, sqrt output already
24bits/exponents64..191. Removes generic CLZ/normalization, keeps integer
product/quotient/root and PS2 signs/flush/saturation. Existing wide-reference
oracle (every exponent pair/sign/mantissa edges +1Mrandom) extended to both
sqrt inputs. No approximation/physics/timing change. `cargo xtask test-quick
rc-formats --filter tfrag_light::tests:: --nocapture` ACTIVE27913 inside rerac-dev;
runner's fallback compiles workspace/default storage, so do not start competing
Rust compilation or edit compiled inputs. No CPU test/performance pass yet.
This source change is NOT in physical044150's immutable candidate.

**2026-10-19 04:43 UTC historical:** Physical cache recheck
`20261019T044150Z-device-game-bf9e47956aca` ACTIVE83039/observer26758/finalizer16968.
Only framebuffer_cache TRUE differs from043032control; same engine cb052cb2 and
all quality/clock/protocol inputs. Native043913 EXACTff4d472e reviewed/full394line
baseline-only log, HUD044026 EXACTf15520dc reviewed/full296line baseline-only log;
GPU043858 all3 pass actualES. ARM043945/ABI044009/stage044028/USB39,979,357B/
pub044111 pass; release3a3b36f374498a4063e19f6e98d9466c0ca375962bddfc18c949d4cb018ac408.
Need actual cache reuse/newcounts, speed/clock/latepresents and complete scene/
log/memory/unforced lifecycle/inventory/delayedmenu gates. No nativeGPU/new
SD2deployment during physical benchmark. No Rust compile active. GoalACTIVE.

**2026-10-19 04:41 UTC historical:** Re-evaluating existing exact per-submit
immutable framebuffer cache with current optimized renderer. Only profile
framebuffer_cache switched TRUE; ARM043945 passes17690, identical executable
cb052cb2/139,708,088B to window-policy control042313; only asset bytes differ.
ABI044009 passes34054/stage044028 passes61919, USB transfer active. Native
late1200 `043913-vertex-data-render-454b79ec5a7d` passes52762, EXACTff4d472e
reviewed640x480,394-line baseline-only log; actual cache flag1 confirmed.
RealES GPU043858 passes19631 all3 including1x/4x multibuffer load/store/resolve,
sparse palette/retained HUD. HUD044026 ACTIVE57287/source archive complete.
No engine/source/physics/quality/protocol changes. Historical older cache had
small speedgain/higher peak; current benefit and memory must be measured again.
No physical benchmark or Rust compile active. GoalACTIVE; strict >30 unmet.

**2026-10-19 04:39 UTC historical:** Physical043032 completed30.191283FPS/
1359frames/45.012992s, fixed60.004898Hz/2701 but actual56.983548Hz/2565 FAIL;
last presents30.1/30.0/30.0 FAIL; max72.469122ms retained. Actual focus startsTRUE
and becomesFALSE: forced Continuous remains active, whereas default would be
ReactiveLowPower60Hz. No useful FPS gain: window policy does not explain plateau.
Full498-line log baselinefour only, actualMaliG31 ES3.2, scene640x480 reviewedSHA
d15b5a8069da743b1bd21c0e3351d5ed66af655ce5f92eca88fee3b923dc2964.
24samples HWM546.433594MiB/minavailable347.449219MiB/max73.448C. All unforced
exits0/runtime/memory/loopcleanup pass. Exact04:36:10 inventory46files/56,288,175B,
269runs83releases/metadatahashverified; post04:36:15 menu19511. Independent
49372 passes04:36:33..37 stable19511/S/start3294722/sameboot/saver0/SD2rw/noowned.
All handles terminal; no active physical/GPU/Rust compilation. GoalACTIVE.
Current profile Continuous TRUE remains experimental; no gain claim. Next
investigate measured framebuffer mutation/driver cost, not more focus changes.

**2026-10-19 04:32 UTC historical:** Physical window-policy benchmark
`20261019T043032Z-device-game-8b2546c64a36` ACTIVE98881, observer80242/finalizer40707.
ThinARM042313 passes81439; ABI042926 passes9687, stage042939 passes78855,
USB39,979,368B passes66925, publication043005 passes97353. Immutable release
c011170902f190cd5561499e9af89ab51eb84d9cbb8a7db39ab30d285a72bf22.
Same45s/240p/AA+shadows+audioOFF/threads1/stockclocks/Reduced0.5/coarseprops;
continuous_updates/sparsepalette/worldLODcache TRUE, diagnostics/parallel/transfer
skipOFF. Need actual focus/effective/default-policy lines plus strict FPS/actual
clock/latepresents and full scene/log/memory/lifecycle/inventory/delayedmenu review.
No nativeGPU/new deployment while physical benchmark active. GoalACTIVE.

**2026-10-19 04:29 UTC historical:** Window-policy experiment passes20CPU,
bothClippy baselinewarnings only and209harness. Native default042127 and
same-binary continuous042358 have EXACT late1200 SHA ff4d472e; full393/394-line
logs baselinefour only, both scenes visually reviewed. Continuous HUD042541
passes EXACT f15520dc reference,296-line baseline-only log/visually reviewed.
ThinARM `20261019T042313Z-build-76e50bbe29d8` ACTIVE81439; source archive complete.
Working continuous_updates TRUE/schema18/25keys experimental, sparsepalette/
worldLODcache TRUE, diagnostics/parallel/transfer skipOFF. No compiled-input edits
while ARM build active. ABI/stage/USB/publication/same45s physical next.
New sparse logging records actual primary-window focus/effective/default policy.
No measured policy benefit yet; do not assert a30FPS limiter found. Pinned Bevy
Winit0.19.1 default is Continuous focused/ReactiveLowPower60Hz unfocused; older
physical runs did not log focus. Actual X11 backend uses DISPLAY:0; Immediate/
interval0 already confirmed. Weston shell renderer is no-op per actual log.
Continuous policy is independent of vsync; all game-clock/FPS/present gates
unchanged. No physical/nativeGPU workload active; ARM Rust compile active.

040900 completed30.163331FPS/1358/45.021553s, fixed59.993488Hz/2701 but actual
56.284153Hz/2534 FAIL. Lastwindows30.0/30.0/29.9 also fail strict >30;
max64.091504ms retained. Both caches truly report60reused/0evaluated in late
reports; CPU work removed but no useful FPS gain. Scene reviewed640x480 SHA
061eb971de19d90645468737a0125b82174e8013afa3ea9cc2ffbf1665a09ffb;
full497-line log baselinefourwarnings only/unforced exits0/runtime/memory/loop
cleanup.24samples HWM564.316406MiB/minavailable345.992188MiB/max72.071C.
Exact04:14:56 inventory48files/56,288,485B,265runs82releases, metadata hashverified;
post04:15:01 native3876. Delayed65372 passes04:16:52..56 stable3876/S/start3167274/
sameboot/saver0/SD2rw/noowned. Allrunhandles terminal. GoalACTIVE.

Second runtime-copy cleanup `20261019T042058Z-runtime-copy-cleanup-db5dafc322b1`
passes91388:9exact finished/independently postchecked image copies498,585,600B
removed, free210,206,720->708,771,840B. Shared official host image SHA0bccaeeb,
all remote image/manifest/controller/memory/loop hashes and idle/SD2 guards
passed before any deletion. Four receipts/18,324B retrieved/hashverified38756;
host/device manifest and result match.
All logs/captures/metadata/releases/data/saves and host copies retained. Exact
paths/journal in that run. Latest040900,034435,031542 runtime copies intentionally
removed; their inventories are historical. Cumulative21runtime images/
1,163,366,400B (separate from68transport archives/3,175,858,271B).

**2026-10-19 04:10 UTC historical:** Physical world-LOD benchmark
`20261019T040900Z-device-game-63aecbadc382` ACTIVE61361, observer85307,
finalizer55968. ThinARM040054 passes19884, executable139,687,568B/SHA
23591e390e802ca733283f08d1e6b77063dd28980e2790e66392bfdd511af6f1.
ABI040717 passes82935, stage040750 passes18555, USB39,970,700B passes72906,
publication040821 passes61206; release
84bafce0f67b56e6df93a2697ccf15b005e4188d5fa9c048539e40240aaa6a5d.
Same45s/240p/AA+shadows+audioOFF/threads1/stockclocks/Reduced0.5/coarseprops;
worldLODcache and sparsepalette TRUE, diagnostics/parallel/transfer-reset skipOFF.
19CPU/bothlints/209harness/nativefresh+cached pixel identity/HUD identity pass.
Need actual tie+terrain cache hits plus all strict FPS/gameclock/latepresent,
scene/full-log/memory/unforced lifecycle/exactSD2inventory/delayedmenu checks.
No nativeGPU/new deployment while active; no Rust compilation active. If strict
45s passes with headroom, repeat same immutable candidate90s including all stalls.
GoalACTIVE; preceding30.197196 mean/30.0 late windows still failed strict >30.

**2026-10-19 04:04 UTC historical:** Native world LOD QA complete. Fresh035855
and same-binary cached040139 pass, EXACT640x480 SHAff4d472e9ce420f3c939c25e2c9bbd1e296127e16abb369a347321a4d49b3530;
both visually reviewed, full391/393-line logs baselinefourwarnings only. Enabled
replay really exercised tie AND terrain cache markers; fresh control rejects
both. HUD040255 passes83396, EXACTf15520d, full293-line log baseline only/
visually reviewed.19CPU035639/bothClippy71758/209harness035900 pass.
ThinARM `20261019T040054Z-build-0103b63c50bb` ACTIVE19884, source archive complete;
working cache_world_lods and sparse_palette_uploads TRUE experimental, all
diagnostics/parallel poses/transfer-reset skipFALSE/schema17/24keys. No compiled
source/assets edits during compilation. ABI/stage/USB/pub/45s physical next.
No active physical/nativeGPU workload. No hardware gain claim yet. GoalACTIVE.

Exact archive cleanup `20261019T040405Z-archive-cleanup-77197342a86b` planned
3 published/host-backed transport archives030139/031427/034316,119,898,574B,
passes46550: free330,629,120->450,428,928B. Four receipts/8785B retrieved and
hashverified87066, host/device manifest and result match. All host copies,
stage metadata, immutable releases/data/saves retained. Across five archive
cleanups68exact archives/3,175,858,271B removed (plus12runtime-image copies
under separate verified031318 journal). Provides space for candidate and a90s
confirmation if strict45s acceptance passes.

**2026-10-19 04:00 UTC historical:** CPU world LOD cache implemented,
experimental flagFALSE/schema17/24keys. Exact raw-bit keys include source
buffer ID, eye/view rows/projection/detail, fog inputs (ties), complete mask
and short-far cap; constructor/rebind/geometry-minimum/entity-batch mutations
invalidate. Cached paths preserve output buffers, visibility/revisions,
point-light tail updates, cull statistics and deferred sparse histograms.
No physics/fidelity/animation-rate change.19CPU035639 pass24133, including
fresh-vs-cached96-frame tie/terrain fixtures with camera/projection/detail/fog/
minimumLOD/light-tail/buffer changes, real cache hits and every key field.
BothClippy71758 pass baselinewarnings only; harness035900 passes209.
Native fresh `20261019T035855Z-vertex-data-render-c76db943d83d` ACTIVE38047,
source archive complete. Late-frame1200 fresh vs cached same binary next;
then enabled ThinARM/ABI/deployment/physical. No other active Rust/GPU/device
workload. Working sparse palette remains TRUE, diagnostics/parallel OFF.
GoalACTIVE:30.197196 mean, later30.0 windows still fail strict >30 headroom.

Sparse034435 complete30.197196FPS/1359/45.004178s, actual57.661313gameHz/2595,
fixed59.994430Hz/2700, max69.701604ms; last six successful-presentwindows30.0.
Strict >30 sustained gate FAIL; retain mean/clock/stalls unchanged.
Actual partial writes ran4..5rows/frame; final5 reportgroups upload78.659939%
fewer bytes than full palette writes. Main copy/extraction and render transfer
work reduced, but sustained headroom absent; keep measured transfer improvement.
Reviewed640x480 SHA5a61ea4147cadcb3747bdb851478b21f5b5bdc079c3706051c7d8eb7db067a0c;
full448-line log baselinefourwarnings only, all unforced exits0/runtime/memory/
loopcleanup.24samples HWM563.300781MiB/minavailable333.488281MiB/max73.124C.
Exact03:50:16 inventory48files/56,285,573B,261runs81releases, metadata hashverified;
post03:50:21 native18234. Delayed56192 passes03:51:30..34 stable18234/S/
start3019374/sameboot/saver0/SD2rw/noowned. All handles terminal. review-summary
records byte reduction and all acceptance limits; no memory-saving claim from
this single sampled peak.

**2026-10-19 03:45 UTC historical:** Physical sparse-palette benchmark
`20261019T034435Z-device-game-ca193c69dd08` ACTIVE21789, observer85143,
finalizer21317. ThinARM033703/ABI034304/stage034316/USB39,968,607B/publication
034400 all pass. Release75cae8adbcbc4e132200e49692356365bc9d535f489397462ea2b11cb7a27b38.
Same45s/240p/AA+shadows+audioOFF/threads1/stockclocks/Reduced0.5/coarseprops;
sparse_palette_uploads TRUE, diagnostics/parallel poses/transfer-reset skipOFF.
CPU16/GPU3x2/bothlints/209harness/nativefull+sparse exact/HUD exact pass.
Need actual partial row/byte counters, all unchanged FPS/actualclock/latepresent
checks, fullscene/log/memory/unforced lifecycle/exactSD2inventory/delayedmenu.
No new deployment/nativeGPU while active; no Rust compilation active. No speed
gain claimed before measurement. GoalACTIVE; earlier30.062187 mean fails sustained.

**2026-10-19 03:44 UTC historical:** Sparse-palette ThinARM033703 passes22797,
139,684,240B/SHA89ca1bc835f179d9e09829d0606cb9436418891cc661fb941b481eab4dd40db7.
ABI034304 passes85294; stage034316 passes90228, USB39,968,607B active36747.
Release75cae8adbcbc4e132200e49692356365bc9d535f489397462ea2b11cb7a27b38.
Native full/sparse late-frame1200 exact and HUD reference exact, CPU16/GPU3x2/
bothlints/209harness all pass. Publication/45s physical next. Working sparse
flagTRUE experimental, diagnostics/parallel OFF. No active Rust/GPU/device
benchmark; preserve all unchanged acceptance checks. GoalACTIVE.

**2026-10-19 03:40 UTC historical:** Sparse-palette candidate native QA passes.
FinalCPU033319 passes16, finalfeatureClippy3839 and storageClippy11515 pass
baseline warnings only; GPU033105 ON/033417 production-reset OFF pass3 each,
all exact words/1x+4x/partial restore/unchanged/same-extent shrink+grow/full resize.
Harness033418 passes209. Native full033435 and same-binary sparse033814 pass:
EXACT640x480 SHAff4d472e9ce420f3c939c25e2c9bbd1e296127e16abb369a347321a4d49b3530,
both visually reviewed; complete390/391-line logs baselinefourwarnings only,
actualpartial marker present only in enabled replay. Full control also exactly
matches earlier accepted1200 reference. HUD034007 passes68593, EXACTf15520d,
complete292-line log baseline only and640x480 visually reviewed. No shader/
fidelity/physics changes.
Initial sparse replay033700 failed source archive guard before rendering:
I changed profile during its freeze. Failure retained;033814 repeats with
stable inputs and completes. **Every invocation, including a frozen-binary
replay, freezes source first: no tracked edits until source-archive.json exists.**

ThinARM `20261019T033703Z-build-4571b3d53ef4` ACTIVE22797; source archive complete,
working sparse_palette_uploads TRUE for experiment, diagnostics/parallel poses
FALSE/schema16/23keys. No compiled-source/assets edits during compilation.
Next ABI/stage/USB/pub and unchanged45s physical test. Need actual row/byte
counters and all strict FPS/actualclock/latepresent gates, full scene/log/memory/
lifecycle/exactSD2inventory/delayedmenu review. No physical workload active.
GoalACTIVE; best uninstrumented30.062187 still fails sustained >30.

**2026-10-19 03:34 UTC historical:** Exact sparse palette uploads implemented,
experimental flag stillFALSE. Schema16/23keys adds sparse_palette_uploads ->
RC_SPARSE_PALETTE_UPLOADS. Only selected main animation palette opts in; source
bytes become immutable shared snapshots, extraction clones Arc without a full
copy, and GPU updates compare against last prepared snapshot. Up to8 row spans
per update; initialization/resize/odd lengths/dense/>1MiB updates use full path.
Unchanged data uploads nothing. No shader/fidelity/physics/game-clock changes.
Raw snapshots share source allocation and recycle via existing bounded pool;
no extra GPU texture. Actual partial-row/byte counters added to sparse reports.

CPU033000 passes16, including exact full-pack reconstruction/bit patterns/row
boundaries/resize/dense/oversize/frozen extraction and real asset_write API.
Initial032626 compile failed profile array count22->23 (fixed);032705 byte test
PASSED but harness filter duplicated test-name prefix (fixed). Preserve failures.
RealES GPU033105 passes3 with original cases retained plus partial row restore,
unchanged, same-extent shrink/grow and full resize; all bytes exact at1x and4x,
actualpartial writes asserted/full log clean. Bothclippy11515 pass, new feature
warnings fixed (arraychunks/needlessborrow), finalCPU recheck active. Native
QA-only --palette-updates full|sparse requires actual branch marker. Next final
lint/native late-frame1200 full-vs-sparse exact controls, then enabled ARM/device.
No device/GPU benchmark currently active. Working diagnostics/parallel poses OFF.
GoalACTIVE, sustained >30 still unmet.

Coarse DIAGNOSTIC031542 completed28.186423 meanFPS/1269/45.021676s, actual
54.418232Hz/2450, fixed56.817076Hz/2558; max2291.137040ms stall retained, later
29.5/29.8/29.7 presents. Not uninstrumented acceptance. Last5 phase reports:
main28.5372wallms, render27.2388wallms; extraction additional. game.tick about
13.8ms, palette upload about1.6ms, render resources3.034ms, driver10.681ms.
Both main/render near one full core in prior observer; sparse palette targets
copying/extraction and GPU transfers instead of another small math tweak.
Reviewed640x480 SHA1daab32d595fcc55484dee70309040a94e1acf509bdaba1e0d0b4ffffb3e1570;
full716-line log baselinefourwarnings only, all unforced lifecycle0/runtime/
memory/loop cleanup.24samples HWM546.460938MiB/minavailable337.996094MiB/
max73.610C. Exact03:21:30 inventory48files/56,363,930B,258runs80releases,
metadata hashverified; post03:21:35 native29653. Delayed33533 passes03:21:49..53
stable29653/S/start2846669/sameboot/saver0/SD2rw/noowned. Allhandles terminal.
Phase-analysis/review-summary preserved with run, all stalls retained.

**2026-10-19 03:19 UTC historical:** Coarse-timing DIAGNOSTIC physical
`20261019T031542Z-device-game-4f11223e44bc` ACTIVE34976, observer49663,
finalizer3387. Same exact executable480cbbe0d as025506, frozen profile only
cpu_diagnosticsTRUE; whole-system/detailedGL/parallel poses FALSE. Working
all three flags FALSE. Build031249/ABI031335/stage031427/USB39,964,984B/
publication031512 pass; release
d70973dc044087fe087c482d2a9da39336bba7c19fb7b43be2bf97c3922aa3c2.
Same45s/240p/AA+shadows+audioOFF/threads1/stockclocks/Reduced0.5/coarseprops.
Need coarse main/render/graph timings plus full scene/log/memory/lifecycle/
SD2metadata/delayedmenu review. No nativeGPU/new deployment while active,
no Rust compilation active. Diagnostic timings are not uninstrumented acceptance.
Prior030257 thread samples (last25.1s) main87.58% of onecore/render90.25%,
compute11.31%, driver cmar9.36%; both sides are busy, so don't infer main-only
bottleneck from heavy640-system profiling. GoalACTIVE, late presents still<30.

Runtime-copy cleanup031318 passes87246,12exact images/664,780,800B removed;
free146,341,888->811,139,072B. Four receipts/24,070B retrieved/hashverified64929,
host/device manifest and result match. Exact host official runtime image backed
all copies; all logs/captures/metadata/releases/data/saves retained. Workflow
storage policy records paths/journals. Historical run inventories include those
intentionally removed runtime copies; do not assume old runtime.squashfs exists.

**2026-10-19 03:14 UTC historical:** Parallel030257 completed30.062187FPS/
1353frames/45.006705s, actual57.924702gameHz/2607, fixed59.991061Hz/2700;
late29.9/29.8/29.9 successful presents FAIL, max75.400624ms. Worker path really
ran929batches/5616jobs/3192workerjobs; cumulative pose eval0.717ms versus prior
serial0.815ms, no useful sustained-FPS headroom. Experimental parallel flag
returned FALSE. Reviewed640x480 SHA
e9dd94aa58b2fe02399e18ab10ca7c4d446a3a99528316e6a8b4d513e08e66fc;
full419lines baseline only, unforced lifecycle all0/runtime/memory/loopclean.
24samples HWM546.039063MiB/minavailable345.839844MiB/max73.367C. Exact03:08:54
48files/56,282,386B,254runs79releases, metadata hashverified; post03:08:59 native
20188. Delayed68413 passes03:09:30..34 stable20188/S/start2771143/sameboot/
saver0/SD2rw/noowned. All physical/observer/finalizer handles terminal.

Heavy whole-system profiling can distort main/render balance. Next DIAGNOSTIC
candidate `20261019T031249Z-build-2bc58bbf8421` passes18981; executable EXACT
025506/480cbbe0d/139,673,720B, only cpu_diagnostics TRUE in frozen assets,
whole_system/detailedGL FALSE, serial poses. Working cpu_diagnostics restored
FALSE after freeze. ABI031335 passes68892. Stage/USB/pub/45s device next after
storage cleanup. No Rust/GPU/device benchmark active. Need coarse main/render
stage timings without full640-system wrappers before another optimization.

Runtime-copy cleanup `20261019T031318Z-runtime-copy-cleanup-ec8f638e8223`
ACTIVE87246: exact12 finished independently postchecked runs' runtime.squashfs
copies,664,780,800B, each matched preserved host official runtime image
061421/inputs/weston_pkg_0.2.squashfs (55,398,400B/SHA0bccaeebc11296bb1fe4278c9677cb82965c5a04bcd63745fa09d78228bc1a93).
All manifest/controller/memory/loop metadata hashes and unforced-success receipts
are checked again remotely before ANY deletion; same realSD2/nativeidle/noowned
process/loop guards. Keep all run logs/captures/metadata, shared releases/data/saves.
Need execution completion and four receipt retrieval/hashverification. Helper
access/reclaim-runtime-copies-20261019.py records exact planned paths; latest
030257 intentionally excluded. GoalACTIVE, sustained >30 still unmet.

**2026-10-19 03:03 UTC historical:** Physical parallel-pose benchmark
`20261019T030257Z-device-game-454d34adc080` ACTIVE17418, observer13156,
finalizer5174. ThinARM025506/ABI030126/stage030139/USB39,964,983B/publication
030209 all pass. Release
fcb9be872789453522098b53c7ea51a482e2b9f8d2490d9fdcfdd48bbadc82cf.
Same45s/240p/AA+shadows+audioOFF/threads1/stockclocks/Reduced0.5/coarseprops;
parallel_poses TRUE, diagnostics/transfer-reset skipOFF. Need actual worker-job
counts plus all strict FPS/actualclock/latepresent gates, scene/full-log/memory/
unforced lifecycle/exact SD2 inventory/delayed stable-menu checks. No nativeGPU
or new deployment while active, no Rust compilation active. No gain claim yet.
GoalACTIVE: previous30.041960 mean still fails sustained >30.

**2026-10-19 03:02 UTC historical:** Parallel-pose ThinARM025506 passes92164;
139,673,720B executable SHA
480cbbe0df00301bcd787f7761f7f2916ebfc4fef9fb081c07a31eaa3fb896fd.
ABI030126 passes9541. Stage030139 active10971, USB/publication/physical next.
Native serial/parallel late-frame1200 exact and209harness pass as recorded below.
Working parallel_poses TRUE experimental; other diagnostics OFF. No active Rust
compilation or GPU workload. Keep strict >30/gameclock/latepresent acceptance,
all stalls, exact SD2 inventories and delayed stable-menu checks. GoalACTIVE.

**2026-10-19 02:56 UTC historical:** Scoped parallel pose candidate now enabled
for physical measurement; no performance acceptance yet. Final CPU024523 passes15,
both Clippy54527 pass. Native late-frame1200 serial024919 and same-frozen-binary
parallel025407 pass: EXACT640x480 SHA
ff4d472e9ce420f3c939c25e2c9bbd1e296127e16abb369a347321a4d49b3530,
both visually reviewed; complete390/391-line logs baseline four warnings only.
Parallel path actually executed369batches/2274jobs/1464workerjobs by tick1200;
serial path reported zero. New dispatch keyword arguments initially broke nine
old positional mock assertions in harness024920; failure preserved, assertions
updated to named stable_mask/trace_mask, harness025420 now passes209.
ThinARM `20261019T025506Z-build-9e0c2f9a0aa2` active92164, source archive complete;
no code/assets edits during compilation. ABI/staging/USB/publication/physical
45s next. Parallel flag TRUE only as an experimental candidate, other diagnostic
flags OFF. GoalACTIVE, best30.041960 mean still fails sustained >30.
Fourth exact archive cleanup `20261019T025520Z-archive-cleanup-6f39a30e4af1`
passes88018: one39,942,025B host-backed/published022344 transport archive only;
free346,750,976->386,564,096B. Four cleanup receipts/3753B retrieved/hashverified
by1554, host/device request and result match. All releases/data/saves and host
evidence retained. Cumulative65archives/3,055,959,697B intentionally removed;
v2 planning reads verified journals. Exact paths and receipts remain in run.

**2026-10-19 02:48 UTC historical:** Scoped parallel pose evaluation implemented,
experimental profile flag still FALSE. Schema15/22keys adds parallel_poses ->
RC_PARALLEL_POSES. Four or more independent uncached poses are split between
calling thread and existing compute pool, balanced by joints; scope does not
steal unrelated global work onto the caller. All jobs join before ordered
palette writes; serial path retained. No new runtime threads, animation-rate,
physics or fidelity changes. Sparse reports count real worker jobs.
CPU024227 and final024523 pass15, including192 live snapshot/modifier/
visibility/rigid/overlap frames compared byte-for-byte with serial and real
worker execution asserted. Both Clippy54527 pass baseline warnings only.
Native QA-only --pose-executor serial|parallel added; parallel requires actual
batch marker, serial rejects it. Next late frame1200 same-binary native controls
(frame180 is too early for active actors), then enabled-profile ARM/device.
No physical run/build active at this snapshot; no native parallel quality or
physical performance acceptance yet. GoalACTIVE, sustained >30 still unmet.

Pose-cache022637 completed30.024890FPS/1352/45.029308s,
actual57.695757gameHz/2598, fixed60.005364Hz/2702; later29.9/30.0/29.8 presents,
max64.669562ms. No meaningful gain versus30.041960 repeat. Counters6544hits/
5664misses/43private/4evictions: larger cache still misses often. Reviewed640x480
SHA29a418ef4581e8656b9ad674fc6a35cde07571fa211c984d72def1c024456400;
full419-line log baseline only/unforced cleanup pass.24samples HWM562.320313MiB/
minavailable345.937500MiB/max73.691C. Exact48files/56,282,224B,250runs/78releases,
metadata retrieved/hashverified. Delayed63681 passes02:32:36..40 stable26000/S/
start2551417/sameboot/saver0/SD2rw/noowned. All run handles terminal.
Presentation checked: actual Immediate/interval0, mean swaps0.18..0.23ms.
No presentation/runtime shim change made; focus remains measured main CPU work.

**02:27 UTC historical:** Exact pose physical
`20261019T022637Z-device-game-fb9fa3e19ba4` ACTIVE83646, observer31366/
finalizer7210. ThinARM021742 passed74776, ABI022330 passed76347,
stage022344 passed18995, USB39,942,025B passed30984, publication022610 passed80092.
Releaseaf32b7501a2728069b627d4ab337e084569cebd4e3a7e99dd8744b64275d7f25;
executable139,618,208B/SHA3ccf2280eda255b89bd956ef89f02926c03d420327c25751e17925f47ed4e946.
Same45s/240p/AA+shadows+audioOFF/threads1/stockclocks/Reduced0.5/coarseprops;
diagnostics OFF, transfer-reset skipOFF. No nativeGPU/new deployment while
active; no active compilation. Need actual pose-cache hit/miss/private/eviction
counts, all FPS/actualclock/latepresent gates, fullscene/log/memory/lifecycle/
exactSD2inventory/delayedmenu. GoalACTIVE: previous30.041960 mean still failed
sustained >30. Do not claim this new candidate faster before measurement.

**02:20 UTC candidate validation:** Exact pose candidate ThinARM
`20261019T021742Z-build-fd3d94bf809b` ACTIVE74776; source archive complete.
CPU021218 passed14, bothClippy13832 pass existing warnings only; harness021522
passed209. Native Veldin021521 passed61655, EXACT50d4da7, full282-line log
baseline only/640x480 reviewed. Same frozen native's HUD/Novalis021803 passed
20058, EXACTf15520d, full292-line log baseline only/reviewed. No code/assets
edits during compilation. Next ARM/ABI/stage/USB/publication, same45s physical
protocol with threads1 and diagnosticsOFF. Inspect actual pose-cache hits,
misses/private work/evictions and memory alongside unchanged FPS/clock/present
gates. No physical run active. GoalACTIVE:30.041960 mean, sustained gate unmet.

Third archive cleanup `20261019T021801Z-archive-cleanup-29301f5a29cd` passed44331:
only5 exact published/host-backed payload.tar.gz files/199,698,446B removed after
all host/deviceSHA/size/manifest/release checks and native-menu/SD2/idle guards.
Free387,284,992->586,874,880B. All host copies, stage metadata, immutable
releases, gamedata/userdata/saves retained. Four receipts fetched/hashverified
by75330 (request/result match host). Across three cleanups64archives/
3,016,017,672B intentionally removed. Exactpaths/journals remain with cleanup
runs; future v2 planning reads all verified journals and skips removed paths.

**02:14 UTC profiling and implementation:** Fresh profiling identifies main CPU work as
the priority: late main-stage totals about32..33ms plus extraction, versus
render-stage totals about27ms (instrumentation overhead present). Whole-system
body means: gameplay.tick13.576ms/mainframe, moby_anim.upload_palette1.652ms;
world index compact now0.199ms. Command-buffer reset only about0.07ms/frame:
do not spend another backend iteration there without new evidence.

Next exact pose optimization implemented: direct Rows->final Arc byte copy on
little-endian, old explicit serialization on big-endian; bounded immutable-pose
cache4MiB payload/4096entries (previous1MiB/512); hit/miss/private/eviction
counters added to existing sparse reports. No animation quantization, physics
or fidelity change. CPU `021218-prop-lod-native-bd4a78f9dc55` passed76346/all14,
including all float bits (NaN payloads/subnormals/signedzero), live modifiers/
snapshots, and4104 cache-pressure frames with actual eviction asserted.
Clippy both configurations running sequentially13832; native/ARM/device pending.
No active physical run. Working diagnostic flags remain OFF/schema14/21keys.
GoalACTIVE: uninstrumented mean30.041960, later presents29.8/29.8/29.7 still fail.

Completed DIAGNOSTIC015758:25.027495FPS, actual49.544225Hz, fixed56.983632Hz;
max2170.887664ms stall retained. Never use it as uninstrumented acceptance.
Reviewed640x480 scene SHA4e35b134a0523a0d6fbac5fd8035f058c963167fdde296e2f28d9494e16b0515;
full642-line/3,065,746B log audited baselinefourwarnings only. Unforced lifecycle
all0/cleanup pass.24samples HWM545.796875MiB/minavailable338.894531MiB/max74.096C.
Original finalizer85150 hit2MiB metadata cap on the complete3MiB client log;
failure preserved. Retry1 failed locally before SSH due an overbroad filename
replacement, also preserved. Retry2 standalone32990 passed02:11:07..12, raises
only client.log bound to EXACT3,065,746B/knownSHA16cd18f48eb442f82be764dcea2c4b15c97e23702b1264cdf92d0c774b5349d9;
all other metadata limits/path/hash guards unchanged, compressed SSH. Four
entry inventories/metadata fully fetched/hashverified under inventory-metadata-retry-2,
receipt storage-retrieval-retry-2-result.json. Exact46files/59,291,165B,
246runs/77releases; stable native5328, saver0/SD2rw/noowned. Independent delayed
87875 passes02:04:31..35 samePID5328/S/start2380930/sameboot/noowned.
One partialUSB log snapshot returned0bytes; final complete log above is authoritative.

**01:58 UTC historical:** DIAGNOSTIC physical profiling
`20261019T015758Z-device-game-68dd60b18ed3` ACTIVE27537, observer51167/
finalizer85150. Same exact executable as013235, profile-only build014925;
ABI015021/stage015510/USB39,939,410B/publication015718 all pass. Release
80aaf10e5bc791cf72d8ad87aee332ad73c4a9d2afae3590d44d648153db1093.
Whole-system/CPU/GL diagnostics ON in frozen candidate ONLY; working flags OFF.
Same45s/240p/AA+shadows+audioOFF/threads1/stockclocks. Instrumentation overhead
present: use fresh timings for attribution, not an uninstrumented FPS claim.
No nativeGPU/new deployment while active; no active compilation. Need full
CPU/GL rows plus image/errors/memory/lifecycle/SD2inventory/delayed-menu review.
GoalACTIVE; best uninstrumented30.041960 mean still fails late >30 presents.

**01:56 UTC completed repeat:** Requested-thread2 repeat014809 averages
30.041960FPS/1352/45.003721s, actual57.750780gameHz/2599,
fixed59.995039Hz/2700. Later presents29.8/29.8/29.7 still FAIL sustained >30;
max63.209643ms. Do NOT mark goal complete from average alone. Pinned Bevy source
and actual task samples show requests1/2 both yield1IO/1async/1compute; this is
a repeat, not an effective scheduling change. Do not claim thread tuning gain.
Reviewed640x480 scene SHA3373463422cebd26d3b51c9436fad4df5ba64d89206bb95f5f28a629490eb704,
full418-line log baseline only, unforced all0/cleanup pass.25samples
HWM545.781250MiB/minavailable349.238281MiB/max75.392C. Exact46files/56,280,156B,
243runs/76releases, metadata fetched/hashverified. Delayed50256 passes
01:54:15..19 stable30016/S/start2320592/sameboot/saver0/SD2rw/noownedresources.
Main63081/observer16627/finalizer46131 terminal. No active physical run/build.

Next current profiling: same-binary diagnostic build014925 and ABI015021 pass;
stage015510 passed9914, USB copy ACTIVE33065. No profiling publication/run yet.
Purpose is fresh CPU/GL cost attribution; diagnostic overhead is present and
must be reported separately from uninstrumented acceptance. Source diagnostics
remain FALSE. Next finish USB/publication, then45s physical profiling/threads1,
inspect full timing rows/errors/image/lifecycle/inventory/delayedmenu.
GoalACTIVE; sustained >30/correctclock/presents still unmet despite30.04 mean.

**01:50 UTC historical:** Same immutable decision-cache candidate,
two-worker control `20261019T014809Z-device-game-bb5da6e6917e` ACTIVE63081,
observer16627/finalizer46131. Same45s/240p/AA+shadows+audioOFF/stockclocks;
only --threads1->2 differs. Reuses build013235/releasec0bc7925 below, no new
deployment. Need fullresult/image/log/memory/lifecycle/inventory/delayedmenu.
No nativeGPU/new deployment while physical control runs. No active compilation.

Decision-cache014017 completed29.916622FPS/1347/45.025137s,
actual57.434583gameHz/2586, fixed59.988712Hz/2701. Later presents29.8/29.8/29.7,
max74.081878ms; still FAIL strict >30/correctclock/presents. Small single-run
change versus29.726927, no repeatability claim. Late counters0evaluated/1200
reused per60frames confirm exact selection reuse. Reviewed640x480 scene
SHA8ad035f6b32fd48c962f8033ccb8c281125100a6c9a6e2e3805a34cfe96603c9;
full421-line log baseline only; unforced all0/runtime/memory/loop/menu pass.
24samples HWM544.214844MiB/minavailable349.324219MiB/max73.934C. Exact48files/
56,282,273B,242runs/76releases, metadata retrieved/hashverified. Delayed86371
passes01:46:54..58 stable23964/S/start2273353/sameboot/saver0/actualSD2rw/noowned.
Source cache retained: exact output/less work, no fidelity trade. Main99525/
observer1447/finalizer68550 terminal. GoalACTIVE, best29.916622 still unmet.

Host-only profiling backup `20261019T014925Z-build-8c05715e155b` passed37162;
EXACT same executable bdd09e0/139,619,392B, only assets/handheld-render.cfg
differs (detailed GL timings/whole-system timings/CPU diagnostics true).
ABI preparation in progress; NO deployment/stage/physical profiling run yet.
Working source diagnostic flags restored FALSE immediately after packaging.
Use only if scheduling control misses; instrumentation changes timing and any
profiling run must be labeled separately from uninstrumented acceptance.

**01:40 UTC historical:** Decision-cache physical
`20261019T014017Z-device-game-7a6a2819343d` ACTIVE99525, observer1447/
finalizer68550. ThinARM013235 passed79160, ABI013849 passed88096,
stage013904 passed68913, USB39,939,393B passed68290, publication013943 passed12535.
Immutable releasec0bc7925bbea08b3fa810586e03d600b86292b0a46eb3dba640a1030f189faa5;
executable139,619,392B/SHAbdd09e008629becbc19552bff82e69be3a0a3d8c9b2b0bce6c9abc198e1f478c.
Same45s/240p/AA+shadows+audioOFF/threads1/stockclocks/Reduced0.5/coarseprops;
transfer-reset skipOFF. Need actual decision-cache hits plus full performance,
scene/log/lifecycle/memory/SD2inventory/delayed-menu review. No nativeGPU or new
deployment while active; no active compilation. GoalACTIVE, best29.726927.

**01:33 UTC candidate validation:** Decision-cache ThinARM
`20261019T013235Z-build-bf2659040e84` ACTIVE79160; source archive complete.
CPU012929 passes13, feature+ordinaryClippy26384 pass (existing warnings only),
harness013101 passes209. Native Veldin013058 passed37323, EXACT50d4da7,
640x480 reviewed, full282-line log baseline only; same frozen candidate's
visibleHUD/Novalis013246 passed74160, EXACTf15520d, reviewed, full292-line log
baseline only. No implementation or asset edits while compiling. Next ARM/ABI/
staging/USB/publication, then unchanged45s physical protocol/threads1. Inspect
new evaluated/reused-selection counters alongside FPS, actualgameHz, later
presents, fullimage/logs, memory, unforcedlifecycle, exactSD2inventory and delayed
menu stability. No active physical run. GoalACTIVE; best29.726927 still unmet.

**01:30 UTC completed comparison and next implementation:** Transfer-reset physical011914 completed at
29.655336FPS/1335frames/45.017193s, actual56.622811gameHz/2549,
fixed59.999298Hz/2701. Later presents29.2/29.3/29.2/s, max77.482327ms.
No worthwhile gain versus29.726927, so skip_transfer_resets reverted FALSE;
code/probe/immutable evidence retained. Actual Mali skip marker confirms it ran.
Reviewed640x480 scene SHA559fa30fa00bb12412c6b08efc4a6bdd640045ce32d012b6db064eed85480b95;
full419-line log baseline four warnings only. Unforced client/controller/worker0,
all runtime/memory/loop/menu gates pass.24samples HWM545.554688MiB/minavailable
346.898438MiB/max73.691C. Exact48files/56,279,613B,239runs/75releases;
metadata fetched/hashverified. Delayed20629 passes01:25:31..35 stable8551/S/
start2147325/sameboot/saver0/actualSD2rw/noownedresources. All run handles terminal.

Next exact CPU optimization caches each static-world Source's index selection
when ALL predicate inputs match: camera eye/forward, all six frustum planes,
detail scale, and separate prop/terrain LOD revisions. LOD revisions change
only when the actual selected LOD/mode changes. Each new Source starts uncached;
hidden/reappearing meshes retain their own selection and still republish the
proper indices. Morph/fog uploads, game ticks, actors and final presents remain
live. No fidelity change. CPU012929 passes13, including exact1200-frame reference
streams, all input invalidations and replacement sources. Both Clippy checks
running sequentially26384; native quality/ARM/device measurement pending.
Current schema14/21keys: skip_transfer_resetsfalse, Minimalfalse,
Reducedtrue/coarsepropstrue/spatialtrue/CPUdiagnosticsfalse. Current active
build/validation status above. GoalACTIVE, best29.726927 still below>30.

**01:19 UTC historical:** Transfer-reset physical
`20261019T011914Z-device-game-d25d785af8d0` ACTIVE90159, observer5119/
finalizer65688. Candidate010840; ABI011802/stage011816/MTP39,937,871B/
publication011847 pass. Immutable release
9f7f4e774cd6a6193fd6b2be2c6dfcd823e7d10aa2913046e4399d94747a572f.
Same45s/240p/AA+shadows+audioOFF/threads1/stockclocks, Reduced0.5/coarseprops;
only new runtime behavior is the audited transfer-only graphics reset skip.
No nativeGPU/new deployment during the run. No active compilation. Need full
result/actualGameHz/threepresentwindows/image/logs/memory/lifecycle/inventory/
delayed stablemenu. GoalACTIVE; best remains29.726927FPS, below>30.

**01:18 UTC completed baseline and candidate checks:** Physical coarsest-prop/Reduced0.5 control
`20261019T005250Z-device-game-f7ec0ee8436b` completed at29.726927FPS,
actual57.276545gameHz, fixed59.987072Hz; later presents29.5/29.3/29.5/s,
max65.193006ms. Still fails >30 with correct game speed/presents. Scene640x480
reviewed intact (SHA91673ffa418b65c78165dd3427542c1822f0a62420045537d180a63d132874c0),
full417-line log has only four established capability/XSETTINGS warnings.
Unforced client/controller/worker0, memory/runtime/loop/menu cleanup pass.
25 read-only samples: processHWM546.707031MiB, minimum available348.785156MiB,
maximum thermal74.339C; sampled figures, not exact whole-stack peak.
Exact48 SD2 files/56,279,440B;236runs/74releases; metadata fetched/hash-verified.
Independent delayed check61679 at01:00:04..08 passes stable21663/S/
start1988671, sameboot, saver0, actualSD2rw, no owned processes/loops.
Candidate004634/ABI004759/stage004840/publication005148 all pass; release
330cf313a1b39ec0a375d9fa9642b803adb77c694b45367548663c682658ee49.
Native Veldin004637 and visibleHUD004756 match accepted half-detail controls
exactly. No new transfer-reset code is present in this measured candidate.

Minimal0.25 physical003739 measured29.386442FPS/actual56.840442Hz, later
28.9..29.3 presents/s: insufficient gain for the extra visible detail loss.
Working minimal_world_detail reverted false, reduced true, coarse props true.
Its scene/log/unforced lifecycle/inventory pass; independent delayed check was
not collected before the next run. Host evidence remains intact.

Next opt-in WGPU_GLES_SKIP_TRANSFER_RESETS=1 skips graphics reset only for
audited native-ES transfer/barrier-only command buffers. Draw/mixed/clear-image/
texture-readback/query buffers retain the original full reset and ordering.
Working schema14/21keys; skip_transfer_resets now true for the experimental
candidate after exact GPU/native comparisons; ARM/device result pending.
CPU005252 passed12; featureClippy52549 and ordinaryClippy48575 pass
with existing warnings. Harness010240 passes209. Vendor patch rebuilt
from pristine and all seven affected files roundtrip exactly (receipt
access/transfer-reset-patch-roundtrip-20261019.json). GPU010003 ON and010022 OFF
both failed the newly introduced dirty-scissor MSAA test: the existing resolve
inherits scissor even when this optimization is disabled. Preserve these failures.
The boundary test now dirties only the single-sample pass, keeping original
exact full-extent4x resolve coverage. ON010050 and OFF010118 each pass all3
realES3.2 GPU checks; full logs inspected and marker present only when enabled.
Native control010303 passed84068; same-candidate enabled010716 passed22076.
Veldin PNG bytes EXACT50d4da7, enabled marker confirmed, both images reviewed,
full282/283-line logs baseline only. Enabled visibleHUD010738 passed21290,
EXACTf15520d,640x480 reviewed, full293-line log baseline only. Enabled-profile
CPU010807 passed29054/all12. Default-setting native010830 passed98054, actual
skip marker and EXACT50d4da7 image, full283-line log baseline only. ThinARM
`20261019T010840Z-build-e9ba449a7eff` passed79387; ABI011802 passed33331,
stage011816 passed6058; USB MTP copy active93423. Executable139,618,448B/SHA
456133b882b7f132137332117bd5808e6d40b055dde44b1782b2616c1121e273.
Publication and physical run now above. No implementation or asset edits during
compilation; no performance claim for the new path until measured.
GoalACTIVE; no GL binding cache, compact actor uniforms or PGO implemented.

**2026-10-19 00:40 UTC historical:** Minimal0.25 physical
`20261019T003739Z-device-game-9eccf52486ee` ACTIVE7590, observer57510/
finalizer5044. Same45s/240p/AA+shadow+audioOFF/threads1/stockclocks; only drawing
LOD distances change from0.5 to0.25. ARM base002630 passed87899; enabled asset-only
build003335 passed70640 with EXACT same executable (SHAf9d28996768cc1af4ff5daa3a100df8ea5b25e1522735060268833470e39c211),
only minimal_world_detail false->true differs. ABI003454, stage003501,
MTP39,940,876B, publication003654 allPASS, release
8379a5e978a692ae1f28c5c352801f602d4815882b5b9a9b104a289f703a622e.
No newnativeGPU/deployment while the physical run is active. No active build.
GoalACTIVE >30/correct60 still unmet; best remains29.258505FPS/actual56.073248Hz.

Minimal native QA `002915-vertex-data-render-66164b5e3f6e` passed29097,
640x480 reviewed acceptable, SHA3cb719e30614f901d4ff9a185179de2f7d26ba8b89c7f3539498e80429775f9d.
Compared Reduced50d4da7:5668/307200changedRGBpixels (1.85%),3254over16,max210,
meanchannel0.369604/255. Full282-line log audited knownbaseline only. Visible
HUD/Novalis `003018-vertex-data-render-0a69617d4cea` passed66964, reviewed
pips/weapon/scene intact, SHAae59ad24e5ef1cd180a43fffff312e7abe0254b2bd1c0f5cf653fe62fd24a119;
full292-line log audited. New native-only --gfx-detail override is explicit in
render-command.json and requires actual GraphicsSettings in the log. It never
changes device-game or frozen assets. DefaultON native `003337-vertex-data-render-ed49dd6efeba`
passed41700 and matches explicitMinimal Veldin EXACT3cb719; default flag works.
Rust/native binary was primed before compilingARM; the later Python QA override
edits do not change compiled inputs. Harness003123 passed209, no failures/errors.
Current source schema13/20keys, minimal_world_detail=true (experiment pending
device result), reducedtrue/spatialtrue/CPUdiagnosticsfalse/coarsestpropsfalse.
Keep cheaper mode only if visual/gameplay/performance evidence warrants it.

Index/scratch002217 measured29.258505FPS/1317/45.012552s, actual56.073248Hz/2524,
fixed59.983268Hz/2700; later presents28.9..29.2/s, max67.050433ms. Small single-run
change versus29.013150, no repeatability claim. Reviewed640x480 image SHA
b682a7a6abeae4f45b241f9954ddea8a3aa8386ceb7c2a37ac6a37cb778225d0;
full419-line log audited baselineonly and ZERO draw-stat lines (diagnostic
registration disabled as intended). Unforced client/controller/worker0 and all
runtime/memory/loop/menu gates pass.24samples HWM546.843750MiB/minavailable
347.179688MiB/max74.906C. Exact00:27:56 inventory48files/56,278,929B,
229runs/72releases, metadata retrieved/hashverified. Delayed9701 passed
00:28:34..39 stable31219/S/start1805241/sameboot/saver0/SD2rw/noowned resources.
Main56989/observer6849/finalizer32915 terminal. Still below>30/correct60.

Cleanup `003052-archive-cleanup-1e92288bbde2` passed73362:27 additional duplicate
published transferarchives/1,338,895,218B removed after exact host/deviceSHA
verification, preserving all backups/metadata/releases/data/saves. FreeSD2
309,428,224->1,648,558,080B; four receipts69149B retrieved/SHAverified28413.
Across both cleanups59archives/2,816,319,226B intentionally removed. Exact paths
in their request/device journals; old inventories are historical snapshots.
See storage policy and helper access/reclaim-backed-stages-v2-20261019.py.
No GL binding cache, transfer-reset suppression, compact actor uniforms, new
shader approximation or PGO implemented. If current candidate still falls
short, a possible exact driver optimization is skipping reset_state for native
ES command buffers containing only audited buffer/texture transfers (draw CBs
must still reset); needs realGPU transfer/draw/readback and vendor-patch gates.

**00:26 UTC historical:** Index-scratch/draw-stat ThinARM001358 passed16732,
ABI `002001-abi-7f24b93a33be`, stage `002008-deploy-stage-89093e94b484`,
MTP39,941,223B and publication `002114-deploy-5f055fd326e5` pass. Release
8f0f1e7875e80686d33f9ea67e5f65fc1ecba129e6e8664e094482a25660e61c.
Physical `20261019T002217Z-device-game-7c29a04fb4e5` ACTIVE56989,
observer6849/finalizer32915. Same45s/240p/noAA/noShadows/threads1/stockclocks,
no fidelity change. Need result/actualgameHz/fullimage/logs/memory/lifecycle/
inventory/delayedmenu. Candidate remains frozen schema12; source changes below
are not in that running executable. Best29.013150FPS/actual56.049141Hz still
below>30/correct60. No nativeGPU/newdeployment while physical002217 runs.

Working source AFTER that candidate adds optional Detail::Minimal (0.25),
appended index5 so all previous saved indices and Reduced0.5 stay intact.
Profile now schema13/20keys, minimal_world_detail=false; maps
RC_HANDHELD_MINIMAL_DETAIL as another default before savedsettings/explicit
RC_GFX overrides. Minimal changes drawing LOD only, not simulation or draw caps.
Twelve CPU checks `002342-prop-lod-native-40f0498c4ea0` pass including original
indices/key roundtrip and0.25 shrub integerfade boundaries; bothlints pass,
logs access/minimal-clippy-{feature,storage}-20261019.log. Native CPU-only prime
72310 passed (access/minimal-native-prime-20261019.log); no implementation edits
while it compiles. It does not start GPU work. Need native quality comparison
before accepting/enabling/deploying Minimal. Plan: prime, freeze Thin code with
MinimalOFF; after physical run finishes use native QA and a new asset-only ON
candidate if worthwhile. Preserve existing accepted0.5 baseline; do not call
quarter mode an optimization until measured. Goalactive; no binding cache,
actor compact uniforms or PGO implemented.

**00:19 UTC historical:** Worker-count-one000802 measured
**29.013150FPS** (1306/45.014071s), actual56.049141gameHz, fixed59.981245Hz/2700.
Later presents28.6..28.9/s, p50 34.190098/p95 43.929540/p99 50.221956/
max65.883560ms. Improved versusdefault28.383646, still>30/correct60 unmet.
Actual640x480 image reviewed intact SHA
4098380cb435682acc71aad2205b069b5f6ef1ddf0c8668c14afea1027a1b268;
complete636-line log audited knownXSETTINGS/capabilitywarnings only. Unforced
client/controller/worker0 and runtime/memory/loop/menu gates pass.24samples
HWM547.468750MiB/minavailable346.976563MiB/max75.635C. Exact00:13:41 inventory
48files/56,304,723B,226runs/71releases, metadata retrieved/hashverified. Delayed
34394 passes00:14:43..47 stable20606/S/start1719940/sameboot/saver0/SD2rw/noowned.
Main95168/observer30110/finalizer94913 allterminal. Last read-write SD2 policy
and intentional backed-up archive cleanup233044 remain documented below.

Index-scratch/draw-stat candidate passes final12CPU checks001119, feature/default
Clippy and native visualQA. Native `001439-vertex-data-render-d73c0b32387d`
PASS43601, full282-line log audited and640x480 image reviewed, EXACT spatial
VeldinSHA50d4da7c0a7182eff815f323df0a67f0924aca6bcaff043a2b9d3cbfb99e7206.
Visible HUD `001613-vertex-data-render-c13fb877144c` PASS27140, full292-line log
audited/reviewed pips/weapon, EXACT SHAf15520dcafd029c57d634e407b5120603040efc5f11c653019cdf81c744309e8.
Native release was primed before crosscompilation (fresh0.24s atcapture); no
competing Rust builds or physicalGPU workloads. Current ThinARM
`20261019T001358Z-build-497400f12736` ACTIVE16732, source freeze complete.
No implementation edits while it compiles. Next finishARM/ABI/stage/MTP/pub,
then same45s physical baseline with--threads1. Source schema12/19flags remains
spatialtrue/CPUdiagnosticsfalse/Reducedtrue/coarsestpropsfalse/HUDcacheon;
Rust adds reusable index scratch and disables automatic draw stats when CPU
diagnostics are off (normal play already lacked those statistics). Attribute
any future gain honestly; no measured result for this candidate yet. RawFPS/
actualgame clock/present/lifecycle gates unchanged. Best29.013150, GoalACTIVE.
No compact actor uniform/cache/GLbindingcache/new shader approximation/PGO
implemented; these were only possible follow-ups if measured changes fall short.

**00:14 UTC historical:** Spatial ThinLTO000106 measured
**28.383646FPS** (1278/45.025928s), actualGame::counter55.057166Hz/2479,
fixed59.987659Hz/2701. Later presents27.9..28.0/s; p50 35.035476/p95 44.142217/
max64.904521ms. Single-run compiler gain versusordinary27.411331FPS; still
below>30/correct60Hz. Actual640x480 image reviewed intact SHA
afe16230c396a5634cad01375598e0c7af94c5123bdf4a256431731ce89d4cfa;
full628-line log audited baselinewarnings only. Unforced client/controller/
worker0 and runtime/memory/loop/menu gates pass.24samples HWM571.363281MiB/
minavailable345.128906MiB/max75.554C. Exact00:06:47 inventory48files/
56,303,218B,225runs/71releases, metadata retrieved/hashverified. Delayed42247
passes00:07:45..49 stable15233/S/start1678526/sameboot/saver0/SD2rw/noowned.
Late five-second thread samples include main13620~88..89%core and another
heavythread14111~82%, plusCompute/Mali workers; sampled CPU use is not a GPU
timestamp. Main39512/observer7179/finalizer93335 allterminal.

Same exact233801 candidate now in worker-count-one control
`20261019T000802Z-device-game-6b72f163c9c5`, ACTIVE95168/observer30110/
finalizer94913. Same45s/240p/quality/stockclocks, only--threads1 changes.
No new deployment. Observer with per-thread counters attached at00:11:34.
No nativeGPU/newdeploy until this physical run finishes.

Working source AFTER that frozen candidate adds exact CPU index scratch reuse:
Source owns a fixed selection vector, LocalScratch reuses drawn/live HashSets
and a shared emptyArc. Same visibility/LOD predicates and index ordering;
unchanged publishedArc remains identical, hidden sources retain cached choices.
Automatic DrawStatsPlugin registration now follows CPUdiagnostics (explicit
RC_DRAW_STATS=1 still works). This removes measurement work already absent in
ordinary play; do not label all future FPS gain as a gameplay-code optimization.
Raw intervals/actualcounter/fixedticks/HALpresent gates unchanged. Profile stays
schema12/19keys, spatialtrue/CPUdiagnosticsfalse/Reducedtrue/coarsestpropsfalse.
CPUquality000959 passed12, initialfeaturelint passed with3 new stylewarnings;
fixed by grouping frames withScratch, moving testmodule last and usingas_chunks.
Retry `001119-prop-lod-native-b6b97b5046c8` passes12 including exact index stream
reference comparison over1200 changing/unchanged/empty/full selections and
unchanged pointer checks. Finalfeature/default lint pass existingwarnings only,
logs access/index-reuse-clippy-{feature-final,storage}-20261019.log.
Native CPU-only prime80048 passed (log access/index-reuse-native-prime-20261019.log).
No Rust/WGSL edits while compilation runs. After prime, freeze newThin ARM;
native visualQA can use its now-fresh native binary AFTER physical000802 ends
(expected spatial Veldin50d4da7/HUDf15520). Then ABI/stage/MTP/publication/device
measurement. No shader, GLbindingcache, bonecompaction or PGO work implemented.
GoalACTIVE >30/correct60 unmet; preserve frozen evidence/SD2 policy/cleanup233044.

**00:03 UTC historical:** Isolated spatial ThinLTO control
`20261019T000106Z-device-game-85a04e7c2016` ACTIVE39512, observer7179/finalizer93335.
Candidate233801/ABI234428; newstage235831/MTP39,943,404B/publication
`20261019T000028Z-deploy-f6d16dbed7f7` allPASS, release
2fad3886e7618bce76df6306b96d1467f7ead1a658a0a18ef48be9ac1be65117.
Same45s/240p/AA+shadows+audioOFF/defaultthreads/stockgovernors; profile schema12,
spatialtrue/CPUdiagnosticsfalse. Adds read-only five-second per-thread utime/stime
samples to the existing observer; no in-engine timing instrumentation. New host
helper `work/handheld/access/perf-observer-threads-20261018.py`; host and remote
syntax checked, source frozen in each run's light-observer-device.py. Existing
observer helper/frozen reports preserved. Current profile exactly matches the
27.411331 control (SHAe8121fa7f6c77b99142e4f7d00401a207829c4186f02415c9535ba9eaa7ea453).
No nativeGPU/newdeploy while this physical run is active. No active compilation,
Rust/WGSL unchanged. Need result, actual gameHz, reviewed capture/full logs,
threadCPU/memory/thermal, lifecycle, exactSD2inventory and delayedstablemuOS.

Rejected global+Thin235154 is fully collected: reviewed640x480 image SHA
a5fc9d913624f145c65693f03cfe65b08fa6aedc146ea2988856c555745c7eab;
full535-line log audited knownXSETTINGS/capabilitywarnings only. Unforced
client/controller/worker0 and runtime/memory/loop/menu gates pass.24samples
HWM611.238281MiB/minavailable284.382813MiB/max74.177C. Exact23:58:01 inventory
48files/56,287,457B,222runs/70releases, metadata retrieved/hashverified. Delayed
40839 passes23:58:56..23:59:00 stable8384/S/start1625312/sameboot/saver0/SD2rw/
noowned resources. Higher peak/slower FPS do not alone prove a GPU allocation
cause; isolate compiler first. Global batching restoredOFF in canonical source
(spatial_batches=true). Best27.411331FPS/actual53.556499Hz, >30/correct60 unmet.

**23:58 UTC historical:** Combined global+Thin experiment235154 measured
**20.620519FPS**, actual41.041054gameHz, fixed59.439535Hz. Later presents21.2..21.3/s;
p50 47.164134/p95 54.650519/max132.210172ms,928/45.003717s. This REGRESSES the
spatial ordinary27.411331FPS control. Source spatial_batches restored TRUE;
do not retain global batching as an accepted optimization. Global native image
quality passed but did not establish speed. Since both compiler and batching
changed, causal attribution requires the already-frozen spatial Thin candidate
233801/ABI234428. Next stage/deploy/measure that exact candidate; no source build
needed. Main21813 and observer49004 terminal, finalizer1884 collecting; retain
full image/log/memory/lifecycle and inventory before next physical run.
Best27.411331FPS/actual53.556499Hz, >30/correct60 goalactive. Source schema12,
spatialtrue/CPUdiagnosticsfalse/Reducedtrue/coarsestpropsfalse/HUDcacheon.

**23:53 UTC historical:** Profiling-off physical
`20261018T234248Z-device-game-01ad92082dcb` measured **27.411331 FPS**
(1234/45.017879s), actualGame::counter53.556499Hz/2411, fixed59.998384Hz/2701.
p50 36.129594/p95 45.208502/p99 49.359386/max72.574218ms. Later presents27.0..27.2/s.
No two-second stall this time; do NOT attribute the higher mean versus25.861197
solely to reduced instrumentation, since later cadence is similar. Confirmed
CPUdiagnosticsfalse and zero detailed timing lines, while raw intervals/actual
ticks/presents remain measured. Goal>30/correct60 still unmet.
Actual640x480 image reviewed intact SHA
2379d516bf91f208af8a2505bbc990f105e041920eab0514a9c9d250fd9e72fe;
complete604-line log has only known XSETTINGS/capability warnings. Unforced
client/controller/worker0 and runtime/memory/loop/menu gates pass.25samples
HWM568.269531MiB/minavailable345.679688MiB/max74.987C. Exact23:49:02 inventory
48files/56,298,509B,219runs/69releases, metadata retrieved/hashverified.
Delayed97568 passes23:49:37..41 stable1531/S/start1571907/sameboot/saver0/
SD2rw/noowned resources. Main34527/observer44638/finalizer44934 terminal.

Global native `234939-vertex-data-render-8b93691ff926` PASS48185, reviewed640x480,
SHA44c8cfad21c449fd887c414360304b1537e81f2495cee8b69ebc3a439d61ab90,
clean282-line log except established capability/private-display warnings.
Compared spatial Veldin231528:416/307200 changedRGBpixels,83over16,max45,
meanRGBchannel0.007411/255; full comparison retained. Visible nativeHUD
`235024-vertex-data-render-dc51f72995a3` PASS77641/reviewed, pips/weapon intact,
SHAbf28a763ce401030c0497c9229a4fffd1247edf9a9e0f406eff6dd6b4b968468;
complete292-line log audited same baseline. Static props and shrubs each now
one mesh/draw, existing per-instance visible-index selection unchanged.

Global+Thin ARM234644/ABI234742, stage235004, MTP39,943,414B, publication235055
allPASS; release89dd2aea173e96f5d60abd679c49927923d84098627e96fd94e79b286dc55334.
Physical `235154-device-game-c01e010198ad` ACTIVE21813, autoobserver49004,
finalizer1884, same45s/240p/noAA/noShadows/defaultthreads/stockclocks.
This combines batching/compiler changes; don't assign its future gain to one.
No nativeGPU/newdeployment while it runs. No active compilation or new Rust/
WGSL changes. Current source schema12/19keys: spatialfalse/CPUdiagnosticsfalse,
Reducedtrue/coarsestpropsfalse/HUDcacheon. Best measured27.411331 still below
goal. Next inspect actualFPS/gameHz/fullimage/logs/lifecycle/memory/exactinventory;
if only clock/stall gate fails near threshold, retain the failed45s result and
measure the SAME immutable candidate90s including every frame. No GL binding
cache, new shader approximation or PGO implemented. Stay on SD2, preserve saves
and frozen host evidence.32 backed-up device transfer archives were intentionally
removed in cleanup233044; exact paths/hashes/receipts documented below.

**23:42 UTC historical:** Retained-HUD physical
`20261018T233415Z-device-game-6595127680a4` measured **25.861197 FPS**
(1164 frames/45.009517 s), actualGame::counter50.455996Hz/2271,
fixed56.899078Hz/2561. Later present windows27.0..27.1/s, below>30/correct60Hz.
p50 36.582368/p95 44.264661/p99 47.713989/max2225.459093ms; all frames retained.
Compared preceding23.672989FPS this is a single-run9.24% gain, not repeatability.
Last60frames: both HUD targets0rendered/120reused; final window still presents.
Last mainpost11.068CPUms; renderprepareMeshes2.672/resources3.087/
submitDriver10.367CPUms, down from preceding12.648/2.958/3.439/12.927.
Actual640x480 image reviewed intact SHA
`151181aa836225a7cc2a729a23f826056e8f6284ab317b898a3311adba10ab01`.
Full676-line log audited; only known XSETTINGS and capability-disabled
OIT/SSAO/atmosphere warnings. Unforced client/controller/worker0 and all runtime/
memory/loop/menu gates pass.24samples HWM594.031250MiB/minavailable331.269531MiB/
max73.610C. Exact23:39:58 inventory48files/56,349,198B,216runs/68releases;
metadata retrieved/hashverified. Delayed51965 passed23:40:31..35 stable26946/S/
start1517580/sameboot/saver0/SD2rw/noowned processes orloops.

CPU-diagnostics-off ARM233521 and ABI233731 passed; quality23341711cases,
feature16038/default5787Clippy pass. Stage234033 and MTP52,325,121B pass;
Publication234156 passed, release
aa3fecf0873058ffb0b00ac5899cf8bfe7c7b39d4a89961b4dda6a74cb3eea96.
Physical234248-device-game-01ad92082dcb active34527, observer44638/finalizer44934.
Same immutable workload, CPU diagnostic instrumentation off. Separate ThinLTO
build233801 passed61846; ABI/physical comparison pending, stillspatial=true.

Working source AFTER both frozen candidates now sets spatial_batches=false
only (same schema12). Revisit global baked prop/shrub batches after the index
upload fixes: existing per-instance visible-index filtering stays active while
draw submissions decrease. Earlier12:22/12:38 spatial comparisons preceded
those fixes. Need fresh native visual comparison and physical result; do not
assume parity or a performance gain. Ordinary global234425 and ABI234502 pass;
ThinLTO global234644 and ABI234742 pass. Exact packaged-file comparisons prove
each matches its spatial control byte-for-byte except the one config value;
ordinary executable SHA d6a6501cab1d062dca2015c25fb8df95e912014e71d61a8670cb30705812475b,
Thin SHA7b549bf6a834b5b35a051eca0b526977d0b2b9907c6fcef978ba1a879d1db929.
Native CPU-only precompile93443 passed; no native GPU work started while
physical234248 remains active. Next native level0/frame180 fullscene and
level1/frame240 visibleHUD, then validated global/Thin combined candidate
physical comparison (attribute its result to the combined settings). Spatial
Thin/ordinary global controls remain available separately if attribution needed.
No GL texture-binding cache implemented. Goalactive; no production edits during
compilation. Cleanup retained all host evidence; future runs stay on realSD2.

**23:33 UTC historical:** Reduced-detail physical run
`20261018T231631Z-device-game-aa374760da32` measured **23.672989 FPS**
(1066 frames / 45.030224 s), actual Game::counter **47.013 Hz** and fixed
56.917327 Hz. The >30 FPS/correct-60-Hz goal remains unmet. p50 38.629105,
p95 50.428457, max 2217.175617 ms; the late stall stays in the result.
Reviewed 640x480 image SHA
`7b09535d4893336a14092bf5667d85969411f8bd82ebc8291819d5b9d341cb11`;
complete logs clean except documented baseline. Unforced exits/lifecycle pass.
24 observer samples: HWM 571.960938 MiB, minimum available 352.582031 MiB,
maximum 73.691 C. Exact 48-file / 56,336,504-byte SD2 inventory and metadata
retrieved/hash-verified; 212 runs, 67 releases, one dataset before cleanup.
Delayed check passed three samples at23:25:30..34, stable native14898/S,
same boot, saver0, SD2rw and no owned processes/loops. Build230348,
ABI230652, stage230736, publication231110 all passed. Source now has
schema11/18 flags, reduced_world_detail=true and coarse_world_props=false.

Retained offscreen HUD targets are **implemented and validated**, awaiting
physical measurement. Only the two HUD cameras reuse their last images;
the window still renders/presents every frame. Last afterAssetEventSystems
invalidates on tracked mesh changes, image changes, target ID and pipeline
readiness; ordinary play installs the same readiness tracker. CPU quality
230829 passes9 cases, real GLES GPU230958 passes3 including exact RGBA16Float
preserve/update/clear/retry readback, feature/default Clippy and harness232014
(209 cases) pass. Native HUD control230347 and cached231112 are pixel-exact
SHA `f15520dcafd029c57d634e407b5120603040efc5f11c653019cdf81c744309e8`,
with visible demo pips/weapon and reviewed clean logs. Native cached Veldin
231528 also passes/reviewed. HUD QA uses RC_PLAY=0/frame240 and is not gameplay
or FPS evidence. ARM232026 / ABI232411 pass. First stage232501 failed before
creating its device run because SD2 had only252,182,528 bytes free.

Owned cleanup `20261018T233044Z-archive-cleanup-f78064e3cb5f` reclaimed exactly
32 duplicate payload.tar.gz files /1,477,424,008 bytes. Every archive matched
its preserved host SHA256 backup and a published release receipt before
unlinking. All stage metadata, immutable releases, gamedata, userdata and
unrelated files remain. Exact request, before inventory, removal journal and
receipts live in its host/device run; available SD2 grew to1,730,052,096 bytes.
Do not expect the removed device archives to exist; host copies remain intact.
Retained-HUD staging233226, MTP52,324,984B and publication233332 all passed;
release07e488cd2e0e4b3836f5aeea4f734ba00f0a908b122f3e6e953d0c7f691d5c70.
Physical `233415-device-game-6595127680a4` active89199, automatic observer86371,
finalizer32372. Same45s/240p/noAA/noShadow/stockclock baseline. No new FPS claim.

Working source AFTER that frozen candidate: schema12/19keys adds
cpu_diagnostics=false. This omits optional CPUclock scopes and marker schedules
from performance runs to measure closer to ordinary play; raw frame intervals,
actual Game::counter/fixed ticks and HAL successful presents remain unchanged.
Full-system profiling implies CPU diagnostics; unset keeps previous profiling.
Quality233334 failed the newly expanded clock test because MinimalPlugins
does not initialize unused schedules. Corrected setup initializes the actual
main/fixed order and asserts every schedule is configured, comparing ticks
with/without profiling and serial execution. Retry233417 passes all11 named
cases; featureClippy16038 passes existing warnings only. Next ARM freeze/ABI
and separate physical measurement; no performance benefit claimed yet.

**22:58 UTC historical:** exact normal+pose physical
`224611-device-game-6e1541290e5d` completed23.493283FPS/1058/45.034148s,
actual46.609Hz/2099, fixed56.890163Hz/2562. p50 38.919530/p95 50.908369/
max2236.345282ms. No material end-to-end gain; poses16→14 distinct, lastmain
post12.738CPUms/renderprepareMeshes2.907/resources3.557/submitDriver13.505CPUms.
Actual image reviewedintact640x480/SHA50403587bd5c97bd5173c73ee29fdd8606e00d1efd39ee534a02f775989632ee.
Cleanlogs exceptknownbaseline; unforcedclient/controller/worker0, all runtime/
memory/loop/menu gates pass.24samples HWM574.867188MiB/minavailable336.332031MiB/
max73.529C. Main69385/observer90295/finalizer64522 terminal. Inventory22:52:54
48files/56,335,935B,209runs/66releases/one dataset; metadata fetched/hashverified.
Delayed86781 PASS22:53:49..53 stable24622/S/start1234810/saver0/SD2rw/sameboot/noowned.
Build223836,ABI224143/84787, stage224246/5211,MTP52,332,365B/2770,
pub224444/16267 allPASS, release362032fe193c66c04e28d89e98c98d2644933fdc5b599b449ab16b5af036394d.
Best23.517628 remains below>30/correct60. Goalactive.

At22:58 source was schema11/18flags, reduced_world_detail TRUE: newDetail::Reduced
appendedindex4 preservesold savedindices, scale0.5 affects drawingLOD only.
RC_HANDHELD_REDUCED_DETAIL sets a default before user settings/RC_GFX overrides.
CPUquality224447 PASS15757(8profile/prop/pose/graphics), featurelint95375 PASS.
FirstReduced ARM224801+ABI225008/19517 PASS but SUPERSEDED by shrub half-distance
support addedafterward. Need refreeze; no reducedcandidate deployed.
Original-detail Novalis native `225344-vertex-data-render-c0d2bb9c06ec` PASS96925,
640x480 reviewed/SHAa383826f4198110b8c344638614ebc816a9b26d2dab9cfdb637bc345d1c43246,
clean log. Opening view stillhasno visibleHUD; do not claim HUD-text QA.
New support scales/truncates shrub F consistently inCPU/mesh/billboard at0.5;
only enlarged detail applies the existing near-D no-billboard clamp. CPUquality
`225621-prop-lod-native-1ed302efb6e9` pending41517, then reducednative image/log.

At22:58 HUD target caching was only designed: both512x416 HUD cameras
currentlyrender unchangedcontents. Proposed retained offscreen targets invalidate
on their mesh changes, any image event, target resize and initial/pendingpipeline
readiness; activate cameras inLast afterAssetEventSystems (verified pinnedBevy
source), before render extraction. Need actualevent/readiness tests and visible
HUD comparison. No RenderBundle/GLstatecache/PGO/gamma work implemented.
Prop integer-fat-color simplification was discarded BEFORE code edits: baked
ties already use the existing float byte mix; original integer routine is not
their active path. Do not claim its removal as an optimization or an exact
full-retail-color baseline. Current e679 native reference includes that earlier
baked-color quality tradeoff. Full details of frozen artifacts remain intact.

**22:35 UTC historical:** actor-prefix physical
`222122-device-game-c7c0d97d4b5f` completed23.321937FPS/1050/45.021989s,
actual46.288Hz/2084ticks, fixed56.483510Hz/2543. p50 39.113142/p95 50.851155/
max2528.511680ms. No gain versus scalar23.448120, so actor/instance uniform
prefix experiment has been REMOVED from working source. Frozen binaries/assets,
test reports and device evidence retained. Do not claim this optimization helped.
Actual640x480 image reviewed intact SHA
92d52c8d104ff750ad1d94b9f3a136ce5cfd4ab2c3cdba0ed3e0a158bb51d660.
Full logs clean except exact baseline; unforced client/controller/worker0 and
runtime/memory/loops/menu cleanup pass.24observer samples HWM580.980469MiB/
min available346.933594MiB/max73.205C. All51475/14030/47691 terminal.
Exact22:28:43 inventory48files/56,334,744B,206runs/65releases/one dataset;
metadata fetched/hashverified. Delayed13816 PASS three22:34:21..26 samples,
stable native6862/S/start1089617/saver0/SD2rw/sameboot/noowned process orloop.
Bulk -C/IPQoSnone reachedexecute~2min vs~8min prior; successful current run
still includes complete dataset and lifecycle checks. Goal>30/correct60 unmet.

CURRENT SOURCE: normal-table2048B uniform ONLY (actor_data WGSL binding5),
original full instance/bone integer textures restored, no prefixes/extra8/9UBOs.
CPU `223417-vertex-data-native-abd69657680e` PASS83871 six+two; GPU rerun next.
Also exact CPU pose-consumption mask: rigid low meshes with zero job joints and
no metal pass skip palette evaluation; visibility/state advancement stay intact,
full live pose restores on high/metal transition even without a tick. Palette
bytes are private to MobyAnim and GPU consumers are base/metal; attachments
evaluate their own joints, shadows use game state. Real Veldin mask/cache tests
`222810-prop-lod-native-7e31bdf122f9` PASS93093:2profile+2props+2poses, explicit
skip/restore/live-modifier marker. Native scene/ARM/physical combination pending.
Earlier normal+prefix build222347 and ABI222611 PASS31215 are now SUPERSEDED:
do not deploy/mix them with current normal-only shader assets.
Gamma approximation was mathematically explored only, NO implementation.

**22:21 UTC historical:** actor-prefix220942 candidate now published:
stage `221834-deploy-stage-de92a1b72da1` PASS33538, USB52,332,178 B PASS83023,
publication `222006-deploy-31d67054a3bf` PASS14034, release
c73477de188332613cff9f7b945726bbe8c37307c241435c7cc4a834d4659f4a.
Native221630/GPU221452/ARM220942/ABI221202 all passed; physical next, no FPS claim.
Automatic USB-gated observer worked on220114, reuse it unchanged.

Source AFTER frozen220942 additionally stores the static 256 normal vec2 pairs
in a 2048-byte uniform, packed as128 vec4u. New production actor_normal helper
returns proper xy/zw pair, explicit index>=256zero. Ordinary storage bytes stay
unchanged; both moby and metal layouts use uniform binding5. RealGPU test now
requires all256pairs/bothlanes/MAXzero marker. CPU222037 running16037; not yet
GPU/native/ARM checked or physically measured. Do NOT mix its newshader assets
with220942binary (normalbindingtype changed). No gamma/fidelity approximation
implemented; only discussed as a later option. Goalactive >30/correct60 unmet.

**22:19 UTC historical:** actor-prefix native
`221630-vertex-data-render-cc7245810f7e` PASS56083, actual image reviewed640x480,
byte-identical e67953731af6fb8d..., clean complete log. Firstnative221529 FAIL
only because handoff editing raced source archive freezing; no graphics ran.
Failure retained, checkout held still for221630 retry. Require source-archive.json
before ANY source/docs edit during future source freeze. Stage221834/de92a1b72da1
PASS33538; USB transfer next, then publish/physical. Frozen engine220942 unchanged.
Scalar220114 delayedcheck64469 PASS three22:15:14..18 samples, stable28345/S,
sameboot/saver0/SD2rw/noownedapp/loop. Goal still unmet, no active physical game.

**22:15 UTC historical:** scalar/vector physical
`220114-device-game-6e9b25e53953` completed23.448120 FPS (1056/45.035594s),
actual46.519Hz/2095 ticks, fixed56.777313Hz/2557. p50 38.805120/p95 50.995785/
max2327.316652ms. No material speed gain over aligned-record23.360125; retain
correct header-free reads but no performance improvement claim. Scene reviewed
intact640x480/SHA05a6f3361874cb6dd11c6f1ea163e560a6a5198c7ec0c6bdf4f2f472da83f539.
Complete log audit clean except exact baseline. Unforced client/controller/
worker0; runtime/memory/loop/menu cleanup pass. Autoobserver17824 attached itself
at22:11:59 BEFORE manualMTPlisting22:12:27:23samples HWM573.832031MiB/minavailable
351.660156MiB/max73.205C. Main26611/observer17824/finalizer28356 terminal.
Exact22:14:13 inventory48files/56,335,178B,203runs/64releases/one dataset,
metadata fetched/hashverified. Post22:14:21 menu28345. Delayedcheck64469 running.
No >30/correct60 claim. Bestcoarse23.517628 (coarse disabled as insignificant).

Next exact actor-uniform candidate220942+ABI221202/68939 PASS. RealGPU
`221452-vertex-data-gpu-383846f5bb88` PASS46828:2 actualES3.2 readback cases,
production prefix helpers/bits/fallback/MAX/shrink/tail/resize explicitly checked.
Native fullscene next, then must compareimage/log before deploying frozen220942.
Future bulkSSH -C/IPQoSnone unmeasured; current completed220114 usedoldsettings.
Performance gate now ALSO requires actual Game::counter57..63Hz, reconciled with
same report window/ticks; fixed scheduler alone cannot hide slowgameplay.
Harness `221342-harness-89637d859436` PASS96438/209 includes slow-actual,
missing-actual and wrong-window rejection. No weakened deadlines/checks.

**22:12 UTC historical:** physical scalar220114 verifiedall2938payloadfiles/
4209359527B, game startup next; autoobserver17824 waiting, finalizer28356.
Next actor-prefix candidate `220942-build-31b2ab6716bc` PASS86530 (1m26compile),
ABI next. This build was frozen during the earlier device run to save host CPU
time; it is NOT accepted/deployable until actualGPU and native scene parity pass.
Final CPU2204096+2, featurelint56909 and ordinary-storagelint35795 PASS, harness
220827/94363 PASS209. GPU tests/native scene remain pending untildeviceidle.

**22:09 UTC historical:** physical scalar220114 still ACTIVE26611, finalizer28356,
automated USB observer17824 waiting forclient. Prelaunch SSH delay diagnosed:
local stdin all676417B read; targetPython19385 stillpipe_wait/rchar555269/wchar0
at22:06:52 (small independentSSH probe28153 returns0 in0.4s). By22:09 mainstderr
proves execute+full dataset hashing,768/2938payloadfiles verified; no extra game.
Future bulk SSH uses -C/IPQoS=none, existingkeepalive0/deadlines/integrity intact.
SDK ssh-G confirms compressionyes/ipqosnone; firstshellfilterfailed because SDK
lacksrg, corrected withPython. Finalharness220827-d7f05bebb4cc PASS94363/209,
including strict host-key/target/deadline/option checks. Current220114 usesold
transport; do not relaunch until itends. No MTP execution daemon implemented.

Actor-prefix CPU220409 six+two PASS, featurelint56909 PASS. GPU gate now requires
explicit prefix coverage marker. Ordinary storage renderer Clippy running;
no realGPU/native image/ARM prefix build yet. Physical best23.517628; goal unmet.

**22:05 UTC historical:** scalar/vector215758 build22435 and ABI215829/41200 PASS;
native215701 image reviewed byte-identical e67953731af6fb8d..., clean log.
SD2 stage215852/93187, MTP52,329,608 B/35654 and publication220014/80993 PASS;
release bf87237e26109673c0c233b00d68a04e3ee771d0d0bca25eda41bae5453f7dcf.
Physical `220114-device-game-6e9b25e53953` ACTIVE26611, finalizer28356;
observer-attachment host17824 polls USB receipt and will run SDK observer itself.
No auxiliary startup SSH. Current script676417B, authenticated; waiting phase.
Same45s/240p/stockclock/AA+shadows+audioOFF, canonical coarseprops OFF.
Do not overlap GPU/device jobs or claim an FPS result before completion.

Next source AFTER215758 is exact actor uniform prefixes, not yet physically
measured: each marked instances/palette asset retains an additional 8192-byte
GPU uniform with complete-word bytes and zero tail; full integer texture stays
for fallback outside the prefix. Prefix marker/bytes clone together at existing
extraction boundary, GPU buffer belongs to the asset and reuses across updates/
texture resize. No registry/frame-global copy, no simulation/fidelity change.
Level and ExtraMobys constructors both mark records/palette; new actor_data WGSL
uses bindings8/9 and branches before fallback loads. Ordinary storage graph
unchanged. Normal-table uniform idea NOT implemented. CPU first220320 and final
`220409-vertex-data-native-6ec665328c39` PASS44553:6 packing/Naga tests+2pipeline.
FeatureClippy56909 PASS existingwarnings. GPU test now uses actual production
prefix helpers, all lanes/bits, range fallback, maximal addresses, shrink/tail/
resize; not executed yet because physical scalar job active. Native scene/ARM
prefix build not run. Harness pending after strict CPU expected-count update.

**21:57 UTC historical:** coarse211814 physical retry
`214446-device-game-e02081d54598` completed 23.517628 FPS (1059/45.030052s),
actual Game::counter 46.680 Hz/2102; fixed-schedule 56.562227 Hz/2547.
p50 38.533710/p95 51.034530/max2490.776917 ms. This is only ~0.7% above the
record-reader run, insufficient evidence of a useful quality/performance trade.
Canonical coarse_world_props is now FALSE; optional implementation retained.
Actual 640x480 scene reviewed intact, SHA
8d8508a0c5cdbbd015586a59087c5e71de218addaf34b4f97965814798546908.
Complete logs clean except exact known baseline. Unforced app/controller/worker0,
runtime/cgroup/loops/native menu cleanup pass. Memory observer was NOT attached:
no process RSS/system headroom/thermal sample claims. Cgroup exact peak
449388544 B (428.5703125 MiB), failcnt0, is a different measurement.
Final inventory 21:52:46: 48 files/56,334,977 B, 200 runs/63 releases/one dataset;
metadata fetched/hash-verified. Independent delayed check47522 passes three
21:57:04..08 samples: stable native12586/S/start874026, saver0, SD2 rw, sameboot,
no owned process/loop. Main24960/finalizer89881 terminal. Goal>30/correct60 unmet.

Header-free scalar/vector source passes final CPU213922, realGPU214351 and feature
Clippy73732. Native full-scene215701 running64303 with coarseprops OFF; ARM/ABI/
physical scalar candidate not yet built. Automate observer attachment on the next
run via read-only USB client receipt polling to avoid missing its window again.

**21:48 UTC historical:** samecoarse211814 retry
`214446-device-game-e02081d54598` ACTIVE24960; finalizer89881 waits. No observer
SSH openedyet: startonlyafterclient-process exists, checked viaMTP so mainSSH
gets startup alone. GameSSHInterval0 verifiedinactualprocessargv; target945s/
host960s stillbound. Authenticated; newstderrprogress provesexecute+fullhash:
21:47:56 1024/2938payloadfiles,682185217/4209359527B verified. Dataset has2939files
includingitsseparatelyvalidated684455B receipt. LocalSSHstdinposition676417/
676417B confirmsentireembeddedscriptread; no currentreason to addUSBexecution
mode or alterQoS(defaultactualclientlowdelay/throughput). Waitcurrentjob; do not
startanotherdevice/GPUworkload. No detachedUSBmode/daemonimplemented.

NextscalarCPU213922 andrealGPU
`214351-vertex-data-gpu-6ff649f394b8` PASS94838 (2realES3.2readbacks, explicit
sameextent8191shrink/partialtail/MAXaddresses/resize/MSAA). FeatureClippyrunning.
Nativefullscene/ARMnotdone, mustwaitphysicaljobends. Canonicalprofilecurrently
schema10/coarse_world_propsTRUE; ifcoarsephysicalhasnoFPSbenefit reconsiderthat
qualityflag beforefreezingnextshadercandidate. No claimofcoarsest-prop gainyet.

**21:43 UTC historical:** coarse-prop211814 still has NO physical result. Its212804
attempt neverlaunched:21:36:26 exactprocess probe finds NOtimeout945verifier,
onlyunusedobserver27780/timeout27784. Guarded cancellation31839 PASS after
recheckingno945/noownedapp; observer40532 terminal1(expectedNoClient). Exact
twoSD2cancellationfiles/744B fetched/hashverified, originalsretained. Main32650/
finalizer70537 remainfailed, allterminal. Targetmenu12832healthy/saver0/SD2rw/
sameboot, no activegame. No deletions. Rootwascreatedonlyforcancellationafter
verifier absence, with explicitfailed/noapplication receipts.

Simpler transport fix selected BEFORE implementing detachedUSB runner: longgame
SSH now ServerAliveInterval=0; originaltarget945s/host960s deadlines unchanged.
OtherSSHcommands retain10s×6keepalives/VERBOSE. Actualfailurelog identifiedearly
"server not responding" keepalivecutoff; physicalOS remainedhealthy. Addedsparse
stderr phase/progress lines whileverifyingall2939files/4.2GB, no stdoutprotocol,
integrity or FPS-check change. Harness214210 PASS49057; finalwithprogress
`214319-harness-3c61b39db0d8` PASS71378/209. No detachedUSB mode/daemon implemented;
defer unless this bounded simplerretry also fails. Next retry SAMEfrozen211814;
startobserveronlyafterclientexists(USBread-onlypoll) to avoidextraSSH duringlong
startup. New runstillneedsallnormal result/image/log/memory/inventory/menuchecks.

Nextscalar/vector read optimization: finalCPU
`213922-vertex-data-native-9cbaca771962` PASS33295(5+2), includesgenericvec4/mat
OOBguard beforeoffsetaddition so maximaladdressescannotwrapintopayload. Initial
213126 PASS retained. RealGPU gate nowrunning; nativefullscene/ARMnotrunyet.
No source changes duringcompilation. Keep physicalcoarsecandidate and thisnew
source separate; frozen211814 binary/assets unchanged. Best23.360125/>30unmet.

**21:35 UTC historical:** coarse-prop stage
`212443-deploy-stage-1f7e4f8be0d0` PASS53691, MTP52,329,380B PASS27470,
publication `212646-deploy-b67a8355d773` PASS4072; release
`a595b1fa67adb0b6136e2db1a8c390bf73d9225a7a00b6d0aa21194e2991c76a`.
Physical `212804-device-game-480a410d2f76` terminal32650 FAILtransport255:
authenticated then "Timeout, server192.0.2.11 not responding". No client
samples or hostpayload. Originalfinalizer70537 FAIL(nonexistentrun assertion).
Observer40532 maystillwait. MTProotnotfound; independentSSH21:32:29 confirms
healthy menu12832/S, sameboot/saver0/SD2rw/noownedapp/loop, MemAvailable874960KiB.
BUT stdinverifier/observer do not carry runpath inargv: must inspect timeout945
process ancestry/IObefore declaring no pending work or starting GPU/newapp.
Bounded exactprocess probe nowpending. No coarsest-prop physical result yet.

Source AFTER211814freeze: next exact shader optimization addsdata_payload_pixel
withphysicalbounds/zero-padding contract, header-free scalar/vec2/vec3 andshared
alignedrecordreads. Genericvec4/matlogical-length paths unchanged. GPUtest now
8208→8191words(sameextent, stale-tailclear)→37words+3partialbytes; count supplied
independently viaframeuniform, maximal scalar/vec2/vec3 addresses checkzero.
CPU `213126-vertex-data-native-3a4bf0c972be` PASS73338 (5+2). RealGPU/native/ARM
NOT run, and mustwaituntilphysicaltarget knownidle. No otherCargocompilation.
Possible extra genericvec4/mat overflow guards discussed butNOTimplemented.

Long SSH sessions stilltimeout despite10s×6keepalives; MTP works. Next transport
work is necessary for profiling: bounded per-job detached executor underSD2,
one smallSSHlaunch, collect completion/results overUSB; retain identical full
dataset/candidate/runtime checks and FPS/lifecycle verdicts. No persistent OS
daemon/firmware/config change. Design notimplemented yet; first confirm old
stdinverifier won't laterlaunch. Goalactive, best23.360125 stillbelow30/60.

**21:13 UTC historical:** record-reader physical retry
`205904-device-game-e94c8186ba14` completed **23.360125FPS**,1052/45.034006s,
actualcounter46.321Hz/2086 vsfixed56.579465Hz/2548. p50 38.975494/p95 50.645839/
max2476.240481ms. Steady successfulpresents24.2..24.7/s. About13% above preceding
20.716913single run, sameprofile/compiler/workload; not>30/correct60Hz.
Actual640x480scene reviewedintact, SHA9caf045010c7a4f450fc301f95ae16885a8f4c348dc4cc7517559674a7910462.
Full log audit clean exceptexactknownbaseline lines. Client/controller/worker0,
unforced runtime/cgroup/loop/menuPASS.25samples HWM576.035156MiB/min available
352.351563MiB/max73.448C (partial process/system observations, notfullbudget).
Main56390/observer39965/finalizer11933 terminal. Exact21:08:26 inventory48files/
56,335,771B,196runs/62releases/onedataset; metadatafetched/SHAverified. Post21:08:34
menu12832; delayed3samples21:09:22..26 PASS13925, same12832/S,saver0/SD2rw/noowned.
Attempted idle-observer stop refused BEFORE ANY signal because samples had begun;
guard worked, observer remainedrunning and laterended0. OneMTPclientlog snapshot
retrieved before completion; no framebuffer capture/input injected midwindow.

Current new source AFTER204808: optional schema10/17thprofileflag
coarse_world_props (currentlyFALSE for nativecontrol) prefers existing far prop
LOD only if nonempty and no more triangles than currentmedium fallback. No game/
collision/actor changes; existing runtimeculling/fog/LOD records retained. New
CPUfixturegate prop-lod-native requires explicitRC_EXTRACTED and strictnamedcounts:
`211228-prop-lod-native-6a2aa4862219` PASS96687,2profile+2prop cases. Actual Veldin
12classes reduced, resident classtriangletotal19040→15918, everyselectedclassnonempty;
this is NOT visible/per-frame triangle count or speed claim. Initial quickcommand
96214 FAIL because forwarded--features reachedlibtest; preserved, no tests passed.
Feature-awarelane corrects invocation (no weakened checks). FeatureClippy97547PASS
existingwarnings; harness `211439-harness-e2f8d69e8216` PASS24822/209cases.
NativeOFFcontrol `211451-vertex-data-render-9094d1d4896d` PASS46802: cleanlog/
realES3.2/zeroSSBO/reviewedframe180 exacte67953731af6fb8dfc6043dbe557d09a1a2a13334d9eb49b58a7c1c4f1858333.
Profilecoarse_world_props nowTRUE (schema10/17keys). NativeON
`211646-vertex-data-render-11df795d8ad3` PASS94220, samebinarySHA
2c7a8e61482ca2aa6f5303957fe6739854edec93754583c2b7180cdb72ac7258 andexactlyone
profileflagdifference. Bothactualimages reviewed; **0changedpixels** atframe180,
NOT evidence for closer views. Native baked vertices251720→199211 (~21%lower),
35batches unchanged. quality-comparison.json recordsPillowmetrics; initialNumPy
attempt failedmissingmodule, no installs; correctedusinginstalledPillow.
OrdinaryARM `211814-build-abf593ab3e9e` PASS72871, ABI
`212219-abi-b01a7442d3a5` PASS73179. No implementation edits after211814freeze.
Next stage/MTP/pub/device; noactiveGPU orphysicalworkload. Inspect actual gameplay
image before acceptingqualitytradeoff. No physical coarsest-prop speed claimyet.
Goalactive; best23.360125, >30/60stillunmet.

Potential next substantial optimization, NOT IMPLEMENTED: keep the existing
integer-texture bone palette fallback but bind a bounded uniform window for the
dominant actor's matrices (128matrices+16-byte base/count header=8208B, below
requested16KiB UBOlimit). Moby/metal read_palette uses uniform only inside that
span, otherwise existing exacttexture reads. Preserve animation/mesh/lighting.
Prefer per-source palette metadata on VertexDataBuffer, cloned at extraction;
GpuVertexData::Texture owns/reuses its extra fixed-sizeuniform, no globalowner
cache. Add optional window-binding arm to materialmacro (binding8), twoMoby
shaders. Both real palette constructors must markmetadata: level MobyRender and
ExtraMobys::new (scene/menu/travel). MobyAnim has instances.base/slots/visible
and classes' o_class; choose visible hero/class0 range or largest<=128, validate
sourcebytes andbounds. ExtraMobys records have RECORD_SIZE=208/miscbase at192;
choose largest valid contiguous palette range from distinct record bases, not
an unverified first128 assumption. ProfileOFF uses count0 fallback; ordinary
storage renderer unchanged. CPUtests must preserve clone metadata/independent
bytes and packing/range bounds; realGPUreadbacks must cover base/count changes,
sameallocation update, resize and count0/outside-window fallback; native OFF
exactimage thenON image/ARM/device required. Watch actual UBOstage limits,
uniformlayout/minbinding, all source constructors, asset lifetimes and stale
bindgroups onresize. This is an audited design idea, not code or speed evidence.

**21:02 UTC historical:** record-reader candidate204808/ABI205023/stage205054/
pub205146 allPASS; full IDs and native/CPU/GPU evidence below. First physical
attempt `205248-device-game-c268e7a1fddf` terminal gamehandle93109,
FAILbeforelaunch: platforminspection SSH255, no datasetverify/app/root created.
Observer86260 stoppednaturally after a guarded SD2 cancellation marker; original
finalizer92462 fails because the nonexistent game directory is not an inventory.
All failures preserved. Cancellation script had literal trailingescapes; corrected
canonical JSON while preserving originals as*.invalid-escaped.raw. Exact four
SD2files/1749B fetched/hashverified by verify-cancellation.py; no app/FPS claim.
Independent20:56:20 menu23789/S, sameboot/saver0/SD2rw/noownedresources.

SSH orchestration ONLY (game/binary/assets unchanged): main.ssh_argv now uses
10s×6 keepalives instead of3s×2, VERBOSE diagnostics; separate operation deadlines
and strict enrolled-hostkey checks unchanged. Harness
`205823-harness-02aa6ab8f1d2` PASS69401/209tests. No ARMrebuild needed for this
host transport change; no game/renderer edit after204808freeze.

Retry `205904-device-game-e94c8186ba14` ACTIVE56390; observer39965/finalizer11933.
Same exact candidate/release/runtime/dataset and45s/240p/AA+shadows+audioOFF/
defaultthreads/stockgovernors. Platforminspection nowPASS451015B, device request
issued andmainSSHauthenticated. Full-byte dataset gate inprogress; noFPSyet.
Observer now waits for host device-request before opening targetSSH, so a failed
hostpreflight does not leave it waiting. All helper files unique perrun. One
auxiliary20s status probe timedout; main/observer stillactive. NootherCargo/GPUjob.
Do not claim physical record-reader gain before actual result/image/logaudit/
actualGamecounter/memorysamples/exactinventory/delayed stablemenu check.
Potential next quality experiment ONLY if justified: coarsest existing retail
prop LOD (current baked minimum prefers medium). Not implemented; preserve
fallback classes, culling/gameplay and compare actual images before acceptance.

**20:44 UTC historical:** physical upload-pool run
`203140-device-game-ecd312d8c176` terminal speedFAIL only: **20.716913FPS**,933/
45.035667s, steady22.0..22.9 successful presents/s; actualcounter41.145Hz/1853,
fixed55.600376Hz/2504. New highest single-run number, NOT repeatable gain proof
or>30/correct60Hz. p50 43.506864/p95 56.371597/max3209.852936ms. Pool works:
596..598reuses/0new/60frames,993744retained bytes/8entries. Image640x480 reviewed
intact; SHA d509122b14a14c5ff36e762e56af1a279b66d368151d8e3a5a50d32cdb98cb66.
Client/controller/worker exit0/unforced, runtime/cgroup/loop cleanupPASS; full
client/server log audit clean except exact established baseline messages.
Observer retry2(38796) PASS25samples: HWM593.949219MiB/min available325.957031MiB/
max72.8C. Initial13932/retry28303 SSH255 preserved, no samples. Main24266 and
finalizer75735 terminal. Final20:39:12 exact48SD2files/56,326,201B;192runs/
61shared releases/one dataset, all metadata fetched/SHAverified. Independent
post20:39:19 clean menu23789; delayed3samples20:42:12..16 PASS20539, same23789/S,
bootb201f2b4/saver0/SD2rw/no ownedprocess/loop. Earlier190433automatic failure
staysfailed; this new run returns and stayshealthy. No deletion/commit.

Current source AFTER191929: record shader helpers avoid repeated byte-count
header texel reads for aligned vec4s/matrices, preserve explicit physicalbounds;
unaligned reads retain originalgeneralhelper. Packing clears only incomplete
u32tail (unobservable to existingwordreaders), originalbytecountheader unchanged.
Actor/metal/terrain/prop/shrub/billboard vec4/matrix consumers switched; scalar/
vec2/vec3 and logical arraylengths unchanged. CPU packing asserts alignedreads
against independentlogicalwords inclpartialbytes/zero-padding; GPU test exercises
newreaders and unalignedfallback, physicalOOB, partialtail, update+resize/MSAA.
No fidelitytradeoff or physicalgain claimed yet. FocusedCPU
`204426-vertex-data-native-8247227d28eb` PASS8678 (5packing+2pipeline);
realES3.2 `204506-vertex-data-gpu-fdf45ce47336` PASS78519,2GPUcases including
newreaders/partialbyte-tail/update/resize/MSAA. Full native
`204534-vertex-data-render-a09ec3bc964a` PASS91711: genuineES3.2/zeroSSBO,
frame180/cleanlog/reviewedimage byte-identicale67953731af6fb8dfc6043dbe557d09a1a2a13334d9eb49b58a7c1c4f1858333.
Feature-enabled workspace/alltargets Clippy27150 PASS existingwarnings only.
Ordinary ARM `204808-build-dc8d89a84dd6` PASS37403 (1m28scompile), exactactualSDK image
f2aedb2030ac03e82d9d5a8d870e361bf39e08db0fec18116df03cf6c7def82d independently
inspected. No implementation edits afterfreeze. ABI
`205023-abi-e610d1e26beb` PASS55943. Stage
`205054-deploy-stage-9b5ab5f442f6` PASS69570; MTP52,321,719B PASS61895;
release `4c36940200cb58e8b6d6db5864e72bbe72b873f18fbccecfc77363380e79aa31`.
Publication `205146-deploy-55f64ea4d8f4` PASS78545. Physical
`205248-device-game-c268e7a1fddf` ACTIVE93109, observer86260/finalizer92462.
Same45s/240p/AA+shadows+audioOFF/defaultthreads/stockgovernors, originalruntime
060813/VM061216/dataset213033. Observer starts with40shandshake/10s6keepalive/
verboseSSH (same successful retry2policy from203140); auxiliaryconnection
authenticated20:53, stillactive20:54/no samples whilefull4.2GBintegritygate runs.
Finalizer includesexactcurrentrun+stage+pub+release and waitsnonemptyresult.
No otherGPU/Cargojob; no implementation edits after204808freeze. NeedactualFPS/
actualGamecounter, actualimage/logaudit, samplebounds andallcleanup/exactinventory/
delayedmenucheck beforeclaims. No physical record-reader result yet.
No physical record-reader gain claim yet.
Full gitdiffcheck currently flags nested vendor/gles.patch contextblank whitespace
(pre-existing in this continuation); no HALsource or vendorpatch edits made here.

**20:30 UTC historical resume:** SSH works at192.0.2.11.
Read-only three-sample check20:30:14..18 verifies new boot
`b201f2b4-5d55-44c6-b6dd-86fd2f981475`, stable native menu2967/S,
saver0, realSD2 rw, no owned process/loop; MemAvailable872288KiB atlastsample.
Host recovery receipts `190433-device-game-57b738b38db1/reconnect-202945.*` PASS.
This is manual reboot recovery, not repaired automatic acceptance for190433.
User resumes performance work; fresh blocked audit starts at0, previous access
block resolved. Ready191929 upload-pool candidate stage
`202945-deploy-stage-f26ca0a0b982` PASS; release
`f155a8ec793d6253e7ef582bde530f2c829cba02fda202b8f7ad254301333d94`.
MTP first attempt reports unmounted after reboot; explicit GIO remount succeeds.
Verified52,323,198B USB transfer PASS; publication
`203109-deploy-4c3ff8818e9e` PASS. Physical
`203140-device-game-ecd312d8c176` ACTIVE24266: same45s/240p/AA+shadows+audioOFF/
stock governors. Finalizer75735 waits for nonempty result. Observer13932 and
unique retry28303 exit255 with no stderr/no samples; failures preserved. Unique
observer retry2 session38796 uses40s handshake,10s/6 keepalives and verboseSSH;
waiting for client startup. Read-only independent SSH checks203338/203450 pass,
native menu2967/S still active; game integrity gate not yet past. No implementation
edits/new build. Best20.603198FPS remains belowgoal; continue physical test.

**19:27 UTC historical handoff (older active jobs below are historical):**
Update19:37: third consecutive goal turn with the same target-access blocker.
Previous turn made no further FPS progress; it exhausted local hostname discovery.
Fresh SSH probe58076 is terminal255, connection refused at192.0.2.11:22. MTP
still exposesSD1/SD2, but this does not provide remote execution or boot/menu proof.
All owned build/test jobs are terminal, and the next candidate's required local
checks already pass. No justified remaining local change can replace the pending
physical measurement. Required Wi-Fi/SSH/current-IP question remains unanswered.
Goal is being marked **blocked on device access**, not complete or paused; >30FPS
is still unmet (best20.603198FPS). On user reconnect/resume, recheck new boot ID,
stable native menu, SD2 rw and owned-resource state, then stage/deploy191929 and
measure it. Treat that resumed run as a fresh blocked audit if access still fails.

Update19:36, second consecutive goal turn with the post-reboot SSH blocker:
previous turn made implementation/validation progress. Fresh SSH probe45864
terminal255/connection refused. MTP still listsSD1/SD2. Pinned firmware hostname
is muos; local lookups muos.local63361 and muos48030 both terminal2/no address.
Re-read build191929/ABI192322/GPU191155/native191433 results: allPASS/no errors.
No running workload or newly justified local edits. Required user Wi-Fi/SSH/IP
question remains pending; do not stage/publish/launch without recovered access.
Goal remains active; if the same genuine access blocker remains for a third
consecutive goal turn and no meaningful progress is available, mark blocked per
goal policy. Physical>30 remains unproven. Do not restart/rebuild completed jobs.

Update19:34: next upload-pool ARM191929 and ABI192322 PASS; harness
`193304-harness-6bf80e354ef0` PASS89600. Diffcheck clean. ALL CPU/GPU jobs terminal.
MTP remounted successfully19:30:37; SD1/SD2 exposed and exact190433 SD2 evidence
directory readable. SSH to192.0.2.11:22 refuses connections (19:28 and19:30);
new boot ID/stable UI still unverified. Optional physical-screen question and
required Wi-Fi/SSH/current-IP question are pending. New candidate is ready but
NOT staged/published/measured. No implementation edits after191929 freeze.
Current external block is target SSH access after reboot, first goal turn with
this condition; keep goal active unless the documented3-consecutive-turn blocked
threshold is later met. Do not substitute host/QEMU FPS for physical acceptance.

Controlled normal reboot requested19:26:48 from boot
`5b6cd7a8-207f-4767-835b-974cc11eca41`; NOT yet verified recovered. No game/UI/
owned loop active at request; exact source/receipts under190433. Initial reboot
guard refused stock unionfs/muhotkey services (no reboot); unique retry whitelists
only the two exact stock unionfs argv/cwd/exe and checks actual mux UI/active apps.
Retry27875 terminal0/requestedtrue. Need new boot ID, stable native menu, SD2 rw,
saver0 and no owned resources before any new device launch. Optional user screen
observation question pending. Do not request sandbox permission in chat; escalation
auto-review works. No active CPU/GPU job. Goal ACTIVE; best20.603198FPS, not>30/60.

View-cache ordinary ARM185837 PASS (2m15s), ABI190129 PASS, stage190231-d595bafe4306
PASS, MTP52,319,904B PASS, pub190312-74439101e984 PASS; release
`397b4941b9553d14e59a77e9a662362b90f0b2ee247aa0e9bd0acdaf0619adb3`.
Physical `190433-device-game-57b738b38db1`:19.947311FPS/898/45.018599s,
steady21.5–21.8/s. Actualcounter39.606Hz/1783; fixed55.532603Hz/2500. p50 45.539972/
p95 58.588028/max3242.199357ms. Cache works:0 creations/120reuses/60frames,
one livekey; prepare-view body0.114msCPU. NO overall gain. Compiler differs from
previous LTO control, so don't attribute aggregate difference solely to cache.
Actual640×480 PNG reviewed intact; no client/shader errors, application/controller
exit0/unforced and owned resources clean.25 samples HWM593.230469MiB/min available
334.589844MiB/max72.395C. Game56829/observer42213 terminal. Original finalizer87716
FAIL: late native frontend absent after initially recorded ready24440/R under
framework2157/start1242. All metadata fetched/SHAverified before assertion.
Fresh20-s recheck39035 FAIL, no UI or owned resources. Guarded stock appmenu+
safe_quit recovery25317 starts29686/D thenR but it exits; failed receipts retained
on SD2. No UI kill, firmware edit or replacement launch loop.

Kernel logs show1.17MiB contiguous-display allocation failures at both UI starts;
cause/ownership not established. Idle pre-reboot MemAvailable844228KiB and
CmaFree62396KiB/CmaTotal65536KiB: NOT ordinary RAM exhaustion proof. Bounded
DMA metadata/kernel snapshot in cma-before-reboot.json. Final pre-reboot inventory
29326 PASS data collection only:19:22:44, **50files/56,327,987B**,189runs/60releases/
one dataset. Includes both menu-recovery JSONs, all metadata SHAverified under
inventory-metadata-before-reboot; native menu absence remains failure. SD2~2.5GB
free. No deletions. All task files stay underSD2/rerac; native IPC only exception.

Current source AFTER185837: bounded process-wide upload byte pool (2MiB capacity,
8entries, >=16KiB); reuse extraction-clone and packed-texture allocations only,
no GPU handles or stale owners. Custom VertexDataBuffer::clone explicitly copies
all four upstream fields with independent data; MAIN_WORLD ownership unchanged.
IMPORTANT corrected false premise: vendor/bevy-render/src/render_asset.rs calls
take_gpu_data ONLY for RENDER_WORLD-only assets; BOTH-world assets already clone
and retain CPU bytes. Initial unused retention change REMOVED. Original read-only
move semantics stay intact. GPU test now matches actual dispatch, mutates source
after clone to prove frozen upload independence, checks exact words/dynamic update/
resize/MSAA; CPU pool test proves reuse/capacity and metadata/clone independence.
Instrumentation reports reuse/new allocations/retained capacity per60perf frames.
Asset-write replacement copies use same pool only in vertex-data feature.

FinalCPU `191316-vertex-data-native-65197afaf4c8` PASS5packing/pool/name/shader+
2pipeline/inputorder. Prior190758 and190915 CPU passes kept; former included unused
retention code, corrected beforeGPU. FeatureClippy23499 PASS existingwarnings.
GPU `191155-vertex-data-gpu-430a163b7a1a` PASS2realES3.2 cases; native
`191433-vertex-data-render-4fdd5bbb4ec4` PASS/cleanlog/frame180/zeroSSBO, reviewed PNG
exacte67953731af6fb8dfc6043dbe557d09a1a2a13334d9eb49b58a7c1c4f1858333.
Ordinary ARM `191929-build-a7f5b56e4cb9` PASS86034; ABI
`192322-abi-6f19312fa9c1` PASS33496. All terminal. No implementation edits after
191929 freeze; only docs/ignored helpers. Next stage/MTP/publish/device-pool FPS
AFTER UI recovery; no physical allocation-pool gain or memory claim yet.

**18:59 UTC historical handoff:**
Physical `184955-device-game-39e4b94d1644` finished: **20.213406 FPS**, 910 frames
in45.019627s, steady successful presents21.4–21.9/s. **No end-to-end gain** over
20.603198 best. Actual counter40.138Hz/1807 vs fixed55.642398Hz/2505; speed goal
still fails. p50 45.656723/p95 55.82592/max3176.614156ms. World-index body falls
1.933→1.244ms and idle menu work disappears; late post-stage CPU14.059→12.087ms,
but rendering remains costly (prepare meshes3.685/resources3.653/bind groups1.874/
encode7.773/driver13.866ms CPU). Same workload/stock clocks; no quality change.
Actual640×480 PNG reviewed intact; client log clean, all unforced runtime/memory/
loop/menu gatesPASS.25 observer samples: processHWM569.984375MiB, minimum available
333.746094MiB, maximum71.342C. Final18:56:13 exact48files/56,319,085B,186runs/
59releases/one dataset; metadata fetched/SHAverified. Post18:56:18 menu13918,
saver0/SD2rw/no owned processes/loops. Game37567/observer27937/finalizer82918 terminal.

Current working change AFTER184100: cache GL mesh-view binding groups across
frames/views using ALL three layout descriptors plus native wgpu Buffer identity,
offset and size for view/global bindings; dynamic offsets still per-view. A small
Vec of current-view keys avoids mutable map keys; unused entries removed each
frame. No dummy-resource policy, shader, gameplay, quality or profile changes.
Adds sparse creation/reuse counters and prepare-view body timings for performance
runs. Initial Clippy failed using Bevy Buffer.id on raw wgpu::Buffer; corrected
using wgpu's documented identity Eq (local29.0.4 source inspected). Retry exposed
mutable-key lint; replaced HashMap/HashSet with current-view Vec, no suppression.
Final Clippy86504 PASS existingwarnings only. CPU-only native prebuild98093 PASS.
Native `185714-vertex-data-render-9b31e43052f7` PASS genuineES3.2/zeroSSBO/frame180,
clean log, PNG visually reviewed/exact prior e67953731af6fb8d... . All GPU jobs ended.

Ordinary ARM release `185837-build-2d9837fdc429` ACTIVE77044, archive frozen;
NO implementation edits duringcompile. Explicitly omit Thin LTO for faster
optimization cycles: the compiler-only comparison gave only~0.3FPS and the last
LTO build took6m44s. Retain BOTH configurations and all prior artifacts. This new
candidate changes CPU fixes/view cache AND compiler versus184100; don't claim an
isolated cache FPS gain. Compare aggregate against ordinary175039 baseline too,
and use new cache counters/body times. No new physical deployment/run until ARM
build+ABI. Goal ACTIVE >30 firstmilestone/60 target; best20.603198/correct time unmet.

**18:42 UTC historical handoff:**
Update 18:50: ARM184100 PASS (6m44s compile), ABI184811-c077cc7fb87a PASS,
stage184851-de3a47a52d32 PASS, MTP39,924,310 B PASS, publication184924-e731976b5c5b
PASS. Release `4c2d48b6cc3682c4c6556e5d415a122462248ad54b70185192ccde940e26d589`.
Physical `184955-device-game-39e4b94d1644` ACTIVE: game37567, observer27937,
finalizer82918. Both auxiliary SSH helpers use40s timeout from outset. Same45s/
240p/AA+shadows+audioOFF/defaultthreads/stock governors/schema9 profile; no extra
perf sampler, whole clocksOFF. User asked to leave controls untouched. No FPS
gain claim until run finishes; actual image/memory/simulation/final inventory
still required. No native GPU or new deployment until it finishes.

ARM build `20261018T184100Z-build-2adee91c211e` ACTIVE, handle 35266; archive
frozen, explicit Thin LTO/codegen-units 1/opt-level 3. No implementation edits
during compilation. No active GPU/device run. Best physical remains 20.603198
FPS, actual simulation 40.962 Hz; >30/60 FPS and correct speed unmet.

CPU changes below now validated: `handheld-narrow-copy-menu-retry-20261018.log`
PASS 1061 workspace unit tests, 104 affected format/world/UI fixture cases and
the unchanged NO_IDLE hero digest. Original missing-Debug compile failure kept.
ARM `183416-cpu-50c011ad8472` PASS all 153 rc-formats tests, including 3,097,152
wide-reference arithmetic pairs; selected library only, not a fresh full CPU gate.
Native `183705-vertex-data-render-e9ea9bc8469d` PASS genuine ES 3.2/zero SSBO,
frame 180, log clean, PNG visually reviewed and byte-identical to coarse-fade
control `e67953731af6fb8dfc6043dbe557d09a1a2a13334d9eb49b58a7c1c4f1858333`.
It also includes offscreen world-index work avoidance: collect visibility over
ALL entities sharing each mesh, skip group tests only when none is seen by ANY
camera, retain source selections/published indices for reappearance. Camera
forward/detail factor hoisted out of group loop. After native validation, only
two existing optional resources were grouped into one system parameter tuple to
fix an argument-count lint; no body behavior change. Final feature Clippy25262
PASS existing warnings only; diffcheck clean. ABI/stage/publication/device FPS,
actual simulation, memory, image and exact final SD2 inventories still pending.

**18:25 UTC historical handoff:**
Thin LTO build `180150-build-fb4af952fcd5`, ABI `181332`, stage `181410`,
MTP transfer (39,932,137 bytes) and publication `181529` passed. Release:
`0e1348a555a2156d19e9de639fd84bee267a0fbce9db18315644f60e1c9cc754`.
Product code/assets/Cargo manifests match normal `174642`; only compiler options
changed. ARM binary 139,567,408 bytes versus 207,901,008; size is not FPS evidence.
Physical `181621-device-game-fc784bbd339e` finished: **20.603198 FPS**, 928 frames
in 45.041552 seconds, steady successful presents 22.7–22.9/s. Actual Game counter
40.962 Hz (1845 ticks), fixed schedule 55.548708 Hz (2502). p50 43.462881 ms,
p95 57.194065, max 3268.542278 at scene end. >30 FPS/correct time still unmet.
Actual 640×480 PNG reviewed intact; runtime, memory, loop and menu gates pass.
Observer 16223 passed, 25 samples: process HWM 571.378906 MiB, minimum available
331.9375 MiB, maximum 72.638 C. Not full-stack accounting. Finalizer 55926 passed:
18:22:01 exact 48-file/56,318,501-byte inventory, 183 runs/58 releases/one dataset;
metadata fetched and SHA verified. Independent 18:22:06 check: native menu 21450,
saver 0, SD2 rw, no owned processes/loops. All three handles terminal.

Working changes after this candidate: narrow exact PS2 integer arithmetic (32-bit
half-ULP aligned adder/packer, unchanged rounding/overflow/flush behavior) with
wide-reference differential test; skip repeated hidden menu-preview work after
the first closing frame (explicit prior-widget state also handles empty preview
classes). Collision snapshots now pack collision fields/animation in one pass,
without a duplicate class vector, and reuse one dropped allocation per Services
pool. Spare capacity capped at 2 MiB; no old poses/classes retained, live scenes
never reused. Unit test covers independent simultaneous views, exact records,
allocation reuse and size bound; real Novalis test covers snapshot-pose ownership
after reuse. Arithmetic differential test PASS over 3,097,152 operand pairs.
Initial broader run 81100 failed missing Debug derive (preserved log); fixed.
Retry 90166 compiling shared/formats/world/ui job; no source edits during it.
No active GPU/device job. Changes not fully validated; no speed claim. Continue
CPU/native/ARM validation and physical measurement. Goal active.

**18:01 UTC historical handoff:**
Update18:04: ThinLTO180150-build-fb4af952fcd5 ACTIVE57348; sourcefreeze complete,
build-command.json confirms lto="thin"/codegen-units1/optlevel3 in BOTH arguments
and nested-build environment, targetCPUcortex-a53 unchanged. Full dependency
recompile progressing. FeatureClippy24436 PASSexistingwarnings, diffcheckclean.
No implementation edits duringbuild, no activeGPU/device job. Expected extra
compile/link time; do not interrupt usercontainers or discard ordinary caches.
Physical175039 terminal speedFAIL:20.299656FPS/914frames/45.025394s, steady22.1/s,
fixed-schedule55.635271Hz/2505ticks, actualGame::counter40.333Hz/1816ticks.
p50 44.154716/p95 58.260908/max3165.79227ms late scene-end stall. Actual640x480
image viewed/intact. All unforced runtime/memory/loop/menu gatesPASS. Original
observer99497 FAIL255/bannerhandshake timeout, retained. Unique read-onlyretry
55563 uses40secondtimeout PASS25samples: HWM594.523438MiB/min available331.648438/
max71.666C. Final17:57:04 inventory48files/56,318,721B,180runs/57releases/one
dataset; metadata fetched/hashverified. Post17:57:13 menu3244/saver0/SD2rw/no
ownedloops/processes. Alljobhandles terminal. Newbest20.299656FPS; >30/60 and
correctactualsimulation unmet. Whole clocksOFF, no perf-event sampler; coarse1.

Working source AFTER174642 adds explicit build-only --thin-lto compiler option:
ThinLTO/codegen-units1/optlevel3 only in selected nested ARMbuild, argv/environment
recorded and candidate build-info optimizationmetadata. No global Cargo profile,
sourcegraphics/gameplay/quality/runtime changes. Normal build defaults preserved.
Harness180013-harness-1e01dee3d12f PASS209. FeatureClippy24436 inprogress then
freeze --vertex-data-textures --thin-lto. Expected full dependency rebuild;
preserve all caches/candidates; no implementation edits duringcompile. No active
CPU/GPU/device exceptClippy. ABI/physical measurement needed before anygainclaim.

**17:52 UTC historical handoff:**
Optimized ARM174642-build-81dd0ccd167e PASS, ABI174839 PASS, stage174903 PASS,
MTP52,247,413B PASS, publication174949 PASS; immutable release
250c62fa32e9992965fd04ab202766fdfa0ca3cb0fae913f421bd77655e84d07.
Physical175039-device-game-44f7f086b5ab ACTIVE: game83876/observer99497/
finalizer72096. Same45s/240p/AA+shadows+audioOFF/defaultthreads/stockgovernors;
schema9/coarsefades1/wholeSystem0. No perf-event sampler. User asked to leave
controls untouched for this fixed-camera comparison; prior171657 confirmed
interactive/physicalcontrols evidence stays separate. CPUfixes+fidelitytradeoff
have passed pairednative/test/lint; NO FPSgainclaim untildevicefinishes.
Latestguards8 PASS, loghandheld-shadow-pose-fade-guards-20261018.log. No active
CPU compilation; no nativeGPU/newdeploy untilphysicalruncomplete. Source
unchanged after174642 freeze exceptdocs/ignoredhelpers. Need actualimage/FPS/
actualsimulation/memory/lifecycle/exactSD2finalinventory. Best19.737373FPS, goal
>30firstmilestone/60target/correctsimulation unmet. If>30FPS but45s fixedHz
fails only late3.2sstall, a longer sustained90s same-workload run includes that
stall and may establish time; don't discardframes or weakenchecker (57..63Hz).

**17:47 UTC historical handoff:**
CPU/shadow/cache/coarsefade changes below now CPU/lint/nativevalidated. Native
OFFcontrol173907 PASS genuineES3.2/zeroSSBO, visuallyreviewed/byteidentical
enabledec8c6fc6; unchanged rendering from cache/shadowCPUfixes proven atframe180.
Profile RESTORED coarse_actor_fades=true/whole_system_timings=false/schema9.
NativeON174504-vertex-data-render-d981172f0242 PASS, imagee67953731af6fb8d...
visuallyreviewed/intact; comparedOFF:1426/307200pixelschanged,846over16,max123,
meanmaxRGB0.132148/255. Deliberate distance-fade quality reduction, NOT parity.
Report174504/coarse-fade-image-comparison.json, productsourcechangesONLYcfg;
otherdifferenceshandoff/workflowdocs. No shader/runtimequality changes hidden.
FeatureClippy final88149 PASSexistingwarnings, targeted59476 PASS, fullunitjob
6863 PASS. Posecache test520frames exactbytes/equivalence+snapshot/mod exclusions
and1MiB/512entrybounds. No activeCPU/GPU/devicejob; ARMfreeze next. No FPS claim
yet. Bestcontrolled19.737373FPS, >30/60target/correctactualsimulation unmet.

**17:37 UTC historical handoff:**
Update17:40: featureClippy final88149 PASS(existing warnings only), diffcheck
clean. NativeOFFcontrol173907-vertex-data-render-b8f2cc40e4d2 ACTIVE39993;
source freeze complete, releaseBevydebug-name feature recompiling. Current
tracked profile TEMPORARILY coarse_actor_fades=false/schema9/whole0 for this
control. MUSTrestoretrue before enablednative/ARM. No implementation edits
duringcompilation, no physicaldevice/GPU job apartfromthisnativecontrol.
Goal/bestperformance unchanged; no performance claim for these fixes yet.
User confirmed17:38: **I used the controls** in171657. Human-observation.json
records actual physical interaction/live gameplay; fixed-camera comparison is
invalid for this run. Does not complete all button/axis/control acceptance.
Named diagnostic171657 terminal speedFAIL:16.991212FPS/765frames/45.023273s,
fixed-schedule55.526838Hz/2500ticks, actualGame::counter33.716Hz/1518ticks;
p50 53.315963/p95 66.56655/max3181.178287ms. User reports seeing gameplay;
actual640x480 capture viewed shows Ratchet firing/moved camera/help popup.
Treat as INTERACTIVE, not comparable to fixed-camera baseline; optional text
question about physical controls pending.639wrapped systems with actual names,
including main/fixed/Extract, diagnostic clock overhead. All unforced runtime/
menu/memory/loop gatesPASS.25samples HWM591.300781MiB/min available323.847656MiB/
max72.152C. Originalfinalizer47329 FAIL because client.log2,103,316B exceeds
2MiB metadata bound. First wrapperretry FAIL beforedevicecall due accidental
prior-path replacement (retained). Standalone boundedinventory recovery33555
PASS: only knownclient.log cap4MiB, others2MiB, allSHAverified. Final17:26:18
48files/58,374,630B,177runs/56releases/one dataset; recoveredmetadataunder
inventory-metadata-recovery. Post17:26:27 menu11309/saver0/SD2rw/noownedresources.
Alljobhandles terminal, no activephysical/nativeGPU. Bestcontrolled19.737373FPS.

Working source AFTER170847: shadow_tick returns early when ShadowSettingsOFF;
slabs/directions/mode0x400 only consumed by shadowcollection (audited game/render
readers), counter remains stale to force refresh on reenable. Bounded immutable
palette cache:1MiB payload/512entries max, level-resource lifetime, per-frameArc
sharing, keyclass/seqA+B/frameA+B/tbits. Snapshot or modifier poses NEVER reused
across frames. RealRatchet test compares uncached bytes/changedflags over520
frames incl live snapshots/modifiers/visibility/eviction; allocationreuse proven.
CPUtest82383 PASS. Unfiltered enginejob6863 PASS (101engine+workspaceunits,
existing4ignored). Then coarsefade additionally preservesglow; targeted59476
PASS. FeatureClippy running. No perf/GPU claim yet.

Profile now schema9/16keys:whole_system_timings=false,coarse_actor_fades=true.
New deliberate quality tradeoff makes ordinary opaque distance-fading actors
fullyopaque until their ORIGINAL draw cutoff, avoiding extra blendedpasses;
keepsLOD/culling unchanged and preserves rawalpha!=128, mode8/0x10/0x200 effects.
Skips eagerfadinggroups (still lazy-created if explicit blending requires them).
Unit sweepsnear/far/frustum/LOD and explicit blend/glow cases. Next native OFF
control should equaloldenabledec8c6fc6, then ON image-review/metrics, ARM/ABI/
physical. May temporarilytoggleprofilefalse for frozencontrol; restoretrue
before enabledcandidate. No implementation edits whileClippy/buildcompiles.
Goal ACTIVE >30firstmilestone/60target, actualcorrectsimulation still unmet.

**17:19 UTC historical handoff:**
Corrected named ARM170847-build-03f1cf31150c PASS (5m36s changedBevyfeature
rebuild), ABI171535 PASS, stage171547 PASS, MTP52,229,244B PASS,
publication171629 PASS, release32360642ab53c57c7f4b36ad3ca6d61d6b0da11f27af0e84f01ac6e4d99c384a.
Physical171657-device-game-8f12e4f1ba63 ACTIVE: game79965/observer79110/
finalizer47329, same45s/240p/defaultthreads/stock governors/schema8withwhole1.
No extra perf-event sampler, all-main/fixed/Extract whole-clock diagnostic.
Actual observer handle polled17:18 stillactive/noerror; logempty while dataset
verification waits is expected but keep checking actualhandles. No GPU/native
render/newdeploy until complete; no activeCPU compilation. Source unchanged
since170847 exceptdocs/ignoredhelpers. Need named topCPU groups then measured
fixes; don't assume aggregateplaceholder165258 identified specific systems.
Stored functions whole_system_probe/diagnostic_startup_probe updated to171657;
their host strings are rawPython for podman python -c, proper shellquote needed.
Best physical19.737373FPS, >30firstmilestone/60target/correctsimulation unmet.
Observation from164327 log: late3.2s stall coincides with opening scene ending
after842frames and control returning to gameplay. Pipeline/lazy-load cause is
an inference, not a measured stack. Don't discard this stall or change warmup
to hide it. Actualcounter excludes intentional pauses; audit unpaused gameplay.

**17:09 UTC historical handoff:**
Update17:14: finalfeatureClippy95671 PASS(existing warnings only). Corrected
ARM170847-build-03f1cf31150c ACTIVE43602; source freeze complete, Bevy feature
recompile now reached engine compilation. No implementation changes during
build. ABI/stage/MTP/publication/device diagnostic still pending. No GPU work.
Corrected named diagnostic CPU170112 ran4testsPASS incl real-name assertion,
but laneFAIL because old harness expected exactly3. Updated strict inventory
to require all4names/count, no relaxed errors. Retry170558-vertex-data-native-
207a0f833bc1 PASS4packing/name/shader+2pipeline/inputorder cases. No GPU used.
Initial SDK harness170625 FAIL205/one nativeCCsetup error; correct development
container170758-harness-ec9b42f987d8 PASS209/no failures/errors. Preserve both.
Targeted whole-system access/conditions/deferred semantic test94831 PASS;
reporthandheld-debug-names-semantics-20261018.log. Initial featureClippy PASS
with one new drop_non_drop warning; fixed by removing unnecessary explicitdrop
(NLL ends borrow). FinalfeatureClippy95671 ACTIVE. Source/name metadata and
all-main/Extract timing changes described below; schema8/whole_system_timings1.
After final lint, freeze correctedARM; current no physical/nativeGPU job.
Best actual19.737373FPS, >30firstmilestone/60target/correctsimulation unmet.

**17:02 UTC historical handoff:**
First whole-system diagnostic165258 terminal FAIL speed only:19.389776FPS/
873frames/45.023728s, fixed-schedule55.637329Hz/2505ticks, actualGame::counter
38.513Hz/1734ticks. p50 46.945949/p95 58.312898/max3178.633236ms shaderstall.
Actual640x480 image viewed intact; all unforced runtime/lifecycle/memory/loop/
menu gatesPASS.25samples HWM594.808594MiB/min available329.011719MiB/
max72.395C. Final16:59:00 inventory48files/56,316,806B,174runs/55releases/
one dataset; metadata fetched/hash-verified. Post16:59:07 menu25722/saver0/
realSD2rw/no owned loops/processes. All three handles terminal, no activeGPU.
Best unwrapped19.737373FPS, goal>30/60 and actualcorrectsimulation unmet.

IMPORTANT diagnostic flaw: Bevy release DebugName strips names by default.
Frozen165258 reports248wrapped systems, but all share "<Enable the debug
feature to see the name>" and merge by schedule. Its aggregate wholeCPU times
are valid; NO individual-system attribution. Working source correction adds
optional pinned bevy_utils/debug dependency ONLY on vertex-data feature (not
broader bevy/debug/GPUlabelchanges), lockfile+rc-engine dependency updatedoffline.
Each timing label also includes graph key to avoid collisions. Broadened wrapper
toFirst/PreUpdate/Update/Last/all fixed stages and renderExtractSchedule so main
extraction work is covered. No gameplay/graphics/quality changes. Added real
system-name regression to vertex_data::tests so existing nativeCPUlane executes.
CPU lane170112-vertex-data-native-e88e27314956 ACTIVE14018, compiles changed
Bevy utility feature graph. Must finish this Cargo before other compilation;
no implementation edits while compiling. Then standard handheld_ semantic test,
feature Clippy, newARM/ABI/physical diagnostic. No newcandidate frozen yet.
Attempted test-quick --features rejectedCLI before running; preserved failed
handheld-debug-names-cpu-20261018.log, corrected with supported CPUlane.

**16:55 UTC historical handoff:**
Optional inclusive timing candidate164929-build-f74d2c9241ac/ABI165122/
stage165137/publication165219 PASS; MTP51,190,853B, immutable release
34046fe791077697fd0901a5fef70c2c4d952582e6c6ba772af0e5b48bd8dfd1.
Physical165258-device-game-b0831f87a379 ACTIVE: game72155/observer37897/
finalizer86444, same45s/240p/defaultthreads/stock governors, schema8 with
whole_system_timings1. No extra perf-event sampler this time (whole-system
clock/lock instrumentation itself adds diagnostic overhead). Full dataset
verification/loading precedes window, as always. Auxiliaryobserver actualhandle
still active, no errors. No nativeGPU/newdeployment until finished. No active
CPU build/test and no implementation changes after164929 freeze. Need inspect
whole.PostUpdate/FixedUpdate CPU times incl deferred (nested bodies inclusive),
actual simulation/image/FPS, memory, lifecycle and exactSD2finalinventory.
Best unwrapped result19.737373FPS, >30firstmilestone/60target still unmet.

**16:52 UTC historical handoff:**
Physical164327 terminal FAIL speed only:19.737373FPS/889frames/45.041455s,
steady21.3–21.7/s, fixed-schedule55.593231Hz/2504ticks vs actual Game::counter
39.231Hz/1767ticks. p50 45.140155/p95 59.25795/max3211.273293ms late shader
stall. New best overall but >30/60 and correct actual simulation unmet. Native
and actual640x480 images visually reviewed intact. All unforced runtime,
lifecycle/memory/loop/native-menu gates PASS.25samples HWM580.4296875MiB/
min available339.7890625MiB/max71.747C. Sampler3678valid/no losses/errors,
main1686samples; resolved against exact163513 binary. All four job handles
terminal. Final16:49:13 inventory48files/56,318,655B,171runs/54releases/one
dataset; metadata fetched/hash-verified. Independent16:49:21 native menu18193,
saver0/realSD2rw/no owned loops/processes. No active physical/nativeGPU job.
One commentary incorrectly called this17.6FPS before reading final report;
corrected immediately to actual19.737373. Do not propagate the wrong figure.

Optional whole-system diagnostic ARM164929-build-f74d2c9241ac PASS; ABI next.
CPU unfiltered units and feature Clippy PASS (existing warnings only), source
frozen with schema8/whole_system_timings1. This separate diagnostic includes
extra clock/lock overhead; no optimization/FPS gain claim. No implementation
edits since freeze. Need strict ABI/stage/MTP/publication then physical run.

**16:50 UTC historical handoff:**
DormantMesh native163239 PASS, visually reviewed image byte-identical to enabled
actor-array ec8c6fc6. ARM163513-build-938501ca7fd7/ABI163823/stage164010/
publication164203 PASS, MTP51,146,017B, release626c452e31503426f14aa4b522c78ea595f03da951565b15206a28f5f948fd66.
Physical164327-device-game-d9d69a3c6e6a ACTIVE: game56026/observer25451/
sampler87428/finalizer45409; same45s/240p/defaultthreads/stock governors.
Live presents18/s, no improvement demonstrated. Auxiliary sessions active;
observer already has complete records, sampler waits for its measurement phase.
No native GPU/new deploy until complete. Final image/FPS/actualsimulation/CPU/
memory/exactSD2inventories pending. Best still19.173698FPS, goal>30/60 unmet.

Working source AFTER163513 adds optional whole-system timings through Bevy's
SystemWithAccess, including parameter fetch plus body and separate deferred/
queued work. Original system identity/access/flags/ticks/conditions/order are
delegated; no gameplay change. Wraps PostUpdate/FixedUpdate in plugin finish
before schedule initialization. Process-lived labels allocated once. Added
CPU test proves unchanged run conditions/access and automatic deferred commands.
Targeted test PASS, unfiltered test-quick rc-engine PASS (workspace fallback);
logs handheld-whole-system-{timer-cpu,units}-20261018.log. Clippy in progress.
Profile now schema8/fifteen switches, whole_system_timings=true for the NEXT
diagnostic candidate only. Current physical run remains frozen schema7 without
wrapper. Diagnostic overhead must be distinguished; nested scopes are inclusive
and must not be summed with whole-system parents. No performance claim yet.

**16:33 UTC historical handoff:**
Thread-pool1 control161618 terminal FAIL speed only:18.826102FPS/848frames/
45.043843s, steady20.1–20.3/s, fixed-schedule55.590283Hz/2504ticks, actual
Game::counter37.386Hz/1684ticks; p50 48.600983/p95 61.111257/max3220.63273ms
late shader stall. All unforced runtime/lifecycle/memory/loop/menu gates PASS,
actual640x480 image viewed intact.25samples HWM575.125MiB/min available323.102MiB/
max71.909C. Game7341 terminal1, observer68023/sampler63949/finalizer15344 terminal0;
CPU resolver14832 terminal0,3664valid samples/no loss/errors, main1714/render1710.
Final16:22:13 inventory48files/56,312,042B,168runs/53releases/one dataset;
metadata fetched/hash-verified. Post16:22:20 native menu30836/saver0/SD2rw/no
owned resources. Smaller pool shows no FPS benefit; next protocol returns
--threads0/default. Best remains19.173698FPS, actual60Hz and>30/60FPS unmet.

Working source AFTER155539 candidate now suspends hidden Mesh3d as DormantMesh,
retaining the exact handle/material/transform/entity until same-frame wakeup
before CheckVisibility. Keeps old ViewVisibility suspension/sweep too. Scope
stays knownWorldDrawOrder/MobyMaterial/MobyMetalMaterial on vertex-data path;
ordinary runtime policy unchanged. This removes hidden parts from generic
Mesh3d maintenance queries that ViewVisibility-only suspension did not avoid.
Audited all product With<Mesh3d> and &Mesh3d queries: only stats/level unload/
membership require it; gameplay, attachments and CPU culling use retained data.
Level-unload query explicitly includes DormantMesh (otherwise leak); test
preserves KeepAcrossLevels and kept ancestors. Pinned Bevy MeshMaterial3d has
no Mesh3d requirement, so material changes cannot auto-replace the saved mesh.
Two targetedCPU77360 PASS; then real asset-handle restoration strengthening and
unfiltered units39146 PASS1056. Clippy28532 PASS(existing warnings only). Reports
work/test-results/handheld-dormant-mesh-{cpu,units,clippy}-20261018.log. Native
scene equivalence next (expected enabledec8c6fc6), then ARM/ABI/device defaultpool
if it passes. No active device/GPU/CPU build at this handoff update. Profile7/
actorarrays1 and shaders unchanged; no further implementation edits during build.

**16:20 UTC historical handoff:**
Actor array physical160239 completed FAIL speed only:19.173698FPS/863frames/
45.009576s (new best overall), steady20.5/s; fixed-schedule55.565954Hz/2501ticks,
actual Game::counter38.059Hz/1713ticks; p50 46.689675/p95 63.492409/
max3215.913458ms late shader stall. All unforced runtime/lifecycle/memory/loop/
menu gates PASS, actual640x480 image viewed intact. Main CPU fixed19.732/post
15.332ms; graph encode8.272CPU/driver14.965CPU. Actual visibleMoby parts74,
materials23/meshes19 vs prior84/33/24; static class meshes60→44, entities2620→2137,
triangles unchanged. This modest FPS difference is not a clean isolated gain
versus the sampled older control; do not claim a large actor-batching speedup.
Game72547 terminal1, originalobserver64924 andsampler87949 terminal255/empty
samples; retain failed connection evidence (sampler SSH timed out). No sampled
HWM/headroom/thermal coverage for160239. Originalfinalizer37549 terminal1/SSH255.
Unique retry92829 PASS:16:13:29 inventory48files/56,311,175B,167runs/53releases/
one dataset; metadata fetched/hash-verified underinventory-metadata-retry.
Post16:13:30 native menu21061/saver0/SD2rw/no owned resources. Longer20-second
read-only SSH succeeds. Kernel audit16:15:13 shows no OOM events or recent
WLAN/disconnect events; rawpost-kernel-memory-audit.json retained.

Same binary/assets now in worker-pool control161618-device-game-d9cacc432e3c
ACTIVE: game7341/observer68023/sampler63949/finalizer15344. Same45s/240p/
AA+shadows+audioOFF/stock governors/schema7 actorarrays1; ONLY controlled protocol
--threads1 differs from default0. Same release/stage/pub155539/155845/160044,
no new deployment. Candidate image/ABI/native validations unchanged. CPU sampler
now uses20-secondConnectTimeout; finalizer also20 with165-second subprocess
budget.16:19 poll confirms both auxiliaryexec sessions stillactive/noSSHerror,
emptyfilesmean waiting, not yet sample coverage. Poll their actual exits and
retry uniquely while game is alive if needed. No nativeGPU/newdeployment until
this run finishes. No active CPU compilation or new implementation edits.
Sources unchanged since155539 except handoff/ignored access helpers. Goal ACTIVE,
>30firstmilestone/60target/correct actual simulation still unmet. Wait for this
controlled run's results before choosing further optimization.

**16:04 UTC historical handoff:**
Actor batching ARM155539-build-4e9c586edd04 PASS, ABI155815 PASS, stage155845
PASS, MTP51,251,139B PASS, publication160044-deploy-8ff59be76538 PASS, release
eefcc874ad8bf33e9527a1ac3b1c123b5555aa545346b6e4244c1e059c9cc6ce.
Physical160239-device-game-45e4982669ad ACTIVE: game72547/observer64924/
CPU sampler87949/finalizer37549. Same45s/240p/AA+shadows+audioOFF/defaultthreads/
stock governors; schema7 actor_texture_arrays1. CPU sampler100Hz/20s after
window+20s includes ARM64 LR+PC, separate diagnostic overhead. Exact SD2
finalizer tracks this stage/pub/release. No native GPU work/new deployment until
the physical run completes; no active CPU compilation. Source implementation
unchanged since155539 freeze (only handoff/ignored helpers). Latestrepo guards8
PASS, reportwork/test-results/handheld-actor-atlas-guards-20261018.log. Native
enabled155121/repeat155308 and actualOFFcontrol155411 allPASS/reviewed; see15:56
image metrics. PhysicalFPS/memory/actualsimulation/image/cleanup pending. Best
remains19.041218FPS; >30firstmilestone/60target unmet, goalACTIVE.

**15:56 UTC historical handoff:**
Real unmerged array fallback control155411 PASS, logactor_texture_arrays=0,
640x480 image viewed and byte-identicalcf880f84...; no log errors. Enabled155121
and repeat155308 PASS, sameec8c6fc6... image, visually intact. Enabled vs prior
frame180 comparison:34,033/307,200pixels changed,97above16channel, max42,
mean maxRGB0.226354/255. This is a deliberate texture resampling tradeoff, not
exact pixels; full report155121/actor-image-comparison.json. No device/FPS claim.
Current tracked profile RESTORED actor_texture_arrays=true/schema7. Final
Clippy48004 PASS(existing warnings only), CPU8 PASS47352. ARM freeze/build next;
native/GPU checks complete and no active device/CPU/GPU job at this update.
Native helper scrubsRC_* parent env (readrender.py); use frozen asset toggles
for future controls, do not assume Podman -e RC_* reaches the renderer.
One image-analysis attempt without Podman -i read no stdin/produced nothing;
rerun with explicit Python -c succeeded and retained the exact report. No
device changes. Best actual performance remains19.041218FPS, >30/60 unmet.

**15:54 UTC historical handoff:**
Actor batching CPU8 PASS and final Clippy48004 PASS(existing warnings only).
Native155121 PASS was ACTUALLY ENABLED (profile logactor_texture_arrays=1):
the native scene helper scrubs parent RC_* overrides, so RC_ACTOR_TEXTURE_ARRAYS=0
on Podman exec did NOT reach the renderer. Imageec8c6fc6... visually reviewed,
scene intact; do not label it as an unmerged control or byte-identicalcf880.
Additional155308 PASS was redundant enabled repeat; retain it. No device/GPU
job active at this update. Source profile now TEMPORARILY actor_texture_arrays=false
to freeze the real native unmerged control next. After its complete source freeze
and rendering, restoretrue before the enabled ARM candidate. No geometry/shader
or prior immutable candidate edits. Actual control and enabled image comparisons
pending; ARM not yet built. Goal remainsACTIVE best19.041218FPS.

**15:51 UTC historical handoff:**
Physical154158 terminal FAIL speed only:18.730812FPS/843frames/45.006056s,
fixed-schedule55.548080Hz/2500ticks, actual Game::counter37.195Hz/1674ticks;
p50 46.670615/p95 63.301223/max3244.571338ms late shader stall.25samples:
HWM564.535MiB/min available336.422MiB/max71.099C. All unforced lifecycle/runtime/
memory/loop/menu gates PASS, actual640x480 image viewed intact. Game16789/
observer91181/sampler56090/finalizer87313 terminal. Final15:48:07 inventory48files/
56,308,608B,164runs/52releases/one dataset; exact metadata fetched/hash-verified.
Post15:48:14 menu5666/saver0/SD2rw/no owned resources. No active device/GPU job.
Sampler3576valid samples/no loss/invalid/attach errors; caller-hint report kept.
Main1621/render1635 samples; copy/visibility changes show no established FPSgain.
Main late CPU fixed20.026/post15.610ms, rootgame15.357/nestedgame12.108ms;
heroScene snapshots cheaper but remaining work broad. Render4533 has
902engine/442Mali/286libc samples in the resolved154158 report.
Caller hints identify main menu_models copying28samples/asset_write23; render
VertexData prepare19/queue write_texture18. Leaf/caller hints are not full stacks.

WORKING source now schema7/fourteen flags, actor_texture_arrays=true. Actor
array implementation complete but NOT GPU/ARM/device-validated yet: per-class
128px WorldAtlas arrays, eight mips (moby sampler explicitly level0), fallback
Moby images get real2D-array allocations/views on vertex-data path; metal/ordinary
storage path retain2D. Moby VID packs layer inbits23..30/flag31; CPU colour index
masks lower23bits, flatlayer output. Original skin/positions/UV/animation stay.
Consecutive non-glow parts merge only with identical texel AND vertex alpha
ranges, preserving GS pass selection for all blend/fade modes. Texture seams
retain texture identity in vertex remap. Per-class reserved material keys avoid
cross-class image reuse; cachedParts retain their own arrayHandle/alpha metadata.
High/low builds may duplicate atlas allocations; memory benefit is NOT claimed.
Clippy70797 PASS with one new tuple-complexity warning, now factored into alias;
final Clippy active. CPU47352 PASS8 handheld cases including real Veldin Ratchet
triangle-order/seam/skin/alpha equivalence and actual draw reduction assertion.
Full log work/test-results/handheld-actor-atlas-cpu-20261018.log. Next native
RC_ACTOR_TEXTURE_ARRAYS=0 control must equalcf880f84, then enabled native image
visual/comparison, ARM/ABI/physical measurement. No GLSL/image/performance claim
for this unbuilt tradeoff. Best remains19.041218FPS, goal ACTIVE >30/60 unmet.

**15:42 UTC historical handoff:**
Copy/actor visibility candidate native153058 PASS: visually reviewed640x480,
PNG byte-identicalcf880f84..., clean log. ARM153351-build-0eaed1570f2e PASS,
ABI153736 PASS, stage153905 PASS, MTP51,164,108B PASS. Publication154126-
deploy-230d29e3b99d ACTIVE64267, then physical diagnostic pending. No active
device game/GPU/CPU build. Source implementation unchanged since153351 freeze;
only handoff/ignored helpers changed. CPU sampler now validated LR+PC capture:
own-process self probe198valid/198nonzero LR; next actual run must preserve
raw caller hints and sampler overhead separately. Source helper/resolve helper
underwork/handheld/access, same prior25/100Hz timing protocol as15:30 notes.
Read-only own-process dlsym confirms pinned native memcpy entry0x9b7c0,
memmove0x9b900,memset0x9c600,memcmp0x94c00; prior hot0x9b800 is memcpy body.
Best remains19.041218FPS, >30firstmilestone/60target unmet, goal ACTIVE.

NEXT potential renderer work, not implemented: reduce actor texture/mesh draws
with per-class arrays (previous run84visibleMoby entities/33materials/24meshes).
Must preserve vertex/texture seam identity, material cache keys across classes,
the GS pass selection for fully translucent/glow/ordered/faded geometry, raw
GS alpha and current animation. ExistingWorldAtlas128px supports arrays but
upsampling uses nearest/area; fidelity must be visually judged if reused.
CurrentMobyMaterialTextureBindings uses2D, so ALL fallbackimages must gain real
2D-array views if changing that layout. Do not half-implement shaders/layouts.
No actor atlas/render-bundle/protocol changes have been made. Profiling CPU
samples/caller hints should guide whether to pursue this after next measurement.

**15:30 UTC historical handoff:**
Physical151211 terminal FAIL speed only,18.673916FPS/841frames/45.036082s,
fixed-schedule55.599863Hz/2504ticks, actual Game::counter37.081Hz/1670ticks;
p50 48.773529/p95 60.115976/max3203.02973ms late shader stall. Sampler diagnostic
overhead present; no arithmetic-hint FPS benefit established. All unforced
lifecycle/runtime/memory/loop/menu gates PASS, actual640x480 image viewed intact.
Game37986/observer41970/sampler71633/finalizer93468 terminal;25samples HWM560.703MiB,
min available357.215MiB/max71.909C. Final15:18:02 exact inventory48files/56,309,187B,
161runs/51releases/one dataset; metadata fetched/hash-verified. Post15:18:10 menu
16174/saver0/SD2rw/no owned resources. Best unprofiled result19.041218FPS remains.

CPU sampler PASS3663valid samples/20s,21threads/2,838,528B ring allocations;
no lost/invalid/attach errors, exact same game identity. Main1709samples,
render1593, compute146+138,Mali backend73. Resolved report retained under151211.
Main leaves include CollMoby::of43, Option<MobyFrame>::clone42, drive_statics41,
world_indices fold39, generic ECS resource fetching/executor; libc227samples.
Render878engine/451Mali/255libc. Exact pinned libc SHA d9c5623a... matches target;
libc main memcmp43, malloc16/free9 and82samples in local0x9b800 (not yet named).
Root functions are not inclusive stacks; do not infer caller attribution from
flat PCs. Updated sampler captures ARM64 LR+PC next time; self probe198valid/
198nonzero LR, no device state changes. These are caller hints, not full unwind.

Before functional copy optimization, created the ABSENT hero digest from the
unchanged validated150438 arithmetic candidate (32225 PASS). Exact copy and
provenance are151211/pre-copy-optimization-digest.{txt,json}, SHA293550a6...,
230392B. This does not retroactively validate earlier inlining. New source:
Services::hero_scene omits retained snapshots once key A is no longer snapshot;
MobyFrame::clone_from reuses its four Vec allocations; engine driven/hero
snapshot writes use clone_from. Existing grid/classes already Arc (unchanged).
hidden_world membership now includes MobyMaterial/MobyMetalMaterial, restoring
ViewVisibility on same-frame unhide before culling; unrelated meshes unchanged.
Added real-Novalis live/owned pose equivalence and independent-state test;
expanded existing hidden-mesh test to both actor material types.
Filtered25319 only3collision tests PASS (other suites filtered; no broad claim).
Unfiltered formats+shared69707 PASS:1054unit cases,33format cases,2all-level/
Gemlik smoke and1hero digest, byte-identical to the PRE-COPY baseline. Detailed
work/test-results/handheld-copy-optimization-20261018.log. Clippy75488 PASS,
existing warnings only; native image/ARM/ABI/physical sampled run next. No active
device/GPU workload at this update; no further implementation edits during build.
Goal ACTIVE: >30first milestone/60target, correct actual simulation unmet.

**15:14 UTC historical handoff:**
Arithmetic150438/ABI150715/native150736/stage150926/MTP51,225,186B/pub151047
PASS, releasedd51f6b1... . Native image visually reviewed/byte-identicalcf880f84.
Physical151211-device-game-243cdab2529d ACTIVE: game37986/observer41970/
CPU sampler71633/finalizer93468. Same45s/240p/AA+shadows+audioOFF/defaultthreads/
stock governors/schema6. Sampler adds100Hz per-existing-thread user CPU sampling
for20s after window+20s; extra process/ring overhead is diagnostic, not an
uninstrumented result. Self-probe captured199validrecords/2s; all rings closed,
no device settings/files/packages changed. Raw sampler output stays on host.
After completion run container Python helper
work/handheld/access/resolve-cpu-samples-20261018.py with run and frozen ARM
candidate/rerac.aarch64. It rejects losses/invalid/incomplete/attach errors and
resolves game PCs using actual ELF load segments, map offsets and frozen symbols.
Capture actual image, simulation metric, lifecycle and inventory before next
deployment/GPU job. Best remains19.041218FPS (actual37.816Hz), goal ACTIVE.
No current CPU compilation or native GPU workload; source frozen unchanged
since150438 except documentation and ignored diagnostic helpers.

**15:10 UTC historical handoff:**
Physical150049 terminal FAIL speed only: new best19.041218FPS/857frames/
45.007625s, steady20.7–21.1presents/s, fixed-schedule55.612799Hz/2503ticks,
ACTUAL Game::counter37.816Hz/1702ticks. p50 47.429006/p95 60.439682/max3202.54958ms
(late shader stall retained). All unforced runtime/menu/memory/loop/lifecycle
gates PASS; actual640x480 image viewed intact.25observer samples: HWM563.265625MiB,
min available357.1953125MiB/max72.152C. All game73438/observer13362/finalizer17708
terminal. Final15:06:58 inventory48files/56,306,255B,158runs/50releases/one dataset;
exact metadata fetched/hash-verified. Post15:07:06 native menu7766/saver0/SD2rw/
no owned resources. Hidden equipment upload2.575→0.307CPU ms/main-frame, main
post18.199→15.484ms, game tick15.891ms unchanged. Goal remains ACTIVE, >30/60
unmet and correct actual simulation speed unmet.

Arithmetic hints candidate150438-build-af43f00f7ba3 PASS, ABI150715 PASS,
Clippy48904 PASS(existing warnings). Native150736 ACTIVE95701; stage150926
ACTIVE14657, publication/device test pending. Unit/33formats/2all-level smoke
PASS, shared digest absent (see15:04). No implementation changes since freeze.
Sampled kernel profiling is possible: root perf_event_open syscall241 with a
disabled software CPU-clock event for its own probe process opens/closes0;
no kernel setting/package/governor/device file changed. Host helper
work/handheld/access/cpu-sampler-20261018.py is prepared for next owned run,
not yet executed: waits for performance window+20s then20s at100Hz CPU/thread,
existing guarded game threads only. Extra ring/sampler memory and CPU overhead
make this a diagnostic; preserve raw maps/IP counts/loss/error flags separately.
No native GPU/deploy overlap with a physical benchmark; prior150049 is done.

**15:04 UTC historical handoff:**
Hidden-equipment ARM145652/ABI145904/native145438/stage145917/MTP51,128,966B/
publication150002 PASS, release9898d759... . Physical150049-device-game-86a410991dc9
ACTIVE: game73438/observer13362/finalizer17708; dataset check/loading pending.
Same45s/240p/AA+shadows+audioOFF/stock governors/defaultthreads/schema6. No native
GPU work or new deployment until it finishes. Expanded system scopes and actual
Game::counter diagnostic included. Exact SD2 finalizer tracks this stage/pub/
release; do not delete earlier controls/failures. Best remains18.72317FPS.

Working source AFTER frozen145652 adds #[inline] hints to existing ps2 arithmetic
in tfrag_light.rs, exposing unchanged bodies to cross-crate optimization. Existing
ARM143101 disassembly has1822 static add call sites/1537sub/37sqrt/17rsqrt; this is
code-generation evidence, not measured speedup. Adds tie/tfrag LOD system scopes.
Test-job formats shared63852: all workspace unit tests,33format fixtures and2
all-level/Gemlik tick smoke tests PASS; command exits1 solely because the saved
hero_digest_no_idle.txt baseline is absent. Do not claim the digest comparison
passed or create a changed-build reference as regression evidence. Clippy next.
No arithmetic operation/order or gameplay logic changes; physical benefit open.

**14:57 UTC historical handoff:**
Hidden-equipment optimization: attachment CPU2 PASS and handheld CPU7 PASS,
recorded again after the lost17361 handle. Native full-scene145438 PASS,
640x480 frame180 visually reviewed and byte-identicalcf880f84...; no log errors.
Latest Clippy89579 PASS. ARM freeze/build next, then ABI and real-device timed
run with expanded system scopes and actual Game::counter diagnostic. No active
device/GPU/CPU job at this handoff update. Best remains18.72317FPS; goal active.

**14:50 UTC historical handoff:**
**143437 system diagnostic terminal FAIL speed only**,18.10419FPS/815frames/
45.01720s, fixed-schedule55.40105Hz/2494ticks,p50 50.58555ms/p95 60.00561ms/
max3337.63392ms late shader stall. Steady presents19.3–19.6/s. All unforced
lifecycle/menu/runtime/memory/loop gates PASS; actual image reviewed intact.
Game8975 terminal1,originalobserver53467 terminal255/empty logs, preserve failure.
Separate retry20616 terminal0,25samples: HWM560.57MiB/min available355.02MiB/
max71.666C (sampled coverage only). Finalizer39317 terminal0. Final14:40:58 exact
inventory48files/56,296,735B,155runs/49releases/one dataset; metadata fetched/hash-
verified. Post14:41:06 menu21162/saver0/SD2rw/no owned resources. No active device/
GPU workload. Best unprofiled-by-system result remains18.72317FPS.

Inclusive CPU/main-frame: gameplay.tick15.795ms; nested game12.599ms includes
scheduler5.226ms (do NOT sum them). Attach upload2.575ms, palette2.345ms, world
indices1.397ms, gameplay upload0.896ms includes dynamic0.194ms, menu models0.761ms,
MobyOcc0.502ms. Main phaseCPU fixed20.49ms/post18.20ms; missing post effects/builtin
work still substantial. Palette's own evaluation-only counter~1.3ms excludes
buffer packing. Root tick calls184/60frames, actual game-call120/60frames.

Working source skips render-pose evaluation and Transform writes for hidden
equipment only; animation state/glow/gold/instance records still update, newly
visible items get current pose in same upload. Visible Transform uses set_if_neq.
Adds scopes for menu layer/frame, sky stars, particle sprites/tick, canvases,
fog, hidden membership, HUD scaling, FX and rope. Latest Clippy89579 PASS(existing
warnings); attachment tests17361 active, then handheld cases/native frame/ARM.
New optional simulation-start counter logs actual Game::counter rate alongside
existing fixed-schedule ticks, without changing report schema/verdict/gameplay.
IMPORTANT: game_hz in the existing checker counts FixedUpdate ticks. The retail
ticks_for_frame catch-up budget caps actual game calls at2/render frame. Below
30FPS the proxy can overstate actual simulation speed. Final>30/correct-time
acceptance must audit Game::counter during unpaused gameplay too; scene pauses
legitimately stop that counter. New performance simulation stdout records this.

Per-system diagnostic **143101-build-6fc5479bfc38 PASS**, ABI143308 PASS;
stage143319/MTP51,129,977B/publication143358 PASS, release02a940e3... . **143437-
device-game-54db04aabd5d completed above**, game8975/observer53467/finalizer39317. Same45s/
240p/AA+shadows+audioOFF/defaultthreads/stock governors/schema6 serial main+GL.
Only optional inclusive timing hooks changed; no shader/geometry/profile changes.
The latest full native comparison141010 remains the graphics control. Collect
actual diagnostic image/timings/memory/lifecycle/exact inventory. No native GPU
work or new deployment until this run ends. Scope reports are keyed
`performance systems:`; parent gameplay.tick/upload include nested scopes.

**141620 serial-main run terminal FAIL speed only**, new best18.72317FPS/843frames/
45.02444s, game55.61424Hz/2504ticks,p50 48.51076ms/p95 59.04627ms/max3204.89904ms
late shader stall. Steady presents20.5–20.6/s. All unforced lifecycle/menu/runtime/
memory/loop gates PASS; actual image reviewed intact. Game3506 terminal1,
observer55640/finalizer55889 terminal0. Final14:22:08 inventory48files/56,283,332B,
152runs/48releases/one dataset; exact metadata fetched/hash-verified. Post14:22:16
menu7156/saver0/SD2rw/no owned resources.25samples HWM563.77MiB/min available
357.02MiB/max72.152C. Corrected main CPU valid: state/fixed20.575wall/20.327CPU,
spawn/post17.591/16.944ms per main frame; palette evaluation only~1.3ms. Rendering
overlaps main loop; best gains now require actual game/post-update CPU reduction.
Both serial policies retained for the next diagnosis, no active device/GPU job.

Working source adds **inclusive per-system timing scopes**, optional only under
RC_PERF_SECONDS, with60-main-frame reports and same-thread CPU clocks. Labels
cover gameplay.tick and nested scheduler/game tick, gameplay uploads/dynamics,
occlusion, palette/attachment work, menu models, world indices/lights, scene/
title uploads and billboard cull. Never add nested scopes to their parent.
Shader/geometry/quality/profile schema6 and game time unchanged. Clippy46256 PASS
(existing warnings), seven-case CPU9857 PASS. Instrumentation-only: existing
native141010 validates unchanged graphics; new diagnostic will receive ARM/ABI
and actual-device full-scene/image/lifecycle gates. No additional native GPU
workload is needed before this profiling-only diagnostic.

Serial-main ARM141231/ABI141431/native141010/stage141441/MTP51,060,538B/
publication141545 PASS, release8a5706c3... . **141620-device-game-42919e8299b3
completed above**, game3506/observer55640/finalizer55889. Same45s/240p/AA+shadows+audioOFF/
defaultthreads/stock governors, schema6 both serial flags1, direct main markers,
detailed clocksOFF/cpuBillboardCullON/actorSplitOFF/spatialON/reuseON/cacheOFF.
Native frame180 byte-identicalcf880f84... . Actual speed/main phases/memory/image/
lifecycle/exact inventory pending. No native GPU work/new deployments until end.
Latest repository guards8PASS; seven CPU cases/feature Clippy passed. Source
unchanged since frozen candidate except handoff. Goal ACTIVE, best17.969FPS,
>30first milestone/60target; no achievement claim yet.

Serial-main **141231-build-13296be4e69f PASS**, build24498 terminal0; ABI141431
PASS. Native141010 byte-identicalcf880f84... . Stage141441 PASS, MTP76270 active;
publication/physical measurement pending. Source schema6, both serial flags1,
direct timing markers, detailed clocksOFF, other quality/workload flags unchanged.
No active device/GPU workload. Keep comparison to17.969FPS serial-render control
and label the previous parallel result's extra marker dispatch overhead.

**135714 parallel run terminal FAIL speed only**,17.82643FPS/803frames/45.04548s,
game59.96163Hz/2701ticks,p50 55.44040ms/p95 68.54925ms/max87.24432ms. No3.2s stall
inside this window; causal attribution unproven. Steady presents17.9–18.0/s. All
unforced lifecycle/menu/runtime/memory/loop gates PASS; actual image reviewed
intact. Game19131 terminal1,observer18957/finalizer83398 terminal0. Final14:03:09
inventory48files/56,283,806B,149runs/47releases/one dataset; exact metadata fetched/
hash-verified. Post14:03:17 menu25554/saver0/SD2rw/no owned resources.26samples:
HWM573.95MiB/min available355.90MiB/max73.367C. No active GPU/device workload.
Main phase walls~48ms, including state/fixed22.386ms and spawn/post18.576ms;
render~44ms overlaps the main app. Original markers themselves used worker
schedules (all main CPU columns n/a); their dispatch overhead affects this
experiment. Do not attribute its speed solely to parallel render preparation.

Working source **schema6/thirteen flags**, single_thread_gl=true (serial render
control), new single_thread_main=true. Sets executors for existing main/fixed
schedule lists at plugin finish, preserving dependencies, game ticks, task-pool
policies for renderer/assets/I/O. All seven main timing markers now direct
single-thread schedules to remove their unnecessary dispatch overhead and
preserve marker-thread CPU boundaries. ActorSplitOFF/spatialON/reuseON/cacheOFF/
cpuBillboardCullON/detailed clocksOFF unchanged. Clippy5388 PASS(existing warnings),
updated seven-case CPU suite35427 PASS. **141010 native full-scene PASS**, visually
reviewed and PNG byte-identicalcf880f84... . Effective both serial flags1,12main/
fixed serial executors without performance markers; actualES3.2/zero-storage,
no shader/device errors. Frame180 game/render equivalence retained. ARM next;
physical performance and corrected main CPU timing pending.

Parallel ARM134905/ABI135130/native135236/stage135436/MTP51,057,950B/
publication135559 PASS, releasec84b5bbb... . **135714-device-game-b9b6f19e58bc
completed above**, game19131/observer18957/finalizer83398. Same45s/240p/AA+shadows+audioOFF/
defaultthreads/stock governors; schema5 single_thread_gl0, detailed clocksOFF,
cpuBillboardCullON, actorSplitOFF, spatialON, reuseON/cacheOFF. Native image is
byte-identicalcf880f84...; physical correctness/performance/memory/cleanup and
main-loop phases pending. Wait for complete outcome before another GPU/deploy.
Source unchanged since this frozen candidate except handoff/plan documentation.

Parallel **135236 native full-scene PASS**, actual ES3.2/zero-storage, visually
reviewed and PNG byte-identicalcf880f84... . Effective single_thread_gl0 and
parallel-preparation log confirmed; detailed clocksOFF/cpuBillboardCullON.
Stage **135436-deploy-stage-2d7076ba0288 PASS**, MTP42483 active; publication/
physical result pending. No active GPU workload. New main timing markers are
enabled only under RC_PERF_SECONDS; MinimalPlugins fixed-tick case20439 passed.

**134508 clocks-OFF run terminal FAIL speed only**,17.96942FPS/809frames/45.02094s,
game55.57414Hz/2502ticks,p50 50.14315ms/p95 62.68357ms/max3221.04088ms late shader
stall. Steady presents19.5–19.8/s; negligible overall gain vs17.81250 clocksON.
Confirmed detailed GL command CPU logs absent; present windows retained. All
unforced lifecycle/menu/runtime/memory/loop gates PASS; actual image reviewed
intact. Game93127 terminal1,observer90800/finalizer74832 terminal0. Final13:51:06
inventory48files/56,276,890B,146runs/46releases/one dataset; exact metadata fetched/
hash-verified. Post13:51:13 menu16503/saver0/SD2rw/no owned resources.25samples:
HWM559.97MiB/min available365.86MiB/max73.448C; whole-stack/thermal gates open.
Final graph encode7.492wall/7.460CPU,driver15.983/15.814ms,render25.308/25.077ms.
Main/unaccounted portion still substantial; command-clock overhead not a major
blocker. No active device/GPU workload.

Parallel-preparation candidate **134905-build-d8c4aab76d96 PASS**, build23727
terminal0, ABI135130 PASS. Source schema5/single_thread_gl=false/main-loop phase
timings; seven CPU tests20439 PASS including identical fixed ticks with markers.
Native full scene next, then physical timing/quality/cleanup gate. No new shader,
geometry, clock, runtime protocol or dataset changes.

Timing-disabled control **134105 native scene PASS**, genuineES3.2/zero-storage,
visually reviewed and PNG byte-identicalcf880f84... . Effective detailed clocks0,
independent presents remain enabled at runtime. ARM133336/ABI133633/stage134230/
MTP51,109,062B/publication134410 PASS, release3bd2d476... . **134508-device-game-
51dde256fb02 completed above**, game93127/observer90800/finalizer74832. Same45s/240p/
AA+shadows+audio OFF/defaultthreads/stock governors, schema4, renderer executable
SHA5b8b264c... identical to profiled132613. Do not overlap native GPU work or
new deployments. Actual timing/image/lifecycle/exact inventory pending.

Working source **schema5/twelve flags**, adds single_thread_gl=false mapping to
existing RC_GL_SINGLE_THREAD=0 (parallel render preparation; backend still locks
the one GL context). Adds main-loop phase markers around existing main schedules
and thread-ID-safe CPU stage reporting: n/a if markers migrate; marker-thread
CPU excludes other workers. No render workload or game-time change intended.
Feature/all-target Clippy63920 PASS(existing warnings), six CPU tests35977 PASS;
new main-clock fixed-tick preservation case20439 PASS(seven tests). ARM next,
native image/performance gates pending.
Source config detailed clocks OFF/cpuBillboardCull ON/actorSplit OFF/spatial ON/
reuse ON/cache OFF. Native scene helper alone does not enable RC_PERF_SECONDS;
the main-clock unit check exercises those inserted main schedules directly.

**133255 billboard run terminal FAIL speed only**,17.81250FPS/802frames/45.02456s,
game55.61409Hz/2504ticks,p50 51.07805ms/p95 62.94714ms/max3184.86996ms late shader
stall. Steady presents19.1–19.5/s, no gain over actor-only17.90782FPS. Actual image
reviewed intact. All unforced lifecycle/menu/runtime/memory/loop gates PASS.
Game45656 terminal1,observer30931/finalizer96308 terminal0. Final13:39:07 inventory
48files/56,289,562B,143runs/45releases/one dataset; metadata fetched/hash-verified.
Post13:39:15 menu7462/saver0/SD2rw/no owned resources.25samples HWM571.26MiB/min
available350.73MiB/max72.8C; no causal memory conclusion/full-stack acceptance.
Draws134.8→113.8/frame, BillboardMaterial39→18 visible entities/7meshes; graph
encode7.571wall/7.547CPU,driver17.418/16.342ms,render27.382/26.255ms. End-to-end
gain absent despite lower render cost; investigate main schedule/cull overhead
before accepting as a default speed optimization. No active device/GPU job.
133820 harness PASS; latest repository guards8 PASS.

Billboard **133014 native full-scene PASS**, visually reviewed, byte-identical
PNGcf880f84... to131134. Effective schema4/cpu_billboard_cull1; genuineES3.2/
zero-storage, no shader/device/schedule errors. ARM132613/ABI132805/stage133127/
MTP51,109,006B/publication133218 PASS, release08bb3a74... . **133255-device-game-
1226e7851e4d completed above**, game45656/observer30931/finalizer96308. Same45s/240p/
AA+shadows+audio OFF/defaultthreads/stock governors. Detailed command clocks ON.
Do not run native GPU tests or deploy another candidate until it completes.

Working source differs only by **detailed_gl_timings=false** in schema4 profile.
Freeze a separate candidate; never edit frozen artifacts. This removes detailed
per-command clock reads while independent successful-present counting remains
enabled by WGPU_GLES_TIMINGS=1. Exact GPU0clock mode130941 already PASS; full
native flag/image gate pending until physical run ends. Keep both candidates
and compare executable hashes. The active device candidate keeps clocks ON.
**133336-build-2fd72ea36750 PASS**, ABI133633 PASS, profile parser30695 PASS2.
Executable SHA **5b8b264c7e32b204817dd3941e8c28136307eb83b6bcf6a8da75ebd400700ce4**
is identical to132613; Cargo0.24s. Native/image gate still waits for133255 to end;
not staged/published/run yet. Optional read-only profiler check: no installed
perf, perf_event_paranoid3; no profiler installed/configuration changed. Tool
snippets current_demo_tail and last_menu_inspection.host are **Python source**:
execute via `podman exec rerac-handheld-device python3 -B -c` with shell quoting,
never pass their raw contents as a shell command (ImageMagick import can hang).
Mistaken host invocation50896 was interrupted/terminal2; corrected25042 returned0.

**132225 actor-only run terminal FAIL speed only**, best17.90782FPS/806frames/
45.00827s, game55.58979Hz/2502ticks, p50 50.30543ms/p95 63.45530ms/max3215.33921ms
late shader stall. Steady independent presents19.5–19.7/s. All unforced lifecycle/
menu/runtime/memory/loop gates PASS; actual640x480 image reviewed intact. Game97116
terminal1, observer35395/finalizer82917 terminal0. Final13:28:08 inventory48files/
56,289,103B,140runs/44releases/one dataset, exact metadata fetched/hash-verified.
Post13:28:16 menu31494/saver0/SD2rw/no owned resources.25 samples: HWM560.18MiB/
min available351.22MiB/max72.962C; whole-stack and long thermal acceptance open.
Last5.033s/98frames:134.8draws/frame vs156.6 control; encode9.109wall/9.002CPU,
driver18.666/17.521ms, render30.064/28.762ms. Framebuffer reset241.477ms aggregate,
actual CB reset10.789ms. Initial post-report prior-work wait0.926ms.

Billboard source **132613-build-dd00dbd7b95e PASS**, build25604 terminal0; ABI
132805 PASS. CPU-only matching native release precompile35297 PASS (1m11s), no
GPU overlapped the device run. Updated Clippy50415 PASS (existing warnings),
six CPU tests90193 PASS. Canonical native full-scene/image validation next;
no active physical/GPU workload. Do not deploy until image/schedule gate passes.

Previous actor-only experiment provenance:
Actor-only **131557-build-882726184f33 PASS**, ABI132025 PASS; stage132048/MTP
51,010,183B/publication132136 PASS, releasef9e491b3... . **132225-device-game-
a671705c566b completed above**, game97116/observer35395/finalizer82917. Same45s/240p/
AA+shadows+audio OFF/defaultthreads/stock clocks, schema3 detailed clocks ON,
actor splitOFF/spatialON/reuseON/cacheOFF. Native131134 reviewed17pixels delta.
Do not overlap native GPU work; current frozen candidate has NO billboard CPU cull.

Working source **schema4/eleven flags** adds cpu_billboard_cull=true. Separate
new module tests whole billboard classes/passes against every active matching
camera's current inverse transform and conservative sprite sphere/frustum.
Runs after UpdateFrusta and before VisibilityPropagate; 2-world-unit slack
around exact fixed-point alpha intervals. No shader/geometry changes. Disabled
via RC_BILLBOARD_CPU_CULL=0. CPU test90193 PASS6, including sampled retail fade
oracle/no false rejection and multiple active cameras/layers. Feature/all-target
Clippy active; new ARM/native quality validation pending. No vendor changes
since the timing toggle; reverse-check already PASS. Source docs updated before
next freeze. All new work remains separate from the active actor-only test.

**125828 device-game terminal FAIL speed only**, new best16.76704FPS/755frames/
45.02883s, game55.45337Hz/2497ticks; p50 54.27807ms/p95 68.51745ms/max3291.24966ms
late shader stall. Steady independent presents18.1/s. All unforced lifecycle/menu/
memory/runtime/loop gates PASS; actual640x480 screenshot reviewed intact. Game3437
terminal1, observer12802/finalizer33869 terminal0. Final13:04:16 inventory48files/
56,288,211B,137runs/43releases/one dataset, exact metadata retrieved/hash-verified.
Post13:04:24 menu13995/saver0/SD2rw/no owned resources.25 observer samples: HWM
563.45MiB/min available363.11MiB/max72.881C; not full-stack/long thermal acceptance.
Last5.041s/91frames: actual CB reset10.092ms vs833.945ms/79frames control; explicit
FBO reset256.466ms, framebuffer aggregate342.802ms,455sets reused/zero newFBOs.
Driver23.471wall/20.241threadCPU ms/frame; encode11.433/11.204; render38.305/34.530.
Framebuffer reuse retained. Best remains well below>30FPS/60FPS target.

Working source profile now **schema3/ten keys**: adds split_actor_alpha=false
and detailed_gl_timings=true. Actor tradeoff only removes ColorOnlyLowAlpha when
Plain/non-glow/non-ordered already has OpaqueTested. Fades/glow/ordered/wholly
translucent parts retained, animation unchanged; native quality review pending.
Detailed command clocks separately switchable via WGPU_GLES_COMMAND_TIMINGS=0,
independent present diagnostics stay active. Currentcandidate keeps clocks on
to isolate actor workload. Parser/policy test74462 PASS (four tests), updated
feature/all-target Clippy PASS (existing warnings),130941 GPU PASS with clocks
disabled, exact1x/4x data/load/store/resolve/slab checks. Vendor patch reverse-
check/diff check PASS. **131011 native freeze FAIL** because a concurrent handoff
edit changed its snapshot; preserve receipt. Retried **131134 native scene PASS**,
visually reviewed, PNGcf880f84... versusdc9b8fcd...:17/307200 pixels changed, none
above16channel delta, maximum13/255, mean max-channel0.0001953125. Acceptable for
next Veldin experiment, not all-level fidelity acceptance. Source remains schema3
ten flags; detailed clocks ON. ARM next, no active physical workload. Billboard
shader-only distance/fade rejection suggests a later conservative CPU cull;
not implemented in this actor-only candidate. Freeze/build must serialize all
tracked edits including docs until source-archive.json/compile log exists.

Previous validated framebuffer-reuse implementation and controls:
Spatial candidate122542/ABI122620/native122928/stage123444/MTP/publication123604
PASS; source-asset-only change reused exact121153 executable80369fbb... . Native
PNGdc9b8fcd... visually reviewed intact, differs from global ordering. Physical
**123850-device-game-4a412b7940cb terminal FAIL speed only**, game1938 terminal1,
finalizer70060 terminal0, release9dbb0e79... . New best **14.93728FPS**,673frames/
45.05507s, game55.48765Hz/2500ticks, p50 64.06697ms/p95 72.87478ms/max3261.72876ms
late shader stall. Independent steady presents15.3–15.6/s. All unforced lifecycle/
menu/runtime/memory/loop gates PASS; actual640x480 image visually reviewed intact.
Final12:45:10 inventory48files/56,284,371B,134runs/42releases/one dataset; exact
metadata retrieved/hash-verified. Post12:45:18 menu32309/saver0/SD2rw/no owned
resources. Original observer28008 terminal255/empty logs; separate retry94562
terminal0, seven late samples: HWM559.58MiB/min available377.07MiB. Incomplete
peak/headroom/thermal coverage; preserve original failure. Last steady CPU window
79frames/5.052s: reset833.945ms (~10.56ms/frame), framebuffer956.296ms aggregate,
uploads51.419ms/11.72MB, draw520.317ms, textureUpload221.516ms. Two submits/frame;
state resets17/frame, empty32/frame. New GPU work may start after Cargo owner ends.
Working source adds opt-in WGPU_GLES_FRAMEBUFFER_REUSE, preserving DRAW binding
and identical original-FBO attachments within a submit, no extra FBOs with full
cache off; other state resets/read binding unchanged. Profile now strict schema2
eight keys, spatial=true/reuse=true. NOT in running frozen schema1 candidate.
Parser test63561 PASS (two tests); **124637 GPU PASS**, exact1x/4x two-pass
preservation and all word/uniform/slab update probes, explicit cache0/reuse1.
**124659 native scene PASS**, visually reviewed, PNG byte-identicaldc9b8fcd... to
122928 spatial control; genuine ES3.2/zero-storage and effective reuse flag1.
ARM **125105-build-7c07d7030409 PASS**, build73699 terminal0, ABI125543 PASS.
Production source frozen. Follow-up native GPU probe now splits the two passes
across real command buffers to verify the changed reset boundary; host test-only
source changed after the frozen ARM build (production renderer identical).
**125614 GPU reuse1/cache0 PASS;125632 reuse1/cache1 PASS;125658 both0 PASS**,
including exact1x/4x load/store/resolve across real command-buffer boundaries.
**125708 stage/MTP50,988,242B/publication125755 PASS**, release6c44f83f... . Clippy
PASS with existing warnings;125757 handheld harness PASS. **125828-device-game-
e1c2f69bed58 ACTIVE**, session3437, fixed45s/240p/AA+shadows+audio off/default
threads/stock clocks unchanged. Observer/finalizer attached; wait for actual
timing/image/lifecycle/exact inventory. Do not overlap native GPU work.
Vendor patch reverse-check and ordinary diff check PASS.

Goal ACTIVE, >30 FPS first milestone/60 FPS target. Prior best122223 at12.6959FPS,
steady presents~13.2/s; target/correct game time still unmet. Sampled HWM570.16MiB,
available336.95MiB minimum; full-stack budget/long thermal acceptance remain open.
Framebuffer cache remains opt-in after its small gain/higher observed peak.
Post-report draw diagnostic101307 is terminal FAIL speed only:4.97765FPS,
224frames/45.0011s,game19.9106Hz,p95 218.193ms,max5545.115ms late shader stall.
All unforced lifecycle/menu/runtime/memory/loop gates PASS; actual image reviewed.
Final10:19:01 inventory46files/56,255,741B;114runs/35releases/one dataset, all
metadata retrieved/hash-verified. Independent10:19:08 menu22404/saver0/SD2rw,
no owned resources. Game30657 terminal1, observer73726/finalizer34608 terminal0.
Normal steady CPU window:25frames/5.019s; host index547uploads/1,193,244B take
3070.950ms (~123ms/frame), other960uploads/4,233,916B take695.690ms. These waits
do not establish upload bandwidth as the bottleneck. Post-report synchronized
draws have9.476ms issue/221.488ms completion waits across28program/stride rows;
initial prior-work wait0.978ms. Shrub stride44 two95,334-element draws wait26.155/
26.263ms; prop stride60 two101,628-element draws24.563/18.347ms; actor stride40
47,370-element groups21.186/25.465ms. This changes scheduling, not GPU timestamps,
but establishes substantial draw work. No buffer orphaning/clear change made.

New source gives integer-data textures power-of-two widths and uses shader
mask/shift addressing instead of runtime division/remainder on each texel read.
Header/payload/bounds unchanged, small allocations may gain padding (<2x texels).
CPU/Naga helper102745 and final103234 PASS; GPU102804 PASS, including small resize
plus two large exact updates. Native full-scene102834 PASS and visually reviewed;
PNG SHA5598a992... is byte-identical to093901. ARM103245/ABI103428/stage103440/
MTP50,959,010B/publication103527 PASS; release6f015f5d... . **103615-device-game-
2b492af9e0ae terminal FAIL speed only**:5.5974FPS/252frames/45.0208s,game22.3897Hz,
p95 202.188ms,max3623.559ms late shader stall. Independent presents corroborate;
all unforced lifecycle/menu/runtime/loop gates PASS, actual image visually reviewed.
Observer42268 and finalizer46466 terminal0, game7848 terminal1 speed only. Final
10:42:11 inventory48files/56,258,716B,117runs/36releases/one dataset; all metadata
retrieved/hash-verified. Post10:42:18 menu6998/saver0/realSD2rw/no owned resources.
26 observer samples: min available288.15MiB,HWM617.97MiB,max65.753C; incomplete
whole-stack accounting. Addressing is a modest single-run improvement over4.978,
not a new overall best. Best remains9.098FPS. No clock changes.

Current working source additionally moves shared48-byte fog/filter constants
from integer textures to a marked UNIFORM source in GpuVertexData; texture and
uniform variants avoid duplicate allocations. Shared handle and CPU update
semantics retained, all six world-material bindings use uniform cache (actors
read the first32 bytes). Ordinary storage graph unchanged. This is NOT in the
running frozen103245 candidate. Macro supports optional explicit uniform block;
GPU probe now validates all three vec4s, changed data, reuse and48→64-byte resize.
Feature/all-target check and both ordinary/feature Clippy PASS (existing warnings;
new useless-conversion warning fixed). CPU helper104124 PASS. GPU104235 PASS,
two real GLES/zero-storage tests including three-vector constants and resize.
Native full-scene104305 PASS, visually reviewed and PNG byte-identical5598a992...
to102834/093901. ARM104501/ABI104650/stage104708/MTP50,955,464B/publication104757
PASS; releasee0b6e29c... . **104848-device-game-ee325532f06f terminal FAIL speed
only**:5.46985FPS/247frames/45.15667s,game21.8794Hz,p95 215.380ms,max3252.767ms
late shader stall. No clear speed gain from shared constants. All unforced
lifecycle/menu/runtime/loop gates PASS; actual screenshot reviewed intact. Game
24998 terminal1 speed only, finalizer80972 terminal0. Final10:55:42 inventory
48files/56,257,812B,120runs/37releases/one dataset; metadata retrieved/hash-verified.
Post10:55:50 menu17205/saver0/realSD2rw/no owned resources. Original observer21983
terminal255/empty output. Separate retry77516 terminal0,12 late samples10:54:37–
10:55:32: min available291.54MiB,HWM618.73MiB,max65.834C. These are not full-run
headroom/thermal coverage. Preserve the failed original observer.

Current source additionally sets zero-storage mesh allocator `large_threshold=0`
for dedicated vertex/index buffers; `RC_MESH_SLAB_SHARED=1` restores shared slabs.
This tests whether small changed meshes synchronize with unrelated static world
data in shared buffers; Bevy already retires modified mesh allocations. No
backend upload/orphaning change or quality reduction. This is NOT in104501.
Feature/all-target check PASS; **104944-build-02fc9e2cca10 PASS**, ABI105326 PASS.
Matching native release precompile21337 PASS (CPU only, no GPU; canonical native
scene gate still required). Source frozen. Wait for device test to end before
native full-scene GPU/image/memory validation of dedicated allocation, then
deploy/physical measurement. **105603 native scene PASS**, visually reviewed,
PNG byte-identical5598a992... . Current mesh capacity48,332,772B/643buffers versus
61,588,024B/11buffers in104305 (not total/retired/GPU-driver memory). Stage105645
PASS; MTP/publication pending, then same normal hardware test. No active GPU job.
Dedicated-buffer ARM104944/ABI105326/native105603/stage105645/MTP50,956,695B/
publication105803 PASS, release85e70c8f... . **105907-device-game-05d6a26a9d1f
terminal FAIL speed only**:9.34288FPS/421frames/45.06105s,game37.3715Hz,
p95 126.434ms,max3325.411ms late shader stall. All unforced lifecycle/menu/
runtime/loop gates PASS, actual image reviewed intact. Game29773 terminal1 speed
only, observer66010/finalizer36618 terminal0. Final11:05:05 inventory48files/
56,270,566B;123runs/38releases/one dataset, metadata retrieved/hash-verified.
Post11:05:12 menu24375/saver0/realSD2rw/no owned resources.25 observer samples:
min available286.67MiB,HWM607.55MiB. Full-stack memory/long thermal gates open.
Steady5.040s/51frames CPU uploads drop to51.215ms/7,296,684B, index45calls/
0.835ms/1080B, versus prior~3.76s waits/25frames. CPU draw454.120ms and framebuffer
group2252.260ms remain; investigate render-target mutation/transitions next.

The fresh-index experiment replaces only changed, nonempty world-index lists
via Bevy AllocationStage::allocate_large and copy_element_data. Old GPU buffers
retire normally; unchanged lists retain their buffers. Immutable vertex data
untouched. GPU110737 FAIL was probe-only COPY_SRC missing on dedicated buffers;
fixed probe flags, GPU110858 PASS including grow/shrink/exact reads/full release.
Native110940 PASS, reviewed and byte-identical5598a992... . ARM111230/ABI111302/
stage111402/MTP50,988,572B/publication111837 PASS, release4ec5c74f... . **Published
as a retained control, NOT run on device.** Inventory finalizer87695 PASS:
11:21:28,125runs/39releases/one dataset, all three entries retrieved/hash-verified.
Post11:21:29 menu24375/saver0/SD2rw/no owned resources. No game run is implied.
Current source makes fresh world indices opt-in (`RC_WORLD_INDEX_FRESH=1`);
default stays in-place because steady index uploads after dedicated meshes are
already<1ms/frame. Focus the next hardware run on the larger framebuffer waits.

New source adds native-ES immutable framebuffer attachment sets within one
submit, capped64 entries. Complete image/target/mip/layer/format/aspect/depth-
slice/sample keys; external/default routes fall back. Cache objects deleted
before return, no cross-submit stale texture keys/retention. Resolve uses current
pass FBO. WGPU_GLES_FRAMEBUFFER_CACHE=0 restores baseline. CPU timings now23
categories, including reset/attach/clear/cache-cleanup subsets; sparse hit/new
counts. No shader/quality change. Feature/all-target check PASS; vendor patch
reconstruction reverse-check PASS (preserve final blank context line when
regenerating). Baseline copies `/tmp/rerac-before-fbo-cache-{queue.rs,gles.patch}`.
**112054-vertex-data-gpu-2ae18d3a4287 PASS**, includes two-pass exact
readback that preserves untouched pixels, plus prior word/uniform/slab checks.
**112402 native full-scene PASS**, visually reviewed and PNG byte-identical
5598a992... to the prior baseline. **112819 GPU PASS**, expanded exact two-pass
checks with1x RGBA8Uint and4x RGBA8Unorm+explicit resolve; untouched pixels,
raw words, uniforms, same-allocation updates, resized textures and dedicated
buffer grow/shrink/free all pass. No further shader/quality change.
**113056-build-dc107a82c8c8/ABI113617/stage113640/MTP51,006,272B/publication113821
PASS**, releasee2a4852b... . **113907-device-game-042ec5b04076 terminal FAIL speed
only**:9.74446FPS/439frames/45.0512s,game38.9779Hz,p95 118.188ms,max3321.631ms
late shader stall. All unforced lifecycle/menu/runtime/loop gates PASS; actual
image reviewed intact. Game4917 terminal1 speed only, observer98983/finalizer
52913 terminal0. Final11:45:08 inventory48files/56,275,066B;128runs/40releases/
one dataset; metadata retrieved/hash-verified. Post11:45:16 menu21011/saver0/
realSD2rw/no owned resources.25 samples: min available225.59MiB,HWM687.33MiB,
max70.289C. No clock changes. Steady53frames/5.054s: uploads108.286ms, index0.897ms;
framebuffer aggregate1887.459ms versus reset225.531/attach0.356/clear160.689/
cache-cleanup39.475ms. The remainder needs finer accounting; do not attribute
it to attachments. Cache's small speed gain is not selected as the default.

Current source additionally omits baked props/foliage's low-alpha colour-only
pass by default; RC_WORLD_ALPHA_SPLIT=1 restores both halves. Existing tested
depth-writing thresholds retained (props96, foliage12); actor/terrain rules
unchanged. This deliberately removes faint transparency/soft edges/fade tails;
**114610 native scene PASS**, reviewed acceptable for Veldin experiment: SHA
40170c98...,2873/307200 pixels differ from5598a992 baseline,245 differ>16 channel
levels,mean max-channel difference0.06156,max56. Review receipt retained. Not
all-level fidelity/playability acceptance. ARM114032/ABI114946 PASS, NOT staged
or run on device; this frozen control still enables framebuffer caching.

Current source now skips GL state resets for empty/debug-only native ES command
buffers, preserving debug markers. Nonempty rendering/copy/query buffers retain
default-state setup. WGPU_GLES_SKIP_EMPTY=0 restores baseline. CPU clock has27
categories, adding skipped counts, actual command-buffer reset and framebuffer
invalidate/draw-buffer time. **115606 GPU(cache1) and115925 GPU(cache0) PASS**:
empty/marker-only command buffers bracket exact draws,1x/4x load/store/resolve,
prior word/uniform/allocation checks. Vendor patch reconstruction PASS.

New `assets/handheld-render.cfg` pins seven renderer booleans before Bevy threads;
strict complete/versioned parsing, explicit env overrides retained, effective
values logged. Ordinary storage graph and benchmark quality/time/runtime
protocol unaffected. Profile-only source edits then new candidate freezes can
reuse binaries, retaining matching assets/manifests. Do not edit frozen stages.
Current profile: cacheOFF,skip-emptyON,single-alpha,global batches,in-place world
indices,dedicated meshes,CPU staging. No matching ARM candidate yet.
Feature/all-target check55709 PASS. Parser tests4379/final2575 PASS (two tests).
Harness120625 PASS; repository guards8PASS; vendor patch reverse-check/diff check
PASS. **120724 native scene PASS**, reviewed and exactly40170c98..., with effective
profile values logged from its packaged asset. **121153-build-f21bf90b42fc ACTIVE
host55968**, source frozen; matching ARM cacheOFF/skip-emptyON/single-alpha profile.
ARM121153/ABI121614/stage121855/MTP50,988,342B/publication122050 PASS, release
142faf16... . **122223-device-game-610b0a373d84 terminal FAIL speed only**:
12.69587FPS/572frames/45.0540s,game50.1176Hz,p95 90.085ms,max3286.857ms late shader
stall. All unforced lifecycle/menu/runtime/loop gates PASS; actual image reviewed.
Game35011 terminal1 speed only, observer15201/finalizer68060 terminal0. Final
12:28:09 inventory48files/56,278,767B;131runs/41releases/one dataset, all metadata
retrieved/hash-verified. Post12:28:17 menu19662/saver0/SD2rw/no owned resources.
25 samples: min available336.95MiB,HWM570.16MiB,max70.613C. Steady66frames/5.018s:
2112 empty/debug-only buffers skip resets,1122 real buffers reset for1524.163ms;
framebuffer aggregate1643.884ms, explicit FBO reset38.718/attach12.985/clear65.532/
cleanup0.119ms, invalidate0calls,draw-buffer2.367ms. Thus actual command-buffer
reset remains a large wall wait (~23ms/frame); do not blame invalidation. CPU
graph encode~11ms,submit43.28wall/24.02threadCPU; render55.86wall/36.42threadCPU.

Current source profile sets spatial_batches=true. **122542-build-b7d3d851dbd4/
ABI122620 PASS**. Cargo0.24s, exact same ARM executable SHA80369fbb... as121153;
only frozen profile differs (globalb1666ed8...,spatial6a13aa6a...). **122928 native
scene PASS**, reviewed intact, SHA dc9b8fcd... (ordering changes, not byte-identical
to global40170c98);13shrub/35prop spatial meshes. Stage123444 PASS, MTP pending
session64463; publication and
same normal physical comparison next. No active GPU or Cargo owner, no active
handheld game. Most recent device menu19662, boot5b6cd7a8... .

Architecture research for subsequent tests: Arm's [Bifrost description](https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/the-mali-gpu-an-abstract-machine-part-4---the-bifrost-shader-core)
describes index-driven shading; its [Vulkan memory guidance](https://developer.arm.com/community/arm-community-blogs/b/mobile-graphics-and-gaming-blog/posts/memory-limits-with-vulkan-on-mali-gpus)
describes varying workspace spanning min/max indices. Applying that allocation
effect to this GLES workload is a hypothesis, not a measured cause. Revisit the
existing spatial batches after shared-upload waits are resolved; preserve prior
global/spatial controls. No full-range vertex-shading claim.
Also consider exact shared-read fixes with9.098FPS original world path, since
baking experiments regressed. Current
boot5b6cd7a8.../framework2157-start1242. No agents/commits/deletions; SD2 main drive.

Previous snapshot,10:02 UTC:
Goal ACTIVE, >30FPS first milestone/60FPS target. Best remains075430 at9.098FPS.
Latest static-terrain/corrected actor-read **094639-device-game-52d631387f7f
terminal FAIL speed**:5.1209FPS/231frames/45.1091s,game20.484Hz,p95 210.601ms,
max5551.26ms late shader stall; steady~5FPS. Actual device image reviewed intact.
ARM094020/ABI094115/native093901; stage094400/MTP50,956,405B/publication094450
PASS, releasea5edea8e... . All unforced lifecycle/menu/runtime/memory/loop cleanup
PASS. Final inventory09:53:12:48files/56,248,268B;111runs/34releases/one dataset,
metadata retrieved/hash-verified. Independent09:53:20 menu3548/saver0/SD2rw/no
owned resources. Game40015 terminal1 speed only, finalizer56192 terminal0.
Original observer34025 fails255 (SSH banner timeout). Separately named retry
40704 PASS with20-second banner timeout;17 samples09:51:43–09:53:03, min sampled
available279.23MiB,HWM633.36MiB,max65.429C. These are late samples, not full-run
headroom/temperature or full-stack memory accounting. No clock changes; stock
GPU supports420..648MHz, simple_ondemand only, min/max0; CPUondemand480..1512MHz.
Read-only power-controls receipt in094020.

Current source adds **post-report one-shot draw diagnostics**. Public local HAL
request through existing wgpu::hal re-export, called only after immutable normal
FPS report. Next submit containing direct draws glFinishes them and aggregates
issue/completion-wait time by program label/vertex stride, plus initial prior-
work wait. This changes scheduling and is not hardware GPU timestamps. Normal
FPS excludes this frame and checker excludes post-'performance complete:'
present windows. Harness095237 PASS, including post-diagnostic low/high presents
cannot alter/rescue verdict. Detailed CPU buffer categories now include bytes
and host uniform/index/other uploads, GPU copies, clears/readbacks (subsets of
aggregate; do not sum twice). No upload behavior changed yet.
Feature/all-target check PASS. **095843-vertex-data-gpu-2ee81e884daf PASS**, two
real GLES/zero-storage readbacks; first probe explicitly exercises one-shot
synchronization and remains exact. vendor/gles.patch reverse reconstruction
PASS, README updated. **100256-build-a7b0e8a69f53 PASS**, ABI100704 PASS, Clippy
PASS baseline warnings only, repository guards PASS. Stage100844 PASS,
MTP50,959,042B complete10:09:04, publication101055 PASS, release3e367918... .
**101307-device-game-a84dd7f65699 ACTIVE**, host30657, observer73726 and exact
finalizer34608 attached. Normal45s/240p, AA/shadows/audio off, stock governors.
Observer helper now uses20-second SSH banner timeout; connection is alive at
10:15:43 (empty sample file while awaiting owned client receipt, no SSH error).
Finish normal report, post-report per-program draw and buffer counters, image/
lifecycle/inventories before optimization. No new upload behavior yet; current
094020 control lacks diagnostics. No other GPU workload or Cargo owner.
Current boot5b6cd7a8.../framework2157-start1242. Keep frozen controls/failures.
No agents/commits/deletions; all main writes SD2.

Previous snapshot,09:36 UTC:
Goal ACTIVE; best remains075430 at9.098FPS,60FPS target/>30 first milestone.
Exact terrain-filtering **092558 terminal FAIL speed**:5.0503FPS/228frames/
45.1462s,game20.201Hz,p95 214.207ms,max5564.01ms late shader stall. Actual device
image reviewed intact. All unforced lifecycle/menu/
runtime/memory/loop gates PASS. Final exact inventory09:33:00:48files/56,248,722B,
108runs/33releases/one dataset; all metadata retrieved/hash-verified. Post09:33:07
menu20999/saver0/SD2rw/no owned resources. Game21762 terminal1 for speed only,
finalizer30901 terminal0. Original light observer54239 terminal255, empty stderr/
samples; do not infer startup from its empty output. Retry71134 terminal1 because
game had already exited; its separate files preserve that failure. No complete
light-observer peak/thermal claim for092558.

Static terrain ARM **092817-build-4b246d390229 PASS**, ABI093034 PASS, NOT deployed.
Source now also reduces exact actor texture reads: base pass loads only LOD misc,
instance misc/model as used and lighting fields only in the lighting branch;
reuse first bone fetch, skip palette fetch for zero-joint vertices, cache fog
reads. Ordinary actor skin/lighting formulas retained. These shader changes are
NOT in092817, so freeze a new matching ARM candidate after native validation.
**093558-vertex-data-render-a646659b5c77 technical PASS but visual REJECT**:
actor lighting too bright, lazy reads swapped neg_k/ambient. Review receipt
retained. Corrected offsets40/44 match write_record; **093901-vertex-data-render-
d391ef291d43 PASS**, image reviewed intact/normal actor lighting,
SHA5598a992... . Terrain geometry intentionally fixed high detail, so capture
differs from prior4903531b...; no exact overall fidelity claim. Freeze matching
ARM candidate, then ABI/stage/publication and normal-clock test. No active device workload;
new boot5b6cd7a8.../framework2157-start1242. No agents/commits/deletions.

Previous snapshot,09:27 UTC:
Goal ACTIVE; best measured candidate remains075430 at9.098FPS.60FPS target,
>30FPS first milestone. Current **092558-device-game-8a3414c7dfb1 ACTIVE**,
host21762, observer54239/finalizer30901. ARM091624/ABI091842/native092247, shared
release332a0f87..., runtime060813/reference061216/dataset213033 unchanged;
normal45s/240p, AA/shadows/audio off, no clock changes. This adds exact terrain
visibility/detail index filtering. Native092247 PASS, PNG byte-identical to
090508 (4903531b...), units/Clippy PASS. Stage092148/MTP50,959,218B/publication
092503 PASS. Finish/audit/view/result and exact SD2 inventories before new GPU
workload/transfer. Current boot5b6cd7a8.../framework2157-start1242.

Cheaper prop-color control **091422 terminal FAIL speed**:5.1589FPS/233frames/
45.1646s,game20.636Hz,p95 202.99ms,max5482.77ms late shader stall. Steady~5–6FPS,
so float prop colors do not fix main wait. Actual image reviewed intact; all
unforced lifecycle/menu/runtime/memory/loop cleanup PASS. Observer20883 and
finalizer90092 terminal0, game61076 terminal1 for speed only. Final inventory
09:20:57:48files/56,249,065B;105runs/32releases/one dataset, all metadata retrieved/
hash-verified. Independent09:21:05 menu11908/SD2rw/saver0/no owned resources.
Minimum sampled available107.81MiB,HWM775.75MiB,max66.077C; whole-stack budget
still open. Native menu return works after the preceding manual reboot.

Current source additionally prototypes **static baked terrain**: vertex UV/base
colors as attributes, fixed retail highest-detail LOD0 geometry for each visible
fragment, per-fragment occlusion/culling/fog retained. Omits GPU geomorphing and
dynamic terrain point lights; actors/collision/gameplay retain existing paths.
RC_TFRAG_BAKED=0 restores prior path. Baked path requires terrain atlas; fallback
unchanged. Feature/all-target check PASS (baked-terrain-check.log in091624).
This is NOT in091624/current092558. ARM build next; native full-scene must wait
until current device run ends. Do not claim a device gain. All earlier jobs are
terminal; no agents/commits/deletions. Keep all frozen controls and failed runs.

Previous live snapshot,09:09 UTC:
Goal remains ACTIVE, >30FPS first milestone and60FPS target; best measured
candidate remains075430 at9.098FPS. Baked-only082535 and spatial visible-index
084312 regress to6.132/5.664FPS; both fully cleaned up, exact inventories below.
**085305-device-game-f86e46e6c42e terminal FAIL**, host2954; observer61391 terminal0,
finalizer65419 terminal1 (native menu absent). It uses global-batch ARM084611/ABI084822/native085047, shared
release8e5c08e9..., unchanged runtime060813/reference061216/full dataset213033;
normal45s/240p, AA/shadows/audio off, no clock changes. **5.0105FPS**,226frames/
45.1053s, game20.042Hz,p95 210.59ms,max5537.6ms late shader stall; steady~5FPS.
World batches2, selected final34887/1519641 indices before GS passes, yet driver
submit~151.6ms wall/22.0msCPU. Final steady clear/FBO3336ms/44frames~75.8ms/frame;
stream count alone does not fix GPU/driver waits. Min available232.68MiB,
HWM738.64MiB,max66.806C. Device frame reviewed intact. Game/controller/worker/
server/seatd/native-app exits0/unforced, runtime/memory/loop cleanup true, but
**automatic native menu return FAILS**. Do not relabel complete lifecycle PASS.

Exact SD2 inventory08:59:43:48files/56,247,912B;102runs/31releases/one dataset,
four entries' metadata retrieved/hash-verified before final menu assertion.
Native framework2133/start923 survives, muxfrontend absent, foreground variable
muxfrontend/saver0/SD2rw/no owned processes/loops. Kernel reports CMA display
allocation failure when reopening menu. Two guarded manual marker/appmenu retries
(one-shot compaction; then clean-cache reclaim+compaction) briefly start menu
processes13083/15238 but neither persists. Their receipts' passed=true only
means transient process observation; independent sustained checks/finalizers
FAIL and remain preserved. No recovery claim. Stock EXEC_MUX waits missing
/tmp/safe_quit after menu exits; OS files/settings remain unmodified.
**Normal guarded reboot09:09:14**, host90379 terminal0. **09:10:17 post-reboot
check PASS**: new boot5b6cd7a8-207f-4767-835b-974cc11eca41, native framework
2157/start1242, healthy native menu2728/S under2157, foregroundmuxfrontend,
realSD2rw. SSH reconnects automatically. Old boot9a37.../framework2133 guards
are stale; retain them only as evidence of old runs. This is manual recovery,
not a passing automatic menu return. Post-reboot receipt in085305.

Current source additionally uses cheaper baked-prop morph colors;200,000 native
PS2-reference samples PASS with<=2/255 error and fixed/end colors retained.
Ordinary shader keeps exact VU integer arithmetic. This is NOT in current
085305. Snapshot085457 FAILS because a handoff edit raced source freezing;
guard correctly rejects it, preserve failure. Retry **085556-build-0f3c4cd0b5c2
PASS**, ABI085814 PASS, canonical units and Clippy PASS (baseline warnings only).
Native **090508-vertex-data-render-e60a86985e38 PASS**, complete image reviewed,
SHA4903531b...; differs from exact-VU923e3818... as expected. No device speed claim
for approximate colors yet. Stage091057 PASS for085556; initial MTP attempt
fails before transfer because reboot unmounted GVFS. Same volume remounted with
`gio mount 'mtp://MustardOS_RG40XX-H_5c001040f4420881c93/'` (PASS), transfer retry
PASS. Publication091309 PASS, SD2 releasea2bbcb1a... .
**091422-device-game-e9b344978657 ACTIVE**, host61076, normal45s/240p profile;
observer20883 and exact finalizer90092 attached. New boot5b6cd7a8... . Finish its
result/image/lifecycle/exact inventories before another GPU workload or transfer.

Current source additionally compacts terrain indices using the game's exact
selected fragment strip list (mode6->LOD2,8/10->LOD1,other visible->LOD0).
No geometry or morph change. CPU mode cache is feature-only; index publication
ordered after PostUpdate mode selection and visibility. All-target feature check
PASS (terrain-indices-check.log in085556). This is NOT in085556/current091422;
ARM **091624-build-1652b2ce3f9f PASS**, ABI now running. Native image validation
must wait until current device run ends. No agents/commits/deletions.
Latest exact ledger102runs/31releases/one dataset. All main task writes SD2;
manual recovery uses only stock ephemeral /tmp action/quit control files plus
one-shot /proc memory actions, recorded separately from automatic cleanup.

Earlier performance implementation and evidence,08:21 onward: best handheld
result is **075430-device-game-f4042d5d09cd: 9.098 FPS**, 410 frames/45.0649s,
game36.392Hz, p95 134.803ms. This **fails >30 FPS and correct game speed**.
Engine075006-build-219dcac7d310, unchanged runtime060813/reference061216 and
full dataset213033. Internal320x240, AA/shadows/audio off. Full actual device
image reviewed. Texture arrays merge props/foliage by class and terrain globally;
packed shader reads reduce integer-texture fetches. Actual submitted draws fall
from~1306 to~415/frame, while submitted elements rise~804k to~943k/frame because
batch culling is coarser. Final steady encode~14ms CPU, driver submit~74.6ms wall/
34.6ms CPU; framebuffer/clear category~45ms includes driver/GPU waits, not GPU
timestamps. No context-ownership bottleneck or proven framebuffer bug.
No clock/governor changes; sampled CPU1008/1512MHz, GPU420/456/600/648MHz.
Minimum sampled MemAvailable212.37MiB, HWM735.15MiB, max sampled70.775C.
All lifecycle/cleanup gates PASS unforced; overall FAIL only speed. Final exact
SD2 inventory08:01:11:48files/56,261,019B,93runs/28releases/one dataset. Metadata
retrieved/hash-verified; independent08:01:19 menu31058/saver0/SD2rw/no owned
processes or loops. Stage075209/publication075340/releaseab94f285... retained.
Observer11397/finalizer12836 terminal0, game1111 terminal1 for speed only.
Canonical units/Clippy/guards and harness075633 PASS.

Current source additionally bakes static props and foliage into spatial meshes.
Props use retail medium/far geometry where available; both omit dynamic point
lights while retaining static lighting, per-instance fog/culling, prop LOD and
foliage wind/fade. Actors/collision/game logic retain their paths. Explicit opt
outs RC_TIE_BAKED=0 / RC_SHRUB_BAKED=0 in dev-switches.md. Native prop-only
**081403-vertex-data-render-56a7aff6945a PASS**, image reviewed complete:35spatial
meshes/70draws, triangles[96,149500,29110] versus[396708,149500,29110].
Foliage bake all-target feature check PASS. Combined native capture
**082056-vertex-data-render-511db69df932 PASS**, image reviewed:13spatial foliage
meshes/52entities instead of5409, all1697instances/417wind instances retained.
ARM **082242-build-c84dec27e141 PASS**, ABI082420 PASS, native canonical units/
Clippy PASS. Stage082429/publication082504 PASS; MTP51,017,078B complete08:24:53,
shared releasef944edcf... . **082535-device-game-d9532c443948 ACTIVE**, host90990,
normal45s/240p profile. Light observer36784 and exact finalizer23606 attached.
Complete/audit/view its result and inventories before another GPU run. No baked
device speed claim yet. Source now additionally skips exact integer VU color
emulation for fixed (0,256) weights (same c0 result); this is NOT in082242 or its
current device run. CPU shader/helper lane082631 PASS, frozen ARM
082814-build-66e14ee8b3b9 PASS (same binary, new shader), ABI082843 and guards
PASS. Its native full-scene check/deployment are pending until082535 finishes.
The accidental08:28 host-shell invocation of a Python log helper was stopped
by exact verified PID/parent/argv ownership (parent1134870/import child1134889),
no output file created; corrected helper runs through container python3 -B -c.
Host76353 terminal143; device workload never signalled. Preserve controls and
exact inventories.

**08:37 continuation:**082535 is terminal **FAIL speed**,6.1318FPS/277frames/
45.1745s, game24.527Hz, p95 209.50ms. Device image reviewed intact, but coarse
batches submit~2.4million vertex/index elements/frame, versus~943k previously.
CPU encode improves~8.3ms, driver submit~103.6ms wall/~19.5ms CPU: extra GPU
vertices outweigh setup savings. Do not promote baked-only performance.
All unforced lifecycle/cleanup PASS. Observer36784/finalizer23606 terminal0,
game90990 terminal1 for speed only. Exact SD2 inventory08:32:07:48files/
56,250,080B,96runs/29releases/one dataset; metadata retrieved/hash-verified.
Post08:32:15 menu21275/saver0/SD2rw/no owned processes/loops.

Current source now compacts visible tie/shrub index ranges on CPU, preserving
immutable vertex buffers. Tie indices use the same chosen LOD/occlusion words;
shrub indices use distance/fade plus conservative wind-expanded sphere/frustum
culling. Render-world update writes only changed index streams into existing
MeshAllocator slices and adjusts prepared direct-draw counts before queueing.
Foliage uses one list with lower fading alpha threshold12 (instead of separate
opaque32/fading12), two GS passes,26batchentities; this is an explicit tradeoff.
New world_indices module, existing bytemuck workspace dependency added.
Feature/all-target check PASS before sparse60-frame index statistics addition.
Native full scene **083721-vertex-data-render-aa8007c04c12 PASS**, complete image
reviewed; shader/resource logs clean apart from established baseline warnings.
ARM **083902-build-68de9c962cb6 PASS**, ABI084110 PASS, canonical native units
PASS. Native083721 PNG byte-identical to082056 (SHAf80291d2...). Stage084136
PASS; MTP51,044,822B complete08:41:54; publication084238 PASS, SD2 release
f2b8b7c0... . **084312-device-game-7af75fe6423c ACTIVE**, host35911, normal45s/
240p. Observer53550 and exact finalizer35070 attached. Native Clippy PASS,
including two new ordinary-build warnings from the temporary cfg/empty-plugin
expression in main.rs; source now removes that expression and registers the
feature plugin after the common plugin chain. New compile/validation pending.
082814 lacks visible-index work and is NOT deployed.

Current source additionally merges props/foliage globally (one mesh/two GS
passes each) now that indices have fine per-instance culling. RC_WORLD_SPATIAL=1
restores64-unit cells. This is NOT in083902/current084312 device measurement.
ARM **084410-build-b0ccba69eadf PASS**, retained but not deployed; newer
**084611-build-18104aa26507 PASS**, ABI084822 PASS, Clippy PASS with baseline
warnings only, includes clean conditional plugin registration. Native full
scene **085047-vertex-data-render-272b2e3a5125 PASS**, complete image reviewed,
SHA923e3818... (differs from spatial capture; no exact-fidelity claim). One prop
mesh/two GS draws and one shrub mesh/two GS draws. Stage085035 PASS, MTP
51,041,018B complete08:50:57; publication085235 PASS, shared release8e5c08e9... .
**085305-device-game-f86e46e6c42e ACTIVE**, host2954, normal45s/240p profile.
Read-only observer61391 and exact finalizer65419 attached. Finish/audit/view and
collect inventories before any next GPU validation or SD2 transfer.

Current source additionally replaces baked-prop VU integer color emulation
with direct byte-color float blending. Ordinary prop path remains exact VU;
static colors and morph endpoints use original palette bytes. Canonical native
units PASS, including200,000 sampled retail-LOD-weight color comparisons with
<=2byte-step error against PS2 reference. Shader now explicitly rounds unpacked
bytes before averaging to preserve endpoints. This is NOT in084611/current
085305 device run. New ARM build started; its native full-scene capture and
device performance remain pending. No performance claim for it yet.

**084312 FAIL speed:**5.6637FPS/255frames/45.0237s, game22.655Hz, p95 198.93ms,
max5571.81ms includes a late shader compilation stall. Steady independent
presents still~5.6FPS; final buffer_upload_clear3750.68ms/29frames (~129ms/frame)
dominates. Selected world indices183285/1519641 before GS passes in final sparse
sample, yet total submitted elements~758k/frame. CPU graph encode~8ms, submit
~94.5ms wall/18.6msCPU in last60-frame group. Need reduce update hazards/GPU work;
do not call fewer vertices a speed gain. Min sampled available250.12MiB,
HWM734.10MiB,max68.264C. Device image reviewed intact. All lifecycle/cleanup
unforced PASS, observer53550/finalizer35070 terminal0, game35911 terminal1 only
speed. Exact inventory08:49:35:48files/56,249,777B,99runs/30releases/one dataset,
metadata retrieved/hash-verified. Post08:49:43 menu1851/saver0/SD2rw/no resources.

Historical measurements leading to this implementation: first device benchmark
**062337-device-game-3bd243790318 FAILS the speed goal**: 319 frames/45.0733s =
**7.077 FPS**, mean141.30ms, p95 186.58ms, game28.309Hz (four catch-up ticks per
frame). Independent HAL windows6–9 FPS corroborate; swap itself ~0.27ms. Real
320×240 internal Veldin image reviewed, scaled to640×480, AA/shadows/audio off.
All lifecycle/menu/memory cleanup is unforced and successful. Exact final SD2
inventory06:30:07: 48 files/56,242,230B; ledger81 runs/24 releases/one dataset.
Both new shared releases plus their stage/publication metadata retrieved and
hash-verified. Menu28815, saver0, SD2rw, no owned processes/loops; nothing deleted.
Light observer samples are usable but its terminal status fails on the normal
zombie/empty-argv exit race; do not call the observer complete. Future helper
now handles only same-start Z/X as normal exit; PID reuse remains rejected.

Engine **064223-build-af1897aca485 PASS**, ABI064451 PASS, canonical native
units/Clippy PASS (existing warnings only), SD2 stage064504/publication064602
PASS, shared release65a437dc... . Its benchmark **064630-device-game-c8c8bacf1063
FAILS speed**: **7.219 FPS**, game28.877Hz, p95 201.98ms. Screenshot reviewed:
complete recognizable Veldin, same240p/AA/shadows/audio-off profile. Initial
visible-only hashing change gives no meaningful overall improvement. New timings
show render/submission92–131ms/frame (64–119ms thread CPU) in steady60-frame
windows; remaining render stages total~20ms. First60-frame group includes shader
compilation and must not be treated as steady timing. Exact inventory06:53:02:
48 files/56,244,306B; ledger84 runs/25 releases. All new stage/publication/shared
release metadata hash-verified; menu13301, saver0, SD2rw, no owned loops/processes.
Light observer now terminal0 with normal completion; prior run's failure remains.

064223 added visible-only pre-shadow
draw-order extraction (previously hashed every hidden LOD part each frame),
render-stage wall/thread-CPU boundary timings in performance mode, and the
resolution-choice index correction. Next **065407-build-29a4c05acb29** is
PASS: hidden static-world parts temporarily leave ViewVisibility queries,
restored before culling when inherited visibility changes; mesh/material handles
and level cleanup remain intact. Supplies the missing material-instance sweep
on ViewVisibility removal in Bevy0.19.1. Canonical units pass restoration,
re-hidden/re-added required components and unrelated-mesh isolation. Previous
**065122-build-1218bb4fbad2 PASS** contains the same optimization but was not
deployed;065407 adds nested graph encode/driver-submit wall/thread-CPU timings
and sparse existing draw statistics in performance mode. No on-device claim for
the hidden-part optimization was made until its following benchmark.
ABI065559, stage065606 and publication065657 PASS, release671ad36d... .
**065729-device-game-7e8b31c26e84 FAILS speed**: **7.005 FPS**, game28.020Hz,
p95 200.83ms; real full Veldin image reviewed. Hidden-query gating does not
improve overall FPS. Nested steady timings: encode_views22–34ms CPU;
submit_driver76–105ms wall /42–83ms CPU. At update300: ~1,801 visible tie parts,
1,133 shrub parts,84 tfrag parts,112 moby parts; five active cameras. These
entity counts are not submitted draw-call counts. Minimum sampled available
memory238.75MiB, HWM740.92MiB, max sampled temperature70.856C. Observer terminal0.
Final SD2 inventory07:04:04:48files/56,254,325B;87runs/26releases/one dataset.
All metadata retrieved/hash-verified, menu21725/saver0/SD2rw/no owned resources.

Fixed-frame native check **065718-vertex-data-render-1bdfa3de7ea5 PASS**,
genuine GLES/zero storage, full640×480 image reviewed;1,442 changed pixels versus
preserved233701/234018/230640 references (known mode variation, not exact
fidelity). Canonical units and Clippy PASS; feature/all-target check0704–0707
PASS. Harness **070839-25645877be0c PASS**. Current **070904-build-0a903d29b69e**
is building a detailed HAL command diagnostic under WGPU_GLES_TIMINGS: actual
draw/instance/index counts and wall durations by command class, context lock/
release, fences/flushes. It does not alter submitted commands; full reverse
check of updated vendor/gles.patch passes. New profiling overhead is explicit;
no speed claim. This build PASS, ABI071333/stage071341/publication071553 PASS,
SD2 release2243130f... . **071626-device-game-6ae7091ba144 FAILS speed**:
**7.1516 FPS**, game28.606Hz, p95 182.15ms. HAL profile exposes the main issue:
~40,501 draws/31 frames in the final steady5.031s window, ~1,306 draws/frame,
~804k submitted vertex/index elements/frame. Draw calls alone53.35ms/frame,
texture/sampler commands12.90ms/frame, framebuffer/clear commands8.16ms/frame.
Earlier scene windows also stall in buffer upload/clear. Context release and
eglSwapBuffers are tiny; do not pursue persistent EGL ownership as the bottleneck.
All unforced cleanup PASS. Final inventory07:23:02:48files/56,261,427B;
90run dirs/27releases/one dataset; metadata retrieved/hash-verified. Menu3401,
saver0/SD2rw/no owned resources. Observer14836 terminal0, game19781 terminal1
only for speed; finalizer38036 terminal0. No active device workload.

Packed integer-texture read optimization is implemented: fewer texel fetches
for aligned/unaligned vectors/matrices, packed tfrag records and early tie LOD
rejection. Exact native GPU readback **071516-26f6cb50519d PASS**, all alignments,
row crossings, zero-padded tails, two updates. Preserved legacy probe marker,
added separate packed-read marker. Native shader helper/pipeline/input-order lane
**071835-07faaceddc58 PASS**. Its preceding071753 raw tests all passed, but stale
host count expected1 instead of the existing2 input/pipeline tests; checker now
strictly requires both named tests and count2. Frozen ARM **071919-build-9af7c737e631
PASS**, same engine binary as070904 with new shader assets; NOT deployed.
Native full scene **072645-121c1c164614 PASS**; no separate target speed claim.

**Current implementation is broader world texture-array batching**, to attack
the measured draw count. New `world_atlas.rs` builds bounded128px,8-mip,RGBA8
arrays (max256layers, larger/missing sets fall back); metadata carries layer,
wrap, mip bias/max. Tie/shrub class parts merge in prior texture order; terrain
texture batches merge globally. Existing model matrices, lighting, CPU/GPU LOD,
wind, occlusion and game logic remain. High-resolution texture detail and some
blend ordering are explicit tradeoffs; normal storage renderer unchanged.
Opt-out switches in dev-switches.md. Array view layouts are used even for
single-layer fallback in the optional vertex-data feature.
Native tie-only scene **073715-7ce4f084cf36 PASS**, image reviewed and complete:
440->63 class meshes, <=452->68 prepared draws,8967->1467entities,131texture
layers/11,446,780 GPU payload bytes. Geometry triangle/vertex totals unchanged.
Canonical units PASS including layer order, mip/alpha conversion, area filter
and bank-limit fallback. Feature/all-target compile PASS including all-world
arrays. First combined capture074400 FAILS: layer count78 made GLES infer a
cube array. Allocation now pads multiples of6 and single-layer arrays, with
four focused CPU tests. Corrected **074814-67bcb01db36a PASS**, image reviewed
complete. Its matching ARM/device result075430 and newer baked source are
recorded above. Goal remains active,60 target. Older host handles are terminal.

Earlier diagnostic baseline **055436-device-game-7a1dfa714bcd
PASS**, same engine 031325/runtime 040852/dataset 213033 and exact prior frame
da2e982c...; visually same image, all unforced lifecycle/cleanup. Final inventory
06:02:06: 47 files/56,320,159 B, 77 runs/22 releases/one dataset, metadata
retrieved and normal menu 7486/saver0/SD2 rw/no owned resources verified.
Bounded software CPU-clock profiling on the actual owned game succeeds: 1,260
samples/10.09s, zero lost/errors, no debugger or pause. Render thread ~70.7%
CPU, main ~6.8%, two compute workers ~27% each; CPU remains 1.512 GHz, thermal
max sample ~67C. Correct attribution is `cpu-hotspots-elf-vaddr.json`,
`cpu-symbols-inline.txt`, `cpu-inline-hotspots.json`; initial `cpu-hotspots.json`
used file offsets rather than PT_LOAD virtual addresses and is superseded.
CPU culling/extraction/draw-submission costs are leads, not an established fix.

Implemented bounded normal-clock benchmark (`performance.rs`,
`--performance-seconds` on device-game), pipeline-ready + five-second warmup,
raw update intervals/percentiles/game-Hz and final actual window screenshot.
Independent successful HAL presents enabled with explicit logger filter;
goal guard requires >30 FPS, 57–63 game ticks/s and three >30 present windows.
Audio off is explicit; this does not establish all-level/audio/thermal acceptance.
Quality comparisons: internal heights 480/416/360/300/240, AA original/off,
shadows on/off and task threads0..4; physical output stays640x480.
First case **320x240, AA/shadows off**, normal time, 45 seconds, failed as above.

Native feature/all-target check, canonical units (engine85 cases including
new percentile regression), Clippy (baseline warnings) and harness060637 pass.
ARM engine **060908-build-36e3524c6798 PASS**, four ABI cases **061127 PASS**;
binary SHA eec4c29a601f2646e7661058422933d3762c1c65cf5ede57de11875e0c1c1248.
New runtime **060813-build-bridge-runtime-322b5f6b4fb3 PASS**; both advertise
`normal-clock-performance-v1`. USB engine stage **061134-abdd6a648f92 PASS**,
MTP51MB complete; immutable publication **061408-6390c42ede4c PASS**. Small
runtime publication **061411-9457c7ddc0bb PASS**. These new stage/publication
directories and two shared releases have final exact inventory/metadata in062337.

Exact new-runtime ARM/FAT lifecycle test **061216-bridge-vm-dee065fa01db** is
is terminal: all18 ARM/FAT guest cases pass, but its original host aggregate
failed because the host checker omitted the new performance-capability flag
and expected300s instead of345s. Fixed checker; narrow regression-tested raw
revalidation accepts only those exact two stale host errors when every current
raw/provenance/cleanup check passes. Independent **062334-verify-runtime PASS**
preserves the original verdict. New device062337 used this reference successfully.
All earlier host jobs are terminal. Read-only light RSS/MemAvailable/clock/
thermal observer: `work/handheld/access/perf-observer-20261018.py RUN_PATH`;
no heavy smaps/driver dumps during FPS measurement. Preserve benchmark source,
profiles/images and exact SD2 inventories. New tests/CLI changes are tracked
source; do not revert deferred input changes or other prior work.

**Current state: viewer closed at the user's request; broader implementation
goal remains paused.** User confirmed the persistent still image “looks good”,
then explicitly requested “you can take it down now”. **045950 viewing is
complete**, closed at **05:03:32 UTC** by its exact PID/start guarded request.
App/fbv exit 0, forced false; native muOS menu PID 31092 under the original
framework 2133, foreground muxfrontend, screensaver 0 unchanged. No owned
processes or loop mounts remain. Host close/inventory 73608 is terminal 0.
Independent **05:04:48 UTC** check finds the same new menu PID 31092 in state S,
foreground muxfrontend; `menu-fb.png` is visually reviewed and shows the normal
muOS Applications menu. `menu-return.json` retains the capture/hash evidence.
Final exact SD2 inventory: **13 files/350,014 B**, all metadata retrieved and
hash-verified in `device-storage-inventory.json`, `close-result.json` and
`final-retrieved-metadata/`. Ledger **76 runs/22 releases/one dataset**; real
SD2 `/dev/mmcblk1p1` vfat rw. Nothing deleted; user content/firmware unchanged.
The exact run remains under
`/mnt/sdcard/rerac/lab/runs/20261018T045950Z-device-viewing-e1fab1ff839e`.

This was a persistent display of the actual handheld-rendered 043904 frame,
using stock fbv and native app handoff, with no timer. Direct framebuffer at
05:00:35 has exactly equal RGB pixels to the game capture (640×480, SHA
f2f0ac63...), visually reviewed. User's human observation confirms this still
image on the LCD; it does not establish normal live-game controls/performance.
Short unpaused 043904 diagnostic windows logged 7.5–7.8 main updates/FPS,
roughly 130 ms per complete update/render cycle; individual GPU frame timing
and sustained independently counted presentation rate remain unmeasured.
Do not resume implementation from this status question. Next work when resumed:
HH-03 controls/audio, then whole-stack memory and performance feasibility,
normal play/persistence/transitions, package and broad acceptance.

Previous 043904 is **fully complete**: game/hold/capture all terminal, frame 180
matches prior da2e982c..., all unforced lifecycle/cleanup/menu checks pass.
Final inventory **04:47:19 UTC**, 47 files/56,320,377 B,
75 runs/22 releases/one dataset; all metadata retrieved and hash-verified.
Independent same-boot check found menu 19267, saver 0, real SD2 rw and no owned
processes/loops. Its former active snapshot below is historical.

**Historical 04:37–04:47 UTC requested timed demo (complete):**
At 04:37 UTC, after pausing the goal, the user explicitly requested “Can you
please show me now”. This authorizes only the viewing repeat and its cleanup.
Run **043904-device-game-b0155637f5c2** uses the verified engine 031325,
runtime 040852, reference 040909 and complete SD2 dataset 213033. It is active
with a bounded 120-second scene hold, direct framebuffer watcher and final
exact-inventory/menu-cleanup collector. Host handles: game 81678, hold 25312,
capture 62010, final inventory 30097. Do not resume controls/build work.
**04:45 UTC viewing result:** scene held at **04:44:53**, exact owned game
PID 15876/start 1152856; guardian 17538 automatically resumes it at **04:46:53**
(9:46:53 PM Pacific). Direct physical framebuffer capture at 04:44:58 shows
Ratchet/wrench in Veldin with the robot/world, visually reviewed in
`043904/viewing-fb.png` and `framebuffer-visual-review.json`; native foreground
is rerac.aarch64 and the active 640×480 display scans that buffer. User notified
while visible. Capture 62010 is terminal 0. Game/hold/final inventory remain
bounded and will finish automatically; inspect `result.json`,
`storage-retrieval-result.json` and `demo-hold.jsonl` for final state rather than
assuming this timestamped active snapshot remains current. All ordinary new
device files stay in this one declared SD2 run; no new release/dataset or user
data changes. The broader implementation goal stays paused.
An initial local attempt 043807 failed before device writes because rerac-dev
lacks /runtime; the corrected command uses rerac-handheld-device. Its unused
waiting helper was identity-guarded and stopped; host 54620 terminal 255,
cleanup receipts retained. Approval auto-review initially confused the paused
goal with this later explicit demo request; the same scoped action was approved
after its current authorization was made explicit.

**04:31 UTC final display result:** Veldin **041732 PASS**, frame 180/94 active
pipelines, exact prior PNG SHA da2e982c..., visually reviewed. All exits 0,
no timeout/force and all native menu/runtime/memory/loop/IPC cleanup unforced.
Guardian resumed at 04:24:51; game 98715, hold 50940 and capture 94204 terminal.
Independent **04:27:02** check: same boot, menu 3042, saver 0, SD2 rw, no owned
loops/processes. Exact inventory **74 runs/22 releases/one dataset**, all new
metadata retrieved/hash-verified: game 47 files/56,320,519 B; EGL 041652 44 /
57,128,764 B; probe/runtime upload runs 3 / 449,303 and 3 / 449,223 B; runtime
4250... 13 / 360,316 B; probe 1aa0... 13 / 179,654 B. Inventory and cleanup
receipts are in 041732. Nothing deleted; no final device inventory remains
pending. The direct game framebuffer proof below remains valid; independent
human LCD reply is still pending. Do not rerun another display demo for a green.

New unbuilt controls source: `RC_INPUT_TRACE` now samples in an explicit Observe
phase before deterministic live-input clearing; gameplay samples after Clear.
Previously the unordered reset could hide input from the trace. Added a real
schedule regression covering keyboard + gamepad analog/button state, both normal
and filtered input. `--platform-input-probe` uses the production gilrs/Bevy/
libpad2 adapter in a bounded 45-second mode with JSON change packets, without
loading game data or graphics. Native all-target feature check (9583), canonical
workspace units via test-quick (99712) and Clippy (18113) all returned 0;
Clippy retains baseline warnings. These checks finished before the pause;
no new engine candidate or device input result yet. Current verified engine
remains 031325; current verified runtime is 040852. Next implement/exercise the
typed device input lane, platform-boundary injections and complete pad-byte
checks, then namespace/game audio and normal play, when the user resumes the
broader implementation goal.

**First verified game framebuffer, 04:23 UTC: the display fix works.** Active
Veldin viewing **041732-f4b8122bb255** is held **04:23:21–04:24:51 UTC**, game
PID 32396/start 1023674, guardian 1670. At **04:23:26**, direct stock fbgrab of
the physical display framebuffer shows **Ratchet holding his wrench in Veldin,
with the robot in the foreground**; visually reviewed, complete 640×480 PNG,
SHA `160e16b988843b25ba80cbea0ae79a6a04b27da7e5116690aae23764157e7482`.
The display controller still scans the original framebuffer layer at 640×480,
but its actual pixels now contain the game, replacing the stale menu. This is
stronger than the prior drawable captures. Human LCD confirmation is separately
pending; the user was notified immediately and asked again during this hold.
This intentionally paused viewing is not a normal performance/memory result,
and this snapshot precedes deterministic frame 180; do not compare those two
different times as a fidelity pair.

**Do not launch another demo.** Let the exact guardian resume at 04:24:51, then
finish existing game 98715 and hold 50940, collect final frame 180/logs/lifecycle
and exact SD2 inventories noted below. Capture watcher 94204 is terminal 0;
`held-display-state.json`, `capture-held-device.py`, `viewing-fb.png` retain the
digital panel-buffer evidence. Return to controls/audio after cleanup and
document this successful display result in the HH-03 row. Whole goal remains
active: no controls/audio/play/persistence/performance/whole-stack budget or
general fidelity acceptance yet.

**04:19 UTC active state:** corrected physical EGL **041652-88799846650b PASS**:
Mali-G31 ES 3.2, native SDL state present on worker, one checked worker swap,
16 main-thread swaps, exact 307,200 pixels/shared texture, all exits 0 and
unforced native menu/runtime cleanup. Image visually reviewed. New runtime
**040852-2d2b3f304979** manifest SHA
`9c317befa6a0d14a30eba23a54fbc024544103a8721f54508a46cd195340f44b`,
SD2 release `sha256-4250e7be03b16097ff6a550004497e3f42ccc0e85c268ba32889a0e5a7e5afa7`.
All 18 ARM/FAT controller cases **040909 PASS**, including both namespace routes
and actual recorded muOS mapping/PipeWire profile; independent **041644 PASS**.
Final EGL probe **040808-151eaedd8183** manifest
`3aa64c87ad0a7773e9e2c47ed4a0d4090f90d1d9e7be524171b36c4355162195`,
SD2 release `sha256-1aa0dc79cafd4db05c4e5563a786adcad90d0f2b9c24b8a8fe0d49cc2249bf20`.

**Full Veldin viewing 041732-device-game-f4b8122bb255 is running**, unchanged
verified engine 031325 + corrected runtime 040852 + passing reference 040909 +
dataset 213033. Host game **98715**, viewing guardian **50940**. Hold source is
the preserved exact-PID/start/argv/ancestry checked helper, 90 seconds after
shader readiness plus five seconds of real rendering; automatic resume remains
bounded if SSH disappears. At 04:18:56 full-byte dataset verification is still
running before the device run directory exists. Watch `demo-hold.jsonl` for
`scene-held`, notify the user immediately, inspect active display layers, and
obtain the human LCD observation. Current user question is still pending; do
not claim physical LCD acceptance before evidence. Do not repeat another old
runtime demo. After this run, collect final result/PNG/logs and exact inventories
for its root, 041652 root, its `device-egl-probe-upload` and
`device-egl-runtime-upload` directories and the two new shared releases.

**Confirmed cause / active validation, 04:11 UTC:** strengthened physical
worker-swap probe **040610-device-egl-48f6ff81d006 FAILS as expected** on frozen
runtime 221724: native SDL window absent on the worker, then exact SDL error
`The specified window has not been made current`. Client/controller 2, no
timeout/force, complete unforced runtime cleanup. Preserve this negative result.
Adapter source now captures the native SDL window on the initialization thread
and binds/unbinds the known backend context through `_SDL_GL_MakeCurrent`, while
recursive SDL/foreign context calls retain native EGL dispatch. It preserves
MALI's surface rotation/display notification. New runtime **040852-2d2b3f304979**
build/ELF checks PASS; new receipt capability `native-sdl-thread-binding-v1`.
**040909-bridge-vm-0bc6766f8985 PASS**, host handle 38954 terminal, exact new
runtime and all 18 ARM/FAT routes plus explicit muOS platform environment checks.
Final probe candidate **040808-build-egl-151eaedd8183 PASS** now requires one
checked worker swap in addition to the 16 original swaps and texture handoffs.
Native **040911-egl-native-1ea5d806a9cc PASS**, real Radeon ES 3.2, all exact
triangle pixels, worker swap 1, unforced cleanup; image visually reviewed.
Full harness **040849-0f89e99c16d8 PASS**, 206 tests. Earlier 040733 harness failed
because fake native-driver tests lacked the new SDL dispatch symbol; the fixture
now declares it and still aborts if those native-only paths call SDL. Actual SDL
thread-route validation is the physical probe, not this fake driver.
Read-only inventory at **04:09:56**: same boot, menu 21464, saver 0, SD2 rw,
no owned loops/processes. Exact directory ledger **70 runs/20 releases**;
035338 has 47 files/56,320,048 B, 040610 has 42/55,898,438 B, metadata retrieved
and hash-verified. Additional upload directory
`20261018T040610Z-device-egl-probe-upload-48f6ff81d006` is listed in the exact
directory ledger; its supplement now records three files/449,297 B and probe
release 4267... thirteen files/179,486 B, metadata retrieved/hash-verified in
040610/storage-supplement. Nothing deleted; dataset/user files intact.

Viewing repeat **035338-device-game-4497ac5e0ae2** completes the same actual
Mali scene and unforced lifecycle (host game 55949/hold 51327 terminal 0), but
the 04:00:16 framebuffer capture during the hold shows the stale 08:57 muOS
Applications menu. Display metadata shows only the original framebuffer layer.
Both images visually reviewed; actual game PNG exactly equals da2e982c...
Physical display remains unverified; user observation question pending.
`physical-display-review.json` records this discrepancy. Strong diagnosis:
Crusty's swap calls `_SDL_GL_SwapWindow`, which checks SDL's thread-local current
window; the current EGL adapter binds native EGL directly on render workers
without updating SDL TLS. Exact firmware `SDL_GL_SwapWindowWithResult` at
0xcb0a0 proves the TLS check; MALI_GLES_SwapWindow at 0xdfb80 also rotates native
surfaces and notifies the display thread, so bypassing SDL's native backend is
insufficient. Upstream SDL 2.28.5 source matches the TLS condition. Extend the
thread probe to check SDL TLS and a worker swap, then synchronize SDL binding
in the scoped adapter and verify the final display. Earlier probe only uploads
on a worker; all its swaps are on the initialization thread.

Viewing repeat details (03:53 UTC): **035338-device-game-4497ac5e0ae2** uses
the same verified engine/runtime/data in response to the user's request to see
the scene on the device. Host helper `start-viewing.py` starts the preserved
identity-guarded viewing hold with a 90-second guardian. Scene held at
**03:59:28 UTC**, owned game PID 14309/start 880418, guardian 15975; automatic
resume due **04:00:58 UTC**. User notified at 03:59:49, fresh LCD observation
question pending. Physical LCD observation and final lifecycle/inventory remain
pending. Host handles: game 55949, hold 51327. Do not
mistake launch or drawable capture for the user's physical observation.

Audio routing prerequisite **035048-device-audio-route-3ae84b687e5c PASS**:
stock ALSA default open fails with private XDG alone (-112, Host is down),
but opens/closes with results 0/0 when only `PIPEWIRE_RUNTIME_DIR=/run` is
added. The loaded closure includes stock libasound, its PipeWire plugin and
libpipewire. No samples written; this is not game/speaker playback acceptance.
PipeWire PID 1672/start 486, hardware parameters (44100 Hz/S32_LE/two channels)
and `/etc/asound.conf` hash remain identical. New `device-audio-route` lane and
negative report tests pass the full harness, check-all and Clippy in **035012**.
Current unbuilt runtime source now applies this measured route in the explicit
muOS profile, including non-graphics clients, records `PIPEWIRE_*` in client
receipts and advertises `muos-pipewire-route-v1`. Foreign ALSA/PipeWire/Pulse
overrides are removed before constructing the scoped environment. Harness
**035744** caught inherited PipeWire settings; corrected source passes all
206 tests in **035820-harness-e6c97df64ec0**. No new runtime candidate or ARM
namespace/game audio result yet; finish the VM profile cases before deployment.
Exact SD2 run inventory: eight files/453,422 B, all
retrieved/hash-verified; ledger now 67 completed runs/19 releases/one dataset,
plus active viewing run above. No device files deleted.

Latest steering (2026-10-18, 03:46 UTC): user asked to **show Veldin on the
physical handheld now**. This is the immediate subtask; controls work resumes
after the demo. Viewing run **033716-device-game-3ab4da293d03 PASS**, using last
verified engine 031325/runtime 221724/reference 221759/dataset 213033, unchanged
content/limits. Full actual Mali scene/frame 180/94 pipelines, exact PNG equals
031733, SHA `da2e982ca1e8378e520a9fb54097f0d9a20f214722081eaeceb09785d00ca6de`;
visually reviewed, clean graphics log and all client/worker/controller exits 0,
unforced native menu and runtime/memory/loop/IPC cleanup. Deliberate display hold
**03:43:05–03:44:20 UTC** stopped only owned untraced game PID 2111/start 781893
after pipeline readiness + five seconds, then resumed via bounded guardian 3791.
Source, JSONL and clean SSH exit retained. **No debugger**; this paused run is
not normal performance/memory acceptance. User was notified while held and an
async question asks what their LCD showed. **No answer yet: physical panel
output remains unverified.** Do not claim the user saw Veldin without that reply.
All 51436/65277/12378/27925 terminal. Latest exact SD2 inventory **66 runs /
19 releases/one dataset**, new run 47 files/56,320,115 B, all metadata retrieved
and hash-verified. Independent 03:45:04: same boot, native menu 4993 under original
framework 2133, muxfrontend/saver 0, SD2 rw, no owned loops/processes. No directory
pending final inventory; existing releases/dataset/user files unchanged.

Controls work before steering: read-only host evidence
**032840-input-audio-inventory-253c609d7ae4** records current evdev/udev, SDL DB
and ALSA/PipeWire routing. Existing engine detects muOS-Keys but has no mapping.
Firmware SDL row cannot be copied directly: gilrs orders BTN_* before keyboard
keys (SDL uses ascending keys), and its parser rejects volumeup/volumedown.
Current unbuilt runtime edits add an explicit `rg40xx-h/muos-2601.0` profile,
corrected gilrs indices, `muos-gilrs-mapping-v1` receipt capability and automatic
profile selection only for that new capability. Existing runtimes keep their
prior behavior. Added independent Linux-code mapping tests and engine
`RC_INPUT_TRACE=1` packet-change diagnostics (reads live platform input even
when deterministic gameplay ignores it; no injection/change).
**033535-controls-checks-8b48cfa474bb PASS**: full Python harness, feature/all-target
check and engine units; exec61044 terminal. No new runtime/engine candidate has
been built or physically tested for these edits. VM controller cases still
need the explicit profile added/exercised; finish native checks/Clippy and new
runtime VM validation before normal use. Audio has not been changed: stock
ALSA default points to PipeWire, daemon1672 owns card0 at44100/S32LE; pathname
socket `/run/pipewire-0` exists. Private XDG runtime may need scoped discovery;
the measured connection check above now resolves that discovery question.
Preserve that daemon/configuration.

Historical completed continuation (03:26 UTC): **the broad goal remains active**.
Previous goal turn made progress (normal Mali scene/lifecycle pass and measured
mapping policy); this continuation audits accounting and implements a measured
source-data lifetime fix. **031733 full device scene/lifecycle PASS, but no
peak-memory improvement or whole-stack budget pass.**

`Lumps::forget_unused(root)` drops only cache-owned Arcs for that data folder,
returns removed entries/payload bytes, preserves live identities and disk cache.
The zero-storage GNU/Linux first-update-per-generation reclaim calls it once
before trimming. First native control **030839-d2206d33c282** released only
4 entries/1,641,920 B: `interact_render::class_blob` had a second static cache
pinning the entire 16,766,912-B core after startup. That duplicate owner is now
removed; ordinary rc-data requests still share resident data. Later requests
reload evicted bytes normally, without per-frame eviction. Final native
**031130-8f109fa55e39 PASS**, releases **5 entries/18,408,832 B**, zero changed
RGBA pixels vs 022908, SHA `db0234787e062253b0669ac72559df348d6ba8d66062f703c4c2c2e032886787`.
Both native controls visually reviewed, clean real Radeon ES/zero-storage logs.
This is payload lifetime, not measured target RSS reduction.

Checks **031108-core-lifetime-checks-c3677d0e5cdd PASS**: all units 1,039 passed /
4 ignored; feature/all-target check, check-all and canonical Clippy. Data checks
**030813-lump-reclaim-checks-1c9b483787bf PASS**, 8 tests including two new
live-Arc/root-isolation/reload/disk-cache lifecycle cases and all-19-level cache
roundtrip. Historical missing digest baseline unchanged; none regenerated.
ARM **031325-build-22f9b3e02961 PASS**; all 1,275 selected product inputs match
native 031130. Binary 201,131,768 B / SHA
`22de4f2fe2bcda79487bf704f37b499db06b8075a65aade9e9eb881378b07002`,
manifest `5396a70da2338455374d64122c45478c8e79da12ba2a219ed58d14c87b50d61c`.
Four ABI cases **031528-c82cb0826a65 PASS**; selected ARM data binary
**031533-ca7503bc37bf PASS**, all 8 cases including new lifetime checks and
all-19-level cache roundtrip. This subset does not replace the earlier full
portable gate. Stage **031609-8bccf81b8321**, USB MTP and publication
**031704-e948cad41eb0 PASS**. Archive 50,767,057 B / SHA
`c1ecd073be84045b001d92248ef604b9205515b7a4b9376e2e1d17abeaa08cd2`,
shared release `sha256-6b42bbe7e4150af45c74db1f1e109ef4f47314a5dfc9d637e536bf35a0f91374`.
Device **031733-device-game-222345127697 PASS**: full unchanged Veldin/frame 180,
**94 active pipelines**, no unexpected graphics errors, client/worker/controller
0, no timeout/force, all runtime/memory/loop/IPC cleanup and native menu return
unforced. Actual PNG visually reviewed, **zero changed pixels vs 024323**,
SHA `da2e982ca1e8378e520a9fb54097f0d9a20f214722081eaeceb09785d00ca6de`.
Actual source eviction confirms **5 entries/18,408,832 B**. Yet sampled process
PSS peak **638.08203125 MiB**, prior 633.78125; kernel cgroup peak
**563,400,704 B / 537.30078125 MiB**, prior 535.24, zero memory/memsw failures at
unchanged 600-MiB limit. This does **not** prove reduced loading peak. Current
snapshot process + native-driver estimate **749.23828125 MiB** (driver 111.15625),
minimum sampled MemAvailable **234.84765625 MiB**. All 71 raw samples / 30 active
retained; sample duration max 0.7394 s, sequential five-second sampling, not exact
peak or normal audio-enabled play. At peak DMA metadata has two global ION exports totaling
14,745,600 B; device small/large pools zero, context pools raw retained. These
categories require ownership/deduplication before summing. Summary, per-process
breakdown, strict old/new actual image comparison and visual review in 031733.
Do not add more allocator knobs or claim payload release as peak RSS savings.

Ordinary host desktop-storage
Veldin **031756-a9d361285024 PASS**, visually reviewed, no graphics errors;
image exactly equals historical native mode A (`7d8967f5...`). Strict paired
source/fixture/settings comparison **032006-7987ae126bf3 FAILS 1,442 pixels /
max channel 23**, same prior two-mode variation versus texture mode B. Preserve
the failed receipt; no general renderer-fidelity claim. All build/test/transfer/
game/observer/inventory jobs terminal; host validation display idle. In
particular 85042/33003/35898/21410/2741 are all terminal, no debugger attached.

GPU audit **030831-gpu-accounting-audit-c659495be800**: all 4,578 observed Mali
mappings across 30 active samples have zero PSS. Target native-allocation helper
updates the DWARF-matched used_pages fields. Imported/alias memory does not
justify a blanket native-page overlap discount. Prior 024323 process+native
driver estimate **744.40 MiB**, nominal 94.40 over provisional 650; exact peak,
in-flight requests, pools/reclaimable/imported/kernel coverage remain open.
New read-only DMA/ION metadata inspection passes at idle menu; that audit writes
nothing on device. The exercised observer adds bounded external allocator/pool metadata
and sample start/end times, retained under that audit. JS store
`handheld_observer_command_external` points there; older helpers/templates intact.
Latest exact device inventory **65 runs / 19 releases / one dataset**, all metadata
retrieved/hash-verified in 031733. Stage 031609: 3 files / 51,213,865 B;
publication 031704: 3 / 453,650 B; game 031733: 47 / 56,319,776 B; shared 6b42...
release: 38 / 201,340,788 B. Independent 03:24:09 check: same boot, menu 21979
under original framework 2133, muxfrontend, saver 0, real SD2 rw, no owned
processes/loops.
Nothing deleted; no directory pending final inventory. Installed settings,
user files, original dataset and firmware preserved.

**Next:** move HH-03/M2 controls/audio forward through the existing managed
runtime and prepare normal-play/PCM/unique-card coverage, with complete memory
observations. Raw source lifetime is now measured/tested; pipeline/runtime/ECS
and selected feature ownership remain memory leads. Preserve the provisional
budget and all existing failures; whole-stack memory, general fidelity, normal
play/save/load/transitions, package/VM integration, sustained performance and
physical acceptance remain open. Do not replay unchanged captures for another
green or start further allocator tuning without new ownership evidence.

Historical 02:59 UTC snapshot:
**024323 device-game PASS without debugger**: fixed initial glibc 128-KiB mmap
threshold, full unchanged Veldin/Mali/frame180/91 active pipelines, no unexpected
graphics errors, client/worker/controller exit 0, no timeout/force. All runtime,
memory/loop/IPC and native-menu cleanup unforced; parent limits unchanged.
Actual PNG visually reviewed and **exactly equals pre-policy actual 021618**,
SHA `da2e982ca1e8378e520a9fb54097f0d9a20f214722081eaeceb09785d00ca6de`.
Keep the older 1,442-native/1,509-Mali two-mode variation open; this policy itself
has zero changed pixels on both matched native and actual-device comparisons.

Actual memory: kernel cgroup max **561,242,112 B / 535.24 MiB**, both memory and
memsw failcnt **0**, unchanged 600-MiB limit. Prior 021618 max 598.34 MiB. These
are two observed runs, not a repeated bound/performance comparison. Five-second
sampled owned-process PSS max **633.78125 MiB** (648,992 KiB), versus previous
681.703125; **not full 650-MiB budget acceptance**. Raw driver at that sample
110.6171875 MiB; undiscounted addition 744.40 MiB is not an exact total because
import/mapping coverage/overlap remains unaudited. Minimum sampled MemAvailable
**239.16015625 MiB**; initial verification phase about 838.58 MiB available,
mostly reclaimable file cache, no swap. This is sequential sampling, not exact
simultaneous peak, settled play, audio or performance evidence. Existing capture
lane has audio disabled and deterministic input; controls/audio are unverified.
`memory-observer-summary.json`, `peak-process-breakdown.json`, all raw rows/source,
`mapping-policy-image-comparison.json` and visual review retained in **024323**.
Peak process split: engine **566,499 KiB / 553.22 MiB**, helpers **82,493 KiB /
80.56 MiB** (Python helpers about 46 MiB, bridge/seatd/shells remainder). No helper
was excluded to manufacture a budget pass. Further work should use this split.

Read-only GPU pool inspection **024839-gpu-pool-inspection-fcb91b32b431**, SSH
58089 terminal 0, finds device `/sys/devices/platform/gpu`: all 16 current
mem_pool_size and lp_mem_pool_size values **0** at 02:48:40, while game active.
Max-size values retained raw (16,384 / 32 per group); no unit/byte claim for
them. Per-context counters also in observer. This is one snapshot, not complete
GPU accounting. No mem_view/raw memory dump or device writes during inspection.

Latest exact SD2 inventory **62 runs/18 releases/one dataset**, all metadata
retrieved/hash-verified in **024323**: stage **023821-6325ee948d05** 3 files /
51,236,325 B; publication **024239-e16ba7b0a14e** 3/453,650 B; game
**024323-d0e0c6dea55b** 47/56,319,634 B; shared release
`sha256-1ba9d1b84ad31b3d304c7bb84a18cd138422a52e18a7922f69a967a1ba32897f`
38/201,550,948 B. Nothing deleted. Independent 02:57:25 post-cleanup: new menu
29488 under original framework 2133, foreground muxfrontend, saver 0, SD2 vfat rw,
no owned processes/loops. No workload/build/observer/debugger job remains live;
81067/7766/12260/62518/94605/2768/35588/58089/28038 are all terminal.

Current verified ARM is **023259-build-6607f8376240**, source-matched native
**022908-4ddc1f54a217**, with four ABI cases **023602 PASS**, SD2 publication
024239 PASS. Exact binary/manifest/hash/source receipts recorded below. Current
source includes shared immutable animation keys, phase-aware reclaim, fixed
mapping threshold and correct AppExit propagation. No code edits after its
checks/build; `git diff --check` passes. No commits/deletions/firmware/global
allocator/kernel tuning; only the texture renderer's own Linux/GNU process
sets the threshold, before data/worker startup. Arena count unchanged.

**Next:** audit complete GPU/import/mapping/pool overlap and classify the real
whole-stack gap before changing more allocator knobs. Preserve the full objective:
M2's remaining controls/audio/probe scope, M3 normal play/PCM/unique-card
save-load/transition peaks and full memory feasibility, M4 installable PortMaster
package/VM integration, M5 all-level fidelity/reproducibility/low-memory/long
regressions, M6 physical controls/panel/audio/sustained timing/thermals/30-min
acceptance are **not complete**. Do not claim playable port or 650-MiB success
from the Veldin capture. Measured remaining leads: cache-only decoded lumps
18,408,832 B; unused ECS payload ~26.55 MB (not RSS; private prepass type), and
deliberate feature pruning with equivalent desktop feature graph (plan §4/§7).
Read actual types before edits: Bevy's private PreviousGlobalTransform wraps
Affine3A; updater checks changed ticks and runs for active Camera3d/ShadowView.
Do not assume unconditional per-frame transform writes or unsafe-cast private
components. See 021618/memory-followups.json, exact installed Bevy source and
the preserved native allocation profiles before selecting a fix.

Historical 02:41 UTC snapshot:
Mapping-policy ARM **023259 PASS**, native/ARM selected product-source hashes
all 1,275 identical. Binary 201,341,928 B/SHA
`e78937f51731e5b8db9e6e6bf9e3c85734ab2eb8b6a537888b06a63e836a2b0e`,
manifest `20b45172f1168af6e5ccf6b31ad5d5f110b66316c36c9ed423a1e8b87ae25bdf`.
Four ABI cases **023602-503256f6dac7 PASS**. SD2 stage
**023821-6325ee948d05 PASS**; archive 50,789,556 B/SHA
`a868d52feea07d0d0d5a3a8c16292842e8056120d4c00068f984db4aa49a49bd`,
expected release `sha256-1ba9d1b84ad31b3d304c7bb84a18cd138422a52e18a7922f69a967a1ba32897f`.
MTP mount is currently present; transfer active **62518**. Publish only after
its hash receipt passes. 81067/7766/12260 terminal. No new game started.
Stage is the 60th registered SD2 run; new inventories pending, prior complete
snapshot remains 59 runs/17 releases/one dataset. Existing menu remains idle.
Use `handheld_observer_command_policy` for the next game (all phases and raw
system/CMA headroom). No debugger, same full level/runtime/reference/dataset and
600-MiB ceiling; no change to that workload to obtain a pass.

Historical 02:33 UTC snapshot:
**Uninstrumented 021618 device-game PASS** with early prepare reclaim and AppExit
fix (ARM 020937). Full actual Mali Veldin/frame180/91 pipelines, clean client,
worker/controller 0 and all unforced runtime/memory/loop/IPC/native menu cleanup.
No debugger attached; observer only. Actual 640×480 PNG visually reviewed,
SHA `da2e982ca1e8378e520a9fb54097f0d9a20f214722081eaeceb09785d00ca6de`.
It differs from old Mali 000244/015415 in **1,509 pixels**; native has the known
1,442-pixel two-mode issue. Preserve exact failures; no full fidelity claim.
Initial prepare trims release ~62/15/62 MiB point RSS, fourth ~151 MiB; counts
are phase observations, not peak reduction. Cgroup max **627,400,704 B** (about
598.34 MiB), memory and memsw failcnt **0**, unchanged 600-MiB limit. Still
**process PSS sampled peak 681.70 MiB**, 31.70 above 650 before complete GPU
accounting; driver 110.04 MiB at that sample. Budget/audio/controls/speed remain
open. No revised budget/ceiling. 70112/87236/33396 all terminal.

Latest exact SD2 ledger **59 runs/17 releases/one dataset**: stage 021221
3 files/51,237,811 B, publication **021522-4b16069cf651** 3/453,650 B,
game **021618-2188d8dab0e0** 47/56,319,549 B, shared d764... release
38/201,539,420 B. All inventories/metadata retrieved/hash-verified in 021618;
02:24:50 independent check: menu 9678, foreground muxfrontend, saver 0, SD2 rw,
no owned processes/loops. Nothing deleted. MTP first copy failed before data
because old mount was gone; remount and same guarded stage succeeded (67422).

**New measured lead implemented, not yet on device:** Linux/GNU texture-renderer
startup fixes glibc's **M_MMAP_THRESHOLD at initial 128 KiB**, before data loading
and Bevy/driver workers. One process-local setting; **arena count, kernel/cgroup
limits, content and renderer work unchanged**. Default threshold's dynamic growth
can strand later large temporary buffers in arenas. Actual glibc free arena
bytes remain ~310 MB after loading. Primary API reference:
https://sourceware.org/glibc/manual/latest/html_node/Malloc-Tunable-Parameters.html
Do not add an arena cap or new knobs without measurement. Function in
`heap_reclaim::configure_allocator`, called after CLI/data-root validation in main.
Checks **022901-mapping-policy-checks-5aeea4d90fa1 PASS** (feature/all-target,
check-all/canonical Clippy), native **022908-4ddc1f54a217 PASS**, visually reviewed,
**zero changed pixels vs pre-policy 020330**, clean real Radeon ES/zero-storage
log. Later native RSS samples lower (not target/peak/benchmark proof); allocator
receipt shows mmap 208,609,280 B versus older 16,769,024 B at comparable loaded
diagnostics, arena reduced. All job 24399 terminal.

ARM policy build **023259-build-6607f8376240** active, exec **81067**. Do not edit
compiled inputs. After success run ABI, native-source hash comparison, new SD2
stage/MTP/remount if needed/publication and full uninstrumented Veldin with same
runtime/reference/dataset/600-MiB ceiling. New JS helper
`handheld_observer_command_policy` uses AST-checked template in **022901**:
all three reclaim phases plus raw MemAvailable/cache/swap/CMA values from
/proc/meminfo. Original/early templates and helper stores remain intact.
No device workload/observer/debugger is live; latest device is normal menu.
Other measured future leads in **021618/memory-followups.json**: 18,408,832 B
cache-only decoded lumps (confirmed actual ARM 015415), ~26.55 MB unused ECS
component payload (not RSS). No eviction/private-component change implemented.
Read fallback `scene_render::actor_joint_lists` and add held-Arc/per-root/reload
tests before selecting eviction; avoid another speculative private Bevy API.

Historical 02:14 UTC snapshot:
ARM **020937 PASS**, all 1,275 selected product inputs exactly match native
020330. Binary 201,330,400 B/SHA
`3cc0d7d555efdaa89a838d869f4a96b28e274c2de14c1edf5dba6a0be9e1b63f`,
manifest `65b45c6bbf82dc5a8556532ac923edcc9e398383d35d1ff5f8a75f72aaeee63b`.
Four ABI cases **021213-efb2d165dbcb PASS**. SD2 stage **021221-0b888386308a PASS**,
archive 50,791,003 B/SHA
`1447ce28e1115d9f3237e28ab13e9f5e382a3c64cf6b12533ab12a1627e382c5`.
Expected release `sha256-d7642540ce883cd3b7b38f72876574c3bec28ad6b2c86eebc47ce5f4280de51a`.
First MTP attempt fails before copy: prior mount gone. `gio mount -li` finds
same serial/current USB endpoint 001/014; remount succeeds. Guarded copy is
retrying the untouched existing stage; no completed archive was overwritten.
29288/52579/23728 terminal. No new game started yet. Stage adds the 57th SD2 run;
final exact inventory/metadata still pending. Publication/game only after USB
hash verification. New observer helper store remains `handheld_observer_command_early`.

Historical 02:11 UTC snapshot:
Earlier reclaim checks **020312 PASS**, exec 84803 terminal: feature/all-target,
check-all, canonical Clippy, units, vertex-data-native and native Veldin.
Full native **020330-683230ddb5e5 PASS** for scene/logs, visually reviewed, but
default strict comparison to 013923 **FAILS 1,442 pixels**. Preserve this failure;
do not claim general exact fidelity or mask/tolerance acceptance. It produces
the exact existing alternate image SHA `db0234787e062253b0669ac72559df348d6ba8d66062f703c4c2c2e032886787`
seen in diagnostic-only 003617, versus primary `7d8967f5...`.
Paired frozen **old 013923** and **new 020330** with identical `--trace-mask`
settings both PASS scene/log checks and produce **zero differing pixels**:
**020624-5c62430a2807 / 020645-4378b82de702**, driver 39922 terminal.
Thus the preserved prior binary also produces the alternate image with the
read-only trace. Exact two-mode reproducibility remains open for M5; don't
attribute its cause to reclaim or assert bin ordering as proven. Both traces
have five unsorted within-bin entity lists, identical between the two captures;
view IDs/order differ. Comparison/difference image and original controls retained
in **020624-early-reclaim-order-controls-1ce28680a206**; difference visually viewed.
Continue independent target-memory work with the existing variance explicit,
not a relabeled default-fidelity pass.

New ARM build **020937-build-60977cdc7f62**, exec **29288**, is active. Includes
earlier prepare boundary/final reclaim and AppExit fix; no compiled input edits
during it. After build: ABI, USB SD2 stage/publication, then uninstrumented full
Veldin at unchanged runtime/reference/data/600-MiB ceiling. New read-only observer
template alongside this build observes **all three reclaim phases**, AST checked,
old 234618 template preserved. JS store `handheld_observer_command_early` uses
it; substitute only RUN_NAME once with the new game ID. Original observer store
remains intact. No device game, observer or debugger process is currently live.
SD2 remains exactly 56 registered runs/16 releases/one dataset; current ARM is
host-only until a new stage. All previous jobs 84803/16979/39922 terminal.

Previous 02:05 UTC snapshot:
**015415 diagnostic device-game PASS**: full actual Mali Veldin/frame 180,
91 active pipelines, clean client/controller exit 0 and all unforced runtime,
memory/loop/IPC cleanup/native menu return. Actual 640×480 PNG visually reviewed,
**exactly equals actual 000244**, SHA
`d78e0739ce09dc7dc19348f44355642275dba302bbdee91efc5fa4e46ce36061`.
GDB intervention means this is functional evidence, **not ordinary-run memory,
speed, physical LCD, controls/audio or M3–M6 acceptance**. Initial render reclaim
RSS 723,644 -> 503,484 KiB (**215 MiB point reduction**), three later batches.
Diagnostic sampled process peak 701.88 MiB/driver 110.03 MiB at that sample;
debugger helper excluded from observed descendants. No total/true-peak/budget pass.
Preserve prior 013801 deadline failure; this does not establish repeatable startup.

Backtrace job **22973 terminal 0**, exact PID 23739/start 162915; binary and
992,300,280-B debug file hash-verified against 013454. Detach state S/TracerPid 0.
Main waits in Bevy renderer_extract; render thread TID 24221 is inside Mali
libGLESv2. No allocation/lock owner proven. Opaque driver unwinding stops after
two frames; GDB's "corrupt stack?" is not proof of game stack corruption. Private
libs unresolved/libbsd mismatch warnings retained; no complete bridge/driver
stack claim. Game subsequently continued/captured; **no manual stop needed**.
93383/21056/22973/36883 all terminal. Independent 02:02:27 post-cleanup: menu
25838 under framework 2133, foreground muxfrontend, saver 0, SD2 rw, no owned
processes/loops. Exact inventory now **56 runs/16 releases/one dataset**:
015415 has 47 files/56,318,236 B, all metadata retrieved/hash-verified. No deletion.

**Earlier reclaim now in source**: after public RenderSystems::Prepare and before
RenderSystems::Render, once per level-generation/new active-pipeline count even
before all shaders are loaded/ready. Existing final-pipeline and first-level
trims remain. Ordinary play independent of capture/diagnostics, no ceiling or
content changes. Includes pending AppExit fix. Initial 020153 check fails on a
private PipelineCache method; preserved/corrected to public schedule boundaries.
Corrected **020312-early-reclaim-checks-7489b51524e4**, exec **84803**, active:
feature/all-target/check-all/Clippy/units/vertex-data-native PASS; full native
Veldin building. No input edits during job. Next: inspect capture/log/equality,
new ARM build/ABI/SD2 USB stage/publication, then **uninstrumented** full Veldin
with unchanged runtime/reference/data/600-MiB ceiling and observer. Do not treat
diagnostic PASS as memory stability. Old ARM 013454 lacks separate AppExit fix.

Historical 01:56 UTC snapshot:
**013801 is terminal FAILED at its 300-s worker deadline**, not a demonstrated
game OOM kill. Client -15 / worker 130 / controller 124, forced false. No frame
or completed pipelines; new render-pipeline reclaim **never reached**. Initial
level reclaim releases 65,068 KiB (63.54 MiB). Process-only sampled PSS peaks
**712.07 MiB**, already 62.07 above 650; driver pages at that sample 110.98 MiB,
not an exact combined total. Final cgroup max 629,145,600 B/memsw failcnt 25,049.
All runtime/memory/loop/IPC cleanup and native menu return are unforced, parent
limits unchanged. Read-only 01:49 check: menu 15501, foreground muxfrontend,
saver 0, real SD2 rw, no owned processes/loops. No further reboot needed.
Live 01:44 inspection in 013801 has guarded PID 11756/start 66038 thread waits:
all main/compute/blocking tasks futex, no userspace allocation owner identified.
Do not call this normal compilation or extend/replay unchanged for acceptance.

**Diagnostic replay 015415-0d77a6b1abba is active**, exec **93383**, read-only
observer **21056**, same frozen ARM 013454/runtime/reference/data/ceiling. This
repeat is specifically for a userspace backtrace, not memory/performance
acceptance (`diagnostic-request.json`). Fresh data verification precedes launch.
Prepared debugger client `014625.../game-stacks.py RUN_ID` reads exact observed
engine PID/start/argv and cgroup, verifies debug server hash, disables inferior
function calls, reads bounded stacks, detaches and checks/resumes only the owned
stopped PID. Invoke through `podman exec rerac-dev python3 -B ...` after game
preparation stalls. Do not restart the live run. If stacks captured, stop only
the exact controller identity with SIGTERM and await verified native cleanup;
diagnostic interruption is not a game pass. Current game/root inventory pending.

Debug tool **014625-debug-server-70962e21bd44**: official Debian ARM64 gdbserver
13.1-3 fetched/extracted in cross container only, ELF closure against pinned muOS
PASS; actual device `--version` PASS. GNU gdbserver binary SHA
`a12ceb6d97d9edb427357081a434828d16b590bc7faf297aa95e4e3eb0e6f0b3`.
Single SD2 lab directory of that name, **3 files/612,163 B**, exact manifest,
binary/license and host `device-storage-inventory.json`; no firmware installation.
Host raw .deb URL/hash, extracted license, ELF logs and deployment result retained.
First sleep control fails due multiline GDB command quoting; child safely detaches
and cleans up. Preserved original source/logs; corrected **stdio-control-2 PASS**:
actual attach/register/backtrace/detach, TracerPid 0/state S afterward, owned
25-s sleep terminated/collected by its guardian. No user/firmware process targeted.
Native dev container installed sshpass 1.09-11.fc43; Dockerfile now declares
openssh-clients/sshpass for reproducibility. No host package installed.

Latest retrieved SD2 inventory before diagnostic replay: **55 runs/16 releases /
one dataset**. 013801 collector retrieves 013651 stage (3/51,227,172 B), 013743
publication (3/453,616 B), 013801 game (46/55,956,537 B), release 87a2... (38/
201,451,708 B); all metadata hash-verified. Debug-tool inventory is additional
55th run; 015415 will be 56th when created. Nothing deleted.
AppExit fix checks **013834 PASS** and native **013923 PASS**, genuine ES 3.2,
full Veldin visually reviewed, exact zero changed pixels versus 013232, clean
exit/log audit. No new ARM build includes this separate fix yet. Source heap
comment clarified after build; no new functional reclaim change. Next engine
change should follow actual backtrace evidence, not another blind heap retry.

Historical 01:40 snapshot:
ARM memory candidate **013454 PASS**, four ABI cases **013640 PASS**, native/ARM
product-input hash comparison matches all 1,275 selected inputs. Binary
201,242,688 B / SHA `371e95167b8911fd9d1accc453aa2b6aee8200d0811ced42a014c61f9aef061c`,
manifest `1e7b37b7e0d884e23bf198e665b53688ddd6fdb20f3824822c556104e7a09c77`.
USB stage **013651-1457c0866cfb PASS**, MTP 50,780,366 B/hash PASS (12701
terminal); publication **013743-5d1abd22f9b7 PASS** (20534 terminal), release
`sha256-87a2f6fd1d8de05d6c250a1fb05e0707c2b201611a514e1656a50252ca9171ef`.
Full physical Veldin **013801-fbb80e19872d is active**, exec **6165**, read-only
observer **69859**, unchanged runtime 221724/reference 221759/dataset 213033 and
600-MiB ceiling. Fresh full 4.21-GB verification precedes native handoff; observer
run_created=false/normal idle GPU baseline during this expected phase. Do not
restart/replay while its handle is live. New SD2 entries (stage/publication/game
and release) need exact inventories/metadata after terminal cleanup.

Separate source fix **after freezing 013454**: `main` returns `anyhow::Result<AppExit>`
and `Ok(app.run())`, preserving Bevy error status instead of discarding it.
Checks **013834-app-exit-checks-88ffdcab3747 PASS**: check-all, feature/all-target,
canonical Clippy, exec 93071 terminal. Native full-scene **013923-269f97d07557**
is active, exec **98169**; exact capture/log audit/review pending. This host
CPU/GPU work is independent of the physical device processors and Cargo caches;
no simultaneous benchmark/performance claim. This fix is **not in 013454**.

Earlier resumed continuation (01:35 UTC):
**Reboot recovery verified** after user reconnected Wi-Fi: 013230 inspection
finds new boot ID `9a37ae5d-7260-4756-974d-56fdf71db7ca`, normal menu 2792,
foreground muxfrontend, saver 0, real SD2 rw, no owned processes/loop attachments.
Pinned inventory **013346-7fbfdf7268f0 PASS**. No alert-message diagnosis needed.

Phase reclaim checks **013034 PASS**: feature/all-target, check-all, canonical
Clippy (existing warnings), 1,039 units/four ignored, and vertex-data-native
**013128 PASS**. Exec 53686 terminal. Native preserved-binary unprofiled control
**013210-54354b548123 PASS**, zero changed pixels from profiled 233701. New phase
candidate **013232-f22c3c5ef438 PASS**, genuine Radeon ES 3.2/zero storage/full
Veldin/frame 180, image visually reviewed, no client errors and **zero changed
RGBA pixels versus 233701**. Comparison/reclaim receipts retained in that run.
Four completed pipeline batches reclaim, not each steady frame; first render
point RSS 1,000,528 -> 771,008 KiB (224.14 MiB). This is native point memory,
not target peak or budget acceptance. ECS-only 003617 remains a 1,442-pixel
outlier, so broad repeatability/its cause remains unresolved; no tolerance pass.
All these native jobs terminal (23314). ARM build **013454-0addd56106b1** is
active, exec **80411**, exact source includes heap_reclaim and ECS diagnostics.
After success run four ABI cases, USB MTP stage/publication, then full device
Veldin with unchanged runtime/reference/data and 600-MiB ceiling plus observer.
Do not edit compiled inputs during the build. Engine AppExit propagation remains
a separate pending packaging fix; no new phase-reclaim target result yet.

Earlier resumed snapshot (01:31 UTC; network/recovery now resolved above):
User acknowledged the reported reset message was consistent with the reboot;
no further alert-message diagnosis is requested. Guarded reboot 00:40 returned
0 after verifying idle menu, SD2, no writable SD2 transfers/owned processes and
the exact stuck read-only loop. This is manual recovery, never automatic cleanup
acceptance. Original post-reboot inspection 11350 is terminal SSH 255/no route;
resumed `20261018T012908Z-resume-inspection-6786b1031f72` also fails no route.
Recovery/loop release remain unverified; no new hardware execution authorized by
these failures alone. Asked user to reconnect Wi-Fi/confirm IP while local work
continues. All source/output/reboot receipts remain in 001544.

Inventory retrieval 8014 completed: **51 SD2 runs / 15 releases / one dataset**;
001544 has 46 files/55,966,086 bytes, metadata hash-verified, no deletion.
Native ECS diagnostic run **003617 PASS**, no client errors, image visually
reviewed. At update 180 main table payload live 9,351,601 B / reserved 35,905,148 B /
unused 26,553,547 B / empty 23,708,236 B; render unused 927,172 B. These partial
layout/capacity counts are not RSS. Exact comparison with profiled 233701 finds
**1,442 changed pixels**, max RGB difference 23, bbox (137,187)-(483,480).
Receipts `ecs-diagnostic-image-comparison.json` and `ecs-diagnostic-pixel-locations.json`
preserve this; do not claim exact equivalence. A frozen-binary unprofiled control
is next after the current serial checks finish.

New `heap_reclaim.rs` reuses the first-level reclaim helper and adds a render
Cleanup reclaim when all real pipelines are ready. Keyed by extracted level
generation and active-pipeline count, so ordinary play benefits independently of
capture/RC_RENDER_DIAG; no steady-frame trims and no disabled real pipeline
exemptions. Linux/glibc + texture feature + zero storage only. Reuses the exact
disabled-null-sparse predicate. No ceiling/content/allocator-policy changes.
Checks **013034-phase-reclaim-checks-ccf916a6346c** subsequently completed as
above; ARM and target evidence remain separate from the native point result.

Previous continuation (2026-10-18, 00:34 UTC): **the broad goal remains active**.
**001544 is terminal FAILED, not a deadline:** kernel confirms memory-cgroup
OOM killed game PID 23351 after all 91 pipelines became ready. Client -9,
worker 137/controller 1, memsw failcnt 429,676; no frame-180 PNG. Native menu
recorder fix **passes actual hardware**: ready menu 26521/R retained separately
from later D snapshot. Memory group/IPC/mounts removed, parent controls unchanged.
However automatic loop cleanup failed: exact read-only/autoclear **loop0 still
references this run's runtime.squashfs** (device 45841/inode 130628/flags 13).
Post-failure inspection 00:26:23: menu 26521/S under original framework, saver 0,
no owned processes or visible mounts, GPU counter 824. Guarded manual CLR_FD
00:29:42 returns success but backing remains; **do not claim clean loop teardown**.
00:31:58 scan finds no process FDs, live mount namespaces, holders or in-flight
I/O referencing loop0. Preserve `post-failure-inspection`, `manual-loop-cleanup`
and `loop-reference-inspection` source/receipts. Do not start another device
graphics run or reuse/detach an unrelated loop. Further reference diagnosis is
needed; no files/settings deleted or firmware changed. 70485/50890/36855/96067/
38247 are all terminal. New SD2 run inventory 001544 still needs retrieval.

**New memory evidence:** actual 001544 log after shader preparation reports arena
587,104,256 B / used 316,511,904 B / free **270,592,352 B** (about 258 MiB), yet
reclaim currently runs only after first level main update. Next prioritize a
bounded reclaim when render pipeline preparation completes, independent of
capture/diagnostic mode; do not raise ceilings or blindly replay. Investigate
remaining loop release safely before more hardware work. Native read-only ECS
capacity diagnostic is now added (`ecs_memory.rs`, hooked only under RC_RENDER_DIAG),
not in frozen ARM 235744. Initial check 002248 failed on private Bevy prepass type
and non-Hash TableId; both removed. Corrected **003052 checks PASS** (check-all,
feature/all-target check, canonical Clippy with existing warnings), exec 86592
terminal. No native diagnostic render or new phase-reclaim implementation yet.

**FIRST ACTUAL MALI GAME CAPTURE:** Veldin 000244 completed frame 180 with all
91 active pipelines ready, no client shader/device errors, real Mali-G31 ES 3.2,
full SD2 content and unchanged 600-MiB ceiling. Actual 640×480 PNG
`20261018T000244Z-device-game-c566219d4f8c/device/frame.png` is visually reviewed:
Ratchet/robot, buildings, ship and sky complete. Client/controller exit 0;
runtime/foreground/memory cleanup unforced. This proves a handheld drawable
scene, not physical LCD capture, controls, speed or the full memory budget.

Overall **000244 remains FAILED**: its native launcher loop observed a healthy
new menu, then recorded a second snapshot in transient D state. Host correctly
rejected that different snapshot. Fixed `muos_app_run.graphics` to retain the
actual successful readiness observation and separately record the final one;
never-ready/stopped/wrong-parent menus still fail. **Harness 001238: 202 PASS**,
including the real graphics orchestration regression across ready→D and
never-ready D. No frozen engine/runtime change. Post-cleanup 00:13:43 independently
confirms menu 16113/S under framework 2084, foreground muxfrontend, saver 0,
no owned processes/mounts/loops and GPU counter back to 824.

Historical launch record: replay 70485, `20261018T001544Z-device-game-823ebf553b8f`, read-only
observer **50890**, exercises the fixed recorder using identical engine 235744,
runtime 221724/reference 221759/dataset 213033/full Veldin/600-MiB ceiling.
This replay is now terminal failed as above; do not restart. Fresh dataset verification precedes
native launch and takes about 3.5 minutes. Inspect its image/logs/cleanup and
then retrieve its exact SD2 inventory. All earlier jobs including 61571, 15138,
4585 and collector 12145 are terminal. No competing Cargo/GPU/VM job is active.

000244 memory observer: 73 samples/37 owned, max sampled process PSS
**692.50 MiB**, already **42.50 MiB above 650** before complete GPU accounting;
driver counter at that sample is 110.78 MiB. All 61 game Mali VMAs in its last
sample report smaps RSS 0. True peak/settled/import/pool coverage remain open.
Cgroup hits 600 MiB with memsw failcnt 100,438, but game completes (no client
OOM kill); do not confuse containment success with budget/performance acceptance.
Native-versus-Mali diagnostic comparison changes 178,814 pixels, max channel
60, mean RGB difference about 0.30/0.31/0.35; no masks/tolerance pass, images
visually complete. `memory-observer-summary.json`, `native-image-comparison.json`
and `visual-review.json` preserve scope and evidence. Engine AppExit propagation
still needs fixing before packaging. Next memory leads are retained in 234618's
investigation.json (ECS table spare capacity/delayed previous-transform insertion,
and memory-only lump retention); do not repeat unchanged memory experiments.

Shared immutable animation keys are now `Arc<[MobyFrame]>`; class copies still
own their sequence slots/headers and playback state. The flight helper retains
its intentionally patched, independently owned frame. Native allocation review
`233103-allocation-review-39066d1a0bce` attributes 29,264,904 B at the retained
Novalis peak to deep MobyFrame copies; this is motivation, not a measured target
saving. Checks `233405-shared-keys-checks-7baeef95db92`: check-all and the feature
all-target check pass; fixture units, guards and both all-level/Gemlik smoke cases
pass, including the new shared-key lifetime/independent-slot regression. The
overall shared command still fails for the missing historical digest baseline;
none was written. Native full Veldin capture/profile
`233701-vertex-data-render-f74337b1e6bb` **PASS**, visually reviewed, exact zero
changed pixels versus 230640. Preserved pre-change candidate profile replay
`234018-vertex-data-render-4bb2372a6534` **PASS**, image reviewed and logs clean.
Same full scene/frame/settings: requested malloc peak 597,682,496 -> 564,515,746 B
(**31.63 MiB reduction**). MobyFrame clone allocations at each run's global peak
39.17 MiB -> 2,424 B. This is native requested allocation evidence, not ARM RSS,
GPU budget or physical scene acceptance. See **memory-comparison-corrected.json**;
the earlier memory-comparison.json leaf counts included a trailing semicolon as
an empty stack frame, while its global-peak totals are valid. Both are retained.

Completed serial job **68103**, host `234139-shared-keys-arm-checks-c3858c7e9088`:
canonical clippy-all **PASS** with existing warnings; full portable ARM suite
`234155-cpu-f86619888b27` **PASS: 990 tests/ten binaries, six ignored**. Includes
all 19 levels/Gemlik, new sharing/lifetime regression, fixture preflight, A53
execution and ELF closure audits. Current ARM hero output also matches all
2,800 lines of the hash-verified pre-edit native 060554 reference exactly;
`historical-hero-comparison.json` retains all intervening portable source
differences. This is an across-change manual comparison, not the same-source
compare lane or a written canonical baseline.
ARM engine build **235744-build-21ea4e1e7170 PASS**, source/ELF audit pass;
four ABI cases **20261018T000023Z-abi-a47bd5d345b7 PASS**. Frozen binary
201,198,744 B, SHA `9705e196619a8bc966644e314be80e9cdb1a761f9eb1b59dde4d757cf100b776`;
manifest `76d64f82f5209d5a8fd2c98cb06470521997f0150a90bbe9682599b62763aa1b`.
All 1,232 compiled product inputs match native control 233701, receipt
`native-control-inputs.json`. Stage **20261018T000041Z-deploy-stage-cf3c5b0999e6**
and USB MTP **52635 PASS**, archive 50,805,802 B / SHA
`802f714f9f093896e65e85d9b015f79344e15142ed08847aa8812614ced909c1`.
Publication **20261018T000147Z-deploy-23f2dca77c60 PASS**, SD2 release
`sha256-291054724c9df5e67a9fa03901cf340bcdd8e3ac4734abcceecc5b9a2e0ebe3d`.
Consolidated exact post-run inventory **50 runs/15 releases/one dataset** at
00:13:43. Stage: 3 files/51,252,586 B; publication: 3/453,633 B; first game:
47/56,311,651 B; release: 38/201,407,764 B. All new metadata hash-verified and
inventories retrieved; collector source/result in 000244. No files deleted.
Replay 001544 is a new registered path beyond this snapshot; inventory pending.
68103, 84370, 91925, 52635, 37606 and
native profile/comparison jobs 39854, 40197, 51230, 85346 are all terminal. New
ARM candidate contains shared keys; device replay 000244 now uses it. Its
observer source is preserved in that run, including raw pool metrics and guarded
per-process Mali VMA counters/status RSS; no mem_view memory dumps are read.

Read-only driver accounting **234618-mali-accounting-source-de139d173ec7**:
installed module matches official runtime SHA a022ddf7...c5f1f3 and loaded
srcversion 533BB7E5866E52F63B9ACCB. Its DWARF offsets/disassembly identify
`gpu_memory` as device/context used_pages, 4,096 B/page. Driver also adjusts
MM_FILEPAGES; idle menu's 28 Mali VMAs all have smaps RSS 0 despite 824 pages.
Old 231941 sample has 704.38 MiB process PSS plus 110.22 MiB driver pages;
undiscounted addition 814.60 MiB is **not an exact total or acceptance** because
game mapping/import/pool coverage and overlap remain unaudited. The prior
54.38-MiB gap is process-only. Workflow now documents the units/evidence and
limits. No device writes during that inspection; menu 17484 remained foreground.
ARM job 68103 is terminal; full portable suite and engine build have since
passed. No compiled sources edited during either job. Next game observer
template is retained in 234618: replace its run ID and preserve actual source
with the new game evidence. It records PSS/status RSS, Mali VMAs, page counters
and raw pool metrics. Device memory-dump mem_view is deliberately never read.

Previous continuation (2026-10-17, 23:30 UTC):
User asks both how much memory work remains and whether Veldin can be seen on
the handheld. **No usable handheld game image yet.** The correctly launched
new Veldin replay **231941 is terminal failed**, exec 43551, observer 31644 also
terminal. New page-reclaim code works on actual ARM/Mali: point RSS
516,000 -> 443,136 KiB (**71.16 MiB released**). It is insufficient: game later
hits the same 600-MiB ceiling, kernel-confirmed cgroup OOM kills PID 14977,
client -9 / controller 137, memsw failcnt 58,743. No deadline or content change.
All runtime/foreground/memory cleanup and native menu return are **unforced**.

Observer has 76 samples / 40 with owned processes. Highest sampled process PSS
for game plus owned helpers is **721,284 KiB / 704.38 MiB**, already **54.38 MiB
above the 650-MiB whole-stack target**. This is sequential five-second sampling,
not a true peak or settled game budget; startup never finished. GPU-counter raw
values are retained, but their exact units and overlap with process accounting
are unverified. Do not blindly add them or claim complete GPU accounting.
Evidence: `231941/memory-observer-summary.json`, full JSONL and source; final
raw SD2 result matches host return. The 71-MiB point reduction is not a peak
reduction or a feasibility pass. More memory work is required; no blind replay.

During the user's normal-UI observation, live inspection at 23:26 found **no
muxfrontend process**, foreground rerac.aarch64; the screen retained its old
menu image while game rendering had not completed. The game was at its exact
600-MiB cgroup ceiling with increasing combined failcnt. Main/worker kernel
stacks were futex waits (except normal input/timer threads); this does not
identify the userspace allocation/lock owner. Preserve `render-stall-inspection`
and don't call the stall normal slow compilation. On app update 3 scene 4/its
actors were loaded, then no further progress/capture/pipeline-ready marker.

**Next:** attribute the later allocation growth in render/scene preparation.
Analyze retained allocation stacks and CPU data copies; if insufficient for
Mali-specific growth, use bounded owned-process userspace backtraces/allocation
instrumentation. Native gdb supports aarch64 (`set architecture` verified), but
no target gdbserver has been prepared/executed. Do not raise limits, omit world
content, loop unchanged startup attempts, or present a PC image as a handheld
render. Fix engine AppExit propagation before packaging (still outstanding).

Current ARM build **231547 PASS**, ABI **231746 PASS** (four cases), source/ELF
audit pass. Binary 201,106,272 B, SHA
`2b9ea6aacf35b7f54f4a9be60e6db1084572b76b1d559fb5d70795adf74fdb1b`;
manifest SHA `35a676495745c2a0654829d4f1713e4f6f14760971435868f0ad27bf211d40fa`.
Only Rust/shader/Cargo source change against ARM 203833 is level_switch.rs,
identical to native control. `reclaim_loading_heap` is Linux/glibc + texture
feature + zero storage, once after each level's first main-world update,
malloc_trim(0). Frozen engine 203833 remains intact. Runtime 221724/18-case ARM
reference 221759/dataset 213033 are unchanged. Complete content, 600-MiB cap.
USB stage **231833 PASS**, MTP 50,791,178 B PASS, publication **231913 PASS** as
`sha256-26affc222cf761b308cc2f50752fadb2a1ba8415ee3124e8aea53fb0a70ff132`.

SD2 exact inventory is now **47 retained runs / 14 releases / one dataset**.
All three additions and new release have hash-verified inventories/metadata;
latest game owns collector source/result and retrieved release receipts.
Stage 3 files/51,237,947 B; publication 3/453,662 B; game 46/55,957,750 B;
release 38/201,315,292 B. No device files deleted. Post-cleanup 23:29 verifies
**no owned processes or mounts**, native menu 17484 under original framework
2084, foreground muxfrontend, user screensaver 0 preserved. Raw Mali counter
872 with one current context; no units/byte-budget claim. No live jobs remain.

Native complete Veldin **230640 PASS**, screenshot visually reviewed. Reclaim
observation RSS 560,056 -> 499,732 KiB (**60,324 KiB / 58.91 MiB**), glibc reports
it released unused pages. The log's `released pages 1` is malloc_trim's boolean
return, not a page count. This is a point observation, not peak/full-stack/GPU.
Preserved pre-change native candidate 180654 replay **231032 PASS** at the same
scene/frame/settings, visually reviewed; **zero changed RGBA pixels**. Comparison
receipt `230640/veldin-comparison.json` retains all source differences, including
the intervening optional global-EGL repair (disabled on these native runs); it
is not the same-source `render-compare` lane. Current native candidate is 230640.

Checks **231125**: check-all PASS; canonical clippy-all PASS with seven existing
warnings; stricter feature/all-target Clippy with -D warnings fails on those
warnings only (`saves.rs` / `render_compat/view_bindings.rs`, both source hashes
match pre-change ARM 203833, receipt retained). New code has no reported lint.
1,038 native units/four ignored, eight guards and both 19-level/Gemlik smoke
cases PASS, but the overall shared command still fails for the missing historical
hero digest baseline. No baseline was written. Vertex-data-native **231352 PASS**.
Historical pre-231941 next steps below have since completed. Do not relabel
native memory reduction as Mali proof.

Historical pre-231941 snapshot: kernel evidence confirms Veldin 225632's exact memory-cgroup OOM kill
(PID 30472): 600-MiB combined ceiling, anon RSS 584,180 KiB/file RSS 186,376 KiB
at kill; `225632/kernel-memory-evidence.json`. RSS is not cgroup charge or PSS.
Later menu MemAvailable 820,404 KiB is not a game budget. Last device snapshot
23:04 has no owned lab processes/mounts, native menu 31470 and saver 0. Device
inventory remains 44 runs/13 releases/one dataset; current ARM build is host-only.

Previous continuation (23:04 UTC): **the broad goal is active**.
The user's quick-sample request was attempted on the actual handheld, with a
correct native muOS launch. **Veldin 225632 is terminal failed, no game scene
capture**: worker reached 600 MiB (629,145,600 bytes) and client was SIGKILLed
(exit -9 / controller 137), memsw failcnt 8,087. Runtime/memory cleanup and new
native menu return all completed **unforced**, parent limits unchanged. Scene 4
starts on app update 3 and its actors load before the kill; no completed
pipelines/frame-180 marker or usable PNG. Do not claim the quick sample worked.
Native ownership itself passes; host audit now distinguishes preserved game
failure from missing ownership. Harness **230228: 201 PASS**. Fresh canonical
repo job **230251 PASS**, with full `guards.log` (1,038 units/four ignored and
eight guards). No live owned graphics, capture or observer job remains.

Sample run `20261017T225632Z-device-game-1fe1123b2c3c` uses unchanged engine
203833, runtime 221724, exact VM reference 221759, complete SD2 dataset 213033
and level 0. Entire dataset revalidation finished before execution. Two fbgrab
reads while game foreground are identical **stale application-menu pictures**;
first visually inspected. They do not capture the Mali overlay/game plane. Keep
`screen-1.png`/`screen-2.png` as failed observation evidence, never as game
captures. Actual presented scene/physical scanout remain unverified.

**Next blocker: renderer/startup memory**, not another deadline increase or
repeating unchanged Veldin. Full content/600-MiB ceiling remain unchanged.
Veldin startup counters: 405 images / 37,209,660 CPU bytes, 713 meshes /
5,850,008 vertex-attribute bytes, 16 shader-data assets / 3,540,592 bytes;
18,408,832 lump bytes held only by cache, 9,591,576 retained level animation
bytes and 6,565,888 decoded base texture bytes. These are partial CPU counters,
not full RSS/PSS/GPU. Measure retained/staging/driver allocations before choosing
a lifetime or memory-layout change; do not hide world content for acceptance.
`rc_data::Lumps::forget_level` already supports discarding cached raw level lumps;
it may be useful after consumers finish, but a safe release point is unverified.

The user's clock overlay exposed missing display ownership in direct SSH
launches. The corrected path follows pinned `script/mux/frontend.sh` /
`script/var/func.sh`: queue `/tmp/app_go` and action `app`, create exclusive
`/tmp/safe_quit` acknowledgement, then gracefully exit only the exact pinned UI
PID. The real launcher executes the SD2 run's `mux_launch.sh`; SETUP_APP sets
foreground state. During execution the app requires its actual parent to be
the native launcher and no muxfrontend process alive. On exit the same launcher
must start a new menu. Do not restore the old foreground-name-only route.

Non-graphics device-app **224824 PASS**: direct native parent PID 2084/start
736, no UI during app, clean app exit and new native menu. First attempt 224549
failed because the acknowledgement was omitted; its request was rolled back
and a guarded acknowledgement restored the menu (recovery receipt retained).
Physical threaded EGL **225549 PASS through this corrected native route**:
all 307,200 pixels, two context handoffs/exact shared texture, 16 swaps, real
Mali-G31/r20p0 ES 3.2 and unforced runtime cleanup/menu return. PNG visually
reviewed. Native handoff receipts record old UI 21506, app 27193, native parent
2084, new menu 27361. This verifies renderer/native lifecycle, not a game scene
or physical scanout capture. Harness **225231: all 200 PASS**.

Ordinary files remain SD2; only native transient app/action/safe-quit IPC is
outside it, explicitly listed in manifests. The user disabled screensaver
(setting 0); preserve their preference. No firmware/library binaries changed.
Native ownership implementation: `muos_app.py` / `muos_app_run.py`; explicit
non-graphics lane `cargo xtask test-handheld device-app`. Graphics lanes now
require this route and independently audit native ownership/menu return.
New controller wrapper preserves real exit status, deadlines and owned-group
shutdown; status-7/deadline process-reaping controls pass. Local SSH cancellation
still must not be assumed to stop remote work: inspect exact device controller
PID/start/argv and confirm cleanup receipts when interrupting.

Prior Novalis 223602 was explicitly stopped for the launch correction. Its
controller 14709/start 1681123 has unforced cleanup and foreground restored;
peak 629,149,696 B, failcnt 1/memsw failcnt 131,802 means memory pressure.
No scene captured. Its final remote result/logs are now retrieved, matching
explicit controller interruption: 130/client -15, unforced cleanup. Fresh SD2
inventory is **44 retained runs / 13 releases / one dataset**. All twelve runs
since the prior snapshot and all three new releases have exact file inventories
and hash-verified metadata in their host bundles; latest sample owns
`storage-retrieval.py` / `storage-retrieval-result.json` and retrieved release
metadata. See handheld.md's exact-path tables. No device files were deleted.
Runtime 221724 build/audit, all 18 ARM/FAT cases 221759 and independent raw
verification 222624 PASS. Prior drawable 223507 PASS predates native ownership.
The engine still discards AppExit from app.run(): fix error propagation before
packaging; preserve the frozen engine for the immediate graphics comparison.
Fresh canonical native units/eight guards pass at 23:02, with the full log
in `20261017T230251Z-repo-guards-92d9412dc1d6/guards.log`.

Previous continuation (22:28 UTC, historical):
ARM/FAT runtime suite 221759 (exec 26399) is terminal **PASS, all 18 cases**;
raw/source/log independent verification 222624 also **PASS**. Repaired runtime
221724 manifest `1b4fe3e1b96d5e5a0ad8c2b199f8775556e12de6822132429ef681945a62f23b`
is now published on SD2 as
`sha256-cd0921abc4d2a03ffb59115cb2541ac75c426ec6a490cb6af339cc88599a229c`.
USB archive stage `20261017T222630Z-deploy-stage-df88e40d0354` and publication
`20261017T222657Z-deploy-a97a6caa9bfb` both PASS (113,635-byte MTP archive).
Retrieve their final metadata/inventories after the active probe. Before that
probe creates more directories, there are 34 retained device runs/11 releases.
New threaded EGL candidate **build/audit PASS**:
`20261017T222615Z-build-egl-6712ddf70e80/candidate` (the missing-image-ID
preflight failure 221751 remains preserved).

Physical threaded EGL 222723 and diagnostic repeat 222929 are terminal failed:
actual Mali main → worker → main binding and exact shared texture pixels PASS,
but the window oracle rejects 23,808 pixels. The diagnostic now preserves the
complete raw/PNG readback; visual inspection shows the expected green triangle
and blue background with a **muOS logo/screensaver drawn over the upper right**.
The user confirmed that the device screensaver is running over the triangle,
then **disabled screensaver themselves**. Preserve that intentional user change;
do not restore the previous value 90 as if it were test-owned state.
No renderer acceptance was relaxed. No frontend process was stopped, and no
agent-created idle setting or frontend-pause code was executed or retained.
(The executor was restored byte-for-byte to the frozen diagnostic source.)
Native control 222854 PASS; current ARM diagnostic EGL candidate 222913 passes
build/audit. **Live repeat after screensaver disabled: exec 94449**, host run
`20261017T223507Z-device-egl-a78b47d54f83`, same candidate 222913 and runtime
221724. Do not restart it. Require all thread/pixel/swap/cleanup gates, then
replay unchanged engine 203833 with runtime 221724, exact VM reference 221759
and dataset reference 213033. Inspect the PNG before claiming graphics pass.
Canonical native repository job (exec 81500) is terminal PASS: 1,038 units,
four ignored and eight guards; summary receipt is in runtime 221724. Its console
output was truncated, so this is not a new complete saved log transcript.
Device inventories after the new stage/publication and probes need retrieval;
32 runs/ten releases was the last complete snapshot, 34/11 was observed before
the first new probe. Preserve all failed uploads/probe runs and shared releases.

Previous continuation (22:18 UTC, historical):
The physical game replay `20261017T220806Z-device-game-d5808e5b6686`
(exec 85554) and read-only observer (10715) are terminal. Novalis loaded on
Mali-G31/r20p0 at 640×480, then a render worker panicked in wgpu-hal
`create_texture`: “Unable to create Texture object”. **No frame-180 capture**.
The client/controller return zero despite the panic; the independent log audit
correctly fails the lane. `main.rs` currently discards the `AppExit` returned by
`app.run()`; preserve an error exit before packaging. Keep the immediate graphics
replay on the unchanged frozen engine to isolate the context repair.
Runtime/memory/foreground/loop cleanup is unforced
and complete; cgroup peak 587,902,976 bytes, fail counters zero, no OOM.
Observer has 74 samples, maximum observed client HWM 581,852 KiB, and one
PSS snapshot 421,745 KiB at 100 s. This is client-only, not full-stack/GPU or
performance acceptance. All 35 device files / 55,911,851 bytes are inventoried;
post-cleanup metadata retrieved and raw result compared with SSH executor output.

Concrete diagnosis: pinned Crusty `make_current` disassembly stores arguments
and returns EGL_TRUE without calling the driver. It returns actual backend
context/surface handles elsewhere. wgpu's mutex correctly binds/unbinds around
GL calls, but the bridge's no-op leaves worker threads without a current context.
The scoped C adapter now forwards `eglMakeCurrent` arguments/results/errors to
its existing `_eglMakeCurrent` native dispatch. No renderer/content or memory
limit change. New EGL probe unbinds main → binds worker → creates/uploads/checks
one texture → unbinds worker → binds main → checks the same exact pixels,
then performs the prior complete triangle/swap/readback/cleanup contract.
Native Radeon ES control **PASS** `20261017T221707Z-egl-native-0d867ba3fb2b`;
640×480 PNG visually reviewed (complete green triangle/blue background).
Harness **190 PASS** `20261017T221650Z-harness-93c50b0b27a1`.

New runtime build/audit **PASS**:
`20261017T221724Z-build-bridge-runtime-c393b525a6f8/candidate`.
**Live ARM lifecycle VM: exec 26399**, run
`20261017T221759Z-bridge-vm-73149417016e`, using that exact runtime.
Do not restart it. ARM loader ownership now also checks `eglMakeCurrent`.
EGL build 221751 stopped before compilation because the inspected image-ID
environment was omitted; retry after this VM with the actual inspected
`RERAC_HANDHELD_IMAGE_ID`. Then deploy the repaired runtime/new threaded EGL
probe, require physical handoff/pixels/cleanup, and retry the unchanged game.
No repaired-runtime physical acceptance is claimed yet.

SD2 inventory is **32 retained run directories / ten releases / one dataset**.
Runtime stage 215946 and publication 220145 metadata are now retrieved and
hash-checked (three files / 560,235 bytes and three / 449,168 bytes);
shared runtime b014… is 13 files / 355,800 bytes. Inventory/metadata are in each
host run; latest game has `storage-retrieval.py` and its receipt. Dataset and
both game/runtime immutable releases are reused without SSH archive uploads;
every launch still verifies complete remote bytes before run creation.
USB online=1, battery **100%, Full** at 22:14:23 UTC. User's fixed USB port and
charging supersede the earlier no-charge condition. No active physical workload.

Previous continuation (22:08 UTC, historical):
The first real game run **214612-22c9d268732f** is terminal failed at its
120-second worker deadline: Novalis loaded, actual Mali-G31/r20p0 ES 3.2,
zero storage buffers, 640×480, synchronous compilation, complete normal scene
content (614 images/1155 meshes/18 shader-data assets), no graphics/shader error.
GPU/world startup was reached only near the deadline; **no frame-180 PNG**.
No OOM: exact cgroup peak **568,074,240 bytes / 541.8 MiB**, both fail counters
zero. This is not full-stack PSS/GPU budget evidence. Controller 124, client -15,
worker 130; all runtime/foreground/loop/memory teardown **unforced and clean**,
parent limits unchanged, foreground muxfrontend restored. Exact retained run
inventory **37 files / 55,911,097 bytes**; complete logs/metadata retrieved.
An optional manual PSS observation rejected an incorrect argv-index guard;
its exit-1 receipt remains and **no PSS measurement is claimed**.

Two other game attempts, `20261017T214346Z-device-game-61cfb88d03d5` and
`20261017T220430Z-device-game-656126b4f277`, failed runtime-upload SSH connection
before game execution, with no proposed device game/upload directories created.
The old helper still opened redundant upload sessions for preinstalled releases;
the new direct-release lane removes those sessions and retains full remote
verification. Three bounded SSH connection attempts are also enabled. Old
failure evidence is preserved; never interpret these as rendered-game failures.

Replacement runtime **build/audit PASS**:
`20261017T215535Z-build-bridge-runtime-e7416571d95a/candidate`, manifest
`6b1e337119aeda6e02c0aa17ff187458226e1b148698a197b98c93390cb5274b`,
capability `bounded-game-startup-300s-v1`. Ordinary probes still cap at 120 s;
the same game-only configuration permits 300 s, with unchanged RAM/content.
All **18 actual ARM/FAT cases PASS** in
`20261017T215615Z-bridge-vm-c3d5cbfe7084` (73076 terminal), including 300-s
requests in both real ARM game-data fixtures and all prior short deadline,
controller-death and cleanup cases. Independent raw verification PASS:
`20261017T220408Z-verify-runtime-b87388cad957`.
Runtime USB stage `20261017T215946Z-deploy-stage-64e3eec703b5` and local
publication `20261017T220145Z-deploy-0bf2f6e34773` both PASS, all jobs terminal.
New immutable release:
`sha256-b01460b06dba046dc1bb8b32498ca0df5927f4b27e0e786a2aa4d14234767ace`.
Final stage/publication metadata inventories still need retrieval. Current
source harness PASS `20261017T220744Z-harness-aa2039932fa8` (189 cases, including
new corrupted preinstalled-game guard); previous 215454 passes 188. Canonical
fixture-enabled workspace units (1,038/four ignored) and all eight repository
guards PASS `20261017T220410Z-repo-guards-905a1d669015/guards.log`; the small
subsequent direct-release change has its complete synthetic harness pass.

Complete data publication PASS:
`20261017T213033Z-device-data-ecc284e49a7d`: 2,938 source files / 4,209,359,527 B,
every member and the compressed archive hash checked before atomic publication.
Shared SD2 dataset:
`gamedata/datasets/sha256-2bb9b98383b7ccc84127e5891731463839828945e57772ff156618f8f61c05f0`,
2,939 files / 4,210,043,982 B including receipt. Full inventory and raw receipt
are in that host run. Game release:
`sha256-90d57329def65e852c03b4c37a325cfa56f1e1bd9c0211f790e58a2b686f472f`,
38 files / 201,395,852 B, USB stage 213921-42d640e260b1 → publish 214146-32c0b0323e85.
Older game-capable runtime 204849 remains preserved as release
`sha256-d0bb3e0140fba813fe3735ea833797fe72b2673d00767d5d1b78e543b18c468c`,
13 files / 355,680 B, stage 214046-e0d6ec484cc8 → publish 214250-5c87bcb4e6d8.
Those stages/publications have complete metadata/inventories retrieved.
Before the live game creates its own directory, SD2 has **31 retained run
directories / ten releases / one dataset**; update to 32 when observed.
Original failed data stream 202551 is separately retained: 55 files / 5,651,935 B,
full hashes plus all three small metadata files retrieved and hash-checked.
No deletion, user card/settings use, firmware upgrade or host package install.

MTP can retain the initial size of a file observed while another process is
writing it. During 214612 it still reported a 1272-byte client log and zero-byte
cleanup/result files after the actual files closed. Use post-cleanup SSH
receipts/logs and matching hashes for authoritative evidence. Preserve the bad
zero-byte read in `retrieved-metadata/result.json`; verified raw result is the
5,581-byte `retrieved-metadata/result-after-ssh.json`. USB payload transfer and
stable metadata verification work; do not infer empty live logs from MTP cache.

The user previously paused briefly and requested MTP after repairing the port.
The repaired link works: USB 1d6b:0100, MTP storage `SD2`, configured controller,
USB online=1, battery 91% and **Charging**. The earlier no-charge/not-attached
condition is historical and superseded. One earlier UDC rebind attempt returned
EBUSY; read-only follow-up confirmed its original binding/MTP setting remained.
The user fixed the port afterward. All ordinary device I/O still targets SD2.

- **USB copy completed**, session 52964 terminal PASS at 21:14:57 UTC: GIO MTP wrote the
  3,674,438,545-byte archive to the same declared mutable stage
  `/mnt/sdcard/rerac/lab/runs/20261017T203451Z-device-data-stage-b191ebdeb4fc/fixtures.tar.gz`.
  Transfer took about 10 minutes 27 seconds (~5.9 MB/s); exact command/progress
  and PASS receipt are `mtp-copy-command.json`, `mtp-copy.log` and
  `mtp-copy-result.json` in that host stage. No new device run/release.
  Exact MTP manifest comparison and fresh SSH checks proved real mmcblk1p1 SD2,
  stage ownership and **no archive writer** before the copy. Evidence:
  `mtp-stage-identity.json`, `mtp-before-write-ssh.json`, `mtp-copy-command.json`.
  Owned rsync helper 743206 received SIGINT, exited 130, and wrote preserved
  `rsync-result-4.json`; session 83130 is terminal. Mutable partial was
  1,300,889,600 bytes and is replaced by the USB copy. All earlier logs remain.
  **Device verification completed PASS** at 21:18:18 UTC, session 7609 terminal:
  flushed only the owned archive and read every byte in 153.5 seconds. Its exact
  size and **device archive SHA-256 match**:
  `d8b28bcd2d05d40df3258870e71d84390e1f703024cf25818635a8a6cc669cbe`.
  Full stage inventory is **three files / 3,674,885,476 bytes**, no unexpected
  entries/links or archive writers, recorded in `device-storage-inventory.json`,
  `mtp-device-verification.json` and `mtp-verification-result.json`. Both small
  metadata files were retrieved over MTP into host `mtp-retrieved/` and their
  hashes checked; the identical full archive is preserved in original host run
  202551. USB remains configured, online=1, battery 91%, Charging. All owned
  transfer/verification jobs are terminal; no further archive writes are active.
  Keep this verified stage until the active local SD2 decoding publishes data.
  Archive transport is not dataset extraction/publication or a game run.
- Before the pause: new typed `device-game` lane and runtime capture API are
  implemented. They require the exact texture-renderer engine/global EGL,
  matching fully reverified ARM runtime evidence and a published complete Tier 0
  dataset matching the committed table. Fresh all-byte verification precedes
  the worker's read-only dataset bind. Fixed frame-180 640×480 window capture,
  isolated settings/card/cache/audio, desktop shell and provisional **600-MiB
  worker cgroup**; this does not establish the full-stack 650-MiB PSS/GPU budget.
  New runtime build/audit passes, `20261017T204849Z-build-bridge-runtime-545107ee0f7b/candidate`,
  manifest `3ff53c3c8cf655059872cc1340e98786ea5a0fedc1e4fbf9e989f5295aafaa78`.
  **18 ARM/FAT cases pass** in `20261017T204905Z-bridge-vm-393ce9c51f43`,
  nine per namespace route, including actual ARM Python read-only/write-EROFS
  checks, caller writable again afterward, memory leases and all prior lifecycle
  failures/deadlines. These are synthetic data/OS fixtures, not a game render.
  Independent raw verification passes `20261017T205706Z-verify-runtime-d957c5bfed93`.
  Latest native-container harness **186 pass**, `20261017T205646Z-harness-5b8bdbf90859`.
  Earlier cross-container harness 204818 has a native cleanup-C compile error;
  the intended rerac-dev harness 204840 passes 182, followed by the 186 above.
  All these jobs are terminal. Newer harness/guard checks are recorded in the
  resumed continuation above. Actual full-game execution remains pending.

Memory containment prerequisites
now pass in the ARM VM **and on the physical handheld**. The game is still not
rendered on the device. User asked why the Python tooling and whether it runs
in a VM: explained that it launches/tests the existing Rust game; the triangle
and stock-kernel tests are physical, while full-game attempts so far were VM.
Keep those scopes explicit in progress reports.

- New production `handheld/memory.py` creates a private mount-namespace
  cgroup-v1 lease, exact typed/page-aligned 16–650-MiB memory/combined ceilings,
  zero swappiness, descriptor identity and self-only migration. Independent
  watcher/outer controller/guardian remain outside the limited worker subtree.
  EOF handles controller death; normal unmount retries only EBUSY within the
  existing cleanup deadline. Refuses panic_on_oom=2; no global tuning/cache
  drops, ancestor-limit changes or migration of existing applications.
- Six actual ARM/FAT allocation/OOM/controller-SIGKILL cases **pass**, both PID
  and mount/network routes: `20261017T201210Z-bridge-vm-0d1f2535e017`.
  Limits 48 MiB; both OOM peaks exactly 50,331,648 bytes, combined counters
  143/142, allocator -9, controller survives, watchers/descendants reaped,
  all owned groups/private mounts removed. Three earlier failed reports
  200713/200811/201022 are retained: initially overstrict exact root-registration
  comparison, then memory-only instead of combined-limit failure counter.
- Actual stock 4.9 test **passes**,
  `20261017T201353Z-device-memory-c799b5c49d63`: normal 8-MiB allocation,
  96-MiB request stopped at 48 MiB, combined failcnt 22, allocator -9,
  controller survives and both leases cleanly release. Parent controls are
  unchanged (including original swappiness 8). Full logs/receipts audited;
  read-only exact inventory retrieves all **19 files / 961,577 bytes**.
  **SD2 now has 21 run directories/seven shared releases**; new exact run path
  is in handheld.md. No owned processes, loops or cgroup mounts remain;
  foreground remains muxfrontend. No card/settings/userdata used.
- Mounting an initially unbound v1 controller leaves its **unlimited root
  registration** visible in `/proc/self/cgroup` (`1:memory:/`) after unmount.
  This is observed on both kernels, not an owned limited group/mount leak.
  Record it; do not try global unbinding/tuning to hide it. Existing membership
  and parent-control changes remain rejected. Containment/accounting is **not**
  proof of the full-stack 650-MiB PSS/GPU budget.
- Runtime integrates optional `memory_limit_bytes`, verified inherited FD and
  post-namespace worker join. New immutable runtime build/audit **passes**:
  `20261017T201532Z-build-bridge-runtime-826f5183c6d5/candidate`, manifest
  `75e7c2789e71f6aca029af3066afb196d84e9715718fd99e184dc13496874465`.
  Seven Python helpers, cleanup DSO, private seatd/licenses;
  `owned-memory-limit-v1` capability. Older frozen runtimes still validate.
  Full **16-case ARM/FAT controller suite passes**, with real 256-MiB leases in
  every case: `20261017T201554Z-bridge-vm-ccd3a15f3855`. Both namespace routes,
  actual ARM clients, status/exec failures, controller SIGKILL and three deadline
  cases each all pass; groups/private mounts release, parent limits/foreground
  restore, client/display exits unforced. Guest SD2/root cleanly unmount.
  Independent raw/source/receipt/log verification **passes**,
  `20261017T202355Z-verify-runtime-125ac31c9939`. Both jobs are terminal.
- Most recent completed harness: **179 pass**,
  `20261017T203634Z-harness-ac334996934c`, including a real synthetic framed
  wire transfer with >128-KiB metadata and oversized-header rejection.
  Eight repository guards **pass**,
  `20261017T202440Z-repo-guards-336f97984e4d/guards.log`, after 1038 fixture-
  enabled workspace units/four ignored. Earlier guard run 202405 is retained
  failed: two synthetic temp-path literals matched the personal-path guard;
  fixed the fixture component joins, leaving the guard unchanged. Diff check
  passes. No active builds/VM/GPU jobs remain; the host archive transfer below is live.
- Implemented separate `device-data` lane (`fixture_device.py`/`fixture_run.py`),
  **currently executing**: fresh complete Tier 0 SHA-1 validation/all 19 levels,
  second matching SHA-1/SHA-256 transfer inventory and extract-info, no generated
  caches; source mount read-only. Separate 4096-file/8-GiB fixture bounds,
  individual 512-MiB limit; ordinary candidate 1024-file/1-GiB bounds preserved.
  Framed two-MiB header over SSH stdin, archive bounded/hashed, unique SD2
  incoming run, atomic publish to gamedata/datasets/sha256-<manifest-digest>,
  exact immutable reuse and no overwrite of changed data. Synthetic guards
  pass in the current harness. First real deployment
  `20261017T202551Z-device-data-30f31de36b16` is **terminal failed**, SSH 255
  with empty stderr after a small partial stream. Archive packing succeeded:
  **3,674,438,545 bytes**, preserved under that host run. Fresh validation
  passed all 2937 source files/all 19 levels, plus extract-info. Dataset id
  `2bb9b98383b7ccc84127e5891731463839828945e57772ff156618f8f61c05f0`.
  Read-only `after-failed-transfer.json` confirms the exact same-named SD2 run
  exists, partial incoming vendor file is zero bytes, and its retained result
  says `ReadError: unexpected end of data`. SSH reconnect succeeds. Preserve
  this original failed run/archive; it is not a published dataset.
- Added tested archive reuse/staging/finalization: `device-data-stage
  --resume-from ORIGINAL_DATA_RUN` freshly validates fixtures and preserved
  archive, creates a unique SD2 staging manifest only; no dataset claim.
  **Stage preparation passes**,
  `20261017T203451Z-device-data-stage-b191ebdeb4fc`. Host and handheld already
  have rsync/sshpass/SSH; cross container lacks rsync. No packages installed.
  `tools/handheld/src/rsync_data.py STAGE_RUN` is **host file-transfer
  orchestration only**, not a host build/test. It verifies original archive,
  stage evidence and enrolled host key, invokes installed rsync append-verify,
  and rechecks real SD2/matching ownership/regular bounded target before each
  remote rsync server execution. At most three attempts, separate logs/receipts;
  partial bytes belong to this declared mutable staging upload.
  Attempts 1–3 failed on Wi-Fi SSH timeouts; partial bytes/logs are preserved.
  Host exec session 83130, attempt 4, was uploading to
  `/mnt/sdcard/rerac/lab/runs/20261017T203451Z-device-data-stage-b191ebdeb4fc/fixtures.tar.gz`.
  It was stopped deliberately for MTP at 1,300,889,600 bytes (exit 130), with
  no remaining archive writer; see the current USB continuation above.
  The `--continue` helper holds a host
  lock, preserves prior receipts, and gives transport-only SSH 60 seconds and
  rsync 120 seconds of liveness grace. Inspect `rsync-attempt-N.log` and numbered
  `rsync-result-4.json`. Do not restart rsync while MTP owns the same archive.
  The stage is not a verified/published dataset. After transport passes, run
  container `cargo xtask test-handheld device-data --data-dir /game-data
  --resume-from work/handheld/20261017T202551Z-device-data-30f31de36b16
  --staged-archive-run 20261017T203451Z-device-data-stage-b191ebdeb4fc`.
  It checks the exact stage manifest/complete archive size, decodes the local
  SD2 archive into a **new** owned incoming run, verifies every file and full
  archive hash before atomic dataset publication; original partial run and
  staged archive are retained. No game data is published yet. Actual SD2 count
  is now **23 runs/seven releases**, with the newest stage still mutable;
  retrieve complete exact inventories/hashes once its transfer is terminal.
  Source complete size is
  4,209,359,410 bytes/2937 files +117-byte format record; largest file is
  353,665,028 bytes. Host evidence filesystem has ~329 GiB free.
- New game build/audit passes, `20261017T203833Z-build-ac412d73d3d9/candidate`,
  explicitly advertising `global-egl-loader-v1`; all four A53 ABI/startup cases
  pass in `20261017T204033Z-abi-9a479cfb9d1a`. Frozen game 194051 remains preserved.
  Latest harness 204011 passes all 179 cases. Neither candidate has run on Mali.

Next: finish the live 300-second device-game attempt and review its exact
frame/logs; retain its complete artifact inventory. Then measure/resolve full
memory and performance feasibility. Use the
proven desktop/global-EGL/cleanup
route, validated read-only dataset and an owned-PID/smaps-fallback sampler.
All M3–M6/full game memory/performance/input/audio acceptance stays open.
Do not silently create the missing historical shared digest baseline.

Earlier continuation (2026-10-17, 19:53 UTC): the reconnected device now passes
all three exercised graphics paths on **actual Mali-G31 ES 3.2**:

- **Native EGL window PASS**, `20261017T193248Z-device-egl-8947fdd06d6f`:
  16 checked swaps, every 640×480 drawable pixel exact, all native EGL cleanup
  calls successful, unforced client/server/seatd/namespace/foreground/loop exit.
  Capture reviewed, same triangle PNG SHA-256
  `a18fe9e24dc2ef50ac34df593edd9cfd11ee74717d7accc9c894761cacc486e0`.
- **winit/wgpu X11 surface PASS**,
  `20261017T193004Z-device-surface-1a71dfdb4390`: 48 FIFO presents, two real
  X11 window resizes, three exact 64×64 upload/readbacks, native EGL teardown,
  success marker and fully unforced runtime cleanup. All three images reviewed.
- **Production RenderAsset integer-word/update probe PASS**,
  `20261017T193419Z-device-vertex-data-42965bed2ea7`: 8,192 exact words across
  rows, float/matrix decoding, bounds and same-allocation updates, twice;
  requested storage limit zero. One exact libtest passes in 0.40 seconds,
  complete stdout/stderr audited. This is offscreen, not a full game/material run.

**Display decision:** use pinned Westonpack headless/noop **desktop shell**,
owned native cleanup adapter and explicit global EGL loading. Both device window
commands now select/verify desktop, require a managed runtime before SSH and
reject old surface/new cleanup-runtime pairings before writes. Future game/
package callers must explicitly request `shell: desktop`; the shared launcher's
legacy default is still kiosk for backwards compatibility/CPU fixtures.
No firmware, installed runtime, driver or user data was modified.

Crusty 0.4's terminate/release stubs caused the original EGL failures and
khronos-egl shutdown panic. The new ISC `crusty_cleanup.c` invokes the bridge's
existing real driver dispatch to unbind, destroy surface/context, terminate and
release thread state. It preserves actual failures and backend/other-display
calls. Scoped client preload puts it before the pinned Crusty, and Unix HAL
`WGPU_GLES_USE_GLOBAL_EGL=1` makes dynamic loading use those same process symbols.
Desktop defaults stay unchanged. Regenerated vendor/gles.patch reverses cleanly
against the hash-verified published archives. **159 harness cases pass**,
`20261017T193228Z-harness-4f5ab52fb2fd`. Ordinary native Radeon ES/X11 surface
regression also **passes**, `20261017T193530Z-surface-native-48d5fdee77b1`;
three exact readbacks reviewed and complete log audit is clean.

Current immutable candidates:

- Runtime: `20261017T190708Z-build-bridge-runtime-aa5131264edc/candidate`.
  Manifest SHA-256 `d54b73e389fe883ec18691aa6b7d6323347d34212033119259a5af67d64220cf`;
  adds crusty-native-cleanup-v1 and runtime/compat/libcrusty-cleanup.so.
- EGL: `20261017T185323Z-build-egl-450127f4cae2/candidate` (direct interposition).
- Surface: `20261017T192918Z-build-surface-42b242dc437f/candidate`
  (global-egl-loader-v1). Older surface 133316 bypasses the adapter; do not pair it.
- Word probe: `20261017T082321Z-build-probe-0780678aa0ba/candidate`.

Runtime's complete **16-case ARM/FAT suite passes**,
`20261017T191637Z-bridge-vm-d8bf66a5fb33`, and independent raw/source/log
verification **passes**, `20261017T192341Z-verify-runtime-4a6671b55789`.
Both actual ARM loader cases confirm cleanup symbol ownership. First repeat
190806 has all sixteen raw cases passing but retains a failed top-level report
for an omitted new diagnostic-field expectation; corrected precisely and reran.
All those jobs are terminal. Keep the original PID route and stock mount/network
subreaper route; never use kill(-1) outside verified fresh PID-1.

Physical **kiosk** EGL attempts 192350 and 192643 have clean client/API teardown
but forced Weston shutdown; retain their failed overall results. The latter's
read-only stop observer records D-state ext4 file-backed page-fault wait with
SIGTERM pending across the two-second grace. Its bounded kernel tail has no
storage error lines. Do not claim the underlying page-wait cause is established.
Changing the test caller to the already-verified desktop route passes without
extending grace or accepting forced exit. Original stub failures 184335/185543
and initial surface panic 185933 remain preserved too. The user saw the expected
blue window/green-yellow triangle: record as human observation, separately from
back-buffer capture and future physical scanout/game acceptance.

**SD2:** every completed probe's exact inventory/manifests/hashes are retrieved;
handheld.md now lists **20 run directories and seven shared releases**. Runtime
and probe reuses do not create the proposed upload directories. The sole
truncated upload (185804) retains its partial binary and small ReadError receipt.
All owned processes/loops are gone. Read-only idle evidence after the passing
window and word probes (193419/idle-after-graphics-probes.json) matches the prior
menu GPU context 3282_0 plus defaults and the exact raw gpu_memory counter 824;
foreground is muxfrontend. No card/settings/userdata used. Preserve shared
release dependencies; no cleanup or commits performed.

**Latest full ARM game build/audit PASS**,
`20261017T194051Z-build-6e437f63c631/candidate`, including global EGL loading and
the 16.4-MiB world-base release. Executable 201,186,832 bytes, SHA-256
`7889fee59b8c73232d43cfbb4654ee27b9003c0f9d5f3dad16afe08d01f4762a`;
manifest SHA-256 `028a3e794ea39c1eef646f01436b6e8c6a77a572c40146f230231d6439fd78c7`.
All four Cortex-A53 version/usage/missing/wrong-format ABI cases **pass**,
`20261017T194627Z-abi-89a2579b2e79`. Use this game instead of 164305. It has not
been deployed or rendered. Its build metadata does not yet advertise a separate
global-EGL capability tag (surface 192918 does); handle that explicitly when
implementing the game/runtime compatibility gate, preserving frozen candidates.

Eight repository guards **pass**,
`20261017T194930Z-repo-guards-6574a1a27c43/guards.log`. That canonical test-job
also passes 1,038 workspace units/four ignored before the eight guards. Its
container lacked explicit RC_EXTRACTED, so do not count those incidental units
as a fresh fixture-required baseline. All owned jobs are terminal; containers
and the unrelated native Weston remain untouched. Diff checks pass.

**Next implementation:** a distinct manifest-scoped device data/game lane;
never execute the game through a probe-kind exception. Main-device data is
currently absent. Read-only prerequisites are retained in the latest build's
`device-game-prerequisites.json`: `/mnt/sdcard/rerac/gamedata` and userdata do
not exist, SD2 has 25,052,053,504 available bytes. Kernel CONFIG_MEMCG=y,
memory controller enabled in /proc/cgroups, but /sys/fs/cgroup is empty and no
cgroup filesystem is mounted. This is capability inventory, not a passing
private mount/limit/cleanup test. Implement/prove scoped memory limits before
the first potentially large physical scene; preserve the existing frontend and
keep cleanup supervisors outside the game budget.

Complete validated Tier 0 data is **2,937 files / 4,209,359,410 bytes**, plus
117-byte extract-info.json. Source /game-data contains 459,477,961 bytes of
134 generated cache files; exclude those from transfers. Existing fixture
inventory in native run 180654 has all required sizes/SHA-1s. Freshly verify
before staging and preserve all 19 levels/complete required inputs. Existing
candidate receiver limits (1 GiB total/1,024 files) are insufficient; add a
separate bounded fixture contract rather than silently weakening ordinary
candidate deployment. Keep incoming/published data on verified SD2, preserve
existing content and record exact paths/hashes/cleanup dependencies. Bind the
validated dataset read-only for automated runs. The existing software_vm.py
game environment is the reference for the complete 640×480 Original/frame-180
workload and disabled settings/cards/cache; hardware must use the verified
Crusty/global-EGL desktop route and its own scoped memory sampler. Stock 4.9
needs an owned-PID sampler/smaps fallback, not the software VM's whole private
PID-namespace enumeration or assumed smaps_rollup availability.

Full game/material execution, controls/audio, the 650-MiB stack budget, required
ARM surrogate capture and M3–M6 acceptance remain open. The whole goal is active,
not complete. The current native/ARM memory findings and missing historical
shared digest baseline remain described below. No new data files or cgroup
mounts were created on the device by these read-only prerequisites.

Previous continuation (2026-10-17, 18:44 UTC): the new runtime's complete ARM/FAT
suite **passes**, `20261017T183607Z-bridge-vm-61de801f4ff3`. All **16 cases**
(eight full-PID, eight mount/network guardian) pass, including actual ARM X11 and
Crusty loading, status/exec failures, controller SIGKILL with detached children,
and three deadline cases per route. Every deadline has nonforced teardown;
foreground bytes/inodes and loop ownership are restored. Guest SD2/root cleanly
unmount. Independent actual-receipt/log/deadline verification **passes**,
`20261017T184256Z-verify-runtime-839179a52566`; its repository-guards.log records
all eight guards passing too. VM exec 15738 is terminal.

Actual stock-kernel prerequisite **passes**,
`20261017T184309Z-device-platform-db442c6a2c47`, automatically selecting
mount-net mode: guardian 4107 / worker 4124, subreaper true, changed mnt/net,
absent pid/ipc as expected. The legacy foreground remains muxfrontend and SD2
is the verified rw `/dev/mmcblk1p1` mount. That check creates no device files.

Physical EGL job exec 82407 is **terminal, failed**,
`20261017T184335Z-device-egl-0454e3ca1938`, probe candidate 110911 and new runtime
183532. Both immutable deployments pass. The returned 640×480 triangle image
matches every independently checked RGBA pixel and is visually reviewed; PNG
SHA-256 `a18fe9e24dc2ef50ac34df593edd9cfd11ee74717d7accc9c894761cacc486e0`.
The probe writes it only after checked draw/swap/readback, but exits 2 in EGL
cleanup before its final driver/success report. Teardown call diagnostics are
now added to the C source; native control 185009 is running/awaiting inspection.
Do not call the full window probe passed or claim physical scanout.

Runtime/controller teardown on the actual stock kernel is clean: legacy
foreground restored, server/seatd normal, loop released and no remaining owned
processes/attachments. Stock loop flags are **13** (READ_ONLY|AUTOCLEAR|PARTSCAN),
not generic VM's 5. Host checker now accepts only 5/13 and requires the cleanup
flags to match the lease exactly; missing required/unknown bits fail. All **153
harness cases pass**, `20261017T184912Z-harness-1c715faf93a0`.

Exact new physical inventory is in handheld.md and this EGL bundle's
`device-storage-inventory.json`, with all file hashes/manifests retrieved:
three new run directories (execution, probe-upload, runtime-upload), plus shared
releases sha256-52ebface...a517d3 (probe) and sha256-3515a346...678b2 (runtime).
Preserve shared-release dependencies and user content. No saves/settings/card
used. A later diagnostic probe upload will need another inventory update.
X11 surface and game acceptance remain open. The implementation and preserved
failures are described below.

Continuation implementation (2026-10-17, 18:38 UTC): implemented automatic stock-kernel
mount/network isolation with an owned subreaper guardian/worker, keeping the
existing full PID-namespace route. Only that verified PID-1 route may use
kill(-1); the fallback signals unreaped direct children and handles controller
death through its guardian. Worker entry, read-only runtime mount, Weston and
host/controller result validators share the explicit scope contract. Malformed
scope and unsupported modes fail closed; stock prerequisite reports use the
same contract. New detached-orphan/sibling, proc-stat parsing and dual-route
coverage guards pass: **152 harness cases**,
`20261017T183433Z-harness-ca2fd7a47164` (latest, after startup logs and robust
non-UTF-8 process-name parsing; earlier 182042 also passes).

New immutable runtime **build/audit passes**,
`20261017T183532Z-build-bridge-runtime-0811638c61a2/candidate`, capability
`mount-net-lifecycle-v1`, same six helpers/private seatd/licenses.
Manifest SHA-256 `44e5c16f0aa6f20c2736356bd135d7168ef3e4474e44a8d15706141d8d7d8c63`.
Earlier candidate 182112 is preserved, superseded by startup phase logs and
robust proc-stat decoding. Native tests include command names with closing
parentheses and invalid UTF-8 without confusing unrelated process ownership.
First ARM/FAT attempt `20261017T182200Z-bridge-vm-7e0e0f5047ba` is terminal,
failed ENOSPC while copying the first alternate-route runtime image after the
original eight cases. The old 512-MiB virtual SD2 cannot retain sixteen 53-MiB
case images. Evidence remains intact; this is not a RAM/driver result.
The 1536-MiB-disk repeat `20261017T182642Z-bridge-vm-5f75843aa14f` is terminal,
failed the last mount/network deadline fixture's 15-second app-readiness wait.
All eight PID cases, six alternate cases and first alternate deadline repeat
have passing raw case receipts; observed alternate controller teardown is clean.
The final worker log was empty and namespace/server startup receipts absent.
It is not a complete suite pass. No kernel OOM; SD2/root unmounts clean.
Final ARM/FAT repeat (now passed/terminal): exec 15738,
`20261017T183607Z-bridge-vm-61de801f4ff3`, new candidate 183532/minimal inputs 150952.
The new-capability suite gets a disposable **1536-MiB virtual SD2**; old suites
retain 512 MiB and guest **RAM remains 1024 MiB/no swap**.
It runs eight full-PID cases and eight forced mount/network cases (six
normal/loader/status/exec/controller-death/deadline cases plus two deadline
repeats in each route). Outer allowance is 480 seconds for doubled coverage;
RAM/no-swap remain unchanged. Full-PID deadline cases retain 15 seconds;
alternate-route deadline cases now allow 30 seconds, accommodating the existing
5-second seatd + 20-second compositor startup bounds. The fixture app-readiness
wait is independently 45 seconds, and startup phase logs identify progress.
All deadline cases must still reach the live blocking app before timeout and
then prove bounded, nonforced cleanup. Raw-request verification checks exact
15/30/45-second fixture deadlines. serial.log exists: helper/source
freeze is complete. Independent raw-receipt verification and the physical
prerequisite now pass; the first physical EGL attempt failed in client teardown
as stated above, with surface/game execution still pending.

Prior continuation (2026-10-17, 18:13 UTC): **SSH works again** after the user
reconnected the handheld. Inventory **passes**,
`20261017T180206Z-inventory-b6fefe45da91`; exact existing firmware/runtime pins
and enrolled key still match. SD2 is `/dev/mmcblk1p1` on `/mnt/sdcard`, vfat/rw,
and the legacy foreground field is `muxfrontend`; `/run` foreground is absent.
No device files were created; the four owned probe runs listed in handheld.md
remain the complete retained-device inventory.

**Next M2 blocker is the actual stock kernel, not SSH.** The read-only platform
attempt `20261017T180341Z-device-platform-7e17c3a3dc4a` exposed missing PID/IPC
namespaces. Its retained `stock-kernel.json` confirms `/proc/self/ns` contains
only mnt/net/cgroup, CONFIG_NAMESPACES=y, CONFIG_NET_NS=y and
`# CONFIG_PID_NS is not set`. MemTotal 996,632 KiB, idle MemAvailable 773,956 KiB
(one observation, not a new budget). Current production helpers require all
four namespaces and PID-1, so do **not** execute the old bridge candidate on the
device or relax its cleanup guards. `cleanup_children` uses kill(-1) and is safe
only in its verified fresh PID namespace.

Fixed platform diagnostics to retain a complete structured report when namespace
links are absent. The repeat `20261017T180924Z-device-platform-bb2d85d5af19`
fails the prerequisite cleanly, recording missing pid/ipc and preserving mounts,
processes, foreground and tools evidence. /dev/shm and loop-control exist.
All **147 harness cases pass**, `20261017T181234Z-harness-c3bd80d7e0ba`, and all
eight repository guards pass in its `guards-after-restore.log`. The earlier
180913 harness still had 146 cases: count verification caught that the new test
had replaced an existing untracked foreground-inspection test. Restored the
original case from the frozen source archive and retained both; the final 147
count and guard run cover the current file.
The first guard run 180847 caught a literal synthetic temporary path in
test_native_software.py; fixed the fixture construction, not the guard.

Required next work: adapt the shared runtime for stock mount/network namespaces
with an owned subreaper/guardian and bounded descendant cleanup. Preserve the
existing full-PID-namespace route where available. Never use broad kill(-1) on
the stock kernel. Check worker entry/mount/Weston/result validators consistently;
controller SIGKILL must still terminate/reap owned detached descendants and
restore foreground/loops without touching unrelated processes. Exercise the
new route in the ARM/FAT lifecycle fault matrix before physical presentation.
Then run the frozen EGL and X11 surface probes on the device; SSH is now usable.
This adaptation is **planned, not implemented** in the current tree.

M3 implementation: release redundant decoded world-base texture copies only
after the full mip chains and tie/shrub fallback copies exist. Actor bases stay
available for rendering and dynamic spawns; level/title-world loaders share the
release helper. New native texture build/capture **passes**,
`20261017T180654Z-vertex-data-render-9359a60a56bc`: genuine Radeon ES 3.2,
reviewed full 640×480/frame-180 image, clean audit and exact established PNG
`2f15b996a7d0bf8a64774f20da9da7de047c1855b624deaba27380414224d899`.
Novalis releases **17,231,872 bytes (16.4 MiB)** of base vector capacity, dropping
from 26,595,328 to 9,363,456 bytes. `world-texture-comparison.json` records scope;
this is not a global peak/RSS/GPU/ARM or all-level/title-world acceptance claim.
The ARM candidate 164305 predates this new change; do not label it updated.
Check-all, texture-feature Clippy and 1,038 units/four ignored pass under
`20261017T180158Z-world-texture-checks-m2pn71y3`. Both all-level/Gemlik shared
tests pass; the **overall shared command fails** because the historical
`work/test-results/hero_digest_no_idle.txt` baseline is absent. Do not relabel
that command passed or silently establish a post-change regression baseline.
No game arithmetic/tick implementation changed in this continuation.

Native Mesa-22/LLVM-15 allocation profile **passes**,
`20261017T175733Z-vertex-data-render-b5062172a0dd`, reusing pre-texture-release
candidate 165519: reviewed exact software reference PNG, nonempty trace,
**763,298,027 requested malloc bytes at global peak**. Earlier attempt
`20261017T175310Z-vertex-data-render-ba0b6ed27af7` failed correctly: profiling
the env wrapper produced a 36-byte/zero-allocation trace despite a valid frame.
Fixed launch order so env encloses heaptrack and heaptrack launches the actual
game directly. Allocation stack totals now stream the ~1.2-GiB file instead of
loading it all into memory. Trace/reports/failed evidence are preserved.
Heuristic old-Radeon owner summary and its script are in the failed run; source
stack export is retained and should be processed as a stream. No Mesa debug
optimization settings or production allocator policy were adopted.

All jobs in this continuation are terminal; no live Cargo/GPU/VM handle remains.
No commits, firmware changes, device writes or new physical SD2 paths. M2–M6
remain incomplete and the full goal stays active.

Prior continuation (2026-10-17, 17:52 UTC): implemented a separately pinned
native Mesa/LLVM prefix to control for the ARM lab's older software versions.
`native-software-prepare` **passes**, `20261017T174247Z-native-software-prepare-3e51391d7229`:
signed Debian snapshot, exact SDK package versions (Mesa 22.3.6-1+deb12u2,
LLVM 1:15.0.6-4+b1), run-owned download/extraction state, no package installation
or ARM SDK mutation. All 146 harness cases **pass**,
`20261017T174424Z-harness-60e99c92a163`. Prefix manifests reject changed/extra
files, architecture/profile mismatch, unsafe library providers and core C/C++
runtime overrides; runtime logs must identify the expected Mesa/LLVM versions.
The game alone selects this prefix; the compositor retains native libraries.

The version-matched full-scene texture control **passes**,
`20261017T174447Z-vertex-data-render-73ee2836fec5`, reusing frozen candidate
165519. Actual llvmpipe LLVM **15.0.6 / Mesa 22.3.6**, all 95 active pipelines,
complete visually reviewed 640×480/frame-180 Novalis image and clean log audit.
PNG SHA-256 `b337d2b9023bb849f2075bbcb48a2acd45f896f27fc9e16a12d3115f7e3e5845`.
Main updates advanced through 182; observed ~1.4 FPS is a native diagnostic,
not a handheld speed estimate. This narrows the ARM failure beyond a universal
failure of the older software stack, but does not isolate emulation from ISA,
memory pressure or target userspace. No ARM game capture or capacity pass.

The paired ordinary-storage control **also passes**,
`20261017T174851Z-storage-render-f9f9a25b88b9`, same prefix and frozen candidate
165747, reviewed full scene and clean log audit. Strict same-source/fixture/
settings comparison **passes**, zero differing pixels,
`20261017T175115Z-render-compare-30ebf7d438e3`. Both PNGs have the hash above.
Exec 70543/10365 are terminal; no live build/render lane remains. Next: use
physical Mali presentation probes when SSH is available, and investigate ARM
memory/emulation separately; preserve the unchanged 1-GiB gate and failures.

The user confirmed 192.0.2.11 and reconnected the handheld. Read-only retry
`20261017T175047Z-inventory-93cb93fa5d87` still failed No route to host;
the subsequent container check
`20261017T175132Z-device-platform-302b2af71d5e` reached **Connection refused**
on port 22. Host route uses wlp1s0/source 192.0.2.42; direct ping had no replies.
Asked the user to check/enable muOS SSH. No device writes or new SD2 paths;
the four retained device runs in handheld.md remain the complete inventory.

Prior continuation (2026-10-17, 17:34 UTC): the two-arena ARM run is **terminal,
failed client timeout after 1200 seconds**. No kernel OOM, but only 16 main
updates and no frame-180 capture. Loader/child receipts confirm arena_max=2.
Full evidence below; host exec 86959 and QEMU 22601 are finished. No capacity,
ARM game-rendering or feasibility pass.

Implemented and exercised native full-game `--software` controls: same complete
640×480/frame-180 scene, actual llvmpipe adapter required, software variables
recorded/cleared, explicit 1200-second software deadline; normal native runs
retain 300 seconds. All **142 harness cases pass**,
`20261017T172741Z-harness-b726402ea85b`. No Rust changes in this continuation.
Native CPU texture control **passes**, `20261017T172807Z-vertex-data-render-5c6c22171869`,
reusing frozen candidate 165519. Ordinary storage control **passes**,
`20261017T173125Z-storage-render-844ab216db1a`, reusing candidate 165747. Both are
actual llvmpipe LLVM **21.1.8 / Mesa 25.3.6**, complete reviewed images, clean logs,
95/103 active pipelines respectively. Strict same-source/settings/fixture
comparison **passes**, zero differing pixels,
`20261017T173239Z-render-compare-d9d616647c26`. Both PNG SHA-256:
`32a064900fb970c12b6c69c92a8fb4aa99434f84e7364fe3d98c97f89603aa02`.
This is a separate software reference, not byte equality with Radeon or an ARM
capture. All jobs from this continuation are terminal; no competing job remains.

This narrows the ARM stall toward emulation or the older ARM software stack;
it does not isolate architecture alone (ARM uses Mesa 22.3.6 / LLVM 15.0.6).
Next: obtain a separately pinned, version-matched native software control or
investigate a rooted A53 userspace graphics lane to separate these factors.
Preserve the existing default four-A53/1-GiB/no-swap, complete-scene/frame-180
gate and its failures. Expected native Mesa/LLVM-15 library files under the
cross container's `/usr/lib/x86_64-linux-gnu/` were absent; do not assume a
matching x86 runtime is already installed or mutate the pinned ARM SDK to add it.

Read-only physical retry `20261017T171702Z-inventory-bee9683bb4c5` failed
**No route to host**, before device writes. No new physical SD2 files or commits.
The full M2–M6 goal remains open.

Earlier in this continuation: added passive render-world diagnostics for
current mesh slab count/allocated GPU buffer capacity, logging only changes with
`RC_RENDER_DIAG=1`. This excludes retired buffers, staging, textures and opaque
driver memory. New native-only `--default-slab-nodes` restores upstream's node
capacity on the same zero-storage path for a controlled GPU-capacity comparison;
normal runs remain at 16,384 nodes, ordinary storage retains upstream defaults.
Software ARM game orchestration explicitly clears this diagnostic override.

Check-all, texture-feature Clippy, fixture units, eight guards and all 140 harness
cases **pass**, `20261017T165451Z-slab-capacity-checks-owhudkw8` (harness
`20261017T165510Z-harness-285f42ee722f`). Full native texture capture **passes**,
`20261017T165519Z-vertex-data-render-01f441fc9b26`; the exact same candidate with
upstream nodes **also passes**, `20261017T165716Z-vertex-data-render-e89489702102`.
Both retain the exact reference PNG, all 97 active pipelines and **11 mesh slabs,
36,627,512 GPU buffer bytes**. Reducing CPU node bookkeeping does not increase
current mesh GPU capacity in this complete Novalis scene. The latter run retains
`slab-capacity-comparison.json`, candidate hashes and image reviews. This is not
total GPU memory or an all-level claim.

The fresh ordinary-storage control **passes**,
`20261017T165747Z-storage-render-adf965d1cfa6`: genuine Radeon ES 3.2, all 103
active pipelines, clean log audit, same reference PNG and 11 mesh slabs with
36,627,512 GPU buffer bytes. Strict same-source/fixture/settings decoded RGBA
comparison to the new texture run **passes**, zero differing pixels,
`20261017T165926Z-render-compare-7ce6112b3191`. All native jobs are terminal.

Full ARM first-level replay at the unchanged **four A53 / 1 GiB / no swap**
contract **failed kernel OOM**, `20261017T165937Z-bridge-vm-970122ed5c32`.
Session 17475 is terminal. Sampled worker PSS peak 878,075 KiB, RSS 898,524 KiB,
client HWM 843,840 KiB; killed client anon RSS 861,728 KiB. Exit -9, not forced,
not timed out, stdout EOF and SD2/root unmounts clean. Only four main updates,
no frame-180 capture. Five 1-GiB attempts now fail (four OOM / one deadline).
The last glibc report has 498,402,080 used / 219,548,896 free arena bytes;
free arena bytes are not necessarily resident pages but retention is a concrete
next suspect. Do not equate the native heap savings with a capacity pass.

Added explicit software-game-only `--software-malloc-arena-max 2`. It tunes only
the owned game child, clears ambient `MALLOC_*` / `GLIBC_TUNABLES` even in default
controls, preserves RAM/swap/content/quality/frame and checks the actual pinned
loader's `--list-tunables` output before launch. Policy/fixture/child environment
and raw loader output are retained. No production allocator policy changed.
The glibc 2.38 upstream manual documents this setting; source linked in the lab
README. All **142 harness cases pass**, `20261017T170608Z-harness-4998a39c1922`,
including child-only inheritance and non-game/CLI rejection.

The same ARM candidate with explicit two-arena setting **timed out**,
`20261017T170638Z-bridge-vm-c5087712d852`. All **95 active pipelines ready** at
17:11:06, then only **16 main updates** by the deadline. Last progress stayed at
16 for several minutes, but memory sampling continued; do not infer deadlock
from quiet logs alone. Actual target loader output is
`glibc.malloc.arena_max: 0x2`, child environment `MALLOC_ARENA_MAX=2`.
Sampled worker peak PSS **895,804 KiB**, RSS 901,336 KiB, client HWM **866,344 KiB**,
238 samples. No kernel OOM. Client exit -9 was controller-forced after timeout,
stdout EOF true. Weston/seatd exit 0, nonforced; SD2/root clean unmounts. No
capture or successful post-client protocol marker; overall result is failed.
Exec 86959 / QEMU 22601 (parents 22417/22406) are terminal, not live handles.
At a comparable earlier report, arena size fell from 717,950,976 to 619,253,760
bytes with nearly identical used bytes (~498 MB), but later pressure rose.
This did not pass the 650-MiB complete-stack budget or first-level graphics gate.
The 164305 ARM candidate has both memory fixes; the latest additions are passive
mesh-capacity counters and the explicit native node-control override.
No target memory gate or hardware game acceptance yet. A read-only host route/
neighbor check confirms the expected 192.0.2.0/24 LAN, with the recorded
handheld address in FAILED state; no MAC was pinned in the old device inventory,
so unrelated neighbors were not probed. No device writes or new SD2 files.

Prior continuation (2026-10-17, 16:53 UTC): keep using **SD2 `/mnt/sdcard`**
(`/dev/mmcblk1p1`) for device task reads/writes, per the user's durable instruction.
Verify the real mount before writes; use `/mnt/sdcard/rerac/lab/releases/` for
immutable candidates, unique `lab/runs/` directories for disposable evidence,
`gamedata/` for read-only fixtures and `userdata/` for persistent user content.
Maintain exact-path cleanup inventories, preserve shared releases/user content,
and never fall back to SD1/root storage. The [storage workflow](handheld.md#device-storage-and-cleanup)
still lists exactly four retained device runs; no new device files this turn.

Native allocation profiling now has a successful baseline:
`20261017T155224Z-vertex-data-render-4ae9d3f6d6df`, requested heap peak
704,534,652 bytes. It exposed 48 MiB of offset-allocator node bookkeeping.
Vendored exact published Bevy render 0.19.1, preserving both licenses, archive
checksum, 87 upstream file hashes and a reversible patch. The optional
zero-storage renderer uses 16,384 metadata nodes per slab instead of 131,072;
ordinary storage rendering retains the original default. Payload slab sizes,
growth and scene content are unchanged. The actual GLES metadata-overflow test
checks patterned GPU readbacks across spill/free/reallocation and full release;
both GPU tests pass in `20261017T161121Z-vertex-data-gpu-54c16301f43b`.
The provenance reconstruction test is included in all **140 passing harness
cases**, `20261017T161618Z-harness-836057560fc2`.

Reduced-bookkeeping profile `20261017T161723Z-vertex-data-render-437e0e9a8b8e`
passes all 97 active pipelines and retains the exact reference Novalis PNG
SHA-256 `2f15b996a7d0bf8a64774f20da9da7de047c1855b624deaba27380414224d899`.
At its global heap peak, node bookkeeping is 9.5 MiB: a measured **38.5 MiB
reduction**. Total requested peak is 662,187,455 bytes. These are native malloc
attributions, not target RSS/GPU memory or a feasibility pass. Ordinary storage
control `20261017T162423Z-storage-render-c9a848e74961` and strict comparison
`20261017T162820Z-render-compare-eb35a760f76f` pass with exact decoded pixels.

The same profile found eight hidden UI canvases eagerly allocating 1024×832
targets. They now start at 1×1 and get their full frame-sized target before
becoming visible. The first-show/hide/resize/reopen lifecycle unit passes.
Full-scene profile `20261017T163253Z-vertex-data-render-678835e1d0df` **failed**:
debugger shows a lock cycle between heaptrack_free inside ALSA/PipeWire dlclose
and heaptrack_malloc/dl_iterate_phdr on an asset worker. Preserved 20-frame thread
backtraces and interruption receipt; SIGTERM only to the verified owned client,
exit 143. Partial allocation results are not accepted. Sessions 88065/63545 ended.
Unprofiled replay of that exact candidate **passes** with the reference PNG
above, `20261017T163718Z-vertex-data-render-f4a67748cb1d`; image inspected.
`RC_AUDIO=0` now also disables Bevy's output-device plugin, avoiding unexpected
ALSA/PipeWire initialization in audio-off tests. Ordinary audio-enabled play
uses its existing plugin. Native checks **pass** under
`20261017T163816Z-canvas-checks-nl9j9ppg`: check-all, texture-feature Clippy,
1,038 units / four ignored, eight guards and vertex-data-native. Profile repeat
`20261017T164006Z-vertex-data-render-615e8af81e96` **passes**, all 97 active
pipelines, clean log audit and exact reference PNG (viewed). Canvas creation
accounts for 2,432 bytes at the global heap peak versus 27,265,880 before:
about **26 MiB less**. Slab bookkeeping stays 9.5 MiB. Total requested heap peak
is 641,006,896 bytes; peak timing/other categories vary, and these observations
still do not establish total memory or target feasibility. The three-run
comparison is preserved in `canvas-comparison.json`; all raw traces remain.
Audio-off profiling now completes without the ALSA/PipeWire lock cycle.

ARM cross-build with these changes **passes**,
`20261017T164305Z-build-273569e5abf8`; binary SHA-256
`13ec72225d0a9f8130593dfc7778f8b95dddbfd1250bac016b6d46b8952f3c4b`,
200,874,984 bytes. Matching assets, separate symbols and all three vendored
dependency license pairs/patches are frozen. Recursive ELF audit and all four
startup/ABI cases pass, `20261017T164725Z-abi-08e5829fa81c`.
Replay ARM memory next. Measure mesh slab GPU buffer bytes as well as
CPU bookkeeping before treating the node cap as a total-memory improvement.
The frozen runtime controller suite on the minimal initrd **passes**,
`20261017T164827Z-bridge-vm-133cd39c35d8`. Six scenarios plus two deadline repeats
all pass: actual desktop-shell X11 protocol, Crusty loading, status 7, exec error,
controller death and three deadlines. All foreground values/inodes restored,
owned loops released, nonforced clean deadline shutdown and clean SD2/root
unmounts. Independent read-only verification **passes**,
`20261017T165212Z-verify-runtime-ba4dbf41f272`. Session 66092 is terminal.
The first attempt 164756 / 40826 was rejected before VM startup because a
concurrent handoff edit changed source during freezing; preserved failure,
no device writes. Wait for source archive and `serial.log` before editing even
documentation during a VM freeze. All jobs from this continuation are finished.

Next: measure mesh slab GPU capacity, run a fresh ordinary-storage control and
strict comparison for the common canvas/audio-off changes, then replay the new
ARM candidate's full first level/memory contract. No real ARM game capture yet;
the four prior 1-GiB failures and 2-GiB diagnostic timeout remain failures.
Read-only SSH retry
`20261017T163901Z-inventory-4982de897a74` failed **No route to host** before
device writes; actual Mali/Crusty/game acceptance and M2–M6 remain open. No commits.

Prior continuation (2026-10-17, 15:53 UTC): larger-memory diagnostic 152115 is
**terminal, failed client timeout after 1200 seconds**. All 95 active pipelines
were ready; no frame-180 capture. Sampled worker PSS peaked at 1,168,271 KiB,
client HWM 1,124,860 KiB. No kernel OOM; client exit -9 was controller-forced,
stdout EOF and all fixture/SD2/root unmounts were clean; Weston/seatd exit 0,
not forced. At 15:39 the specific owned QEMU used about one CPU over a one-second
read, so do not infer a presentation wait from quiet logs. This graphics-only
2-GiB diagnostic still proves neither rendering success nor memory feasibility.
Session 20628 and QEMU PID 21152 are finished; do not poll/restart them.

New retained-vector diagnostics compile and pass tests:
`20261017T1542-retained-checks-Tvx7pb` (check-all, texture-feature Clippy,
units/guards/texture tests). Native full-scene pass
`20261017T154350Z-vertex-data-render-c680895c2d16` retains the exact reference
PNG SHA-256 `2f15b996a7d0bf8a64774f20da9da7de047c1855b624deaba27380414224d899`.
It reports 7,993,844 level animation vector bytes and 26,595,328 decoded base
texture bytes; these alone cannot explain the total footprint. Its scheduler
counter ran too early and showed zero before Play initialisation. That counter
now lives in the periodic allocator report and explicitly reports unavailable
until Play exists. Compile/lint/fixture units/guards pass after this fix under
`20261017T1552-profile-checks-He5jDN`. No ownership/animation changes.

Installed **container-only** heaptrack 1.5.0-9.fc43 in `rerac-dev` (DNF installed
259 MiB of dependencies; no host packages or game/runtime inputs changed).
Native render lanes now support `--profile-allocations`, launching only the
owned game with record-only heaptrack, no live-process attach/debug downloads.
They retain tool/runtime hashes, compressed trace, unmerged peak stacks and
costs at the global peak. This is malloc-family attribution, not total RSS,
Mali memory or performance. Harness **139 passed** under
`20261017T155028Z-harness-f15f3ad9c5e0`; missing-profiler and dispatch guards
included. Actual profiling-mode replay was then **live** (now passed, see above):
`20261017T155224Z-vertex-data-render-4ae9d3f6d6df`, host exec **43529**.
It used the complete 640×480/frame-180 scene, synchronous pipelines and the
16-KiB uniform batch limit. Inspect logs, decoded image and allocation analysis
before accepting profiling results. Final harness/guard replay and the frozen
runtime controller regression on the new minimal VM inputs remain to finish.

Next: use measured dominant allocation stacks to choose the next memory fix;
avoid guessing that the small known animation vectors dominate. Device SSH
last failed at 151152 before writes; SD2 inventory remains four directories.
All earlier evidence/user data are preserved, no commits; full M2–M6 goal open.

Prior continuation (2026-10-17, 15:37 UTC): the prior turn made concrete progress
(native memory reduction with exact pixels, minimal ARM boot, rebuilt ARM ABI,
138-case harness and a real 1-GiB OOM result). The same larger-memory diagnostic
`20261017T152115Z-bridge-vm-b435a962d224` / host exec **20628** is still live;
it is not an abandoned process or a reason to restart. At 15:37 it has all 95
active pipelines ready, sampled worker PSS about 1.1 GiB and no capture. Keep
the existing client 1200 / outer 1320-second deadlines (client began roughly
15:21:50); re-poll that handle or actual QEMU PID 21152 inside
`rerac-handheld-device`. No competing Cargo/GPU jobs.

Prepared passive retained-data counters while that frozen candidate runs:
`MobyAnimClass::retained_bytes()` sums its owned vector capacities, main-world
startup reports compare level/scheduler animation copies and decoded textures,
and RC_RENDER_DIAG FPS reports include total main updates. No ownership or
animation behavior change, but these additions **are not compiled/tested yet**.
After the diagnostic is terminal, inspect its logs/capture/memory/cleanup, run
native compile/lint/fixture tests and guards, then use a fresh native capture
to measure the retained classes before choosing a sharing/eviction change.
The candidate currently running predates these new counters. Hardware/SD2
state and the full incomplete M2–M6 goal remain as below.

Prior continuation (2026-10-17, 15:08 UTC): the upload-budget experiment is
**rejected and removed**. Its native texture/storage captures
`20261017T145919Z-vertex-data-render-f728c165ba3f` and
`20261017T150114Z-storage-render-6da36b7e9e7b` passed automated nonblank checks
but visibly corrupted/missed major scene assets. Both have append-only rejecting
`visual-review.json` receipts. A completed capture is not visual acceptance.
Unlimited uploads restore exact Novalis pixels on the same binaries:
`20261017T150311Z-vertex-data-render-f364ee371b75` (texture),
`20261017T150329Z-storage-render-5c7b36b685ee` (ordinary), and
`20261017T150423Z-vertex-data-render-3fc47f76ec6c` (texture + synchronous
compilation). All PNGs, including the earlier 085422 reference, share SHA-256
`2f15b996a7d0bf8a64774f20da9da7de047c1855b624deaba27380414224d899`.
Strict source/scene/pixel comparison passes
`20261017T150455Z-render-compare-6bdef2ad9f43`. Synchronous compilation alone
is not the corruption cause. Normal native validation is unlimited/asynchronous;
`--sync-pipelines` is an explicit native diagnostic. ARM software uses unlimited
uploads and synchronous compilation. `RC_UPLOAD_BUDGET_MIB` no longer exists.

The texture + actual-storage control
`20261017T150533Z-vertex-data-render-e021fe000a15` also has identical pixels.
Its last glibc used counter is 622,854,256 bytes, versus 1.41–1.51 GB in the
zero-storage captures. These are allocator observations, not total/peak PSS or
proof of which allocations dominate. The zero-storage uniform path is the next
target: it now requests a 16-KiB uniform binding limit to reduce Bevy's mesh
batch array size without omitting content. Native run
`20261017T150700Z-vertex-data-render-b8896132c0f5` **passed**, all 97 active
pipelines and the exact reference PNG above. Comparable glibc used observation
631,966,576 bytes. ARM cross-build `20261017T151212Z-build-c74d57a09b37`
passed, binary SHA-256
`620bc9918ef99f4d4136a2ee8f0cec440cf1c04137393c57fff8eeff7c7aab54`,
200,856,720 bytes; four startup/ABI cases pass under
`20261017T151434Z-abi-c59745a65ee4`. Actual 1-GiB Novalis replay
`20261017T151645Z-bridge-vm-56406b6cd254` **failed OOM** before capture:
sampled worker PSS 896,418 KiB, client HWM 867,420 KiB; kernel reports killed
client anon RSS 879,536 KiB. Exit -9, not controller-forced or timed out;
fixtures/SD2/root unmounted cleanly. It used the fresh minimal boot image,
unlimited uploads, 16-KiB uniform bindings and the full scene. Memory gate
remains failed. Larger-memory **graphics-only diagnostic**
`20261017T152115Z-bridge-vm-b435a962d224` is live (host exec 20628), identical
candidate/scene with explicit `--software-diagnostic-memory-mib 2048`.
Poll that handle/actual process before another Cargo/GPU job. It cannot pass
the original capacity/650-MiB feasibility gate. No ARM rendered-game claim yet.

The former live 143523 ARM run is terminal: client timeout after 1200 seconds,
forced owned-client kill, all fixture/SD2/root unmounts clean. No capture;
sampled peak worker PSS 779,642 KiB, client HWM 748,112 KiB. Candidate SHA-256
`e711a174ebee3f4f8b643f66a76ded78cf702585787e87a86c267287c96784dd`,
201,113,632 bytes. No success claim for any of the three game VM attempts.

The VM starts with 132,220 KiB Shmem before the game, retaining the complete
Debian installer initramfs outside chroot. New `initrd.py` derives a small boot
archive by selecting exact pinned BusyBox/loader/libc/console records, then
adding only the existing required modules and bootstrap. It preserves original
inputs and validates types, device numbers, duplicates and truncation. Actual
ARM surface replay **passed** under
`20261017T151025Z-bridge-vm-97d668d6feae`: all 48 presents/resizes/readbacks,
clean servers and SD2/root unmount. Readback PNG reviewed. Initial available RAM
is now 894,896 KiB (previous 762,796), Shmem 5,284 KiB (previous 132,220).
The failed first minimal boot 150841 exposed missing CRC32C crypto; the new
module overlay explicitly loads it from the same pinned package. Use fresh
inputs `20261017T150952Z-vm-prepare-df48e7f14285`; originals remain intact.
Keep the default four-A53/1-GiB/no-swap gate.
An explicit `--software-diagnostic-memory-mib 2048` is available only for game
graphics investigation; memory receipts label it ineligible for feasibility.
Do not treat graphics success as passing the 650-MiB stack/transition gate.

Memory sampling now runs on one daemon thread so slow smaps reads cannot block
log draining/deadlines. It records anonymous/file-backed PSS, thread counts and
guest free/swap counters; peaks remain sampled. Harness **137 passed** under
`20261017T145622Z-harness-a373c52f8c85`. Native checks are in
`20261017T1457-native-checks-NVPDLy` (check-all passed; stricter -D warnings
found unchanged baseline lints) and `20261017T1458-native-checks-WEvYog`
(canonical Clippy both graphs, 1,037 unit tests/4 ignored, six data lifecycle,
eight guards, plus texture/pipeline units passed). Texture units have their own
`20261017T145838Z-vertex-data-native-8116e510e44d`. Later uniform-limit tuning
has final native checks under `20261017T1516-native-final-Ix1NWh`: check-all,
texture-feature Clippy, units, eight guards and texture/pipeline checks passed.
Final texture-unit run is recorded by that directory's log. Harness dispatch
initially failed 151443 when a new positional parameter shifted a mock contract;
passing the new option by keyword fixes it. Harness 151522 passes all 137 cases.
After that, `render.compare` was tightened to reject an explicit negative visual
review even when automatic checks passed, with one new negative test; its
138-case replay **passed** as `20261017T152028Z-harness-8f7f6f6edd6c`.

Next: finish the live diagnostic ARM game replay, inspect full logs/memory and
any decoded capture, then update the queue with its exact achieved scope.
Investigate measured allocator retention/live data costs next; native allocator
counters include large free arena regions, but no trim/arena-policy fix has
been tested. The separate larger-memory diagnostic cannot pass feasibility.
At 15:32 UTC the live diagnostic has all 95 active pipelines ready and sampled
worker PSS about 1.1 GiB, but no capture yet. It renders very slowly; retain the
existing 1200/1320-second deadlines and poll the same host session 20628. Do not
restart it on a short observation timeout. A faster PRoot/user-mode graphics
lane was only explored, not implemented; it needs an explicitly owned native
X11 server and shared socket/network namespace, not a host desktop connection.
For later heap attribution, source inspection found deep `MobyAnimClass`
sequence clones; menus/scenes/travel also mutate sequences. Measure those bytes
before changing ownership and preserve mutation isolation. No animation code
or allocator policy was changed in this continuation.
Latest physical attempt `20261017T151152Z-device-egl-be7c334a3e63` still refuses
SSH before ABI/archive/upload. No new device files or commits. The SD2 policy,
four retained device-run inventory, user containers/content and full M2–M6 goal
remain unchanged. Do not mark the objective complete.

Prior continuation (2026-10-17, 14:37 UTC; upload experiment superseded above): extended the ARM software lane to
the frozen engine vertex-data test and the actual zero-storage game candidate.
Word test pass `20261017T140059Z-bridge-vm-2c5c5a3ae62e` exercises 8,192 words,
matrix/float decoding, bounds/length and same-allocation updates twice on actual
A53/SDK llvmpipe ES 3.2. The preceding 135603 run's test passed but its host audit
mistook the exact `0 failed` libtest summary for an error. The exception is now
limited to the validated one-test success-summary format; real test/shader
failures still fail. Peak sampled worker PSS was 115,045 KiB and client HWM
98,780 KiB; this is software/guest evidence, not handheld memory.

The game lane validates all 2,937 fixture files/all 19 levels and adds a separate
read-only 9p share at `/game-data`; the guest verifies EROFS and unmounts it.
Settings/cards/cache remain disabled, ordinary output stays on virtual SD2.
It streams app logs to serial, samples owned-namespace PSS/RSS/client HWM and
requires a real nonblank 640×480 frame-180 capture with all active pipelines
ready. No quality, level-content or capture-frame reduction is permitted.

Two real Novalis runs **failed** the unchanged 1-GiB VM memory gate:
`20261017T140701Z-bridge-vm-bcdf4d5ca65e` (unlimited uploads, candidate
`20261017T140320Z-build-134ac19d2093/candidate`, SHA-256
`b57a3011dc054dbf6c4ff2ed45d0fc0bab53b97f50d78bc5629160b386d6fe0d`)
and `20261017T141917Z-bridge-vm-106b00641399` (16 MiB upload budget, candidate
`20261017T141652Z-build-f6b644f74e8b/candidate`, SHA-256
`19bc86ac2795b937c14c444a5c46683a81fdb7ae1c01b2d1a1a42dccb24c747b`).
Both reached actual ES 3.2/zero storage and complete CPU world setup, then the
kernel OOM-killed the game before capture. Sampled worker PSS peaked at 777,686
and 778,347 KiB. Clean fixture/SD2/root unmount passed, but these are failures,
not rendered-game or feasibility passes. The upload budget alone is insufficient.

`RC_WINDOW_SIZE=640x480` now sets the initial window and game-frame allocation;
desktop default stays 1024×768. `RC_UPLOAD_BUDGET_MIB=16` uses Bevy's soft
upload limiter; no assets are omitted. `RC_PIPELINE_SYNC=1` selects synchronous
compilation. Diagnostics report actual adapter identity, main-world asset bytes
after LevelPostStartup and lump-cache residency. Linux software sampling is
every five seconds to reduce observer overhead; PSS peaks are sampled and may
miss transients. The exact pinned winit WARN about absent XSETTINGS/Xft reload
is classified as expected; other severity/source/messages remain fatal.

Current candidate `20261017T143244Z-build-578e55210101/candidate` built/audited.
It combines the same upload budget with synchronous pipelines. Actual 1-GiB
Novalis run `20261017T143523Z-bridge-vm-20f4a38e7bfe` is **live** (host exec
session 50755). Poll that existing handle or inspect its actual Podman/QEMU
process before considering a restart. It uses 1200-second client / 1320-second
outer deadlines. Do not overlap Cargo/GPU jobs. No renderer/CPU-memory success
claim yet; native checks and final verification remain outstanding.
Its post-world counters: 614 images/49,439,036 bytes, 1,155 meshes/11,652,676
vertex-attribute bytes, 18 shader-data assets/5,991,640 bytes; five cached lumps
hold 25,867,456 bytes, all currently cache-only. These are partial categories,
not total heap/GPU accounting. Initial-window candidate's four ARM startup cases
passed `20261017T140617Z-abi-088db722a4e7`; 132 harness cases passed
`20261017T140551Z-harness-d2413f78e6cc`. Later compilation/diagnostic changes
still require their final tests. Preserve failed runs, all earlier evidence,
the user's containers/content and the SD2 instruction. No new physical-device
files or commits. M2–M6 and the full goal remain incomplete.

Prior continuation (2026-10-17, 13:53 UTC): added the plan's real ARM software
GLES lane. `bridge-vm --vfat --root FETCH_RUN --vm-inputs VM_INPUTS
--seatd-candidate DIR --software-candidate DIR` accepts the frozen EGL or X11
surface probe, using a separate pinned SDK Mesa 22.3.6/LLVM 15.0.6 prefix with
the muOS loader/libc. Never deploy this overlay or combine it with production
runtime/foreground/Crusty modes. No downloads or OS/SDK mutations were needed.
All ordinary output stays on virtual SD2. The hardware remains untouched.

Actual ARM EGL pass: `20261017T132611Z-bridge-vm-f269a584345f`, 16 swaps and
all 307,200 triangle/back-buffer pixels exact. Actual ARM winit/wgpu pass:
`20261017T133631Z-bridge-vm-d7d84ec1f09b`, 48 FIFO presents, both actual resizes,
three exact upload/readbacks and clean server/SD2/root teardown. Logs are
audited and PNGs reviewed. The software overlay now explicitly audits Mesa
and winit dlopen roots, including two XKB libraries from pinned Westonpack.
GNU core libraries stay firmware providers. Exact local-origin RUNPATHs are
allowed only inside this owned prefix; the default ABI audit stays strict.

The probe exposed a real display-policy issue: kiosk keeps managed windows at
640×480. Diagnostic failure `20261017T133413Z-bridge-vm-bafeb7ed16f1` completed
stage 0, then had zero stage-1 presents and an unchanged window at its original
30-second deadline. The pinned **desktop shell** passes all three stages.
Missing Compose data was fixed by selecting the private runtime locale view and
`C.UTF-8`; it was not exempted from log checks. Earlier 132505/132934 RUNPATH,
132720 dlopen and 133025 resize/locale failures are retained.

The shared runtime now validates kiosk/desktop selection and Compose resources.
`device-surface` requests desktop and requires `managed-surface-v1`, in addition
to X11 capabilities; the fixed-size EGL lane keeps kiosk. New runtime candidate:
`20261017T134011Z-build-bridge-runtime-18ccfdf3d189/candidate`, manifest SHA-256
`963527818607b361f4a0dfc59d0a607a4d3b0a7aaf9f2f1bdd24db1fb9618935`;
source archive SHA-256
`6087ccd6928f4377f5030e99aa02227edcc36e7d948577ba39a668ebddd16cce`.
Its full ARM/FAT runtime suite passed under
`20261017T134036Z-bridge-vm-c64471abdee3`; all three deadlines remain nonforced
124/application -15/worker 130 and runtime-clean, with exact foreground and
owned-loop recovery and clean guest SD2/root unmount. Independent receipt/log/
source verification passed `20261017T134445Z-verify-runtime-98bac83c1b49`.
VM source archive SHA-256:
`f3ff7c8f082a5606859631ae9c0f9636ddc6796e3df74f9d9c549dfbc5406590`.
The protocol case now proves actual desktop-shell launch; the other seven cases
retain kiosk. Final harness: 129 passed
`20261017T135143Z-harness-62b2c98843d7`; eight repository guards passed
`20261017T135212Z-repo-guards-24c40b4f14d5`. Diff checks pass. All owned
validation jobs are terminal; user containers and the existing compositor are
preserved. No commits or device cleanup were performed.
Final software replays with the finalized helper both pass:
surface `20261017T134618Z-bridge-vm-e4fb1c7ff951`, desktop shell;
EGL `20261017T134731Z-bridge-vm-8a6877bd843f`, kiosk shell. Logs/readbacks,
driver identity, shell choice and clean guest shutdown are checked; final PNGs
were reviewed. Their source archive SHA-256 values are
`904763dd688aa0a0b5c9896d1c377ea105dbb29e35fe6c503558826300746f33` and
`2d963fac7238c00a681709e8b610a0210263f46337f8966b5153c82b36677ae8`.
The intermediate `20261017T134517Z-bridge-vm-3c5a4806debb` stopped before boot
because a handoff edit raced source freezing; it is retained as a failed run.
Hold source steady during freezing, and never restart a merely unobserved job.

Use diagnostic ARM surface candidate
`20261017T133316Z-build-surface-f47d1bd8a01a/candidate`, SHA-256
`0481f68b2a7bd32818ec8e47e8168aa62325e235006bc5e898014dbc0e2b00d5`.
It is 11,266,536 bytes and adds resize/deadline state diagnostics. Pinned A53
version/usage/ELF checks pass `20261017T134927Z-surface-abi-138392a3c5de`.
Final native Radeon ES/X11 regression passes
`20261017T134900Z-surface-native-82bb8ddc15b9`, with audited complete logs,
reviewed PNG and clean Xwayland/client exit. Formatting and warnings-denied
Clippy pass `20261017T134835Z-surface-checks-9e039117c7b1`.
Read-only older-evidence compatibility check also passes
`20261017T135004Z-verify-runtime-1221bc9d8a82`, reference 131418.

Latest physical retry `20261017T135016Z-device-egl-6b10ec3a4396` with the new
runtime still refuses SSH, before inspection/ABI/uploads/writes. The earlier
read-only retry was `20261017T132104Z-device-platform-43b559c080e3`.
This is transport refusal; approved container execution works.
The SD2 inventory remains exactly the workflow's
four retained runs, with no new physical releases or ordinary files. Preserve
SD2 policy, all evidence and user containers. M2–M6/full goal are incomplete.
Next local work is the existing ARM vertex-word test and actual Bevy/game in the
software lane, with fixture/input/audio/memory coverage; next hardware work is
the prepared EGL/word/surface probes when SSH returns. Software Mesa cannot
prove Mali/Crusty graphics, physical scanout, control/audio quality or H700 FPS.

Prior continuation (2026-10-17, 13:20 UTC): explicit X11 selection is implemented
for the Rust surface lane. `surface-native --x11` passes on Radeon ES 3.2 under
`20261017T130954Z-surface-native-9dc547a95f3a`; llvmpipe passes under
`20261017T131010Z-surface-native-70b2151053c4`. Both cover 48 FIFO presents, two
window resizes, three exact offscreen upload/readbacks and clean client/server
teardown, with audited logs and reviewed PNGs. The default Wayland regression
passes `20261017T131245Z-surface-native-086f935a5564`.

The probe uses winit's `with_x11`, reports the actual raw display system and
requires X11 in the device lane. The client removes application Wayland display/
socket variables; `CRUSTY_WLDISP` still names the loader's private display.
`device-surface --candidate SURFACE_DIR --runtime-candidate RUNTIME_DIR` shares
the EGL lane's SD2/foreground/staging/retrieval and independent lifecycle/log
checks. It rejects older candidates lacking the new X11 capabilities before
SSH. Failed initialization's empty reserved JSON is a failed contract, with
the other evidence preserved. The bootstrap tests cover both fixed probe kinds.

Use new runtime `20261017T131301Z-build-bridge-runtime-8755a60e8c4f/candidate`,
manifest SHA-256
`92901d6fce63f89e2d9fac0aea6220473326f5db8fc85302fccd3869448860d8`.
New ARM surface `20261017T131314Z-build-surface-e257e550bfd7/candidate` is
11,263,328 bytes, SHA-256
`064a71c00cbe1558867a5cc38f55333d681b6d1331053334a8b6dde0b7b90aaf`.
Recursive ELF and A53 version/usage pass
`20261017T131350Z-surface-abi-6567343738e1`. Separate symbols/licenses and all
older evidence remain intact. Their source archives are recorded in the lab
README. The new runtime's complete ARM/FAT run passed under
`20261017T131418Z-bridge-vm-bb03f983a3d3`, with the same six controller cases
and two extra deadline repetitions. All three deadlines are nonforced, 124/
application -15/worker 130 and runtime-clean; exact foreground restoration,
owned loops/processes and clean guest SD2/root unmount pass. The guest has no
GPU, network or physical devices. Independent read-only receipt/log/source
verification passed `20261017T131810Z-verify-runtime-8560f480bf69`.
VM source archive SHA-256:
`84d80352d6f449e924dfc67f0d7aae152445f695ad0368c8c8e3a64f6ac9dc55`.
Final 123 harness tests passed `20261017T131906Z-harness-de5f7c1c6f7d`, including
an inherited Wayland socket; eight repository guards passed
`20261017T131923Z-repo-guards-66600fcc961a`. Surface Clippy passes with warnings
denied. Diff checks passed; all owned validation jobs finished.

SD2 remains the required main device drive. `AGENTS.md` and the hardware workflow
retain the user's instruction, exact mount guard, organized run/release/data
layout and cleanup inventory. Device evidence is still only the four exact SD2
directories listed in that workflow; all subsequent refused-SSH attempts have
created host evidence only. Latest read-only refusal:
`20261017T130412Z-device-platform-869afd4ecd29`. The new device surface attempt
`20261017T131833Z-device-surface-ebc7bd29e0ee` also stopped at refused SSH before
inspection, ABI execution or uploads, creating no device files. Approved
Podman/SSH execution works; this is a transport refusal. Preserve all user
content and shared releases; no cleanup or commits performed. Actual Mali EGL/wgpu/winit,
foreground/menu recovery, Bevy/game, controls/audio and M2–M6 remain incomplete.
Next: restore device transport, then run the C EGL, word and new surface probes
using the pinned candidates before advancing Bevy/game presentation.

Prior continuation (2026-10-17, 13:03 UTC): added shared
`handheld/launch.py`, immutable `build-bridge-runtime`, `device-egl` and read-only
`verify-runtime` lanes. The controller verifies inputs, leases the unique run
image and foreground state outside the worker, then supervises the application
and display inside the existing namespaces. It propagates application status,
records namespace/process/cleanup receipts and keeps automation settings/cards/
cache disabled. This is a probe runtime foundation, not the final persistent
PortMaster game launcher. It sources no broad wrapper or control script.

That continuation used fixed runtime candidate
`20261017T123748Z-build-bridge-runtime-da798a84a8fe/candidate`, manifest SHA-256
`551a2924be0832bed45ebd71876b84c465a13d2df4691d4e2121ba0e04a723ad`.
It contains the six shared Python helpers, unchanged private upstream seatd,
ISC project and MIT seatd licenses. Build/source/ABI/version receipts are kept;
its source archive SHA-256 is
`9423e2c237b20ef9b18830f9d90c4059b6fd7b27b69d85da3c1d88fdc1448ea5`.
Do not substitute the older 121311 candidate: strict run
`20261017T123158Z-bridge-vm-45504cc9365d` exposed an intermittent deadline
teardown failure. Group TERM could reach PID-1 twice and its outer 8-second
budget was shorter than inner cleanup. The fixed controller signals leaders
first, grants app cleanup 2 seconds and worker cleanup 15 seconds. Only owned
groups receive a forced fallback. A separate audit false positive came from the
`exec-error` path; exact owned-path text is normalized only for diagnostic
matching. Genuine errors/assertions remain rejected, and raw logs are unchanged.

Final ARM/FAT pass: `20261017T124458Z-bridge-vm-3fd34ebfa64e`, same VM inputs as
below, using that exact runtime candidate and a new 512 MiB virtual SD2. Six
cases cover real ARM Xlib protocol, actual Crusty loading, status 7, exec failure,
controller SIGKILL and deadline; two extra deadline repetitions also pass.
All three deadline cases return 124, application -15, worker 130, nonforced and
runtime-clean, with original foreground bytes/inodes restored and owned loops/
processes released. Existing runtime/loop/foreground/storage checks and clean
guest SD2/root unmount pass. Initial 121537 pass and fixed 123923 pass are retained.
Independent receipt/source/candidate/log revalidation passed
`20261017T125453Z-verify-runtime-708c61c12cec`. VM source archive SHA-256:
`a1a9338762a19db0f2efcfb44f72ee3e1f61230cdd45577944f792b30b5e7783`.
These generic ARM tests initialize no GPU and prove no stock-kernel/presentation.

The new physical command is `cargo xtask test-handheld device-egl --candidate
EGL_DIR --runtime-candidate RUNTIME_DIR`. It checks SSH and read-only platform/
idle frontend before ABI work or upload, stages/reuses separate immutable probe
and runtime releases, verifies the live frontend executable and SDL/mode state,
copies the installed archive into its SD2 run, supervises the actual EGL probe
and retrieves bounded hash-checked evidence. Host checks actual Mali identity,
all pixels, complete lifecycle/ownership receipts and logs. Physical scanout,
capture, input/audio and wgpu/Bevy/game remain separate gates. Root run/cleanup
and release references are explicit; all ordinary files stay on SD2. Device
attempt 122905 stopped at refused SSH before uploads. Fixed-candidate retry
`20261017T125704Z-device-egl-e4e377c1018b` also stopped there, creating no device
files. This is a transport refusal, with the approved Podman execution working.

Final 121 harness tests passed `20261017T130124Z-harness-964e74162a00`; eight repository
guards passed `20261017T130222Z-repo-guards-98e6e17c5cf2`. Diff checks passed;
both owned ARM containers have only their original idle process. No commits or new device
files. Its next step was explicit X11 selection for Rust, now implemented above.
The C probe explicitly uses Xlib and is unaffected; do not infer Rust backend
selection from its pass. M2–M6/full goal remain incomplete. Preserve SD2 policy,
all evidence and user containers.

Prior continuation (2026-10-17, 12:04 UTC): added production
`handheld/client.py` for the pinned `crusty_x11egl` client environment and optional
`namespaces.setup_paths(..., loader_tmp=True)`. The frozen Crusty 0.4 loader
creates `/tmp/CRUSTY_LIBEGL64.so` and `/tmp/CRUSTY_LIBSDL64.so`; FAT cannot store
these. The owned tmpfs now provides that fixed-path view while TMPDIR, HOME and
XDG cache/config/data bind to the run disk. The server receives no client
preload. Inherited Mesa/SDL/GL overrides are removed; only bounded explicit SDL
board settings are accepted. No broad wrapper or fake DRM device is used.

Actual ARM loader pass `20261017T114914Z-bridge-vm-e51ce11e9e39` proves ten EGL
method owners, the platform-extension resolver, real OS Mali/SDL function
pointers, two loader aliases and clean close. Crusty reports version 0.4, built
2025-04-10, from the already pinned archive. It never initializes a GPU/context.
New VM inputs `20261017T115423Z-vm-prepare-97f0b9faaa47` add matching FAT/NLS
modules and pinned Debian dosfstools 4.2-1. The package is extracted only into
new runs, with no host/container package installation. Its official-metadata
acquisition receipt is `20261017T115235Z-formatter-input-829f80817831`.

Final combined `--runtime-image --foreground --crusty-loader --vfat` pass:
`20261017T115909Z-bridge-vm-50e4cac976ff`. A new 256 MiB FAT virtual disk mounts
at guest `/mnt/sdcard`; normal runtime, foreground snapshots and logs live in
its uniquely named ReRAC run. Actual symlink creation fails EPERM on FAT, while
the private aliases work. All five ordinary storage locations have independently
verified payload bytes. Existing Xlib/Weston/seatd, read-only SquashFS, loop
faults, unrelated-mount preservation and ten foreground cases pass. Export
rejects symlinks/special files/content changes and preserves existing evidence.
Guest SD2 and root unmount cleanly. Generic 6.1/Cortex-A53 only; no stock-kernel,
GPU initialization or physical scanout claim. Earlier pass 115640 and failed
formatter path 115539 are retained; the correct package path is `/sbin/mkfs.fat`.

FAT deployment guards now reject case aliases in files/directories, trailing-dot
components and case aliases of the deployment receipt before extraction.
Final harness: 111 passed `20261017T120342Z-harness-02c53f7330f8`; actual native
prerequisite and six namespace/lifecycle cases passed
`20261017T120128Z-bridge-scope-c05830f9db75`; eight repo guards passed
`20261017T120238Z-repo-guards-3cc0e62c7726`. Latest device retry
`20261017T120241Z-device-platform-67ea5d3934c9` still refuses SSH; no new device
files. Device inspection now also reads bounded SDL settings and boot display
mode. The pinned firmware frontend script uses `muxfrontend`; VM foreground
fixtures use synthetic `muxplore`. Observe actual foreground/SDL state before
choosing device launch allowances; do not copy the fixture assumption.

Next: the common loader/path foundations are ready; implement the scoped device
probe controller/staging/retrieval and execute actual EGL/word/surface/Bevy/game
gates when transport returns. Physical frontend/menu recovery, controls, audio,
budgets, packaging and M2–M6/full goal remain incomplete. Preserve SD2 policy,
all previous evidence and user containers. No commits made.

Prior continuation (2026-10-17, 11:42 UTC): production
`crates/rc-engine/handheld/foreground.py` now invokes only the exact pinned muOS
module, not the broad control script. It rejects busy/unsafe/missing OS state,
snapshots bytes and uses a separate watcher for registration and restoration.
The watcher isolates its mount view, binds only captured inodes at the fixed OS
paths and preserves foreign values, replacements and newly appearing optional
fields. Its two tiny tmpfs directory views disappear on exit. A pre-unshare FD
cannot be a bind source; reopen/verify in the clone before mounting. The first
failure `20261017T113152Z-bridge-vm-7c3423bfbc16` is retained; do not undo this fix.

Final combined ARM pass: `20261017T114019Z-bridge-vm-763f97f0e51a`, using the
same pinned VM inputs/private upstream seatd as below. It exercises real
headless ARM client registration, clean Weston/seatd, read-only SquashFS and
all loop cleanup cases, plus ten foreground cases: modern/legacy only, body
exception, controller death during/after registration, foreign value, replaced
path, busy state, partial real-helper failure and a newly appearing field.
Expected application/failure statuses, exact bytes, cleanup actions and complete
case/field coverage are checked independently by the host. Guest unmount and
poweroff are clean; earlier passes 113459/113740 remain intact.
Generic ARM fixtures do not prove physical frontend recovery, stock 4.9 or Mali.

Final checks: 104 harness tests passed `20261017T114210Z-harness-8e1b2eba483d`;
eight guards passed `20261017T114222Z-repo-guards-27e16802d240`.
Read-only device retry `20261017T113907Z-device-platform-4fed28f2ffd0` still
refuses port 22; no new device files. SD2 remains the main read/write drive,
with all task payloads/logs/receipts in its owned ReRAC tree. Only necessary
existing OS foreground protocol fields are updated/restored outside SD2; that
exception has not run on hardware. See the workflow's storage policy.
Next: compose/exercise the scoped device adapter, then actual EGL/word/surface/
Bevy/game gates when SSH returns. M2–M6 and the full goal remain incomplete.

Prior continuation (2026-10-17, 11:15 UTC): added standalone Xlib/EGL/GLES
triangle probe `tools/handheld/probes/egl_window.c`, with `egl-native
[--software]`, `egl-fault`, `build-egl`, `egl-abi --candidate DIR` lanes.
It explicitly binds GLES, requests/queries actual ES 3.2, creates a real 640×480
back-buffered/single-sample window, requests advertised swap interval 1, changes
triangle color for 16 successful swaps, verifies all 307,200 pixels and tears
down GL/EGL/X11 before reporting success. Readback is before the final swap;
no physical scanout claim. Host row-intersection oracle independently checks
bytes and exports the PNG. Both final images were visually reviewed.

Native Radeon 760M pass: `20261017T110902Z-egl-native-276c2b7d7b5a`.
Actual llvmpipe pass: `20261017T110850Z-egl-native-f6a67d8fac97`.
Invalid-shader negative control passed
`20261017T110751Z-egl-fault-568b3d5e878b`: status 4, clean teardown, no positive
report/readback, exact compiler diagnostic classified; other errors still fail.
New owned Xwayland uses an inherited abstract socket because the dev container's
host X11 socket directory is read-only. Its readiness/termination and helper
reaping are supervised. Software display uses pixman/SHM with GLX disabled,
avoiding hardware probes; the common display helper defaults to GL as before.
Xwayland 24.1.13 and new dependencies were installed only inside rerac-dev;
existing Mesa 25.3.6/libX11/Weston were not upgraded. Dockerfile includes the
dependency; native compiler/graphics package and library receipts are retained.

Frozen ARM candidate: `20261017T110911Z-build-egl-46549681ce96/candidate`,
`egl-probe.aarch64`, 102,032 bytes, SHA-256
`ef040ee280fc8c1c21fc48dbd31b4009c7fc8a20a738ee7c2f0f754e53eb0b99`.
Source archive (1,463 files) SHA-256
`82851af2292d875d5214ff38d784544a7b35b9bc391cd4e1e3717047c955df24`;
source manifest `98500c017ce0bb3824724a7862e5acee2efd258afa0edd95d3f792a8804dc1fa`.
Recursive ELF closure and both A53 target-loader version/usage cases passed
`20261017T111052Z-egl-abi-ae0fa56eab1d`. No ARM GPU/window initialized.
`deploy` accepts this distinct candidate kind for SD2 staging only; no upload
occurred. Harness: 97 passed `20261017T111144Z-harness-5d2f5f2aebe3`;
eight repo guards passed `20261017T111401Z-repo-guards-bb14976fc886`.
Diff/Bash syntax checks passed. Earlier socket/software display failures remain
frozen; no error gates were weakened to accept them.

Latest read-only device retry `20261017T111307Z-device-platform-b327f5a223f0`
still refuses SSH; no device files created. Next: scoped foreground/platform
adapter using the pinned muOS module, then actual EGL/word/surface/Bevy/game
device gates. The EGL probe implementation is ready; its target bridge execution
and stock kernel/GPU behavior remain unverified. M2–M6/full goal stay incomplete.

Prior continuation (2026-10-17, 10:48 UTC): production `handheld/squashfs.py`
now mounts the exact runtime read-only without unpacking symlinks onto SD2 vfat.
It verifies a unique run-owned image copy's bytes/inode, uses the Linux 4.9
SET_FD/SET_STATUS64 ABI, and starts a controller-side ownership watcher before
attachment. The watcher holds the exact descriptors outside the disposable PID
namespace, watches a close-on-exec pipe, clears only that backing inode and
records cleanup. It covers controller death between attachment and AUTOCLEAR;
workers use closed descriptors and parent-death signals. Never lease the shared
installed archive directly or create a lease from PID-1.

New VM module inputs `20261017T103552Z-vm-prepare-a745e375b60a` add matching loop
and SquashFS modules. Final `bridge-vm --runtime-image` pass:
`20261017T104336Z-bridge-vm-f42a0cbb6431`, with the private upstream seatd below.
Actual evidence: EROFS write rejection, read-only flags, ARM Xlib/Weston/seatd
clean lifecycle, pre-AUTOCLEAR SIGKILL (flags 1), post-AUTOCLEAR SIGKILL (flags 5),
body exception and controller SIGKILL while a child holds the image mounted.
Watchers/worker/init are reaped, caller loop/mount state returns unchanged,
and another mounted runtime retains its binary hash. All logs and guest
unmount/poweroff passed. Smaller passes `20261017T103815Z-bridge-vm-73fab7bdbe96`
and `20261017T104135Z-bridge-vm-ed66dda7ca76` remain preserved. This exercises
the generic 6.1 ARM kernel, not stock 4.9 or Mali. No host loop devices are
exposed to the VM; no device files were created.

Final checks: 92 harness cases passed `20261017T104611Z-harness-b338b897791e`;
actual prerequisite plus six namespace/lifecycle cases passed
`20261017T104658Z-bridge-scope-785ed857101f`; eight repository guards passed
`20261017T104741Z-repo-guards-d2268ded7c41`. Device inspection now records
filesystem/loop availability and bounded read-only foreground metadata. Retry
`20261017T104554Z-device-platform-8863251d46d3` still refuses SSH port 22.
Pinned `mod_muOS.txt` writes foreground state under `/run/muos/system` and legacy
`/opt/muos/config`; broader `control.txt` also clears the framebuffer, writes
fixed `/tmp` files and renames shared helpers when sourced. Do not source it
unadapted during inspection or silently modify installed helpers. Next: scoped
foreground/platform integration and native EGL swap probe, then physical
word/surface/Bevy/game gates when SSH returns. M2–M6 and the full goal remain
incomplete. Keep the SD2 policy and the four retained hardware runs intact.

Prior continuation (2026-10-17, 10:30 UTC): production namespace/Weston helpers
are in `crates/rc-engine/handheld/`, with a separate rootless namespace lab and
`bridge-scope`, `bridge-abi`, `bridge-start`, `vm-prepare`, `bridge-vm`,
`build-seatd` xtask lanes. Actual device-prerequisite wrapper plus all six
namespace/lifecycle cases passed under
`20261017T102843Z-bridge-scope-6257ce07c031`: private mount/PID/network/IPC,
owned PID-1/death handshake, private `/run`/X11/Wayland/shm, untouched unrelated
process/socket/caller mounts, normal/nonzero/exec-failure/TERM/parent-KILL/deadline
cleanup and detached-child reaping. Synthetic harness: 86 passed under
`20261017T102904Z-harness-e36e9a640846`. Rootless lab reuse validation passed;
it requires network none, rootfs/source read-only, no privileged mode/devices,
private PIDs and only the explicit extra SYS_ADMIN capability. User containers
remain untouched. Exact ARM runtime CLI startup passed
`20261017T094231Z-bridge-abi-9c9932a04270`: Weston 13.0.90 (despite directory
libweston-14), Xwayland 21.1.0. Docker recipe fixes missing all-architecture
X11 protocol headers; preserved image f2aedb... is not rebuilt and probe builds
use a recorded per-run header overlay. Original SDK/runtime pins stay intact.

Generic full-system ARM inputs are
`20261017T102114Z-vm-prepare-3b56e186104b`: pinned Debian 6.1.0-50/6.1.176-1
kernel/initrd/module package, verified muOS base disk, per-run qcow2 overlay,
four Cortex-A53s/1 GiB, no network/GPU/host devices, run-only 9p share. The
bundled seatd double-removes the same client link in `client_destroy` then
`seat_remove_client`; it asserts even in the full guest
(`20261017T102132Z-bridge-vm-f035290d67c8`), independently of PRoot.
`build-seatd` now builds unmodified MIT upstream 0.8.0, commit
`3e9ef69f14f630a719dd464f3c90a7932f1c8296`; all three upstream A53 tests and
ABI/version passed. Candidate:
`20261017T102530Z-build-seatd-01b12aa74dd9/candidate`, 179,600 bytes, SHA-256
`0ace87d953fd6737c74c0bc938844cd6a9e03946682d9e3e8ab4f97ea2764361`.
It replaces only that run's daemon, with the original archive/library intact.

Full guest bridge **passed** with that candidate under
`20261017T102710Z-bridge-vm-0300d9eac53f`: actual CPU/memory receipts, Xlib
map/resize/sync/disconnect, Weston and seatd exits zero/nonforced, empty IPC,
clean guest unmount/poweroff. Complete logs reviewed; only the exact noop
Xwayland software-glamor fallback and exact disconnect messages after the
stop marker are allowed. Other errors/assertions fail. Earlier failed boots,
version assertion and strict log rejection remain frozen. This is headless
protocol/lifecycle on a generic kernel, not Mali/presentation/controls/audio
or M4 package acceptance. No device writes; latest read-only device attempt
`20261017T102310Z-device-platform-c20afa6fb53c` still refuses port 22.
SD2 remains required. Device-platform now checks the actual production
namespace/fork/private-proc prerequisite and existing `/dev/shm`, creating no
device files. Reproduction/source hashes are in the lab README.

Next: scoped read-only squashfs/loop mount with automatic owned-loop cleanup
(expanded symlink-containing bundles cannot simply live on SD2 vfat), device
foreground/platform integration, native EGL swap probe, then actual word/surface/
Bevy/game GPU gates when SSH returns. Preserve the four early SD2 GLES run
directories catalogued in the workflow. M2–M6 remain incomplete; the full goal
remains active. All batch VM/Cargo/namespace handles are terminal.

Final verification: 86 synthetic harness cases passed again under
`20261017T103108Z-harness-7e8df110806c`. All eight repository guards passed under
`20261017T103054Z-repo-guards-8a2c9de23f36`; their first run caught two scratch-path
literals in new synthetic fixtures, now expressed as temporary path segments
without changing the guard. `git diff --check` and bridge-lab Bash syntax passed.
Both owned ARM containers have only their original `sleep infinity` process;
no VM, compositor, daemon or detached test process remains. No commits made.

Latest continuation (2026-10-17, 09:26 UTC): HH-03/M2 remains active. Added the
dev-only `tools/handheld/surface` workspace member and `surface-native
[--software]`, `build-surface`, `surface-abi --candidate DIR` lanes. It pins the
game's winit 0.30.13/wgpu 29.0.4 with root HAL/Naga patches, uses the same
owned-display instance setup, checks actual ES 3.2, requests zero storage and
requires supported sRGB/FIFO. It presents 16 frames at each actual window size
640×480 → 320×240 → 640×480; each resize stage changes a padded/nonzero-offset
integer upload and checks every one of 4,096 offscreen RGBA pixels. The host
independently checks saved raw bytes and exports PNGs. A 30-second probe deadline,
60-second native supervisor and exact result/log/teardown gates prevent empty
or incomplete success. This is one windowed probe with three resize stages;
it does not prove physical scanout or all three planned graphics probes.

Native GPU pass: `20261017T091535Z-surface-native-1a02eea14869`. Actual software
llvmpipe pass: `20261017T091230Z-surface-native-b4d3273bba15`; clean logs and
visually reviewed checker readbacks. Initial no-dump native pass is preserved
under `20261017T091015Z-surface-native-b95b73664d7c`. Surface tool all-target
Clippy passed with warnings denied; `cargo check-all` passed. New workspace lock
entries add the tool and an existing optional wasm dependency edge; no dependency
version changed. Product crates never depend on the probe.

Frozen ARM surface candidate:
`work/handheld/20261017T091340Z-build-surface-162d0209f0dc/candidate`,
`surface-probe.aarch64`, 11,252,008 bytes, SHA-256
`0befd6b296a93db0ab7a115fb7f2340f1f96afd3a1068826c2ff1341b25b2a8a`.
Source archive (1,439 files) SHA-256
`9a333b387afbe9c80c6dad287c318a8e8a4243f4b0fb1b44421cac330bdad701`;
source manifest `d67079771d696b44201031655813e08a2c8e120c87ea17ac571ddcc9da039b95`.
Symbols/licenses/image/toolchain receipts and recursive ELF audits are retained.
Version and usage passed on the pinned A53 runtime under
`20261017T091501Z-surface-abi-48ad4a9ef2f8`; no ARM window/GPU initialized.
`deploy` now accepts its distinct kind for SD2 staging only; only the kind's
exact root binary is executable, including when an asset shares its basename.
Relabelled/missing executables fail. All 76 harness cases passed under
`20261017T092418Z-harness-5214b0a961a5`, including append-only readback PNGs;
the preceding staging-contract pass is `20261017T091645Z-harness-57af967d3299`.

Required workspace units passed 1,037 with four ignored cases under
`20261017T091940Z-repo-units-c2173c336fb3/tests.log`. Its repository guard failed
on two pre-existing HEAD scratch-path references in gameplay's debug comment
and the controls help string. Those now name the generic PCSX2 respawn probe;
no game behavior changed. The new surface tool was added to the product/tool
dependency guard. All eight guards then passed under
`20261017T092341Z-repo-guards-5a1b47fedc3d`. Keep the initial failure evidence.
Final workspace Clippy passed with only the established save chunks/view-query/
trace warnings; the surface crate alone passed with warnings denied.
Final check-all passed after the text cleanup. All owned build/test/GPU handles
in this continuation are terminal. Preserve unrelated dev compositor 29681 and
the user's play container; old PID-1-adopted zombie entries are not live jobs.
Latest SSH retry
`20261017T090449Z-device-platform-4ba26dd016a7` still refused port 22 before
writes. No device files were created. The earlier wake/SSH/IP question is pending.
Next: verify device prerequisites and offscreen word probe when SSH returns;
implement the scoped Westonpack adapter and native EGL swap probe, then run
the ARM surface probe and full Bevy/game presentation. VM/package foundations
can proceed independently if hardware stays offline. M2–M6 remain incomplete.

Prior renderer batch (2026-10-17, 09:04 UTC): HH-03/M2 remains active. The native
foliage pixel mismatch below is now explained and resolved for full Novalis:
Bevy's GPU resource-ID order changed depth-writing, blended alpha-mask batches
between storage and uniform mesh preparation. `mask_order.rs` now sorts whole
bins by their minimum scene entity after Bevy's sort, preserving instancing,
geometry and each draw's blend/depth state. Default is on for both renderers;
`RC_STABLE_MASK=0` / native `--no-stable-mask` restores the former order for
diagnosis. `RC_MASK_TRACE=1` / `--trace-mask` records frame-180 bins. This is not
full PS2 packet ordering across interleaved bins, nor a guarantee for the
opt-in GPU indirect instance path. There is no Bevy dependency patch.

Exact native Novalis comparison passed under
`work/handheld/20261017T085600Z-render-compare-590b2ae8f212` (zero changed RGBA
pixels). Its pair is `20261017T085038Z-storage-render-3d9c12944d0f` and
`20261017T085422Z-vertex-data-render-ff23e63de655`: genuine ES 3.2, normal full
geometry/sway/GS alpha, texture feature requests zero storage, both logs clean,
reviewed 640×480 image. Final default-order Gemlik pair also passed with zero
changed pixels under `20261017T090047Z-render-compare-78d4870d5215`: ordinary
`20261017T085721Z-storage-render-8dc721fa0151` and zero-storage feature
`20261017T085908Z-vertex-data-render-6999d503777d`, clean logs and visual review.
Both owned capture jobs are terminal. Updated harness passed 69 cases under
`20261017T090048Z-harness-a28b42c807ee`, including canonical-order CLI defaults
and explicit opt-out/other-lane rejection. `cargo check-all` and default/feature
all-target Clippy passed; only established save chunks/view-query/trace warnings.
Updated optional ARM release passed under `20261017T090203Z-build-a188283932fa`:
`candidate/rerac.aarch64`, 201,408,632 bytes, SHA-256
`50cf87babbef1136d837a7dd8b3e8132a5c4e95dfedae8a906215516d2232a82`.
Full source archive (1,434 files) SHA-256
`ea1e1eeb85383daac3333076f8e4f3b18a4063cf53a064b309536b059b6c0d11`,
source manifest `92877c8e3be09108703624199522c5d864e23e25898495daca43c1aa1dcd8cf5`.
Matching assets/licenses/symbols and image/toolchain receipts are frozen.
All four A53 startup/ABI cases passed under `20261017T090349Z-abi-6b0274336fe2`.
It includes the default canonical-order fix; older candidates remain intact.
Build/ABI handles are terminal; no owned validation/Cargo jobs remain running.

Native captures can now replay a verified immutable binary/assets via
`--candidate ORIGINAL_RUN/candidate`, with original source/profile receipts;
comparison rejects changed shader assets or fabricated current-source receipts.
Factorial replay diagnosis retained its failures: no shrubs still differed
361 pixels, legacy alpha alone 4,966 pixels; legacy alpha plus keep-storage was
exact under `20261017T084345Z-render-compare-fdbf99e51409`. Those controls are not
acceptance settings. The canonical normal-state comparison above supersedes
them. All earlier failures remain intact.

The real wgpu/RenderAsset integer-word regression now reads a 128×64 integer
target (source still crosses the 2,048-wide texture row). Native pass:
`20261017T082215Z-vertex-data-gpu-8b04e08cdf55`. ARM probe build:
`20261017T082321Z-build-probe-0780678aa0ba`, immutable
`candidate/vertex-data-probe.aarch64`, 98,230,648 bytes, SHA-256
`f5821a03ca6a288c5205b3b488175c557aa0ec948af037e3b32f6e53c233deea`.
Exact A53 test discovery passed under `20261017T082849Z-probe-abi-c32914036761`;
this distinct candidate kind cannot be mistaken for the game. Run through
`test-handheld device-vertex-data --candidate DIR` when access returns: it
preflights SSH before ABI/archive/upload, verifies complete immutable SD2
release contents, isolates HOME/XDG/TMP in an owned SD2 run, runs only the exact
ignored GPU test with a deadline/process receipt, and requires actual Mali-G31
ES 3.2, one passing test, its exact-readback marker and clean logs. It does not
open a window. New replay/probe harness coverage passed 67 cases under
`20261017T083000Z-harness-9cf9e2a73188`; the later 69-case pass above includes
the final CLI changes.

SSH preflight still refuses port 22: probe attempt
`20261017T083019Z-device-vertex-data-facbc50eea66` and latest read-only platform
retry `20261017T085539Z-device-platform-26ed44b40225`. Neither uploaded or
created device files. The earlier user question about wake/SSH/IP is still
pending. Escalated Podman/SSH auto-review works; this is transport refusal.
The four catalogued early offscreen runs remain the only device-created lab
files. No game, bridge or new wgpu probe has run on the device. M2–M6 acceptance
is still incomplete. Next verify the exact wgpu probe and bridge prerequisites
when SSH returns, then implement/verify scoped bridge presentation. Package/VM,
memory/input/audio/save and sustained hardware acceptance remain required.

User storage instruction (2026-10-16), binding for future tasks: **use SD2
(`/mnt/sdcard`) as the main device drive for ReRAC reads and writes.** Verify it
is mounted before writing; never silently fall back to SD1/rootfs/`/tmp`.
Keep candidates and uniquely named runs under `/mnt/sdcard/rerac/lab/`, with
manifests and matching host evidence paths so they can be cleaned up later.
Keep game data and persistent user settings/cards outside disposable lab runs.
Read installed OS/PortMaster inputs in place. The
[storage and cleanup policy](handheld.md#device-storage-and-cleanup) defines the
layout and cleanup rules; preserve existing user content.

The [port plan and task queue](../plan/rg40xxh-muos.md) is the source of milestone
status. Read the [hardware-access workflow](handheld.md) for exact SSH, capture,
input, log and transfer procedures. `HH-00` access reconnaissance is complete;
`HH-01` / M0 target freezing passed its automated gate on 2026-10-17 UTC.
`HH-02` / M1 portable CPU scope is complete; HH-03/M2 is active. An ARM game
release build and A53 startup/error contracts passed; actual game execution remains pending.

Implementation began 2026-10-17 UTC: `tools/handheld/README.md` documents the new
inventory, fixture/baseline gates and image tools. A separate `rerac-handheld`
cross/lab image/container exists with independent Cargo volumes; no ARM game
binary has been run. Fresh inventory pinned 48 inputs and 14 ELF reports. The
local official image matches collected libraries/build files, with stale
`/etc/os-release` metadata adapted only in a separately preserved runtime copy.
The user confirmed it came from the official muOS 2601.0 release. The first native
baseline exposed an outdated registry assertion and a smoke-harness hang: gait
records missing from its `Services` caused class-563 animation speed infinity.
The smoke and registry fixtures are corrected: the new native baseline passed
1,146 tests, including every level and Gemlik 3,000 ticks, under
`work/handheld/20261017T053444Z-baseline-df38785f369c/`. An A53 target-libc/thread/
filesystem/child-exec probe passed, with explicit LSE rejection. All four portable
crates cross-built; their first ARM suite completed under
`work/handheld/20261017T054305Z-cpu-fac6536eae69/`. Its six cache integration cases
failed with PRoot 5.1, while the other nine binaries passed. The same cache ELF
passed all six cases with hash-pinned PRoot 5.5 under
`work/handheld/20261017T060521Z-cpu-bef9fc29d060/`. The strengthened filesystem
probe and directly recorded SIGILL also passed. A hash-pinned PRoot 5.5 image
(`localhost/rerac-handheld:bringup-2601.0-proot55`) and separate
`rerac-handheld-cpu-v2` run the corrected suite. Preserve the
original runtime/image; a derived copy matches collected device hashes with only
exact observed os-release metadata adapted. M0 evidence is under
`work/handheld/20261017T060620Z-target-373033e549c3/`; the 2,800-tick ARM/native
hero comparison matched exactly under
`work/handheld/20261017T060612Z-compare-c4fd70c5a669/`. The full PRoot 5.5 suite
passed under `work/handheld/20261017T060645Z-cpu-c3b50929c714/`: 989 passed across
ten binaries, six ignored cases, all 19 levels/600 ticks and Gemlik/3,000 ticks.
Its fresh hero comparison also passed under
`work/handheld/20261017T062425Z-compare-eff8cd02c169/`. Expanded harness: 52 passed
under `work/handheld/20261017T062255Z-harness-94ebfbc78fba/`; the expanded 54-case
harness passed under `work/handheld/20261017T063624Z-harness-4d8b74adca20/`,
including dispatch/failure-result and prototype-mode checks. A separate
`rerac-handheld-device` container uses image ID
`f2aedb2030ac03e82d9d5a8d870e361bf39e08db0fec18116df03cf6c7def82d`.
Use the port plan's implementation-evidence section for exact artifact locations.

First hardware EGL observation is in
`work/handheld/20261017T062328Z-device-gles-12f20f4a8f49/`: ARM EGL 1.4, actual
Mali-G31 ES 3.2 `v1.r20p0-01rel0.8ec337de4ddab3365a32cff58063a9da` context,
**zero reported vertex SSBOs**, fragment/compute 35, bindings 70, texture size
8192 and array layers 256. The advertised-limit gate correctly failed before
drawing. Its exact device run is
`/mnt/sdcard/rerac/lab/runs/20261017T062328Z-device-gles-12f20f4a8f49/`, with a
manifest/inventory/binary/logs retained for later exact cleanup; no presentation
or input occurred. Do not hide the zero limit. A separate
`test-handheld device-gles --diagnostic-readonly` run under
`work/handheld/20261017T063413Z-device-gles-503e30775c47/` confirmed vertex image
uniforms are also zero and the driver explicitly rejects eight read-only vertex
SSBOs at shader link. Upstream wgpu's false-zero workaround does not apply.

The integer-data-texture prototype **passed** on this driver under
`work/handheld/20261017T063849Z-device-gles-79030fcfdba0/`, using
`test-handheld device-gles --vertex-textures`: eight RGBA32UI vertex textures,
integer/float-bit decoding, exact RGBA8UI pixel `[36,64,128,255]`, GL error zero,
and clean teardown. This is an offscreen prototype, not wgpu/material/presentation
acceptance. The preceding normalized-target run
`20261017T063627Z-device-gles-9638faed6d3a` is retained as failed evidence: its
pixel was `[35,63,127,255]`, so the probe moved to an integer target instead of
loosening data checks. All four actual device runs have exact corresponding
directories under `/mnt/sdcard/rerac/lab/runs/`, with manifests and evidence;
keep them together until an explicit cleanup task.

The unchanged engine release cross-build **passed** under
`work/handheld/20261017T062433Z-build-0f27ed158fd7/` in 8m41s, including recursive
ELF/symbol closure. The immutable candidate is `candidate/rerac.aarch64`,
200,389,736 bytes, SHA-256
`acc3e8af71f28e8cfcdaaac9fed1a0782dc70193ffebfbacc9059a73626b1e26`.
Full dirty source is frozen in `source.tar.gz` alongside matching shaders,
separate symbols and toolchain/image receipts. Its A53 version/usage/missing-data/
wrong-format cases all passed under
`work/handheld/20261017T063500Z-abi-8d00eb6f5413/`; no renderer was initialized.

The optional `vertex-data-textures` renderer feature is now wired through all
nine storage-backed materials and their WGSL readers. `render_data::ShaderBuffer`
selects a distinct source asset/newtype with the existing CPU byte/update API;
its custom RenderAsset packs an original-length header plus RGBA32Uint payload.
This prevents duplicate ordinary GPU buffers while preserving static
RENDER_WORLD-only and dynamic MAIN_WORLD extraction policies. Do not restore
the earlier MAIN_WORLD-only workaround: it unnecessarily retained static data.
The plugin is registered and the feature requests zero storage buffers, using
Bevy's uniform-mesh path. The ordinary desktop storage path remains the default.
Native workspace/all-target check with
`rc-engine/dev,rc-engine/vertex-data-textures` passed without warnings. Three
packing/bounds/actual Naga-to-GLES-reader tests passed under
`work/handheld/20261017T065153Z-vertex-data-native-1aef627b1526/`; rerun after the
subsequent material integration. No GPU-only ShaderBuffer resize uses were
found in product code.

The first native actual-game ES 3.2/zero-storage run is preserved as failed under
`work/handheld/20261017T072131Z-vertex-data-render-c964bfd77d42/`: the metal reader
omitted lighting fields, leaving a pipeline invalid and capture pending. Only
that run's verified process group was stopped; its result records failure.
The reader now constructs the complete existing MobyInst layout. The replacement
timed out under `20261017T072655Z-vertex-data-render-0a46b4edd28c`. Added precise
pipeline diagnostics under `20261017T073206Z-vertex-data-render-34b36f62ee10`
showed every render pipeline ready; Bevy 0.19.1 queues an unusable null sparse
update shader even after its capability guard disables that path. Capture now
exempts only that exact empty-layout/default-shader compute placeholder when
storage limits are below three, with a focused negative unit test; all other
pending/failed pipelines still block capture. No capability is falsified.

Native actual-game ES 3.2/zero-storage capture **passed** under
`work/handheld/20261017T073525Z-vertex-data-render-154aa8248be1/`: all 97 active
pipelines ready, error-free full log audit, valid visually inspected 640×480
Novalis frame 180. The ordinary reference run
`20261017T073735Z-storage-render-2b1ce7d14121` exposed a missing conditional
import dependency and is retained as failed. Shared `vertex_data.wgsl` is now
retained by RenderCompatPlugin on both feature paths, because Bevy discovers
imports before shader definitions. Fresh reference
`20261017T074015Z-storage-render-936412f42916` and matching feature recapture
passed; their strict comparison results follow below. Actual ARM wgpu/material presentation remains pending.
Native ES success alone does not establish Mali acceptance.

Update: corrected ordinary capture passed under
`20261017T074015Z-storage-render-936412f42916`; corrected zero-storage capture
passed under `20261017T074210Z-vertex-data-render-b4d13bc14410`, with the same
visually inspected scene and pixel hash as the earlier zero-storage run.
`20261017T074431Z-render-compare-5640af53d674` verifies matching product sources,
fixtures/settings and intact candidate/log/image receipts, but **fails exact
pixels**: 1,369 changed of 307,200, maximum channel difference 39, localized near
foliage. Do not silently allow this. A controlled no-wind pair
(`20261017T074633Z-storage-render-2a16c4e937f4`,
`20261017T074717Z-vertex-data-render-475fa14e69d1`) still differs: 1,340 pixels,
maximum 44, under `20261017T074756Z-render-compare-1c344a6804bd`; sway alone does
not explain it. Native packing/actual Naga writer and the exact capture-predicate
test passed (3 + 1) under `20261017T074442Z-vertex-data-native-2df47322fb7d`.

The native renderer lane now clears inherited RC/WGPU/Mesa switches and records
the controlled environment. `--keep-storage` / `RC_VERTEX_DATA_KEEP_STORAGE=1`
is a diagnostic that retains only adapter-supported storage limits, to isolate
the texture readers from Bevy's zero-storage fallback; it is not handheld
acceptance and never raises capabilities. Its ordinary reference passed under
`20261017T074938Z-storage-render-41ce36064d68`, with identical pixels to the
previous ordinary reference. Matching texture diagnosis passed under
`20261017T075138Z-vertex-data-render-c2bd9d367ec6`; its strict comparison still
fails under `20261017T075323Z-render-compare-21222829bc18` (1,225 pixels/max 39).
Thus the changed Bevy mesh path alone also does not explain the difference.

New direct GPU regression passed under
`20261017T075946Z-vertex-data-gpu-3cce4d1b5562`: actual native ES 3.2, zero storage,
the real GpuVertexData preparation path, 8,192 exact returned words spanning a
texture row, float/matrix and packed-light subnormal/signed-zero bits, bounds/
original-length checks, then another exact update reusing the same GPU texture.
The preceding `20261017T075845Z-vertex-data-gpu-1734e1d0ef58` is retained as a
compile failure; Bevy's SystemState::get_mut returns Result and now unwraps
explicitly. This test rules out those raw upload/reader failures on Mesa; it
does not prove every material's record offsets or rasterization, or Mali behavior.

`cargo xtask test-quick rc-engine` fell back to all workspace library/binary units:
1,037 passed, four explicitly ignored, with fixtures and isolation; preserved
under `20261017T075432Z-native-units-780b7b7a9970`. `cargo check-all` and both
default/feature Clippy completed. Existing save chunks/view-query/trace warnings
remain; the new items-after-test-module warning was fixed by moving the focused
capture test to the end. Recheck feature lint after the subsequent GPU test.
Star-bearing Gemlik/level 13 zero-storage capture passed under
`20261017T080101Z-vertex-data-render-7face67d93e1`: 128 star records, 91 active
pipelines ready, clean full log audit and visually inspected 640×480 frame 180.
Final feature Clippy passed after the GPU test and module-order fix, with only
the existing save chunks/view-query/trace warnings. Exact scene parity remains
an open failure, not an allowed tolerance. Probe child HOME and XDG cache/config/data
now live within that run's SD2 scratch directories to retain library caches with
the cleanup manifest. This environment addition has not run on hardware yet.

The optional ARM release build passed in 1m18s under
`20261017T080343Z-build-ce8f5469e51a`, including recursive ELF/provider/symbol
closure and verified feature selection. Immutable `candidate/rerac.aarch64` is
200,645,880 bytes, SHA-256
`713ebe601f886684cd20539d0b236c21aeca2aea4cfccf5db8ba04cac94ebee0`.
Source archive SHA-256:
`59c37b40fa90957f70d18ede5aff634399d054bd6da9c6d8dacd5fb67cafc814` (1,429 files).
Matching shaders/licenses, image/toolchain receipts and separate symbols are
preserved. All four A53 target-runtime startup/ABI cases passed under
`20261017T080617Z-abi-d8a85a2c23a0`; no ARM rendering occurred. The original
default ARM candidate remains intact. Latest harness: 59 passed under
`20261017T080734Z-harness-8e1753a4b9d2`.

The final read-only SSH retry under
`20261017T080742Z-device-platform-c9c93cd3616f` also received connection refused
on port 22; it created no device files. A text question asking the user to check
device wake/SSH/IP is pending. This is a transport condition, not an approval
rejection: elevated Podman/SSH execution has been authorized by auto-review.
No owned validation/Cargo jobs remain running after this batch. Keep the old
unrelated dev compositor and the user's play container untouched. Next: resolve
the localized native material/raster differences, then verify namespace/bridge
prerequisites and the exact wgpu integer-word probe on Mali before presentation.
Actual winit/Bevy/Mali presentation, memory/input/audio/save, package/VM and broad
acceptance remain required for M2–M6; the overall goal is still active.

The harness passed 59 cases under `20261017T074004Z-harness-3f5aa9cba6dc`, including
new streamed-upload traversal/link/duplicate/size/hash and damaged-release cases.
`build-handheld --vertex-data-textures` selects and verifies the optional graph;
`test-handheld deploy --candidate DIR` freezes/streams up to one GiB into an
owned SD2 upload run, then publishes a content-addressed immutable release only
after every file and the compressed stream match. Matching releases are verified
and reused; no overwrite or execution occurs. This upload lane has synthetic
coverage but **no hardware execution yet**. SSH was refused on 2026-10-17 at
07:29 and 07:40 UTC (`device-platform` runs `4e03d9d4b4dd` and `2f811076dc4f`);
no device files or namespaces were changed. Continue local work and recheck
access before dependent hardware probes.
The verified Westonpack archive/scripts are
under `work/handheld/20261017T061421Z-fetch-runtime-adeec2ca0a1f/`; `westonwrap.sh`
reports 0.2.7.1 and uses global kills, fixed IPC paths and an always-zero final
status. Do not run it unchanged on the user's device; isolate/adapt ownership,
deadlines and status. SD2 is vfat, so IPC sockets need an explicitly scoped
appropriate filesystem while payloads/logs/user data stay on SD2.

On 2026-10-16, SSH to the user-supplied `192.0.2.11` worked with the public
muOS default login. The device reported **2601.0 Jacaranda**, build `bc38efa0`,
AArch64 Linux 4.9.170 and glibc 2.38; this differs from the earlier verbal
2601.1 identification. PortMaster reported `2026.06.23-0015`; Westonpack is
installed but untested. Frontend framebuffer capture at 640×480 and short D-pad
Down/Up injections were visually verified, restoring the original selection.
GLES game capture, game controls/audio and performance remain unverified. Keep
the observed firmware baseline distinct from prospective 2601.1 coverage;
no firmware update was performed or implied. Hardware is available for early
probes while the repeatable emulator lab is built.
