# Global opaque-prop optimization: multi-area audit and adoption

## Decision

On November14 UTC (November13 local), the user stopped the requested all-planet
sweep and directed global adoption unless there was a significant slowdown.
At that point, **27 qualified areas across nine levels** had completed matched
ON/OFF comparisons. Nineteen areas gained at least3% average FPS; the worst
average-FPS loss was1.46%. The Veldin-only conclusion was too narrow.

Enable the existing exact-opaque fixed-prop split globally through the default
`auto` policy. Keep explicit `RC_TIE_OPAQUE_SPLIT=0` as an opt-out. No new geometry
reduction, alpha threshold, shader algorithm, audio change or framebuffer scheme
is introduced. Eligibility still requires exact opacity for every vertex color
and the complete source texture mip chain; morphing geometry remains excluded.

This is a pragmatic adoption decision, not completion of the original19-level
audit. Levels09–18 were not reached in this expanded sweep. The earlier single
starting-route samples on Gaspar09/Pokitaru11 were approximately neutral and do
not constitute three-area coverage. Do not resume the cancelled sweep or demand
a new final-artifact benchmark before installing this policy-only change.

## Qualified results

Each entry is the percent change in average FPS, ON versus OFF. Area numbering
refers to the frozen manifest and documented replacements below. All runs use
native640×480, Reduced detail, audio on, existing per-planet LOD policy and normal
clocks. These are sampled areas, not whole-planet minimum frame rates.

| Level | Area0 | Area1 | Area2 | Median gain |
|---|---:|---:|---:|---:|
| 00 Veldin | +42.4% | +32.5% | +28.4% | +32.5% |
| 01 Novalis | +13.5% | +11.3% | +0.9% | +11.3% |
| 02 Aridia | +16.9% | +6.2% | +6.9% | +6.9% |
| 03 Metropolis | -1.5% | -0.2% | +71.3% | -0.2% |
| 04 Eudora | +12.4% | +7.7% | +5.5% | +7.7% |
| 05 Rilgar | -0.3% | -1.5% | +4.4% | -0.3% |
| 06 Blarg Station | +6.0% | +3.9% | -0.3% | +3.9% |
| 07 Umbris | +0.5% | +17.7% | +1.1% | +1.1% |
| 08 Batalia | +17.6% | +22.4% | +23.0% | +22.4% |

No significant average-FPS regression was observed in these27 areas. Five pairs
did show worse p95 frame times: Novalis2 +23.0%, Aridia1 +25.8%, Metropolis0
+11.4%, Blarg0 +10.0%, Blarg2 +7.1%. Those are single-pair observations, not
confirmed repeatable regressions; retain them as playtest risks. Global adoption
does not mean every frame-time metric improved. No planet exception is selected
from a roughly neutral average-FPS result.

Metropolis2 had the largest gain (23.861→40.866 FPS). Existing logs show the same
45,432 selected world indices and469,677 resident prop vertices, with similar
actor/audio activity. Mean eglSwapBuffers differed21.151→0.312ms; the cause is
not proven to be shader cost rather than presentation backpressure. A reversed
repeat was planned but cancelled with the sweep; do not call that magnitude
independently confirmed.

Batalia2 improves23.099→28.405 FPS but actual simulation remains56.05→56.41Hz.
This optimization alone does not meet30FPS/full-speed gameplay in every area.

## Per-area evidence

p95 values are milliseconds. Actual simulation Hz is Game::counter, not the
fixed-schedule counter. A dagger means Hz covers the whole intro+gameplay run,
while FPS/p95 score only the final settled gameplay interval.

| Level/area | FPS off→on | p95 off→on | Actual Hz off→on |
|---|---:|---:|---:|
| 00/0 | 27.26→38.82 | 55.26→35.25 | 59.55→59.55† |
| 00/1 | 24.97→33.09 | 54.98→36.73 | 59.78→59.77† |
| 00/2 | 31.77→40.80 | 40.26→35.36 | 59.66→59.67† |
| 01/0 | 26.99→30.63 | 52.56→42.39 | 60.02→60.04 |
| 01/1 | 28.73→31.98 | 51.95→34.85 | 60.02→60.00 |
| 01/2 | 34.12→34.43 | 37.81→46.50 | 60.01→59.80 |
| 02/0 | 30.01→35.08 | 36.51→35.76 | 60.02→60.01 |
| 02/1 | 32.46→34.46 | 37.94→47.71 | 57.92→57.58 |
| 02/2 | 38.54→41.19 | 36.49→34.93 | 59.99→59.99 |
| 03/0 | 32.46→31.99 | 40.22→44.81 | 59.83→60.01 |
| 03/1 | 35.90→35.82 | 33.14→32.18 | 60.00→60.02 |
| 03/2 | 23.86→40.87 | 58.26→29.42 | 59.85→60.00 |
| 04/0 | 29.94→33.66 | 40.16→36.56 | 59.98→59.99 |
| 04/1 | 34.35→36.99 | 39.97→38.71 | 60.00→59.96 |
| 04/2 | 47.53→50.16 | 32.83→31.34 | 59.99→59.99 |
| 05/0 | 33.08→32.99 | 34.07→33.90 | 60.00→59.98 |
| 05/1 | 40.28→39.70 | 28.61→29.74 | 59.74→59.77 |
| 05/2 | 27.57→28.78 | 50.45→42.73 | 59.73→59.76 |
| 06/0 | 29.74→31.53 | 38.48→42.32 | 60.00→59.99 |
| 06/1 | 35.74→37.13 | 40.93→38.22 | 59.99→59.92 |
| 06/2 | 39.87→39.77 | 36.67→39.28 | 59.99→59.98 |
| 07/0 | 42.47→42.68 | 33.39→31.90 | 59.71→59.71† |
| 07/1 | 35.78→42.11 | 37.19→35.50 | 59.80→59.81† |
| 07/2 | 38.98→39.43 | 31.91→30.63 | 59.70→59.68† |
| 08/0 | 22.37→26.30 | 56.15→57.45 | 59.79→59.80† |
| 08/1 | 28.20→34.50 | 55.68→38.09 | 59.76→59.81† |
| 08/2 | 23.10→28.40 | 59.05→40.86 | 56.05→56.41 |

