# Handheld iteration loop

Follow [AGENTS.md](../../AGENTS.md), the [hardware workflow](handheld.md) and
[current handoff](codex-handoff.md). All commands below run inside the named
existing container. Save/settings/cache isolation remains explicit. Use SD2 for
device writes; preserve user content and frozen candidates. Do not overlap
compilation or GPU benchmarks, or interrupt an active user game.

The [2026-10-20 physical feasibility report](../plan/rg40xxh-performance-2026-10-20.md)
records the first strict 45/90-second >30 FPS passes and the exact control to
retain for further optimization. 60 FPS remains the target.

## Qualify locally and measure repeatability

Use the same frozen native candidate for control/variant comparisons. The
native renderer now supports normal-clock timed runs with the same resolution,
AA, shadow and thread settings as the physical performance lane:

```sh
podman exec -e RC_EXTRACTED=/game-data -e RC_SETTINGS_FILE=0 -e RC_SAVE_DIR=0 -e RC_CACHE=0 \
  rerac-dev cargo xtask test-handheld vertex-data-render \
  --candidate work/handheld/20261019T044826Z-vertex-data-render-c45b2fc4581e/candidate \
  --fixture-reference work/handheld/20261020T185111Z-vertex-data-render-9a062a4543c8 \
  --level 0 --performance-seconds 15 --render-height 240 \
  --disable-aa --disable-shadows --threads 1 --repeat 3
```

`--repeat 2..10` runs sequentially and creates a `benchmark-series` report with
every child run, mean/min/max FPS, sample standard deviation and coefficient of
variation. A frozen candidate is required so repetitions cannot accidentally
rebuild different code. Slow samples stay in the distribution. Runtime failures
stop repetitions; a slow control is still useful data. No native result proves
handheld FPS. Inspect complete logs and captures, and measure the work the
optimization claims to save, before another ARM candidate build.

Native render lanes reuse `--fixture-reference` as prior provenance only. They
do not rescan, stat-compare or hash game data. The reference above is the
October 20 inventory and can be used for any level it covered.

`--cpu-diagnostics` adds sparse CPU stage/system scopes. It is instrumented
diagnostic data and should be compared with a matched instrumented control;
ordinary timings omit it. The option does not enable the expensive whole-system
trace. For a coverage check before an ARM diagnostic build, add
`--whole-system-timings` to a short timed native render. The runner records the
opt-in and rejects a trace missing the expanded Render system set. Its FPS is
instrumented and native-only. `--hud-demo`, deterministic capture-frame overrides and allocation
profiling cannot be combined with timed runs.

Native deterministic scene and HUD captures also accept `--render-height`,
`--disable-aa`, `--disable-shadows` and `--threads`. Use these to inspect a
proposed quality setting before building ARM. The 192p option renders 256×192
at 4:3 and scales to the 640×480 display; inspect text and gameplay detail rather
than assuming the lower resolution is acceptable. These captures retain the
deterministic clock and cannot establish FPS.
For an image comparison of baked terrain, pass `--baked-terrain-lod 0` or `1`
with the same frozen native candidate. The runner clears inherited `RC_*`
variables before game launch, so a parent-shell override does not reach it.
Add `--hud-demo --hud-text-demo` for a fixed regular-font text window containing
letters and digits. The ordinary HUD demo alone does not exercise text reliably.

For CPU/fixture checks during handheld work, keep the same test feature graph:

```sh
podman exec -e RC_EXTRACTED=/game-data -e RC_SETTINGS_FILE=0 -e RC_SAVE_DIR=0 -e RC_CACHE=0 \
  rerac-dev cargo xtask test-quick rc-formats --vertex-data-textures \
  --filter tfrag_light::tests:: --nocapture
```

The optional flag also works with `test-job` and `test-full`, including their
digest check. Ordinary desktop test defaults are unchanged. It avoids switching
between the default and handheld Bevy feature graphs; it does not replace
required checks or pretend filtered tests cover the full suite.

## Transfer only changed content

For an already-decided cleanup, select only exact image-free, host-backed SD2
run/release paths using existing custody receipts, then run the pinned-SSH
wrapper inside `rerac-handheld-device`:

