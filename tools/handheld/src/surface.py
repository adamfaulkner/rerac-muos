"""Pinned windowed winit/wgpu probe; distinct from the engine and offscreen test."""

import json
import os
from pathlib import Path
import re
import shutil
import sys
import tomllib

from common import REPO, run_logged, sha256, write_json
from build import TARGET, copy_licenses, freeze_source, validate_candidate
from cpu import validate_lab
from elf import audit
from runner import a53_command, target_environment


KIND = "handheld-surface-probe-candidate"
BINARY = "surface-probe.aarch64"
MARKER = "surface probe passed: three exact upload/readback stages, 48 FIFO presents and two physical window resizes; clean teardown"


def check_report(report, *, window_system=None):
    """Require each stage; a present-call count alone is not success."""
    if report.get("schema") != 1 or report.get("kind") != "rerac-winit-wgpu-surface-probe" or report.get("passed") is not True:
        return ["Missing complete surface probe report"]
    errors = []
    if report.get("window_system") not in ("X11", "Wayland") or (window_system and report.get("window_system") != window_system):
        errors.append("Surface probe used an unexpected window system")
    if report.get("backend") != "Gl" or not report.get("driver_info", "").startswith("OpenGL ES 3.2"):
        errors.append("Surface probe did not use actual GLES 3.2")
    if report.get("present_mode") != "Fifo" or "Fifo" not in report.get("supported_present_modes", []):
        errors.append("Surface probe did not exercise supported FIFO")
    if report.get("requested_storage_buffers") != 0:
        errors.append("Surface probe must request zero storage buffers")
    if report.get("format") not in ("Bgra8UnormSrgb", "Rgba8UnormSrgb") or report.get("format") not in report.get("supported_formats", []):
        errors.append("Surface probe lacks a supported sRGB surface")
    expected = [{"size": size, "presents": 16, "exact_readback_pixels": 4096} for size in [[640, 480], [320, 240], [640, 480]]]
    if report.get("stages") != expected:
        errors.append("Surface resize/present/readback stages are incomplete")
    return errors


def compile_probe(run, *, cross):
    argv = [os.environ.get("CARGO", "cargo"), "build", "--release", "--locked", "-p", "rerac-surface-probe", "--message-format=json"]
    if cross:
        argv += ["--target", TARGET, "--config", "profile.release.debug=1"]
    write_json(run / "compile-command.json", {"argv": argv, "scope": "Standalone dev-only winit/wgpu probe; exact game versions and workspace HAL/Naga patches; no game assets or data"})
    if run_logged(argv, run / "compile.log", timeout=1800):
        return None, ["Surface probe compilation failed"]
    executable = None
    for line in (run / "compile.log").read_text(errors="replace").splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if record.get("reason") == "compiler-artifact" and record["target"]["name"] == "rerac-surface-probe" and record.get("executable"):
            executable = Path(record["executable"])
    return executable, [] if executable else ["Surface probe build produced no executable"]


