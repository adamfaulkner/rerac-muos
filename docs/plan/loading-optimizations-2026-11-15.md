# Local loading optimizations — 2026-11-15

Subsequent [production installation](loading-production-2026-11-16.md) enables
the cache automatically for interactive native play on mounted SD2. This page
records the preceding local-only experiment scope.

Scope: the four experiments accepted after the [loading investigation](loading-performance-2026-11-15.md).
No handheld access, deployment, save changes or game-data verification. Measurements
are local static x86 release, Mesa GLES3.2, 640×480, existing reduced profile,
audio enabled and warm driver program cache. They are not handheld time estimates.

## Implementation and independent controls

1. `RC_RELOCATION_REUSE=0` disables target-code index, reference cross-reference
   and per-reference/target query reuse. Reuse is enabled by default. Large
   analysis structures live with parsed overlays and are released when those
   overlays drop, rather than accumulating for every visited planet. Exact
   matching, ordered ambiguous results, missing results, identity shortcuts and
   partial-function fallback retain their existing meaning.
2. `RC_RELOCATION_CACHE_DIR=/absolute/path` enables compact persistent results.
   Without it, queries are memoized only in memory. Cache schema `RROVQ001`
   includes ordered function-copy lists and optional data addresses, including
   misses. Keys hash section metadata and bytes already parsed for the load;
   there is no extra dataset scan/read or provenance revalidation. Invalid,
   truncated or incompatible files fall back to the existing matcher. Entries
   are limited to4MiB and the directory to32MiB (best-effort with concurrent
   writers). Only changed entries are atomically replaced when their owner
   drops; warm hits do not rewrite files. Large analysis indexes are not stored.
   Bump schema magic when matching/extent/masking semantics change.
3. `RC_TITLE_BOOT_LIGHT=0` disables the retained default-on shortcut that omits hidden terrain,
   props, shrubs/billboards and camera analysis on generation0 frontend boot.
   It retains CPU level data, mobys, menu geometry, audio, sky camera, stars and
   the normal load pass. Skipping sky/stars was rejected during review because
   the title reuses the sky camera and the stars consume shared RNG. Direct
   gameplay boot and every destination generation still construct full scenery.
   This is a bounded experiment, not a fully independent title-only architecture.
4. `RC_SHARE_CLASS_ATLAS=0` restores separate high/low actor atlas preparation;
   sharing is enabled by default. Both LODs use the same existing union of
   texture IDs, pixel conversion and metadata, so sharing removes duplicate
   resampling/allocation/upload without changing texture quality. Dynamic
   first-use class construction remains unchanged. Level loading also passes
   its already-read destination GS buffer into moby parsing instead of reading
   it again using the outgoing global level.

Particle emitter classification now explicitly selects the destination's class
ports during background loading; cached results must not preserve the old
outgoing-level association.

## Reusable CPU-only table preparation

Inside the development container, with the normal release target directory:

```sh
cargo run --release -p rc-game --example prepare_overlay_cache -- \
  /game-data /workspace/rerac/work/my-overlay-cache 0 1 3 11
```

The tool runs the real gameplay-dispatch, camera, reaction and water lookup
callers for the listed levels. It requires neither GPU nor game window and only
writes to the explicitly supplied cache. Point `RC_RELOCATION_CACHE_DIR` there
when launching the game. Unqueried entries still resolve normally and extend the
cache; this does not promise exhaustive coverage of every future code path.
`RC_RELOCATION_CACHE_AUDIT=1` compares cache hits with the live matcher for focused
correctness experiments; do not enable it during ordinary play or timing runs.

## Evidence and results

Evidence root: `work/loading-optimizations-20261115/`. `run.py` reads the recorded
validated environment as JSON, selects an explicit frozen candidate via host
`RC_LOADING_CANDIDATE`, and accepts independent flags through host
`RC_LOADING_OVERRIDES` JSON. `null` removes a variable. Test cards/settings stay
isolated. The old similarly named runner under `loading-research-20261115` does
not support these overrides and must not be substituted.