```sh
python3 tools/handheld/retain_device.py /mnt/sdcard/rerac/lab/runs/EXACT-RUN-ID
```

Set `RC_HANDHELD_HOST` to the enrolled address. The wrapper streams the
existing single integrated guard, prints its host receipt directory, and never
scans game data. A failed or interrupted command may have incomplete cleanup;
inspect its saved receipt before deciding what to do next. Preserve the current
runtime image, shared data, saves and active release plus at most two backups.

For an opt-in compressed release, create a fresh host candidate from an
existing frozen ARM game in the handheld container:

```sh
podman exec rerac-handheld-device python3 /workspace/rerac/tools/handheld/pack_game.py \
  --candidate /workspace/rerac/work/handheld/EXISTING/candidate \
  --output /workspace/rerac/work/handheld/NEW-PACKED-CANDIDATE
```

Deploy the packed directory with the normal `deploy --candidate` lane, without
`--delta-from`, and use the same directory as the device-game candidate with a
runtime supporting `compressed-game-image-v1`. Preserve the original frozen
candidate and ABI evidence: the launch uses them for provenance. One physical
Rilgar comparison successfully ran the 30.3-MB image directly from SD2 with
no runtime-image copy, writing ~51.2 MB less than the preceding uncompressed
release. Its peak worker cgroup was ~31 MiB higher than the uncompressed
control and remained below the 600-MiB ceiling in that sample. Use the normal
memory limit and do not assume other levels fit; normal launch/cleanup passed,
but nested hard-kill recovery is not yet established. See the current handoff
for exact releases, retained image and recovery notes.

ARM build staging now preserves full symbols in the existing host debug file
and strips unneeded non-runtime symbol tables from the executable. The existing
ABI/ELF gates still run before publication. Frozen old candidates are untouched.
`abi --candidate DIR --strip-unneeded` qualifies a separate stripped analysis
copy without changing the original. Qualification of the existing ARM candidate
passed all four pinned muOS startup cases and ELF closure, shrinking it from
139,683,512 to 90,262,208 bytes; runtime code/data sections are unchanged.

The dev container provides zstd. Supply `--delta-from BASE_CANDIDATE` to `deploy`
or `deploy-stage`; staged publication must pass the same base together with
`--resume-from HOST_STAGE` and `--staged-archive-run DEVICE_STAGE_ID`. The host
selects unchanged-file reuse, changed small files, full zstd or a smaller zstd
patch per file. The receiver verifies the exact base release, compressed
payload and every reconstructed output before atomic publication of a new
immutable release. It never changes the base or uses an in-place update.

To qualify real ARM patch decoding without installing or writing a complete
new executable, use:

```sh
podman exec rerac-dev cargo xtask test-handheld delta-verify \
  --candidate work/handheld/20261019T045056Z-build-f7f828111e78/candidate \
  --delta-from work/handheld/20261019T042313Z-build-76e50bbe29d8/candidate
```

This keeps the patch/logs under an owned SD2 run and reconstructs into a hash
stream. It does not publish a release. A later attempt can reuse its host archive
with `--resume-from`. Delta transfer saves network bytes; normal publication
still writes a complete output on SD2. vfat cannot provide ordinary hardlink or
reflink deduplication. Prefer runtime knobs and existing immutable releases for
parameter sweeps so unchanged binaries need no new release.

Candidate SSH execution compresses the receiver source into a bounded exec
request and keeps stdin exclusively for the binary archive. The uncompressed
source and encoding/size/hash receipt remain in each host run; an explicit SD2
run argument preserves process ownership visibility. Actual ARM qualification
on 2026-10-20 decoded and hash-verified 139,930,257 output bytes in 1.084 s from
a 9,268,074-byte archive. Wi-Fi receiving took 71.037 s, so use the existing
staged MTP route for bulk publication when USB is available.
The next actual engine publication used a 4,092,911-byte archive for 90,509,080
output bytes, with 38 files reused, one copy and one patch; reconstruction took
1.297 s. Runtime publication transferred 5,863 bytes. A stale MTP session was
bypassed with working SSH rather than blocking small updates on USB repair.

