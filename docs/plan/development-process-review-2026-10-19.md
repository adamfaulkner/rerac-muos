# Handheld development process review

Reviewed 2026-10-19. The user requested an independent audit by GPT-6 Luna at
xhigh, followed by the primary agent's analysis, then approved implementing the
workflow improvements before returning to the active performance goal.
The [iteration workflow](../workflows/handheld-iteration.md) owns current commands.
The later [Kerwan operating model](../workflows/kerwan-optimization-loop.md)
removes timed cache expiry and repeat full-dataset verification; the historical
measurements below describe the earlier workflow.

**Qualified on hardware, 2026-10-20:** the iteration improvements are implemented,
and the first strict physical >30 FPS feasibility result now passes. Same-candidate
45/90-second Veldin runs average30.790/30.467FPS, with accepted actual/fixed game
clocks, final successful presents, reviewed scenes/logs, memory headroom, unforced
cleanup, exact inventories and independently stable native-menu returns. Scope:
256×192, Reduced detail, AA/shadows/audio off, stock clocks. 60 FPS, a locked30FPS
floor and broad/full-port acceptance remain open. See the
[performance report](rg40xxh-performance-2026-10-20.md).

| Implemented process change | Actual qualification |
|---|---|
| Verified delta transfer and unchanged-file reuse | Engine publication4,092,911-byte archive for90,509,080 output bytes,38reuse/1copy/1patch; reconstruct1.297s. Runtime update5,863B. |
| Exact ARM patch decoding before publication | 9,268,074-byte trial reconstructs/hash-verifies139,930,257B in1.084s; base verification0.549s, Wi-Fi receive71.037s. |
| Smaller optimized ARM staging | Executable139.684→90.262MB in analysis copy, allocated sections unchanged; separate debug preserved, four target startup checks pass. No symbol-stripping RAM claim. |
| Explicit exploratory dataset reuse | Historical cold183.693s / warm0.984s. The later Kerwan loop seeds metadata from preserved verified evidence with no timed expiry or repeated full hash. |
| Native screening and repetition | Reviewed192p scene/text; three240p/192p samples each, means334.505/337.898FPS, CV0.526%/1.094%, overlapping. No useful gain or Mali prediction claimed. |
| Stable test feature graph | Warm five-case arithmetic check0.79s without rebuilding engine;14xtask checks and xtaskClippy pass. |
| Reusable evidence collection | Phase timings, final SD2 run/release inventories including remote result.json, bounded/hash-checked metadata retrieval and delayed independent native-menu checks. Harness225passes. |

A large SSH exec request initially timed out; the receiver bootstrap is now
compressed/bounded while stdin remains the archive stream and the owned SD2
path stays visible in process argv. Actual publication works. MTP was stale on
reconnection; small SSH deltas avoided further USB troubleshooting. Dynamic
linking was investigated as described below; optimized delta transfer is the
selected initial approach. Unique-inode per-run runtime images retain their
proven ownership/cleanup contract. Only exact verified duplicate transport/images
are reclaimed after retrieval; shared releases, dataset and user content remain.

The current handoff was reduced from over6,000lines to roughly300, with the old
chronology preserved in a linked archive. Native/ABI/ARM-FAT screening precedes
physical measurement. Strict combined engine/game lint still reports documented
baseline warnings in unchanged files; they were not hidden. These observations
qualify specific process phases, not a measured end-to-end speedup for all future
source changes. Build/link, warmup and collection costs still exist; the accepted
ThinLTO ARM build took436.842s. Future comparisons should continue recording
phase times and repeatability.

The audit below describes the earlier fixed18-hour window. Its roughly30FPS
plateau and lack of strict passes are historical; the October20 scoped physical
feasibility passes supersede that status, without changing the audit data.

## Evidence and timing limits

The fixed window is 2026-10-18 11:31:44 through 2026-10-19 05:31:44 UTC
(October 18, 04:31:44–22:31:44 PDT). Luna's artifacts are
[the report](../../work/process-audit/20261019T053144Z/report.md),
[the event trace](../../work/process-audit/20261019T053144Z/events.csv),
[the summary](../../work/process-audit/20261019T053144Z/summary.json) and
[the extraction script](../../work/process-audit/20261019T053144Z/analyze.py).
Those local evidence files are ignored; this document preserves the conclusions.

