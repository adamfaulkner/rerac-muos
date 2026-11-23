# Loading-time investigation — 2026-11-15

This page records the baseline investigation. The subsequent authorized local
implementation and acceptance results are in
[Loading optimizations](loading-optimizations-2026-11-15.md).

Scope: local rendered simulation only. User is using the handheld; do not access
it, deploy anything or run console tests. Investigate startup and planet travel,
then propose measured optimization experiments. Current installed shader-cache
build is the baseline. Local Mesa/x86 results identify work and relative costs;
they do not predict SD2 latency or Mali/ARM wall times.

## Outcome

Completed local rendered startup and travel investigation. The dominant targets
are repeated original-code lookup analysis during particle/emitter and water
loading, plus lazy gameplay/camera analysis at scene setup. Two boot loaders spent
~95% of10.7–10.9seconds in the first two stages. See final measurements and ranked
recommendations below. Console and installed build remain untouched.

## Measurement boundaries

The existing `level ... load ... ms` reports only initial reads, core WAD
expansion, core/terrain parsing and base-texture decoding. It omits other loaded
assets, spawn rules, fog setup, ECS construction, GPU preparation and title-world
construction. `level switch ... in ... ms` measures the final scene replacement,
not the worker load or scripted ship flight. Normal performance sampling begins
after readiness and a five-second warmup: it is not a loading-time measurement.

Use timestamped stdout with an explicit marker immediately before the executable,
inside the validation display wrapper, to exclude Podman/Weston startup. Keep
per-lump `RC_PERF_LOG=1`, normal clock, native 640×480, audio, current reduced
profile and warm local GL program cache. Preserve disabled test saves/settings
and `RC_CACHE=0`; the GL binary cache is a separate setting. Avoid broad shader
inventory mode during ordinary loading measurements.

## Source findings pending measurement

- Normal Ports boot removes RC_LEVEL, so the current RAC1 default loads Novalis
  before constructing a second title world. Hidden gameplay scenery is later
  discarded. A title-first boot could avoid that work, but menu/save state and
  renderer resource ownership currently depend on the initial level.
- Data decompression caching is disabled in normal handheld play. Existing
  rc-data caching can retain expanded WAD lumps, but its default location is
  beside the read-only dataset; a managed SD2 cache location and storage budget
  would be required. More bytes read may offset CPU savings on SD2.
- `load_mobys` rereads gs_ram using global current-level identity even while a
  destination is loading. The already-available destination buffer should be
  supplied through `load_mobys_with_gs`; this is also a correctness concern for
  transition environment maps. No fix is applied in this investigation yet.
- Fog loading parses collision again after the level loader parsed it. Reuse
  needs lifetime/API review; avoid casually adding another retained copy.
- Three retirement frames before destination allocation protect prior memory
  and entity-lifecycle fixes. Preserve that guard. Flight/card animation timing
  is a separate user-visible duration from actual CPU/I/O load time.
- Warm driver program binaries remove compilation, but not asset conversions,
  Naga preprocessing/reflection, CPU mesh building, uploads or ECS construction.

Local evidence and conclusions will be added after the bounded runs complete.

## Candidate experiments

1. **Share actor texture arrays across high/low LOD meshes.** Both calls in
   `spawn_mobys` currently scan the same union of texture IDs and build a new
   array. Retain one class atlas for both geometry builds. This preserves the
   same pixels/material metadata while avoiding duplicate resampling, allocation
   and eventual GPU uploads. Investigate dynamic class construction separately.
   A diagnostic arrays-off run bounds atlas-related CPU work but is not a
   production proposal: it also changes draw organization and shader variants.
2. **Title-first startup.** Create the title/menu infrastructure without a full
   hidden planet. This is a larger ownership change, so prove save/load, New Game,
   Quit Game and movie/menu transitions before shipping it. Simply using a cheap
   placeholder planet is a diagnostic, not a complete architecture change.
3. **Cache prepared immutable assets.** Separate portable parsed geometry and
   texture/mipmap conversion from driver-specific shader binaries. A versioned,
   bounded, write-once SD2 cache could avoid repeated conversions. Compare CPU
   savings against larger reads and cap/clean it independently of saves. Start
   with the measured expensive stage rather than serializing the whole game.
4. **Reuse already parsed data.** Pass destination gs_ram into moby loading;
   reuse collision data for fog; examine duplicate base/mip decoding and shared
   global item assets. These are smaller, lower-risk opportunities once APIs and
   ownership are preserved, and some improve correctness as well as speed.
5. **Move pure asset preparation off the final swap path.** The background
   worker currently loads/parses; much ECS/render construction occurs later on
   the main thread. Build immutable CPU mesh/image payloads on the worker, then
   perform bounded asset insertion. Keep the retirement guard and measure peak
   memory: overlapping whole old/new worlds is not acceptable.
