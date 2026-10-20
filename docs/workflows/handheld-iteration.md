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

`--cpu-diagnostics` adds sparse CPU stage/system scopes. It is instrumented
diagnostic data and should be compared with a matched instrumented control;
ordinary timings omit it. The option does not enable the expensive whole-system
trace. `--hud-demo`, deterministic capture-frame overrides and allocation
profiling cannot be combined with timed runs.

Native deterministic scene and HUD captures also accept `--render-height`,
`--disable-aa`, `--disable-shadows` and `--threads`. Use these to inspect a
proposed quality setting before building ARM. The 192p option renders 256×192
at 4:3 and scales to the 640×480 display; inspect text and gameplay detail rather
than assuming the lower resolution is acceptable. These captures retain the
deterministic clock and cannot establish FPS.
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

`device-session --data-reference PUBLISHED_DATA_RUN --exploratory-session NAME`
checks a dataset without starting graphics. On first use it hashes all bytes;
subsequent uses check the same boot, SD2 mount, receipt, file set, sizes and
metadata for up to two hours. A mutation, media/boot change or expiry invalidates
the session; choose a new name and perform a fresh full verification.
Actual cold/warm qualification on 2026-10-20 took 183.693 s / 0.984 s. This
measures the dataset phase, not overall iteration or build speed.

Pass the same `--exploratory-session NAME` to `device-game --performance-seconds
...` to reuse this entry verification. Every workload retains its own logs,
capture, runtime/namespace and memory cleanup. Session metadata lives under
`/mnt/sdcard/rerac/lab/sessions/NAME/verification.json`, separately from user data.

**Metadata reuse is exploratory evidence.** Such measurements record
`exploratory=true`, `measured_target_conditions` and `target_met=false`, even
when fast enough. Ordinary acceptance runs continue hashing the full dataset
and checking actual game speed, successful presents and all current gates.
Confirm a promising candidate through the full physical protocol and the
same-candidate longer run. A local or cached-input result cannot satisfy the
>30-FPS milestone.

The physical game runner now automatically performs a delayed native-menu
check after collection: a five-second settle followed by three observations,
matching boot and stable menu identity under the real firmware launcher, with
no owned processes/loops. Repetitions stop if this fails. Per-run runtime images
still use unique inodes for safe loop-device ownership on Linux 4.9; do not
replace that proof with a shared image without revalidating failure cleanup.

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
