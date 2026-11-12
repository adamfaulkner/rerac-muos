# Native-resolution experiments — 2026-11-11

User priority: investigate point 1 of the native-resolution research first:
retain 640×480 pixels while reducing geometry. Then investigate copies,
fragment work, sky overdraw, opaque/cutout ordering and display pacing.
Audio remains enabled. These experiments do not change the installed Ports
configuration or user saves.

User coverage requirement, November 11: test the selected optimizations on
at least four planets, not the full planet sweep. Use Veldin (00), Novalis (01),
Gaspar (09) and Pokitaru (11). Compare matched Reduced-detail controls and the
selected combination on the same candidate; retain each scene's terrain LOD
policy. Novalis's existing control can be reused. Veldin includes opening
dialogue, so label that route accordingly. Keep the Novalis-only sky omission
probe separate from any general-purpose optimization. Four short routes build
confidence, but do not establish correctness across every scene or a full game.

## Method and storage

Initial geometry/shader screens used installed game
`00071b910e33b29ca7add9c75ad19d3706c3c2f3f5a284a69bac41eb66188b32`.
Pipeline and subsequent texture/sky/four-planet comparisons use candidate
`70f7805ec8d4e4435321b6c9833387e3acf04efb7a82d5c7630fedb0d0824606`.
Both use runtime `5badaa580dd704761c5b4c2488df74bdecabb3241da018661618f1472204dafe`.
Reuse the shared runtime image in place. Each disposable wrapper copies only
the small Python runtime; no game binary, runtime image or dataset is copied.
Use isolated settings, no save card, native pixels, audio, AA off and the same
30-second camera route. Collect evidence to the host, then remove exact owned
SD2 wrapper paths under the idle play lock. Never repeat dataset verification.

Root owns code and experiment decisions; Astra supplies ideas and Luna operates
the tests. Consult the separate workflow Astra after 30 minutes of active work;
its remit is iteration efficiency, not program optimization.

## Presentation attribution, completed Novalis sample

An already queued attribution run precedes the geometry comparison. Evidence:
`work/handheld/native-pacing-diagnostics/native-pacing-20261111-level01-480p/`.
Device wrapper: `/mnt/sdcard/rerac/lab/runs/native-pacing-20261111-level01-480p`.
Both diagnostic wrappers were removed after host collection; receipt:
`work/handheld/native-pacing-diagnostics/cleanup-device-20261111.log`.

With command and CPU diagnostics enabled, Novalis measured 20.793 FPS and
58.847 actual Game-counter Hz. The controller finished unforced with clean
runtime/memory teardown. Completed-present windows were approximately
20.1–21.3/s; mean swap calls ranged 0.130–11.085 ms. Therefore a universally
slow swap call is not established. In late windows, submit-driver was roughly
31 ms wall / 16 ms marker-thread CPU. Texture-upload calls consumed about
1.3 seconds and draw calls about 1.1 seconds per five-second interval.
These are CPU-call durations including waits, not GPU timings; nested buckets
and schedule windows must not be summed. Instrumentation is diagnostic only.

Veldin's paired diagnostic completed at 20.952 FPS / 56.527 actual Game-counter
Hz, with p95 68.407 ms. This still includes the opening dialogue; do not present
it as a pure gameplay result. Its evidence is in the sibling
`native-pacing-20261111-level00-480p` directory. No presentation-policy change
was made: both already use EGL interval zero.

## Geometry screening

Host runner: `work/handheld/native-geometry-experiments/queue_run.py`.
First compare `1 maximum` against `1 reduced` (Novalis). Both explicitly use
terrain LOD0, matching Novalis's current policy. If needed, `1 reduced 1`
requests medium terrain separately. Keep geometry and detail changes separate.
Other planets already select medium terrain automatically; preserve their
policy when extending this runner beyond Novalis.

Completed Novalis results (actual Game-counter Hz, not fixed-schedule Hz):

| Native setting | FPS | Mean ms | p95 ms | Actual game Hz |
|---|---:|---:|---:|---:|
| Maximum, terrain LOD0 | 20.794 | 48.090 | 58.958 | 58.750 |
| Reduced, terrain LOD0 | 22.164 | 45.118 | 56.378 | 59.593 |
| Reduced, terrain LOD1 | 22.280 | 44.883 | 57.514 | 59.513 |

