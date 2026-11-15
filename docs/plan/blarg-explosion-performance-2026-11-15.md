# Blarg escape explosion stalls — 2026-11-15

User reports extreme frame-rate drops when things explode, particularly during
the Blarg warship self-destruct. Investigate before selecting a fidelity cut.

## Reproduction and strategy

`RERAC_TEST_BLARG_ESCAPE=1` is a save-disabled test fixture, level6 only. After
normal initialization, tick120 sets the launch tube1118 to its completed state7
and escape controller1108 to state2. The existing controller then runs its camera
flight, group activation, vent explosions and countdown. It omits the tube ride
and its preceding dialogue; it is not a full mission or audio-fidelity test.
Astra source review confirmed tube7 is inert and controller scheduling is valid.

Initial candidates: type11 spark simulation, transparent pixel overdraw,
flash/light publication, cold pipeline creation, and audio waits. Vents1512
spawn three root sparks, which can branch to93 records, plus two flash mobys
and a light. Vent explosions themselves pass sound=-1; music/controller blasts
and dialogue still run. Keep audio on and preserve the simulation/RNG stream.

Initial local baseline: `work/blarg-explosions-20261115/baseline`, diagnostic run
`runs/blarg-escape-perf-20261115T180322Z`. Native640×480 production effects mode,
Reduced detail, async audio and isolated saves/settings/cache. Actual GLES3.2.
The old generic local helper omitted `RC_FAST_EFFECTS`; this task's runner sets
it and the other installed renderer/audio/thread policies explicitly.

Type11 peaks at221 records at tick660. In the first escape's tick300–1000 range,
measured local particle update peak is about0.12ms per call, sprite construction
0.052ms per main frame, scheduler0.425ms per call. These desktop CPU values do
not establish Mali GPU cost. First death at tick1143 causes a reload and a second
fixture activation; the30s aggregate and its death-associated241ms outlier are
not clean optimization comparisons. Subsequent clean comparisons use10s windows
(after5s warmup) to end before this unattended death.

First strategy to screen: in the particle **color-only B pass**, discard zero
alpha and additive black fragments before display-color conversion/blending.
These contribute exactly zero under the existing premultiplied blend. Leave
the depth-writing A pass untouched; ordinary black pixels with nonzero alpha
must remain because they darken the destination. No spawning, timing, collisions,
audio, or RNG changes. Compare fixed-frame images and bracketed clean timings;
only then decide whether native A/B testing is warranted.

## Initial screening status (superseded below)

The first local shader experiment used isolated assets under
`work/blarg-explosions-20261115/zero-alpha`; it was subsequently rejected.
The native causal finding and revised prewarm strategy below supersede it.

## Local screening completed

Frame450 and660 baseline/candidate captures are pixel-identical (all307,200
pixels, maximum channel delta0); root reviewed the baseline views. Capture900
shows the normal escape area after the camera flight. Visible content differs
across these views; do not equate particle counts with visible pixel coverage.

Clean normal-clock10s A/B/A:391.576 /387.774 /391.033FPS; p95 4.023 /4.076 /
4.031ms. Each advances600 actual game-counter ticks with no death/reload. The
candidate is about0.9% slower on desktop; **no local performance win**. Astra
recommends one bounded Mali A/B to resolve this hardware-specific fragment-work
hypothesis, keeping production defaults unchanged. CPU curve caching is deferred
because the current desktop profile does not justify it.

The opt-in `RC_PARTICLE_SKIP_ZERO=1` now selects the candidate shader via a
specialization definition. Default0 retains the existing shader. ARM build
`work/handheld/20261115T181245Z-build-c8cd941ec8bd` is in progress, using the
established PGO/ThinLTO command. A focused test filter mistakenly named
`particle_render::tests` and matched0tests (compile passed); actual tests are
`particle_render::angle_tests`, scheduled after ARM compilation. Never report
the empty filtered run as passed test coverage.

