# Persistent GLES shader cache and population — 2026-11-15

User authorizes implementing/populating a persistent shader cache on SD2 and
requests the actual final storage usage. Prior 10–100MB estimate was unmeasured.
Do not substitute the configured cap for measured usage or claim perfect future
shader coverage.

## Implementation and boundaries

The GLES HAL now separates generated GLSL/reflection from driver compilation.
Before linking, it can restore a driver program binary. All reflection, uniform
locations, texture/sampler mapping and post-link binding setup still execute.
A cache hit avoids driver shader compilation/linking, not Naga preprocessing or
all pipeline construction work. Failed reads, corrupt entries and rejected
binaries fall back to source compilation.

Entries contain schema, exact ordered GLSL stages, deterministic link bindings,
GPU vendor/renderer/driver/GLSL strings, binary format, checksum and binary data.
The filename hash is only an index: exact identity comparison prevents using a
wrong program on collisions. Format and binary checksum detect damaged payloads.
Atomic writes use one temporary file per entry. Hits do not rewrite files.
The initial cap is128MiB; no eviction is performed. Entries above20MiB or writes
beyond the cap are skipped and logged. Stale versions are safe misses, not used
with new shaders or drivers.

Interactive aarch64 Linux play with a nonzero save path uses
`/mnt/sdcard/rerac/cache/gl-programs-v1` only when SD2 is mounted read/write.
Automated tests explicitly set `WGPU_GLES_PROGRAM_CACHE_DIR`; no alternate
storage is selected when it is absent. The root/ancestors must not be symlinks.
User saves/settings and the shared game dataset are not cache content.

## Population strategy

`RC_SHADER_CACHE_SWEEP=1` requires `RC_SAVE_DIR=0`. It inventories loaded visible
and dormant 3D material/mesh pairs, deduplicating keys/layouts. Tiny proxy meshes
reuse valid first-vertex attributes and the material/tag, with indices0,0,0:
all three corners are identical even with vertex-data texture fetches. It does
not spawn gameplay actors or consume gameplay RNG. The inventory executes after
level initialization. Dynamic moby passes cover no-test/fade8/world96/late/effect
variants; HUD additive and FX opaque variants are queued from matching layouts.
Registered inactive GS fullscreen descriptors are queued without running passes.
An all-ready diagnostic is available, but did not fire in the native sweeps;
see the actual acceptance evidence below.

Populate levels0–18 under the installed native640×480 Reduced/AAoff profile.
Record completed levels and resume missing ones after interruptions; keep the
accumulating cache. Identical programs across planets deduplicate on disk.
This covers loaded inventory and explicit dynamic families, not a proof that
all possible hidden cutscenes, runtime-generated layouts, alternate settings or
future code changes need no compilation. Ordinary runtime misses safely add
entries. No fidelity or audio cut is required.

## Validation and delivery status

Local cold/warm/off images and corrupt-entry fallback passed. The ARM candidate
was delta-deployed and real Mali program-binary save/restore passed. All 19
levels have been populated. Final delivery and measured storage are recorded
below; normal play must select this cache-capable candidate to benefit.

Workflow review: freeze source before handing builds to Luna; preserve live
builds and completed population levels. Population receipts and representative
visual regression checks are separate; do not rerun every level just to produce
another image-review matrix. Do not reverify shared game data.

## Local validation completed

Frozen candidate `work/shader-cache-20261115/candidate`, SHA256
`0d4f87161c9a51b178cfeba1938b93642c3d316154e0da313047c5c81bca7a20`.
All12 fixed-frame captures passed GLES3.2/640×480 with no renderer errors.
Blarg frame450 off/cold/warm/sweep and additional warm/corruption runs are
pixel-identical. Levels0/1 frame600 and5 frame180 cold/warm pairs are also
pixel-identical. Root visually reviewed one enabled image on each level.

Warm Blarg logged34hits,0stores/rejections/write-skips, with53files totaling
11,387,749bytes unchanged (no additions/removals/rewrites). Corruption fixture
truncated one entry in a separate local copy:33hits plus1recompiled/replaced
entry, unchanged image. Additional levels each discovered1new program; their
warm repeats logged33–34hits and0stores. These are local driver binaries, not
the final SD2 storage measurement.