Reduced gains 6.6% in this sample. Actor low-detail selections become active;
world-index counts change relatively little. Medium terrain has no fallback
fragments and does reduce the selected index count, but gives only 0.116 FPS
more, not a useful speed improvement. Subsequent screens retain LOD0. All three
wrappers were cleaned after collection; receipts are in the geometry evidence
directory. These are short sampled-route results, not whole-planet coverage.

Maximum does not undo the baked prop medium/far geometry policy. Existing
startup logs report asset totals, not necessarily submitted triangles. Detail
changes must be assessed by actual performance and screenshots, rather than
assuming the 1000× LOD multiplier controls every world mesh.

## Subsequent screens prepared

`work/handheld/native-shader-experiments/queue_run.py LEVEL DETAIL LOD VARIANT`
supports `world` (terrain/prop/ordinary actor conversion) and `sky` separately.
It substitutes only `srgb_to_linear`, preserving texture fetches, alpha tests,
fog, depth and shell order. A fifth-degree polynomial replaces the high branch
on [0.04045, 1]; the low branch stays exact and over-range input takes the
original function. The f32 numerical screen is `check_conversion.py` in the
same directory. Luna ran it in the existing `rerac-dev` container: 100,001 f32
samples were monotone, with maximum linear error 0.0000625293 and maximum
sRGB round-trip error 0.114879 of one 8-bit code value. This is a numerical
screen, not an image-quality guarantee.

The world-only polynomial screen regressed to 19.709 FPS / 57.662 actual game
Hz (50.738 ms mean, 64.883 ms p95). Its frame looks similar, but this variant
should not be promoted. The first wrapper did not preserve the worker's overlay
marker; its mandatory patched launch path is retained as indirect execution
evidence. Later shader wrappers retain `namespace.json` with override hashes.
The sky-only screen measured 22.062 FPS / 60.022 actual game Hz, with mean
45.326 ms and p95 57.688 ms. Its namespace receipt confirms the temporary
override. Both images were reviewed; neither shader change merits adoption.
Both temporary shader wrappers were cleaned after host collection.

Overrides are written into the worker's existing private IPC tmpfs and mounted
read-only over individual assets only in that worker's mount namespace. The
installed release files stay intact. Variant and shader hashes are logged;
same detail/terrain settings must be used for each matched comparison.

Copy consolidation requires a real target/lifetime change. Skipping an output
copy and presenting stale content is not a valid benchmark. The current sky
output copy is already skipped. Possible main-view aliasing still has to account
for shared camera targets, HUD/menu composition, postprocessing, screenshot
readback and format/alpha semantics before implementation.

Texture uploads are another measured lead: current integer-data textures are
updated in place while earlier GPU work may still read them. Sparse uploads
already reduce bytes substantially; a bounded comparison of
`RC_SPARSE_PALETTE_UPLOADS=0` would test fewer, larger updates without changing
rendered data. A texture ring would additionally require binding invalidation
and per-slot snapshots, so it is not a safe one-line allocation change.

## Copy-removal and opaque-terrain candidate

One candidate was built and delta-deployed before the power loss. Release:
`70f7805ec8d4e4435321b6c9833387e3acf04efb7a82d5c7630fedb0d0824606`.
Transport was 13,898,744 bytes; reconstructed files were 84,706,088 bytes.
The obsolete OOM-failing backup was pruned first. Shared runtime and Ports
selection were unchanged. Receipts are indexed by
`work/handheld/native-pipeline-experiments/loop-state.json`.

| Same-candidate native Novalis test | FPS | Actual game Hz |
|---|---:|---:|
| Reduced, LOD0, experimental flags off | 22.160 | 59.982 |
| Frame alias only | 23.266 | 60.032 |
| Opaque-terrain split only (recovered) | 25.761 | 60.019 |
| Frame alias + opaque-terrain split | 25.749 | 59.958 |
| Frame alias + exact Original texture specialization | 24.809 | 59.975 |
| Frame alias + opaque + Original texture specialization | 27.203 | 60.033 |

The triple combination passed cleanly with an intact capture, p95 50.52 ms,
840 identity skips, the same 85/1 terrain classification, and five audio
underruns with zero dropped frames. It improves 5.7% over alias+opaque and
22.8% over Reduced control. This is the selected four-planet candidate.
Novalis sky omission + alias separately measured 24.360 FPS / 59.984 Hz
(p95 56.77 ms), replacing clouds with a flat blue dome. Keep original skies
for the general candidate; that quality reduction remains only a diagnostic.

