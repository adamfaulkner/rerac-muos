# Native render backends and the Linux dev container

Normal builds include wgpu's native GLES backend alongside the existing Vulkan,
Metal and DX12 backends. `WGPU_BACKEND=gl` selects GL; `WGPU_BACKEND=vulkan`
selects Vulkan. Leaving the variable unset preserves wgpu's normal adapter
selection. `cargo build -p rc-engine --no-default-features` omits GLES.

Use exactly `WGPU_BACKEND=gl` for GL presentation. ReRAC supplies winit's owned
display connection to wgpu for this selection, working around Bevy 0.19's
display-less EGL initialization. Automatic selection and lists mixing GL with
other backends retain Bevy's original initialization; if they select GL on an
ES-only machine, select `gl` explicitly instead. The explicit GL path preserves
`WGPU_ADAPTER_NAME`, `WGPU_FORCE_FALLBACK_ADAPTER`, power preference and the normal
device-feature policy.

The GL path requests **OpenGL ES 3.2** when wgpu creates an ES context and checks
the actual driver's version at startup. On EGL implementations advertising both
desktop OpenGL and OpenGL ES, wgpu first tries desktop OpenGL; its ES minor-version
setting does not force the ES API. A successful desktop context therefore uses
desktop OpenGL 4.3 or later. ES-only implementations naturally use the ES path.
ReRAC additionally requires at least eight storage
buffers per shader stage: animated characters use six custom vertex bindings,
plus Bevy's mesh and visibility buffers. The ES 3.2 version alone does not
guarantee enough storage bindings on every device. An insufficient version or
binding limit produces a clear startup error. This is native GLES support;
WebGL 2 cannot run these storage-buffer shaders.

On GL, the startup log includes the actual GL version and configured storage
buffer limit. wgpu's `AdapterInfo` should name the intended GPU and `backend: Gl`.
Use those lines to distinguish hardware rendering from a software adapter.

## Build and run with rootless Podman

The `.devcontainer/` image contains Rust, the native build libraries, and modern
Fedora Mesa drivers. No host development packages are needed. Its pinned Rust
image provides Rust 1.99.1; `Cargo.lock` fixes Rust dependency versions. Fedora
packages come from the Fedora 43 repositories. The commands below assume a Linux
desktop with `/dev/dri`, X11 or Xwayland, and an already extracted game-data folder.

From the repository root:

```sh
podman build -t localhost/rerac-dev -f .devcontainer/Dockerfile .devcontainer
podman run -d --name rerac-dev \
  --userns keep-id --user "$(id -u):$(id -g)" --group-add keep-groups \
  --device /dev/dri --security-opt label=disable \
  -v "$PWD:/workspace/rerac" \
  -v rerac-cargo:/home/dev/.cargo \
  -v "$HOME/.local/share/rerac/games/rac1/data:/game-data:ro" \
  -v /tmp/.X11-unix:/tmp/.X11-unix:ro \
  -e DISPLAY="$DISPLAY" \
  -e RC_DATA_DIR=/game-data -e RC_SETTINGS_FILE=0 -e RC_SAVE_DIR=0 -e RC_CACHE=0 \
  localhost/rerac-dev sleep infinity
podman exec -it rerac-dev .devcontainer/run.sh gl
```

Adjust the host side of the `/game-data` mount to your own extracted data. The
read-only mount and the three zero-valued switches isolate development runs from
normal settings, saves and caches. `--group-add keep-groups` retains access to
the GPU's render node under rootless Podman. X11 setups requiring an authorization
cookie also need their Xauthority file mounted read-only and `XAUTHORITY` set to
its container path. The `devcontainer.json` provides the same GPU, data and X11
mounts for a compatible Dev Containers client.

The default boot starts with the memory-card check. These isolated development
runs use `RC_SAVE_DIR=0`, so the game displays its no-card warning; press Enter
or Space to continue through the publisher logos to the title. For normal play
with a persistent card, use the play launcher below.

