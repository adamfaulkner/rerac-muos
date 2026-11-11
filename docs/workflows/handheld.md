# Workflow: RG40XX H hardware access

Last verified: 2026-10-20. Follow [AGENTS.md](../../AGENTS.md) and the
[current handoff](codex-handoff.md). The [port plan](../plan/rg40xxh-muos.md)
owns milestone/task status; this document owns the working hardware procedures.

**Current priority, 2026-11-09:** Prepare an interactive, user-playable Ports
entry with the game's normal front end, audio and persistent SD2 saves; address
the reported dark display. Earlier notes instructing agents to defer packaging
and audio are historical. The latest performance scope and remaining playtest
work are in the [concise handoff](../plan/handheld-performance-handoff.md).

## What works now

**Current result, 2026-10-20:** strict45/90-second physical Veldin runs pass the
>30FPS feasibility protocol at30.790/30.467FPS,192p Reduced, AA/shadows/audio off,
stock clocks, with accepted actual game speed/presents, reviewed scenes/logs,
memory headroom, exact inventories, unforced cleanup and delayed stable native
menu. 60FPS remains the target; whole-stack memory and broad-port acceptance
remain open. See the [performance report](../plan/rg40xxh-performance-2026-10-20.md)
and current handoff for exact scope. SSH works on boot03d6df2e...; final060804
inventory/status passes after exact duplicate cleanup, SD2free135,561,216B.
The following dated bring-up/recovery snapshots are historical.

**Current priority, 05:53 UTC onward:** user explicitly requests on-device
memory/performance work and >30 FPS as the first feasibility milestone, with
60 FPS still the target. Acceptable graphical tradeoffs are authorized. Defer
remaining controls/audio bring-up and packaging; see the handoff/plan for the
new normal-clock benchmark, candidate provenance and live work. The former
paused status and controls-first ordering in historical entries are superseded.

**LCD presentation, 2026-10-18.**

**20:30 UTC reboot recovery verified after user reconnected.** SSH192.0.2.11
works. New boot `b201f2b4-5d55-44c6-b6dd-86fd2f981475`, native frontend2967/S
stable across three samples, screensaver0, realSD2 rw, no owned process/loop.
Host190433/reconnect-202945 receipts retain the checks. Manual recovery does not
repair190433's failed automatic native-menu acceptance. Performance work resumes.

**Delayed native-menu failure, 19:10 UTC.** Physical performance run190433
records a new native UI24440/R, then the exact final inventory finds it absent.
A fresh20-second check confirms no UI, owned game or loop. Guarded appmenu+
safe_quit acknowledgement starts29686/D→R, but it exits before a3-second dwell.
Kernel logs show contiguous1.17MiB display-allocation failures at both starts;
idle RAM is plentiful (MemAvailable844228KiB, CmaFree62396KiB), so do not describe
this as ordinary RAM exhaustion or claim a leak source. Both recovery receipts,
all50SD2 files and exact release/stage metadata are fetched/SHAverified. Normal
reboot requested19:26:48 after idle guards; MTP returns but SSH is refused at the
previousIP. New boot ID/stable-menu recovery not verified yet. See handoff and
190433 for current state. Initial readiness alone does not establish sustained
menu return, and manual reboot recovery does not repair the failed acceptance.

**Live gameplay and physical controls observed, 17:38 UTC.** During named CPU
diagnostic `20261018T171657Z-device-game-8f12e4f1ba63`, the user saw gameplay and
confirmed using the handheld's controls. The reviewed actual game capture shows
Ratchet moved, firing and a readable help popup. This establishes human physical
interaction with the live game; it does not verify every button/axis, audio or
a full playthrough. Treat this run as interactive, separate from the fixed-camera
performance baseline. It ended normally and returned to muOS; the handoff records
its exact SD2 inventory and the failed/recovered oversized diagnostic-log fetch.

**Latest user instruction completed, 05:03 UTC: viewer closed.**
User confirmed the persistent 045950 Veldin still image “looks good”, then asked
to take it down. Exact PID/start guarded close returned app/fbv 0, forced false,
and restored native muOS menu 31092 under framework 2133. No owned processes or
loops remain; screensaver 0 and real SD2 rw unchanged. Final exact inventory:
13 files/350,014 B, all metadata retrieved/hash-verified, ledger 76 runs/22
releases/one dataset. Nothing deleted; details in the handoff and 045950 receipts.
The still frame's direct scanned framebuffer exactly matched the rendered game
capture; human observation confirms its LCD visibility. The broader goal stays
paused. Prior 043904 timed demo is also fully cleaned up/inventoried (04:47:19).

**Latest requested demo, 04:45 UTC:** 043904 holds the actual Veldin game scene
from 04:44:53 to 04:46:53, then automatically resumes and returns to muOS.
Direct fbgrab at 04:44:58 is visually reviewed: Ratchet/wrench, robot and world
are in the actual scanned 640×480 framebuffer. The previous 041732 demo already
completed all lifecycle/cleanup and exact SD2 inventory checks. New 043904 has
bounded final collection running; its final receipts and handles are in the
handoff. User specifically requested this repeat after pausing the broader
implementation goal; that goal remains paused. Human LCD observation remains
separate from the captured framebuffer proof.

**Update 04:24 UTC: fixed output is now captured from the actual framebuffer.**
Veldin 041732's direct stock fbgrab at 04:23:26 shows Ratchet/wrench, robot and
world at 640×480; visually reviewed, SHA 160e16b9... . The active display layer
scans that buffer. User notified during its 90-second hold; human LCD reply
pending. Guardian resumes at 04:24:51, then the existing run must finish its
capture/lifecycle and inventories. See the handoff; do not launch another demo.

Earlier diagnosis: Veldin
035338 renders the complete drawable and exits/cleans up normally, but a capture
during its viewing hold still shows the stale native menu and only its original
framebuffer layer. The strengthened physical EGL probe 040610 confirms that the
render worker lacks SDL's thread-local current window, causing SDL to reject
the swap while Crusty returns EGL_TRUE. Previous probes swapped only on their
initialization thread. Source now synchronizes the known physical context via
native SDL binding; runtime 040852 builds and harness 040849 passes. All 18
ARM/FAT integration cases 040909 and independent verification 041644 pass.
Corrected physical EGL 041652 passes the real worker swap, 16 original swaps,
exact pixels and unforced cleanup. Native 040911 also passes. Full Veldin
viewing **041732 is active**, with a bounded 90-second hold after real rendering;
human LCD observation remains pending. Full details,
live handle, cleanup inventory and remaining upload inventory are in the handoff.

The user enabled SSH and supplied `192.0.2.11`. A session successfully logged
in, inspected system information, streamed the current framebuffer to an image,
and injected a short D-pad movement. The first image showed Network Details with
Hostname selected; Down selected MAC Address; Up restored Hostname. Each event
was released, and no setting was selected or changed. Images were inspected in
the conversation, not saved as a frozen artifact under `work/`.

This verifies remote observation and reversible input in the muOS frontend.
ReRAC has been cross-built and passed target-runtime startup/ABI checks in the
CPU lab. The physical Mali-G31 offscreen integer-texture prototype and production
RenderAsset word/update probe pass. Native EGL and winit/wgpu window probes now
pass through the scoped desktop-shell runtime, including native API teardown,
exact readbacks and unforced compositor/foreground/loop cleanup. The earlier full-game
Novalis attempts timed out or exposed a no-op
Crusty context bind on a render worker. The scoped native-dispatch repair and
cross-thread texture probe pass the native control and physical Mali checks.
The user's clock overlay exposed an incomplete native application handoff in
the earlier SSH route. Non-graphics handoff 224824 and physical threaded EGL
225549 now pass through the pinned native launcher: UI exits, SD2 mux_launch.sh
runs as the real launcher's child, then a new menu returns. All 307,200 EGL
pixels, two thread handoffs, 16 swaps and unforced cleanup pass. This is renderer
and ownership evidence. Correctly
launched Veldin 225632 is killed at its 600-MiB ceiling before a usable frame.
Reclaim replay 231941 releases 71.16 MiB point RSS but reaches that ceiling again,
with sampled game/helper PSS 704.38 MiB and no frame. Unforced cleanup/native
menu return pass; 23:26 inspection finds the UI process absent while the old
menu image remains displayed.

**First full game capture, 2026-10-18:** shared animation keys let Veldin 000244
complete frame 180 on actual Mali-G31 ES 3.2 with all 91 active pipelines ready.
Its 640×480 PNG is visually reviewed (Ratchet/robot, world/sky/ship complete),
with clean client/controller exit 0 and unforced runtime/memory cleanup. The
overall host command remains failed because the menu-readiness recorder took
a second snapshot in transient D state after observing a healthy new menu.
The recorder now preserves the validated observation separately from its final
snapshot; 202 harness checks pass, including ready→D and never-ready D. Fresh
physical replay 001544 is terminal failed: kernel OOM after pipeline preparation,
client -9/worker 137, no frame, and automatic loop cleanup failure. The corrected
menu recorder passes actual ownership (ready R retained separately from later D).
Guarded manual CLR_FD did not release the exact owned read-only/autoclear loop0.
After retrieving evidence/inventories, a guarded normal reboot was requested at
00:40 UTC. Initial post-reboot SSH and resumed 01:29 inspection report no route;
after user reconnects Wi-Fi, **01:32 recovery inspection verifies a new boot,
normal muOS menu, saver 0, real SD2 rw and no owned loops/processes**. Pinned
inventory 013346 passes. This verifies manual recovery, not the failed run's
automatic cleanup. Exact retained SD2
inventory is 51 runs/15 releases/one dataset, retrieved in 001544; nothing deleted.
Prior run's independent
00:13:43 inspection verifies native menu 16113/S under framework 2084, foreground
muxfrontend, saver 0, no owned processes/mounts/loops and raw GPU count 824.
Sampled process PSS reaches 692.50 MiB, already above the 650-MiB target before
complete GPU accounting; this is a scene-rendering result, not budget/speed or
physical scanout acceptance. Analog
control, physical button mappings, virtual-controller enumeration and audio
remain unverified. Available hardware complements the hardware-free lab;
it does not replace that lab or complete device acceptance.

