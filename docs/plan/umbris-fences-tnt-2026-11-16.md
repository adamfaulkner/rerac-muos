# Umbris invisible fences and TNT explosion stalls

User reports invisible collision walls in Qwark’s sweeping-machine-gun course,
and severe TNT explosion drops despite the installed persistent shader cache.

## Reproduction and correction

The identical local level07 views in
`work/umbris-tnt-20261116/guns-shrubs-{off,on}/frame.png` reproduce missing
barbed-wire fences under `RC_NO_SHRUBS=1`. Camera is
`310,174,60,298,204,48`, fixed frame120, no performance timing.
Class237 is barbed wire (texture12); class236 supplies its matching support
posts (textures7–11), with coincident placed origins. Both must survive the
foliage reduction. Class236 has a distant billboard, so billboard generation
must use the same structural selection as both mesh paths.

The earlier all-planet audit screened horizontal walking surfaces; it did not
establish visibility of vertical collision walls. Its empty collision-sample
lists for these fence classes are not evidence of absent collision. Preserve
existing sampled evidence rather than repeat the broad audit.

Source correction currently preserves236/237 in the shared shrub policy and
uses that policy in billboard generation. Candidate build/visual check pending;
not installed. The second matched view (`guns2-shrubs-{off,on}`), camera
`300,218,60,282,248,49`, retains visible solid walls in both versions. Do not
restore adjacent metal detail classes243/245 merely because of their material.

## TNT attribution

A real level07 fixture hits placed TNT321 at tick480 and327 at720, producing
two separate six-crate explosions. Normal clock, audio on, warm local GLcache,
640×480 installed renderer policy; camera `310,174,60,304,184,49`.
Frozen baseline: loading combined candidate SHAe49d78f6 (direct gameplay).
Evidence: `work/umbris-tnt-20261116/tnt-warm-diagnostic/`.

Local15s window:383.61FPS,900game ticks (59.99Hz), maximum6.163ms.
Particle peaks1547/1531; no pool exhaustion. New debris/flash mesh builds each
under0.1ms. First explosion queues particle depth-writing pipeline52; it uses
the same shader definitions/layout as existing non-depth-writing pipeline51.
There is no GLbinary load/store at that event: depth state is outside the GL
program key and the in-memory program is reused. Do not describe this as a
missing persistent shader binary. Desktop results do not identify the Mali
bottleneck or certify native smoothness.

Next: same two-explosion profile on installed native e1e5, no game-binary copy.
Use isolated saves/settings, existing SD2 cache, preserve production selection,
and clean only the named owned run afterward. Do not alter gameplay spawning,
RNG, collision, audio or particle counts without evidence and an explicit design.

## Native baseline and candidate

Installed e1e5 ran both stacks:15.014s,473frames,897actual ticks,31.50FPS,
p95 46.56ms,max89.80ms,59.75Hz.32GLcache hits,0stores. Both particle peaks1547.
New actor mesh construction remains below0.4ms each. During the second burst,
render-submit block mean20.480ms wall versus11.714ms CPU, compared with roughly
11ms wall/10.5ms CPU normally. Particle update/build block means remain under
1ms each. This suggests rendering backpressure; block means are not individual
GPU timers. Existing A-pass rejection already skips almost all spark depth draws.

End screenshots match local/native but show the aftermath. Fixed local frame510
(`tnt-effect-frame`) confirms the right-hand explosion, partially cropped, with
the second TNT stack still visible left. These are six-crate stress fixtures,
not a claim about every single TNT box or camera distance. A following one-frame
serialized draw profile targets the second explosion at the end of its window.

Baseline evidence under `shader-cache-umbris-tnt-20261116-level07-firstuse/`.
Run exited unforced/runtime-clean; exact SD2 run directory collected and removed.
An initial noncanonical name blocked collection; `fix_name.py` renamed only the
completed owned run under the play lock. Collector allowlist was not weakened.

Experimental `RC_REDUCE_CHILD_SPARKS=1` extends the existing distant spark
reduction to nearby additive type11 children, using the same stable half-slot
selection. Default off. Roots, potential depth writers, other particle kinds,
normal blends, simulation, FLAG_DRAWN, RNG, damage and audio are preserved.
It reduces visible spark density, not simulated particle count. Omitted/submitted
counts are logged. Compare off/on in the same fence-fixed binary; comparing with
the installed fence-less baseline would mix correctness cost with effect savings.
Focused test/build and local appearance/performance checks pending. No new
production installation or default quality change yet.

