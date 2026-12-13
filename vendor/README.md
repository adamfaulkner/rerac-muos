# Focused renderer dependency patches

`meshoptimizer/` contains the unmodified `meshoptimizer.h`, `simplifier.cpp`
and `allocator.cpp` from meshoptimizer v1.3, upstream commit
`9e1f07b159d3cb777f1c67ed31fc11fd117986f4`. Its MIT license is retained in
`meshoptimizer/LICENSE.md`. The optional handheld prop simplification screen
loads a runtime library built from this subset only when explicitly requested.

These are the exact published **Naga 29.0.4** and **wgpu-hal 29.0.4** crate
sources selected by the project's lockfile, with the small changes listed below.
Both originate from gfx-rs/wgpu commit
`e99f5305ded96ff7006f0714d043a7f735bd45c2`; their original Cargo metadata,
MIT license and Apache 2.0 license remain in each directory. Cargo patches these
crates locally; all vendored dependencies are excluded from the ReRAC workspace membership.
ReRAC uses these dependencies and its local changes under the offered MIT grant;
both upstream license texts and copyright notices are retained for distribution.

The original crate archive SHA-256 values are:

- Naga: `b2bf919621e7975acb27d881bae2fb993e0d45c8e0446e85e6272971e00dc8df`.
- wgpu-hal: `97ace1c17727311c22a46e4e3faf56ea6de81af99dcc839bdfb54857b94d448d`.

`gles.patch` records every source change against those published sources:

- Naga's GLSL writer casts signed `gl_SampleID` to the unsigned type required by
  WGSL's `sample_index`. Without this, the shadow resolve shader is rejected by
  the GLSL ES compiler.
- The GLES HAL allocates sampled multisample 2D textures using
  `GL_TEXTURE_2D_MULTISAMPLE`, carries that target through framebuffer attachment
  and binding, and skips filtering/mip parameters which do not apply to it.
  Without this, the shadow-count texture generates `GL_INVALID_ENUM` during
  `glTexStorage2DMultisample`.
- The EGL HAL advertises Immediate presentation only when the selected config
  supports swap interval zero and FIFO's interval one. Window surfaces use a
  queried back buffer, and their requested interval is applied with the correct
  draw surface current, including when an existing surface returns to FIFO.
  Upstream otherwise leaves EGL's default interval one active and advertises
  FIFO only on Linux. WebGL and Windows presentation stay unchanged.
- Owned native EGL ES adapters use the existing CPU-backed copy path for pure
  `MAP_WRITE | COPY_SRC` staging. GPU `COPY_DST` buffers permit sub-updates when
  allocated with immutable buffer storage. Primary mappings/readback and other
  APIs retain their existing policy; buffer-object counters include CPU staging.
  `WGPU_GLES_CPU_STAGING=0` restores native mapped staging for comparison.
- On Unix, explicit `WGPU_GLES_USE_GLOBAL_EGL=1` loads EGL entry points from
  the current process instead of opening libEGL. The owned handheld launcher
  uses this only with its cleanup adapter followed by the hash-pinned Crusty
  preload. This keeps dynamically loaded calls consistent with direct calls;
  ordinary desktop loading stays unchanged. The adapter invokes the real
  driver dispatch to release Crusty's single SDL backend at final display
  termination. It does not replace failure returns with success.

`WGPU_GLES_TIMINGS=1` enables sparse EGL diagnostics in this patched backend:
successful HAL presents per second and the mean time inside `eglSwapBuffers`.
It measures submission/presentation-call cadence, not completed asynchronous
GPU work or physical monitor refreshes. Surface configuration logs identify the
actual back buffer, supported interval range, selected mode and applied interval.
On native GL it also records five-second aggregates of actual submitted draw
calls, instances and vertex/index elements, plus wall time inside each GL
command category, context acquisition/release and fence/flush work. These
CPU-side durations include driver waits and do not measure GPU execution time.

For a call-level EGL diagnostic, build with `RERAC_BUILD_GLES_CALL_PROFILE=1`
and launch an isolated replay with `WGPU_GLES_CALL_PROFILE=1`. Each
`GLES call profile v1` line gives the interval between presents and, per
GL or EGL call site on the presenting thread, the call count, total wall time
and maximum individual call time in nanoseconds. The probes cover queue
replay, fences and EGL presentation, and leave GPU synchronization unchanged.
Use the same binary with the runtime switch off to check profiling overhead.
Normal builds compile out these probes. For a normal-clock replay log, run
`python3 -B tools/handheld/gles_call_profile.py last-game.log` to compare
typical frames with the slowest 5% and 10%.
With `WGPU_GLES_FRAMEBUFFER_CACHE=1`, native GLES caches immutable attachment sets within a
single queue submission (up to64 sets). Keys include image/target, attachment,
mip/layers, format/aspects, depth slice and sample count. All cached framebuffer
objects are deleted before submission returns; no cross-frame texture lifetime
or GL-name reuse assumptions. External/default framebuffer routes stay intact.
Default/off retains the shared mutable framebuffer: the physical experiment's
small speed gain came with a higher observed process memory peak. Timing
subcategories distinguish reset/attachment/clear calls and cache cleanup; these
are subsets of the existing framebuffer CPU total. Sparse cache counts report
reuse/creation, not GPU execution time.
`WGPU_GLES_FRAMEBUFFER_REUSE=1` separately preserves the draw-framebuffer
binding at command-buffer boundaries and skips an identical attachment set on
the original framebuffer within a submission. With the full cache off, it
creates no extra framebuffer objects. Non-framebuffer state still resets,
read bindings reset, render passes bind their draw target explicitly, and
unsupported views clear the tracked set and take the existing route. This is
an opt-in experiment pending physical measurements.
Native GLES skips state resets for empty/debug-only command buffers while
retaining their debug markers. Nonempty work still establishes default state.
`WGPU_GLES_SKIP_EMPTY=0` restores unconditional resets. The CPU clock reports
skipped-buffer counts and actual state-reset, invalidation and draw-buffer time;
those durations are subsets of the framebuffer aggregate. The readback probe brackets real draws with empty
and marker-only command buffers, including its4x resolve case.
`WGPU_GLES_SKIP_TRANSFER_RESETS=1` is a separate opt-in native ES experiment.
It preserves graphics state before command buffers containing only audited
buffer copies/clears, buffer-to-texture uploads, memory barriers and debug
markers. These operations bind their own resources and do not inspect program,
framebuffer or raster state. Draws, image clears, texture readbacks, queries and
mixed command buffers still take the complete reset. Transfer commands, barriers,
fences and submission order are unchanged. The first exercised skip emits a
single diagnostic marker; detailed counters distinguish transfer buffers from
empty buffers. Ordinary unset/off and desktop GL/WebGL retain their prior policy.
The exact integer/normal/uniform/MSAA probe leaves a dirty scissor at pass end
and checks subsequent upload/draw/readback boundaries with this switch both off
and on. Physical performance acceptance remains separate. The queue portion of
`gles.patch` is consolidated; reversing it and the preceding patch yields the
same seven pristine upstream files.
The detailed command clock reads add profiling overhead; retain an unprofiled
comparison before claiming a final sustained-performance result.
Set `WGPU_GLES_COMMAND_TIMINGS=0` to disable those detailed clock reads while
retaining the independent present windows enabled by `WGPU_GLES_TIMINGS=1`.

