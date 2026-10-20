# RG40XX H lab

The [iteration workflow](../../docs/workflows/handheld-iteration.md) documents
native timed screening and `--repeat`, explicit handheld test-feature reuse,
verified `--delta-from` updates, `delta-verify`, exploratory `device-session`
dataset reuse, phase timing and integrated delayed menu checks. Native and
exploratory results cannot establish the physical >30-FPS milestone.

`device-game --performance-seconds 45` selects a bounded normal-clock,
audio-off benchmark using explicitly capable engine/runtime candidates.
It waits for compiled pipelines and five warmup seconds, retains raw frame
intervals, frame-time percentiles, game tick rate and a final window screenshot.
`WGPU_GLES_TIMINGS=1` independently reports successful HAL presents. The goal
requires >30 update FPS, approximately 60 game ticks/s and three corroborating
present windows; a successful lifecycle alone does not meet it. This is a
physical-device scene result, not full audio/all-level/thermal acceptance.
`--render-height 360|300|240`, `--disable-aa`, `--disable-shadows` and
`--threads 0..4` are explicit quality/scheduling comparisons. The physical
display remains 640×480; retain/review the final image for visual acceptability.
Existing frame-180 capture behavior is unchanged without performance mode.

`cargo xtask test-handheld prop-lod-native` requires `RC_EXTRACTED` and the
development container. It checks strict renderer-profile parsing and the
optional coarsest-prop selection against actual Veldin meshes, including
nonempty fallbacks and triangle reductions. It also checks live pose cache/mask
restoration, detail presets and retained-HUD invalidation/readiness using actual
asset events. It verifies fixed ticks with and without profiling and serial
execution, retention of long frame stalls, and exact visible-index streams over
1,200 changing/unchanged selections with storage reuse, all camera/frustum/detail/
LOD cache invalidations and replacement sources. It checks exact pose-word
serialization and pressures the bounded pose cache past eviction. It compares
real scoped-worker output with serial math across live snapshots/modifiers,
visibility/rigid changes and overlapping palette ranges. Its fifteen CPU cases establish
neither visual quality nor device performance; retain native control/quality
images and run the unchanged physical benchmark separately.

The optional renderer retains only its two offscreen HUD images while their
inputs are unchanged; the final window still renders and presents every frame.
`vertex-data-gpu` includes exact RGBA16Float preserve/update/clear/retry readback.
It also checks transfer-only graphics reset suppression with exact integer
uploads, dirty single-sample scissor state, mixed draw/readback and full-extent
4x resolves. It defaults `WGPU_GLES_SKIP_TRANSFER_RESETS=1`; run a separate
process with that variable `0` for the normal-reset control. The enabled probe
requires the actual skipped-transfer marker; the disabled probe rejects it.
For visible native HUD QA, use `vertex-data-render --level 1 --hud-demo
--capture-frame 240 --sync-pipelines`, optionally with an existing native
`--candidate`. This disables live gameplay only for the deterministic HUD demo;
it does not measure handheld gameplay or FPS. Default native captures retain
live gameplay and frame180.

Native window policy QA accepts `--window-updates default|continuous` on one
frozen candidate. The continuous control requires an installed-policy marker;
normal-clock device runs separately record actual focus and effective/default
modes. The20-case CPU lane verifies both focus states and unchanged fixed time.

For world LOD QA, compare late-frame1200 native captures with
`--world-lods fresh|cached` on one frozen candidate. The enabled control requires
actual tie and terrain reuse markers. The19-case CPU lane includes exact fresh
buffer/visibility/revision comparisons and key/binding invalidation checks.

For sparse palette QA, compare late-frame1200 native captures with
`--palette-updates full|sparse` on one frozen candidate. The sparse override
requires the actual partial-row upload marker; the full control rejects it.
`prop-lod-native` includes exact row-span reconstruction and immutable extraction
checks. `vertex-data-gpu` retains the original cases and adds partial writes,
restores, unchanged frames and same-extent header/padding changes at1x/4x.

For parallel-pose QA, compare `vertex-data-render --level 0 --capture-frame 1200
--sync-pipelines --pose-executor serial|parallel` using the same frozen native
candidate. The later frame exercises active actors; the parallel override
requires an actual scoped-batch marker and the serial control rejects it.
The environment and resulting image are retained for an exact comparison;
physical FPS/game-clock/present checks remain separate.

Native visual QA also accepts `--gfx-detail original|far|farther|maximum|reduced|minimal`.
It records an explicit `RC_GFX_DETAIL` override and requires the renderer log to
confirm the requested setting. This does not change a frozen candidate or the
device-game protocol. Reduced uses half the retail drawing LOD distances;
Minimal uses a quarter. Preserve native comparisons and measure the frozen
device profile separately before claiming a worthwhile fidelity/performance trade.

Native scene QA accepts `--transfer-resets reset|skip`, records the explicit
driver switch and checks whether the optimized path was actually exercised.
Compare both settings using the same frozen native `--candidate`; this override
does not change its assets or the device benchmark. The profile keeps
`skip_transfer_resets=false`: exact GPU/scene/HUD comparisons passed, but the
physical comparison showed no worthwhile gain. Evidence remains in the handoff.

Dev-only tools; never shipped or imported by product crates. Follow
`AGENTS.md`, `docs/plan/rg40xxh-muos.md` and `docs/workflows/handheld.md`.
The task queue owns acceptance status. An implemented command or an image
index does not establish ARM execution or hardware acceptance.

Current physical bring-up (2026-10-18, 03:26 UTC): **031733 full Mali Veldin /
frame 180 / 94 pipelines and complete lifecycle PASS**. All exits 0 and unforced
cleanup/menu return; actual image exactly equals 024323. New source-data lifetime
fix releases 18,408,832 cache-only payload bytes; native/A53 lifetime, all-level
cache roundtrip, units/checks/Clippy, ARM build/ABI and source agreement pass.
**No measured peak-memory improvement:** process PSS 638.08 MiB (prior 633.78),
cgroup 537.30 MiB (prior 535.24), zero failures at unchanged 600-MiB limit.
Process + native-driver estimate 749.24 MiB; DMA/ION/pool metadata retained,
ownership/deduplication still needed. No full budget, controls/audio/normal-play
or acceptance claim. Ordinary desktop scene passes but strict current paired
comparison retains known 1,442-pixel mode difference. Exact SD2 ledger **65 runs /
19 releases / one dataset**, all metadata retrieved; independent 03:24:09 normal
menu/SD2/saver/no-owned-resource check passes. All jobs terminal. See the handoff
for exact candidates and next controls/audio work; M3–M6 remain incomplete.

Historical physical bring-up (03:00 UTC): **uninstrumented full Mali
Veldin/frame 180 and complete native lifecycle PASS**, run 024323, ARM 023259.
All 91 active pipelines ready; client/worker/controller exit 0; runtime/memory/
loop/IPC cleanup and native menu return unforced. New phase-aware reclaim and
fixed initial 128-KiB glibc mmap threshold preserve exact pre-policy native and
actual Mali pixels. Kernel cgroup peak 535.24 MiB/zero memory-limit failures at
the unchanged 600-MiB ceiling. Sampled process PSS 633.78 MiB versus prior 681.70;
driver 110.62 MiB at that sample, overlap/coverage still unaudited. **No whole-stack
650-MiB, controls/audio/save/load/performance or final acceptance pass.** Minimum
sampled MemAvailable 239.16 MiB is additional headroom evidence, not a budget.

Existing older native/Mali captures have a 1,442/1,509-pixel two-mode variation;
strict general fidelity remains open. The fixed mapping policy matches its
pre-policy captures exactly. All SD2 artifacts are organized/inventoried:
**62 runs/18 releases/one dataset**, all metadata retrieved and independent
normal-menu/SD2/saver/no-owned-process/loop check passes at 02:57:25. No live
workload/build/observer/debugger remains. See the handoff for exact candidates,
failure history, memory breakdown and next requirements; M3–M6 remain incomplete.

Historical physical bring-up through 2026-10-17: **native EGL 193248 and winit/wgpu
193004 pass on Mali-G31 ES 3.2**, with exact drawable/upload readbacks,
16/48 presents, two wgpu resizes, real EGL teardown and fully unforced owned
runtime cleanup. The production integer-texture RenderAsset word/update test
also passes (193419): 8,192 exact words twice, requested storage limit zero.
The complete 16-case ARM/FAT runtime suite and independent verification pass
(191637/192341). Ordinary native Radeon ES/X11 regression passes (193530).
The full game has since loaded Novalis on Mali, but capture is pending. Replay
220806 reaches a worker texture-creation panic: pinned Crusty's frontend
`make_current` returns success without binding the native context. The scoped
adapter now forwards `eglMakeCurrent` to the real driver without changing
arguments, errors or results. The EGL probe requires main → worker → main
binding, worker-created texture identity and exact pixels on both threads before
its normal triangle/swap/readback checks. Native Radeon ES 221707 passes and its
image is reviewed. Repaired runtime 221724, all 18 ARM/FAT cases 221759 and
independent verification 222624 pass. Threaded physical EGL 225549 now passes
through the actual native muOS application handoff, with no firmware UI alive
during execution and a new native menu afterward. The earlier SSH route left
the clock/screensaver drawing: changing foreground state alone is insufficient.
All physical presentation lanes now queue the pinned native app/action and
safe-quit protocol, run their SD2 mux_launch.sh under the real firmware launcher,
and independently require ownership/menu-return receipts. Non-graphics native
handoff 224824 passes; harness 230228 passes 201 and canonical repo job 230251
passes with full logs. Correctly launched Veldin 225632 reaches the 600-MiB
ceiling before a usable frame; native handoff/menu return and unforced cleanup
pass. Reclaim replay 231941 releases 71.16 MiB point RSS, then still hits that
ceiling with no usable frame; sampled process PSS reaches 704.38 MiB before
complete GPU accounting. First game scene pending; allocation ownership and
further lifetime/renderer memory work are next. Exact SD2 evidence: 47 runs,
14 releases and one dataset, all retained/inventoried; no live job remained at
that earlier snapshot.

**Use the managed desktop shell for device graphics.** The kiosk EGL repeats
192350/192643 retain clean clients but forced compositor exits; a read-only
observer catches an ext4-backed page-fault wait with SIGTERM pending. The cause
of that page wait is not established. Desktop repeats pass without extending
shutdown grace or accepting forced exit. Both device window commands now
select/verify desktop and reject unsupported runtime/candidate combinations
before writes. Future game callers must explicitly select desktop too; shared
launch.py retains its legacy default for older fixtures.

Runtime capability `crusty-native-cleanup-v1` adds the owned
`runtime/compat/libcrusty-cleanup.so`. Loaded before the exact pinned Crusty 0.4,
it replaces that bridge's unconditional-false terminate/release stubs with its
existing real-driver dispatch: context bind/unbind, surface/context destruction,
termination and thread release. Native failures/errors and backend/other-display calls are
preserved. Explicit Unix HAL option `WGPU_GLES_USE_GLOBAL_EGL=1` loads the same
process symbols for dynamic EGL calls; the scoped client sets it only with
that adapter. Ordinary desktop loading stays unchanged. Compiled native fault
controls and actual ARM loader ownership checks pass. Rebuilt surface candidates
advertise `global-egl-loader-v1`; an older surface/new-runtime pairing fails
before transport. Plain EGL uses direct interposition. No upstream binary,
firmware or driver is changed. See the handoff for exact candidates/evidence
and handheld.md for all retained SD2 paths and shared-release dependencies.