Evidence under `work/shader-cache-20261115/runs`. Initial logging suppressed
wgpu-hal INFO; the explicit `wgpu_hal::gles::program_binary=info` filter now
records concise hits/stores without GLSL source dumps. The initial population
trace has204 render pipeline IDs with finalready state. Do not infer exhaustive
gameplay coverage from this finite queued inventory.

Two early compile attempts caught an incorrect glow setter name and wrong
ShaderDefVal import; fixed before successful builds. Final source-frozen local
incremental build passed87seconds. ARM build191732 also passed, as recorded below.

ARM candidate built successfully in527.54s at
`work/handheld/20261115T191732Z-build-0ddfb1225b56/candidate`; executable
86,495,376bytes, SHA256
`4535939662a48506041f0b6aa1aab995657ddbab06be797650870013a2e442a0`.
Native population helper explicitly restores `RC_TFRAG_FIXED_LOD1=auto` to
match the installed per-planet policy rather than the borrowed benchmark's
forcedLOD1. The existing normal-clock collection lane requires10s minimum;
population uses that shortest supported window, with audio enabled.

## Native support and initial cold/warm evidence

Retired experimentaldefb with guarded receipt192712; selectedbd74 and backup37e7
preserved. Delta13,277,040bytes deployed release
`1bd16b2aeb82f103029926e229b5804805b325d48828b67a1a76be4e3e1db6f0`,
receipt `work/handheld/20261115T192728Z-deploy-aa5be9ea3329/deployment.json`.

First native Blarg run `shader-cache-20261115-level06-cold` confirmed actual
Mali-G31 GLES3.2 binary retrieval:32stores,1hit,0rejections, clean application
and owned runtime exit. Root reviewed the native640×480 escape image.
36.298FPS/max47.647ms/59.996 gameHz in the10s diagnostic window; this is not
a controlled FPS comparison against the previous candidate. Cache initially
empty. Before warm launch:32entries,635437filebytes,1343488allocatedbytes
including directory, binaryformat36705. These are preliminary counts, not
the final all-level size.

Fresh native warm run confirmed33hits,0stores/rejections/write-skips. The32
cache entry names/sizes/allocation/mtimes were unchanged, proving no repeated
SD2writes on the warm launch. Root reviewed its valid escape frame. Both native
cold/warm ownedruns cleaned after collection. All19levelpopulation starts next,
with hostjournal `work/shader-cache-20261115/population.json` preserving progress.

A static coverage audit identified the lazy Swingshot rope material, which is
created only when used. Three supplemental cache-population runs are queued
after the19levels: known Aridia swing fixture (item12, position71,271.08,47,
yaw1.571; Circle20–800), Veldin pause menu, and main frontend. These use existing
fixtures, the same candidate and cache, with saves disabled; no rebuild needed.
The population journal is tied to `population-candidate.json`. Future changed
candidates need a new journal/workdirectory, not a false resume of old coverage.

## Whole-level population and independent first-use acceptance

All19level sweeps passed and their exact SD2lab runs were collected/cleaned.
Journal:1392cachehits,26newstores beyond the original32programs. Only levels
0,1,2,3,5 introduced new entries during this sweep; other levels reused them.
Root reviewed native levels0/1/2/6. The all-ready text did not appear, so do not
claim that diagnostic fired: acceptance is successful rendered owned runs with
cache activity/no renderer errors, plus the earlier complete local ready trace.

With common explosion prewarm explicitly OFF, native
`shader-cache-20261115-level06-firstuse` still removed the old1.9s stall:
34cachehits,0stores/rejects; late AREF96 mix pair52/53 ready atframe203/8.153s
after the fixture tick120. 36.27FPS, p95 34.90ms, max108.67ms; actual598ticks
in10.0076s =59.755Hz. This establishes an independent cache benefit, not merely
a cache-hit log while prewarming hid the work. Residual first-use CPU/driver
setup remains; cache does not promise zero hitch. Default playable settings
retain the earlier common explosion prewarm as well.

