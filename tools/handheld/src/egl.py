"""Native EGL/GLES window probe and immutable ARM build/startup contracts."""

import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import time
import tomllib

from common import REPO, run_logged, sha256, write_json
from build import TARGET, copy_licenses, freeze_source, validate_candidate
from bridge import protocol_headers
from cpu import validate_lab
from elf import audit
from runner import a53_command, target_environment
sys.path.insert(0, str(REPO / 'crates/rc-engine/handheld'))
from namespaces import Linux


KIND = 'handheld-egl-probe-candidate'
BINARY = 'egl-probe.aarch64'
REPORT_KIND = 'rerac-native-egl-window-probe'
MARKER = 'native EGL probe passed: 16 swaps, exact window back-buffer readback and clean teardown'
FAULT_MARKER = 'native EGL negative control passed: invalid shader rejected and clean teardown'


def check_report(report):
    expected = {'schema': 1, 'kind': REPORT_KIND, 'passed': True, 'width': 640, 'height': 480, 'swaps': 16, 'swap_interval': 1, 'readback_pixels': 307200, 'triangle_pixels': 86400, 'readback_phase': 15, 'clean_teardown': True, 'physical_scanout_verified': False, 'readback_scope': 'window back buffer before final successful swap; bottom-left RGBA8'}
    errors = []
    if any(report.get(key) != value for key, value in expected.items()):
        errors.append('Incomplete EGL window/draw/swap/readback/teardown contract')
    if report.get('render_buffer') != 'back-buffer':
        errors.append('EGL swaps require an actual back-buffered window')
    if report.get('thread_handoffs') != 2 or report.get('worker_swaps') != 1 or report.get('shared_texture_pixels_verified') is not True:
        errors.append('Missing cross-thread EGL binding and exact shared texture evidence')
    if not report.get('version', '').startswith('OpenGL ES 3.2') or not report.get('renderer') or not report.get('gl_vendor'):
        errors.append('Missing actual GLES 3.2 driver identity')
    if report.get('min_swap_interval', 2) > 1 or report.get('max_swap_interval', 0) < 1:
        errors.append('Requested swap interval one is not advertised')
    return errors


def readback(root):
    from PIL import Image
    path = root / 'egl-readback.rgba'
    if not path.is_file() or path.is_symlink() or path.stat().st_size != 640 * 480 * 4:
        return ['Missing complete EGL drawable readback']
    actual = path.read_bytes()
    expected = bytearray()
    # Row intersections, independently of the C probe's three edge equations.
    for y in range(480):
        height = (y + 0.5 - 60) / 360
        left, right = 80 + 240 * height, 560 - 240 * height
        for x in range(640):
            inside = 0 < height < 1 and left < x + 0.5 < right
            expected += bytes((0, 255, 0, 255) if inside else (0, 0, 255, 255))
    exact = actual == expected
    png = root / 'egl-readback.png'
    with png.open('xb') as output:
        Image.frombytes('RGBA', (640, 480), actual).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(output, format='PNG')
    write_json(root / 'readback-artifacts.json', {'exact': exact, 'bytes_sha256': sha256(path), 'png_sha256': sha256(png), 'scope': 'Actual EGL drawable back-buffer pixels before final checked swap; not physical scanout'})
    return [] if exact else ['EGL drawable pixels differ from the independent triangle/background oracle']


def compile_probe(run, cross):
    source = run / 'egl_window.c'
    shutil.copy2(REPO / 'tools/handheld/probes/egl_window.c', source)
    version = tomllib.loads((REPO / 'Cargo.toml').read_text())['workspace']['package']['version']
    stage = run / 'candidate'
    stage.mkdir()
    binary = stage / (BINARY if cross else 'egl-probe')
    flags = ['-std=c11', '-D_DEFAULT_SOURCE', '-O2', '-g', '-pthread', '-Wall', '-Wextra', '-Werror', '-DRERAC_PROBE_VERSION="' + version + '"']
    if cross:
        argv = ['/usr/local/bin/handheld-linker', *flags, *protocol_headers(run), str(source), '-o', str(binary), '-lX11', '-lEGL', '-lGLESv2']
    else:
        libraries = shlex.split(subprocess.check_output(['pkg-config', '--cflags', '--libs', 'x11', 'egl', 'glesv2'], text=True))
        argv = ['cc', *flags, str(source), '-o', str(binary), *libraries]
    write_json(run / 'compile-command.json', {'argv': argv, 'source_sha256': sha256(source), 'scope': 'Standalone Xlib/EGL/GLES probe; no product dependencies, game assets or fixture data'})
    if run_logged(argv, run / 'compile.log', timeout=60):
        raise ValueError('EGL window probe compilation failed')
    return binary, version