Switch backend with `.devcontainer/run.sh vulkan` or `.devcontainer/run.sh auto`.
The helper runs Cargo inside the container, uses the matching source shaders,
and supplies the dynamic Bevy library path automatically. Initial compilation is
substantial; subsequent rebuilds reuse the Cargo volume and workspace target.
The container can be stopped and restarted with `podman stop rerac-dev` and
`podman start rerac-dev`.

### Controllers in a separate play container

Connect controllers before creating the play container, then run these commands
on the host from the repository root:

```sh
.devcontainer/start-play.sh --list-controllers
.devcontainer/play.sh gl
```

For actual GLES on the validated Mesa setup:

```sh
MESA_GL_VERSION_OVERRIDE=3.2 .devcontainer/play.sh gl
```

The host helper discovers evdev nodes whose udev properties identify them as
joysticks, passes only those nodes with read/write access, and mounts udev's
device metadata read-only so Bevy's gilrs backend can identify them. It retains
the GPU, extracted-data, Cargo and display mounts described above. Keyboard and
mouse event nodes are not passed through; their normal window input remains
available. The game maps the controller's South button to Cross, East to Circle,
and Start to the pause/menu button.

`play.sh` starts or reuses the separate `rerac-play` container and runs the
release build. `start-play.sh` alone prepares an idle container and prints the
normal play launch command. Both leave `rerac-dev` and any running games untouched.
Podman fixes device access when creating the container: if the controller node list changes, close
the play container's game, explicitly stop/remove only `rerac-play`, then run
the helper again. It reports a changed list and never replaces a container
automatically. `RERAC_PLAY_CONTAINER` chooses another play-container name;
`RERAC_GAME_DATA` overrides the host data folder and `RERAC_DEV_IMAGE` the image.
Settings and caches remain isolated with their existing zero-valued switches.
The standard Dev Containers configuration does not dynamically add
controller nodes; use this host helper for controller play.

On the initial Fedora setup, the helper-selected 8BitDo SF30 Pro in USB XInput
mode was detected inside `rerac-play` as `Microsoft X-Box 360 pad`. Both gilrs
and Bevy logged a connected gamepad while the renderer used actual ES 3.2.
This verifies discovery and device access; it does not replace checking the
physical controls during play.

### Persistent play memory card

The normal play launcher enables a separate memory card at host
`work/play/memcard`, exposed through the workspace bind as
`/workspace/rerac/work/play/memcard`. Its save files survive game exits and
container restarts. The folder is ignored by Git and is independent of the
launcher-installed game's native memory card. Use the game's New Game, Save
Game and Load Game menus; on an empty card, accept its prompt to create the
Ratchet & Clank save data and choose a slot.

The launcher supplies this path on every `podman exec`, so it also works with
an existing `rerac-play` container originally created with `RC_SAVE_DIR=0`.
It also forwards the host's explicit `TZ`, or derives the host timezone from
its `/etc/localtime` zoneinfo symlink, so new save timestamps use local time.
An already running game keeps its current card selection; use the play launcher
for the next session. To enable the card with the direct command:

```sh
podman exec -it -e RC_SAVE_DIR=/workspace/rerac/work/play/memcard \
  -e MESA_GL_VERSION_OVERRIDE=3.2 -e RC_NOVSYNC=1 \
  rerac-play .devcontainer/run.sh gl --release
```

For direct `podman exec` launches, also supply `-e TZ=<your IANA timezone>` when
the container's timezone differs from the host. `play.sh` handles this for the
normal launch command above.

An explicitly supplied `RC_SAVE_DIR` overrides the play default; `0` or an empty
value still means no card. For example, `RC_SAVE_DIR=0 .devcontainer/play.sh gl`
retains the isolated no-card behavior. The development `run.sh` and automated
rendering checks continue to default to no card; the persistent default belongs
to the normal play workflow.

An independent ES 3.2 UI check used a separate validation card: New Game created
the card files and saved slot 0, then a new process displayed that occupied slot
and loaded it into Veldin with zero card errors. The resulting 59,912-byte save
passed all 21 section CRC checks. The user's play card was not used for this
check; captures, traces and file validation are recorded in
`work/memory-card-validation/RESULTS.md`. The launcher's timezone context was
also checked against the host's PDT date, separately from this earlier UTC card.

