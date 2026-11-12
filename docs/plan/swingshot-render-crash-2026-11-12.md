# Swingshot crash on the handheld

The playable native build (`5f0240e`, device release `b4cfa466…`) exited when
the Swingshot rope first became visible. The user's device log identifies the
cause: `pbr_alpha_blend_mesh_pipeline` failed fragment compilation because
`GL_EXT_texture_shadow_lod` is unsupported, followed by an invalid pipeline
and fatal `Internal RenderError`.

The rope used `StandardMaterial { unlit: true, ... }`. Its unlit flag is a
runtime material value, so the standard PBR shader still compiles shadow
sampling functions even though the rope never uses them. Ordinary terrain
and actor benchmarks use custom shaders and did not exercise this pipeline.

The fix uses a dedicated `RopeMaterial` with a texture and sampler, and
`swingshot_rope.wgsl`. Mesh positions are already in world space, so the vertex
shader applies the camera's clip transform directly. The fragment shader
returns the sampled texture. The existing sRGB texture, doubled GS alpha,
straight alpha blending, depth test and two-sided rendering are preserved.
There is no lighting, shadow, fog or PBR-fragment dependency. The world camera
uses no tone mapping/dithering, so no extra color conversion is needed.

## Focused regression

Run the actual rendered rope, not only the headless hero tests. Known Aridia
swing repro (from the existing GLES interaction captures):

```text
RC_LEVEL=2 RC_FRONTEND=0 RC_SCENE=0
RC_HERO_AT=71.00,271.08,47.00,1.571
RC_GIVE_ITEMS=12
RC_PLAY_SCRIPT=20-160:press CIRCLE
RC_SCREENSHOT_FRAME=120
```

Use isolated `RC_SETTINGS_FILE=0 RC_SAVE_DIR=0 RC_CACHE=0`, native 480p,
`vertex-data-textures`, and the existing container validation-display wrapper.
Host GL must report actual GLES (`WGPU_BACKEND=gl`,
`MESA_GL_VERSION_OVERRIDE=3.2`, no `MESA_GLES_VERSION_OVERRIDE`). Inspect the
capture for the actual rope and the log for shader/pipeline failures. Mesa
may support the problematic extension, so a successful host test alone is
insufficient: replay on Mali as well.

A real Aridia pull target is also available at
`RC_HERO_AT=136.17,263.00,31.00,-1.571`. The device helper
`work/handheld/native-pipeline-experiments/queue_swingshot.py` accepts the
published candidate JSON and `swing` or `pull`; it holds Circle for ticks
20–800 and records a ten-second audio-enabled normal-clock run. Collect and
clean its exact run with the existing helpers. Keep one current and at most
two older game releases, delta-deploy, reuse the runtime, preserve the user's
save card and settings, and do not repeat game-data verification.

Initial evidence:
`work/handheld/swingshot-crash/20261112T043050Z/port/last-game.log`.
Validation and installation results will be recorded after the focused runs.