6. **Optional shorter travel presentation.** Ordinary flight requires two flight
   segments and an approach even when the loader finishes immediately. Missing
   a segment boundary can add whole cycles. Once actual waits are measured, a
   separate user-facing fast-travel policy could transition to approach sooner
   when ready, preserving story movies and first-visit content. This changes
   presentation and needs explicit product choice; it is not CPU optimization.

Profiling constraint: container perf is present but cannot enable task-clock
(`No permission to enable task-clock`). No host permissions or sysctls changed;
use existing timers and timestamped logs instead of calling this a sampled CPU
profile. The new task does not repeat game-data verification.

A second texture-stage option is a temporary per-level prepared-layer cache:
current 128px/eight-mip RGBA layers cost87,380bytes each (~8.3MiB for100 textures).
Reusing those bytes and source alpha summaries across class atlases avoids repeated
filtering while retaining final atlas assembly. It does not remove duplicate GPU
layers, so share high/low atlas handles first. Preserve direct-from-source filtering
and rounding; recursive mip generation changes pixels. Cached output alpha is
already in GS units and must not be scaled twice. Keys need level/title ownership
and texture identity because numeric texture IDs overlap between worlds.

## Timestamp evidence changed the priority

The first two release runs exposed large unmeasured loader gaps. Veldin frontend
boot reached its level summary ~8.93s after engine exec, despite reporting only
200.3ms in the historical subtotal. Actual-default Novalis frontend boot reached
its summary at10.581s, despite reporting286.9ms. Novalis had32 persistent-program
hits and0stores; this initial gap precedes GLES initialization and cannot be
attributed to driver shader compilation.

Novalis chronology (seconds after engine exec): core WAD done0.276, gameplay
read0.296, gameplay reuse0.361, first HUD-bank read5.799, audio load finished10.577,
level summary10.581. Audio itself reported13.6ms. The gaps suggest two repeated
code-analysis paths: particle emitter classification (`gameplay::level_ports`
→ `LevelPorts::from_overlays`) and water table relocation (`LevelWaterData::load`).
An opt-in `RC_LOAD_TIMINGS=1` diagnostic was added to split these CPU loader stages.
It changes no loading policy or data; one local release rebuild is used for
attribution. No handheld build/deployment is requested.

`Relocation::new` rebuilds an index over every four-word target code window for
each reference overlay. Class-port lookup deduplicates references but repeats
that target index. Water caches parsed references yet repeatedly constructs
relocations for manager/sea lookups. Prefer transient, immutable index reuse
first: one target index, shared reference cross-reference tables, then memoized
function/data/copies queries per pair (including misses and ambiguous matches).
Preserve ordering, identity shortcut and exact matching/fallback semantics.
A bounded load-scoped cache avoids retaining every planet's analysis structures.
Only then consider portable persisted final lookup tables keyed by existing
trusted dataset provenance plus analysis schema/version; no repeated dataset
verification is required for this research or ordinary load.

A related correctness caveat: particle loading receives the destination level
but calls global `gameplay::level_ports()`, which selects the outgoing level until
swap. Make destination ownership explicit before caching or precomputing results;
do not freeze that accidental cross-level association into persistent tables.

Workflow note: the first diagnostic build was mistakenly requested with `dev`
(dynamic Bevy) in addition to `vertex-data-textures`, triggering unnecessary
compilation. Its owned Cargo process was stopped; the diagnostic candidate must
use the same static release `vertex-data-textures` feature set as the frozen
baseline. Do not compare a dynamic/dev build against the release baseline or
clear the existing build cache. A minimal host timestamp runner now consumes the
recorded baseline environment directly rather than importing executable helper
scripts with top-level side effects.

## Confirmed per-stage measurements

Static release timing candidate: `96b3b63a6776db4e6d98c387a8635fb1c7ba79efb9255876b9aed120a3e09f6f`,
`work/loading-research-20261115/timing-candidate/`. Build command is recorded in
its freeze.json. No gameplay optimization was applied, only opt-in timing.

| CPU loader stage | Novalis frontend boot | Pokitaru direct boot |
|---|---:|---:|
| Particle/emitter setup, including gameplay dispatch discovery | 5,519 ms | 5,138 ms |
| Water-data setup, including code/data relocation | 4,833 ms | 5,071 ms |
| All other loader stages combined | 512 ms | 484 ms |
| Complete CPU loader | **10,865 ms** | **10,693 ms** |
| First two stages' share | **95.3%** | **95.5%** |

These are loader timings, not total startup-to-playable times. Novalis core
expansion was227ms; HUD8ms, audio14ms. HUD repeats the same particle texture
parser, so its tiny duration supports attributing the particle-stage gap to
emitter/gameplay code classification rather than texture decoding. Source
inspection supports relocation/index construction as the leading water-stage
hypothesis; finer internal profiling would separate index construction from
individual masked-function/address queries.

Both enabled runs passed local GLES/640×480 capture and clean exit; root reviewed
Novalis intro credits and Pokitaru gameplay. Warm caches: Novalis32hits/0stores,
Pokitaru34hits/0stores. Audio/mixer was enabled, but the local container has no
physical audio output device; no audible assessment is claimed. Normal-clock
sampling remained approximately60 game ticks/s. FPS figures are not used as
loading metrics or extrapolated to the handheld.