Index-only candidate `reuse-candidate`, SHA
`ae1dfa8107d154e7e3a369efb7b5b07db99bf1093bdf08e071003917dcbd33ba`:

| CPU loading phase | Novalis reuse off | Novalis reuse on | Pokitaru reuse on |
|---|---:|---:|---:|
| Dispatch/particle setup | 5,886ms | 1,068ms | 1,096ms |
| Water setup | 5,036ms | 842ms | 886ms |
| Complete loader | **11,423ms** | **2,458ms** | **2,568ms** |

Novalis same-binary reduction:8,965ms /78.5%. Earlier diagnostic Pokitaru baseline
was10,693ms; it was not repeated just for verification. Focused synthetic and
existing real-overlay relocation tests passed. Both enabled640×480 captures
were visually reviewed. All three valid runs exited cleanly with warm program
cache and no stores. FPS sampled after warmup is not a loading metric.

The accidental first `reuse-off-1` under the **old research directory** omitted
the override, so it is only an enabled preliminary run, not an off control.

Combined candidate `combined-candidate`, SHA
`e49d78f6cfb304e50ecfb78aa82055edd1b0facf17ad151adbab3a9ccebed564`,
218,671,008 bytes, includes memoized/persistent queries and the other experiments.
Focused `cargo xtask test-quick rc-formats --filter overlay` passed, including
cache encoding/corruption cases and relocation semantics. The first compile
caught a Rust `Drop`/struct-update initialization error; that was fixed before
any combined candidate was frozen. No failing build was benchmarked.

### Persistent compact results: retained

With atlas sharing disabled in both arms, Novalis's complete CPU loader was
2,213ms on an empty cache and1,727ms warm:487ms /22.0% additional reduction.
The18 files /7,300 logical bytes had identical names, sizes and nanosecond mtimes
after the warm run. These are game-load measurements; later FPS samples are
excluded from loading claims. Pokitaru's cold loader was2,416ms. Its subsequent
cache-audit rendered run passed every hit-versus-live-matcher assertion; audit
run timing is deliberately not a performance result.

The CPU-only preparation example ran successfully on levels0,1,3,11 in
0.74–0.78s each, producing72 files /31,552 logical bytes in `prepared-cache`.
This covers actual caller queries, including negative results, not an exhaustive
enumeration of every possible address. The separate runtime cache currently
contains Novalis+Pokitaru results (36 files /17,148 bytes).

The already-built preparation tool was then run with
`RC_RELOCATION_CACHE_AUDIT=1` for all four levels. Every cached-versus-live
assertion passed. The72 files retained identical sizes and mtimes. Audit timings
(1.67–1.87s per level) include recomputation and are not speed claims.

### Shared high/low atlases: retained

Warm-cache frame240 comparisons at640×480, atlas off/on, keep all other settings
identical. Internal moby mesh-build wall timers fell367.2→293.6ms on Novalis
(20.0%) and217.4→165.7ms on Pokitaru (23.8%). The exact-frame test controls scene
state, but its total runtime/FPS is not a normal-clock performance measurement.
Both enabled captures were visually reviewed. Both on/off image pairs are exactly
pixel-identical:0 of307,200 pixels changed, maximum channel delta0.

### Lighter title boot: retained

Matched title-off/on frame320 captures are pixel-identical (0 changed pixels)
and the enabled menu was visually reviewed. The first main-menu trace at frame260
occurred7.199s after engine exec off,6.060s on:1.139s earlier. CPU level loading
was unchanged (1.709/1.704s); title-world loading started4.674/3.750s. Thus the
saving comes after the level-data loader, as intended. The off run compiled one
new GL binary at7.230s, after the first main-menu trace; do not attribute the
entire frame320 runtime difference to this experiment. Logos were skipped only
for this controlled test. Product logo/movie timing is unchanged.