The timing profile covers recorded commands and explicit sleeps in the project
root thread. Related worker sessions are not included in that timing total.
It measures elapsed process time, including waiting for jobs, rather than CPU
time or time spent writing code. Intervals are clipped to the window and merged
to remove overlap. It does not estimate thinking time; the remaining 7.494 hours
are unclassified. Activity labels are command-text heuristics. In particular,
fast file edits cannot establish how little time coding took.

| Recorded activity | Exclusive elapsed time, approximately |
|---|---:|
| Device benchmarks and evidence collection | 3 h 15 min |
| Builds and validation | 3 h 14 min |
| Concurrent activity across categories | 3 h 21 min |
| Staging and transport | 28 min |
| Explicit waits without another recorded activity | 8 min |
| Other host commands without another recorded activity | 4 min |
| **Union of recorded commands and waits** | **10 h 30 min** |

These exclusive slices sum to the union apart from rounding. The raw command
duration sum is 21.13 hours because jobs, observers and finalizers overlap; it
must not be reported as time consumed sequentially. The separately recorded
86.2 minutes of sleeps are already included, often concurrently with jobs.

## What the experiments show about our process

There are 50 completed benchmark results across 46 game-release identities and
zero exact repetitions of a release with its complete benchmark settings.
Repeated hashes changed threads or resolution. This provides useful exploratory
comparisons but no estimate of repeatability for small source-level gains.
No result passed the strict sustained-speed criterion.

The 50 measurement windows total 37 min 31 s. Median measurement length is
45.023 s, while median device-run start to original result receipt is 5 min
55.2 s; mean is 6 min 15.8 s. The 50 result spans total about 5 h 13 min and
overlap the tool profile above. They exclude preceding builds and later manual
reviews, independent postchecks and recovery. Thus the measurement occupies
roughly one eighth of a typical device-run turnaround.

The trace also contains 50 ARM build spans, totaling about 2 h 27 min with a
1 min 42 s median. These span totals are not additional to the union. ABI checks
have a 5.9-s median; staging has a 7.3-s median and publication a 20.4-s median.
Removing cheap checks should not be the first optimization.

At the time of this audit, every completed benchmark verified all 2,938 dataset files. With the same
4,209,359,527-byte dataset, that means about 210.47 GB of dataset bytes hashed
across these runs. The older `presentation_run.py` performed full verification before
each game run and created a separate 55,398,400-byte runtime-image copy. Fifty
copies write another 2.77 GB. The trace does not isolate every hashing/copy
phase, so these byte totals must not be converted to a measured time saving.

The plateau deserves a change in experiment selection. Sparse uploads, exact
LOD reuse, window policy, framebuffer reuse and exact arithmetic consumed
separate validation cycles without demonstrating useful end-to-end headroom
above roughly 30 FPS. Several still improve implementation efficiency or reduce
memory, but a lower subsystem cost does not establish higher delivered FPS.
The late same-binary resolution comparison, 30.120 FPS at 240p versus 16.604 FPS
at 480p, supplied a stronger directional signal. Resolution also affects LOD and
other work; this does not isolate a fragment bottleneck or prove a 192p result.

The handoff received 130 recorded path-change events in this window and had
grown to over 6,000 lines. Its latest ACTIVE snapshot was stale when work paused.
Those counts do not measure writing time, but they show repeated documentation
work and a status format that makes current state difficult to recover.

## Recommended changes, in priority order

1. **Choose the next experiment from a bottleneck model.** Establish a repeated
   baseline, then use the same binary for a small resolution/quality/thread
   matrix and focused rendering/simulation diagnostics. Preserve real game
   speed and all measured stalls. Record the hypothesis, predicted effect and
   stop condition before implementation. After two changes fail to produce a
   measurable gain, update the model before another micro-optimization cycle.
   The immediate question is which work limits delivered frames near 30 FPS;
   the 480p comparison makes resolution a justified next diagnostic when resumed.