The Novalis timeline also has a2.856s post-loader gap between map setup and the
camera-record log (11.769→14.625s after exec). This contains volume/camera setup;
`camera_ports` uses the same relocation machinery. It is a further candidate for
shared analysis, not a separately measured2.856s camera-only function timer.
Main-view pipeline tracing begins about15s after exec. Mesh build timers are
much smaller (Novalis actor149ms, props127ms, terrain69ms); atlas-off experiments
were pruned as a distraction from the dominant repeated analysis.

Evidence: `timing-default1-r2/`, `timing-heavy11/`, their `timeline.jsonl`,
`render.log`, `command.json`, captures/status and `phase-summary.json` under
`work/loading-research-20261115/`. The earlier `timing-default1/` accidentally
selected the old binary and is only a repeated baseline; no phase-attribution
claim uses it. Correct timing runs record RC_LOAD_TIMINGS and the candidate path.

## Normal-clock Novalis → Kerwan transition

Final `timing-travel1to3/` run passed clean exit, no relevant renderer/panic/error
markers, and a root-reviewed640×480 destination gameplay capture. Cache35hits,
0stores. It uses RC_SCREENSHOT_DELAY=75, not frame-exact capture or a gameplay
performance sampling window; host process lasted98.47s including startup/exit.

| Milestone | Seconds after game exec |
|---|---:|
| Automated ship-travel request | 20.608 |
| Transition SetLevel / flight begins | 36.292 |
| Destination background worker launches | 36.374 |
| Destination CPU loader finishes (approximately) | 43.907 |
| Flight completes | 46.890 |
| Final LevelStartup swap completes | 50.739 |
| Destination landing begins | 53.814 |
| Landing completes, gameplay mode0 | 66.277 |

Destination loader7,533ms includes7,017ms water setup (93.1%); particle setup is
only1ms here. The outgoing gameplay dispatch table was already cached, consistent
with the destination/global-identity caveat above. The final swap reports3,840ms,
and a further~3.075s passes before landing starts. Timestamp gaps of3.538s during
the swap and2.264s between map/camera logs are consistent with lazy destination
class/camera analysis, though internal per-function attribution is not separately
instrumented. Total post-flight pause before landing is6.924s.

The destination worker finishes before this sampled flight ends, so its7.5s is
not simply additive to user-visible travel time. The entire request-to-gameplay
interval is45.67s and includes takeoff/flight/landing content. Source shows a
minimum flight sequence and possible extra loops at readiness boundaries; this
single trace does not establish which seconds a faster worker alone would save.

## Recommended order and acceptance for subsequent work

1. **Reuse overlay analysis in memory.** Share target indexes and reference
   analysis across gameplay, water and camera lookups. Memoize exact pair results
   and fix explicit destination ownership. First measure this on the same local
   startup/travel cases; compare resolved dispatch/address/camera/water tables
   against the baseline, including missing/ambiguous results. Measure peak memory
   and release temporary indexes at the loading boundary. Do not disable gameplay,
   water, cameras, audio or analysis correctness to obtain faster timings.
2. **Persist compact resolved lookup tables if meaningful analysis remains.**
   Generate once locally from the existing game dataset, keyed by trusted dataset
   identity and matching/registry version. Unlike GLES binaries, these derived
   address/dispatch tables can be portable across devices using the same game
   revision. Fall back to the existing matcher for unsupported/missing entries.
   Measure output size before choosing a storage cap; avoid serializing all
   large transient indexes or doing recurring dataset revalidation.
3. **Decouple title startup from hidden gameplay-world construction.** Still a
   real architectural opportunity, but it overlaps the analysis costs above:
   do not add its hypothetical savings to the same saved work twice. Preserve
   New Game, Load Game, Quit Game, menus and first-visit movies.
4. **Then share high/low actor atlases and remove duplicate reads/parsing.**
   Useful lower-cost CPU/memory improvements, currently much smaller than lookup
   discovery. Decompression/preprocessed-asset disk caches are lower priority
   until measurements show they justify extra SD2 traffic/storage.
5. **Treat shorter flights as a separate presentation option.** Changing authored
   animation duration may improve perceived travel time, but does not fix the
   measured multi-second CPU pauses. Preserve story content by default.

No production optimization, handheld use, installation or game-data verification
occurred. Only opt-in loader diagnostics and this research record changed tracked
source. No guarantee of a particular handheld speedup is made from x86/Mesa
measurements. Further tests were stopped once the three planned attribution runs
explained the dominant work; no atlas-off or all-planets matrix was run.

Workflow follow-up: future runs should consume recorded JSON environments and
exact successful build commands, not import old executable helpers or reconstruct
feature sets. Keep phase attribution as the stopping criterion. Remaining timing
gaps are recorded honestly instead of triggering another broad profiling cycle.