Native plan: preserve selectedbd74 and backup37e7; retire experimentalb574 under
the standing three-release retention instruction, then deploy one binary delta
frombd74. Test controls and candidate using environment overrides, isolated
SD2 lab runs, explicit saves/settings/cache0, audio1, native640×480, normal clocks.
No production installation requested. A diagnostic serialized draw profile at
run end is only useful if its scene still exhibits the relevant effects; it is
not an additive normal-frame GPU timing measurement.

## Native causal finding and revised strategy

Control artifacts: `work/handheld/native-pipeline-experiments/blarg-explosions-20261115-control`.
29.294FPS, p95 35.261ms, **max1879.014ms**, actual49.090 game-counter Hz.
The extreme frame is interval77, ending3.968s into the10s window. The
render_submit stage includes synchronous pipeline-queue processing before the
render-graph scopes. Its excess in the affected60-frame block is about31.5ms
per frame (~1.9s total); particle update/build remain sub-millisecond per frame.
These scope values are means over60 main frames, not totals for the block.

Traced repeat `blarg-explosions-20261115-control2`:28.161FPS, p95 38.227ms,
max1894.336ms. Pipeline IDs52/53 become ready together at frame194 following
GL shader compilation/linking: `moby.wgsl`, `DISPLAY_BLEND_MIX`,
`GS_ATEST_FAIL` / `GS_ATEST_PASS`, AREF96, RC_FAST_EFFECTS, stride40. They are
`EffectLowAlpha{96}` and `EffectTested{96}`. Local tracing finds the same late
pair; additive-only prewarming does not address this pair. This is the primary
confirmed first-use stall, rather than expensive type11 simulation. It does not
rule out additional sustained rendering costs during a played escape.

Both native runs exited cleanly and their exact SD2 run directories were removed.
The zero-alpha fragment candidate is removed from tracked source (frozen local
and ARM evidence retained): no demonstrated win and it does not address this
stall. No polynomial, LUT or particle simulation approximation was introduced.

Revised implementation: prewarm only the two common flash pipelines during load
for the existing planet-performance preset, across levels. Reuse zero-area
proxies, private identity buffers, exact main-view pipeline readiness checks,
and existing level-unload ownership. No real actors, RNG draws, particle/audio
changes, or image-fidelity reduction. Existing unrelated additive/fade/ordinary
policies stay unchanged. `RC_MOBY_EXPLOSION_PREWARM=0` is a matched opt-out;
`=1` forces the pair. Normal desktop defaults remain unchanged. The tradeoff is
moving the compilation work into loading rather than removing its cost.

Focused moby-prewarm tests9/9 pass, including a new policy/deduplication guard.
New local release and4-planet image/trace validation are in progress before the
revised strategy's native test. Installed production remainsbd74.

## Workflow review

Workflow-only Astra recommends defining the exact scene/window and expected
test count before batching; death/reload contaminated the first30s aggregate
and a misnamed test filter initially selected0tests. Use causal native evidence
to choose subsequent ARM candidates. The first ARM binary also carried the new
escape fixture absent from the installed build, so the review cannot establish
that this build was avoidable. Independent desktop/native GPU runs can overlap;
competing Cargo jobs and GPU performance runs remain serialized.


## Revised strategy: local validation

Frozen candidate `work/blarg-explosions-20261115/prewarm`, executable SHA256
`b1a1c10d48b9748f6ad60f9b144d5656534eb22fcfbcdecf8a0d93969b08de42`.
Same-binary on/off captures at Blarg frames450 and660 are pixel-identical
(0/307200 changed pixels, maximum channel difference0). Enabled: both exact
main-view AREF96 flash passes report ready after6frames, before the fixture
handoff at tick120; pipeline traces show readiness by render frame4/0.292s.
Disabled: the pair first appears at render frame370/1.473s, after the handoff.
The enabled arm does not recreate these variants later in the captured window.
Root reviewed the enabled450 image: visible flash in the green escape corridor.