New Game passed through the normal frontend and story-movie skip handler into
full level00 generation1 construction. Root reviewed the rendered Veldin opening
scene (Ratchet closeup); this is not a claim that the screenshot shows free play.
The first isolated-card Load capture at frame1400 occurred during the authored
“Approaching Planet Veldin” screen, after successful card0xd→0xe/error0. It is an
incomplete checkpoint, not a gameplay pass or a feature failure. A frame3000
checkpoint is queued to allow the normal transition to finish. The test card is
a task-owned copy of the historical validation fixture, never the play card.

The corrected `title-load-complete-r2` frame3000 run used the exact original
manifest route and isolated card, passed card loading and full Veldin generation1
setup, and produced a visually reviewed gameplay frame with Ratchet and the ship.
Two intervening misconfigured invocations are excluded (fixed-frame/performance
flag conflict; wrong route/card). `run_manifest.py` now executes the saved full
environment rather than reconstructing it manually.

After these checks, the shortcut was enabled by default with `RC_TITLE_BOOT_LIGHT=0`
as the override. The frozen combined binary tests exercised that same path with
explicit `=1`; its original default was off. Final source also clarifies the
camera-skip diagnostic and removes the now-unused global-level GS-read wrapper.
Those policy/log/dead-code edits do not change the tested rendering/load path.
No extra release rebuild is required merely to repeat the same explicit flag.

### Normal-clock Novalis → Kerwan: passed

`travel1to3` uses RC_SCREENSHOT_DELAY=75, normal clock, audio mixing enabled,
shared atlases, and the existing runtime cache directory. Novalis was warm;
Kerwan was its first destination visit in that runtime cache (the CPU-tool cache
is separate). This is not an entirely warm-destination benchmark.

| Transition milestone | Previous baseline | Combined candidate |
|---|---:|---:|
| Destination CPU load | 7,533ms | 2,514ms |
| Final LevelStartup replacement | 3,840ms | 613ms |
| Flight complete → landing starts | 6.924s | 3.097s |

Combined engine timeline: worker starts26.642s, loader finishes29.157s;
flight completes37.469s, generation1 switch ends38.100s, landing begins40.566s,
and gameplay mode0 resumes53.318s. The worker still finishes during the authored
flight, so its reduction is not simply additive to visible travel time. The
post-flight pause drops3.827s (55.3%). Flight/landing content and retirement
frames are unchanged. The640×480 Kerwan gameplay capture was visually reviewed;
clean exit, no relevant panic/render errors. Audio mixing was enabled, but the
container lacks physical audio output, so no audible assessment is claimed.

## Final decision and limits

All four bounded implementations are retained. In-memory relocation reuse,
shared high/low atlases and lighter initial frontend construction default on.
Persistent queries require an explicit `RC_RELOCATION_CACHE_DIR`; the native
launcher and SD2 cache configuration were not modified during this local-only
task. A future authorized install should use a dedicated mounted-SD2 cache path,
not the data directory, save directory, SD1 or internal storage.

The default-title policy change, diagnostic wording and deletion of an unused
wrapper occurred after the frozen combined artifact; its explicit-title-on
runs cover the retained path. No extra build was added just to retest the same
behavior. `git diff --check` passed. No console use, deployment, game-data
verification, user-save alteration or automatic commit occurred.

Pruned scope: removing sky/stars was rejected because it breaks title-camera/RNG
ownership; a fully independent title-only application, generalized decoded-asset
cache and more invasive duplicate collision parsing changes were not necessary
for the four measured wins. Native timings/peak memory remain unmeasured; do not
present these x86 results as measured handheld gains. No all-planets render matrix
was added. Four planets received CPU cache semantic checks; Novalis/Pokitaru
received exact atlas comparisons; Veldin frontend transitions and Kerwan travel
received rendered functional checks.

Workflow: execute recorded manifests directly. `run_manifest.py` preserves the
entire frontend route/card/null-perf environment when adjusting one capture
checkpoint. The authoritative elevated runner can be newer than a subagent's
read-only sandbox view; resolve that concrete contradiction without rechecking
unrelated inputs. Keep the frozen evidence and stop after this accepted queue.