The combined run completed cleanly with an intact image, 840 identity copies
skipped, and the same 85/1 opaque/mixed classification. Its p95 was 55.941 ms;
audio reported five underruns and zero dropped frames. This is neutral versus
opaque splitting alone: do not add the individual gains. Four-planet coverage
will establish whether the combination helps elsewhere before selecting defaults.

Original texture specialization replaces only the tfrag/tie texture-mode read
with constant zero in the private worker shader overlay. The configured mode
remains Original; unused Smooth/Sharp branches can be eliminated. This gained
6.6% against alias-only, with intact image, clean runtime, recorded overlay
receipts and 840 identity skips. Its p95 was 56.98 ms. Next measure it alongside
alias+opaque, then carry the selected combination to the four-planet comparison.

The recovered opaque run completed cleanly before the outage: mean 38.819 ms,
p95 54.288 ms, with an intact 640×480 image. Startup classified 85 source
terrain batches as opaque and one as mixed. Its disposable wrapper remains
pending cleanup while muOS is in Connectivity; the user was asked to return to
the launcher. The next test combines aliasing and opaque splitting.

The alias run logged 720 identity copies skipped. Both earlier captures were intact,
both runs exited cleanly, and both wrappers were collected and removed. This
is about a 5% gain over the same-build control, independent of the online
asynchronous fbdev-flip proposal, which remains untested. Opaque-terrain testing
was interrupted by power loss; recovery resumed at the user's request on
November 11 at 17:30 UTC. Original texture-mode specialization and Novalis
textured-sky omission overlays are prepared, not yet measured.
The full-palette upload screen measured 22.129 FPS / 60.022 actual game Hz;
retain sparse uploads because larger updates offered no useful gain.

Root added opt-in `RC_NATIVE_FRAME_ALIAS=1`, default off. `direct_present.rs`
nominates only 640×480 GameFrame; the vendored view-target implementation can
use that image as main texture A. Matching size/format/usages, MSAA off,
no viewport/compositing override and skip-or-replace camera groups are required.
Identity copies are skipped with output bookkeeping retained; B still copies
normally. Screenshot overrides retain the same A. On backing transitions,
the previous A/B atomic is read after the prior render and its selected pixels
are copied to the new selected texture before rendering. This preserves Load
semantics without an extra steady-state copy. No brightness, final presentation
or HAL blit changes are involved.

Compilation and the focused GPU retained-pixel test passed. The first GPU
attempt used an unsuitable UNORM fixture that requested unsupported alternate
views; the corrected fixture matches production sRGB. The passing test covers
A→fallback→A with changed pixels, a postprocess flip to B, and capture output.
Actual copy-skip counters are logged: allocation eligibility alone is not proof
of a saving. The device measurements above confirm a saving for this route.

`RC_TFRAG_OPAQUE_SPLIT=1` is a second default-off experiment for the same
binary. It keeps the atlas but partitions baked terrain into at most two
streams, based on exact alpha 128 across all source mipmaps and vertex colors.
The opaque stream uses `GsPass::Opaque`; mixed terrain keeps the conservative
alpha-tested path. A focused exact-opacity unit test passed. Rendering order
changes still require native image review at grass/partial-alpha boundaries.
Startup logs identify source batches, vertices, LOD triangles, GS passes and
index widths. Both flags will be measured separately against the same build.

## Resume sequence and next attribution

### Four-planet comparison completed

All rows use candidate `70f7805...`, Reduced detail, native 640×480, audio on,
and original sky. Optimized = alias + opaque split + exact Original texture
specialization. FPS values are per-route; do not pool them.

| Planet | Terrain LOD | Control FPS / actual Hz | Optimized FPS / actual Hz | Gain |
|---|---:|---:|---:|---:|
| Novalis | 0 | 22.160 / 59.982 | 27.203 / 60.033 | 22.8% |
| Veldin (intro + gameplay) | 0 | 21.534 / 58.612 | 27.412 / 59.555 | 27.3% |
| Gaspar | 1 | 21.462 / 60.022 | 26.412 / 60.017 | 23.1% |
| Pokitaru | 1 | 24.709 / 59.641 | 29.693 / 59.652 | 20.2% |