### Standalone builds

For a standalone development binary (optimized game code and dependencies, no
dynamic Bevy library), build without the `dev` feature and keep its shaders together:

```sh
podman exec rerac-dev cargo build --locked -p rc-engine --config profile.dev.opt-level=3
mkdir -p work/build/gles32-dev/assets
cp target/debug/rerac work/build/gles32-dev/
cp -R crates/rc-engine/assets/. work/build/gles32-dev/assets/
podman exec -e WGPU_BACKEND=gl rerac-dev work/build/gles32-dev/rerac
```

This local copy leaves launcher-installed versions untouched. It retains development
assertions and debug information; use the release command below for a release artifact.

A standalone build uses `cargo build --release --locked -p rc-engine` inside the
container, without `--features dev`; keep `crates/rc-engine/assets` beside the
executable as `assets/` when moving it. The existing
[`tools/package/`](../../tools/package/README.md) workflow creates launcher version
folders containing the executable and matching shaders. Binaries built against
Fedora's native libraries require compatible libraries on the destination;
the dev-container helper is the supported local run path for this setup.

Use a release build for performance measurements and normal play. The opt-level
3 development build above still retains development assertions and overflow
checks; the `dev` feature also dynamically links Bevy for quicker iteration.
Normal play uses `play.sh` above with its persistent card. For an isolated
development or performance run, `run.sh` can build and run the release profile:

```sh
podman exec -e RC_NOVSYNC=1 rerac-dev .devcontainer/run.sh gl --release
```

For a standalone release copy with matching assets, create a fresh candidate
directory. Keep existing frozen references such as `work/build/gles32-release/`
and their manifests intact; the example generates a unique destination:

```sh
podman exec rerac-dev cargo build --release --locked -p rc-engine
mkdir -p work/build
candidate_dir=$(mktemp -d work/build/gles32-release-candidate.XXXXXX)
mkdir "$candidate_dir/assets"
cp target/release/rerac "$candidate_dir/"
cp -R crates/rc-engine/assets/. "$candidate_dir/assets/"
podman exec -e WGPU_BACKEND=gl -e RC_NOVSYNC=1 rerac-dev "$candidate_dir/rerac"
```

## GL presentation and uploads

With `RC_NOVSYNC=1`, GL can select Immediate presentation when its actual EGL
configuration supports interval zero. The patched HAL checks the configuration's
minimum and maximum interval, creates a real back-buffered window surface, and
applies interval zero while that surface is the current draw target. FIFO uses
interval one, including after surface reconfiguration. The log records the
selected present mode, queried buffering and interval range, and applied
interval. A compositor or driver can still restrict presentation.

GL runs the render-preparation, root render-graph and Core3d/Core2d camera
schedules on its render thread. This avoids migrating a single locked EGL
context among worker systems and reduces scheduling overhead. The gameplay
schedule remains parallel; camera ordering, draw calls and render dependencies
stay the same. `RC_GL_SINGLE_THREAD=0` restores Bevy's parallel render schedules
for a diagnostic comparison.

Native EGL ES adapters also keep pure `MAP_WRITE | COPY_SRC` upload staging in
CPU memory and use the HAL's existing exact-range buffer/texture copy paths.
This avoids a GL allocation/map/flush/unmap and EGL handoffs for every upload.
Actual GPU buffers retain their types and usages; immutable `COPY_DST` storage
allows the required sub-updates. Direct primary-buffer mappings and readback
retain their existing path. `WGPU_GLES_CPU_STAGING=0` restores mapped GL staging
for a diagnostic comparison. Desktop GL, WebGL and other native backends retain
their existing staging policy.

For an independent render/presentation-call counter, set `WGPU_GLES_TIMINGS=1`.
It reports successful HAL presents per second and the mean CPU time inside
`eglSwapBuffers` every five seconds. Those timings exclude draw work and
asynchronous GPU completion; neither that counter nor the application's FPS
counter measures physical monitor refreshes. A private 60 Hz output can accept
more than 60 game submissions per second while still refreshing at 60 Hz.

## Rendering compatibility