Latest audio prerequisite (03:51 UTC): **035048-device-audio-route PASS**.
With a private XDG runtime directory, stock ALSA default open returns -112
(`Host is down`). Adding only `PIPEWIRE_RUNTIME_DIR=/run` opens/closes it with
results 0/0 through the existing stock PipeWire socket. Loaded-library evidence
includes libasound, its PipeWire PCM plugin and libpipewire. No samples written;
game audio, runtime namespace access and speaker playback remain unverified.
The existing daemon PID/start, 44100-Hz/S32_LE/two-channel hardware parameters
and ALSA configuration hash are unchanged. Eight SD2 files/453,422 B have exact
inventories and retrieved/hash-verified metadata. Completed ledger is now
67 runs/19 releases/one dataset; **035338** is an additional active user viewing
run, with a bounded 90-second hold. See the handoff for its final state.

Previous user viewing run (03:46 UTC): **033716 scene/lifecycle PASS**, same
verified engine/runtime/dataset, frame 180/94 pipelines and exact image equals
031733. At the user's request, the exact owned game was held for 75 seconds
(03:43:05–03:44:20) after shaders became ready and several frames rendered, then
resumed by a bounded guardian. All exits 0 and unforced cleanup/menu return.
User was notified during the hold; **their physical LCD observation is still
pending**, so do not count panel output as verified. This deliberately paused
demo is not a normal performance/memory acceptance run. Exact inventory now
**66 runs/19 releases/one dataset**, all metadata retrieved/hash-verified;
independent 03:45:04 menu 4993, muxfrontend/saver 0/SD2 rw, no owned resources.
All jobs terminal. Current controls source edits and routing inventory remain
under validation, as recorded in the handoff.

Previous continuation (03:26 UTC): **031733 passes full uninstrumented Mali
Veldin/frame 180/94 pipelines and complete lifecycle**, all exits 0 and unforced
runtime/memory/loop/IPC/native-menu cleanup. New source-lifetime fix releases
5 cache-only lumps/18,408,832 B on device; actual pixels exactly equal 024323.
**No peak-memory improvement:** sampled process PSS 638.08 MiB versus 633.78,
cgroup peak 537.30 MiB versus 535.24, zero failures at unchanged 600-MiB ceiling.
Process + native-driver accounting estimate 749.24 MiB, not exact full-stack/peak;
global DMA/ION metadata now retained and requires ownership/deduplication.
Minimum sampled MemAvailable 234.85 MiB. Native ordinary storage scene passes,
but strict current texture/storage comparison 032006 retains known 1,442-pixel
two-mode failure. Source-lifetime native and ARM data/ABI checks pass; no broad
fidelity, memory-budget, controls/audio or normal-play acceptance claim.
**65 runs/19 releases/one dataset**, exact inventories and hash-verified metadata
retrieved; independent 03:24:09 menu 21979, muxfrontend/saver 0/SD2 rw, no owned
processes/loops. No live build/test/game/observer/debugger remains.

Historical memory continuation (03:00 UTC): **uninstrumented 024323 passes full
actual Mali Veldin/frame 180/91 active pipelines and complete lifecycle**,
all exits 0/unforced cleanup/menu return. Process-local fixed initial glibc
128-KiB mmap threshold is active before loading; arena count and kernel/worker
limits unchanged. Reviewed actual and native captures exactly match their
pre-policy controls; older two-mode fidelity issue remains separate. Cgroup
peak 535.24 MiB and zero memory/memsw failures at 600-MiB ceiling; sampled process
PSS 633.78 MiB, driver 110.62 MiB at that sample, not an exact total/whole-stack
650-MiB pass. Minimum sampled MemAvailable 239.16 MiB; audio/controls/performance
and complete GPU overlap/coverage remain open. All **62 runs/18 releases/one
dataset** inventoried, metadata retrieved/hash-verified. Independent 02:57:25
check: native menu 29488, foreground muxfrontend, saver 0, real SD2 rw, no owned
processes/loops. No live build/workload/observer/debugger. Device pool inspection
024839 reads only named size attributes at `/sys/devices/platform/gpu`: all 16
current small/large pool counts zero at one active-game snapshot; maximum-size
values retained raw, no unit/complete-accounting claim. No raw mem_view reads.

Historical memory continuation (02:41 UTC): **uninstrumented 021618 passes full
Mali Veldin/lifecycle**, all exits 0/unforced runtime/memory/loop/menu cleanup;
cgroup max 598.34 MiB with zero memory/memsw failures at the same 600-MiB ceiling.
Actual PNG visually reviewed; 1,509 pixels differ from prior Mali capture, with
the native 1,442-pixel two-mode issue still open. Process PSS sampled peak
681.70 MiB already exceeds 650 before complete GPU accounting. Exact **59-run /
17-release / one-dataset** snapshot and all metadata retrieved; independent
02:24:50 menu 9678/SD2/saver 0/no-owned-processes/loops check passes. New process-
local fixed initial 128-KiB glibc mapping policy passes native zero-pixel/log
checks (022901/022908), ARM build/ABI (023259/023602), and SD2 stage 023821;
USB transfer is active. No new target result for that policy yet. Arena count
and kernel/worker limits are unchanged. See handoff for current live handles.

Historical memory continuation (01:56 UTC): phase-completion reclaim passes native
exact-image/log checks and ARM build/ABI, but actual **013801** stalls before
that callback and reaches its 300-s deadline. Initial reclaim releases 63.54 MiB;
sampled owned PSS peaks 712.07 MiB, already above 650 before complete GPU accounting.
This is a deadline failure, not a demonstrated game OOM kill. All runtime/memory/
loop/IPC cleanup and native menu return complete unforced; 01:49 inspection finds
menu 15501, saver 0, real SD2 rw and no owned processes/loops. Exact inventories
and metadata are retrieved: **55 runs/16 releases/one dataset**, including the
separate three-file debug-tool directory. **015415 subsequently passes the full
actual game/lifecycle** after bounded GDB attach/detach, no manual stop. Reviewed
frame 180/91 pipelines exactly equals actual 000244; all cleanup/menu return is
unforced. First render reclaim observes 215-MiB point RSS reduction. This is
debugger-intervened functional evidence, not ordinary-run memory/timing or LCD
acceptance; sampled process peak remains 701.88 MiB. Latest exact inventory is
**56 runs/16 releases/one dataset**, 015415 metadata retrieved.
No unchanged acceptance replay or deadline increase is justified by 013801.

The owned debug tool is Debian ARM64 gdbserver 13.1-3 in
`/mnt/sdcard/rerac/lab/runs/20261018T014625Z-debug-server-70962e21bd44/`;
binary/license/manifest total 612,163 B, exact host inventory retained. Static
ELF closure and actual version query pass. `stdio-control-2` verifies actual
attach/register/backtrace/detach on a bounded owned sleep, TracerPid 0/state S
afterward and guardian cleanup. Failed first transport/source is retained.
Use SSH stdio with pinned host key, exact owned PID/start/argv/cgroup guards,
bounded attachment and detach/resume verification. Disable inferior function
calls and preserve debugger-altered runs as diagnostics, not memory/timing
acceptance. Host commands/helpers and matching frozen engine symbols are linked
from the handoff. No firmware/debug service or new listening LAN port installed.

SSH was restored and the pinned inventory passed again at 18:02 UTC on
2026-10-17 (`20261017T180206Z-inventory-b6fefe45da91`). Read-only platform checks
then found a concrete bridge incompatibility: the stock 4.9.170 kernel exposes
mount/network/cgroup namespaces, but no PID or IPC namespace; its config has
`CONFIG_NAMESPACES=y`, `CONFIG_NET_NS=y`, and `# CONFIG_PID_NS is not set`.
The original runtime's mandatory PID-1/four-namespace prerequisite therefore
failed before upload or graphics. The structured repeat
`20261017T180924Z-device-platform-bb2d85d5af19` retains the full diagnosis.
The shared runtime now has an owned guardian/subreaper route for mount/network
isolation. All 16 ARM/FAT lifecycle cases and independent receipt verification
pass (183607/184256), and the actual stock prerequisite passes (184309).
The first physical EGL attempt (184335) returned exact window pixels but failed
EGL teardown. Diagnostic repeat 185543 confirms ARM/Mali-G31 ES 3.2, 16 checked
swaps and exact pixels; `eglTerminate` and `eglReleaseThread` return false with
EGL_SUCCESS. Disassembly proves both are unconditional false-return stubs in
the pinned Crusty library. The user also observed the expected blue background
and green/yellow triangle on the physical screen; this is a human observation,
separate from the retained drawable readback. The winit/wgpu repeat 185933
completes 48 FIFO presents, two resizes and three exact readbacks on Mali, then
panics in khronos-egl's false-return/no-error handling during shutdown. Both
commands remain failed. An owned adapter now calls Crusty's real driver
dispatch for final resource cleanup. Runtime 190708 passes the complete
16-case ARM/FAT suite (191637) and independent verification (192341). Physical
kiosk EGL attempts 192350/192643 have clean clients but force-stop Weston;
the latter's read-only observer catches an ext4-backed page-fault wait with
SIGTERM pending. Kernel tail has no storage error lines; the cause of that
page wait is not established. GPU contexts/memory return to the menu baseline.
The managed desktop route **passes both window probes**: winit/wgpu 193004
(48 FIFO presents/two resizes/three exact readbacks) and native EGL 193248
(16 swaps/every expected drawable pixel). All clients, server/seatd and owned
runtime cleanup finish unforced. Device window commands now select and verify
this same desktop shell; keep the kiosk failures as evidence. Exact production
integer-word/update probe 193419 also passes on Mali (8,192 words twice, zero
requested storage buffers). Full game acceptance remains incomplete.
The stock-kernel memory prerequisite also passes (201353): an 8-MiB allocation
completes, a 96-MiB request is stopped by the exact 48-MiB combined ceiling, and
both owned groups/private mounts are removed. Parent limits are unchanged,
foreground remains muxfrontend, and read-only post-test inventory finds no
owned processes, loops or cgroup mounts. Initial activation leaves only the
unlimited memory-root registration in `/proc/self/cgroup`; preserve that fact
in reports. This is containment evidence, not the complete game memory budget.
Preserve the original PID guards around kill(-1).
The idle foreground is the legacy file only,
with value `muxfrontend`; SD2 is still `/dev/mmcblk1p1` mounted vfat/rw at
`/mnt/sdcard`. Platform inspection created no files; the subsequent EGL
deployment/execution paths are recorded below.

The user authorized this hardware-access work. Continue ordinary SSH inspection,
capture and reversible test interaction within the assigned task; preserve the
user's active games, installed settings, cards and firmware. Use separate paths
for automation, as required by the repository instructions. An upgrade to the
previously mentioned 2601.1 has not been requested or performed.