Initial swing/pause supplemental runs did not deliver scripted input and must
NOT count as activated feature coverage. The isolated test supervisor now sets
and logs the route immediately before Popen; both route and script-drive markers
are required. Production runtime is untouched. First corrected Veldin pause
route delivered input but final image remained gameplay; later Rilgar pause and
known alternate rope target are pending. Initial front end reached the absent
card prompt (savesdisabled); main-menu confirmation is pending.

## Supplemental feature coverage

Corrected Rilgar pause fixture (`level05-pause3`, Start at ticks600–601)
shows the actual in-game pause menu; root reviewed the image. It added one
program and logged34hits with no rejection, write skip or GL errors. The
controller/runtime returned cleanly. Menu2 delivered Cross at ticks600–601
and advanced past the absent-card prompt into intro credits; root reviewed
that image. It logged32hits/0stores. This is frontend progression, not proof
of full main-menu coverage. Both use isolated disabled saves.

Corrected Aridia pull fixture delivered discrete Circle presses and confirmed
`shaders/swingshot_rope.wgsl` pipeline60 ready at frame55/3.394s, after creation.
The run logged35hits/0stores/rejections/write-skips, including a delayed4,080-byte
hit consistent with rope activation (timing inference, not a labeled hash-to-
shader mapping). No rope line is clearly visible in the final image; coverage
rests on the actual ready pipeline trace. Controller/runtime exited cleanly.
No further supplemental runs were needed.

## Final cache storage

After all 19 levels and supplemental fixtures, the persistent SD2 cache contains
**60 program files**, **1,352,474 logical bytes (1.290 MiB)** and
**2,686,976 allocated bytes (2.5625 MiB)** including its directory. FAT allocation
accounts for the difference. Measurement: `work/shader-cache-20261115/cache-size.json`.
This is much smaller than the earlier unmeasured 10–100 MB estimate. The 128 MiB
cap is a limit, not current usage. Warm reuse does not rewrite existing entries.

## Playable installation

Guarded promotion succeeded (`work/shader-cache-20261115/install-receipt.json`):
Ports selects release1bd16b2a, whose executable SHA is recorded above. Settings,
brightness, saves and shared runtime were preserved. The build includes the
previous common-explosion prewarm as well as persistent program caching.
Whole-card statvfs (no dataset scan):31,906,103,296bytes total,
10,897,620,992bytes used,21,008,482,304bytes available before final staging cleanup
(approximately10.15GiB used and19.57GiB available).

All task-owned test directories and deployment staging metadata were cleaned.
Final staging cleanup receipt:
`work/handheld/20261115T203230Z-guarded-retention-aed4afa23964/cleanup-receipt.json`
(`passed:true`, exact deploy192728 directory removed). Device returned to
`muxfrontend` with no owned lab processes/loops. Three game releases and the
persistent cache remain; no game auto-launch or additional benchmark followed
promotion. Final storage reading remains10,897,620,992bytes used on SD2.

## Regeneration tools preserved in Git

Reusable host commands and the streamed device templates now live under
`tools/handheld/shader_cache/`; see its README for connection variables, selector,
resumable level sweep, lazy-feature fixtures, exact cleanup and size measurement.
They have no dependency on helper code in ignored work directories. This
packaging used local syntax/generated-payload checks only; no console rerun.
Driver binaries themselves remain device artifacts, not tracked source. Different
GPU/driver identities generate separate entries; identical identities may reuse
compatible binaries. Normal play safely compiles missing/rejected entries.

Tracked helper validation passed in the development container: all eight Python
sources syntax-compiled; six generated-source dry runs passed (sweep0/18,
pull2, pause5, menu0, firstuse6), with isolated save/settings/cache flags, SD2
paths and correct fixture inputs. The embedded handoff matches tracked source.
No SSH/device execution occurred. Evidence:
`work/shader-cache-20261115/helper-validation-20261115-r4/validation-report.json`.