Buffer diagnostics also report transferred bytes and split host uniform/index/
other uploads, GPU copies, clears and readbacks. These are subsets of the
buffer-upload/clear aggregate; do not add them to that aggregate's duration.
`gles::request_draw_finish_profile()` requests one submit containing direct
draws, grouped by program label and vertex stride. It calls `glFinish` around
draws, reporting issue and completion-wait wall time. This changes tiler and
pipeline scheduling and is not a hardware GPU timestamp measurement. ReRAC
requests it only with explicit `RC_DRAW_FINISH_PROFILE=1`, after writing its
immutable normal-clock performance report;
post-report present windows are excluded from the speed verdict. The native
integer-texture GPU probe exercises this diagnostic while checking exact data.

These changes preserve the existing per-sample shadow algorithm and Vulkan
behavior. They do not change context API selection or relax shader validation.
The engine tests check the emitted sample-index cast, and real GLES MSAA
captures validate allocation, per-sample shading and composition together.

When updating wgpu, compare these fixes with upstream and remove the patches
once the replacement version covers them. Run both backend captures with
multisampling enabled before removing either patch.

## Bevy render 0.19.1: bounded slab bookkeeping

`bevy-render/` is the exact published `bevy_render` 0.19.1 crate from Bevy commit
`b56fc29d3016e641754765244b5ba3f9cc504671`, with its original MIT/Apache 2.0
texts and package metadata retained. Original archive SHA-256:
`fc86a32b2eef9859e1e7d323c6d1a9150fe77aa17c30fd05abebc12f645929dc`.
`bevy-render.patch` records all source changes against that archive.
`bevy-render.upstream.json` records the published file hashes. The handheld
harness reverses the patch in an isolated temporary repository and compares
every file, including both license texts, without downloads or personal caches.

The patch exposes `SlabAllocatorSettings::max_allocation_nodes`. Its default
stays 131,072 nodes per slab. The experimental zero-storage GLES renderer
requests 16,384 nodes, reducing the measured over-allocation of offset-allocator
bookkeeping. Node capacity is independent of slab byte capacity; exhausted
bookkeeping uses the existing spill-to-another-slab path and never omits meshes.
The ordinary desktop/storage graph retains its previous capacity.

The focused native GPU regression forces node exhaustion with eight nodes while
all payloads fit in one slab by bytes, checks three complete patterned readbacks
over free/reallocation, then frees every allocation. Full-scene captures and
allocation profiles remain required to establish visual parity and actual
memory savings. This is not a Mali or complete handheld feasibility claim.

The opt-in `ViewTargetImageAliases` resource permits nominated image targets
to share main texture A with their output. Eligibility requires matching
dimensions, formats and usages, MSAA off, and a shared camera group whose
outputs skip or replace without clearing. Identity output draws are skipped;
postprocessing through B retains its ordinary output copy. Screenshot output
overrides do not change A. Changes between aliased and cached backing preserve
the previously selected texture through a transition-only copy before rendering.
ReRAC nominates only its native 640×480 GameFrame when
`RC_NATIVE_FRAME_ALIAS=1`; this experiment is off by default. The focused
`direct_present::tests::native_frame_alias_preserves_load_flip_and_capture`
test covers retained pixels, A/fallback transitions, postprocess B and capture.

`DeferMsaaResolve` lets a camera with skip output retain its multisample color
attachment for the next camera. The fixed Ports sky camera uses it because
the world camera loads the same samples and resolves the composed scene.

The native GLES program cache is opt-in through
`WGPU_GLES_PROGRAM_CACHE_DIR`. It stores driver-linked program binaries with
exact generated-source/stage/link-binding/driver identity, bounded to128MiB.
Restores rebuild Naga reflection and run ordinary post-link resource mapping;
rejected or corrupt entries fall back to compilation. Writes are atomic and
cache hits do not rewrite files. `gles.patch` includes the implementation.
Ports play and the handheld scene suites share the managed SD2 directory.
Other automated runs can select an explicit cache path. See the shader-cache
population report.
