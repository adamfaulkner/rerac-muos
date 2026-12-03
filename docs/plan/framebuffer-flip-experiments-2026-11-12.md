# Framebuffer-flip experiments

Resumed after playable installation and Swingshot fix `b616894` (handoff
`e6b7ffa`). Preserve installed ec53 release and user saves/settings. Reuse the
shared runtime and game; experiment with a small optional preload in an isolated
SD2 run. Retain current plus at most two older game candidates. No game-data
verification, full validation, or volume work.

## Question and existing evidence

Does synchronous framebuffer presentation prevent the Mali backend from
submitting the next frame early enough? The prior five-second ptrace sample
observed 57 blocking pans, averaging 11.198 ms, on the same thread as
submit-compatible ioctls. Tracing substantially slowed the workload, so these
are not normal frame costs or a projected speedup. See
[native-resolution experiments](native-resolution-experiments-2026-11-11.md).

The installed SDL configuration disables the blitter and uses rotation zero.
The old trace has no blitter thread. Keep Crusty/SDL context routing intact;
a bare EGL replacement is not equivalent to the normal presentation path.

## First diagnostic

`tools/handheld/probes/fb_pan_observe.c` synchronously forwards ioctls and outer
EGL swaps without modifying their flags or scheduling. It records pan geometry,
offsets, activation flags, latency, result and swap counts. Sparse stderr output
and aggregate timing avoid whole-process ptrace overhead. This is a diagnostic
preload, not a production optimization. Use existing ARM linker/container:

```
/usr/local/bin/handheld-linker -std=c11 -O2 -fPIC -shared -Wall -Wextra -Werror \
  tools/handheld/probes/fb_pan_observe.c \
  -o work/handheld/flip-experiments/libfb-pan-observe.so -ldl -lpthread
```

Prepared host launcher:
`work/handheld/native-pipeline-experiments/queue_flip_observe.py`, using
`swingshot-candidate.json`. It retains native 640×480 Reduced, audio, 30-second
Novalis camera route, isolated settings/card/cache and compiled profile defaults.
The existing collect/cleanup helpers own the exact run
`native-pipeline-20261111-level01-reduced-lod0-both-panobserve`.

## Conditional implementation path

Astra's ideas review recommends three physical buffers and at most one queued
frame, after confirming capacity and normal swap-to-pan mapping. Start with a
three-buffer synchronous control, then asynchronous presentation. The idle menu
reports virtual 640×960, which does not establish the game's buffer count.

