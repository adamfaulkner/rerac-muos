"""Run the handheld scene workloads on a private, hardware-backed native GLES display."""

import argparse
import fcntl
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from common import REPO, new_run, require_container, run_logged, sha256, source_state, write_json
from render import check_quality
from runner import readonly_mount
from suite_report import PROFILES, audit, make_script

ANSI_COLOR = re.compile(r'\x1b\[[0-9;]*m')
MESA_CONTEXT_PROBE = re.compile(
    r"^\S+ +ERROR wgpu_hal::gles::egl: EGL 'eglCreateContext' code 0x3009: dri2_create_context$")
RENDER_ERROR = re.compile(r'\bERROR\b|panicked at|shader validation error|device lost|wgpu error|Validation Error', re.I)
SOFTWARE_ADAPTER = re.compile(r'llvmpipe|softpipe|swrast|swiftshader|software rasterizer', re.I)


def renderer_audit(log):
    """Record the real adapter and distinguish a known startup probe from render errors."""
    log = ANSI_COLOR.sub('', log)
    adapter = re.search(r'GL adapter: (.+); vendor \d+; device type (\w+)', log)
    renderer = re.search(r'GL renderer: (.+?); 0 storage buffers per shader stage', log)
    hardware = adapter and adapter[2].lower() != 'cpu' and not SOFTWARE_ADAPTER.search(adapter[1])
    gles32 = renderer and renderer[1].startswith('OpenGL ES 3.2 ')
    bad, probes = [], []
    startup = True
    for line in log.splitlines():
        if 'GL adapter:' in line:
            startup = False
        if RENDER_ERROR.search(line):
            if startup and hardware and gles32 and MESA_CONTEXT_PROBE.fullmatch(line):
                probes.append(line)
            else:
                bad.append(line)
    errors = []
    if not hardware:
        errors.append('The suite requires a hardware GLES adapter')
    if not gles32:
        errors.append('Missing actual OpenGL ES 3.2 integer vertex-data renderer evidence')
    if bad:
        errors.append('Renderer log contains errors. See log-audit.json')
    return {'adapter': adapter[1] if adapter else None, 'renderer': renderer[1] if renderer else None,
            'startup_probes': probes, 'error_lines': bad, 'errors': errors}


def build(run, release):
    argv = [os.environ.get('CARGO', 'cargo'), 'build', '--locked', '-p', 'rc-engine',
            '--bin', 'rerac', '--features', 'vertex-data-textures', '--message-format=json']
    if release:
        argv.append('--release')
    log = run / 'build.log'
    if run_logged(argv, log, timeout=3600):
        raise ValueError('Native suite build failed. See build.log')
    for line in reversed(log.read_text(errors='replace').splitlines()):
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if (record.get('reason') == 'compiler-artifact' and record['target']['name'] == 'rerac'
                and record.get('executable') and 'vertex-data-textures' in record['features']):
            return Path(record['executable'])
    raise ValueError('Native suite build did not report its executable')