The PS2 interpolates vertex colour and fog linearly in screen space. Simply
removing WGSL's `@interpolate(linear)` makes them perspective-correct and changes
the picture. Naga's GLSL ES writer rejects that qualifier even for ES 3.2.

GL materials therefore use ordinary perspective varyings containing `a * w`,
where `a` is the attribute and `w` is the final vertex clip-position W. The
fragment multiplies that varying by `@builtin(position).w`, which is reciprocal
clip W at the fragment. For screen barycentric weights `lambda`, perspective
interpolation yields `sum(lambda * a) / sum(lambda / w)`; the reciprocal-W
multiply cancels the denominator. This also handles vertices created by
homogeneous clipping. Texture coordinates keep their existing interpolation;
the sky's originally affine UVs use the same reconstruction as its colour.
Flat fields stay flat. Vulkan, Metal and DX12 retain their original native
screen-linear shader interfaces.

GL also uses correctly sized fallback texture arrays and pads particle packs
whose layer counts would otherwise trigger wgpu's cube-texture heuristic. Original
particle indices and pixels stay intact. It uses a single sRGB menu
snapshot view, since this backend does not support the native path's UNORM/sRGB
view reinterpretation. The snapshot shader preserves GS integer darkening and
converts the resulting bytes to linear colour before the sRGB attachment encodes
them. GL exposes at most four storage textures per stage to Bevy, disabling its
unused environment-map generation and ambient-occlusion pipelines; game shaders
use storage buffers and retain the full buffer limits. ReRAC supplies its own
PS2 lighting, mip chains and shadows, so these Bevy passes are not part of its
picture.

The GL mesh-view pass uses Bevy's exact layouts with the real camera/global
uniforms and cached empty PBR resources. This avoids Bevy's per-frame unused
shadow-array allocation, including its incompatible single-element GL array
views. The game never spawns Bevy lights or probes; a runtime assertion protects
that assumption and rejects optional Bevy prepasses and screen effects. The
game's own shadow-volume, fog, water, lighting and display-blend passes remain
active. The default Bevy global ambient light is unused. The Swingshot rope
uses a dedicated unlit material: StandardMaterial's runtime `unlit` flag still
compiles shadow sampling that requires `GL_EXT_texture_shadow_lod`, unsupported
by the handheld. The existing unlit assertion alone does not establish shader
compatibility. Other native backends retain Bevy's existing view preparation.

Two focused fixes to the exact locked Naga/wgpu-hal 29.0.4 sources preserve real
multisampling on GL: unsigned sample-index GLSL emission and correct allocation,
attachment and binding of sampled multisample textures. The shadow pass keeps
its existing per-sample algorithm. See [`vendor/README.md`](../../vendor/README.md)
for the original versions, archive checksums, licenses and complete patch set.

## Validation

Run checks inside the container:

```sh
podman exec rerac-dev cargo check-all
podman exec -e RC_EXTRACTED=/game-data -e RC_SETTINGS_FILE=0 -e RC_SAVE_DIR=0 -e RC_CACHE=0 \
  rerac-dev cargo xtask test-quick rc-engine
```

The engine's compatibility tests compose the real varying declarations and
encode/decode expressions from all ten affected shaders, validate them with
Naga, and emit both vertex and fragment stages as GLSL ES 3.20 and desktop GLSL
4.50. The tests assert that native shaders retain `noperspective` and that GLES
shaders compile without it. Additional tests cover version/limit checks and
unequal-depth interpolation, including a homogeneous clip edge. Complete Bevy
pipelines still need a real rendering run.
The sample-index regression and particle-array allocation tests cover the two
additional GL resource/shader failures found by the all-level and MSAA runs.
The explicitly ignored `native_gles_upload_ranges` test requires a real ES 3.2
adapter. It checks offset/overlapping buffer writes, destination reuse across
submissions, nonzero-offset mapped staging copies into an array texture,
padded rows and exact GPU readback. Run it through the test entrypoint:

```sh
podman exec -e MESA_GL_VERSION_OVERRIDE=3.2 -e RC_EXTRACTED=/game-data rerac-dev \
  cargo xtask test-quick rc-engine --filter native_gles_upload_ranges --ignored --nocapture
```

