"""SSH-embedded executor for exact frozen window probes and runtime on SD2."""

import base64
import ctypes
import datetime
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def release_path(request, prefix, helpers, releases):
    files, identifier = request['runtime_files_manifest' if prefix == 'runtime' else prefix + '_files'], request[prefix + '_release_id']
    actual = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if actual != identifier:
        raise ValueError('Presentation release digest differs: ' + prefix)
    root = helpers['SD2'] / 'rerac/lab/releases' / ('sha256-' + identifier)
    helpers['directories'](root.parent, create=False)
    releases['verify_release'](root, files, identifier, helpers['digest'])
    return root, json.loads((root / 'build-info.json').read_text())


def ready_frontend(request, read_state, digest):
    fields = {}
    for path in ['/run/muos/system/foreground_process', '/opt/muos/config/system/foreground_process']:
        value = read_state(path)
        if value.get('exists'):
            if value.get('error') or value.get('value', '').strip() != 'muxfrontend':
                raise ValueError('The device foreground is occupied or unrecognized: ' + path)
            fields[path] = value
    if not fields:
        raise ValueError('No existing muOS foreground fields')
    mode = read_state('/opt/muos/config/boot/device_mode')
    if mode.get('error') or mode.get('value', '').strip() != '0':
        raise ValueError('The window probe requires the observed built-in display mode')
    settings = {}
    for key, name, allowed in [('SDL_ROTATION', 'rotation', {'0', '1', '2', '3'}), ('SDL_HQ_SCALER', 'scaler', {'0', '1', '2', '3', '4'}), ('SDL_BLITTER_DISABLED', 'blitter_disabled', {'0', '1'})]:
        value = read_state('/opt/muos/device/config/sdl/' + name)
        text = value.get('value', '').strip()
        if value.get('error') or text not in allowed:
            raise ValueError('Missing or unsupported SDL board setting: ' + key)
        settings[key] = text
    executable = Path('/opt/muos/frontend/muxfrontend')
    if executable.is_symlink() or digest(executable) != request['frontend_sha256']:
        raise ValueError('Frontend executable differs from the pinned firmware')
    processes = []
    for entry in Path('/proc').glob('[0-9]*'):
        try:
            if (entry / 'exe').resolve(strict=True) == executable:
                state = (entry / 'stat').read_text().split(') ', 1)[1].split()
                if state[0] in ['T', 't', 'Z', 'X']:
                    raise ValueError('Frontend is stopped or exiting; refusing to interrupt another launch')
                processes.append({'pid': int(entry.name), 'start': state[19]})
        except (OSError, RuntimeError):
            continue
    if len(processes) != 1:
        raise ValueError('Expected exactly one live pinned muOS frontend')
    return {'foreground': fields, 'sdl_settings': settings, 'device_mode': mode, 'frontend': processes[0]}


