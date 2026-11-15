# Persistent shader cache population (muOS / SD2)

The game's GLES backend saves driver program binaries. Entries include the exact
shader source, link bindings and GPU/driver identity. Another GPU or driver
normally needs regeneration; an identical GPU/driver and shader configuration
may reuse entries. Rejected binaries fall back to source compilation. This is
not a portable offline shader compiler: population must execute on the target
GPU. Ordinary play also fills missing entries automatically.

These host Python tools preserve the tested native population workflow without
requiring any helper scripts from ignored `work/` directories. They use the
tracked muOS handoff and Ports launcher, an already deployed cache-capable game,
and the device's installed runtime. They do not build, deploy or select a game.
Use the existing handheld build/deploy workflow first. Do not reverify game data.

## Connection and evidence

Run from the repository root on the host (Python 3, `sshpass`, OpenSSH). The
console must be idle in the muOS menu. Never interrupt a user's game. Configure
a pinned, previously enrolled SSH known-hosts file using the handheld workflow.

```sh
export RC_HANDHELD_HOST=192.0.2.6
export RC_HANDHELD_KNOWN_HOSTS="$PWD/work/handheld/access/device.known_hosts"
export RC_SHADER_CACHE_BATCH=population-new-device-001
export RC_SHADER_CACHE_WORK="$PWD/work/shader-cache/$RC_SHADER_CACHE_BATCH"
```

Optional `RC_HANDHELD_PASSWORD` defaults to the public muOS default `root`.
Choose a new batch AND work directory for another device, GPU/driver, candidate
or repeat run. Keep the environment identical when resuming. Do not copy the
completion journal to another device. Host address alone is not a device ID.

Create a selector JSON from the existing deployment receipt, with exactly:

```json
{
  "executable": "/mnt/sdcard/rerac/lab/releases/sha256-<release digest>/rerac.aarch64",
  "sha256": "<executable SHA-256 from deployment receipt>"
}
```

## Population

```sh
python3 tools/handheld/shader_cache/populate.py candidate.json
```

This runs levels 0–18 sequentially at native 640×480, Reduced, audio enabled,
with saves/settings disabled and loading-time variant inventory enabled. It
collects bounded logs, image and controller receipts, requires a clean runtime
and actual GLES/cache activity, then removes only that exact completed test
wrapper. The persistent cache stays at `/mnt/sdcard/rerac/cache/gl-programs-v1`.
No large game binary or dataset is copied per level. The small installed runtime
scripts are copied into the owned test wrapper, leaving the installed runtime
unchanged. Review representative captured images as part of acceptance.

The candidate/host/batch-bound journal resumes completed levels. Queue records
prevent launching a second copy if collection is interrupted. A failed queue
or startup needs inspection of its receipts; do not blindly delete evidence or
requeue a potentially live game. Optional trailing level numbers restrict the
population to those levels. The all-ready diagnostic is not guaranteed to fire;
cache activity and clean rendering are finite coverage evidence, not proof of
all possible future shader variants.

For supplemental lazy features, queue/collect/clean one at a time. Example:

```sh
python3 tools/handheld/shader_cache/queue.py candidate.json 2 --mode pull
python3 tools/handheld/shader_cache/collect.py "shader-cache-$RC_SHADER_CACHE_BATCH-level02-pull"
# Inspect the collected image/log/controller before cleanup.
python3 tools/handheld/shader_cache/cleanup.py "shader-cache-$RC_SHADER_CACHE_BATCH-level02-pull"
```

Other modes: `pause` on level5, `menu` on level0, `firstuse` on level6. The last
mode disables explosion prewarm to isolate cache benefit; it is diagnostic,
not the normal playable setting. Pull must show the Swingshot rope pipeline
ready; pause must visibly show the menu. The finite menu fixture reaches intro
credits, not necessarily the main menu. Script delivery is logged immediately
before the test process starts. `--dry-run` on `queue.py` only emits/compiles the
remote source in a separate local directory and never connects to the device.

```sh
python3 tools/handheld/shader_cache/measure.py
```

Measurement reads only this cache, reporting logical bytes and actual allocated
SD2 blocks. Hits do not rewrite files. The cache has a 128 MiB logical limit and
no automatic eviction. Preserve it when cleaning lab files. Keep the active
game and at most two older releases; these tools do not modify release retention,
user saves or settings. They require the established muOS Ports/runtime layout;
a different OS requires adapting the launch adapter, not copying driver binaries.

## Validation provenance

The original workflow populated all 19 levels on Mali-G31, with native cold/warm
and corruption-fallback acceptance documented in
[the report](../../../docs/plan/persistent-shader-cache-2026-11-15.md).
These tracked wrappers were extracted from those working helpers, made
configurable, and checked locally with generated-source dry runs. They were
not rerun on the console solely for this packaging/commit task.