def reap_children(root):
    reaped = {}
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        try:
            pid, status = os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            write_json(root / 'native-children.json', {'reaped': reaped, 'remaining': False})
            return []
        if pid:
            reaped[pid] = os.waitstatus_to_exitcode(status)
        else:
            time.sleep(0.02)
    write_json(root / 'native-children.json', {'reaped': reaped, 'remaining': True})
    return ['An owned native validation descendant remained after shutdown']


def audit_logs(root, fault=False):
    bad, expected = [], []
    for name in ['client.log', 'render.log', 'weston.log', 'x11.log']:
        path = root / name
        if not path.is_file():
            continue
        for line in path.read_text(errors='replace').splitlines():
            if not re.search(r'\bERROR\b|\bfailed\b|Segmentation fault|panicked|device lost', line, re.I):
                continue
            item = {'log': name, 'line': line}
            shader_diagnostic = line.startswith('EGL probe shader compilation failed:') or re.match(r'^\d+:\d+(?:\(\d+\))?: (?:error|warning):', line)
            if fault and name == 'client.log' and shader_diagnostic:
                expected.append(item)
            else:
                bad.append(item)
    return {'error_lines': bad, 'expected_shader_lines': expected}


def native(run, *, software=False, fault=False):
    freeze_source(run)
    binary, version = compile_probe(run, False)
    write_json(binary.parent / 'build-info.json', {'schema': 1, 'kind': 'native-egl-probe-candidate', 'version': version, 'source_sha256': sha256(run / 'source.json'), 'profile_sha256': sha256(run / 'profile.json'), 'files': {binary.name: {'sha256': sha256(binary), 'size': binary.stat().st_size}}})
    packages = subprocess.check_output(['rpm', '-q', 'gcc', 'glibc', 'mesa-libEGL', 'libglvnd-egl', 'mesa-dri-drivers', 'libX11', 'weston', 'xorg-x11-server-Xwayland'], text=True)
    files = [Path('/usr/lib64') / name for name in ['libEGL.so.1', 'libEGL_mesa.so.0', 'libGLESv2.so.2', 'libX11.so.6']]
    write_json(run / 'native-libraries.json', {'packages': packages.splitlines(), 'files': {str(path.resolve()): sha256(path) for path in files if path.is_file()}})
    env = {key: value for key, value in os.environ.items() if not key.startswith(('RC_', 'WGPU_', 'MESA_', 'CRUSTY_', 'WESTON_', 'XWAYLAND_'))}
    for name in ['LIBGL_ALWAYS_SOFTWARE', 'GALLIUM_DRIVER', 'LD_PRELOAD', 'LD_LIBRARY_PATH', 'DISPLAY', 'EGL_PLATFORM']:
        env.pop(name, None)
    env.update(RC_SETTINGS_FILE='0', RC_SAVE_DIR='0', RC_CACHE='0', XDG_RUNTIME_DIR=str(run / 'runtime'), MESA_SHADER_CACHE_DIR=str(run / 'shader-cache'), RERAC_VALIDATION_LOG=str(run / 'weston.log'), RERAC_VALIDATION_WIDTH='1280', RERAC_VALIDATION_HEIGHT='960')
    if software:
        env.update(LIBGL_ALWAYS_SOFTWARE='1', GALLIUM_DRIVER='llvmpipe', RERAC_VALIDATION_RENDERER='pixman')
    argv = ['bash', str(REPO / '.devcontainer/with-validation-display.sh'), sys.executable, '-B', str(REPO / 'tools/handheld/src/egl_native_worker.py'), str(run)]
    if fault:
        argv.append('--fault')
    if software:
        argv.append('--software')
    write_json(run / 'render-command.json', {'argv': argv, 'software': software, 'negative_control': fault, 'scope': 'Native private Wayland/Xwayland EGL window; not target bridge, Mali or physical scanout'})
    Linux().prctl(36, 1)  # Reap owned Weston helpers as well as the wrapper.
    try:
        status = run_logged(argv, run / 'render.log', timeout=45, env=env)
    finally:
        errors = reap_children(run)
    server = json.loads((run / 'x11-exit.json').read_text()) if (run / 'x11-exit.json').is_file() else {}
    if server.get('exit_code') != 0 or server.get('forced') is not False:
        errors.append('Missing clean owned Xwayland shutdown')
    text = (run / 'client.log').read_text(errors='replace') if (run / 'client.log').is_file() else ''
    log_audit = audit_logs(run, fault)
    write_json(run / 'log-audit.json', {'exit_code': status, **log_audit})
    if log_audit['error_lines']:
        errors.append('Native EGL/display logs contain unexpected errors')
    if fault:
        passed = not errors and status == 4 and server.get('client_exit_code') == 4 and FAULT_MARKER in text and 'shader compilation failed' in text and not (run / 'egl-report.json').exists() and not (run / 'egl-readback.rgba').exists()
        write_json(run / 'negative-control.json', {'passed': passed, 'exit_code': status, 'scope': 'Expected invalid shader rejection and clean EGL/X11 teardown; no positive graphics acceptance'})
        return errors + ([] if passed else ['EGL invalid-shader negative control did not fail as expected'])
    if status or log_audit['error_lines'] or MARKER not in text:
        return errors + ['Native EGL window probe failed; inspect owned logs']
    path = run / 'egl-report.json'
    report = json.loads(path.read_text()) if path.is_file() else {}
    errors += check_report(report) + readback(run)
    renderer = report.get('renderer', '').lower()
    is_software = any(name in renderer for name in ['llvmpipe', 'softpipe', 'swrast', 'software'])
    if (software and 'llvmpipe' not in renderer) or (not software and is_software):
        errors.append('Actual EGL adapter does not match the requested hardware/software lane')
    return errors