def readbacks(run):
    """Independently inspect preserved GPU bytes and make reviewable images."""
    from PIL import Image
    colors = [bytes([255, 0, 0, 255]), bytes([0, 255, 0, 255]), bytes([0, 0, 255, 255]), bytes([255] * 4)]
    artifacts, errors = [], []
    for stage in range(3):
        path = run / f"surface-readback-{stage}.rgba"
        if not path.is_file() or path.is_symlink():
            errors.append(f"Missing surface readback bytes for stage {stage}")
            continue
        expected = b"".join(colors[((y // 32) * 2 + x // 32 + stage) % 4] for y in range(64) for x in range(64))
        actual = path.read_bytes()
        exact = actual == expected
        if not exact:
            errors.append(f"Surface readback stage {stage} differs from independent expected RGBA pixels")
        png = path.with_suffix(".png")
        if len(actual) == 64 * 64 * 4:
            with png.open("xb") as output:
                Image.frombytes("RGBA", (64, 64), actual).save(output, format="PNG")
        artifacts.append({"stage": stage, "bytes_sha256": sha256(path), "exact": exact, "image_sha256": sha256(png) if png.is_file() else None})
    write_json(run / "readback-artifacts.json", {"artifacts": artifacts, "errors": errors, "scope": "Actual offscreen GPU readback, not surface pixels or physical scanout"})
    return errors


def native(run, *, software=False, x11=False):
    freeze_source(run)
    executable, errors = compile_probe(run, cross=False)
    if errors:
        return errors
    stage = run / "candidate"
    stage.mkdir()
    binary = stage / "surface-probe"
    shutil.copy2(executable, binary)
    write_json(stage / "build-info.json", {"schema": 1, "kind": "native-surface-probe-candidate", "source_sha256": sha256(run / "source.json"), "profile_sha256": sha256(run / "profile.json"), "files": {"surface-probe": {"sha256": sha256(binary), "size": binary.stat().st_size}}})
    env = {key: value for key, value in os.environ.items() if not key.startswith(("RC_", "WGPU_", "MESA_", "CRUSTY_", "WESTON_", "XWAYLAND_"))}
    for key in ["LIBGL_ALWAYS_SOFTWARE", "GALLIUM_DRIVER", "LD_PRELOAD", "LD_LIBRARY_PATH", "DISPLAY", "EGL_PLATFORM"]:
        env.pop(key, None)
    env.update(RC_SETTINGS_FILE="0", RC_SAVE_DIR="0", RC_CACHE="0", WGPU_BACKEND="gl", MESA_GL_VERSION_OVERRIDE="3.2",
               XDG_RUNTIME_DIR=str(run / "runtime"), MESA_SHADER_CACHE_DIR=str(run / "shader-cache"),
               RERAC_VALIDATION_LOG=str(run / "weston.log"), RERAC_VALIDATION_WIDTH="1280", RERAC_VALIDATION_HEIGHT="960")
    if software:
        env.update(LIBGL_ALWAYS_SOFTWARE="1", GALLIUM_DRIVER="llvmpipe")
        if x11:
            env['RERAC_VALIDATION_RENDERER'] = 'pixman'
    argv = ["bash", str(REPO / ".devcontainer/with-validation-display.sh"), str(binary), "--report", str(run / "surface-report.json")]
    if x11:
        argv = argv[:2] + [sys.executable, '-B', str(REPO / 'tools/handheld/src/egl_native_worker.py'), str(run), '--surface']
        if software:
            argv.append('--software')
    write_json(run / "render-command.json", {"argv": argv, "software": software, "x11": x11, "environment": {key: value for key, value in env.items() if key.startswith(("RC_", "WGPU_", "MESA_", "RERAC_VALIDATION_")) or key in ("XDG_RUNTIME_DIR", "LIBGL_ALWAYS_SOFTWARE", "GALLIUM_DRIVER")}, "scope": "Private native window/surface probe only; not ARM/Mali or physical scanout acceptance"})
    if x11:
        from egl import Linux, audit_logs, reap_children
        Linux().prctl(36, 1)
        try:
            status = run_logged(argv, run / "render.log", timeout=60, env=env)
        finally:
            errors = reap_children(run)
        server = json.loads((run / 'x11-exit.json').read_text()) if (run / 'x11-exit.json').is_file() else {}
        if server.get('exit_code') != 0 or server.get('forced') is not False or server.get('client_exit_code') != 0:
            errors.append('Missing clean owned Xwayland/client shutdown')
        log = (run / 'client.log').read_text(errors='replace') if (run / 'client.log').is_file() else ''
        bad = audit_logs(run)['error_lines']
    else:
        status = run_logged(argv, run / "render.log", timeout=60, env=env)
        log = (run / "render.log").read_text(errors="replace")
        bad = [line for line in log.splitlines() if re.search(r"\bERROR\b|panicked at|Validation Error|device lost", line, re.I)]
    write_json(run / "log-audit.json", {"exit_code": status, "error_lines": bad, "log_sha256": sha256(run / "render.log")})
    if status or bad or MARKER not in log or errors:
        return errors + ["Native surface probe failed; inspect render.log and log-audit.json"]
    path = run / "surface-report.json"
    if not path.is_file():
        return ["Surface probe produced no report"]
    report = json.loads(path.read_text())
    errors = check_report(report, window_system='X11' if x11 else 'Wayland') + readbacks(run)
    if software and "llvmpipe" not in report.get("adapter", "").lower():
        errors.append("Software surface lane did not use the llvmpipe adapter")
    return errors


def build(run, profile):
    validate_lab(profile)
    if not re.fullmatch(r"(?:sha256:)?[0-9a-f]{64}", os.environ.get("RERAC_HANDHELD_IMAGE_ID", "")):
        return ["Surface build needs the inspected RERAC_HANDHELD_IMAGE_ID"]
    freeze_source(run)
    executable, errors = compile_probe(run, cross=True)
    if errors:
        return errors
    stage = run / "candidate"
    stage.mkdir()
    binary = stage / BINARY
    shutil.copy2(executable, binary)
    (run / "symbols").mkdir()
    symbols = run / "symbols/surface-probe.aarch64.debug"
    if run_logged(["aarch64-linux-gnu-objcopy", "--only-keep-debug", str(binary), str(symbols)], run / "symbols.log", timeout=60):
        return ["Cannot retain surface probe symbols"]
    if run_logged(["aarch64-linux-gnu-strip", "--strip-debug", str(binary)], run / "strip.log", timeout=60):
        return ["Cannot split surface probe symbols"]
    copy_licenses(stage)
    files = {str(path.relative_to(stage)): {"sha256": sha256(path), "size": path.stat().st_size} for path in stage.rglob("*") if path.is_file()}
    version = tomllib.loads((REPO / "Cargo.toml").read_text())["workspace"]["package"]["version"]
    write_json(stage / "build-info.json", {"schema": 1, "kind": KIND, "target": TARGET, "cpu": "cortex-a53", "version": version, "features": [], "capabilities": ["x11-selection-v1", "global-egl-loader-v1"], "profile_id": profile["id"], "profile_sha256": sha256(run / "profile.json"), "source_sha256": sha256(run / "source.json"), "files": files, "symbols": {"sha256": sha256(symbols), "path": str(symbols)}, "scope": "Dev-only surface probe, not a game or production package; hardware bridge execution remains a separate gate"})
    runtime = json.loads((REPO / profile["pins"]["runtime_rootfs"]["path"]).read_text())
    return audit(binary, runtime, run / "elf-closure")


def abi(run, profile, stage):
    validate_lab(profile)
    info = validate_candidate(stage, profile, kinds=(KIND,))
    binary = Path(stage).resolve() / BINARY
    runtime = json.loads((REPO / profile["pins"]["runtime_rootfs"]["path"]).read_text())
    errors = audit(binary, runtime, run / "elf-closure")
    if errors:
        return errors
    cases = [("version", ["--version-json"], 0), ("usage", [], 1)]
    results = []
    for name, arguments, expected in cases:
        scratch = run / ("scratch-" + name)
        scratch.mkdir()
        log = run / (name + ".log")
        argv = a53_command(binary, scratch, arguments)
        status = run_logged(argv, log, timeout=60, env=target_environment())
        output = log.read_text(errors="replace")
        passed = status == expected
        if name == "version":
            passed = passed and json.loads(output) == {"kind": "rerac-winit-wgpu-surface-probe", "version": info["version"]}
        else:
            passed = passed and "Usage: rerac-surface-probe" in output
        results.append({"name": name, "argv": argv, "exit_code": status, "passed": passed, "log_sha256": sha256(log)})
        if not passed:
            errors.append(f"Surface probe ABI case failed: {name}")
    write_json(run / "abi-results.json", {"candidate_manifest_sha256": sha256(Path(stage) / "build-info.json"), "results": results, "scope": "A53 target-loader/version/usage only; no window or graphics initialization"})
    return errors