For a deterministic Mesa comparison, build the standalone binary above and
capture the same frame with each backend on the private virtual display:

```bash
mkdir -p work/gles-validation
for backend in vulkan gl; do
  backend_args=(-e WGPU_BACKEND="$backend")
  if [ "$backend" = gl ]; then backend_args+=(-e MESA_GL_VERSION_OVERRIDE=3.2); fi
  podman exec "${backend_args[@]}" \
    -e RC_LEVEL=1 -e RC_FRONTEND=0 -e RC_SCENE=0 -e RC_AUDIO=0 \
    -e RC_RESOLUTION=720 -e RC_ASPECT=4:3 -e RC_SCREENSHOT_FRAME=180 \
    -e RC_SCREENSHOT="/workspace/rerac/work/gles-validation/novalis-$backend.png" \
    rerac-dev .devcontainer/with-validation-display.sh work/build/gles32-dev/rerac
done
```

Inspect the PNGs and logs, including terrain, characters, scenery, water,
shadows, HUD, transparent effects and front-end/menu passes. Different rasterizers
can differ at edges and integer colour-rounding boundaries. A first-level image
does not cover every material variant: repeat across levels and a scripted
gameplay sequence before claiming broader device support.
The complete level inventory is `RC_LEVEL=0` through `18`. Repeat representative
captures with `RC_MSAA=2`, `4` and `8` to exercise sampled multisample textures
and per-sample shadows; check the startup log for the actual supported sample
count, since device limits may clamp a request.

On Mesa systems which normally select desktop GL, use
`podman exec -e MESA_GL_VERSION_OVERRIDE=3.2 ...` for the `gl` capture to make
wgpu's desktop 3.3 context request fail and exercise its native GLES fallback.
This caps the **desktop** API only; leave `MESA_GLES_VERSION_OVERRIDE` unset.
Confirm the game's actual adapter log reports `OpenGL ES 3.2`, rather than
inferring ES use from `backend: Gl`. This is a Mesa-specific validation setting,
not a portable forced-ES option in wgpu.

For unattended captures or timing, use the container's private GPU-backed Weston
output. A locked or occluded host desktop can throttle EGL presentation to about
one frame per second, blocking `eglSwapBuffers` despite an otherwise idle GPU.
The helper creates a 1280×960 virtual output at 60 Hz with no idle timeout;
it does not change the host desktop session:

```sh
podman exec -e WGPU_BACKEND=gl -e MESA_GL_VERSION_OVERRIDE=3.2 \
  -e RC_AUDIO=0 -e RC_FRONTEND=0 -e RC_SCENE=0 -e RC_LEVEL=1 \
  rerac-dev .devcontainer/with-validation-display.sh work/build/gles32-dev/rerac
```

Use `WGPU_BACKEND=vulkan` without the Mesa override for a matched Vulkan run.
The helper reuses an existing `wayland-validation` socket or starts Weston and
stops that compositor when the command exits. Its log is
`work/gles-validation/weston.log`; confirm it names the hardware GPU, rather than
a software renderer. The game still presents its complete window to this virtual
output, so `RC_CAPTURE_WINDOW=1` can validate the final presentation pass too.

For explicitly software-only probes, a fresh `XDG_RUNTIME_DIR` plus
`RERAC_VALIDATION_RENDERER=pixman` selects a software compositor; the default
remains `gl`. Renderer selection applies when starting a new output, so do not
reuse an existing GPU socket for a software claim. The handheld `egl-native
--software` lane also uses SHM Xwayland with GLX disabled and requires the actual
llvmpipe client renderer. It retains strict full-stack error checks and does not
infer hardware or physical display behavior from software pixels.

The initial target is Fedora 43 on an AMD Radeon 760M (Phoenix), Mesa 25.3.6.
A real EGL ES 3.2 context on this adapter exposes 16 vertex and fragment storage
blocks, 32 varying vectors, eight colour attachments and eight MSAA samples.