2. **Add an explicitly exploratory benchmark path.** Verify the dataset and
   runtime at session entry, reuse those verified inputs for parameter sweeps,
   and label the results as exploratory. Keep SD2 checks, save/settings isolation,
   exclusive device ownership, bounded jobs and cleanup. This historical proposal
   for repeat full-byte checks and a mandatory same-candidate confirmation run
   was superseded by the [Kerwan operating model](../workflows/kerwan-optimization-loop.md).
   Current runs reuse preserved dataset evidence without a timer or rehash, and
   retain per-run scene/log, actual game clock, successful present, memory,
   lifecycle and native-menu checks. Do not repeat a passing run solely to
   satisfy this older proposal.

3. **Make parameter changes cheap.** Freeze one optimized binary with validated
   per-run knobs and record every configuration. Sweep those knobs before
   creating new source candidates. Reuse content-addressed runtime images and
   unchanged executable/assets instead of copying them into every variant.
   Preserve the ability to associate each result with exact inputs. Any cached
   verification needs explicit invalidation on mutation, media change or a new
   session; it cannot establish full acceptance by itself.

4. **Replace bespoke orchestration with one resumable runner.** It should own
   resource locks, deployment, observation, collection, inventory and delayed
   postcheck, and record timestamped phases plus a concise summary. Fetch or
   collection failures should resume from existing receipts. Manage disposable
   transport/runtime files with a reusable retention policy after verified host
   retrieval. Keep user content and referenced shared releases. Stop cloning
   finalizers and cleanup scripts for individual candidates.

5. **Stabilize builds and target validation by changed inputs.** Preserve a warm
   feature/profile graph and address the documented fallback that makes a small
   `test-quick` request compile the workspace when nextest is unavailable. Use
   the existing xtask entrypoints and container-only tooling. Reuse successful
   checks only when their complete relevant inputs match. Run focused correctness
   checks for each experiment, then required broader validation for the selected
   candidate. Keep the optimized ARM profile fixed for comparisons; a faster
   development profile needs its own label and cannot prove release performance.

6. **Treat repeatability and current state as first-class outputs.** Run the
   baseline and promising candidate repeatedly under controlled settings and
   temperature, compare distributions, and reject effects smaller than observed
   variability. Keep one concise current handoff with active job, candidate,
   result, blocker and next decision; archive historical entries separately.
   Report performance and lifecycle results separately so a menu failure remains
   visible without obscuring the useful timing observation.

## How to judge whether this improves iteration

Instrument the next resumed session rather than promise a speedup now. Record
dataset verification, compile/link, deployment, warmup, measurement, collection
and cleanup as separate phases. Compare time to first useful result, median
same-binary exploratory turnaround, median source-candidate turnaround, repeated
baseline variability, and how many experiments discriminate a stated hypothesis.
The immediate objective is to remove repeated setup and inconclusive cycles.
Retain the existing full acceptance standard for the >30-FPS milestone and the
user's longer-term 60-FPS target.

## Follow-up: smaller updates and local qualification

The user specifically requested exploring dynamic linking or changed-parts
deployment and using the local simulator to qualify optimizations first. A
bounded offline comparison of two existing ARM binaries is recorded in
[the investigation](../../work/process-audit/20261019T055345Z-transfer/README.md)
and [machine-readable results](../../work/process-audit/20261019T055345Z-transfer/transfer-results.json).
It did not build a product, connect to the device or resume performance work.

| Existing executable comparison | Original | More completely stripped copy |
|---|---:|---:|
| New executable, decimal MB | 139.684 | 90.262 |
| Full zstd-3 payload, MB | 33.677 | 29.521 |
| Delta from preceding binary, MB | 9.350 | 8.492 |

The original delta reduces payload by 72.24% relative to full zstd compression
and reconstructs the exact existing optimized binary SHA-256. Thus delta
deployment can preserve release code generation and optimizations. The stripped
copies retain identical allocated ELF sections and remove 49.42 MB of ordinary
symbol tables; separate debug files already exist on the host. They still need
normal ABI/startup checks before use as new candidates. These are one-pair
payload measurements, not measured deployment-speed or memory improvements.