## Reuse verified inputs for exploratory device runs

For a new-area performance sweep, seed a session from an existing fully
verified game run and pass `--exploratory-session` to every `device-game` run.
The runner reuses that session's prior provenance without rechecking the game
data, its metadata or its receipt. No timer or reboot triggers verification.
The 2026-10-20 run spent 181.669 seconds rehashing unchanged data.

```sh
podman exec rerac-dev cargo xtask test-handheld device-session \
  --data-reference work/handheld/20261017T213033Z-device-data-ecc284e49a7d \
  --exploratory-session kerwan-20261020 \
  --reference work/handheld/20261020T183418Z-device-game-ee8cb886ecc6
```

`device-session` records prior provenance without starting graphics or
rechecking the dataset. Historical cold/warm qualification on 2026-10-20 took
183.693 s / 0.984 s.

Pass the same `--exploratory-session NAME` to `device-game --performance-seconds
...` to reuse this entry verification. Every workload retains its own logs,
capture, runtime/namespace and memory cleanup. Session metadata lives under
`/mnt/sdcard/rerac/lab/sessions/NAME/verification.json`, separately from user data.

**Metadata reuse is exploratory input evidence.** Measurements still record
actual game speed, successful presents and lifecycle checks, with
`measured_target_conditions` distinct from the older full-byte `target_met`
flag. Confirm a promising candidate with a longer same-candidate physical run
using the same metadata path. Local native FPS alone cannot establish handheld
performance.

The physical game runner now automatically performs a delayed native-menu
check after collection: a five-second settle followed by three observations,
matching boot and stable menu identity under the real firmware launcher, with
no owned processes/loops. Repetitions stop if this fails. The runner can move a
completed, cleanly detached owned `runtime.squashfs` into the next run instead
of rewriting 55,398,400 bytes. An exclusive lock serializes that move; it checks
the prior run's ownership and cleanup receipts and refuses an attached image.
The controller then validates and leases the file inside the new run as before.
Interrupted or otherwise unproven images are not reused. This change passed
focused host harness tests but has not yet run on the physical device; retain
one clean runtime image during the initial SD2 cleanup so it can be used.

The runner also inventories a completed game's exact SD2 run and immutable
releases, including the final remote `result.json` written after initial artifact
collection. Metadata bytes are retrieved and hash-checked; a delayed native-menu
check follows inventory. To resume this read-only collection for an already
finished run, without relaunching the game:

```sh
podman exec rerac-dev cargo xtask test-handheld device-inventory \
  --reference work/handheld/20261020T055546Z-device-game-d644633a8599
```

The reference must be a completed owned game run on the same boot and profile.
The command captures exact file sizes/hashes under the run and both release
paths, retrieves bounded metadata, and requires three stable native-menu
observations after a five-second settle. Its host report is
`storage-retrieval-result.json`; the inventory itself writes nothing to SD2.
Keep subsequent exact cleanup receipts alongside the snapshot so removed
duplicate images/archives remain distinguishable from missing evidence.

## Inspect state and recover deliberately

`cargo xtask test-handheld device-status` records three read-only snapshots of
boot, SD2, IPC, launcher/menu identity and owned resources, plus actual firmware
script hashes/content. `status-summary.json` reports readiness; command success
alone means the inspection completed, not that the menu is ready.

`device-recover --reference STATUS_RUN --recovery-action quit-ack|reboot` is an
explicit guarded absent-menu recovery. It rejects an occupied reference and
rechecks same boot/framework/scripts, real SD2, no queued launch, frontend or
owned resource before acting. It records an owned SD2 receipt first. Always
take a fresh status after recovery; requesting a reboot does not establish a
new boot or working menu. A manual recovery never repairs an earlier failed
automatic-lifecycle acceptance result.

Command logs have adjacent `.timing.json` files. Physical runs also return
`phase-timings.json` for preflight/release verification, dataset verification,
runtime copying, and launch/measurement/cleanup. Delta receipts split base
verification, receiving and reconstruction. Use these measurements to select
further workflow changes instead of estimating costs from unobserved gaps.