On/off evidence pairs under `work/blarg-explosions-20261115/runs/`:
- frame450: `scene-flash0-frame-20261115T183441Z` / `scene-flash1-frame-20261115T183504Z`
- frame660: `scene-flash0-frame-20261115T183524Z` / `scene-flash1-frame-20261115T183544Z`

The ARM candidate subsequently passed the matched10s native escape test below.
Production remains selectedbd74; this is experimental validation, not a Ports
installation. Other first-use pipelines and sustained explosion rendering costs
are outside what this two-pipeline fix establishes.

Four-level local coverage completed: all10 captures succeeded at640×480 on
GLES3.2, with pixel-identical off/on pairs. Additional levels0/1/5 also report
both exact AREF96 passes ready. Root visually reviewed one enabled image per
level. Additional pairs: level0 frame600,183818Z/183837Z; level1 frame600,
183857Z/183916Z; level5 frame180,183937Z/183956Z (same run-name prefix above).
These are fixed-frame visual/readiness checks, not desktop performance claims.


## Native fix validated

ARM build `work/handheld/20261115T183804Z-build-cd4d63525cdd` passed in347.124s.
The host wrapper returned143, but its live Cargo/xtask children completed and
packaged successfully; no restart was needed. Executable SHA256
`6b628d8c9e201a1a7aed1e9071ebd48ee892b88c4293f285303bfc6453a32987`.
Deployed by8,280,026-byte delta frombd74; receipt
`work/handheld/20261115T184510Z-deploy-ea99695c83ef/deployment.json`, release
`defb378e09913e879b17ac843d62078347677d3b3e4b653e74d3bc718cb1d03d`.
Retired only prior experimentalcb74 via guarded retention184452; kept selected
productionbd74 and backup37e7. Production selection/saves/settings unchanged.

Native evidence: `work/handheld/native-pipeline-experiments/blarg-explosions-20261115-prewarm`.
10.003599s,354frames, **35.387FPS**, p50 28.341ms, p95 36.562ms,
p99 49.324ms, **maximum53.142ms**. Actual600 Game::counter ticks = **59.978Hz**.
Compared to initialcontrol: max1879.014ms →53.142ms; actual49.090Hz →59.978Hz.
Both exact AREF96 passes ready after6frames, before fixturetick120; late flash
compilation no longer interrupts the escape. Controller passed with application
exit0, no timeout/force, runtime and memory clean. Root reviewed captured640×480
frame: normal escape countdown42.85, enemies/steam visible. Audio remains enabled.

Average FPS rose29.294→35.387, but this is not a uniform21% rendering speedup:
removing the stall advances simulation farther in the same10s wall-time window,
so the cameras/effect densities differ. p95 is slightly higher35.261→36.562ms;
steady rendering cost is not reduced by this fix. The strong result is removal
of the reproduced1.9s freeze and recovery of the intended60Hz simulation.

Strategy: retain the two-pass loading-time prewarm for the handheld preset.
No fidelity, particle-count, RNG, gameplay or audio reductions are required for
this reproduced stall. Compilation cost moves into loading. This does not prove
a whole played escape is hitch-free, nor cover every explosion shader variant.
If sustained slowdown remains during play, profile that specific warm phase
and use its CPU/driver/draw breakdown to choose the next change. Do not begin
with speculative simulation approximations or broad new test matrices.

Final cleanup: exact prewarm lab run removed after collection; both new184510
and old181939 deploy staging metadata removed with guarded receipts
`work/handheld/20261115T184845Z-guarded-retention-b598b01d2e11` and
`work/handheld/20261115T184858Z-guarded-retention-db33d8b8e01f`.
Productionbd74 remains selected, three game releases retained. Full native log
is284556bytes/802lines, intact startup-to-EGL-cleanup, actualMali-G31 GLES3.2.
No late AREF96 mix variants after fixture handoff. Async audio:30plays,
5underruns,0droppedframes; audio remained enabled, but do not claim zero
audio glitches or a new audible quality assessment. `git diff --check` passes.