## Implemented entry points

| Command | Purpose |
|---|---|
| `bash .devcontainer/handheld/access.sh inventory` (host) | Read-only SSH identity/runtime inventory, hashes and ELF inspection; enroll a task-owned host key, require it on subsequent connections |
| `bash .devcontainer/handheld/access.sh fetch-runtime [--resume-from RUN]` (host) | Copy the five pinned PortMaster/Westonpack inputs to new host evidence; final hashes required; no device writes |
| `cargo xtask test-handheld harness` (container) | Synthetic failure-detection tests, including missing fixtures, corrupt hashes, firmware drift and guest symlinks |
| `cargo xtask test-handheld fixtures [--data-dir DIR]` (container) | Size/SHA-1 check of every required Tier 0 file, all 19 levels, correct NTSC-only exclusions |
| `cargo xtask test-handheld baseline [--data-dir DIR]` (native dev container) | Fixture preflight followed by native units and formats/data/video/world/UI integration; records complete logs and counts |
| `cargo xtask test-handheld target [--profile FILE]` (lab container) | Verify M0 pins, rootfs/sysroot indexes, runtime/device hash agreement and baseline artifacts; missing inputs fail |
| `cargo xtask test-handheld cpu-probe` (CPU lab) | Check loader/libc, threads, filesystem, ARM child exec and deliberate A53 LSE rejection |
| `cargo xtask test-handheld cpu` (CPU lab) | Required fixture preflight, probe, portable Rust cross-build, frozen binaries, recursive ELF/symbol audit and ARM test execution |
| `cargo xtask test-handheld cpu --only-bin NAME` | One selected portable test executable; a subset does not establish the complete CPU gate |
| `cargo xtask test-handheld native-compare` (native dev container) | Create a fresh isolated 2,800-tick NO_IDLE/audio-off hero reference, preserving the existing reference |
| `cargo xtask test-handheld compare --reference FILE --arm-run RUN` | Verify matching portable source inputs and compare every hero digest line exactly |
| `cargo xtask build-handheld` (CPU lab) | New release candidate from the existing engine graph, frozen source, metadata/features, separate symbols, shaders and ELF audit; initial ARM build passed |
| `cargo xtask test-handheld abi --candidate DIR` (CPU lab) | Verify exact candidate files and ARM version/usage/missing-data/wrong-format contracts; initial four cases passed |
| `cargo xtask test-handheld device-gles` (device lab) | Verify pinned device/runtime inputs and SD2, stage one owned run and check advertised ES/SSBO limits; correctly fails this driver's zero vertex-SSBO limit |
| `cargo xtask test-handheld device-gles --diagnostic-readonly` | Diagnose eight read-only vertex SSBOs without changing production capabilities; actual Mali shader link also rejects them |
| `cargo xtask test-handheld device-gles --vertex-textures` | Offscreen integer-data-texture prototype: eight vertex textures, exact bit/pixel readback and teardown; passed on Mali-G31; no product or presentation claim |
| `cargo xtask test-handheld device-app` (device lab) | Verify pinned native app/action/safe-quit handoff, actual launcher parent, absent firmware UI during an SD2 app, and native menu return; no graphics |
| `cargo xtask test-handheld device-platform` (device lab) | Read-only pinned-runtime, process/mount and child-only namespace inspection for scoped bridge prerequisites; no device files or presentation |
| `cargo xtask test-handheld bridge-vm --vfat --memory-scope --root RUN --vm-inputs RUN --seatd-candidate DIR` (cross lab) | Actual cgroup-v1 allocation, contained OOM and controller-SIGKILL recovery in both namespace routes; six cases on disposable ARM/FAT, 1 GiB/no swap |
| `cargo xtask test-handheld device-memory --reference PASSING_MEMORY_VM_RUN` (device lab) | Require matching passing VM receipts and exact source bytes before SSH; run small 48-MiB allocation/OOM cases on stock kernel, with owned SD2 receipts and no graphics |
| `cargo xtask test-handheld vertex-data-native` (native dev container) | Optional renderer feature's raw packing/bounds and actual Naga GLES writer tests |
| `cargo xtask test-handheld vertex-data-gpu` (native GPU dev container) | Exact integer vertex word readback through the real texture RenderAsset, row crossings, float/matrix/packed-light bits, length/bounds and same-allocation updates; no presentation/Mali claim |
| `cargo xtask test-handheld vertex-data-render [--level N]` (native dev container) | Freeze a native release candidate, run genuine ES 3.2 with zero requested storage on a private 640×480 display, audit logs and decode a primary-window capture; separate visual review required; no Mali claim |
| `cargo xtask test-handheld storage-render [--level N]` (native dev container) | Matching ordinary-storage native release/capture for comparing the optional renderer; no Mali claim |
| `cargo xtask test-handheld render-compare --reference RUN --candidate RUN` | Verify candidate/source/fixture/settings/log provenance and require exact decoded RGBA equality; records both renderer kinds, supports repeatability controls and never refreshes a reference |
| `cargo xtask build-handheld --vertex-data-textures` (cross container) | Explicit optional renderer cross-build; verify feature selection in metadata and executable receipts; freeze separately from the default reference |
| `cargo xtask build-handheld --vertex-data-textures --thin-lto` (cross container) | Compiler experiment: Thin LTO, one code-generation unit and optimization level 3; exact arguments/environment and optimization metadata are frozen with the candidate; ordinary builds keep their existing settings |
| `cargo xtask test-handheld deploy --candidate DIR` (device lab) | Stream a bounded candidate archive to verified SD2, reject unsafe entries/content drift, publish an immutable release and retain cleanup receipts; no execution |
| `cargo xtask test-handheld device-inventory --reference FINISHED_GAME_RUN` (container) | Read-only exact SD2 run/release inventory, including final result metadata; retrieve and hash-check metadata and independently confirm stable native-menu return on the same boot |
| `cargo xtask test-handheld device-data [--data-dir /game-data]` (device lab) | Freshly verify the complete committed Tier 0 fixture table/all 19 levels on a read-only source, exclude generated caches, stream a separate bounded data archive, then atomically publish/reuse one immutable SD2 gamedata dataset; no execution |
| `cargo xtask test-handheld build-probe` (cross lab) | Freeze a static Cortex-A53 libtest binary containing the exact integer-word GPU probe, matching source/licenses/symbols and recursive ELF audits; distinct from a game candidate |
| `cargo xtask test-handheld probe-abi --candidate DIR` (cross lab) | Start that probe under the pinned A53 userspace and discover exactly one intended test; no GPU initialized |
| `cargo xtask test-handheld device-vertex-data --candidate DIR` (device lab) | Check SSH first, verify ARM probe startup, stream/reuse an immutable SD2 release, then run only the exact offscreen wgpu/RenderAsset test with owned process/deadline and isolated SD2 caches; no window/input/presentation |
| `cargo xtask test-handheld surface-native [--software] [--x11]` (native dev container) | Minimal owned-display winit/wgpu ES 3.2: 48 FIFO presents, two window resizes and three exact upload/readback stages; private display, preserved raw bytes/PNGs and log/result audit; `--software` requires llvmpipe; `--x11` selects X11 on an owned Xwayland |
| `cargo xtask test-handheld build-surface` (cross lab) | Freeze the dev-only surface probe for Cortex-A53, with source, separate symbols/licenses and recursive ELF audit |
| `cargo xtask test-handheld surface-abi --candidate DIR` (cross lab) | Verify that distinct probe kind and its version/usage contracts on the pinned A53 runtime; no window/GPU initialized |
| `cargo xtask test-handheld bridge-vm --runtime-image --foreground --root RUN --vm-inputs RUN --seatd-candidate DIR` (cross lab) | Exact pinned muOS foreground helper around the actual headless ARM client, plus ten ownership/interruption cases on disposable guest OS fields; no physical frontend or Mali claim |
| `cargo xtask test-handheld bridge-vm --runtime-image --foreground --crusty-loader --vfat --root RUN --vm-inputs RUN --seatd-candidate DIR` (cross lab) | Real ARM Crusty EGL symbol interposition and OS Mali/SDL loading, with normal runtime/foreground files on a new FAT virtual SD2 disk; no GPU initialization or physical presentation |
| `cargo xtask test-handheld build-bridge-runtime --seatd-candidate DIR` (cross lab) | Freeze seven shared runtime helpers including the optional owned memory lease, native EGL cleanup adapter, verified private seatd, ISC/MIT licenses and source/ABI receipts as a distinct immutable candidate |
| `cargo xtask test-handheld bridge-vm --runtime-image --foreground --crusty-loader --vfat --root RUN --vm-inputs RUN --runtime-candidate DIR` (cross lab) | Execute that exact runtime candidate in six controller scenarios plus two deadline repetitions; new mount/network-capable candidates require all eight cases in both isolation routes. Disposable FAT SD2 is 1536 MiB for that doubled suite; guest RAM remains 1024 MiB/no swap. No GPU/physical frontend claim |
| `cargo xtask test-handheld verify-runtime --reference VM_RUN` (container) | Read-only independent source/candidate/receipt/log verification of the frozen controller run; does not execute it again |
| `cargo xtask test-handheld device-egl --candidate EGL_DIR --runtime-candidate RUNTIME_DIR` (device lab) | Check transport/platform/idle frontend before staging, run the frozen EGL window probe through the shared SD2 runtime and verify retrieved pixels/driver/cleanup/logs; physical scanout and later engine gates remain separate |
| `cargo xtask test-handheld device-surface --candidate SURFACE_DIR --runtime-candidate RUNTIME_DIR` (device lab) | Same SD2 staging/cleanup, with an explicitly selected X11 winit/wgpu GLES surface; verify actual window system, Mali identity, all resize/readback stages and teardown; requires rebuilt X11-capable candidates |
| `cargo xtask test-handheld bridge-vm --vfat --root RUN --vm-inputs RUN --seatd-candidate DIR --software-candidate DIR [--level N]` (cross lab) | Execute the frozen ARM EGL, winit/wgpu, integer-word probe or zero-storage game candidate with pinned software Mesa and FAT virtual SD2; the game uses complete read-only fixtures and a frame-180 capture, with sampled PSS/RSS/HWM evidence; never a production/device graphics lane |
| `cargo xtask handheld-image --image IMAGE [--partition N]` (lab container) | Hash/inspect a GPT image; optionally extract an ext rootfs with `debugfs`, without kernel/loop mounts |
| `cargo xtask handheld-index --root DIR --kind runtime-rootfs --origin SOURCE --version VERSION` (lab container) | Index an extracted filesystem, preserving guest symlinks; use `development-sysroot` for SDKs |

The `owned-memory-limit-v1` runtime capability accepts an optional, typed
`memory_limit_bytes` request (page aligned, 16–650 MiB). Its outer controller,
mount/network guardian and independent lease watchers stay outside the limited
worker/display/application subtree. A private mount-namespace watcher creates
one exclusive cgroup-v1 child of its current memory group, verifies memory and
combined-swap ceilings plus zero swappiness, and passes a verified directory FD.
Only the worker writes its own PID to that group. EOF handles controller death;
cleanup waits for owned processes, removes the child and normally unmounts both
private views. It never changes ancestor limits, migrates existing applications,
uses global cache drops or disables the OOM killer. Refuse `panic_on_oom=2`.