Initial functional validation on 2026-10-16 captured all 19 levels with the same
optimized standalone development build on Vulkan and actual OpenGL ES 3.2, at
960×720 (4:3). Matched captures also
covered 2×, 4× and 8× MSAA, the Swingshot's unlit cable, the title/front-end and
pause menu, movement/jump/attack, a cutscene, water above and below its surface,
shadow toggling, LOD tinting and the actual presented window. Fifteen scenario
pairs supplemented the 19 level pairs. The options-menu replay changed AA from
Original to Off, 2× and 4×, then resumed gameplay without restarting the renderer.
The particle-pack case on level 13 specifically verifies the restored lamp glows
and orange particles. These are results for this GPU/driver, rather than a claim
about every ES 3.2 implementation or a complete game playthrough.
An independent fresh-container check also rendered level 13 with 4× MSAA into
the presented window using both native ES 3.2 and unforced desktop GL 4.6.

The initial support build measured 39.4 GLES FPS versus 123.6–124.3 Vulkan FPS
in a 25-second normal-clock level-1 run at 720p, Original AA and
`RC_NOVSYNC=1` on that private output. Its upstream GL backend advertised FIFO
only and left EGL's default interval one active. The presentation correction
selects real Immediate/interval zero on this configuration; independent HAL
present counts confirm the resulting cadence. These application and HAL-call
measurements do not isolate GPU rendering cost or predict other desktops and
drivers.

The subsequent standard release build sustained **105.9–113.6 application FPS**
across three independent 45-second GLES runs of that same level-1 workload,
with audio disabled and normal wall-clock time, excluding the first five-second
warmup window. Per-run steady medians were
107.2, 107.4 and 107.4 FPS. Independently counted successful HAL presents stayed
above 105.9/s in every steady window. All three runs completed with valid
960×720 captures and no runtime or graphics errors. Interleaved release Vulkan
controls had steady medians of 113.5–114.7 FPS. This is submission headroom on
the private 60 Hz Weston output; it does not mean the display physically scanned
out more than 60 frames per second. The earlier development artifact differs in
both build profile and presentation policy, so the before/after figures do not
isolate the gain from any one optimization.

The tested release executable is `work/build/gles32-release/rerac`, SHA-256
`8688461a3cad28e2acfbcd1318ab452f7edad315468a8467d8080867c9a7c8ec`.
Its adjacent `build-info.json` records the build command and matching source,
shader and dependency-patch hashes. Detailed independent timing records are in
`work/gles-performance/final-release-timing.md`.

That release also passed 36 capture checks: all 19 levels on actual ES 3.2,
12 focused GLES cases and five matched Vulkan controls. These retained the
earlier scene content, including level-13 glows, water, the cable, cutscene
effects and 2×/4×/8× MSAA. Presented-window cases covered both Immediate and
FIFO, and the AA-options replay reconfigured multisampling during gameplay.
The release's level-13 reference comparison was pixel-identical. A fresh
declared-image container rendered level 13 with 4× MSAA into the actual window
on both ES 3.2 and desktop GL 4.6, with GPU debugging and validation enabled.
The AA-options case retains an optional missing frontbin HUD asset warning
also present in its original reference; it is not a new renderer failure.
The detailed capture audit and comparisons are in
`work/gles-performance/release-8688461a/validation-results.md`.
A separate validation program using the release's exact compiled wgpu/winit
dependencies reconfigured one Wayland/EGL surface Immediate → FIFO → Immediate.
It completed 30 presents per phase and logged applied intervals 0 → 1 → 0 on
the same back-buffered ES 3.2 surface. This checks interval restoration without
adding a game setting or test hook.

The performance-pass container checks passed workspace type checking, the build without the
GLES feature, Clippy (with warnings), and 1,034 unit/bin tests (four ignored), with
`RC_EXTRACTED=/game-data` pointing at the read-only data mount. Two focused,
data-backed Swingshot integration tests also passed. The ignored GPU upload and
exact-readback regression passed separately with CPU staging both enabled and
disabled on actual ES 3.2. Optional absent fixtures
can still make individual existing tests return early; the fixture-free GLES
tests and actual rendered captures provide separate evidence. Seven of eight
repository guards passed; the remaining personal-path guard fails on unchanged
baseline references in `gameplay.rs` and `input_map.rs`.

