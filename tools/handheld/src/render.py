"""Native GLES validation of the integer vertex-data renderer; not Mali acceptance."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess

from common import REPO, run_logged, sha256, write_json
from build import freeze_source


def native_stage(stage):
    """Verify the complete immutable native stage and its build inputs."""
    stage = Path(stage).resolve()
    if stage.name != "candidate" or not stage.is_relative_to(REPO / "work/handheld"):
        raise ValueError("Use a frozen native candidate under work/handheld")
    info = json.loads((stage / "build-info.json").read_text())
    if info.get("kind") not in ("native-storage-candidate", "native-integer-vertex-data-candidate"):
        raise ValueError("Not a native renderer candidate")
    source, profile = stage.parent / "source.json", stage.parent / "profile.json"
    if info["source_sha256"] != sha256(source) or info["profile_sha256"] != sha256(profile):
        raise ValueError("Native candidate source/profile receipt changed")
    paths = list(stage.rglob("*"))
    if any(p.is_symlink() for p in paths) or {str(p.relative_to(stage)) for p in paths if p.is_file() and p != stage / "build-info.json"} != set(info["files"]):
        raise ValueError("Native candidate file set changed")
    for name, expected in info["files"].items():
        path = stage / name
        if Path(name).is_absolute() or ".." in Path(name).parts or not path.resolve().is_relative_to(stage) or sha256(path) != expected:
            raise ValueError(f"Native candidate content changed: {name}")
    inputs = json.loads(source.read_text())["source_sha256"]
    for name, expected in info["files"].items():
        if name.startswith("assets/") and inputs.get("crates/rc-engine/" + name) != expected:
            raise ValueError(f"Native asset differs from frozen source: {name}")
    return stage, info, source, profile


def capture_stage(run):
    origin = run / "candidate-origin.json"
    if origin.is_file():
        receipt = json.loads(origin.read_text())
        result = native_stage(receipt["stage"])
        if receipt["manifest_sha256"] != sha256(result[0] / "build-info.json"):
            raise ValueError("Native candidate origin receipt changed")
        return result
    return native_stage(run / "candidate")


def build_native(run, vertex_data_textures):
    argv = [os.environ.get("CARGO", "cargo"), "build", "--release", "--locked", "-p", "rc-engine", "--bin", "rerac", "--message-format=json"]
    if vertex_data_textures:
        argv += ["--features", "vertex-data-textures"]
    write_json(run / "compile-command.json", {"argv": argv, "scope": "Native release; explicit integer vertex data or ordinary storage reference; no dev/dynamic linking"})
    if run_logged(argv, run / "compile.log", timeout=3600):
        return ["Native vertex-data release build failed"]
    executable = None
    for line in (run / "compile.log").read_text(errors="replace").splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if record.get("reason") == "compiler-artifact" and record["target"]["name"] == "rerac" and record.get("executable"):
            if "dev" in record["features"]:
                return ["Native render candidate accidentally enables dev"]
            if ("vertex-data-textures" in record["features"]) != vertex_data_textures:
                return ["Native render artifact has the wrong vertex-data feature selection"]
            executable = Path(record["executable"])
    if executable is None:
        return ["Native renderer build produced no executable"]
    stage = run / "candidate"
    stage.mkdir()
    binary = stage / "rerac"
    shutil.copy2(executable, binary)
    shutil.copytree(REPO / "crates/rc-engine/assets", stage / "assets")
    write_json(stage / "build-info.json", {"schema": 1, "kind": "native-integer-vertex-data-candidate" if vertex_data_textures else "native-storage-candidate", "files": {str(path.relative_to(stage)): sha256(path) for path in stage.rglob("*") if path.is_file()}, "source_sha256": sha256(run / "source.json"), "profile_sha256": sha256(run / "profile.json")})
    return []


def check_quality(log, options):
    """Reject a frozen older binary silently falling back from a requested knob."""
    height = options['height']
    width = round(height * 4 / 3)
    aa = 'Off' if options['aa'] == 'off' else 'Original'
    shadows = 'on' if options['shadows'] else 'off'
    markers = [f'display: initial window 640x480, game frame {width}x{height}',
               f'graphics: GraphicsSettings {{ aa: {aa},', f'shadows: {shadows} (']
    return ['Missing actual native quality evidence: ' + marker for marker in markers if marker not in log]


def native(run, root, level, vertex_data_textures=True, no_sway=False, keep_storage=False, omit=None, candidate=None, legacy_alpha=False, stable_mask=True, trace_mask=False, sync_pipelines=False, profile_allocations=False, default_slab_nodes=False, software=False, software_runtime=None, hud_demo=False, capture_frame=180, gfx_detail=None, transfer_resets=None, pose_executor=None, palette_updates=None, world_lods=None, window_updates=None, baked_terrain_lod=None, performance=None, cpu_diagnostics=False, whole_system_timings=False, quality=None, hud_text_demo=False, disable_moby_metal=False, disable_water=False):
    if hud_text_demo and (not hud_demo or performance is not None):
        raise ValueError('Text readability QA needs a deterministic HUD demo')
    if performance is not None or quality is not None:
        import sys
        sys.path.insert(0, str(REPO / 'crates/rc-engine/handheld'))
        from client import validate_performance
    if quality is not None:
        if performance is not None:
            raise ValueError('Use one quality configuration per native run')
        validate_performance({'seconds': 15, **quality})
    if performance is not None:
        validate_performance(performance)
        if hud_demo or capture_frame != 180 or profile_allocations:
            raise ValueError('Normal-clock performance cannot use a deterministic capture or allocation profiler')
    elif whole_system_timings:
        raise ValueError('Whole-system timing requires native performance mode')
    if profile_allocations and not all(shutil.which(name) for name in ['heaptrack', 'heaptrack_print']):
        raise ValueError('Allocation profiling needs container-local heaptrack and heaptrack_print')
    prefix = None
    if software_runtime:
        if not software:
            raise ValueError('A native software runtime requires explicit software rendering')
        from native_software import validate_runtime
        prefix, prefix_info = validate_runtime(software_runtime, json.loads((run / 'profile.json').read_text()))
        write_json(run / 'native-software-runtime.json', {'stage': str(prefix), 'manifest_sha256': sha256(prefix / 'runtime.json'), 'manifest': prefix_info, 'scope': 'Native x86-64 game client only; compositor keeps its normal native libraries; no target ABI claim'})
    freeze_source(run)
    if candidate:
        stage, info, _, _ = native_stage(candidate)
        expected = "native-integer-vertex-data-candidate" if vertex_data_textures else "native-storage-candidate"
        if info["kind"] != expected or info["profile_sha256"] != sha256(run / "profile.json"):
            raise ValueError("Native replay candidate differs from requested renderer/profile")
        write_json(run / "candidate-origin.json", {"stage": str(stage), "manifest_sha256": sha256(stage / "build-info.json"), "scope": "Reuse this exact immutable binary/assets; current source.json records orchestration, original build source is retained with the candidate"})
    else:
        errors = build_native(run, vertex_data_textures)
        if errors:
            return errors
        stage = run / "candidate"
    binary = stage / "rerac"
    env = dict(os.environ)
    # Each capture owns its workload. Do not inherit unrelated play/debug
    # switches or adapter overrides from an older container's environment.
    for key in list(env):
        if key.startswith(("RC_", "WGPU_", "MESA_", "LIBGL_", "GALLIUM_")):
            env.pop(key)
    env.update(
        WGPU_BACKEND="gl", MESA_GL_VERSION_OVERRIDE="3.2", RC_LEVEL=str(level),
        RC_FRONTEND="0", RC_SCENE="0", RC_AUDIO="0", RC_EXTRACTED=str(root), RC_DATA_DIR=str(root),
        RC_SETTINGS_FILE="0", RC_SAVE_DIR="0", RC_CACHE="0", RC_ASPECT="4:3", RC_RESOLUTION="window", RC_FULLSCREEN="1",
        RC_WINDOW_SIZE="640x480", RC_PIPELINE_SYNC="1" if sync_pipelines else "0",
        RC_CAPTURE_WINDOW="1", RC_SCREENSHOT_FRAME=str(capture_frame), RC_SCREENSHOT=str(run / "frame.png"),
        RC_RENDER_DIAG="1", RC_HUD_DEMO="1" if hud_demo else "0", XDG_RUNTIME_DIR=str(run / "runtime"),
        # Arrival cinematics hide the HUD and can consume its demo trigger
        # ticks. A HUD-only QA run uses the existing static-world play switch.
        RC_PLAY="0" if hud_demo else "1",
        RC_MOBY_METAL='0' if disable_moby_metal else '1',
        RC_DIRECT_PRESENT='1' if os.environ.get('RERAC_NATIVE_DIRECT_PRESENT') == '1' else '0',
        RC_WATER='0' if disable_water else '1',
        RC_SWAY="0" if no_sway else "1",
        RC_VERTEX_DATA_KEEP_STORAGE="1" if keep_storage else "0",
        RC_MESH_SLAB_DEFAULT_NODES="1" if default_slab_nodes else "0",
        RC_NO_SHRUBS="1" if omit == "shrubs" else "0", RC_NO_TIES="1" if omit == "ties" else "0",
        RC_GS_ALPHA="0" if legacy_alpha else "1", RC_NO_BILLBOARDS="1" if omit == "billboards" else "0",
        RC_STABLE_MASK="1" if stable_mask else "0", RC_MASK_TRACE="1" if trace_mask else "0",
        RERAC_VALIDATION_LOG=str(run / "weston.log"), RERAC_VALIDATION_WIDTH="640", RERAC_VALIDATION_HEIGHT="480",
        MESA_SHADER_CACHE_DIR=str(run / "shader-cache"), NO_COLOR="1",
    )
    if hud_text_demo:
        env.update(RC_HUD_TEXT='Ratchet & Clank 0123456789', RC_HUD_TEXT_WINDOW='1')
    if gfx_detail is not None:
        if gfx_detail not in {'original', 'far', 'farther', 'maximum', 'reduced', 'minimal'}:
            raise ValueError('Unknown native graphics-detail override')
        env['RC_GFX_DETAIL'] = gfx_detail
    if window_updates is not None:
        if window_updates not in {'default', 'continuous'}:
            raise ValueError('Unknown window update override')
        env['RC_HANDHELD_CONTINUOUS'] = '1' if window_updates == 'continuous' else '0'
    if world_lods is not None:
        if world_lods not in {'fresh', 'cached'}:
            raise ValueError('Unknown world LOD override')
        env['RC_CACHE_WORLD_LODS'] = '1' if world_lods == 'cached' else '0'
    if baked_terrain_lod is not None:
        if baked_terrain_lod not in (0, 1):
            raise ValueError('Unknown baked terrain LOD override')
        env['RC_TFRAG_FIXED_LOD1'] = str(baked_terrain_lod)
    if palette_updates is not None:
        if palette_updates not in {'full', 'sparse'}:
            raise ValueError('Unknown palette update override')
        env['RC_SPARSE_PALETTE_UPLOADS'] = '1' if palette_updates == 'sparse' else '0'
    if pose_executor is not None:
        if pose_executor not in {'serial', 'parallel'}:
            raise ValueError('Unknown pose executor override')
        env['RC_PARALLEL_POSES'] = '1' if pose_executor == 'parallel' else '0'
    if transfer_resets is not None:
        if transfer_resets not in {'reset', 'skip'}:
            raise ValueError('Unknown native transfer-reset override')
        env['WGPU_GLES_SKIP_TRANSFER_RESETS'] = '1' if transfer_resets == 'skip' else '0'
    options = performance if performance is not None else quality
    if options is not None:
        env.update(RC_RESOLUTION='window' if options['height'] == 480 else str(options['height']),
                   RC_GFX_ANTI_ALIASING=options['aa'], RC_SHADOWS='1' if options['shadows'] else '0',
                   RC_THREADS=str(options['threads']))
    if performance is not None:
        env.pop('RC_SCREENSHOT_FRAME')
        env.update(RC_PERF_SECONDS=str(performance['seconds']), RC_PERF_REPORT=str(run / 'performance.json'),
                   RC_NOVSYNC='1', RC_FRAME_CAP='0', RC_PIPELINE_SYNC='1',
                   RC_RENDER_DIAG='0', WGPU_GLES_TIMINGS='1',
                   RC_CPU_DIAGNOSTICS='1' if cpu_diagnostics else '0', RC_WHOLE_SYSTEM_TIMINGS='1' if whole_system_timings else '0')
    if software:
        env.update(LIBGL_ALWAYS_SOFTWARE='1', GALLIUM_DRIVER='llvmpipe')
    client = [str(binary), '--data-dir', str(root)]
    if profile_allocations:
        tools = [Path(shutil.which(name)) for name in ['heaptrack', 'heaptrack_print']]
        libraries = [Path('/usr/lib64/heaptrack/libheaptrack_preload.so'), Path('/usr/lib64/heaptrack/libexec/heaptrack_interpret'), Path('/usr/lib64/heaptrack/libexec/heaptrack_env')]
        if not all(path.is_file() for path in [*tools, *libraries]):
            raise ValueError('Missing profiler runtime')
        client = [str(tools[0]), '--record-only', '-o', str(run / 'allocations'), *client]
        env['DEBUGINFOD_URLS'] = ''
    if prefix:
        # heaptrack must launch the game directly: profiling env loses the
        # preload across its exec and yields an empty allocation trace.
        client = ['env', 'LD_LIBRARY_PATH=' + str(prefix / 'lib'), 'LIBGL_DRIVERS_PATH=' + str(prefix / 'lib'), '__EGL_VENDOR_LIBRARY_FILENAMES=' + str(prefix / 'egl-mesa.json'), *client]
    if profile_allocations:
        write_json(run / 'profiler.json', {'argv': client, 'version': subprocess.check_output([str(tools[0]), '--version'], text=True, timeout=10), 'package': subprocess.check_output(['rpm', '-q', 'heaptrack'], text=True, timeout=10), 'files': {str(path): sha256(path) for path in [*tools, *libraries]}, 'scope': 'Owned native game only; malloc-family allocation stacks, not total RSS, opaque GPU allocations, target memory or performance; no runtime attachment or debug downloads'})
    argv = ["bash", str(REPO / ".devcontainer/with-validation-display.sh"), *client]
    deadline = 300 + performance['seconds'] if performance is not None else 1200 if software else 900 if profile_allocations else 300
    write_json(run / "render-command.json", {"argv": argv, "vertex_data_textures": vertex_data_textures, "allocation_profile": profile_allocations, "software": software, "native_performance": performance, "capture_quality": quality, "cpu_diagnostics": cpu_diagnostics, "whole_system_timings": whole_system_timings, "deadline_seconds": deadline, "diagnostic_no_sway": no_sway, "diagnostic_keep_storage": keep_storage, "diagnostic_omit": omit, "diagnostic_legacy_alpha": legacy_alpha, "environment": {name: value for name, value in env.items() if name.startswith(("RC_", "WGPU_", "MESA_", "LIBGL_", "GALLIUM_", "RERAC_VALIDATION_")) or name == "XDG_RUNTIME_DIR"}, "scope": "Native local screening and primary-window capture; native CPU/GPU timings do not establish ARM/Mali performance"})
    status = run_logged(argv, run / "render.log", timeout=deadline, env=env)
    log = (run / "render.log").read_text(errors="replace")
    errors = []
    if status:
        errors.append(f"Native vertex-data renderer exited {status}")
    if options is not None:
        errors += check_quality(log, options)
    bad = [line for line in log.splitlines() if re.search(r"\bERROR\b|panicked at|shader validation error|device lost|wgpu error|Validation Error", line, re.I)]
    if bad:
        errors.append("Renderer log contains errors; inspect log-audit.json")
    reported = re.search(r"GL renderer:.*?; (\d+) storage buffers per shader stage", log)
    adequate = reported is not None and (int(reported[1]) == 0 if vertex_data_textures and not keep_storage else int(reported[1]) >= 8)
    if "OpenGL ES 3.2" not in log or not adequate:
        errors.append("Missing actual ES 3.2/expected-storage renderer evidence")
    if software and not re.search(r'GL adapter: llvmpipe \(', log):
        errors.append('Software control did not report an actual llvmpipe game adapter')
    if prefix:
        from native_software import check_driver
        errors.extend(check_driver(prefix_info, log))
    write_json(run / "log-audit.json", {"exit_code": status, "error_lines": bad, "log_sha256": sha256(run / "render.log")})
    image = run / "frame.png"
    if performance is None:
        if f"screenshot of frame {capture_frame} saved to " not in log:
            errors.append("Missing requested deterministic capture-frame marker")
    else:
        if whole_system_timings:
            coverage = re.search(r'performance whole-system timings: (\d+) initial Render systems wrapped before compatibility cleanup', log)
            if coverage is None or int(coverage[1]) <= 100 or 'whole.Render.' not in log or 'prepare_assets<rerac::vertex_data::GpuVertexData>' not in log:
                errors.append('Native whole-system trace did not cover the expected Render systems')
        import game_device
        errors += game_device.check_performance(run, run, performance, exploratory=True, physical=False, log_name='render.log')
        for marker in ['performance complete:', 'normal game time', 'performance screenshot saved to ']:
            if marker not in log:
                errors.append('Missing native performance marker: ' + marker)
    if gfx_detail is not None and not any(line.startswith('graphics: GraphicsSettings {')
            and f'detail: {gfx_detail.title()} }}' in line for line in log.splitlines()):
        errors.append('Missing actual requested graphics-detail setting in the renderer log')
    transfer_marker = 'GLES transfer-only command buffer: skipped graphics reset; draw and mixed buffers still reset'
    if transfer_resets == 'skip' and transfer_marker not in log:
        errors.append('Requested transfer-reset optimization was not exercised')
    if transfer_resets == 'reset' and transfer_marker in log:
        errors.append('Disabled transfer-reset optimization was unexpectedly exercised')
    policy_marker = 'handheld window updates: continuous regardless of compositor focus'
    if window_updates == 'continuous' and policy_marker not in log:
        errors.append('Requested continuous window policy was not installed')
    if window_updates == 'default' and policy_marker in log:
        errors.append('Default window update control unexpectedly used continuous policy')
    for kind in ['tie', 'terrain']:
        marker = f'world LOD cache: {kind} decisions reused with identical inputs'
        if world_lods == 'cached' and marker not in log:
            errors.append('Requested world LOD cache was not exercised: '+kind)
        if world_lods == 'fresh' and marker in log:
            errors.append('Fresh world LOD control unexpectedly reused decisions: '+kind)
    sparse_marker = 'sparse palette texture updates: exact changed row spans; full uploads retained for initialization and resize'
    if palette_updates == 'sparse' and sparse_marker not in log:
        errors.append('Requested sparse palette updates were not exercised; use a later capture')
    if palette_updates == 'full' and sparse_marker in log:
        errors.append('Full palette control unexpectedly used partial texture uploads')
    pose_marker = 'parallel pose evaluation: scoped CPU batches joined before ordered palette writes'
    if pose_executor == 'parallel' and pose_marker not in log:
        errors.append('Requested parallel pose evaluation was not exercised; use a later capture')
    if pose_executor == 'serial' and pose_marker in log:
        errors.append('Serial pose control unexpectedly used scoped workers')
    if not image.is_file():
        errors.append("No completed game capture")
    else:
        from PIL import Image
        with Image.open(image) as picture:
            picture.load()
            colors = picture.convert("RGB").getcolors(640 * 480 + 1)
            dimensions = picture.size
        write_json(run / "image.json", {"sha256": sha256(image), "size": list(dimensions), "unique_colors": len(colors) if colors else None, "visual_review": "Required separately; dimensions/color counts are not scene correctness"})
        if dimensions != (640, 480) or not colors or len(colors) < 128:
            errors.append("Game capture has unexpected dimensions or is nearly blank")
    if profile_allocations:
        traces = [path for path in run.glob('allocations*') if path.is_file() and path.suffix in ('.gz', '.zst') and path.stat().st_size]
        if len(traces) != 1:
            errors.append('Missing or ambiguous allocation trace')
        else:
            analysis = ['heaptrack_print', '--file', str(traces[0]), '--merge-backtraces', '0', '--print-peaks', '1', '--peak-limit', '20', '--print-allocators', '0', '--print-temporary', '0', '--flamegraph-cost-type', 'peak', '--print-flamegraph', str(run / 'peak-stacks.txt')]
            analysis_status = run_logged(analysis, run / 'allocation-peaks.txt', timeout=300, env={**env, 'DEBUGINFOD_URLS': ''})
            stack_file = run / 'peak-stacks.txt'
            peak_bytes = 0
            stack_count = 0
            negative_cost = False
            if stack_file.is_file():
                # Full-game stacks can exceed a gigabyte; retain only totals.
                with stack_file.open() as stacks:
                    for line in stacks:
                        if line.strip():
                            cost = int(line.rsplit(' ', 1)[1])
                            peak_bytes += cost
                            stack_count += 1
                            negative_cost |= cost < 0
            write_json(run / 'allocation-analysis.json', {'argv': analysis, 'exit_code': analysis_status, 'trace_sha256': sha256(traces[0]), 'report_sha256': sha256(run / 'allocation-peaks.txt'), 'peak_requested_bytes': peak_bytes, 'scope': 'Unmerged stack peaks; peak-stacks.txt attributes bytes at global peak; independent per-stack peaks must not be summed as a concurrent total; requested malloc-family bytes are not RSS or GPU memory'})
            if analysis_status or not stack_count or negative_cost or peak_bytes == 0:
                errors.append('Allocation trace analysis failed')
    return errors


def fixture_provenance(path):
    fixture = json.loads(Path(path).read_text())
    return fixture.get('table_sha256'), fixture.get('files'), fixture.get('levels')


def compare(run, reference, candidate):
    """Strict pixels after provenance/settings gates; never regenerate a reference."""
    from PIL import Image, ImageChops
    sources, settings, fixtures, images, kinds = [], [], [], [], []
    for folder in [reference, candidate]:
        folder = folder.resolve()
        if not folder.is_relative_to(REPO / "work/handheld"):
            raise ValueError("Render comparison requires frozen handheld evidence runs")
        if json.loads((folder / "result.json").read_text()).get("passed") is not True:
            raise ValueError("Cannot compare a failed/incomplete render run")
        review = folder / 'visual-review.json'
        if review.is_symlink() or (review.exists() and json.loads(review.read_text()).get('accepted') is not True):
            raise ValueError('Cannot compare a visually rejected render run')
        stage, info, source_path, _ = capture_stage(folder)
        kinds.append(info["kind"])
        source = json.loads(source_path.read_text())["source_sha256"]
        sources.append({name: value for name, value in source.items() if name.startswith(("crates/", "vendor/")) or name in ("Cargo.toml", "Cargo.lock")})
        command = json.loads((folder / "render-command.json").read_text())
        settings.append({key: value for key, value in command["environment"].items() if key not in ("RC_SCREENSHOT", "XDG_RUNTIME_DIR", "RERAC_VALIDATION_LOG", "MESA_SHADER_CACHE_DIR")})
        # Receipt format can change without changing the referenced dataset;
        # compare its recorded provenance, not an inventory of the data again.
        fixtures.append(fixture_provenance(folder / "fixtures.json"))
        audit = json.loads((folder / "log-audit.json").read_text())
        if audit["error_lines"] or audit["exit_code"] or audit["log_sha256"] != sha256(folder / "render.log"):
            raise ValueError("Render log audit changed or failed")
        info = json.loads((folder / "image.json").read_text())
        if sha256(folder / "frame.png") != info["sha256"]:
            raise ValueError("Render capture changed")
        with Image.open(folder / "frame.png") as picture:
            picture.load()
            images.append(picture.convert("RGBA"))
    if sources[0] != sources[1] or settings[0] != settings[1] or fixtures[0] != fixtures[1]:
        raise ValueError("Render comparison inputs differ beyond explicit feature selection")
    if images[0].size != images[1].size:
        raise ValueError("Render comparison dimensions differ")
    difference = ImageChops.difference(images[0], images[1])
    pixels = list(difference.getdata())
    changed = sum(any(pixel) for pixel in pixels)
    maximum = max(max(pixel) for pixel in pixels)
    write_json(run / "comparison.json", {"schema": 1, "reference": str(reference.resolve()), "candidate": str(candidate.resolve()), "renderer_kinds": kinds, "dimensions": list(images[0].size), "changed_pixels": changed, "maximum_channel_difference": maximum, "exact": changed == 0, "scope": "Same product sources, fixtures, settings and frame; strict decoded RGBA equality; no hardware/performance claim"})
    if changed:
        difference.convert("RGB").save(run / "difference.png")
        difference.convert("RGB").point(lambda value: min(255, value * 16)).save(run / "difference-amplified.png")
    return [] if not changed else [f"Native storage/texture captures differ in {changed} pixels (maximum channel difference {maximum}); inspect comparison and difference image"]