An initially unbound controller can retain its unlimited root registration in
`/proc/self/cgroup` after unmount; this is visible kernel metadata, not a retained
limited group or mount. Receipts distinguish that registration from task
migration and verify unchanged parent controls. First-touch page charging and
unaccounted driver allocations mean the ceiling is **containment**, not proof
of the 650-MiB complete-stack budget. See the kernel's
[v4.9 memory-controller documentation](https://raw.githubusercontent.com/torvalds/linux/v4.9/Documentation/cgroup-v1/memory.txt).
ARM/FAT prerequisite `20261017T201210Z-bridge-vm-0d1f2535e017` passes all six
cases. Physical stock-kernel prerequisite
`20261017T201353Z-device-memory-c799b5c49d63` passes normal allocation and
contained OOM, both with complete cleanup and unchanged parent limits. The
combined-swap failure counter, rather than the memory-only counter, records
these equal-ceiling OOMs. New runtime controller suites require a real 256-MiB
lease and retrieved join/limit/cleanup evidence in all sixteen scenarios.

`device-data` has a separate 4,096-file / 8-GiB data contract and 512-MiB
individual-file ceiling. Ordinary executable candidate deployments remain
limited to 1,024 files / 1 GiB. Fixture manifests include SHA-1 (the committed
disc-data contract), SHA-256, sizes, exact format metadata and records marked
non-executable. The framed wire header is bounded at 2 MiB and sent over stdin; the large
manifest is never embedded in an SSH command-line argument. Incoming files
stay under one unique SD2 lab run; verified complete data is published at
`/mnt/sdcard/rerac/gamedata/datasets/sha256-<manifest-digest>/`. An existing
dataset is reused only after all bytes and its receipt match; changed content
is preserved and rejected. Keep its shared dependency receipt when cleaning
upload runs. Automated game workers must bind the dataset read-only. This lane
has been implemented; execution evidence is recorded separately after a run.

For an interrupted large stream, preserve its host archive and original failed
SD2 run. Prepare a separate stage with container `cargo xtask test-handheld
device-data-stage --resume-from ORIGINAL_DATA_RUN`. This revalidates complete
fixtures and the preserved archive; the returned stage is not a dataset.
Run `python3 tools/handheld/src/rsync_data.py STAGE_RUN` on the **host** for
file-transfer orchestration with the already-installed rsync/SSH/sshpass tools.
No host build/test or dependency installation occurs. Its remote wrapper
verifies real SD2, exact ownership manifest and destination on every attempt;
append-verify resumes the one declared mutable partial archive. Separate logs
record retries. After transfer passes, container `cargo xtask test-handheld
device-data --resume-from ORIGINAL_DATA_RUN --staged-archive-run STAGE_RUN_ID`
decodes a complete local SD2 archive into a new owned incoming run and verifies
every file/full archive hash before publication. Preserve the stage and failed
runs until exact inventories are retrieved; clean only their manifest paths.

The software game lane defaults to four A53s and **1 GiB with no swap**. It
requires the exact `rc-engine/vertex-data-textures` candidate and complete
read-only `/game-data` fixtures. Settings, cards and engine caches are disabled;
ordinary outputs remain on virtual SD2. It retains the complete scene, Original
settings, 640×480 output and frame 180. Memory evidence includes sampled worker
PSS/RSS, client HWM, anonymous/file-backed pages, thread counts and guest free
memory. Sampling is independent of client log draining and deadlines; samples
can be delayed by kernel reclaim and peaks can miss transients.

After a capacity failure, `--software-diagnostic-memory-mib 2048` can isolate
graphics correctness from software-driver memory pressure. It is restricted to
the software **game** lane. Both `vm-command.json` and `memory-contract.json`
label the larger-memory run as diagnostic and ineligible for the 1-GiB gate.
Graphics success does not establish the complete 650-MiB stack budget, Mali
memory use, transition behavior or handheld feasibility. Default runs retain
the original capacity gate; neither lane permits swap.

After observed allocator retention, `--software-malloc-arena-max 2` selects an
explicit **game-child-only** glibc arena experiment. RAM, no-swap, complete scene,
quality, unlimited uploads and frame 180 stay unchanged; defaults retain the
untuned control. Ambient `MALLOC_*` and `GLIBC_TUNABLES` are cleared in either
case. `allocator-policy.json`, the fixture/child environment and actual target
loader `--list-tunables` output record the setting; absence of the expected
loader value rejects the experiment. This is not a production/performance
recommendation. The [glibc 2.38 manual source](https://raw.githubusercontent.com/bminor/glibc/glibc-2.38/manual/tunables.texi)
documents the arena limit and its environment-variable equivalent. Validate
memory, rendering, transitions and actual device timing before adopting it.

Native full-scene software controls use `vertex-data-render --software` or
`storage-render --software`, optionally reusing an immutable `--candidate`.
They keep the complete level, quality and frame-180 capture; the owned display
and game use llvmpipe. The log must identify an actual llvmpipe game adapter.
The explicit software deadline is 1200 seconds; normal native runs retain 300.
The request/environment receipt records the mode and software-driver variables.
Default controls clear ambient `LIBGL_*`/`GALLIUM_*` overrides. This uses the
native container's Mesa/LLVM, distinct from the pinned ARM SDK software stack;
success does not isolate architecture alone or establish Mali compatibility,
target memory or performance. Full log/image/visual review still applies.

Full native software controls **pass**: texture
`20261017T172807Z-vertex-data-render-5c6c22171869`, storage
`20261017T173125Z-storage-render-844ab216db1a`. Both use actual llvmpipe LLVM
21.1.8 / Mesa 25.3.6, complete 640×480/frame-180 Novalis scenes and clean log
audits. Reviewed PNG SHA-256 for both:
`32a064900fb970c12b6c69c92a8fb4aa99434f84e7364fe3d98c97f89603aa02`.
Strict decoded comparison passes with zero changed pixels,
`20261017T173239Z-render-compare-d9d616647c26`. This is a separate software
reference from Radeon and not an ARM frame. Harness passes all 142 cases under
`20261017T172741Z-harness-b726402ea85b`.

ARM two-arena run `20261017T170638Z-bridge-vm-c5087712d852` is terminal: verified
loader arena_max=2, all 95 active pipelines ready, but client timeout at 1200
seconds after 16 main updates, no capture. No kernel OOM; peak sampled worker
PSS 895,804 KiB / client HWM 866,344 KiB. Client kill was controller-forced;
stdout EOF, nonforced clean Weston/seatd exits and SD2/root unmounts are recorded.
It is a failed game run, not a memory/graphics pass. The version difference from
ARM Mesa 22.3.6/LLVM 15 means the native control does not isolate architecture
alone. Preserve all earlier failures and the unchanged complete-scene gate.

To compare against the ARM lab's older software stack, prepare a separate
native prefix in the pinned cross container:

```sh
cargo xtask test-handheld native-software-prepare
```

This matches the SDK's exact Mesa/LLVM Debian package versions on amd64, using
the same signed snapshot. APT config, status, lists, downloads and extraction
stay inside the new evidence run; no packages are installed. Retained package
hashes, signed-index hashes, ELF inspection and copyright files accompany
`native-software/runtime.json`. The prefix excludes the native container's C/C++
runtime libraries. In the native dev container, pass
`--software --software-runtime work/handheld/PREPARE_RUN/native-software`
to a full-game renderer lane, optionally reusing its frozen `--candidate`.
Only the game client selects that prefix; the compositor keeps its usual native
libraries. Checks reject changed files, path escapes, wrong architecture/core
overrides, and logs that fail to identify the expected Mesa/llvmpipe LLVM
versions. This remains a native software diagnostic, never a target runtime,
Mali result, or memory/performance acceptance.

Version-matched prefix preparation passed in
`20261017T174247Z-native-software-prepare-3e51391d7229`. Native full-scene
texture/storage controls `20261017T174447Z-vertex-data-render-73ee2836fec5`
and `20261017T174851Z-storage-render-f9f9a25b88b9` both passed with actual
Mesa 22.3.6 / LLVM 15.0.6, clean logs and visually reviewed 640×480/frame-180
Novalis captures. Strict comparison
`20261017T175115Z-render-compare-30ebf7d438e3` found zero differing pixels;
both PNG SHA-256 values are
`b337d2b9023bb849f2075bbcb48a2acd45f896f27fc9e16a12d3115f7e3e5845`.
This separates a universal older-stack rendering failure from the unresolved
ARM case; memory pressure, ISA, emulation and target userspace still differ.

For native allocation attribution, add `--profile-allocations` to
`vertex-data-render` or `storage-render`, optionally with a frozen `--candidate`
and `--sync-pipelines`. Install `heaptrack` only inside the development container
(`dnf install --setopt=install_weak_deps=False heaptrack`); the current tool is
1.5.0-9.fc43. This mode launches only the owned game under the profiler on the
private validation display, retains the full frame-180 scene, and records
tool/package/hash provenance. It never attaches to an existing process or
downloads debug information. Keep `allocations.*`, `allocation-peaks.txt`,
`peak-stacks.txt` and `allocation-analysis.json` together. The unmerged report
keeps per-stack peaks separate; `peak-stacks.txt` attributes requested heap
bytes at the global peak. Do not sum independent per-stack peaks as a concurrent
total or treat profiler overhead/heap requests as total RSS, target memory or
performance. The capture/log/visual checks still apply.

`--default-slab-nodes` restores upstream's 131,072 metadata-node capacity for a
native diagnostic, retaining the zero-storage path and full scene. Normal
texture runs use 16,384; ordinary storage rendering keeps upstream defaults.
`RC_RENDER_DIAG=1` logs current mesh slab count and GPU buffer capacity whenever
they change. Compare both CPU bookkeeping and GPU capacity before claiming a
total-memory improvement. Slab capacity excludes retired/staging buffers,
textures and opaque driver allocations; it is not total GPU memory.

Same-candidate Novalis control `20261017T165519Z-vertex-data-render-01f441fc9b26`
and upstream-node replay `20261017T165716Z-vertex-data-render-e89489702102` both
pass, with exact reference PNG bytes, 11 current mesh slabs and 36,627,512 GPU
buffer bytes. The latter retains `slab-capacity-comparison.json`. This establishes
no mesh-buffer capacity increase in this scene, not total GPU memory or all-level
coverage. The earlier profiler's CPU bookkeeping saving remains a separate
observation.

Measured Novalis profiles: baseline `20261017T155224Z-vertex-data-render-4ae9d3f6d6df`,
bounded slab metadata `20261017T161723Z-vertex-data-render-437e0e9a8b8e`, and lazy
hidden canvases `20261017T164006Z-vertex-data-render-615e8af81e96`. All have the
same complete reference PNG. At their global heap peaks, slab metadata falls
from 48 to 9.5 MiB and canvas creation from 27,265,880 to 2,432 bytes. Final total
requested heap peak is 641,006,896 bytes; other categories and peak timing vary.
Preserve `canvas-comparison.json` with the traces. Slab GPU buffer capacity and
ARM total memory remain separate checks. Stack exports can exceed 800 MiB;
process them incrementally instead of retaining multiple decoded copies.

Profile 163253 failed in a heaptrack/loader lock cycle during ALSA/PipeWire
initialization; debugger stacks and its owned-client interruption receipt are
retained. Its partial heap trace is not accepted. The same frozen candidate
passed without profiling. `RC_AUDIO=0` now skips Bevy output-device initialization
as well as game sound loading; the subsequent full profile above passes.

Non-test image/index operations may also be invoked with
`python3 -B tools/handheld/src/main.py image ...` or `index ...` inside the lab.
The index operation accepts `--inventory PATH` to record comparison with a device
inventory. Tests always run through `cargo xtask test-*`.

Runtime assembly is `python3 -B tools/handheld/src/main.py runtime --base-index
PATH --inventory PATH` inside the lab. It preserves the original image tree and
creates a separate copy. Only `/etc/os-release` may be adapted, and only when its
exact bytes can be recovered from the observed inventory and verified against
the collected hash. A driver/library mismatch fails instead of being patched.

Every invocation writes a new `work/handheld/<UTC>-<lane>-<id>/` containing source
revision/dirty state and current source hashes, the profile snapshot, artifacts,
and `result.json`. No ordinary run overwrites evidence. Failed SSH and failed
fixture checks also leave explicit failure results. Passwords are supplied via
`RC_HANDHELD_PASSWORD` (public muOS default `root` when unset), never logged.
`RC_HANDHELD_HOST` overrides the documented LAN address. SSH commands are bounded;
no persistent connection is opened, and inventory performs no input injection.

Device writes use **SD2 only**, under `/mnt/sdcard/rerac/lab/runs/<run-id>/` and
verified immutable `/mnt/sdcard/rerac/lab/releases/sha256-<manifest-digest>/`.
The device executor rejects absent, read-only, non-executable or unexpected SD2
mounts and symlink output paths. Each retained run has a manifest, inventory,
binary and logs, with a matching host evidence path. Automated data/settings/cards
stay separate from user data. Follow the full
[storage and cleanup policy](../../docs/workflows/handheld.md#device-storage-and-cleanup).
Installed OS/PortMaster inputs are read in place; fetch-runtime copies them only
to host evidence and can resume an earlier partial transfer into a new run.

The scoped foreground adapter also implements the fixed OS foreground protocol;
only its existing muOS fields are updated outside SD2 and restored afterward.
All ordinary snapshots, logs and receipts still use the owned SD2 run. The
[storage policy](../../docs/workflows/handheld.md#device-storage-and-cleanup)
documents this necessary protocol exception and its current VM-only validation.

The profile `.devcontainer/handheld/target.json` distinguishes earlier documented
observations from acquired pins. A pin contains `path`, `sha256`, `origin` and
`version`. Rootfs/sysroot pins reference complete tree indexes; device inventory
and baseline pins reference their respective JSON reports. Paths may be relative
to the checkout or absolute container paths. Keep private images/assets under
ignored storage; the tracked profile contains their fingerprints/provenance only.

## Isolated build image

Run from the host checkout:

```sh
podman build -t localhost/rerac-handheld:bringup-2601.0 \
  -f .devcontainer/handheld/Dockerfile .devcontainer/handheld
RERAC_HANDHELD_FIRMWARE_IMAGE=/absolute/path/to/candidate.img \
  bash .devcontainer/handheld/start.sh
podman exec rerac-handheld cargo xtask test-handheld harness
podman exec rerac-handheld cargo xtask handheld-image --image /input/firmware.img
```

Only after inspecting the partition list, select the rootfs partition for
extraction. The helper creates a new output directory, preserves sparse zero
regions, and never opens the original writable. Inspect `debugfs.log` and the
extracted build/identity files, then compare the index with the device inventory.
An image's name or version label is insufficient evidence.

The builder pins its Rust base digest and Debian snapshot timestamp. Its GNU
cross tools target A53, its SDK contains only downloaded ARM64/all packages, and
its pkg-config wrapper excludes host search paths. Debian 12/glibc 2.36 is a
compatible-build candidate, **not** the muOS runtime. Audit all shipped ELF and
symbol requirements against the actual target before accepting a binary.
Target graphics libraries come from the handheld; do not ship the SDK's Mesa.

`rerac-handheld` uses independent `rerac-handheld-cargo` and
`rerac-handheld-target` volumes. The helper refuses to replace a container or
reuse one attached to another image/checkout. It mounts game data and the optional
firmware image read-only. `RERAC_HANDHELD_CONTAINER`, `RERAC_HANDHELD_IMAGE` and
`RERAC_GAME_DATA` are explicit overrides. It does not change `rerac-dev`,
`rerac-play`, installed games or memory cards. Serialize Cargo workloads.

For CPU execution, create another named lab using
`RERAC_HANDHELD_SOURCE_READONLY=1` and `RERAC_HANDHELD_ROOTFS=/absolute/path/to/runtime-rootfs`.
The checkout, `/runtime` and `/game-data` must be read-only mounts; only the new
evidence directory and target/Cargo volumes are writable. The runner binds
product sources, fixtures and a unique temporary directory into the guest, uses
explicit `qemu-aarch64 -cpu cortex-a53`, and translates guest child exec through
PRoot. This is target **userspace on the host kernel**, not an H700/kernel test.
The Dockerfile now pins PRoot 5.5's upstream static host binary by SHA-256;
the initial Debian PRoot 5.1 run exposed cache-filesystem failures and is retained
as failed evidence. The identical six-case cache executable passed with 5.5;
the complete suite rerun is recorded in the plan. Keep image variants explicit.
`start.sh` records the actual image ID in `RERAC_HANDHELD_IMAGE_ID` for new
containers. For an older existing container, supply its inspected image ID with
`podman exec -e RERAC_HANDHELD_IMAGE_ID=...` when building; do not replace it.

The CPU suite currently covers four portable library test binaries, six fixture
targets (`formats`, `data`, `movies`, `ui`, `world`, plus the hero digest scenario).
It audits every selected ELF against the actual runtime's recursive dependency
and named symbol-version providers. A missing provider/version, fixture skip,
zero tests, timeout or unsupported embedded search path fails. Engine/plugin
runtime loads still need the engine and device probes.

The release-build/ABI and offscreen device-probe entry points have been exercised.
The integer vertex-data renderer is wired through all nine storage materials;
native actual-game validation is in progress. Package/VM lanes and PortMaster launch
integration still need implementation and execution. Unknown lane names fail argument parsing; no `all`
command silently passes a subset. A synthetic harness pass, successful image
extraction or desktop rendering never establishes a game run on the handheld.

Streaming deployment is covered by the synthetic harness but has not yet been
run on hardware. It uses `/mnt/sdcard/rerac/lab/runs/<run-id>/incoming/` until
all file hashes and the compressed stream match, then renames the directory to
`/mnt/sdcard/rerac/lab/releases/sha256-<file-manifest-digest>/`. An interrupted
upload stays within its manifested run. A complete matching release is verified
and reused; a damaged or unexpected existing release fails without overwrite.
Payloads are bounded to one GiB and the SSH receiver to 20 minutes. The original
small offscreen probe transport remains separately bounded to four MiB/90 seconds.

Native captures clear inherited `RC_*`, `WGPU_*` and `MESA_*` switches and record
the controlled workload. `--no-sway` and `--keep-storage` explicitly create
diagnostic runs: the first isolates foliage animation; the second retains actual
supported storage limits to isolate Bevy's mesh path. Neither substitutes for
ordinary zero-storage acceptance. The initial strict comparison exposed localized
foliage differences: these alpha-tested draws also blend while writing depth,
so Bevy's resource-ID bin order changed pixels across the two mesh paths.
Alpha-mask batches now use a common first-scene-entity order, keeping instancing
and each draw's pipeline state. Full Novalis strict comparison passed with zero
changed pixels under `20261017T085600Z-render-compare-590b2ae8f212`. Earlier
failures remain intact. This is native evidence, not Mali presentation acceptance.
Final default-order Gemlik comparison also passed with zero changed pixels under
`20261017T090047Z-render-compare-78d4870d5215`. The updated optional ARM candidate
`20261017T090203Z-build-a188283932fa/candidate` built and passed all four A53
startup/ABI cases; it has not rendered on hardware. Latest synthetic harness:
69 passing cases under `20261017T090048Z-harness-a28b42c807ee`.

Use `--candidate EXISTING_RUN/candidate` with a native renderer lane to replay
that exact verified binary/assets. The replay's `candidate-origin.json` pins the
original manifest/source/profile; its new source archive records orchestration,
not a fabricated rebuild. Comparison verifies the original product inputs and
requires staged shader hashes to match those inputs. `--omit shrubs|ties|billboards`
and `--legacy-alpha` use existing engine switches for material/order diagnosis;
these are never ordinary scene acceptance. Failed comparisons retain ordinary
and amplified difference maps.
`--no-stable-mask` restores the former resource-ID order for diagnosis;
`--trace-mask` records frame-180 batch/instance order. Normal captures use the
same canonical batch order as the game.

The GPU probe now renders its 8,192 returned words into a modest 128×64 integer
target while retaining a 2,048-wide source texture crossing a row boundary. Its
native two-dimensional readback passed. The ARM build and exact discovery passed;
hardware execution remains unverified because SSH preflight is refused. The
hardware lane rejects zero tests, missing success markers, wrong GLES/GPU,
shader/device errors, changed releases and game candidates. It never runs the
stock Westonpack wrapper or opens a window.

The dev-only `surface/` workspace crate pins the same winit 0.30.13 and wgpu
29.0.4, using the root Naga/HAL patches and the game's owned-display instance
setup. Product crates do not depend on it. It requests zero storage buffers,
requires an advertised sRGB surface and FIFO, changes the window
640×480 → 320×240 → 640×480, and submits/presents 16 frames at each size.
Each stage changes a padded/nonzero-offset integer texture upload and verifies
all 4,096 offscreen RGBA pixels. The host independently rechecks preserved raw
bytes and exports 64×64 PNGs for review. Reports require every stage, actual ES
3.2, the final teardown marker and clean logs; the process has a 30-second
deadline and the native supervisor a 60-second deadline.

Final native GPU pass: `20261017T091535Z-surface-native-1a02eea14869`.
Software llvmpipe pass with visually reviewed readbacks:
`20261017T091230Z-surface-native-b4d3273bba15`. ARM build:
`20261017T091340Z-build-surface-162d0209f0dc`; target-loader/version/usage pass:
`20261017T091501Z-surface-abi-48ad4a9ef2f8`. The 11,252,008-byte ARM probe is a
separate candidate kind, not the game; `deploy` can stage it without execution.
Only the new workspace package and one already-locked optional wasm edge were
added to Cargo.lock; no dependency version changed. Latest synthetic harness:
76 cases passed under `20261017T092418Z-harness-5214b0a961a5`, including refusal
to overwrite an already exported GPU image.
These results prove the stated native surface calls and offscreen pixels,
not physical scanout, the handheld bridge, Bevy materials, controls/audio or
performance. The ARM surface probe has not opened a window; it must run through
the scoped bridge once device prerequisites are verified. No stock Westonpack
wrapper or unscoped device launch is provided.

The production platform helpers now live in
`crates/rc-engine/handheld/{namespaces,weston}.py`. They use fresh child-only
namespaces and private mount propagation. Capable kernels use mount/PID/network/
IPC isolation and an owned PID-1. Kernels without PID/IPC namespaces select
mount/network isolation with a guardian and worker, both owned subreapers.
The guardian handles controller death and adopts detached descendants; bounded
cleanup signals only unreaped direct children. Only the verified PID-1 route
uses namespace-wide signals. See the Linux
[subreaper](https://man7.org/linux/man-pages/man2/PR_SET_CHILD_SUBREAPER.2const.html)
and [parent-death signal](https://man7.org/linux/man-pages/man2/PR_SET_PDEATHSIG.2const.html)
contracts. Ordinary temporary payloads stay in the owned run directory
(SD2 on hardware). A 4 MiB scoped tmpfs supplies X11/Wayland/seatd sockets and
shared memory, because the observed SD2 vfat cannot store Unix sockets. Existing
`/run` inputs remain visible through read-only cloned mounts; the bundled
seatd's fixed `/run/seatd.sock` is private. No global process-name kills, fallback
DRM nodes, system library replacement or stock `westonwrap.sh` execution.

Use `.devcontainer/handheld/bridge-lab.sh` for the separate rootless namespace
lab. It has a read-only root/source/runtime, no network or device passthrough,
and SYS_ADMIN confined to Podman's user namespace. It never replaces the user's
play or native development containers. Run the real six-case lifecycle contract:

```sh
podman exec -e RERAC_NAMESPACE_LAB=1 rerac-handheld-bridge-lab \
  cargo xtask test-handheld bridge-scope
podman exec -e RERAC_NAMESPACE_LAB=1 rerac-handheld-bridge-lab \
  cargo xtask test-handheld bridge-abi --root work/handheld/FETCH_RUNTIME_RUN
podman exec -e RERAC_NAMESPACE_LAB=1 rerac-handheld-bridge-lab \
  cargo xtask test-handheld bridge-start --root work/handheld/FETCH_RUNTIME_RUN
```

Each runtime test extracts the exact hash-pinned squashfs into a new evidence
run. The installed `wp_weston` reports **13.0.90**, despite its `libweston-14`
directory; Xwayland reports 21.1.0 and seatd 0.8.0. ARM CLI startup passed under
`20261017T094231Z-bridge-abi-9c9932a04270`. The real ARM Xlib client has connected,
mapped, resized and disconnected successfully under user-mode emulation, but
the full lane correctly fails on a seat-library linked-list assertion during
shutdown. Builtin and separate private seatd failures are preserved, including
`20261017T101023Z-bridge-start-8ca684f3acc9`. Do not accept a passing client as
clean runtime lifecycle evidence.

The initial SDK omitted already-installed `Architecture: all` X11 protocol
headers. The Docker recipe now explicitly downloads `x11proto-dev=2022.1-1`
before SDK extraction. The preserved image has not been rebuilt: current Xlib
probe builds use a new per-run overlay containing only that image's recorded
all-architecture headers, with hashes/package receipts. ARM headers/libraries
and the original SDK remain intact.

The generic system-mode diagnostic avoids PRoot syscall translation:

```sh
podman exec rerac-handheld-device cargo xtask test-handheld vm-prepare
podman exec rerac-handheld-device cargo xtask test-handheld bridge-vm \
  --root work/handheld/FETCH_RUNTIME_RUN --vm-inputs work/handheld/VM_PREPARE_RUN
```

`vm-prepare` pins Debian's versioned 20230607+deb12u15 ARM64 installer kernel and
initrd and the matching 6.1.176-1 kernel package using official SHA-256 metadata.
It extracts only the required module dependency closure into an initrd overlay,
and populates a new sparse ext4 image from the verified muOS tree. No package
post-install scripts or firmware board-init scripts run. `bridge-vm` verifies
those inputs, uses a new qcow2 disk overlay and boots QEMU `virt` with four
Cortex-A53 CPUs, 1 GiB RAM, no network/GPU/host devices and a writable 9p share
limited to its new run. Serial and userspace logs are retained. It requires
the client and both servers to finish cleanly. This is generic-kernel ARM
userspace/protocol evidence, never H700/stock-kernel/Mali or full package
acceptance. The first boot `20261017T101642Z-bridge-vm-74f6715ba87d` intentionally
remains failed: the network-installer initrd lacked disk/9p modules; subsequent
inputs include the exact matching module package.

`device-platform` exercises production namespace/worker entry in a bounded fresh
child and validates its explicit isolation receipt. It requires either PID-1
with all four changed namespace identities or the owned subreaper/guardian
route with changed mount/network identities. It creates no device files and
does not start a bridge.

Before adaptation, stock-kernel check
`20261017T180924Z-device-platform-bb2d85d5af19` failed the old prerequisite:
muOS 2601.0's 4.9.170 kernel exposes mount/network
namespaces but no PID/IPC namespaces (`CONFIG_PID_NS` is disabled). Missing
links now produce structured `namespace_errors` alongside the remaining report,
rather than losing the inspection to an exception. SSH/inventory passed after
reconnection; this is a runtime adaptation requirement. Do not bypass the old
PID-1 checks: its broad namespace cleanup is unsafe without that isolation.
The new runtime implements the guardian/subreaper route and records
`mount-net-lifecycle-v1`. Its ARM/FAT lifecycle suite must pass both routes,
including independent controller-death and repeated deadline cases, before
device execution. The old PID-1 route stays guarded. No device files were
created by these checks.
Synthetic harness tests run in the ordinary development/cross container, whose
temporary filesystem has enough room for the deployment reserve checks; the
namespace lab deliberately has a small 64 MiB outer `/tmp`.

The exact device prerequisite wrapper plus all six lifecycle cases now pass
under `20261017T102843Z-bridge-scope-6257ce07c031`. This includes private `/run`,
Wayland/X11/shm, untouched caller namespaces/mounts, a retained unrelated process
and socket, normal/nonzero/exec-failure/TERM/parent-KILL/deadline cleanup, and
reaping detached descendants. It is a real native-kernel test, separate from
the synthetic harness.

The complete generic VM inputs are
`20261017T102114Z-vm-prepare-3b56e186104b`. The immutable base image and every
boot/module input are checked before use; `vm-prepare --reference EXISTING_RUN`
reuses verified downloads and a sparse/reflink base copy in a new evidence run.
The original bundled daemon also asserts in the full ARM guest:
`20261017T102132Z-bridge-vm-f035290d67c8`. Disassembly shows `client_destroy`
removing the client-list link before `seat_remove_client` removes the same link
again. This confirms a bundled daemon defect independently of PRoot. The same
guest's Weston and Xlib client exit zero.

`build-seatd` builds an **unmodified private upstream 0.8.0 daemon** from release
commit `3e9ef69f14f630a719dd464f3c90a7932f1c8296`, archive SHA-256
`5c77f8b7c4cea65197ea734217ebd3d7304ff550a6e8eb837c0417bcf892e17a`.
It retains source, MIT license, equivalent Meson server source list, exact
compiler command, ELF closure, target-loader version output and three passing
upstream A53 linked-list/connection/poller tests. No installed file or bundled
library is changed. Candidate:
`20261017T102530Z-build-seatd-01b12aa74dd9/candidate`, 179,600-byte
`seatd.aarch64`, SHA-256
`0ace87d953fd6737c74c0bc938844cd6a9e03946682d9e3e8ab4f97ea2764361`.

```sh
podman exec rerac-handheld-device cargo xtask test-handheld build-seatd
podman exec rerac-handheld-device cargo xtask test-handheld bridge-vm \
  --root work/handheld/FETCH_RUNTIME_RUN --vm-inputs work/handheld/VM_PREPARE_RUN \
  --seatd-candidate work/handheld/BUILD_SEATD_RUN/candidate
```

That combination **passed** under
`20261017T102710Z-bridge-vm-0300d9eac53f`: real four-core A53/1 GiB receipts,
Xlib map/resize/sync/disconnect, Weston/seatd exits zero without forced signals,
empty IPC after teardown and clean guest unmount/poweroff. Full logs were
reviewed. Only the exact known Xwayland software-glamor fallback and exact
disconnect diagnostics after the explicit stop marker are classified as
expected; assertions and other errors still fail. Earlier incomplete boots,
version-contract failure and initial strict post-stop log rejection are retained.
This remains a headless protocol/lifecycle result, with no GPU, physical
presentation, input-device or complete PortMaster package claim. Latest synthetic
harness passed 86 tests under `20261017T102904Z-harness-e36e9a640846`.
Final fixture-path guard cleanup retained all 86 passing cases under
`20261017T103108Z-harness-7e8df110806c`; all eight repository guards passed under
`20261017T103054Z-repo-guards-8a2c9de23f36`. All owned batch processes are terminal.

`bridge-vm --runtime-image` exercises the production read-only SquashFS adapter
in `crates/rc-engine/handheld/squashfs.py`. Use module inputs from
`20261017T103552Z-vm-prepare-a745e375b60a`, or prepare new inputs with the current
recipe. The module overlay adds only the matching loop/SquashFS dependency
closures; original kernel/runtime inputs are retained.

```sh
podman exec rerac-handheld-device cargo xtask test-handheld bridge-vm \
  --runtime-image --root work/handheld/FETCH_RUNTIME_RUN \
  --vm-inputs work/handheld/VM_PREPARE_RUN \
  --seatd-candidate work/handheld/BUILD_SEATD_RUN/candidate
```

The controller copies the pinned archive into `owned/runtime.squashfs`, verifies
the open descriptor's bytes and unique regular-file inode, then leases a
read-only loop device. It uses SET_FD/SET_STATUS64 supported by Linux 4.9.
A detached watcher is forked and acknowledged **before** SET_FD, holds the
image/device descriptors, and watches a close-on-exec pipe. It checks the backing
device/inode before CLR_FD, never clears enumerated/unrelated devices, closes
other inherited descriptors and records cleanup. This covers controller death
in the gap before AUTOCLEAR. Always create leases in the outer controller, use
a unique run-owned copy, and launch the namespace worker with closed descriptors
and a parent-death signal. Do not lease the shared installed archive or call
the lease from PID-1. `vm_controller.py` shows the supervised integration.
The mount itself requires fresh mount/PID identities, verified read-only/
autoclear device identity and an empty owned absolute directory.

Final pass: `20261017T104336Z-bridge-vm-f42a0cbb6431`. It checks EROFS write
rejection, filesystem flags, actual ARM Xlib/Weston/seatd clean lifecycle,
SIGKILL before AUTOCLEAR (actual flags 1), SIGKILL after it (flags 5), a body
exception and controller SIGKILL while a child holds the image mounted.
Watchers/worker/init are reaped, loop/mount state returns to baseline and
another mounted runtime retains its exact binary hash. Guest unmount/poweroff
and strict log audit pass. Smaller passes `20261017T103815Z-bridge-vm-73fab7bdbe96`
and `20261017T104135Z-bridge-vm-ed66dda7ca76` remain preserved. These are actual
generic 6.1 ARM kernel tests, not stock 4.9/Mali/physical display acceptance.
No host loop device is exposed to QEMU. Copies, receipts and fault-case logs
stay under the evidence run; hardware equivalents must use the owned SD2 run.

Final checks: 92 synthetic cases `20261017T104611Z-harness-b338b897791e`, actual
namespace/prerequisite contract `20261017T104658Z-bridge-scope-785ed857101f`,
eight repository guards `20261017T104741Z-repo-guards-d2268ded7c41`.
Device inspection now includes filesystem/loop availability and bounded read-only
foreground metadata; latest retry `20261017T104554Z-device-platform-8863251d46d3`
still refused SSH before writes. Full foreground/PortMaster and graphics probes
remain required.

The standalone C `probes/egl_window.c` is the first planned windowed graphics
probe, separate from the Rust winit/wgpu probe and the offscreen capability test:

```sh
podman exec rerac-dev cargo xtask test-handheld egl-native
podman exec rerac-dev cargo xtask test-handheld egl-native --software
podman exec rerac-dev cargo xtask test-handheld egl-fault
podman exec rerac-handheld-device cargo xtask test-handheld build-egl
podman exec rerac-handheld-device cargo xtask test-handheld egl-abi \
  --candidate work/handheld/BUILD_EGL_RUN/candidate
```

Cross builds require the inspected `RERAC_HANDHELD_IMAGE_ID`, as other build
lanes do. The probe binds the GLES API explicitly, requests/queries ES 3.2,
creates a genuine 640×480 single-sample/back-buffered X11/EGL window, requests
advertised swap interval 1 and changes a triangle color through 16 checked
swaps. It verifies every one of 307,200 RGBA pixels. The host independently
checks row intersections, saves a vertically corrected PNG and rejects missing,
partial, altered or overwritten evidence. The readback precedes the final swap,
because post-swap buffer contents need not be preserved; it is not physical
scanout evidence. GL/EGL/X11 teardown must finish before a success report/marker.
The C alarm is 20 seconds and the native supervisor is bounded to 45 seconds.

Native Radeon 760M pass: `20261017T110902Z-egl-native-276c2b7d7b5a`.
Actual llvmpipe pass: `20261017T110850Z-egl-native-f6a67d8fac97`. Both images were
visually reviewed. The worker uses an owned abstract socket passed to Xwayland,
preserving the dev container's read-only host X11 mount. Hardware uses GL Weston
and GLES glamor; software uses pixman/SHM with GLX disabled to avoid unintended
AMD probing. Background helpers are adopted/reaped by the owned controller.
All logs are audited. Xwayland 24.1.13 and its new dependencies were installed
only in rerac-dev; no existing graphics packages were upgraded. The Dockerfile
now includes Xwayland; each run retains compiler/graphics package/library receipts.

`egl-fault` deliberately compiles an invalid shader and must return the distinct
status 4 after clean teardown, with no positive report/readback. It passed under
`20261017T110751Z-egl-fault-568b3d5e878b`. Only its exact client shader diagnostics
are classified as expected; errors in other components still fail. This lane
proves rejection, not graphics acceptance. Initial read-only socket failure
`20261017T105904Z-egl-native-9db8aa33ba46` and software-stack initialization
failures `20261017T110308Z-egl-native-3bfec0c44795` /
`20261017T110424Z-egl-native-49f3667e2c50` remain frozen.

ARM candidate `20261017T110911Z-build-egl-46549681ce96/candidate` contains the
102,032-byte `egl-probe.aarch64`, SHA-256
`ef040ee280fc8c1c21fc48dbd31b4009c7fc8a20a738ee7c2f0f754e53eb0b99`.
Source archive (1,463 files) SHA-256
`82851af2292d875d5214ff38d784544a7b35b9bc391cd4e1e3717047c955df24`.
ELF closure and both target-loader version/usage cases passed under
`20261017T111052Z-egl-abi-ae0fa56eab1d`. Its distinct candidate kind can be
staged by `deploy` but has not been uploaded or opened an ARM window. Target
bridge/Mali execution and physical capture remain required. Final harness:
97 passed `20261017T111144Z-harness-5d2f5f2aebe3`; eight repository guards passed
`20261017T111401Z-repo-guards-bb14976fc886`. Latest read-only device retry
`20261017T111307Z-device-platform-b327f5a223f0` still refused SSH before writes.

## Scoped muOS foreground protocol

Production `crates/rc-engine/handheld/foreground.py` uses the unmodified pinned
863-byte MIT `mod_muOS.txt`, SHA-256
`fb5da57e28bd9bf2a5826a1a280dd16a44e614da8aed7f71b310bb819f3b0b5f`.
It never sources the broad control script or renames installed helpers. Create
the lease in the outer controller before the worker's PID namespace, name the
actual executable and supply explicitly allowed frontend basenames. Both fields
absent, or any busy, symlink, nonregular or oversized field, blocks registration.

The watcher owns both registration and cleanup, finishing the helper even when
the controller dies during registration. It clones only its mount namespace,
makes propagation private and creates two tiny private directory views. It
reopens/verifies captured inodes in that clone before binding them at the fixed
OS paths; a descriptor from the original mount namespace cannot be a bind
source. Absent optional fields stay hidden from the helper if created later by
another owner. Original directory descriptors still observe the global paths.
Cleanup restores exact original bytes only for the same inode and own marker,
preserving other values/replacements. Logs, module snapshot and receipts stay
in the owned SD2 run on hardware; no missing OS fields are created globally.
Helper status 1 is valid only with the absent optional legacy field and proven
silent, complete state writes. Partial writes/diagnostics block application
launch and restore the captured state.

```sh
podman exec rerac-handheld-device cargo xtask test-handheld bridge-vm \
  --runtime-image --foreground --root work/handheld/FETCH_RUNTIME_RUN \
  --vm-inputs work/handheld/VM_PREPARE_RUN \
  --seatd-candidate work/handheld/BUILD_SEATD_RUN/candidate
```

Final pass: `20261017T114019Z-bridge-vm-763f97f0e51a`, reusing input run
`20261017T103552Z-vm-prepare-a745e375b60a` and private seatd candidate
`20261017T102530Z-build-seatd-01b12aa74dd9/candidate`. The real headless ARM client
registers and restores both fields. Ten further cases exercise modern/legacy
alone, application code/body failure, controller SIGKILL during/after helper
registration, foreign value, replaced path, busy foreground, actual partial
helper failure and a newly appearing field. Host checks require complete case
coverage, statuses, exact bytes, ownership and cleanup actions. Existing loop,
read-only runtime and server lifecycle checks also pass, with clean guest
unmount/poweroff. Initial bind failure `20261017T113152Z-bridge-vm-7c3423bfbc16`
and earlier passes `20261017T113459Z-bridge-vm-bce9695f06b8` /
`20261017T113740Z-bridge-vm-4c135cf324c6` remain frozen.

Final harness: 104 passed `20261017T114210Z-harness-8e1b2eba483d`;
eight guards passed `20261017T114222Z-repo-guards-27e16802d240`.
Latest read-only retry `20261017T113907Z-device-platform-4fed28f2ffd0` still
refused SSH; no device writes. These are generic ARM guest OS fixtures, not a
running muOS frontend, stock 4.9/Mali or full package acceptance. Physical
foreground/menu recovery and all target windowed graphics gates remain open.

## Crusty loader and FAT virtual SD2

`--crusty-loader` adds the standalone `probes/crusty_loader.c` check to the ARM
VM bridge. Production `handheld/client.py` constructs the client-only
`crusty_x11egl` environment from verified runtime/OS paths. It removes inherited
Mesa, SDL and GL overrides, keeps automation saves/settings/cache disabled and
accepts only explicit bounded board SDL settings. The compositor never receives
the client preload. This follows the pinned wrapper's client mode without
running its shell eval, broad cleanup or fake-DRM setup. The upstream mode is
documented in [Westonpack's integration guide](https://github.com/binarycounter/Westonpack/wiki#common-combinations).

The exact bundled Crusty reports 0.4, built 2025-04-10. Its loader needs fixed
`/tmp/CRUSTY_LIBEGL64.so` and `/tmp/CRUSTY_LIBSDL64.so` symlinks. Optional
`namespaces.setup_paths(..., loader_tmp=True)` provides that view within the
owned 4 MiB tmpfs. TMPDIR is `/tmp/rr-scratch`, bound to the run's disk scratch;
HOME and XDG cache/config/data have separate disk binds at their familiar short
paths. Fonts/share resources stay read-only. The view disappears with the owned
namespace; general logs/payloads remain on SD2 on hardware.

Actual ARM loader pass `20261017T114914Z-bridge-vm-e51ce11e9e39` checked ten EGL
method owners, the platform extension resolver, backing Mali/SDL function
pointers, both aliases and clean close. No EGL context or GPU was initialized.
This is loader/interposition evidence, not successful Mali window rendering.

New VM input run `20261017T115423Z-vm-prepare-97f0b9faaa47` includes the matching
6.1 FAT/NLS module closure and dosfstools 4.2-1 amd64 formatter package. The latter
is lab-only, 141,936 bytes, SHA-256
`71b0471242f7bb777264cdab55c141f1fc043b443105633a38708e125f90c4ea`, from
[Debian's versioned package](https://deb.debian.org/debian/pool/main/d/dosfstools/dosfstools_4.2-1_amd64.deb).
Official package-index acquisition/verification is retained under
`20261017T115235Z-formatter-input-829f80817831`. `vm-prepare --reference RUN`
preserves old inputs and adds verified new inputs in a fresh run. No package is
installed on the host or into the preserved build image. `bridge-vm --vfat`
extracts the pinned formatter into its own run and formats only its new regular
256 MiB image file, exposed to the guest as a second virtual disk. It never
receives a host block device or physical card.

```sh
podman exec rerac-handheld-device cargo xtask test-handheld vm-prepare \
  --reference work/handheld/PREVIOUS_VM_INPUTS
podman exec rerac-handheld-device cargo xtask test-handheld bridge-vm \
  --runtime-image --foreground --crusty-loader --vfat \
  --root work/handheld/FETCH_RUNTIME_RUN \
  --vm-inputs work/handheld/VM_PREPARE_RUN \
  --seatd-candidate work/handheld/BUILD_SEATD_RUN/candidate
```

Final pass `20261017T115909Z-bridge-vm-50e4cac976ff` ran normal runtime,
foreground and loader files under the guest's named `/mnt/sdcard/rerac/lab/runs/`
directory on actual FAT. Symlink creation there fails EPERM while private loader
aliases work. Saved payloads independently prove TMPDIR, HOME, XDG cache/config/
data reach that FAT run. The existing headless X11/Weston/seatd, read-only
SquashFS/loop cleanup and all ten foreground cases pass. Separate fault/sentinel
fixtures use the lab share. Export preserves existing matching evidence and
rejects symlinks, special files or conflicting content. The run has a manifest;
both SD2 and root unmount/power off cleanly. Earlier FAT pass
`20261017T115640Z-bridge-vm-65bd4c2518f4` and the pre-boot formatter-path failure
`20261017T115539Z-bridge-vm-59f1c0994860` remain frozen. The package's formatter
is `/sbin/mkfs.fat`, not `/usr/sbin/mkfs.fat`.

FAT deployment manifests now reject case-aliased files/directories,
trailing-dot components and case aliases of reserved `deployment.json` before
extracting any payload. Final harness: 111 passed
`20261017T120342Z-harness-02c53f7330f8`; native scope/lifecycle passed
`20261017T120128Z-bridge-scope-c05830f9db75`; eight guards passed
`20261017T120238Z-repo-guards-3cc0e62c7726`. Device inspection also reads bounded
SDL board settings and display mode. The pinned firmware script launches
`muxfrontend`; the VM's synthetic `muxplore` is not a physical observation.
Read actual device state before constructing allowances/settings. Device retry
`20261017T120241Z-device-platform-67ea5d3934c9` still refuses SSH, with no device
writes. Scoped device probe staging/execution/retrieval, physical foreground
recovery and Mali presentation remain open; M2–M6/full goal are incomplete.

## Frozen runtime controller and device EGL command

`crates/rc-engine/handheld/launch.py` composes the common loop, foreground,
namespace, client and Weston helpers. The caller verifies SD2/immutable inputs;
the controller rechecks file bytes and prepared directories before OS writes.
Loop/foreground leases live outside the worker, while the application and both
display servers live inside its disposable namespaces. Requests contain argv
arrays, fixed input hashes and bounded deadlines. Application status is
preserved: status 7 stays 7; an exec failure fails; deadline returns 124.
Namespace/process/foreground/loop receipts and complete logs remain in the run.
Automation settings/cards/cache are disabled; final game persistence/PortMaster
launcher integration is not implemented by this probe runtime.

```sh
podman exec rerac-handheld-device cargo xtask test-handheld build-bridge-runtime \
  --seatd-candidate work/handheld/BUILD_SEATD_RUN/candidate
podman exec rerac-handheld-device cargo xtask test-handheld bridge-vm \
  --runtime-image --foreground --crusty-loader --vfat \
  --root work/handheld/FETCH_RUNTIME_RUN \
  --vm-inputs work/handheld/VM_PREPARE_RUN \
  --runtime-candidate work/handheld/BUILD_RUNTIME_RUN/candidate
podman exec rerac-handheld-device cargo xtask test-handheld verify-runtime \
  --reference work/handheld/BRIDGE_VM_RUN
podman exec rerac-handheld-device cargo xtask test-handheld device-egl \
  --candidate work/handheld/BUILD_EGL_RUN/candidate \
  --runtime-candidate work/handheld/BUILD_RUNTIME_RUN/candidate
```

Use fixed candidate
`20261017T123748Z-build-bridge-runtime-da798a84a8fe/candidate`, manifest SHA-256
`551a2924be0832bed45ebd71876b84c465a13d2df4691d4e2121ba0e04a723ad`.
It contains unchanged upstream seatd (`0ace87d9...` above), six shared Python
files, ISC project and MIT seatd license texts. Source archive (1,477 files):
SHA-256 `9423e2c237b20ef9b18830f9d90c4059b6fd7b27b69d85da3c1d88fdc1448ea5`.
Recursive seatd ELF closure and actual A53 version startup passed during build.
`deploy` recognizes its distinct kind and marks only the root seatd executable;
Python is invoked explicitly. Probe and runtime are separate immutable SD2
releases, referenced by the owned run's manifest for later cleanup.

Final ARM/FAT pass: `20261017T124458Z-bridge-vm-3fd34ebfa64e`, using input run
`20261017T115423Z-vm-prepare-97f0b9faaa47`. It uses the exact candidate in six
controller cases: real ARM Xlib protocol, real Crusty loading, application status
7, exec failure, controller SIGKILL and deadline. Two additional deadline cases
also pass, all returning 124/app -15/worker 130, nonforced and runtime-clean.
Foreground bytes/inodes, loop ownership and absence of remaining owned
processes are checked. Existing storage/runtime/fault/foreground checks pass;
the 512 MiB virtual SD2 and root unmount cleanly. VM source archive SHA-256:
`a1a9338762a19db0f2efcfb44f72ee3e1f61230cdd45577944f792b30b5e7783`.
Independent revalidation passed
`20261017T125453Z-verify-runtime-708c61c12cec`, comparing actual case, controller,
lease and log files with aggregate reports and frozen candidate/source hashes.
Generic 6.1/Cortex-A53, no GPU initialization or physical frontend claim.

Do not use the older `20261017T121311Z-build-bridge-runtime-d9719c29873a`
candidate as the current result. Its first VM pass is retained, but stricter run
`20261017T123158Z-bridge-vm-45504cc9365d` caught intermittent forced deadline
cleanup. Group TERM could reach PID-1 twice; the outer 8-second budget was also
shorter than inner cleanup. The fixed version signals leaders first, allows
2 seconds for the app and 15 for the worker's nested cleanup, and escalates only
owned groups. Fixed pass `20261017T123923Z-bridge-vm-05c9806c0976` preceded the
repetition pass above. An audit false positive also came from `exec-error` in a
known directory path; only that exact owned path text is normalized for matching.
Real errors/assertions remain fatal and raw logs stay unchanged.

The device lane fails disconnected transport before inspection, ABI or upload;
read-only platform and idle built-in frontend checks precede staging too. It
verifies the live stock frontend executable and fresh SDL/foreground state
again before execution. It copies only the installed runtime image into its
unique SD2 run and keeps all ordinary payloads/logs/cache there. A parent-death
signal and bounded supervision protect the controller if SSH disappears.
Evidence is size-bounded, hashed and returned into a new host `device/` directory;
host checks actual Mali identity, every raw pixel and complete lifecycle logs/
receipts. Raw readback is before the final swap and proves no physical scanout.
Physical capture, menu return, input/audio and wgpu/Bevy/game acceptance remain
separate gates. Unrecognized/busy foreground state blocks execution.

Fixed-candidate attempt `20261017T125704Z-device-egl-e4e377c1018b` still refuses
SSH and stops before uploads or device writes. Earlier attempt 122905 is retained.
Final 121 harness tests passed `20261017T130124Z-harness-964e74162a00`; eight guards
passed `20261017T130222Z-repo-guards-98e6e17c5cf2`. Diff checks passed and owned
ARM containers have only their original idle process. Synthetic bootstrap tests
explicitly use stand-ins and cannot establish runtime/GPU acceptance; real ARM
execution is the separate frozen VM evidence above. No commits made.

The Rust device surface lane selects X11 explicitly for this Crusty mode.
Pinned winit 0.30.13 prefers an advertised Wayland backend when compiled.
The probe's `--x11` uses `EventLoopBuilderExtX11::with_x11`; its report records
the actual raw display handle as `window_system`. The shared client environment
removes `WAYLAND_DISPLAY`/`WAYLAND_SOCKET` and retains `CRUSTY_WLDISP` for the
loader's own Wayland connection. Server environment is separate. Device surface
execution requires probe capability `x11-selection-v1` and runtime capability
`x11-client-environment-v1`; older candidates remain historical evidence but
cannot accidentally enter this new lane. The C probe explicitly uses Xlib.

Native X11 GPU pass: `20261017T130954Z-surface-native-9dc547a95f3a`;
llvmpipe control: `20261017T131010Z-surface-native-70b2151053c4`.
Both prove actual ES 3.2, X11, 48 FIFO presents, two resizes, three exact offscreen
readbacks and clean client/server exit. All logs are audited and PNGs reviewed.
The default Wayland regression also passes:
`20261017T131245Z-surface-native-086f935a5564`. These are native controls,
not proof of the handheld bridge, physical scanout or game rendering.

New ARM surface candidate: `20261017T131314Z-build-surface-e257e550bfd7/candidate`,
11,263,328 bytes, SHA-256
`064a71c00cbe1558867a5cc38f55333d681b6d1331053334a8b6dde0b7b90aaf`;
recursive ELF audit and pinned target-loader/version/usage checks pass under
`20261017T131350Z-surface-abi-6567343738e1`. Source archive SHA-256:
`aa47e65a485dad20f21fa350661b9f0d1a5a68db659760e5d5c0805b2e73eeed`.
New X11 runtime: `20261017T131301Z-build-bridge-runtime-8755a60e8c4f/candidate`,
manifest SHA-256
`92901d6fce63f89e2d9fac0aea6220473326f5db8fc85302fccd3869448860d8`;
source archive SHA-256
`0fa68b794af42e8d5fb522a144827ed079734b2ce621580b8c6029641ea3f060`.
Its full ARM/FAT runtime pass is `20261017T131418Z-bridge-vm-bb03f983a3d3`:
six controller cases and two extra deadline repetitions, exact foreground
restoration, owned loop/process cleanup and clean guest SD2/root unmount.
All three deadlines return 124/application -15/worker 130 without forced cleanup.
Independent read-only verification passes
`20261017T131810Z-verify-runtime-8560f480bf69`; VM source archive SHA-256
`84d80352d6f449e924dfc67f0d7aae152445f695ad0368c8c8e3a64f6ac9dc55`.
These generic ARM checks initialize no GPU and prove no stock-kernel or physical
frontend behavior.
Separate symbols/licenses and prior candidates are preserved. Surface Clippy
passes with warnings denied. Harness: 123 passed under
`20261017T131906Z-harness-de5f7c1c6f7d`, including both SD2 bootstrap contracts,
rejection of stale X11 capabilities and incomplete reserved JSON reports.
All eight repository guards pass under
`20261017T131923Z-repo-guards-66600fcc961a`. Diff checks pass.
Actual physical graphics and M2–M6/full port acceptance remain incomplete.
Physical surface attempt `20261017T131833Z-device-surface-ebc7bd29e0ee`
stopped at refused SSH before inspection/ABI/uploads. No new device files were
created. It passed candidate-kind/X11-capability validation before transport.

## ARM software GLES

The software lane runs the existing ARM candidates in the same four-A53/1-GiB
generic VM, retaining the pinned muOS loader/libc. It stages Mesa 22.3.6 and
LLVM 15.0.6 from the already pinned Debian SDK into a separate `/lab/software`
prefix; no downloads, package installs or firmware changes are needed. Mesa's
GLVND JSON, private driver directory and llvmpipe selection apply only to the
client. No Crusty preload or Mali library is used in this lane. Ordinary output,
home/cache/config and raw bytes live on the new FAT virtual SD2 run; original
SDK/firmware and all physical-device files remain untouched.

The guest bootstrap now derives a minimal initramfs from exact records in the
pinned Debian installer archive: BusyBox, its loader/libc and console nodes,
then the explicitly selected matching kernel modules and owned init script.
The full original image is preserved. `minimal-initrd.json` records each kept
record hash and omitted installer payload; `vm-command.json` hashes the final
boot image. This removes unrelated resident installer files from the memory
experiment without changing guest capacity or the game. The CRC32C algorithm
must be explicitly included for ext4; use the fresh VM inputs
`20261017T150952Z-vm-prepare-df48e7f14285`, rather than the older overlay that
relied on installer module autoloading. The first minimal boot failure is
retained as `20261017T150841Z-bridge-vm-0375e61605f6`.

Use `bridge-vm --vfat --root FETCH_RUN --vm-inputs VM_INPUTS
--seatd-candidate SEATD_DIR --software-candidate PROBE_DIR`. It accepts the
distinct EGL, X11-capable surface and exact integer-word test kinds, plus the
zero-storage game candidate. The game adds a separate read-only fixture share,
verifies EROFS before running and checks its clean unmount. Do not combine it with production
`--runtime-candidate`, `--runtime-image`, `--foreground` or `--crusty-loader`.
The overlay itself is a lab artifact, not an accepted deployment candidate.
All copied libraries have indexed provenance, hashes and copyright inputs.

ELF checks cover every dependency and explicit dlopen roots: Mesa EGL/GLES,
swrast and winit's Xlib/cursor/XInput/XKB libraries. The SDK supplies most X11
inputs; the pinned Westonpack supplies `libxkbcommon-x11.so.0` and
`libxcb-xkb.so.1`. Core GNU loader/libc libraries remain firmware providers.
The default ELF audit still rejects embedded search paths. The lab permits
only observed `$ORIGIN`, `$ORIGIN/` and LLVM's `$ORIGIN/../lib` when they resolve
to the same owned flat library directory; absolute paths, empty components and
escapes fail. Both override-provider versions and dynamically loaded roots have
negative unit coverage.

ARM EGL pass: `20261017T132611Z-bridge-vm-f269a584345f`, 16 swaps, actual ES 3.2
llvmpipe and all 307,200 back-buffer pixels exact. Its 640×480 triangle PNG was
reviewed. ARM winit/wgpu surface pass:
`20261017T133631Z-bridge-vm-d7d84ec1f09b`, 48 FIFO presents, both actual window
resizes, zero requested storage and three exact offscreen readbacks, with reviewed
PNGs, audited logs, clean owned servers and guest SD2/root unmount. This uses
diagnostic ARM candidate `20261017T133316Z-build-surface-f47d1bd8a01a/candidate`;
SHA-256 `0481f68b2a7bd32818ec8e47e8168aa62325e235006bc5e898014dbc0e2b00d5`.
Readbacks are offscreen GPU bytes, not a capture of physical scanout.

The surface pass required the pinned **desktop shell**. Kiosk keeps the managed
window fullscreen at 640×480, so requesting 320×240 never completes. Retained
failure `20261017T133413Z-bridge-vm-bafeb7ed16f1` proves stage 0 passed while stage
1 had zero presents and an unchanged 640×480 window; the 30-second deadline was
not extended or the resize check weakened. Earlier failed runs 132505/132934
stopped at strict RUNPATH checks; 132720 exposed omitted dlopen inputs; 133025
also exposed missing Compose configuration. The runtime already supplies
`share/X11/locale`; select that private view with `XLOCALEDIR` and `C.UTF-8`.

The shared runtime now validates kiosk/desktop selection and Compose resources;
`device-surface` requests desktop and requires capability `managed-surface-v1`.
The EGL lane keeps kiosk. Older frozen candidates/evidence remain valid for
their original scope, but cannot silently enter the new surface lane. All of
these are ARM software and lifecycle results; Mali, Crusty graphics, real
scanout, controls/audio, Bevy/game rendering and H700 performance remain open.

Final software replays after the shared helper changes pass:
`20261017T134618Z-bridge-vm-e4fb1c7ff951` (surface/desktop) and
`20261017T134731Z-bridge-vm-8a6877bd843f` (EGL/kiosk). Final PNGs were reviewed.
The intermediate 134517 run failed source freezing before boot because the
handoff was edited concurrently; preserve it and hold source steady when
starting another frozen run.

The real ARM integer-word test also passes in
`20261017T140059Z-bridge-vm-2c5c5a3ae62e`: 8,192 exact words, matrix/float
decoding, bounds and same-allocation updates, twice. Peak sampled worker PSS
was 115,045 KiB and client HWM 98,780 KiB. The preceding 135603 run exposed a
host-audit false positive on libtest's exact one-test `0 failed` summary;
negative tests ensure that real failures and empty test runs stay rejected.

Actual game attempts `20261017T140701Z-bridge-vm-bcdf4d5ca65e` and
`20261017T141917Z-bridge-vm-106b00641399` were OOM-killed before capture in
the unchanged 1-GiB/no-swap VM. Both loaded Novalis and used actual ES 3.2 with
zero storage. Peak sampled worker PSS was 777,686 / 778,347 KiB; the second
used a 16-MiB upload budget. This is failed memory-gate evidence. Neither run
establishes game graphics correctness or Mali feasibility. Preserve the
failures and their clean fixture/SD2/root unmount receipts.

The 16-MiB upload experiment was subsequently **rejected and removed** after
native visual review exposed severely corrupted/missing assets in both renderer
graphs (145919 texture / 150114 storage). Their automated nonblank checks passed;
their `visual-review.json` receipts reject them as references. Unlimited uploads
restore the exact earlier Novalis image: 150311 texture, 150329 storage and
150423 texture/synchronous, verified by strict comparison 150455. Synchronous
compilation alone preserves the image; no upload limiter remains in the engine.

The native texture/actual-storage control 150533 has the same image but much
lower observed allocator use than the zero-storage path. Requesting 16-KiB
uniform bindings reduces Bevy's mesh batch array size while retaining every
instance. Native pass `20261017T150700Z-vertex-data-render-b8896132c0f5` reports
all 97 active pipelines and the exact reference PNG SHA-256
`2f15b996a7d0bf8a64774f20da9da7de047c1855b624deaba27380414224d899`.
Its comparable glibc used observation is 631,966,576 bytes versus about
1.41–1.51 GB before tuning. These are partial allocator counters, not peak PSS,
Mali measurements or a completed memory-budget gate. ARM replay remains separate.

The constrained actor path uses an exact 2-KiB uniform for the 256 boot normal
pairs, packed as 128 vec4s. Native CPU checks cover source bytes and usage;
real GPU readback uses the production helper to check every pair, both lanes
and bounds. Instance records and bone palettes keep their full integer textures.
An 8-KiB uniform-prefix experiment was removed after physical measurement showed
no FPS gain. Its frozen evidence is retained. The prop-lod-native CPU lane also
checks skipping unused rigid-mesh poses and restoring current bones/modifiers
without hiding or freezing the animation. Native image and physical performance
acceptance are separate required checks; see the handoff for current evidence.

Use runtime `20261017T134011Z-build-bridge-runtime-18ccfdf3d189/candidate`,
manifest SHA-256
`963527818607b361f4a0dfc59d0a607a4d3b0a7aaf9f2f1bdd24db1fb9618935`.
Its complete ARM/FAT pass is `20261017T134036Z-bridge-vm-c64471abdee3`, proving
actual desktop launch in the protocol case, kiosk in the other seven cases,
three nonforced clean deadlines, original foreground restoration and owned
loop/process recovery. Read-only independent verification passes
`20261017T134445Z-verify-runtime-98bac83c1b49`; older reference 131418 also
passes under `20261017T135004Z-verify-runtime-1221bc9d8a82`.
The same frozen runtime also passes the complete six-case/two-repeat controller
suite on the minimal boot archive with FAT virtual SD2:
`20261017T164827Z-bridge-vm-133cd39c35d8`, independently verified by
`20261017T165212Z-verify-runtime-ba4dbf41f272`. Foreground restoration, owned loop
release, all three nonforced deadline shutdowns and SD2/root unmounts pass.
This uses `20261017T150952Z-vm-prepare-df48e7f14285`; keep the original boot
inputs and prior evidence intact. It does not establish physical frontend/GPU
recovery or game rendering.
Surface candidate startup/ABI: `20261017T134927Z-surface-abi-138392a3c5de`.
Native Radeon ES/X11 regression: `20261017T134900Z-surface-native-82bb8ddc15b9`.
Formatting and warnings-denied Clippy: `20261017T134835Z-surface-checks-9e039117c7b1`.
Hardware EGL attempt `20261017T135016Z-device-egl-6b10ec3a4396` stopped at
refused SSH, before inspection/ABI/uploads. No new device files were created.
Final harness: 129 passed `20261017T135143Z-harness-62b2c98843d7`;
eight repository guards: `20261017T135212Z-repo-guards-24c40b4f14d5`.
Diff checks pass. All validation jobs finished; no commits or cleanup performed.

## Physical full-game capture and USB archive staging

Use the current [handoff](../../docs/workflows/codex-handoff.md) and
[device workflow](../../docs/workflows/handheld.md) for live jobs and exact SD2
inventory. Keep ordinary device files under `/mnt/sdcard/rerac/`; verify the
real writable/executable SD2 mount before writes. Installed firmware/runtime
inputs are read in place. MTP storage named `SD2` maps to `/mnt/sdcard`.
The repaired USB link supports MTP and Charging simultaneously.

Publish the engine and runtime through the USB staging flow below before
invoking `device-game`. It uses the immutable SD2 releases directly, verifies
their complete bytes/receipts in the launch session, and transfers no candidate
archive over SSH. Missing or changed releases fail before run creation.

`device-game` accepts the frozen engine kind with exactly
`rc-engine/vertex-data-textures` and `global-egl-loader-v1`. It requires a
matching shared runtime with `readonly-game-capture-v1`, passing raw ARM runtime
evidence for that exact candidate, and a successful complete `device-data`
publication. It checks the committed Tier 0 file set/size/SHA-1, freshly hashes
the device dataset, and binds it read-only only in the owned worker. The first
capture uses frame 180, 640×480, the proven desktop shell, disabled automated
settings/card/cache/audio and a 600-MiB worker cgroup. This is first-scene
containment; full-stack PSS/GPU budget, controls/audio, performance and package
acceptance remain separate gates. Decode/check and visually inspect the PNG.

```sh
podman exec -e RC_EXTRACTED=/game-data -e RC_SETTINGS_FILE=0 -e RC_SAVE_DIR=0 -e RC_CACHE=0 \
  rerac-handheld-device cargo xtask test-handheld device-game \
  --candidate work/handheld/ENGINE_BUILD/candidate \
  --runtime-candidate work/handheld/RUNTIME_BUILD/candidate \
  --reference work/handheld/PASSING_RUNTIME_VM \
  --data-reference work/handheld/PUBLISHED_DATA_RUN
```

`deploy-stage --candidate DIR` prepares an owned candidate archive stage without
uploading/publishing it. Transfer its exact preserved host `payload.tar.gz`
over MTP after matching the remote stage manifest, rechecking real SD2 and
ensuring no other writer is active. This retains the ordinary **1024-file /
1-GiB** candidate limits; the larger fixture bounds do not apply to executables.
Then `deploy --resume-from ORIGINAL_STAGE --staged-archive-run STAGE_ID` decodes
the archive locally through the normal hash-checked receiver and atomically
publishes its immutable release. Both stage and final upload run are retained;
no execution happens in these lanes. USB copy alone is not publication.

```sh
podman exec rerac-handheld-device cargo xtask test-handheld deploy-stage \
  --candidate work/handheld/BUILD_RUN/candidate
# Perform the verified host MTP transfer described in the device workflow.
podman exec rerac-handheld-device cargo xtask test-handheld deploy \
  --candidate work/handheld/BUILD_RUN/candidate \
  --resume-from work/handheld/ORIGINAL_DEPLOY_STAGE \
  --staged-archive-run ORIGINAL_DEPLOY_STAGE
```

Stage preparation and finalization must reuse the **same preserved archive**;
repacking introduces different gzip metadata. The device validates stage kind,
ownership, identity and complete size before reading; every member and the full
compressed hash are checked before publication. Earlier failed streams and all
original evidence remain separate. A published release is reused only after
checking its complete bytes and deployment receipt. The game lane can therefore
reuse candidates already installed through USB. Host GIO is file-transfer
orchestration only; all builds and tests still run in development containers.