## Native muOS application lifecycle

Use `cargo xtask test-handheld device-app` for a non-graphics handoff check;
`device-egl`, `device-surface` and `device-game` now use the same native route.
The exact 2601.0 frontend loop and PortMaster wrapper are pinned alongside
`func.sh`, `muxfrontend` and `libmuxcom.so`; firmware drift fails before mutation.
Setting `foreground_process` alone leaves the firmware UI rendering, which the
user observed as clock minutes and screensaver over the earlier graphics probe.

At an idle verified menu, the lane exclusively queues its owned SD2 app directory
in `/tmp/app_go`, sets `/tmp/act_go` to `app`, creates the required
`/tmp/safe_quit` acknowledgement and requests normal exit of only the exact UI
PID/start identity. The existing `/opt/muos/script/mux/frontend.sh` parent
consumes the request and executes the SD2 `mux_launch.sh`. Its application entry
requires that exact native parent and no live firmware UI. The frozen graphics
controller then runs with isolated settings/card/cache and its existing owned
runtime/foreground/memory leases. On completion the original native loop must
start a new UI and restore menu foreground. No broad frontend/compositor kill,
paused UI workaround or replacement firmware launch loop is used.

The first non-graphics attempt 224549 lacked safe-quit acknowledgement and failed
before app execution. Its owned request was rolled back; a guarded
acknowledgement let the unchanged native loop restore the menu. Corrected 224824
passes the native parent/UI/menu contract. Physical threaded EGL 225549 passes
that contract plus complete drawable pixels/thread transfers/swaps/cleanup.
These are distinct from a game scene, physical scanout, controls or audio gates.

Normal files stay under the exact SD2 run; the three transient native IPC paths
are declared in `manifest.json`. Queue rollback touches only the same owned
inode/value while unconsumed and preserves foreign/native replacements. Keep
`native-app-entered.json`, `native-app-exit.json`, `native-handoff.json` and
controller/runtime cleanup receipts with the capture. An interrupted local SSH
session may leave its remote executor running; inspect the exact recorded
controller PID/start/argv and confirm its final cleanup rather than assuming
local transport exit stopped the device app.

## Process and GPU memory measurements