## Method and exclusions

The original plan froze57 candidate positions before timings: ordinary start
plus two widely separated checkpoint regions selected by maximum minimum XY
distance (at least30units). Veldin and one Eudora location used crate landmarks
where checkpoint coverage was insufficient. Neither FPS nor opaque-triangle
counts selected positions. Every ON/OFF pair used the same release, region,
camera mode and neutral input. Pair order alternated by level+area+repeat.

All runs reused installed release8b0f597a3fbb805b0926886db009b1372ee8a2f8d88c33544bbde322fb035a71,
executable4ccd8764b781a6de932951828c2550d920767b979c0e7c35b594464b18f91ddd.
No game/runtime binary was transferred during the audit, and no dataset
provenance was reverified. Every completed disposable SD2 run was collected and
exact-cleaned. There are74 collected runs:54 form the27 accepted pairs;20 are
retained as invalid timing or framing evidence.

Ordinary samples measure30seconds after pipeline readiness and5seconds warmup.
Veldin repeat1 collects60seconds and scores complete intervals starting after30s.
Umbris and Batalia conversation replacements collect70seconds and score intervals
starting after40s. The crossing interval is discarded; FPS uses actual retained
duration and percentiles use the engine nearest-rank rule. Original performance
JSON is unchanged. Log timestamp bounds prove scene completion before the cutoff;
unclosed scenes, later scene/travel events, deaths, frozen heroes, scripted gold
bolt pickups and runtime errors invalidate a sample.

Veldin scene4 and Umbris scene0 are mandatory fresh-game introductions. Batalia
area0 scene0 moves only the NPC; area1 scene3 settles Ratchet beside the same NPC
with at most10.2units displacement. Its Infobot price prompt is ordinary HUD and
does not pause gameplay. The settled samples preserve distinct regions.

Fixed fly views initially used an eye6units behind/+4Z; v2 aimed closer to the
hero. Valid paired views remain accepted. Obstructed views were replaced: Veldin2
and Eudora2 reverse the view, Blarg1 uses a shorter/lower eye. Rilgar1 originally
triggered a gold-bolt pickup/relocation; replace checkpoint1034 with1032 at
(223.39854,223.3955,45), yaw1.0053089. Umbris1 roof obstruction was solved with
the existing normal follow camera. Source confirms RC_HERO_AT precedes hero and
camera initialization; the normal camera performs collision avoidance. All
Batalia samples use that same follow-camera protocol. Different accepted areas
therefore have different camera modes; paired arms always match.

An apparent missing hero in the first Novalis image review was a viewing error:
unchanged original PNGs have identical hero pixels. No rerun was required. A
host SIGTERM interrupted collection of Batalia0 OFF repeat1; the independent
device job finished cleanly. Its original results were recovered and exact-cleaned
without replay. Sandboxed ps cannot see host orchestration processes; inspect
those in the same elevated context when recovery is actually needed.

## Reproduction and custody

Host evidence root: `work/handheld/opaque-prop-audit/`. `areas-v1.json` through
`areas-v7.json` preserve frozen scenario revisions; `runs.jsonl` stores measurements,
`reviews.jsonl` stores qualification decisions, and `accepted-at-adoption.json`
freezes the27 accepted pairs. `protocol-before-adoption.md` retains the full
pre-adoption protocol history. Device runs/captures live in corresponding host
`work/handheld/native-pipeline-experiments/*propaudit*` directories.

Runner: `run_level.py MANIFEST LEVEL REPEAT [AREA_LIST]`; contact sheets:
`review_sheet.py LEVEL REPEAT`; summaries: `summarize.py`. Do not run the remaining
queue merely because these commands are documented: the user explicitly stopped
the sweep. Accepted scopes are00 r1 v4;01 r0 v1;02/03 r0 v2;04 areas0/1 r0v2 and
area2 r1v4;05 areas0/2 r0v2 andarea1 r1v5;06 areas0/2 r0v2 andarea1 r1v6;
07 areas0/2 r1v2 andarea1 r2v7;08 area2 r0v7 andareas0/1 r1v7.

Root owned code/helpers/conclusions; Luna operated builds/tests/device runs;
Astra advised methods/source questions; a separate Astra reviewed workflow only
at30-minute checkpoints. The final adoption needs only the focused policy test,
one standard ARM build, delta deployment and settings-preserving Ports update.
Retain current plus at most two older game candidates on SD2; reuse runtime,
preserve saves/settings, and perform no additional performance sweep.