Veldin p95 improved 69.10→55.71 ms, audio underruns 26→18 with zero dropped
frames. The optimized capture is intact; 840 identity copies were skipped and
terrain classified 70 opaque / 8 mixed source batches. Both runs exited cleanly.
Gaspar p95 improved 55.26→53.46 ms, audio underruns 4→3 with zero dropped
frames. Its optimized capture is intact, 840 copies were skipped, terrain
classified 55 opaque / 4 mixed batches, and chunks retained U16 indices.
Pokitaru p95 improved 53.31→46.92 ms, audio underruns 9→7 with zero dropped
frames. Its optimized capture is intact, 960 copies were skipped, terrain
classified 68 opaque / 4 mixed batches, and chunks retained U16 indices.
All four matched comparisons exited cleanly without shader/GLES errors.
The combined variant is useful across these samples but none averages over
30 FPS yet. Gaspar is the slowest optimized sample at 26.412 FPS.

Recover the interrupted opaque run before retrying it. A missing completion
record is not a performance result. Next, measure original texture-mode
specialization and Novalis textured-sky omission separately with frame aliasing
enabled and opaque splitting disabled, against the existing alias result.
Combine only measured improvements and assess their joint result. No new
executable or shared runtime copy is required for these shader overlays.

The ideas review on resume recommends a short, separate owned-thread wait trace
after these screens. Correlate application texture-update waits, SDL blitter
fence waits and backend framebuffer/vblank waits. An idle display thread alone
does not establish a bottleneck. Same-size integer vertex-data updates reuse
their physical texture; changing sparse upload granularity did not change this
lifetime. Conversely, downstream display blocking can also stall submissions
and uploads. Neither a texture ring nor asynchronous flipping is justified by
upload-call duration alone. The external fbdev approach includes explicit
display-buffer ownership and reuse management; it is not a drop-in swap-thread
change.

The device has executable `/opt/muos/bin/strace` (not on PATH). A diagnostic
should trace only the owned test game for 3–5 seconds, stream output to the
host, and record TID names and fd targets. Include `ioctl,futex,poll,ppoll`,
epoch timestamps and syscall duration; decode fd paths if the tool supports it.
Repeated framebuffer pan (`0x4606`) waits correlated with application stalls
would support display backpressure. Fence waits before pan instead indicate
unfinished GPU work, and idle blitter condition waits are not a bottleneck.
Syscall tracing alone cannot identify a texture-update call or prove a texture
reuse hazard. Do not report traced FPS as a benchmark result.

The bounded trace completed and its wrapper was cleaned. Evidence is in
`native-pipeline-experiments/native-pipeline-20261111-level01-reduced-lod0-both-waittrace/`
under `work/handheld/`: raw trace, thread/fd metadata, parsed completed calls,
and ordinary lifecycle artifacts. In five seconds, 57 `FBIOPAN_DISPLAY` calls
ran on thread 8975 (`mali-cmar-backe`), averaging 11.198 ms and totaling 638.314
ms (maximum 22.151 ms). This confirms blocking fbdev pans on the Mali backend
thread in this application, matching a prerequisite of the external report.
It does not establish GPU starvation or an FPS improvement from asynchronous
flips. Whole-process ptrace overhead is large (only about 11 pans/sec), so do
not project these durations directly onto normal untraced frame times or sum
waits across threads. The trace used alias+opaque, without the texture overlay.