The first serialized-profile attempt (`level07-pull`) finished cleanly but its
GL diagnostic target was suppressed by logging; it supplies no draw attribution.
Corrected `level07-pause` explicitly enables `wgpu_hal::gles::egl=info`.
That profile identifies the stride4 particle program as the largest completion
wait:3draws/20,736elements,0.158ms call,23.210ms completion wait. Initial prior-work
wait29.909ms is separate. glFinish serializes draws: these are attribution costs,
not normal-frame GPU timestamps or additive estimates. Both exact test directories
were collected and cleaned, preserving the selected installation and saves.

## Build and delivery candidate

Local candidate7bd60fd5... passes the corrected fence view and fixed510 spark
comparison; the latter changes665pixels at the cropped right-hand blast edge,
maximum channel delta21. This confirms a retained blast, not whole-screen
appearance coverage. Normal-clock10s local off/on393.95/392.68FPS, p95
4.145/4.183ms, max5.472/9.412ms: no demonstrated desktop speedup.
Protection test1passed; renderer-profile tests4passed; diff whitespace check clean.

ARM build passed342.96s: `work/handheld/20261116T062531Z-build-8ac73453bbac/`,
executable326338e53178f7e7a1b809416bdcfd486e14f9d6940e0c803bda206d700b5e7b,
86,534,304bytes. Host-only `native-enabled-candidate` derives the identical
executable with schema27 reduce_child_sparks=true asset; derivation recorded
in build-info. Control/reduced native runs explicitly override0/1 on this SAME
binary. This avoids a second executablebuild/copy when promoting an accepted
setting. Source config remainsfalse pending acceptance.

Retired oldest backupbd74 through its completed deploymentreceipt. Published
candidate738b2d887991771b5434c8b2034d025943bd135deb5d420ae9ca8f517cd7d924
with6,914,475-byte deltaarchive from selectede1e5. Deployment receipt:
`work/handheld/20261116T063218Z-deploy-81cdfeb809b9/deployment.json`.
Selectede1e5 and backup1bd16 remain; no productionselection changed yet.
Native matched acceptance is running; do not infer a win from local or old
fence-less baseline measurements.

## Accepted and installed

Matched native15s runs use the same fence-fixed executable and renderer flags,
with only RC_REDUCE_CHILD_SPARKS0/1 changed. Both finish unforced with clean
runtime/memory cleanup and reviewed640×480 fence views.

| Measurement | Control | Reduced child sparks |
| --- | ---: | ---: |
| Average FPS |35.02|35.26|
| p95 frame ms |40.03|37.54|
| p99 frame ms |81.32|66.07|
| Maximum frame ms |100.68|71.46|
| Actual game ticks/sec |59.66|60.00|

Both explosions improve in the frame-interval trace, rather than only one
isolated maximum. Approximate first-burst second3 has mean40.2→36.7ms,
max81.9→71.5ms; second-burst seconds7/8 have mean40.6/38.6→38.7/34.8ms,
max100.7/83.4→70.1/68.8ms. These are window-relative one-second bins, not exact
per-event CPU/GPU measurements. One matched pair supports this reduction for
this fixture, not an exact universal speedup. Average FPS is essentially flat;
spikes are mitigated, not eliminated. The remaining71ms frame is an open target.
The reduced run retains1547 simulated particle high-water,35 GLbinary hits and
0stores/cache errors. Do not infer no lookup-cache writes from uncounted logs.

The initial reduced collector exited143; retry collected the SAME completed run
successfully. Application/controller result was0 and clean. Both exact control
and reduced SD2 run directories were removed after collection.

Accepted the visual tradeoff; tracked schema27 profile now matches the tested
config-enabled asset byte-for-byte. No second ARM build or executable transfer.
**Ports → ReRAC now selects738b2d887991771b5434c8b2034d025943bd135deb5d420ae9ca8f517cd7d924**.
The installed fence fix includes nearby meshes and distant post billboards.
The render-only child-spark setting applies generally; no change to shadercache
identity, collision, damage, spawning, RNG, audio or player input.

Installation receipt: `work/umbris-tnt-20261116/install-receipt.json`.
Before/after snapshots confirm settings and brightness unchanged. Existing
memcard untouched. Retained game releases: current738b2 +backups e1e5/1bd16;
required shared runtime/helper releases retained. Oldbd74 retirementreceipt:
`work/handheld/20261116T063202Z-guarded-retention-72bd262c2309/cleanup-receipt.json`.
Deploymentstage cleanup:
`work/handheld/20261116T063801Z-guarded-retention-85a90935876c/cleanup-receipt.json`.
No owned test left running; console returned to idle menu. No commit requested;
code/docs remain uncommitted alongside the preceding loading optimizations.

## Workflow follow-up

Astra workflow-only review recommends canonical run IDs, explicit required log
namespaces and expected diagnostic output in the execution manifest; finish
helper renames in test references before compilation. Retain frozen-binary
profiling, config switches prepared before ARM build and same-run collection
retries. These address observed avoidable retries, not shipping-code changes.