A subsequent startup fix adapts the boot's direct-frame pictures for sampled
menu rendering: their unused stored alpha becomes opaque GS alpha, preserving
RGB and the genuine transparency of the title logo. Its standalone artifact is
`work/build/gles32-release-bootfix/rerac`, SHA-256
`70a105656f5165b76367dfe659e380c02d64a6ee9fdc0833dae0230f1730be4c`.
Two focused decode/presentation regressions passed, including actual extracted
boot pictures. True-default presented-window captures on ES 3.2 and Vulkan
showed byte-identical readable no-card warnings, and a scripted ES run continued
through the complete publisher movie to the title menu. The original release
reproduced the blank warning under the same conditions. This startup-only
change leaves the rendering and upload optimizations above intact; the recorded
performance measurements belong to the preceding `8688461a…` artifact.
See `work/gles-performance/startup-fixed/startup-validation-results.md` for the
full startup evidence, including a preserved unsuccessful exploratory capture.

## Integer texture record reads

The optional `vertex-data-textures` renderer retains the source `ShaderBuffer`
bytes and uploads complete u32 words into an RGBA32Uint texture. Texel zero
keeps the original byte length. The upload clears an incomplete final word
and all allocation padding: the existing word readers already return zero
there because their logical count is `byte_length / 4`.

`data_record_vec4u`, `data_record_vec4f` and `data_record_mat4f` use this zero
padding to avoid fetching the byte-count header for each aligned record. They
check physical texture bounds before fetching; unaligned vec4s use the general
reader. Scalar/vector readers and logical array-length queries keep their
original behavior. Actor, terrain, prop, shrub and billboard record layouts
use these helpers without changing geometry, lighting, game time or fidelity.

Focused CPU packing checks compare aligned records with independent logical
word reads, including odd byte lengths and zero padding. Real GLES readbacks
cover both reader paths, row boundaries, incomplete final words, physical
out-of-bounds addresses, dynamic updates, resize and 4x MSAA. Full-scene native
and physical performance results remain separate gates recorded in the handoff.

## Experimental handheld allocation policy

On Linux/glibc, the optional `vertex-data-textures` renderer configures
`M_MMAP_THRESHOLD` to a fixed 128 KiB before loading level data or starting
Bevy/driver workers. This holds glibc's initial large-allocation threshold
instead of letting it grow with loading patterns; freed large temporary buffers
can return to the kernel. The process also reclaims unused pages once per level
and new pipeline batch, before shader compilation and after real pipelines are
ready. Ordinary play uses these hooks independently of capture/diagnostics.
See [GNU malloc tunables](https://sourceware.org/glibc/manual/latest/html_node/Malloc-Tunable-Parameters.html)
and [the implementation](../../crates/rc-engine/src/heap_reclaim.rs).

The first main-world reclaim per level generation also asks `rc-data` to
release cache entries with no live consumers for the active data folder. Live
Arcs and disk-cache files remain intact; a later cutscene request reloads an
evicted lump normally. The interaction class-blob helper keeps only a request's
Arc, so it no longer independently pins an entire level core. Native 031130
releases 18,408,832 payload bytes and preserves exact pre-change Veldin pixels;
payload bytes are not an RSS reduction. Eviction runs at the loading boundary,
not on every gameplay frame. Native and A53 data tests cover live ownership,
root isolation, exact reload and disk-cache reuse. Target memory results belong
to the current handheld evidence/handoff.

Actual Mali Veldin 024323 passes full capture/lifecycle at the unchanged
600-MiB worker ceiling, with exact pre-policy pixels, zero limit failures and
535.24-MiB cgroup high water. Sampled game/helper PSS is 633.78 MiB; complete
GPU accounting, the whole-stack 650-MiB gate, audio/controls, all-level fidelity
and sustained performance remain open. The [handheld plan](../plan/rg40xxh-muos.md)
and [handoff](codex-handoff.md) own current acceptance/evidence; the older native
performance reports above do not measure this feature or the handheld.
