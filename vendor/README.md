# Focused wgpu 29 GLES fixes

These are the exact published **Naga 29.0.4** and **wgpu-hal 29.0.4** crate
sources selected by the project's lockfile, with the small changes listed below.
Both originate from gfx-rs/wgpu commit
`e99f5305ded96ff7006f0714d043a7f735bd45c2`; their original Cargo metadata,
MIT license and Apache 2.0 license remain in each directory. Cargo patches these
two crates only; they are excluded from the ReRAC workspace membership.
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

`WGPU_GLES_TIMINGS=1` enables sparse EGL diagnostics in this patched backend:
successful HAL presents per second and the mean time inside `eglSwapBuffers`.
It measures submission/presentation-call cadence, not completed asynchronous
GPU work or physical monitor refreshes. Surface configuration logs identify the
actual back buffer, supported interval range, selected mode and applied interval.

These changes preserve the existing per-sample shadow algorithm and Vulkan
behavior. They do not change context API selection or relax shader validation.
The engine tests check the emitted sample-index cast, and real GLES MSAA
captures validate allocation, per-sample shading and composition together.

When updating wgpu, compare these fixes with upstream and remove the patches
once the replacement version covers them. Run both backend captures with
multisampling enabled before removing either patch.