The external [implementation](https://github.com/Producdevity/portmaster-unity-toolkit/blob/main/runtime/host/fbdev.c)
and [fake-driver model](https://github.com/Producdevity/portmaster-unity-toolkit/blob/main/runtime/host/test/test_fbdev.c)
use N physical sequential buffers and queue depth Q≤N−2. After successful swap
S, gate further rendering until completed flips F≥S−Q. A worker alone is unsafe:
returning early can let rendering overwrite pending/visible buffers. Cached
FBIOGET_VSCREENINFO avoids the same kernel lock held by a pending pan; update
cached offsets only on successful actual presentation, never on enqueue.

Do not inherit permissive timeout/error accounting from the external example.
Failed pans must not release ownership. Unexpected ring order, missing flips,
mode changes, additional windows and teardown require explicit handling;
queued and in-flight requests must both drain before restoring geometry or
returning to synchronous operation. A duplicated owned descriptor prevents fd
reuse. Evidence on another H700 application is a hypothesis, not a ReRAC gain.

If useful, compare matched untraced runs on at least four planets before
promoting the optimization. Keep diagnostic runs separate from performance
claims and preserve the installed playable build throughout.

## Synchronous observation result

The first run completed and its exact SD2 wrapper was cleaned. Novalis measured
27.466 FPS, p95 51.995 ms and 60.031 game Hz. All 946 outer swaps succeeded and
946 pans completed without failures. Normal pan latency averaged **9.293 ms**,
maximum 22.798 ms. These times overlap other threads; do not add them directly
to frame time or promise that much recoverable performance.

Game-time geometry remained 640×480, virtual 640×960, 32 bpp; sampled offsets
alternated 480/0 and activate was 128. The swap and pan totals match, although
asynchronous driver processing produces temporary counter gaps. The capture
was intact and lifecycle clean, with no shader/device failures. Current buffers
are insufficient for a useful N=3/Q=1 experiment; framebuffer backing capacity
and supported mode change must be established next.

The current source additionally preserves Crusty's native-caller classification
for nested SDL swap calls, following the existing cleanup shim. This defensive
routing branch was added after the first binary was built and is not part of
the measured binary above. No timing or scheduling behavior was changed in the
measured binary. Host binary: `work/handheld/flip-experiments/libfb-pan-observe.so`.

## Three-buffer control preparation

A single read-only FBIOGET_FSCREENINFO after cleanup reports smem_len 7,372,800
bytes, stride 2,560 bytes and ypanstep 1: six 640×480×32-bit screens fit the
existing allocation. Receipt: `work/handheld/flip-experiments/20261112T050350Z/fb0-fixinfo.json`.
No reallocation is needed or assumed. The published sun50iw9 driver lacks
fb_set_par allocation and may accept oversized virtual dimensions, so a
successful mode ioctl alone would not establish memory safety.

`tools/handheld/probes/fb_buffer_control.py` supervises the isolated launcher
under its inherited play lock. It checks backing capacity, requests virtual
640×1440 before EGL initialization, reads back mode and fixed info, and restores
the original mode after child termination before releasing the lock. Its
`fb-buffers.json` receipt is collected with the usual artifacts. The host helper
requires an explicit trailing `three` argument; without it, it selects the
already-frozen observation run and refuses to overwrite existing evidence.
This control changes no flip scheduling. A third allocated slot is not enough:
the game must actually cycle all three offsets before an N=3 ownership model
is applicable.


### Three-buffer synchronous result

Run `native-pipeline-20261111-level01-reduced-lod0-both-pan3sync` passed, including
an intact capture and supervisor-confirmed restoration to 640×960. The game
actually cycled 480→960→0 through all three slots. All 945 swaps and pans
succeeded. Mean pan 8.787 ms, maximum 18.150 ms; 27.439 FPS, p95 52.578 ms,
60.005 game Hz. Compared with 27.466 FPS for two slots, buffering alone is
neutral in this sample. Both wrapper directories have been cleaned.

### Asynchronous prototype (not yet measured)

`tools/handheld/probes/fb_pan_async.c` keeps the same N=3 mode. A two-entry FIFO
copies pan requests to a worker using a retained descriptor. Outer swaps gate
before returning to rendering until completed≥swaps−1. The worker validates
sequential 480-pixel offsets and only increments completed after successful
native pan. Matching framebuffer GETs return last-completed state under a short
mutex, never holding the mutex during a native pan. Teardown drains all swaps,
queued requests and in-flight work before joining the worker and native EGL
cleanup. Native SDL calls retain Crusty's caller routing. Errors/three-second
completion timeout terminate this isolated game with status 86; they never
forgive a missing flip and release its buffer. The outer supervisor restores
mode even if the game exits abnormally.

Build uses the same linker flags as the observation probe, with input
`fb_pan_async.c` and output `libfb-pan-async.so`. Host queue helper's trailing
`async` selects the prototype and a distinct `...-pan3async` evidence directory.
The normal installed executable, runtime and preferences remain untouched.


### N3/Q1 asynchronous result: reject for performance

Run `...-pan3async` rendered intact, exited cleanly and restored the original
double-buffer mode. All 895 swaps were enqueued and physically completed; 894
GETs used cached state. Mean native pan was 9.511 ms; total producer-gate wait
was 6,837.545 ms (7.64 ms per completed present across startup and gameplay).
Novalis measured **26.026 FPS**, p95 54.741 ms, 60.015 game Hz, versus the
synchronous three-slot control's 27.439 FPS. Do not promote this regression.
Wrapper cleaned; installed playable build unchanged.

Astra recommends exactly one bounded N4/Q2 follow-up: allow two outstanding
frames and a three-entry FIFO to cover the legal pre-gate burst. The source now
supports compile-time `RERAC_FB_SLOTS=3` (default) or `4`. The supervisor accepts
an explicit slot argument, validates existing capacity and restores mode. Host
queue mode `async4` selects the four-slot binary and distinct `...-pan4async` run.
If neutral/regressive, stop this branch. If useful, compare an N4 synchronous
control before the user's required four-planet coverage. More queue space also
adds potential input latency; FPS alone is not acceptance for playable install.

### Workflow checkpoint

The workflow-only Astra review identified coordination/polling/command retries,
not code changes, as current avoidable overhead. Continue exact complete tickets
(queue→collect→inspect→cleanup), report queue and terminal result plus exceptions,
use 30–60-second waits, and decide result gates before running. Keep reuse of
installed game/shared runtime and small shim transfers. The missed trailing
`three` argument caused only a local refusal but was preventable with literal
copy/paste commands. No extra readiness or game-data checks are needed.


### N4/Q2 and matched control

Both Novalis runs passed image, lifecycle and exact mode restoration checks;
all disposable SD2 wrappers were collected and removed.

| Four-slot mode | FPS | p95 ms | Game Hz | Completed pans | Pan mean ms |
|---|---:|---:|---:|---:|---:|
| Synchronous | 27.227 | 53.553 | 59.985 | 941 | 8.870 |
| Asynchronous Q2 | 27.782 | 44.876 | 59.995 | 957 | 9.806 |

Async swaps=enqueued=completed=957; cached GETs=956; total post-swap gate wait
551.811 ms. With two allowed outstanding frames, gate wait is much smaller than
N3/Q1, but average throughput remains below 30 FPS. The matched control did not
reproduce the improved tail. This is a possible pacing improvement, not a
claim to have recovered the normal pan's entire wait cost.

Remaining comparison is four-slot synchronous versus Q2 on Veldin00/LOD0,
Gaspar09/LOD1 and Pokitaru11/LOD1. The user requires at least four planets for
confidence. Use these cross-scene pairs as further replication rather than
adding a redundant same-scene repeat pair first. Each run retains 640×480,
Reduced, Original textures, audio, compiled schema25 profile and the Swingshot
fix. Root authorized all six sequential queue→collect→review→cleanup tickets;
no game rebuild, runtime-image transfer, extra readiness or data verification.
Normal installation remains unchanged while these experiments run.


## Final four-planet result and decision

All eight matched four-slot runs passed the bounded image, physical-pan count,
lifecycle and framebuffer-restoration checks. Audio was enabled. Each temporary
SD2 wrapper was collected and removed; the installed ec53 Swingshot-fixed game,
shared runtime, personal saves, preferences and three retained game candidates
are unchanged. The four-slot synchronous control isolates worker scheduling
from simply increasing buffer count.

| Scene | Sync FPS | Async FPS | Sync p50 ms | Async p50 ms | Sync p95 ms | Async p95 ms | Sync / async game Hz |
|---|---:|---:|---:|---:|---:|---:|---:|
| Novalis | 27.227 | 27.782 | 34.146 | 35.017 | 53.553 | 44.876 | 59.985 / 59.995 |
| Veldin (intro + gameplay) | 28.362 | 27.094 | 33.458 | 33.433 | 56.299 | 56.910 | 59.556 / 59.553 |
| Gaspar | 26.326 | 25.708 | 34.492 | 37.185 | 52.702 | 49.844 | 60.016 / 60.007 |
| Pokitaru | 28.963 | 30.266 | 33.313 | 32.764 | 49.603 | 38.442 | 59.626 / 59.633 |

Game Hz above is the performance report's measured clock, consistent with the
prior comparison protocol. The separate Game::counter logger includes a
different window; notably Veldin reports 57.756/58.287 Hz there, rather than the
performance report's 59.556/59.553 Hz. Do not substitute these scopes silently.

Async completed physical pans equal swaps/enqueues on every scene: Novalis957,
Veldin894, Gaspar915, Pokitaru1061. Total producer-gate waits are respectively
551.811, 5615.068, 1034.995 and 473.662 ms across their entire application runs;
these include startup and should not be treated as per-gameplay timing totals.

**Decision: do not enable asynchronous flipping globally.** Pokitaru's sample
improves 4.5% in FPS and 22.5% in p95, reaching 30.266 average FPS. Novalis gains
only 2.0% in mean with a useful tail improvement but slightly worse p50. Veldin
loses 4.5% in mean and gains no tail benefit. Gaspar loses 2.3% in mean and its
p50 worsens despite a modest p95 improvement. These are sampled routes, not
whole-planet minima, a locked 30 FPS guarantee, or a full-game qualification.

The normal ~9 ms framebuffer wait is real, but moving it does not consistently
recover throughput in this pipeline. Preserve the prototype for targeted future
investigation; do not spend another batch increasing queue depth. Scene-specific
selection might be worth revisiting only with repeatable benefit and an input
latency assessment. Current scope did not measure input latency or qualify
supervisor SIGKILL recovery, and this remains isolated diagnostic code, not a
production runtime change. Focus subsequent throughput work elsewhere.

Machine-readable metrics: `work/handheld/flip-experiments/four-planet-results.json`.
Full captures/logs/restore and cleanup receipts are in the run folders named
above under `work/handheld/native-pipeline-experiments/`. No dataset verification,
game rebuild, runtime image copy or new deployed game release was performed.

## Wait before reusing the next window buffer, December 3

The four-slot variant now waits before binding the next native window buffer.
It can submit the offscreen scene and composite while the previous pan is in
flight. The display worker completes flips in order and releases a buffer
only after the framebuffer ioctl succeeds. The shared runtime configures
the mode inside its foreground lease and restores the original geometry
after the worker stops. Select a runtime built from this revision when
preparing the Ports installation record.

Both variants used the installed native-math production executable and the
same fixed 640×480 Ports preset with audio. The control retained the normal
two-buffer mode. FPS at the fifth percentile is the inverse of p95 frame time.

| Scene | Stock p5 FPS | Delayed wait p5 FPS | Stock p99 ms | Delayed wait p99 ms |
|---|---:|---:|---:|---:|
| Novalis | 22.24 | 22.89 | 52.78 | 51.30 |
| Kerwan | 25.41 | 27.11 | 45.03 | 44.67 |
| Gaspar | 20.98 | 24.97 | 51.96 | 44.33 |
| Pokitaru | 23.24 | 24.22 | 48.99 | 45.15 |
| Kalebo III | 21.48 | 24.48 | 64.74 | 47.19 |
| Batalia gameplay, two trials | 18.95 | 21.63 / 21.11 | 55.86 | 49.73 / 50.43 |

Across the five-planet sweep, median swap-to-pan completion rose from 39.8 ms
to 48.8 ms, with p95 at 60.8 and 61.2 ms respectively. In the two Batalia
replays the median was 72.4 and 84.0 ms versus 58.4 ms on stock. This is
software presentation latency measured from EGL swap entry to framebuffer
pan completion. Physical input-to-display latency was outside this test.

The four-slot variant that waited immediately after swap improved the
five-planet sweep but regressed twice in Batalia. Delaying the wait with
two slots cut Batalia median swap-to-pan completion to 33.1 ms and regressed
p5 FPS in Batalia and four of the five sweep scenes. The four-slot delayed
wait gave the most consistent lower-tail frame rate improvement.

Raw replays and comparisons are under
`work/handheld/low-fps-20261203/`, including `pacing-all-comparison.json`
and `pacing-batalia-variants.json`.

The packaged runtime passed the ARM ABI build and the framebuffer restoration
tests. Its Batalia launch measured 21.51 p5 FPS and 49.30 ms p99 with the
compiled pacing library. The game and controller exited cleanly and the
controller recorded restoration of the original framebuffer geometry.

## Opaque prop batching with the paced runtime

The fixed Ports profile merges neighboring batches that share the exact
opaque material. Each prop keeps its existing visibility and LOD selection.
The merged meshes fit within the prior allocation maxima and preserve
16-bit index buffers where both source meshes use them.

Independent batching runs improved p5 in five of six sweep scenes and by
0.47 FPS in post-opening Batalia. Kerwan improved from 22.77 to 25.76 FPS.
Kalebo III fell from 22.81 to 21.55 FPS in the standalone batching comparison.
The reversed-order comparison with the accepted pacing runtime improved p5
and p99 in all four sampled scenes. Each of those scenes produced a clean
640×480 capture. The runtime also recorded restoration of the original
framebuffer geometry after each suite.

| Scene | Pacing p5 FPS | Pacing and batching p5 FPS | Pacing p99 ms | Pacing and batching p99 ms |
|---|---:|---:|---:|---:|
| Novalis | 21.85 | 22.69 | 52.49 | 50.96 |
| Kerwan | 26.44 | 26.59 | 42.84 | 41.97 |
| Umbris | 33.40 | 34.11 | 32.06 | 31.26 |
| Kalebo III | 23.10 | 23.82 | 49.41 | 46.34 |

The raw renderer comparisons are in `render-batalia-comparison.json`,
`render-suite-comparison.json` and `render-paced-comparison.json` under
`work/handheld/low-fps-20261203/`.

Separate Batalia profiles measured 85.4 to 82.3 draws per frame with prop
pairing and about 9 KB more index data uploaded per frame. The control
submitted 945 final blits, and direct window composition submitted zero
and passed the backbuffer color and orientation check. Its p5 improved in two of six
sweep scenes and declined in three, with Novalis roughly flat. The port
keeps the existing presentation copy. See `render-profile-comparison.json`.