Prioritize full-file hash reuse for unchanged binaries/assets, then verified
delta reconstruction for changed binaries. Send the patch and changed assets,
reconstruct into a new owned SD2 staging directory, verify the full output hash
and publish atomically. Preserve the immutable base. A patch reduces transport
bytes but still writes a complete reconstructed executable; sharing unchanged
objects avoids those duplicate writes. Recorded SD2 is vfat, so do not assume
hardlinks/reflinks. The pinned firmware inventory already includes rsync and
zstd/libzstd 1.5.5, but live decoder compatibility and memory/time need checking
when device work resumes. The [zstd documentation](https://github.com/facebook/zstd/wiki/Zstandard-as-a-patching-engine)
describes the patch mechanism; its [1.5.5 release](https://github.com/facebook/zstd/releases/tag/v1.5.5)
adds memory-mapped patch dictionaries.

Dynamic linking remains a useful separate development experiment. This repo
already defines `rc-engine/dev = bevy/dynamic_linking`, while handheld release
builds explicitly reject it. Keeping Bevy in a reusable ARM shared library could
reduce repeated linking and dependency transfers, but application generics may
still produce substantial executable code. A trial should measure warm rebuild
time, bytes changed/transferred, startup and memory, and compare optimized
performance against a matched static control. Pin the compiler, lockfile,
features and library identities together: Rust's native ABI has
[no stability guarantee](https://doc.rust-lang.org/reference/items/external-blocks.html#abi).
[Bevy's guidance](https://bevy.org/learn/quick-start/getting-started/setup/#dynamic-linking)
also notes dynamic linking prevents some optimizations and may increase package
size. A C-ABI plugin boundary is another option, but introduces an architectural
interface and state/ownership work; delta transfer is the smaller initial step.

Local qualification should become a funnel:

| Local facility | Useful evidence | Limit |
|---|---|---|
| Native deterministic game/CPU workloads | Output/state equality, CPU timing, allocation counts/bytes, geometry work and upload volume | Host CPU timings do not directly predict A53 behavior |
| Native GLES validation | Visual/HUD checks, shader interfaces, draw/upload reductions, repeated host rendering comparisons | Different GPU/driver; a flat host result cannot reject a Mali-specific optimization by itself |
| ARM user-mode emulation | Exact target binary startup, loader/library closure and ARM behavior against the pinned userspace | Translated execution does not reproduce A53 cache/instruction costs |
| ARM system VM with software GLES | Runtime lifecycle, FAT storage, failure cases and software rendering correctness | Generic kernel and llvmpipe do not model muOS display, Mali memory or GPU performance |
| Physical handheld, after local qualification | Actual frame time/game speed, driver costs, memory, thermals and native-menu behavior | Required final confirmation |

The repo already has native scene/HUD captures, fixture tests, ARM portable
tests and VM lifecycle lanes. The missing process improvement is to measure
repeatable local *work and cost*, alongside correctness, before a new expensive
device cycle. Prefer deterministic whole-frame traces and representative
microbenchmarks for arithmetic, animation, collision and uploads; define the
claimed saved work before building an ARM candidate. GPU/driver hypotheses may
still need early physical diagnostics even when local correctness passes.

In particular, selecting `-cpu cortex-a53` identifies the emulated instruction
set; it does not turn QEMU into a timing model. QEMU explicitly says even
[instruction counting is not cycle-accurate emulation](https://www.qemu.org/docs/master/devel/tcg-icount.html).
Use the simulator to screen candidates and validate implementation, and the
device to establish the 30/60-FPS result. Do not force every source edit through
the full system/software-rendering VM when a focused native check answers it.

No benchmark, build, device operation or workflow implementation was performed
for the original retrospective. The follow-up ran only local container artifact
size/compression/decode comparisons; it did not execute the ARM game or change
the product/build/deployment workflow. Evidence and documentation were added.
