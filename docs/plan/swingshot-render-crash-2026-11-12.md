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
For a fresh `dev,vertex-data-textures` build, run `target/debug/rerac` with
`LD_LIBRARY_PATH=/workspace/rerac/target/debug/deps:$(rustc --print target-libdir)`
inside the container; do not reuse the older frozen GLES validation binary.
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
Fix commit: `b616894`.

Local validation passed using the fresh `dev,vertex-data-textures` build.
The Aridia frame-120 capture visibly shows Ratchet attached to the rope;
renderer reports actual OpenGL ES 3.2 on the host AMD adapter. No shader,
pipeline validation or device-loss failures. Three initial EGL context
negotiation errors precede the successful ES fallback. Internal 480p was
presented in a 1024×768 test window. Evidence:
`work/handheld/swingshot-crash/20261112T043257Z-host-rope/`.
Two loader-only attempts preceded the successful launch; neither entered the
game. The target-libdir command above avoids repeating that setup mistake.

ARM build `20261112T044331Z-build-d9a599e2a20c` passed (306.9 seconds).
Delta deploy `20261112T044912Z-deploy-2dfb0b5a843a` produced release
`ec53fde18954c7703ea3650adf77638f7738b4b633c68ce7a196b13d1fe135b9`.

Both actual Mali-G31 ES 3.2 regressions passed, with clean controller/lifecycle
results and no shader/GLES/render failures:

| Aridia action | Sample | FPS | Game Hz |
|---|---:|---:|---:|
| Swing | 10.07 s | 25.53 | 53.35 |
| Pull | 10.03 s | 25.33 | 60.02 |

These are crash regressions, not a new FPS acceptance result. The normal-clock
screenshots were captured after the scripted hold could have ended; label them
post-use images. The host's frame-120 screenshot is the clear held-rope visual.
Device evidence lives under `work/handheld/native-pipeline-experiments/` in
`swingshot-20261112-swing` and `swingshot-20261112-pull`. Both temporary device
runs were removed after collection.

Installed into normal Ports with settings preserved. Receipt:
`work/handheld/native-pipeline-experiments/swingshot-install-20261112T045430Z/receipt.json`.
User saves, brightness and graphics/performance settings were untouched; no
runtime image transfer. The oldest 00071 backup was removed before deployment;
SD2 now retains current ec53 plus b4cfa and 70f. Device left idle at launcher.

## Workflow review

The workflow-only Astra review at this task's roughly 30-minute boundary
recommended starting crash triage with the exact recent log tail, reusing
complete launch commands (fresh binary plus both dynamic-library paths and
recorded ARM image ID), and giving the test operator authority for the entire
conditional deploy/test/cleanup/install sequence. A nominal ten-second device
sample costs about 90 seconds including loading and collection; poll on that
scale. For a held-rope screenshot, hold input past both the five-second warmup
and measurement window, or use the known frame-120 capture. These are workflow
changes, not additional release gates or renderer optimization suggestions.