def run_suite(run, args, script, first_level, timeout):
    if not readonly_mount('/game-data'):
        raise ValueError('Mount the existing extracted data read-only at /game-data in rerac-dev')
    binary = build(run, args.release)
    profile = 'release' if args.release else 'dev'
    full = args.instrumentation == 'full'
    quality = {'height': args.height, 'aa': 'off', 'shadows': True, 'threads': args.threads}
    # Own the display and clear experimental overrides to keep repeat runs comparable.
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(('RC_', 'RERAC_', 'WGPU_', 'MESA_', 'LIBGL_', 'GALLIUM_', 'EGL_', 'SDL_'))}
    env.update(RC_DATA_DIR='/game-data', RC_EXTRACTED='/game-data', RC_SETTINGS_FILE='0', RC_SAVE_DIR='0',
               RC_CACHE='0', RC_FRONTEND='0', RC_SCENE='0', RC_AUDIO='0', RC_CAPTURE_WINDOW='1',
               RC_WINDOW_SIZE='640x480', RC_ASPECT='4:3', RC_LEVEL=str(first_level),
               RC_RESOLUTION='window' if args.height == 480 else str(args.height),
               RC_GFX_ANTI_ALIASING='off', RC_SHADOWS='1', RC_THREADS=str(args.threads),
               RC_PERF_SECONDS='10', RC_PERF_REPORT=str(run / 'performance.json'),
               RC_PLAY_SCRIPT=script, RC_PIPELINE_SYNC='1', RC_NOVSYNC='1', RC_FRAME_CAP='0',
               RC_WHOLE_SYSTEM_TIMINGS=str(int(full)), RC_CPU_DIAGNOSTICS=str(int(full)),
               WGPU_GLES_COMMAND_TIMINGS=str(int(full)),
               WGPU_BACKEND='gl', MESA_GL_VERSION_OVERRIDE='3.2', RERAC_TEST_HANDHELD_LIFECYCLE='1',
               RERAC_VALIDATION_LOG=str(run / 'weston.log'),
               RUST_LOG='info,wgpu=warn,wgpu_hal::gles::egl=info,naga=warn')
    if args.instrumentation != 'production':
        env['WGPU_GLES_TIMINGS'] = '1'
    argv = ['bash', str(REPO / '.devcontainer/with-validation-display.sh'), str(binary)]
    write_json(run / 'request.json', {'argv': argv, 'program': script, 'binary_sha256': sha256(binary),
                                     'cargo_profile': profile, 'options': quality, 'timeout_seconds': timeout})
    client_log = run / 'client.log'
    with tempfile.TemporaryDirectory(prefix='rerac-suite-') as runtime:
        env['XDG_RUNTIME_DIR'] = runtime
        status = run_logged(argv, client_log, timeout=timeout, env=env)
    log = client_log.read_text(errors='replace')
    log_audit = renderer_audit(log)
    errors = log_audit['errors']
    errors.extend(check_quality(log, quality))
    if status:
        errors.append(f'Native suite exited {status}')
    if full and 'performance whole-system timings:' not in log:
        errors.append('Missing whole-system diagnostic markers')
    write_json(run / 'log-audit.json', log_audit)
    if errors:
        raise ValueError(' '.join(errors))
    return audit(run, run, script, log, workload={
        'platform': 'native-gles', 'adapter': log_audit['adapter'], 'renderer': log_audit['renderer'],
        'cargo_profile': profile, 'audio': False, 'game_data': '/game-data',
        'capture_width': 640, 'capture_height': 480, **quality,
    }, capture_size=(640, 480))


def main(argv):
    parser = argparse.ArgumentParser(prog='cargo xtask test-handheld suite-native', description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    for mode in ('render', 'traverse', 'glitches'):
        test = modes.add_parser(mode)
        if mode == 'traverse':
            test.add_argument('level', type=int, choices=range(19))
        else:
            test.add_argument('--levels', nargs='+', type=int, default=list(range(19)))
        test.add_argument('--seconds', type=int, default=6 if mode == 'render' else 4)
        test.add_argument('--instrumentation', choices=PROFILES, default='light')
        test.add_argument('--height', type=int, choices=(480, 416, 360, 300, 240, 192, 160), default=480)
        test.add_argument('--threads', type=int, choices=range(5), default=0)
        test.add_argument('--release', action='store_true', help='Build in release mode for local timing comparisons')
    args = parser.parse_args(argv)
    levels = [args.level] if args.mode == 'traverse' else args.levels
    try:
        script = make_script(args.mode, args.instrumentation, args.seconds, levels)
        require_container()
    except ValueError as error:
        parser.error(str(error))
    scenes = 64 if args.mode == 'traverse' else len(levels) * (4 if args.mode == 'glitches' else 1)
    timeout = 120 + len(levels) * 30 + scenes * (args.seconds + 4)
    run = new_run('suite-native-' + args.mode)
    print(f'handheld suite-native: {run}', flush=True)
    errors = []
    try:
        lock_path = run.parent / 'workflow.lock'
        with lock_path.open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            write_json(run / 'source.json', source_state())
            result = run_suite(run, args, script, levels[0], timeout)
            print(f'{len(result["scenes"])} scenes across {len(result["levels"])} planets · '
                  f'{len(result["visual_review"])} visual flags · {len(result["slow_scenes"])} slow scenes')
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        errors.append(str(error))
    except KeyboardInterrupt:
        errors.append('Interrupted. The owned renderer and validation display were stopped.')
    write_json(run / 'result.json', {'schema': 1, 'lane': 'suite-native', 'passed': not errors, 'errors': errors})
    for error in errors:
        print('error: ' + error)
    print(f'{"FAIL" if errors else "PASS"}: {run / "result.json"}')
    return int(bool(errors))