def execute(request, collect, helpers, releases, read_state, datasets=None):
    phases = {}
    phase_start = time.monotonic()
    def interrupted(_signum, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupted)
    mode = request.get('workload_kind', request.get('probe_kind', 'egl'))
    if mode not in ('egl', 'surface', 'game') or (mode == 'game' and ('probe_kind' in request or datasets is None)):
        raise ValueError('Unknown or incomplete device presentation workload')
    prefix = 'game' if mode == 'game' else 'probe'
    if mode == 'game':
        print('device game preflight: verifying device and immutable releases', file=sys.stderr, flush=True)
    mount, inventory = helpers['verify_device'](request, collect)
    probe, probe_info = release_path(request, prefix, helpers, releases)
    runtime, runtime_info = release_path(request, 'runtime', helpers, releases)
    application_kind = 'handheld-engine-candidate' if mode == 'game' else 'handheld-' + mode + '-probe-candidate'
    if probe_info.get('kind') != application_kind or runtime_info.get('kind') != 'handheld-bridge-runtime-candidate':
        raise ValueError('Presentation requires the exact window probe and shared runtime kinds')
    if mode == 'game' and (probe_info.get('features') != ['rc-engine/vertex-data-textures'] or 'global-egl-loader-v1' not in probe_info.get('capabilities', []) or not {'readonly-game-capture-v1', 'owned-memory-limit-v1', 'crusty-native-cleanup-v1', 'mount-net-lifecycle-v1'}.issubset(runtime_info.get('capabilities', []))):
        raise ValueError('Game requires the texture renderer, global EGL, read-only capture and memory-capable runtime')
    if mode == 'surface' and ('x11-selection-v1' not in probe_info.get('capabilities', []) or not {'x11-client-environment-v1', 'managed-surface-v1'}.issubset(runtime_info.get('capabilities', []))):
        raise ValueError('Device surface requires rebuilt X11-capable probe and runtime candidates')
    if 'managed-surface-v1' not in runtime_info.get('capabilities', []):
        raise ValueError('Device window requires a runtime with managed desktop shell support')
    if mode == 'surface' and 'crusty-native-cleanup-v1' in runtime_info.get('capabilities', []) and 'global-egl-loader-v1' not in probe_info.get('capabilities', []):
        raise ValueError('Cleanup runtime requires the rebuilt global EGL surface probe')
    binary = probe / ('rerac.aarch64' if mode == 'game' else mode + '-probe.aarch64')
    seatd = runtime / 'seatd.aarch64'
    if request[prefix + '_files'].get(binary.name, {}).get('executable') is not True or request['runtime_files_manifest'].get(seatd.name, {}).get('executable') is not True:
        raise ValueError('Presentation executable declaration differs')
    observed = ready_frontend(request, read_state, helpers['digest'])
    observed['boot_id'] = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    phases['preflight_releases_seconds'] = time.monotonic() - phase_start
    if 'native_handoff' in request:
        for path, expected in request['native_handoff'].items():
            if Path(path).is_symlink() or helpers['digest'](path) != expected:
                raise ValueError('Pinned native application input changed: ' + path)
    game = None
    verification = {'all_bytes_verified': True}
    if mode == 'game':
        data = request['dataset']
        datasets['validate_fixture_files'](data['files'])
        identifier = hashlib.sha256(json.dumps(data['files'], sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        if data.get('dataset_id') != identifier or type(request.get('level')) is not int or not 0 <= request['level'] < 19:
            raise ValueError('Game dataset identity or level differs')
        dataset = helpers['SD2'] / 'rerac/gamedata/datasets' / ('sha256-' + identifier)
        if data.get('device_path') != str(dataset):
            raise ValueError('Game dataset must use its exact SD2 path')
        helpers['directories'](dataset, create=False)
        print('device game preflight: verifying the complete dataset', file=sys.stderr, flush=True)
        phase_start = time.monotonic()
        if request.get('exploratory_session') is not None:
            from benchmark_session import verify
            verification = verify(request['exploratory_session'], request, dataset, data, datasets, helpers, mount)
        else:
            datasets['verify_dataset'](dataset, data['files'], identifier, helpers['digest'], data['table_sha256'])
        phases['dataset_verification_seconds'] = time.monotonic() - phase_start
        game = {'dataset': str(dataset), 'dataset_id': identifier, 'receipt_sha256': helpers['digest'](dataset / 'dataset.json'), 'level': request['level']}
        if 'performance' in request:
            if 'normal-clock-performance-v1' not in runtime_info.get('capabilities', []) or 'normal-clock-performance-v1' not in probe_info.get('capabilities', []):
                raise ValueError('Normal-clock performance needs matching engine/runtime capabilities')
            game['performance'] = request['performance']
    pinned = {record['path']: record for record in request['runtime_files']}
    for name in ['image', 'module', 'egl', 'sdl']:
        path = request[name]
        if path not in pinned or helpers['digest'](path) != pinned[path]['sha256']:
            raise ValueError('Unpinned presentation OS input: ' + name)
    available = os.statvfs(helpers['SD2'])
    if available.f_bavail * available.f_frsize < pinned[request['image']]['size'] + 64 * 1024**2:
        raise ValueError('Insufficient SD2 space for the owned runtime/evidence')
    root = helpers['run_path'](request['run_id'])
    helpers['directories'](root.parent)
    root.mkdir(exist_ok=False)
    probe_files = ['frame.png'] if mode == 'game' else ['egl-report.json', 'egl-readback.rgba'] if mode == 'egl' else ['surface-report.json', *('surface-readback-' + str(index) + '.rgba' for index in range(3))]
    manifest = {'schema': 1, 'kind': 'rerac-owned-device-run', 'purpose': 'Exact ' + mode + ' GLES window/present/readback through scoped Westonpack; physical scanout/input/audio are separate gates', 'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'device_path': str(root), 'host_evidence': request['host_evidence'], 'source_revision': request['source_revision'], 'mount': mount, prefix + '_release': str(probe), 'runtime_release': str(runtime), prefix + '_release_id': request[prefix + '_release_id'], 'runtime_release_id': request['runtime_release_id'], 'owned_paths': ['manifest.json', 'inventory.json', 'preflight.json', 'phase-timings.json', 'runtime.squashfs', 'runtime/', 'tmp/', 'ipc/', 'launch-request.json', 'controller.log', 'controller-process.json', 'controller-result.json', 'worker.log', 'worker-process.json', 'namespace.json', 'server-command.json', 'server-processes.json', 'server-exit.json', 'weston.log', 'weston.stdout', 'seatd-processes.json', 'seatd-exit.json', 'seatd.stdout', 'client-command.json', 'client-process.json', 'client-exit.json', 'client.log', 'loop-lease.json', *('loop-cleanup-' + str(index) + '.json' for index in range(8)), 'foreground-module.sh', 'foreground-helper.log', 'foreground-lease.json', 'foreground-registered.json', 'foreground-cleanup.json', *probe_files, 'result.json'], 'cleanup': 'After evidence retrieval, only this exact run is disposable. Both immutable releases may be shared; preserve all gamedata/userdata, installed OS inputs and unrelated runs.'}
    if 'native_handoff' in request:
        manifest['owned_paths'] += ['handoff.json', 'queue.json', 'quit-ack.json', 'mux_launch.sh', 'native-entry.py', 'native-app.log', 'native-app-entered.json', 'native-app-exit.json', 'native-handoff.json']
        manifest['os_ipc'] = ['/tmp/app_go', '/tmp/act_go', '/tmp/safe_quit']
    if game is not None:
        manifest.update(purpose='Full Rust game frame-180 capture on Mali through owned Westonpack; controls/audio, performance and full-stack memory budget are separate gates', dataset=game)
        manifest['owned_paths'] += ['dataset-verified.json', 'memory-lease.json', 'memory-joined.json', 'memory-cleanup.json', 'memory-ipc/']
        if 'performance' in game:
            manifest['purpose'] = 'Bounded normal-clock game performance and final scene capture on physical Mali'
            manifest['owned_paths'].append('performance.json')
    helpers['json_file'](root / 'manifest.json', manifest)
    helpers['json_file'](root / 'inventory.json', inventory)
    helpers['json_file'](root / 'preflight.json', observed)
    if game is not None:
        helpers['json_file'](root / 'dataset-verified.json', {**game, 'files': len(data['files']), 'table_sha256': data['table_sha256'], **verification})
    image = root / 'runtime.squashfs'
    phase_start = time.monotonic()
    with Path(request['image']).open('rb') as source, image.open('xb') as target:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            target.write(block)
    phases['runtime_copy_seconds'] = time.monotonic() - phase_start
    for name in ['runtime', 'tmp/.X11-unix', 'ipc']:
        (root / name).mkdir(parents=True)
    arguments = ['--data-dir', game['dataset']] if game is not None else ['--report', str(root / probe_files[0])]
    if mode == 'egl':
        arguments += ['--readback', str(root / probe_files[1])]
    elif mode == 'surface':
        arguments += ['--x11']
    configuration = {'schema': 1, 'kind': 'rerac-owned-presentation-request', 'root': str(root), 'image': str(image), 'image_sha256': pinned[request['image']]['sha256'], 'module': request['module'], 'module_sha256': pinned[request['module']]['sha256'], 'executable': str(binary), 'executable_sha256': request[prefix + '_files'][binary.name]['sha256'], 'seatd': str(seatd), 'seatd_sha256': request['runtime_files_manifest'][seatd.name]['sha256'], 'graphics': True, 'egl': request['egl'], 'sdl': request['sdl'], 'sdl_settings': observed['sdl_settings'], 'allowed_frontends': ['muxfrontend'], 'arguments': arguments, 'deadline': 120 if game is not None else 60}
    if game is not None:
        configuration.update(game=game, memory_limit_bytes=600 * 1024**2)
        if 'bounded-game-startup-300s-v1' in runtime_info.get('capabilities', []):
            configuration['deadline'] = 300
        if 'performance' in game:
            configuration['deadline'] += game['performance']['seconds']
    # Use the same proven window-management route for both graphics probes.
    # The stock-kernel kiosk EGL runs retain clean clients but stuck Weston
    # shutdown; do not compensate by accepting forced teardown.
    configuration['shell'] = 'desktop'
    if 'muos-gilrs-mapping-v1' in runtime_info.get('capabilities', []):
        configuration['platform_profile'] = 'rg40xx-h/muos-2601.0'
    if 'native_handoff' in request:
        configuration['allowed_frontends'] = ['rerac-launcher']
    helpers['json_file'](root / 'launch-request.json', configuration)
    child, error, status = None, None, None
    phase_start = time.monotonic()
    if 'native_handoff' in request:
        status, error = native_app['graphics'](request, root, configuration, runtime, observed, helpers)
    else:
        try:
            with (root / 'controller.log').open('xb') as log:
                env = {key: value for key, value in os.environ.items() if not key.startswith(('LD_', 'PYTHON', 'RC_', 'WGPU_', 'MESA_', 'CRUSTY_', 'SDL_'))}
                env.update(RC_SETTINGS_FILE='0', RC_SAVE_DIR='0', RC_CACHE='0', RC_AUDIO='0', NO_COLOR='1', HOME=str(root), TMPDIR=str(root))
                argv = [sys.executable, '-B', str(runtime / 'runtime/launch.py'), str(root / 'launch-request.json')]
                parent = os.getpid()

                def parent_death():
                    libc = ctypes.CDLL(None, use_errno=True)
                    libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
                    if libc.prctl(1, signal.SIGTERM, 0, 0, 0) != 0 or os.getppid() != parent:
                        os._exit(125)

                child = subprocess.Popen(argv, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True, preexec_fn=parent_death)
                deadline = configuration['deadline'] + 50
                helpers['json_file'](root / 'controller-process.json', {'pid': child.pid, 'argv': argv, 'deadline': deadline})
                status = child.wait(timeout=deadline)
        except (OSError, subprocess.TimeoutExpired, KeyboardInterrupt) as failure:
            error = type(failure).__name__ + ': ' + str(failure)
        finally:
            if child is not None:
                helpers['stop_group'](child)
                status = child.returncode
    phases['launch_measure_cleanup_seconds'] = time.monotonic() - phase_start
    helpers['json_file'](root / 'phase-timings.json', phases)
    final = {path: read_state(path) for path in ['/run/muos/system/foreground_process', '/opt/muos/config/system/foreground_process']}
    if any(final[path].get('value') != before['value'] or final[path].get('inode') != before['inode'] or final[path].get('device') != before['device'] for path, before in observed['foreground'].items()):
        error = error or 'Foreground state did not return to its original bytes/inode; foreign state is preserved'
    if {path for path, value in final.items() if value.get('exists')} != set(observed['foreground']):
        error = error or 'Foreground field set changed during the probe; foreign state is preserved'
    artifacts, returned = {}, {}
    excluded = {'runtime.squashfs', 'manifest.json', 'inventory.json'}
    total = 0
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise ValueError('Unexpected symlink in ordinary device evidence')
        if not path.is_file():
            continue
        relative = str(path.relative_to(root))
        size = path.stat().st_size
        artifacts[relative] = {'size': size, 'sha256': helpers['digest'](path)}
        if relative in excluded or relative.startswith(('tmp/', 'runtime/', 'ipc/')):
            continue
        total += size
        if size > 4 * 1024**2 or total > 16 * 1024**2:
            error = error or 'Presentation evidence exceeds its return bound; retrieve the exact SD2 run'
            continue
        returned[relative] = base64.b64encode(path.read_bytes()).decode()
    controller = json.loads((root / 'controller-result.json').read_text()) if (root / 'controller-result.json').is_file() else {}
    result = {'schema': 1, 'passed': status == 0 and error is None and controller.get('passed') is True, 'exit_code': status, 'error': error, 'device_path': str(root), 'artifacts': artifacts, 'returned': returned, 'foreground_after': final, 'scope': 'Window draw/swap/readback and owned runtime only; host checks pixels/driver/logs separately; no physical scanout/input/audio acceptance'}
    helpers['json_file'](root / 'result.json', {key: value for key, value in result.items() if key != 'returned'})
    return result
