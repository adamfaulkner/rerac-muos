# Native-resolution performance research — 2026-11-11

Research only. No code changes, builds, device runs, or game-data verification
were performed for this investigation. The user prefers native 640×480 output
and wants to recover at least 30 FPS, with 60 FPS as a longer-term goal.

## Evidence and limits

The matched audio-on, AA-off, Maximum-detail camera-route comparisons are in
`work/handheld/native-resolution-comparison/`. Average main-frame times are:

| Scene | 256×192 | 640×480 | Difference | Reduction from native needed for 30 FPS |
|---|---:|---:|---:|---:|
| Veldin | 25.12 ms | 47.28 ms | 22.16 ms | 13.95 ms |
| Novalis | 35.05 ms | 48.08 ms | 13.04 ms | 14.75 ms |
| Pokitaru | 32.40 ms | 45.68 ms | 13.27 ms | 12.34 ms |
| Gaspar | 35.49 ms | 49.26 ms | 13.76 ms | 15.92 ms |

These are whole-frame averages; CPU, GPU and presentation work overlap. The
pixel-dependent increase cannot be attributed to a specific GPU unit from these
measurements. Actual game-counter rates were approximately 57.1–59.1 Hz at
native resolution. Gaspar had an approximately one-second hitch at both sizes.
Veldin's measurement includes the opening dialogue scene and subsequent gameplay;
it was not exclusively a camera-pan gameplay sample. The two resolutions use
6.25× different internal pixel counts, but the output window is 640×480 in both.

Current runs already have AA and shadows off, fast-effects blending and direct
presentation enabled, ordinary low-alpha companion draws trimmed, and multiple
GLES framebuffer/buffer-management optimizations active. Treating these as
fresh optimization candidates would double-count existing work.

## Presentation and pacing

`crates/rc-engine/src/direct_present.rs` samples GameFrame into the wgpu output
attachment, then `vendor/wgpu-hal/src/gles/egl.rs` Y-flips and blits an internal
surface renderbuffer to the EGL default framebuffer before `eglSwapBuffers`.
The logged swap duration covers only the final call, not the complete blit,
context or acquire path. A view-target-to-GameFrame copy also exists; inspect
actual pass traces before claiming the total number of copies. Final-window
copies operate at 640×480 in both tests and cannot alone explain the difference
between internal resolutions, although they might still be removable overhead.

Veldin's native `eglSwapBuffers` windows average roughly 17–30 ms, compared with
mostly below 1 ms at 192p. The other native scenes vary more widely, including
Novalis windows below 1 ms. Native frame intervals frequently cluster around
50 ms. These are clues about backpressure and a possible presentation-cadence
cliff, not proof that the swap call or display engine is the underlying cause.

A separate H700/Mali-G31 port reports vblank-blocking fbdev pan calls that can
starve GPU submission, and an asynchronous-flip improvement in its own workload:
https://github.com/Producdevity/portmaster-unity-toolkit/blob/main/docs/runtime.md#the-fbdev-paths-flips
This is not ReRAC evidence. ReRAC uses Crusty X11 through SDL's MALI backend,
and `crates/rc-engine/handheld/crusty_cleanup.c` describes SDL's own display
thread and surface rotation. Determine the actual driver/display-thread waits
before considering a similar design.

## Ranked opportunities

1. **Preserve native pixels while reducing geometry detail.** The user's
   Maximum detail sets a LOD distance multiplier of 1000; Original, Reduced,
   or a selective policy could cut vertex, tiny-triangle and tile-list work
   without lowering framebuffer or UI resolution. Visual and FPS effects at
   native resolution are unmeasured.
2. **Reduce redundant copies and attachment transitions.** Investigate a 1:1
   native presentation path that can alias or bypass intermediate frame targets,
   or fuse present sampling/brightness/flip into a suitable backbuffer path.
   Also examine unnecessary load/store operations between passes. Orientation,
   alpha, UI, screenshots, brightness and resource lifetimes make this a
   substantive change, not a safe one-line binding substitution.
3. **Specialize expensive world fragments.** Existing terrain, prop and moby
   shaders perform per-pixel color conversions; terrain/prop paths also perform
   texture/mip and fog calculations. Investigate bounded-error color approximations
   and specialization for the actual texture setting, checking generated GLSL
   before assuming a runtime branch survives driver compilation. Gains depend on
   whether arithmetic, texture, overdraw or bandwidth is limiting.
4. **Avoid shading sky that opaque world geometry hides.** The sampled worlds
   use multiple sky shells with their own order. An opaque-world / sky-in-
   untouched-depth / transparent sequence could reduce overdraw at full
   resolution but requires careful depth, ordering and persistence handling.
5. **Improve opaque/cutout classification and coarse depth order.** Reducing
   avoidable discard, blending and overdraw could improve early depth efficiency,
   but extra draws and semantic changes may offset the gain; some alpha trimming
   is already active.
6. **Address display cadence only if measured.** Trace SDL/display-thread and
   ioctl waits and asynchronous GPU activity first. A buffering or asynchronous
   flip design could have high impact but also correctness, latency and tearing
   risk; the external fbdev example does not establish ReRAC's behavior.

Keep UI and world geometry native where possible. As a fallback, rendering only
soft particles or sky at reduced resolution could preserve sharper geometry and
HUD, at the cost of compositing complexity. Avoid assuming a blanket depth
prepass or fixed mip selection is beneficial; they can add draw/geometry work
or damage texture quality. Historical low-resolution fixed-mip and framebuffer
cache experiments did not establish a benefit.

## Next diagnostic, when authorized

Use one native-resolution gameplay control with audio and a known post-dialog
marker. Compare a single geometry-only detail change and collect frame/present
rates, actual game ticks, p95/p99, audio counters, geometry counts and images.
In a short separate attribution capture, measure full present-boundary timing
(context acquisition, make-current, blit, swap and unbind), submission/fence
waits and actual display-thread activity. Check available GLES timer-query and
Mali-G31 counters before relying on them. Isolate shader, sky and copy costs
one at a time; do not add savings from independent probes as if they were
independent. GPU `glFinish` profiling disturbs normal pipeline overlap and is
only a coarse diagnostic.

Relevant primary references: [Arm on G31 counters](https://arm-software.github.io/libGPUCounters/mali-g31_counter_reference.html),
[Arm on shader optimization](https://support.arm.com/documentation/102468/latest/Optimize-your-shader),
and [Arm on render passes and attachment transitions](https://documentation-service.arm.com/static/6560a5942c8b3557fee70a16).