def build(run, profile):
    validate_lab(profile)
    if not re.fullmatch(r'(?:sha256:)?[0-9a-f]{64}', os.environ.get('RERAC_HANDHELD_IMAGE_ID', '')):
        raise ValueError('EGL build needs the inspected cross image ID')
    freeze_source(run)
    binary, version = compile_probe(run, True)
    copy_licenses(binary.parent)
    files = {str(path.relative_to(binary.parent)): {'sha256': sha256(path), 'size': path.stat().st_size} for path in binary.parent.rglob('*') if path.is_file()}
    write_json(binary.parent / 'build-info.json', {'schema': 1, 'kind': KIND, 'target': TARGET, 'cpu': 'cortex-a53', 'version': version, 'profile_id': profile['id'], 'source_sha256': sha256(run / 'source.json'), 'profile_sha256': sha256(run / 'profile.json'), 'features': [], 'files': files, 'scope': 'Standalone native EGL window probe candidate, not a game; device bridge execution is a separate gate'})
    runtime = json.loads((REPO / profile['pins']['runtime_rootfs']['path']).read_text())
    return audit(binary, runtime, run / 'elf-closure')


def abi(run, profile, stage):
    validate_lab(profile)
    info = validate_candidate(stage, profile, kinds=(KIND,))
    binary = Path(stage).resolve() / BINARY
    runtime = json.loads((REPO / profile['pins']['runtime_rootfs']['path']).read_text())
    errors = audit(binary, runtime, run / 'elf-closure')
    results = []
    for name, arguments, expected in [('version', ['--version-json'], 0), ('usage', [], 1)]:
        argv = a53_command(binary, run / ('scratch-' + name), arguments)
        status = run_logged(argv, run / (name + '.log'), timeout=30, env=target_environment())
        text = (run / (name + '.log')).read_text()
        passed = status == expected and (json.loads(text) == {'kind': REPORT_KIND, 'version': info['version']} if name == 'version' else 'Usage: rerac-egl-probe' in text)
        results.append({'name': name, 'argv': argv, 'exit_code': status, 'passed': passed})
        if not passed:
            errors.append('EGL probe ABI case failed: ' + name)
    write_json(run / 'abi-results.json', {'results': results, 'scope': 'A53 target-loader/usage/version only; no window, EGL or GPU initialization'})
    return errors