Read-only investigation `20261017T234618Z-mali-accounting-source-de139d173ec7`
identifies `/sys/kernel/debug/mali0/gpu_memory` as **page counts**, with 4,096-byte
pages on this device. The installed module matches the official-image runtime
byte for byte (SHA-256
`a022ddf7ac2933796fdf0fc099ed8bfd5def25b6caf228f80036a4421cc5f1f3`), and its
loaded `srcversion` matches `533BB7E5866E52F63B9ACCB`. Module disassembly plus
its own DWARF types identify the device/context `used_pages` fields; the
[vendor-published r20p0 implementation](https://android.googlesource.com/kernel/amlogic-tv-modules/mali-driver/+/61ed4e12022af4ab1ef448f49c41389eaf1818a5/bifrost/r20p0/kernel/drivers/gpu/arm/midgard/mali_kbase_gpu_memory_debugfs.c)
has the matching output format and unscaled page counters. Source copies,
hashes, disassembly, debug-type offsets and raw device observations are retained
in that host bundle. No device files/settings were changed for this inspection.

The driver also updates the process's `MM_FILEPAGES` RSS counter for GPU
allocations. `VmRSS` and the sum of `smaps` RSS can therefore differ. Three idle
menu samples have all 28 `/dev/mali0` mappings reporting zero `smaps` RSS despite
824 driver pages. **Neither a single process RSS nor summed process PSS proves
the whole-stack budget.** Record per-process PSS, driver counts, page size and
GPU mapping counters together. Audit mapped/imported pages, driver pools and
possible overlap before claiming a complete settled or peak budget.

Further read-only audit **20261018T030831Z-gpu-accounting-audit-c659495be800**
finds zero Mali-mapping PSS in all **4,578 mapping observations / 30 active
samples** of 024323. Its peak-process sample has 206 Mali mappings, all zero
PSS. Target allocation-helper disassembly checks native allocation type and
updates the same DWARF-identified device/context page counters. Published r20p0
source handles imported DMA/user buffers and aliases separately: imports do
not justify subtracting native pages from PSS. The process-plus-native-driver
estimate remains **744.40 MiB**, about 94.40 MiB above the provisional budget;
it is sequential accounting, not exact simultaneous physical peak. Native
accounting includes in-flight allocation requests before rollback on failure.
Pools, reclaimable allocations, external framebuffer/DMA residency and kernel
overhead still need complete coverage. Source/hash/disassembly and retained-game
summary are in the bundle. No device writes were made.

The same audit's idle native-menu metadata inspection finds readable
`/sys/kernel/debug/dma_buf/bufinfo` and ION `heaps/{cma,sys_user,secure}`.
DMA metadata totals 18,432,000 bytes across five exported objects at 03:10:05;
this is global idle metadata, not additional game residency or a summable
category without exporter/importer deduplication. The next read-only observer
template adds bounded DMA/ION and device-pool metadata plus sample timestamps.
Never read `mali0/mem_view` or buffer contents to collect allocation statistics.

For illustration only, old Veldin sample 231941 at 23:24:41 has 704.38 MiB
process PSS and 28,217 driver pages (110.22 MiB). Adding them without any overlap
discount gives 814.60 MiB. This is a sequential sample and an undiscounted
accounting figure, **not a verified exact total**, peak or acceptance result.
The earlier 54.38-MiB excess over the 650-MiB target was a process-only lower
bound. Do not report it as the complete remaining memory gap.

## Device storage and cleanup

On 2026-10-21, the original 3,674,438,545-byte fixture transfer archive in
owned SD2 stage `20261017T203451Z-device-data-stage-b191ebdeb4fc` was reclaimed
after successful publication of the shared dataset. The stage manifest itself
marked this exact run disposable after publication. Guarded cleanup
`20261021T025008Z-data-stage-cleanup-80ef5ba93eaf` checked the original
complete checksum receipt, exact stage manifest, preserved host archive,
published dataset, actual mounted SD2, idle native menu and absence of owned
processes/loops. Only `fixtures.tar.gz` was removed; four cleanup receipts were
retrieved and SHA256-verified. Available SD2 rose from 86,867,968 to
3,761,176,576 B. The host archive remains available for future local decoding;
the published device dataset, all stage metadata, releases and user files stay
intact. No fixture archive or dataset was rehashed for this cleanup.

Current exact-path inventories and cleanup receipts are listed in the
[handoff](codex-handoff.md#exact-cleanup-and-next-action). On October20, one
published/backed-up39,962,861B archive and four completed55,398,400B runtime
copies were reclaimed with same-boot/native-menu/idle/actualSD2 guards and
retrieved/hash-verified receipts. Only duplicate files were removed. The final
060804 inventory includes the remaining48strict90 run files/936,151B and both
immutable releases; SD2free135,561,216B. Preserve shared releases, dataset,
user files/saves, all logs/captures/metadata, host backups and incident evidence.
Use the reusable `device-inventory --reference FINISHED_GAME_RUN` lane described
in the [iteration workflow](handheld-iteration.md) for final/resumed collection.

Third exact runtime-copy cleanup on2026-10-19 at04:50 UTC,
`20261019T045004Z-runtime-copy-cleanup-0fd34e3c7ee2`, reclaimed2 duplicate images
from completed043032/044150 runs,110,796,800B. Exact original host backup,
image/manifest/controller/memory/loop hashes, independent delayed-menu receipts
and idle/native-menu/actualSD2 guards passed before deletion. Four receipts4919B
retrieved/hashverified; free348,160,000->458,850,304B. Cumulative23runtime copies/
1,274,163,200B removed across3cleanups. Logs/captures/metadata/shared releases/
data/saves/host backups remain; historical inventories list the removed images.

Sixth exact transport-archive cleanup on2026-10-19 at04:49 UTC,
`20261019T044848Z-archive-cleanup-39f13398ef70`, removed3 published/host-backed
archives040750/042939/044028,119,929,425B. Device/host archive/manifest/release
proofs and idle/native-menu/SD2 guards passed before deletion. Four receipts/
8785B retrieved/hashverified; free228,327,424->348,192,768B. Exact paths/journal
remain in that host run. Cumulative71 archives/3,295,787,696B removed across
six verified cleanups; stage metadata/shared releases/data/saves/host backups stay.

Second exact finished-runtime-copy cleanup on2026-10-19 at04:21 UTC,
`20261019T042058Z-runtime-copy-cleanup-db5dafc322b1`, reclaimed9 additional
host-backed runtime image copies,498,585,600B. All exact image/manifest/controller/
memory/loop hashes and independently delayed clean-exit receipts were verified;
actual SD2rwexec/idle sameboot guards passed before unlink. Four receipts18,324B
retrieved and hashverified; free210,206,720->708,771,840B. Exact paths and cleanup
journal live in that host run. Cumulative21 runtime images/1,163,366,400B removed;
all logs/captures/metadata/shared releases/data/saves and host image retained.
Inventories from040900/034435/031542 are historical after this intentional cleanup.

Fifth exact archive cleanup040405 reclaimed3 additional published/host-backed
transport archives030139/031427/034316,119,898,574B, free330,629,120->450,428,928B.
All four receipts/8785B retrieved/hashverified; exact removal paths/journal
are under `work/handheld/20261019T040405Z-archive-cleanup-77197342a86b`.
Across five archive cleanups68archives/3,175,858,271B intentionally removed;
shared releases, stage metadata, gamedata/userdata/saves and host backups remain.

On2026-10-19 at03:14 UTC, exact finished-runtime-copy cleanup
`20261019T031318Z-runtime-copy-cleanup-ec8f638e8223` reclaimed12 duplicate
runtime.squashfs images/664,780,800B, free146,341,888->811,139,072B.
Only completed runs with independent delayed-menu checks and unforced clean
controller/memory/loop receipts qualified; every metadata/image SHA and size
was checked again remotely before any deletion, alongside native-idle/no-owned
process/loop and realSD2 guards. Preserved host image is
`work/handheld/20261017T061421Z-fetch-runtime-adeec2ca0a1f/inputs/weston_pkg_0.2.squashfs`,
55,398,400B/SHA0bccaeebc11296bb1fe4278c9677cb82965c5a04bcd63745fa09d78228bc1a93.
All four device receipts/24,070B were retrieved/hashverified. Logs, images,
metadata, immutable releases, gamedata/userdata/saves remain. Exact removed
paths are in that cleanup's removed.jsonl; historical run inventories include
those intentionally removed copies. Helper access/reclaim-runtime-copies-20261019.py
reads verified runtime-copy cleanup journals before future plans.

Fourth archive cleanup025520 removed one additional39,942,025B backed transport
archive, with all four receipts retrieved/hashverified; cumulative65 archives/
3,055,959,697B. It retains all shared releases and stage metadata.

On2026-10-19 at02:18 UTC, exact cleanup
`20261019T021801Z-archive-cleanup-29301f5a29cd` reclaimed5 more duplicate published
transfer archives/199,698,446B, with preserved host copies, complete SHA/size/
manifest/release checks and an exact removal journal. Free space increased
387,284,992->586,874,880B. All four device receipts were retrieved/hashverified;
all stage metadata, releases, game data and user content remain. Across the
three verified cleanups64 archives/3,016,017,672B were intentionally removed.
Their inventories describe historical states; consult the removal journals
before reusing an old staged archive. The immutable published releases remain
available. The v2 helper reads every verified cleanup journal automatically.

The user disabled the device screensaver during bring-up (2026-10-17,
22:35 UTC), after confirming it was drawing over the graphics probe. Preserve
that user-selected setting. A captured muOS logo must not be dismissed as a
renderer mismatch or accepted by masking pixels; repeat with display interference
removed and retain the original failed image.

User instruction (2026-10-16, reaffirmed 2026-10-17): **use SD2 as the main drive
for device reads and writes, and keep all task-created files organized for later
cleanup.** SD2 was
observed at `/mnt/sdcard`; SD1 is `/mnt/mmc`. This instruction applies to future
tasks as well as the current bring-up.

Before creating anything, verify `/mnt/sdcard` is the actual `/dev/mmcblk1p1`
SD2 mount, is writable and executable, and has enough free space. An existing
mountpoint directory alone is insufficient. If SD2 is unavailable, stop device
writes rather than falling back to SD1, the root filesystem or `/tmp`. Reading
installed firmware, runtime libraries, device nodes and PortMaster files in
their existing locations is still necessary; do not move those system files to SD2.

Use this task-owned layout, creating only the directories needed:

```text
/mnt/sdcard/rerac/
  lab/
    releases/<candidate-id>/       # immutable binaries, assets, licenses, manifest
    runs/<UTC>-<task>-<id>/        # one run's manifest, logs, captures, scratch
    sessions/<session-name>/      # disposable exploratory verification metadata
  gamedata/                       # validated game data; read-only during tests
  userdata/                       # persistent user settings and memory cards
```

Each run/release needs a manifest identifying its purpose, UTC creation time,
source revision/candidate, created files and hashes, and cleanup scope. Record
its device path in the corresponding host `work/handheld/` evidence bundle.
Keep automated-test settings/cards/cache inside that run; never use `userdata/`
for tests. Reuse verified immutable candidates instead of scattering duplicate
binaries. Put temporary payloads, downloads and logs in the run's scratch/log
directories on SD2. Stream captures directly to host evidence when possible.
For disposable deployment delta members only, the receiver may use a unique,
bounded `/dev/shm` tmpfs directory when it is mounted, has capacity and memory
headroom, and swap is disabled. The manifest records its exact path; normal
success and handled failures clean it up. An interrupted receiver can leave
that path until it is explicitly removed or the device reboots. This is
volatile RAM, not SD1: releases, decoded output, logs and user data remain on
SD2. If the RAM checks fail, use the run's SD2 scratch directory.

Any launcher file required outside this tree must be placed on SD2 through the
verified PortMaster integration and listed explicitly in the manifest. Do not
overwrite existing files or reorganize the user's content. At task end, stop
only owned processes, retrieve evidence and record which directories remain,
their purpose, and which are safe to remove. Cleanup must target exact owned
paths from the manifest, reject symlink/path escapes, and preserve `gamedata/`,
`userdata/` and unrelated content. Never recursively delete the whole ReRAC root
as routine lab cleanup. The small GLES probe helper verifies mount identity,
runtime inputs, path safety and free space before writes, creates a unique run,
and retains its manifest, inventory, exact binary and logs. Probe children use
that run's scratch directories for HOME, temporary files and XDG cache/config/data,
so default library caches stay with the disposable evidence. A larger streaming
deployment helper now has synthetic integrity/path coverage and a first hardware
pass for both probe/runtime releases (184335). It stages uploads within an owned SD2 run and publishes
`lab/releases/sha256-<manifest-digest>/` only after complete verification; each
release has a deployment receipt. Existing exact-path cleanup receipts remain
authoritative. The [iteration workflow](handheld-iteration.md) describes verified
delta transport, cached exploratory inputs and reusable native/device commands.
Metadata-only reuse cannot establish acceptance. Unique per-run runtime image
ownership is retained; automatic image reclamation remains future work. This
policy governs manual transfers too.

On2026-10-18 at23:30 UTC, SD2 had252,182,528 bytes available and could no
longer stage another engine. Owned run
`20261018T233044Z-archive-cleanup-f78064e3cb5f` removed only32 exact
`payload.tar.gz` files from completed published deploy-stage runs, reclaiming
1,477,424,008 file bytes; free space became1,730,052,096 bytes. Before removal,
each device archive was SHA256/size-verified against its preserved host copy,
its stage manifest matched exactly, and its immutable release receipt existed.
The manifest, verified-before inventory, per-file removal journal and result
were retrieved and SHA256-verified under the matching host evidence directory.
Stage manifests/inventories and all shared releases, gamedata, userdata and
unrelated files remain. Future inventories must treat those exact archives as
intentionally removed, with recoverable copies at their recorded host paths.
The ignored host helper is
`work/handheld/access/reclaim-backed-stages-20261018.py`; this was bounded manual
cleanup under the policy above, not a general recursive cleanup command.

Second bounded cleanup `20261019T003052Z-archive-cleanup-1e92288bbde2`
removed another27 published, SHA256-matched host-backed transfer archives,
reclaiming1,338,895,218 file bytes. Available SD2 grew from309,428,224 to
1,648,558,080 bytes. The four manifest/inventory/journal/result files were
retrieved and SHA256-verified (69,149 bytes) into the matching host evidence.
Helper `work/handheld/access/reclaim-backed-stages-v2-20261019.py` verifies
previous retrieval receipts and skips previously removed archive paths. Across
both cleanups,59 exact duplicate archives /2,816,319,226 file bytes were removed;
all host copies, stage metadata, shared releases, game/user data and unrelated
files remain. These cleanup journals govern current archive availability;
older run inventories remain accurate snapshots of their recorded times.

Retained device evidence since 2026-10-17 UTC is limited to these owned directories
under `/mnt/sdcard/rerac/lab/runs/`, with corresponding host evidence:

| Directory | Purpose |
|---|---|
| `20261017T062328Z-device-gles-12f20f4a8f49` | Advertised capability gate; zero vertex SSBOs, failed as required |
| `20261017T063413Z-device-gles-503e30775c47` | Read-only SSBO diagnostic; actual driver link rejection |
| `20261017T063627Z-device-gles-9638faed6d3a` | Initial normalized pixel probe; exact-byte mismatch, retained failure |
| `20261017T063849Z-device-gles-79030fcfdba0` | Passing eight-integer-texture/readback prototype |
| `20261017T184335Z-device-egl-0454e3ca1938` | First window probe; exact returned pixels, failed EGL teardown; runtime image/logs/manifests retrieved |
| `20261017T184335Z-device-egl-probe-upload-0454e3ca1938` | Probe deployment metadata; retrieved in parent EGL bundle/probe-upload |
| `20261017T184335Z-device-egl-runtime-upload-0454e3ca1938` | Runtime deployment metadata; retrieved in parent EGL bundle/runtime-upload |
| `20261017T185543Z-device-egl-1094670a0f29` | Diagnostic EGL repeat; exact Mali pixels and cleanup-call failure logs; retrieved |
| `20261017T185543Z-device-egl-probe-upload-1094670a0f29` | Diagnostic probe deployment metadata; retrieved |
| `20261017T185804Z-device-surface-probe-upload-ab19cde522d9` | Failed/truncated surface upload; partial incoming binary and failure receipt retained, exact inventory retrieved; no release published |
| `20261017T185933Z-device-surface-1b9faadb3d47` | Surface repeat; 48 Mali presents/two resizes/three exact readbacks, shutdown panic; logs/images/receipts retrieved |
| `20261017T185933Z-device-surface-probe-upload-1b9faadb3d47` | Surface probe deployment metadata; retrieved |
| `20261017T192350Z-device-egl-a8611648fc42` | Cleanup adapter: exact pixels and clean native EGL, but forced kiosk compositor; retrieved |
| `20261017T192350Z-device-egl-runtime-upload-a8611648fc42` | Runtime 190708 deployment metadata; retrieved |
| `20261017T192643Z-device-egl-c08c904e8d9f` | Same kiosk failure reproduced; read-only compositor page-fault/signal trace and exact inventory retrieved |
| `20261017T193004Z-device-surface-1a71dfdb4390` | Passing managed-desktop Mali winit/wgpu surface and clean teardown; all logs/readbacks/receipts retrieved |
| `20261017T193004Z-device-surface-probe-upload-1a71dfdb4390` | Rebuilt global-EGL surface probe deployment metadata; retrieved |
| `20261017T193248Z-device-egl-8947fdd06d6f` | Passing managed-desktop native EGL triangle/readback and clean teardown; retrieved |
| `20261017T193419Z-device-vertex-data-42965bed2ea7` | Passing production RenderAsset integer-word/update test on Mali; logs/manifest/inventory retrieved |
| `20261017T193419Z-device-vertex-data-upload-42965bed2ea7` | Frozen integer-word probe deployment metadata; retrieved |
| `20261017T201353Z-device-memory-c799b5c49d63` | Passing stock-kernel allocation/contained-OOM prerequisite; all 19 files (961,577 bytes), manifests, hashes and logs inventoried/retrieved; private mounts/groups and owned processes gone |
| `20261017T202551Z-device-data-30f31de36b16` | Failed first stream, SSH 255/ReadError; complete read-only inventory now records 55 files / 5,651,935 bytes, hashes/manifest/result retained; separate partial payload, no published dataset dependency |
| `20261017T203451Z-device-data-stage-b191ebdeb4fc` | Verified USB MTP archive stage; all 3,674,438,545 archive bytes matched SHA-256 and the published dataset passed. The exact duplicate archive was removed in guarded cleanup `20261021T025008Z`; stage metadata and the original host archive remain for future decoding. |
| `20261017T213033Z-device-data-ecc284e49a7d` | Passing local decode/publication of complete shared dataset; upload run now only three metadata files / 1,130,889 bytes, all retrieved/hash-checked; incoming renamed to shared dataset |
| `20261017T213921Z-deploy-stage-42d640e260b1` | Game candidate USB archive stage, three files / 51,237,722 bytes; archive hash verified by passing local finalization 214146, metadata retrieved; exact stage disposable after review, preserve shared release |
| `20261017T214046Z-deploy-stage-e0d6ec484cc8` | Runtime USB archive stage, three files / 560,153 bytes; archive hash verified by passing finalization 214250, metadata retrieved; exact stage disposable after review, preserve shared release |
| `20261017T214146Z-deploy-32c0b0323e85` | Game immutable publication receipts, three files / 453,633 bytes; retrieved/hash-checked, shared release inventoried separately |
| `20261017T214250Z-deploy-5c87bcb4e6d8` | Runtime immutable publication receipts, three files / 449,168 bytes; retrieved/hash-checked, shared release inventoried separately |
| `20261017T214612Z-device-game-22c9d268732f` | First real Rust/Mali Novalis run; 120-s deadline before capture, no OOM (541.8-MiB cgroup peak), clean unforced runtime/foreground/loop/memory teardown; all 37 files / 55,911,097 bytes inventoried, logs and metadata retrieved |
| `20261017T215946Z-deploy-stage-64e3eec703b5` | Runtime 215535 archive stage; USB copy/local finalization pass; all three files / 560,235 bytes inventoried, metadata retrieved/hash-checked |
| `20261017T220145Z-deploy-0bf2f6e34773` | Passing runtime publication; exact 18-case ARM suite/raw verification pass; all three files / 449,168 bytes inventoried, metadata retrieved/hash-checked |
| `20261017T220806Z-device-game-d5808e5b6686` | Second full Mali Novalis run; texture creation panic on worker thread, no capture, no OOM, clean unforced teardown; all 35 files / 55,911,851 bytes inventoried and metadata retrieved; client-only HWM/PSS observation retained |
| `20261017T222630Z-deploy-stage-df88e40d0354` | Repaired-context runtime USB stage, 3 files / 560,454 bytes; inventoried, metadata hash-verified |
| `20261017T222657Z-deploy-a97a6caa9bfb` | Runtime 221724 publication, 3 files / 449,200 bytes; inventoried, metadata retrieved |
| `20261017T222723Z-device-egl-probe-upload-b6399d231def` | Threaded EGL publication, 3 files / 449,318 bytes; inventoried/retrieved in parent probe-upload bundle |
| `20261017T222723Z-device-egl-b6399d231def` | Shared texture/thread handoff passes, drawable mismatch; 33 files / 55,890,504 bytes; inventoried/metadata retrieved |
| `20261017T222929Z-device-egl-probe-upload-c90e0cb08d8c` | Diagnostic EGL publication, 3 files / 449,362 bytes; inventoried/retrieved in parent probe-upload bundle |
| `20261017T222929Z-device-egl-c90e0cb08d8c` | Drawable failure shows muOS logo/screensaver in preserved raw/PNG; 32 files / 57,119,323 bytes; inventoried/metadata retrieved |
| `20261017T223507Z-device-egl-a78b47d54f83` | Drawable passes after user disables saver; predates proper native ownership, 33 files / 57,119,717 bytes; inventoried/retrieved |
| `20261017T223602Z-device-game-3daf48b40373` | Novalis interrupted for native ownership correction; exact remote controller stopped with unforced cleanup, memory pressure; 37 files / 55,984,835 bytes; final logs/result/metadata retrieved and inventoried |
| `20261017T224549Z-device-app-b4039cf0fdc4` | First native handoff lacks safe-quit acknowledgement, fails before app; guarded recovery restores menu; 7 files / 453,246 bytes inventoried/retrieved, host recovery receipt retained |
| `20261017T224824Z-device-app-9f18165694ab` | Correct native non-graphics parent/UI/menu handoff passes; 11 files / 454,908 bytes inventoried/retrieved |
| `20261017T225549Z-device-egl-c13361520c73` | Native app handoff plus complete threaded EGL pixels/swaps/unforced cleanup/menu return passes; 44 files / 57,128,039 bytes inventoried/retrieved; PNG reviewed |
| `20261017T225632Z-device-game-1fe1123b2c3c` | Requested real Veldin sample hits 600-MiB ceiling before capture; native handoff/menu return and unforced cleanup pass; 46 files / 55,952,625 bytes inventoried/retrieved; no scene claimed |
| `20261017T231833Z-deploy-stage-3f2fdf7a4620` | Allocator-reclaim engine USB stage, 3 files / 51,237,947 bytes inventoried, metadata retrieved/hash-verified |
| `20261017T231913Z-deploy-5861c23d1004` | Immutable engine 231547 publication, 3 files / 453,662 bytes inventoried, metadata retrieved/hash-verified |
| `20261017T231941Z-device-game-844038494f23` | Veldin reclaim experiment: 71.16-MiB point RSS reduction, then cgroup OOM/no scene; native ownership and unforced cleanup/menu return pass, 46 files / 55,957,750 bytes inventoried, logs/metadata retrieved; RSS/PSS/kernel-wait evidence on host |
| `20261018T000041Z-deploy-stage-cf3c5b0999e6` | Shared-key engine 235744 SD2 stage/MTP PASS; 3 files / 51,252,586 bytes inventoried, metadata retrieved |
| `20261018T000147Z-deploy-23f2dca77c60` | Shared-key engine publication PASS as release 29105472…e0ebe3d; 3 files / 453,633 bytes inventoried, metadata retrieved |
| `20261018T000244Z-device-game-c566219d4f8c` | First actual full Mali Veldin frame-180 PNG, visually reviewed; clean client/controller/runtime, host overall FAIL for menu snapshot race; 47 files / 56,311,651 bytes inventoried and metadata retrieved; memory remains over target |
| `20261018T001544Z-device-game-823ebf553b8f` | Terminal kernel OOM/no frame; corrected menu ownership passes, automatic read-only loop cleanup fails; 46 files / 55,966,086 bytes inventoried and metadata retrieved. Guarded reboot/manual recovery verified at 01:32; preserve all failure/recovery receipts |
| `20261018T013651Z-deploy-stage-1457c0866cfb` | Phase-reclaim engine USB stage/MTP PASS; 3 files / 51,227,172 bytes inventoried and metadata retrieved |
| `20261018T013743Z-deploy-5d1abd22f9b7` | Engine 013454 publication PASS as release 87a2...; 3 files / 453,616 bytes inventoried and metadata retrieved |
| `20261018T013801Z-device-game-fbb80e19872d` | Terminal 300-s deadline/no frame, render reclaim never reached; all unforced cleanup/menu return pass; 46 files / 55,956,537 bytes inventoried and metadata retrieved, live thread-wait/memory evidence on host |
| `20261018T014625Z-debug-server-70962e21bd44` | Owned ABI-inspected debugger/license/manifest, version and corrected sleep attach/detach control pass; 3 files / 612,163 bytes inventoried, host raw package/source/receipts retained; retain exact directory as a unit |
| `20261018T015415Z-device-game-0d77a6b1abba` | Debugger-intervened full Mali Veldin/lifecycle PASS; exact image equals 000244, 215-MiB point RSS reclaim; no memory/timing acceptance. 47 files / 56,318,236 bytes inventoried, metadata retrieved; clean menu/SD2/no-owned-resource check passes |
| `20261018T021221Z-deploy-stage-0b888386308a` | Earlier-reclaim/AppExit engine stage/MTP PASS after MTP remount; 3 files / 51,237,811 bytes inventoried/metadata retrieved |
| `20261018T021522Z-deploy-4b16069cf651` | Engine 020937 publication PASS as d764... release; 3 files / 453,650 bytes inventoried/metadata retrieved |
| `20261018T021618Z-device-game-2188d8dab0e0` | Uninstrumented full Mali Veldin/lifecycle PASS, zero memory-limit failures; process sampled peak 681.70 MiB still above budget, 1,509-pixel prior-Mali difference. 47 files / 56,319,549 bytes inventoried/metadata retrieved; independent clean menu/SD2/resources check passes |
| `20261018T023821Z-deploy-stage-6325ee948d05` | Mapping-policy engine 023259 stage/MTP PASS; 3 files / 51,236,325 bytes inventoried and metadata retrieved |
| `20261018T024239Z-deploy-e16ba7b0a14e` | Mapping-policy engine publication PASS as 1ba9... release; 3 files / 453,650 bytes inventoried and metadata retrieved |
| `20261018T024323Z-device-game-d0e0c6dea55b` | Uninstrumented full Mali Veldin/lifecycle PASS, exact pixels equal pre-policy 021618; cgroup peak 535.24 MiB/zero failures, process sampled peak 633.78 MiB, complete budget open. 47 files / 56,319,634 bytes inventoried/metadata retrieved; independent clean menu/SD2/resources check passes |
| `20261018T031609Z-deploy-stage-8bccf81b8321` | Engine 031325 stage/MTP PASS; 3 files / 51,213,865 bytes inventoried/metadata retrieved |
| `20261018T031704Z-deploy-e948cad41eb0` | Engine 031325 publication PASS as 6b42... release; 3 files / 453,650 bytes inventoried/metadata retrieved |
| `20261018T031733Z-device-game-222345127697` | Full uninstrumented Mali scene/lifecycle PASS, exact pixels equal 024323; 18,408,832 B cache-only payload released, peak memory did not improve (PSS 638.08 MiB/cgroup 537.30 MiB), full budget open. 47 files / 56,319,776 bytes inventoried/metadata retrieved; independent clean menu/SD2/resources check passes |
| `20261018T033716Z-device-game-3ab4da293d03` | User-requested physical viewing run; full actual scene/lifecycle PASS, exact prior pixels, deliberate 75-second owned-process hold/resume, all unforced cleanup; user LCD observation pending, no performance/memory acceptance. 47 files / 56,320,115 bytes inventoried/metadata retrieved; independent clean menu/SD2/resources check passes |

Shared immutable releases under `/mnt/sdcard/rerac/lab/releases/`:

| Directory | Purpose / cleanup |
|---|---|
| `sha256-52ebfacef5f61b502c584066b9d228694c75863a3cc8646c1e3431d392a517d3` | EGL probe 110911 plus licenses; preserve while referenced by retained runs |
| `sha256-3515a3464efb9601139673d6f6c557fb1993fafda8bb64d20c6cf683acd678b2` | Runtime 183532 plus private seatd/licenses; shared by subsequent probes, preserve while referenced |
| `sha256-7bdbd3b83833dcaa8b133adc22bff5e37646646f7e8ca1c38e720c8b04d373eb` | Diagnostic EGL probe 185323 plus licenses; preserve while referenced |
| `sha256-83c7dee6e25f822090b9294f0364e7201f9adbeaf5a7aafccc23ee4341839fb1` | Surface probe 133316 plus licenses; preserve while referenced |
| `sha256-1bc909b0cfd9afcf8682636007813a29067fe2164c480d6508595447edee9d04` | Runtime 190708 with native cleanup adapter/private seatd/licenses; shared by passing window probes |
| `sha256-84bd7457ee2d3efc18315adbe2f17c567abe703be42d1b98ead570f9c625b2a0` | Global-EGL surface probe 192918 plus licenses; preserve while referenced |
| `sha256-c52a644f113c28e9f8d194968faa8b4ebd0772459392745f2b51a1c18ff59e71` | Production integer-word probe 082321 plus licenses; preserve while referenced |
| `sha256-90d57329def65e852c03b4c37a325cfa56f1e1bd9c0211f790e58a2b686f472f` | Full texture-renderer game 203833, assets/licenses, 38 files / 201,395,852 bytes including receipt; hash-verified local USB publication 214146, preserve while referenced |
| `sha256-d0bb3e0140fba813fe3735ea833797fe72b2673d00767d5d1b78e543b18c468c` | Runtime 204849 with memory/read-only-game API, cleanup adapter/seatd/licenses, 13 files / 355,680 bytes including receipt; verified USB publication 214250, preserve while referenced |
| `sha256-b01460b06dba046dc1bb8b32498ca0df5927f4b27e0e786a2aa4d14234767ace` | Runtime 215535 with typed 300-s game bound; verified USB publication 220145 and 18-case ARM/raw proof, 13 files / 355,800 bytes inventoried, deployment/build metadata retrieved and hash-checked; preserve while referenced |
| `sha256-cd0921abc4d2a03ffb59115cb2541ac75c426ec6a490cb6af339cc88599a229c` | Runtime 221724 with real thread binding; 13 files / 356,080 bytes inventoried, metadata retrieved; 18 ARM/FAT cases/raw verification and native physical lifecycle pass; preserve while referenced |
| `sha256-79c3e22aed44a45c1897db01b466b84dcf4f32b6c9763c9fde00812b3f11db21` | Threaded EGL 222615, 13 files / 176,846 bytes inventoried, metadata retrieved; preserve for failed-run provenance |
| `sha256-d476bfeaf6408316da33a23c014ea711aaba2e2033649a787c6c21ab4da58b55` | Diagnostic threaded EGL 222913, 13 files / 177,814 bytes inventoried, metadata retrieved; used by passing native handoff 225549; preserve while referenced |
| `sha256-26affc222cf761b308cc2f50752fadb2a1ba8415ee3124e8aea53fb0a70ff132` | Engine 231547 with measured allocator-page release, 38 files / 201,315,292 bytes inventoried/metadata retrieved; ABI/native control pass, full hardware scene/memory gate fails; preserve while referenced |
| `sha256-291054724c9df5e67a9fa03901cf340bcdd8e3ac4734abcceecc5b9a2e0ebe3d` | Shared-key engine 235744, USB publication 000147 PASS; 38 files / 201,407,764 bytes inventoried/metadata retrieved; first actual Mali scene 000244, native exact-image/31.63-MiB requested peak reduction, 990 ARM tests/four ABI cases PASS; preserve while referenced |
| `sha256-87a2f6fd1d8de05d6c250a1fb05e0707c2b201611a514e1656a50252ca9171ef` | Phase-reclaim engine 013454, native exact-image/ARM build/audit/ABI PASS, actual 013801 deadline before render reclaim; 38 files / 201,451,708 bytes inventoried and metadata retrieved; preserve while referenced |
| `sha256-d7642540ce883cd3b7b38f72876574c3bec28ad6b2c86eebc47ce5f4280de51a` | Earlier-reclaim/AppExit engine 020937, uninstrumented full Mali capture/lifecycle PASS, budget/fidelity still open; 38 files / 201,539,420 bytes inventoried and metadata retrieved; preserve while referenced |
| `sha256-1ba9d1b84ad31b3d304c7bb84a18cd138422a52e18a7922f69a967a1ba32897f` | Mapping-policy engine 023259, native/ARM/ABI/full actual capture/lifecycle PASS with exact pre-policy images, complete budget/fidelity still open; 38 files / 201,550,948 bytes inventoried/metadata retrieved; preserve while referenced |
| `sha256-6b42bbe7e4150af45c74db1f1e109ef4f47314a5dfc9d637e536bf35a0f91374` | Engine 031325 releases unused source payloads, native/ARM/data/ABI/full Mali scene/lifecycle PASS, exact prior actual pixels; no peak-memory improvement or complete budget/fidelity pass. 38 files / 201,340,788 bytes inventoried/metadata retrieved; preserve while referenced |

Every completed host window/probe bundle listed above, and failed upload
bundle 185804, has a `device-storage-inventory.json` with exact file paths,
sizes/hashes and retrieved manifests. The latter's small
`partial-deployment-result.json` confirms unexpected end of data. Runtime
183532 was reused in the two later probes, so their proposed runtime-upload
directories do not exist. Read-only verification after both probes found no
matching processes or loop attachments; foreground bytes/inodes are restored.
The **latest retrieved snapshot includes 66 retained run directories and 19
shared releases**, plus one dataset. First scene run 000244 owns the exact
inventories/collector source/result and hash-verified metadata for its three new
runs and release. Replay 001544 owns the additional exact run inventory and
retrieved metadata (`storage-retrieval.py`, `storage-retrieval-result.json`,
`device-storage-inventory.json`, `retrieved-metadata/`).
013801 owns the next three run inventories and release 87a2... metadata;
debug tool 014625 owns its own exact three-file inventory. Diagnostic 015415
owns its final exact inventory/retrieved metadata and independent post-cleanup
menu/SD2/saver/no-owned-process/loop observation at 02:02:27 UTC.
021618 owns the next three run inventories and d764... release metadata plus
independent 02:24:50 cleanup inspection. 024323 owns the next three inventories
and 1ba9... release metadata plus independent 02:57:25 native-menu/SD2/saver/
no-owned-process/loop verification. 031733 owns the next three run inventories,
6b42... release metadata and independent 03:24:09 native-menu/SD2/saver/resource
verification. Viewing run 033716 owns its exact inventory/retrieved metadata
and independent 03:45:04 native-menu/SD2/saver/resource verification.
No new task directory is pending inventory.
Sample 225632 inventories its twelve additions/three
releases; latest sample 231941 owns the collector source/result for its three
additional runs/one release. All have exact inventories and hash-verified
metadata. Post-cleanup finds no owned processes or mounts; saver stays 0.
No retained device files were deleted.
One shared dataset now exists under `/mnt/sdcard/rerac/gamedata/datasets/`:
`sha256-2bb9b98383b7ccc84127e5891731463839828945e57772ff156618f8f61c05f0`,
2,938 source files / 4,209,359,527 bytes, plus its 684,455-byte receipt. Preserve
this complete dataset while runs or installation depend on it. Host 213033
contains the full inventory and retrieved receipt; data is bound read-only in
game workers. Attempts 214346 and 220430 failed SSH connection before creating
device game/upload directories; their host evidence is retained.

Live MTP metadata can retain the size from an earlier observation while another
process appends a log or finishes a JSON file. During 214612 it still reported
the initial client log and zero-byte cleanup/result files after the actual
files had closed. The SSH executor's post-cleanup hashes and returned logs are
authoritative; its raw result was fetched separately over SSH and matched.
The zero-byte MTP read remains in host `retrieved-metadata/result.json`; the
verified actual 5,581-byte result is `retrieved-metadata/result-after-ssh.json`.
Use matching inventories/hashes, rather than live MTP sizes, for cleanup.
The two newest data runs are listed explicitly above; the archive stage's USB
copy and full hash/inventory verification pass. Its two small metadata files
were retrieved into host `mtp-retrieved/`; the identical archive is preserved in
original host run 202551. Keep the stage until dataset publication. The earlier
failed stream's partial incoming tree remains separate retained evidence.
Keep release dependencies
in mind when cleaning exact owned paths; never remove the shared parent tree.

These are disposable lab evidence after retrieval and review; each exact
directory's manifest defines cleanup scope. No user data or persistent card was
created or used. SD2 is vfat and cannot host Unix sockets directly. A display
bridge must use an explicitly scoped suitable IPC filesystem, preferably private
tmpfs mounted within its owned run; persistent payloads, logs and data stay on SD2.
Do not silently redirect general task files to `/tmp` or SD1.

Future task handoffs must keep this retained-directory inventory current,
including any release or upload-staging directories, their exact paths and
whether evidence has been retrieved. Read-only/failed SSH checks create no
device files; the successful deployments above do. Local `work/handheld/` runs
are host evidence, except for the explicitly recorded device paths.

### USB transfer and battery constraint

The user first connected a USB cable on 2026-10-17 and reported that this connection
prevented charging. The first read-only check
reported 99% battery, **Discharging**, MTP selected (`usb_function=2`), and USB
controller state **not attached**; host USB/MTP enumeration found no handheld.
Evidence is `usb-connection-before.json` in host data-stage run 203451. A plugged
cable alone does not establish an MTP connection.

**The user repaired the port afterward.** The subsequent verified connection
exports both cards, reports USB controller `configured`, USB online=1 and battery
91%, **Charging**. This supersedes the initial power constraint. Exact manifest
comparison through MTP proves `SD2` reaches the existing stage on mmcblk1p1;
fresh SSH preflight verifies mount identity, ownership and absence of writers.
Host evidence is `mtp-stage-identity.json` and `mtp-before-write-ssh.json` in
stage 203451. The user briefly paused the broader goal while requesting this
transfer, then resumed implementation; local SD2 decoding is now running.

The pinned 2601.0 firmware supports Connectivity → USB Function → MTP. Its
uMTP-Responder config maps storage named `SD2` to `/mnt/sdcard` and `SD1` to
`/mnt/mmc`. Select **SD2** and retain the same organized owned-run layout above.
Host `gio` and the GVfs MTP monitor are installed; USB enumeration requires the
session's ordinary sandbox escalation. No host package installation is needed.
Do not write a target concurrently through SSH/rsync and MTP. Verify stage
ownership and real SD2 over SSH, stop only the owned writer, then transfer into
the declared mutable staging archive. Full archive/file verification and dataset
publication remain the container `device-data` lane's responsibility.

Verified host commands for this device (activation root from `gio mount -li`):

```sh
gio mount mtp://MustardOS_RG40XX-H_5c001040f4420881c93/
gio list mtp://MustardOS_RG40XX-H_5c001040f4420881c93/
gio copy -p -T --default-permissions --default-modified-time HOST_ARCHIVE \
  mtp://MustardOS_RG40XX-H_5c001040f4420881c93/SD2/rerac/lab/runs/OWNED_STAGE/fixtures.tar.gz
```

These are host file-transfer operations, not host builds/tests. Use the session's
normal sandbox escalation for USB/GVfs and host process inspection. The sandbox's
own `/proc` view does not expose the escalated rsync helper; stop only the exact
verified helper argv with SIGINT in its host view and let its cleanup finish.
The original rsync upload is terminal 130 (`rsync-result-4.json`); the mutable
partial was 1,300,889,600 bytes, and MTP now replaces only that declared file.
USB copy session 52964 completed successfully at 21:14:57 UTC (~5.9 MB/s,
10 minutes 27 seconds). Host evidence is `mtp-copy-command.json`, `mtp-copy.log`
and terminal PASS `mtp-copy-result.json`. Full device archive hash/inventory
verification also passes (session 7609, terminal at 21:18:18 UTC):
**3,674,438,545 bytes**, SHA-256
`d8b28bcd2d05d40df3258870e71d84390e1f703024cf25818635a8a6cc669cbe`.
The owned archive was fsynced, every byte read, and all three stage files
(3,674,885,476 bytes total) inventoried without links or unexpected entries.
Receipts: `mtp-device-verification.json`, `mtp-verification-result.json` and
`device-storage-inventory.json`. Both small metadata files are retrieved and
hash-checked in `mtp-retrieved/`. USB remains configured and Charging (91%).
Those USB transfer/check processes and local data publication 213033 are terminal
PASS. Its complete dataset is now published and inventoried above. The game and
runtime also transfer through separate prepared candidate stages and normal
hash-checked local publication. The active game attempt is in the handoff;
full-game execution/capture remains unproven until its required checks pass.

The pinned Crusty X11/EGL loader also needs fixed `/tmp/CRUSTY_LIBEGL64.so`
and `/tmp/CRUSTY_LIBSDL64.so` symlinks. Use the namespace helper's optional
`loader_tmp` view: its tiny fixed-path state and IPC live in the owned tmpfs,
while `TMPDIR`, HOME and the XDG cache/config/data directories bind back to the
run's ordinary scratch directories on SD2. The view disappears with the worker.
Do not attempt to unpack runtime symlinks on FAT or relocate general payloads
into RAM to accommodate those two loader aliases. Actual ARM loading and the
FAT virtual-SD2 integration lane are described in the lab README; stock-kernel
device presentation remains a separate gate.

The production SquashFS helper leases a **unique, verified image copy inside
the owned run**, rather than unpacking symlinks on vfat or attaching the shared
installed archive directly. A controller-side watcher is started before loop
attachment and releases only that backing device/inode, including interruption
before AUTOCLEAR. Workers mount it only in their private namespace and must not
inherit the watcher pipe. Kernel loop/SquashFS and controller-death cases passed
in the generic ARM VM; normal physical window-probe loop release also passes
on the stock handheld kernel (observed READ_ONLY|AUTOCLEAR|PARTSCAN flags 13).
Ordinary image copies, logs and receipts belong in the SD2 run on hardware.
See [runtime mount tests](../../tools/handheld/README.md) for commands and limits.

Foreground registration is an OS protocol operation: the pinned muOS module
writes the **existing** `/run/muos/system/foreground_process` and optional legacy
`/opt/muos/config/system/foreground_process` fields. These fixed fields cannot
be relocated to SD2. The scoped adapter snapshots exact bytes, verifies an
explicitly allowed frontend, registers the actual executable and restores only
its own unchanged value/inode, preserving another owner's value or replacement.
It does not create missing OS fields or source the broader `control.txt`.
Its module snapshot, helper log and ownership/cleanup receipts belong in the
owned SD2 run. A separate watcher completes registration/restoration if the
controller dies. The watcher alone sees two private 64 KiB tmpfs directory
views, binding captured state files at the module's fixed paths; these vanish
when it exits and keep newly appearing optional fields outside its view.
Generic ARM VM fixtures and physical window-probe registration/restoration
pass. Game menu-return acceptance remains open. This exception does not redirect
ordinary task files away from SD2.

## Observed device inventory

These are session observations, not assumptions about every muOS installation.
Recheck identity/version before using a new session as evidence.

| Item | Observed value |
|---|---|
| Host / SSH | `192.0.2.11`, TCP 22, user `root`; documented default password `root` worked |
| Board | `/opt/muos/device/config/board/name` = `rg40xx-h` |
| Firmware | `/opt/muos/config/system/version` = `2601.0_JACARANDA`; `/etc/os-release` also says 2601.0 |
| Build | `/opt/muos/config/system/build` = `bc38efa0` |
| Kernel / ISA | Linux `4.9.170`, AArch64; CPU part `0xd03` (Cortex-A53) |
| CPU features | `fp asimd aes pmull sha1 sha2 crc32`; do not infer newer ARM instructions |
| libc | `getconf GNU_LIBC_VERSION` = `glibc 2.38` |
| RAM | `/proc/meminfo` reported `MemTotal: 996632 kB`; `MemAvailable: 790900 kB` was one menu-time snapshot, not a game budget |
| Display | 640×480, 32 bpp, stride 2560 bytes; `fbset -i` reported virtual geometry 640×960 and about 59.982 Hz |
| Device nodes | `/dev/fb0`, `/dev/disp`, `/dev/mali0`, `/dev/uinput` present; no `/dev/dri` was listed |
| Built-in controller | `muOS-Keys`, then `/dev/input/event1` and `/dev/input/js0` |
| Other input devices | Power key `axp2202-pek` on event0; `dierct-keys-polled` on event2; do not assume event numbers are stable |
| PortMaster | `/mnt/mmc/MUOS/PortMaster`; its `version` file = `2026.06.23-0015` |
| Westonpack | `/mnt/mmc/MUOS/PortMaster/libs/weston_pkg_0.2.squashfs`, 55,398,400 bytes; SHA-256 `0bccaeebc11296bb1fe4278c9677cb82965c5a04bcd63745fa09d78228bc1a93`; bridge compatibility unverified |
| Platform scripts | `/mnt/mmc/MUOS/PortMaster/mod_muOS.txt` and `libgl_muOS.txt` present |
| Graphics/input libraries | `/usr/lib/libEGL.so*`, `libGLESv2.so*`, `libMali.so`, `libSDL2*`; `/lib/libudev.so.1.6.3` present |
| Storage mounts | Root on `/dev/mmcblk0p5`; SD1 content at `/mnt/mmc`, SD2 at `/mnt/sdcard` |

The firmware observations supersede the earlier verbal identification as
2601.1 Funky Jacaranda for **this connected device**. Both version records
agreed; no 2601.1 update marker was seen in `/opt/muos/update/installed`.
Keep any future 2601.1 image/test profile separate until the target changes.

Host tools `ssh`, `sshpass`, `scp`, Python 3 and FFmpeg were found. On the device,
`fbgrab` 1.5, `fbdump`, `fbset`, `evtest`, `evemu-event`, Python 3, `readelf`,
`file` and `timeout` were found. `/opt/muos/bin/` also contained `gdb`, `strace`,
`gfxinfo` and SDL controller tools; those binaries were not exercised.
Do not install host build packages; future build/probe dependencies belong in
the dedicated rootless Podman images.

## SSH from the host

The repeatable read-only collector is now:

```sh
bash .devcontainer/handheld/access.sh inventory
```

It stores a new source/profile/inventory/result bundle under `work/handheld/`,
hashes libraries and PortMaster/Westonpack inputs, records ELF/symbol information,
checks the expected target identity, and pins the enrolled SSH key in a
task-owned file. Later connections require that key. It changes no device state.
See [lab tools](../../tools/handheld/README.md) for implemented commands and limits.
`bash .devcontainer/handheld/access.sh fetch-runtime` copies the pinned
PortMaster scripts and Westonpack to new host evidence without device writes.
For a slow/interrupted transfer, `--resume-from work/handheld/<previous-run>`
copies its partial bytes into a new run and verifies the completed file against
the pinned size/hash; the earlier evidence is preserved.
The manual recipes below remain useful for focused inspection and capture.

Run from the game checkout. This Bash wrapper reproduces the successful SSH
options; it changes neither the user's SSH configuration nor credentials.
The password is the public muOS default, not a user-provided private secret.
Override `RC_HANDHELD_HOST` / `RC_HANDHELD_PASSWORD` at runtime if they change.

```sh
handheld_ssh() {
  SSHPASS="${RC_HANDHELD_PASSWORD:-root}" sshpass -e \
    ssh -F /dev/null -T \
      -o PreferredAuthentications=password -o PubkeyAuthentication=no \
      -o NumberOfPasswordPrompts=1 -o ConnectTimeout=6 \
      -o ServerAliveInterval=3 -o ServerAliveCountMax=2 \
      -o StrictHostKeyChecking=accept-new \
      -o UserKnownHostsFile=/dev/null -o GlobalKnownHostsFile=/dev/null \
      -o UpdateHostKeys=no -o ControlMaster=no -o ControlPath=none \
      -o LogLevel=ERROR "root@${RC_HANDHELD_HOST:-192.0.2.11}" "$@"
}

handheld_ssh 'uname -a; getconf GNU_LIBC_VERSION; cat /opt/muos/config/system/version'
```

The initial session used `sshpass -p root`; `-e` supplies the same password from
the environment. The temporary `/dev/null` known-hosts settings did not persist
host identity between calls. The durable harness should pin the observed host
key in a task-owned known-hosts file under ignored `work/`, and use strict checks
after initial enrollment.

Two host-environment failures were encountered and resolved:

- `Bad owner or permissions on /etc/ssh/ssh_config.d/20-systemd-ssh-proxy.conf`:
  `-F /dev/null` bypasses that configuration. Do not chmod the system file.
- `socket: Operation not permitted`: the tool sandbox blocked sockets. The
  approved network-capable execution (`exec_command` with `require_escalated`)
  succeeded. This error is not evidence of a bad password, missing SSH service
  or unreachable device. Use the execution permissions available in that task.

Use bounded commands; do not leave an SSH shell, input monitor or stream running
after a task. The address is a local-network endpoint and may change with DHCP.
The [muOS service documentation](https://muos.dev/tour/modules/muxwebserv)
distinguishes SSH on 22 from the separately configured SFTP service on 2022.

## Capture and inspect the current screen

The working device-side command is:

```sh
fbgrab -a -w 640 -h 480 -l 640 /dev/stdout
```

`-a` ignores framebuffer alpha, as muOS's own screenshot script does. The `-l`
argument is stride in pixels, not bytes. Stream directly to avoid writing the
device gallery. `/opt/muos/script/mux/screenshot.sh` also rumbles, creates a lock
and writes a gallery file, so it is not needed for this operation.

The following recipe stores a new local artifact. It extracts the PNG stream
because tool messages must not be mistaken for PNG bytes. Device diagnostics
remain on stderr. The original capture used the same `fbgrab` invocation via
Python and returned a valid 640×480 PNG; this wrapper adds chunk validation.

```sh
handheld_run="work/handheld/$(date -u +%Y%m%dT%H%M%SZ)-access-$$"
mkdir -p "$handheld_run"
handheld_ssh 'python3 -' > "$handheld_run/frame.png" 2> "$handheld_run/capture.log" <<'REMOTE_PY'
import struct
import subprocess
import sys
import zlib

p = subprocess.run(
    ['fbgrab', '-a', '-w', '640', '-h', '480', '-l', '640', '/dev/stdout'],
    capture_output=True, timeout=10,
)
sys.stderr.buffer.write(p.stderr)
p.check_returncode()
data = p.stdout
start = data.find(b'\x89PNG\r\n\x1a\n')
if start < 0:
    raise RuntimeError('fbgrab returned no PNG')
pos = start + 8
while True:
    if pos + 12 > len(data):
        raise RuntimeError('truncated PNG chunk')
    size = struct.unpack('>I', data[pos:pos + 4])[0]
    end = pos + size + 12
    if end > len(data):
        raise RuntimeError('truncated PNG data')
    chunk = data[pos + 4:pos + 8 + size]
    crc = struct.unpack('>I', data[pos + 8 + size:end])[0]
    if zlib.crc32(chunk) & 0xffffffff != crc:
        raise RuntimeError('PNG CRC mismatch')
    kind = data[pos + 4:pos + 8]
    if pos == start + 8:
        if kind != b'IHDR' or struct.unpack('>II', data[pos + 8:pos + 16]) != (640, 480):
            raise RuntimeError('unexpected PNG dimensions/header')
    pos = end
    if kind == b'IEND':
        break
sys.stdout.buffer.write(data[start:pos])
REMOTE_PY
```

Check the SSH exit status and capture log, then decode and inspect `frame.png`
with the image tool (`view_image` takes an absolute local path). Dimensions and
CRC checks alone do not prove the right image was captured. With a tool-only
image transport, base64-encode the PNG, parse the returned JSON in
`functions.exec`, and emit it with `image(...)`; do not print base64 into logs.

This method captured muOS menus. During Veldin 225632, two reads while the
game was foreground returned identical stale application-menu images. They do
not capture the Mali overlay plane. The first was visually inspected; no game
image is claimed. Verify the actual GLES layer separately. Keep game
readback and final-display capture as separate evidence. Use a camera pointed at
the LCD if independent panel observation is required. Frequent readbacks/PNG
compression alter the workload, so disable captures during performance runs.

## Send inputs and verify their effect

First read `/proc/bus/input/devices` and, if necessary, run a bounded
`timeout 1 evtest /dev/input/event1` to verify the device identity/capabilities.
That monitor's timeout is expected. Do not target the power-key device.

The verified mechanism uses installed `evemu-event` to inject through the
existing `muOS-Keys` evdev device. A down pulse used `EV_ABS / ABS_HAT0Y = 1`,
followed by neutral `0`; up used `-1`, then `0`. The hold was 80 ms, followed
by 250 ms for the UI before capture. It did not require creating a virtual pad.

```sh
handheld_ssh 'python3 -' <<'REMOTE_PY'
import subprocess
import time

direction = 1  # Down; use -1 for Up when restoring the previous selection.
cmd = ['evemu-event', '/dev/input/event1', '--type', 'EV_ABS',
       '--code', 'ABS_HAT0Y', '--value']
try:
    subprocess.run(cmd + [str(direction), '--sync'],
                   check=True, capture_output=True, timeout=3)
    time.sleep(0.08)
finally:
    subprocess.run(cmd + ['0', '--sync'],
                   check=True, capture_output=True, timeout=3)
time.sleep(0.25)
REMOTE_PY
```

Capture before and after; inspect the effect before the next action. Use the
opposite pulse to restore a harmless menu selection when appropriate. Release
every pressed button/axis even on ordinary command failure. The permanent helper
still needs signal/disconnection cleanup and a neutral-input watchdog; this
short recipe is not that helper. Never assume successful event writes mean the
application accepted the input.

Observed capabilities:

| Input | Codes / range | Verification |
|---|---|---|
| D-pad | `ABS_HAT0X`, `ABS_HAT0Y`, -1..1 | Vertical injection and frontend response verified; horizontal only enumerated |
| Analog axes | `ABS_Z`, `ABS_RX`, `ABS_RY`, `ABS_RZ`, -4096..4096 | Enumerated; left/right assignment, signs and gameplay response unverified |
| Buttons | `BTN_SOUTH`, `BTN_EAST`, `BTN_C`, `BTN_NORTH`, `BTN_WEST`, `BTN_Z`, `BTN_TL`, `BTN_TR`, `BTN_TL2`, `BTN_TR2`, `BTN_SELECT`, `BTN_START`, `BTN_MODE` | Enumerated; physical face labels and application mapping unverified |
| Virtual device interface | `/dev/uinput` present | No virtual controller was created or tested |

Raw event names are not a verified physical A/B mapping. The game currently
uses gilrs, so SDL's PortMaster controller configuration is not sufficient proof
of game input. A future virtual pad must be explicitly selectable so the built-in
controller does not take precedence. Keep direct evdev, virtual-pad, game-script
and physical-button results distinct.

## Logs, transfers and the future game loop

Installed Westonpack inspection (2026-10-17 UTC): the verified archive contains
`westonwrap.sh` reporting **0.2.7.1**. Its cleanup kills processes by shared names,
removes fixed `/tmp` paths, and always exits zero after the application. It also
creates a fallback DRM node and uses fixed X11/Wayland runtime paths. Do not run
that wrapper unchanged alongside user processes or use its exit status as game
success evidence. The display experiment must isolate/adapt its process and
filesystem ownership, preserve the actual application status and bound startup.
SD2 is vfat in the observed inventory, so Unix sockets need a suitable temporary
IPC filesystem; keep payloads, logs and persistent data on SD2 and explicitly
document any scoped IPC mounts/paths. The exact ARM headless runtime and Xlib
client have now started in the isolated host lab, but shutdown currently fails
a bundled seat-library assertion; no bridge has started on the handheld.
The reusable namespace helpers keep ordinary temporary payloads on the owned
run's disk and use only a 4 MiB private tmpfs for sockets/shared memory, including
the bundled seatd's fixed `/run/seatd.sock`. See the
[scoped bridge lab](../../tools/handheld/README.md) for reproducible commands and
the separate generic ARM system-mode diagnostic. Neither lab is target-kernel,
Mali or physical display acceptance.

System information can be collected now with the SSH wrapper:

```sh
handheld_ssh 'sed -n "1,8p" /proc/meminfo; ps -eo pid,comm' > "$handheld_run/system.txt"
handheld_ssh 'dmesg | tail -n 100' > "$handheld_run/kernel.log"
```

For future candidates, capture stdout/stderr and the exit status in a unique
test-owned device directory, then retrieve them over SSH. ARM game candidates
and startup/ABI evidence now exist; game-specific device capture remains untested. Use
the real PortMaster launch/platform path for integration checks; a bare SSH
launch may lack its display, controller and foreground-process environment.

SSH carries arbitrary byte streams, so MTP is not required for deployment. The
following upload recipe is for first use after a candidate exists; uploading a
candidate was not part of the initial access verification. Set
`handheld_artifact` to that local file before running it:

```sh
(
set -eu
: "${handheld_artifact:?Set handheld_artifact to the candidate file}"
handheld_remote="/mnt/sdcard/rerac/lab/runs/$(date -u +%Y%m%dT%H%M%SZ)-upload-$$"
handheld_ssh 'python3 -c "import os, sys; sys.exit(0 if os.path.ismount(\"/mnt/sdcard\") and os.access(\"/mnt/sdcard\", os.W_OK) else \"SD2 is not mounted and writable\")"'
handheld_ssh "mkdir -p '/mnt/sdcard/rerac/lab/runs' && mkdir '$handheld_remote'"
handheld_ssh "cat > '$handheld_remote/candidate.aarch64'" < "$handheld_artifact"
sha256sum -- "$handheld_artifact"
handheld_ssh "sha256sum '$handheld_remote/candidate.aarch64'"
)
```

Stop on any failed command; check free space before uploading, record the
transfer in the run manifest and host evidence bundle, and compare hashes before
execution. SD2 is the required default for these payloads, including temporary
ones; do not use the earlier `/tmp/rerac-lab` suggestion. The user also connected
USB, but MTP enumeration/mounting/transfers were not tested.

The future harness should expose deploy, run, input, capture,
logs, stats and stop operations through `cargo xtask test-handheld ...`, with
run IDs, deadlines, released inputs, process ownership, isolated cards/settings,
and cleanup. Deployment and bounded offscreen probes now exist; game run/input/
capture/stats/stop integration and explicit cleanup remain unimplemented. Reuse the same scenario format in
the emulator and on hardware. Fast sequences run locally on the device;
inspection and the next action happen between sequences. Power-on/wake and
recovery from a kernel/network failure may still require the user.

At task end, update the task's row in the [plan](../plan/rg40xxh-muos.md), record
exact commands/results/artifacts and remaining unknowns, and summarize the next
task in the [handoff](codex-handoff.md). Do not mark game/device acceptance
complete based on this frontend-only access session.