Astra's focused correlation found all 267 ioctls matching ARM's job-submit ABI
on the same backend thread as the pans; render-thread `0xf` ioctls match cache
maintenance, not submission. This is a match to the
[published ARM ioctl ABI](https://nest-open-source.googlesource.com/manifest_repos/mali-driver/+/268e43036ceb1097d004fa09786438f2319a2a0e/bifrost/r9p0/kernel/drivers/gpu/arm/midgard/mali_kbase_ioctl.h),
not an independent check of the installed kernel header. After 43 of 57 pans,
the backend sees a pending eventfd notification, supporting delayed event
processing. However, four pans are followed by 20–116 ms idle polls, and the
render thread completes 513 cache-maintenance calls during pan intervals.
Pending notifications do not prove queued render jobs or GPU starvation.
The longest render-thread futex wait ends through a Mali utility thread outside
any pan. No explicit native-fence wait appears. Asynchronous pan is now a
concrete structural candidate, but neither its FPS gain nor an upload-reuse
hazard has been established.

### Shader follow-ups after four-planet coverage

The opaque-alpha probe pins GS alpha, atlas and baked terrain on, and removes
alpha rounding only for the no-alpha-test pipeline. Existing startup receipts
establish baked atlas use; the tested/low-alpha branches remain unchanged.
Do not use `RERAC_BAKED_TFRAG` as a fragment guard: it is a vertex-stage define.
On Novalis, the probe measured 27.362 FPS / 59.990 actual Hz, p95 54.16 ms,
versus triple baseline 27.203 FPS / p95 50.52 ms. Image and lifecycle were clean,
with five audio underruns and zero dropped frames. The 0.6% mean difference is
not useful evidence of an improvement; do not carry this change forward.

The separate clamp guard tests `enabled && (metadata & 768u) != 0u` before
the atlas UV-clamp block. Bias, mip selection, layer and sampling stay intact;
wrapping textures skip a block that does not modify their UVs.
The completed probe measured 27.427 FPS / 60.013 actual Hz, p95 53.97 ms,
with intact image, clean lifecycle, five audio underruns and zero dropped frames.
All three shader overrides were recorded. The 0.8% mean difference with worse
p95 is not useful evidence of a gain; leave the clamp guard out as well.

## Decision at the end of this batch

Retain the demonstrated experimental combination: Reduced detail, frame alias,
opaque terrain separation and exact Original texture specialization. Original
skies remain. The two later arithmetic probes are not selected. The installed
Ports game, user settings and saves have not been changed; all runs reuse the
same candidate and shared runtime. Individual run directories contain collection
and cleanup receipts, and the loop ledger is authoritative for any active run.

All wrappers from this batch were collected and removed; the final loop state
is `cleaned`, with no active device run.

The remaining native target gap is 3.15–4.53 ms/frame on the three slower
optimized samples (Veldin/Novalis/Gaspar); Pokitaru is just below 30 FPS.
Investigate a buffer-ownership-aware asynchronous presentation prototype next.
The trace establishes relevant backend serialization but is not evidence that
simply moving an ioctl to another thread is correct or faster. Avoid reusing
the displayed or queued framebuffer too early, preserve presentation ordering,
and measure an untraced matched route before crediting a performance gain.
No asynchronous-flip implementation has been tested yet.

## Workflow review at 06:37 UTC

The later workflow-only review identified repeated command construction and
lost tool output as avoidable overhead. `collect_run.py` now persists transfer
stdout/stderr/status and retrieves only the six run artifacts; `cleanup_run.py`
reuses the existing exact-path guard after host collection. Use fixed absolute
entrypoints and complete sequential tickets. Resume an interrupted collection
from its saved run ID rather than relaunching the benchmark. No extra dataset
verification was added.

Astra's workflow-only review identified coordination churn as the main avoidable
cost. Treat queued runs as active, keep one authoritative device state, and send
complete boundary tickets. Collect/basic-check, queue the next independent
authorized case, then report details. Reuse SSH artifact streaming, preserve
separate Cargo/device ownership, and update docs at experiment boundaries.
Do not add full verification or dataset checks. Next workflow review is due
07:07 UTC during active work.

Existing `RC_WORLD_ALPHA_SPLIT` and `RC_ACTOR_ALPHA_SPLIT` switches restore
additional low-alpha passes when enabled. They do not improve opaque sorting;
the current disabled state already saves this work. Do not spend another run
presenting their disabled state as a new optimization.

An actual classification opportunity remains: Novalis merges 85 entirely
opaque terrain textures and one mixed-alpha grass texture into one atlas batch,
giving the whole batch the alpha-tested/blended path. A future binary experiment
can retain the atlas but partition geometry into exact-opaque and mixed-alpha
streams. It must prove both texture alpha across all mips and contributing
vertex alpha are exactly 128; merely passing AREF does not prove no blending
is needed. Disabling the atlas would also increase draw count substantially
and is not an isolated test of that opportunity.


## Playable installation, November 12

Committed experiments as `ce08363` and production integration as `5f0240e`.
The production material key specializes Original textures while retaining live
Smooth/Sharp menu changes; schema 25 enables alias and opaque terrain by default.
Completed ARM build `20261111T191216Z-build-803bfd4d6eef` was delta-deployed from
70f as b4cfa; the existing runtime image was reused. Normal Ports installation
now uses native 640×480, Reduced detail and audio. User saves and brightness
were preserved. Receipt:
`work/handheld/native-pipeline-experiments/playable-install-20261112T014408Z/receipt.json`.

Production-candidate Novalis smoke measured 28.597 FPS and 59.990 game Hz over
30.04 seconds, with intact capture and clean teardown. Frontend smoke reached
the expected isolated no-card prompt and exited cleanly. No shader/GLES errors;
game audio reported six underruns and zero dropped frames. This bounded smoke
does not establish full-game completion or >30 FPS across planets. Both run
directories were cleaned from SD2; the card retains one current and two older
game candidates. Framebuffer-flip and volume investigations remain deferred.
