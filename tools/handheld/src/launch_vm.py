"""Guest-only integration of the exact frozen runtime candidate/controller."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import sys
import time

import foreground_vm
sys.path.insert(0, '/lab/runtime-code')
import squashfs
import weston


def record(path, value):
    with path.open('x') as output:
        json.dump(value, output)


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def wait_file(path, child=None, *, timeout=15):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            return json.loads(path.read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            if child is not None and child.poll() is not None:
                raise RuntimeError('Controller ended before readiness: ' + str(path))
            time.sleep(0.02)
    raise RuntimeError('Controller fixture readiness deadline: ' + str(path))


def descendants(parent):
    rows, found = weston.process_table(), {}
    pending = [parent]
    while pending:
        current = pending.pop()
        for pid, row in rows.items():
            if row['ppid'] == current and pid not in found:
                found[pid] = row['start']
                pending.append(pid)
    return found


def reap(owned):
    deadline = time.monotonic() + 6
    reaped = {}
    while time.monotonic() < deadline:
        try:
            pid, status = os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            pid = 0
        if pid:
            reaped[pid] = os.waitstatus_to_exitcode(status)
        current = weston.process_table()
        if all(current.get(pid, {}).get('start') != start for pid, start in owned.items()):
            return reaped
        time.sleep(0.02)
    raise RuntimeError('An owned controller descendant remained, including a zombie')


def case(mode, base, start, finish, *, directory=None, namespace_mode=None):
    root = base / (directory or mode)
    (root / 'tmp/.X11-unix').mkdir(parents=True)
    (root / 'runtime').mkdir()
    (root / 'ipc').mkdir()
    shutil.copyfile(base.parent / 'runtime.squashfs', root / 'runtime.squashfs')
    foreground_vm.reset(foreground_vm.defaults())
    before = foreground_vm.snapshot()
    binaries = {'protocol': Path('/lab/x11-client.aarch64'), 'loader': Path('/lab/crusty-loader.aarch64')}
    executable = binaries.get(mode, root / 'app.py')
    arguments = []
    if mode not in binaries:
        if mode == 'game-data':
            executable.write_text('''#!/usr/bin/python3
import errno,json,os,sys
from pathlib import Path
dataset=Path(os.environ['RC_DATA_DIR'])
assert sys.argv[1:]==['--data-dir',str(dataset)]
assert (dataset/'fixture.bin').read_bytes()==b'synthetic game-data mount fixture'
assert os.statvfs(dataset).f_flag & os.ST_RDONLY
assert all(os.environ[key]=='0' for key in ['RC_SETTINGS_FILE','RC_SAVE_DIR','RC_CACHE','RC_AUDIO'])
assert os.environ['RC_CAPTURE_WINDOW']=='1'
if 'RC_PERF_SECONDS' in os.environ:
    assert os.environ['RC_PERF_SECONDS']=='45' and 'RC_SCREENSHOT_FRAME' not in os.environ
    assert os.environ['RC_RESOLUTION']=='300' and os.environ['RC_GFX_ANTI_ALIASING']=='off'
    assert os.environ['RC_SHADOWS']=='0' and os.environ['RC_THREADS']=='3'
    assert os.environ['WGPU_GLES_TIMINGS']=='1' and os.environ['RC_PERF_REPORT'].endswith('/performance.json')
else:
    assert os.environ['RC_SCREENSHOT_FRAME']=='180'
try:
    (dataset/'fixture.bin').open('r+b')
except OSError as error:
    assert error.errno==errno.EROFS
else:
    raise RuntimeError('Game client can write its shared dataset')
print('RERAC_GAME_DATA '+json.dumps({'read_only':True,'write_errno':errno.EROFS,'dataset_id':dataset.name.removeprefix('sha256-')}))
''')
        elif mode == 'exec-error':
            executable.write_text('#!/rerac-no-such-interpreter\n')
        elif mode == 'status7':
            executable.write_text('#!/usr/bin/python3\nraise SystemExit(7)\n')
        else:
            executable.write_text('#!/usr/bin/python3\nimport json,os,sys,time\nfrom pathlib import Path\nchild=os.fork()\nif child==0:\n os.setsid()\n time.sleep(60)\n os._exit(0)\nPath(sys.argv[1]).write_text(json.dumps({"ready":True}))\ntime.sleep(60)\n')
            arguments = [str(root / 'app-ready.json')]
        executable.chmod(0o755)
    metadata = json.loads(Path('/lab/launch-runtime/build-info.json').read_text())
    shell = 'desktop' if mode in ['protocol', 'game-data'] and 'managed-surface-v1' in metadata.get('capabilities', []) else 'kiosk'
    pin = json.loads(Path('/lab/foreground-input.json').read_text())
    request = {'schema': 1, 'kind': 'rerac-owned-presentation-request', 'root': str(root), 'image': str(root / 'runtime.squashfs'), 'image_sha256': digest(root / 'runtime.squashfs'), 'module': '/lab/mod_muOS.txt', 'module_sha256': pin['sha256'], 'executable': str(executable), 'executable_sha256': digest(executable), 'seatd': '/lab/launch-runtime/seatd.aarch64', 'seatd_sha256': metadata['files']['seatd.aarch64']['sha256'], 'graphics': mode == 'loader', 'egl': '/usr/lib/libEGL.so.1', 'sdl': '/usr/lib/libSDL2-2.0.so.0', 'sdl_settings': {}, 'allowed_frontends': ['muxplore'], 'arguments': arguments, 'deadline': 15 if mode == 'deadline' else 45}
    path = root / 'launch-request.json'
    request['shell'] = shell
    if 'muos-gilrs-mapping-v1' in metadata.get('capabilities', []):
        request['platform_profile'] = 'rg40xx-h/muos-2601.0'
    limited = 'owned-memory-limit-v1' in metadata.get('capabilities', [])
    if limited:
        request['memory_limit_bytes'] = 256 * 1024**2
    if mode == 'game-data':
        identifier = hashlib.sha256(root.name.encode()).hexdigest()
        dataset = Path('/mnt/sdcard/rerac/gamedata/datasets') / ('sha256-' + identifier)
        dataset.mkdir(parents=True)
        (dataset / 'fixture.bin').write_bytes(b'synthetic game-data mount fixture')
        record(dataset / 'dataset.json', {'kind': 'rerac-immutable-device-dataset', 'dataset_id': identifier, 'device_path': str(dataset), 'scope': 'Synthetic VM mount fixture only; not private Tier 0 game data'})
        request['game'] = {'dataset': str(dataset), 'dataset_id': identifier, 'receipt_sha256': digest(dataset / 'dataset.json'), 'level': 1}
        request['arguments'] = ['--data-dir', str(dataset)]
        request['graphics'] = True
        if 'bounded-game-startup-300s-v1' in metadata.get('capabilities', []):
            request['deadline'] = 300
        if 'normal-clock-performance-v1' in metadata.get('capabilities', []):
            request['game']['performance'] = {'seconds':45,'height':300,'aa':'off','shadows':False,'threads':3}
            request['deadline'] += 45
    if namespace_mode is not None:
        request['namespace_mode'] = namespace_mode
        if mode == 'deadline':
            # Leave time for the existing 5-s seatd + 20-s compositor startup
            # bounds before exercising a deadline with a live blocking app.
            request['deadline'] = 30
    record(path, request)
    expected = {'status7': 7, 'exec-error': 1, 'kill': -9, 'deadline': 124}.get(mode, 0)
    owned = {}
    with (root / 'controller.log').open('xb') as log:
        process = start([sys.executable, '-B', '/lab/launch-runtime/runtime/launch.py', str(path)], log)
        try:
            if mode in ['kill', 'deadline']:
                wait_file(root / 'app-ready.json', process, timeout=45)
                owned = descendants(process.pid)
                if len(owned) < 8:
                    raise RuntimeError('Controller death/deadline fixture lacks live display/app/watchers')
                record(root / 'owned-processes.json', owned)
                if mode == 'kill':
                    process.kill()
            code = finish(process, 65)
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
    if code != expected:
        raise RuntimeError(f'Frozen controller {mode}: expected {expected}, got {code}')
    lease = wait_file(root / 'loop-lease.json')
    loop = wait_file(root / lease['cleanup'])
    foreground = wait_file(root / 'foreground-cleanup.json')
    memory_receipts = None
    if limited:
        memory_receipts = {key: wait_file(root / filename) for key, filename in [('lease', 'memory-lease.json'), ('joined', 'memory-joined.json'), ('cleanup', 'memory-cleanup.json')]}
        cleanup = memory_receipts['cleanup']
        if cleanup.get('released') is not True or cleanup.get('error') is not None or cleanup.get('final', {}).get('processes') != [] or cleanup.get('parent_controls_after') != memory_receipts['lease'].get('parent_controls_before') or any((root / 'memory-ipc').iterdir()):
            raise RuntimeError('Frozen controller memory cleanup failed: ' + mode)
    if loop.get('released') is not True or loop.get('error') is not None or loop.get('owned_when_closing') is not True or loop.get('observed_flags') != 5 or foreground.get('cleanup_complete') is not True or foreground.get('registered') is not True or foreground.get('error') is not None or [row['action'] for row in foreground.get('states', [])] != ['restored', 'restored']:
        raise RuntimeError('Frozen controller lease cleanup failed: ' + mode)
    if foreground_vm.snapshot() != before or any((root / 'runtime').iterdir()) or any((root / 'ipc').iterdir()) or any((root / 'tmp/.X11-unix').iterdir()):
        raise RuntimeError('Frozen controller left foreground/mount/IPC state: ' + mode)
    adopted = reap(owned)
    result = json.loads((root / 'controller-result.json').read_text()) if mode != 'kill' else None
    if result is not None:
        if result.get('exit_code') != expected or result.get('passed') is not (mode in ['protocol', 'loader', 'game-data']) or result.get('forced') is not False:
            raise RuntimeError('Frozen controller result/status contract differs: ' + mode)
        if mode == 'deadline':
            if result.get('timed_out') is not True:
                raise RuntimeError('Controller deadline did not execute')
        elif result.get('runtime_clean') is not True:
            raise RuntimeError('Controller normal/failure teardown was not clean: ' + mode)
    if mode in ['protocol', 'loader']:
        marker = 'X11 contract passed:' if mode == 'protocol' else 'RERAC_CRUSTY_LOADER '
        client_text = (root / 'client.log').read_text()
        if marker not in client_text:
            raise RuntimeError('Controller did not execute its actual ARM client: ' + mode)
        if mode == 'loader' and 'crusty-native-cleanup-v1' in metadata.get('capabilities', []):
            receipt = json.loads(next(line.removeprefix(marker) for line in client_text.splitlines() if line.startswith(marker)))
            if receipt.get('cleanup_interposition') is not True:
                raise RuntimeError('Actual ARM global EGL cleanup interposition was not verified')
    command = json.loads((root / 'server-command.json').read_text())
    if '--shell=' + shell + '-shell.so' not in command['argv']:
        raise RuntimeError('Frozen runtime used an unexpected shell')
    scope = json.loads((root / 'namespace.json').read_text())
    evidence = {'mode': mode, 'directory': root.name, 'shell': shell, 'namespace': scope, 'passed': True, 'exit_code': code, 'controller': result, 'loop': loop, 'foreground': foreground, 'before': before, 'after': foreground_vm.snapshot(), 'reaped': adopted}
    if request.get('platform_profile'):
        sys.path.insert(0, '/lab/launch-runtime/runtime')
        from client import platform_environment
        expected_environment = platform_environment(request['platform_profile'])
        client_command = json.loads((root / 'client-command.json').read_text())
        observed = {key: client_command.get('environment', {}).get(key) for key in expected_environment}
        if observed != expected_environment:
            raise RuntimeError('ARM client platform environment differs: ' + mode)
        evidence['platform'] = {'profile': request['platform_profile'], 'environment': observed}
    if limited:
        evidence['memory'] = memory_receipts
    if mode == 'game-data':
        marker = 'RERAC_GAME_DATA '
        matches = [json.loads(line.removeprefix(marker)) for line in (root / 'client.log').read_text().splitlines() if line.startswith(marker)]
        if len(matches) != 1 or matches[0] != {'read_only': True, 'write_errno': 30, 'dataset_id': identifier}:
            raise RuntimeError('Actual ARM client did not prove read-only game data')
        with (dataset / 'fixture.bin').open('r+b') as output:
            output.write(b'synthetic game-data mount fixture')
        evidence['game_data'] = {**matches[0], 'caller_writable': True, 'request': request['game'], 'deadline': request['deadline']}
    record(root / 'case-result.json', evidence)
    return evidence


def suite(root, start, finish):
    foreground_vm.guest_only()
    base = root / 'controller-cases'
    base.mkdir()
    original = foreground_vm.snapshot()
    loops = squashfs.attachments()
    mounts = Path('/proc/self/mountinfo').read_text()
    results, repeats, errors, mount_net = [], [], [], None
    try:
        metadata = json.loads(Path('/lab/launch-runtime/build-info.json').read_text())
        modes = ['protocol', 'loader', 'status7', 'exec-error', 'kill', 'deadline']
        if 'readonly-game-capture-v1' in metadata.get('capabilities', []):
            modes.append('game-data')
        for mode in modes:
            results.append(case(mode, base, start, finish))
            if squashfs.attachments() != loops or Path('/proc/self/mountinfo').read_text() != mounts:
                raise RuntimeError('Frozen controller changed caller loops/mounts: ' + mode)
        for index in range(2):
            repeats.append(case('deadline', base, start, finish, directory='deadline-repeat-' + str(index + 1)))
            if squashfs.attachments() != loops or Path('/proc/self/mountinfo').read_text() != mounts:
                raise RuntimeError('Repeated deadline changed caller loops/mounts')
        metadata = json.loads(Path('/lab/launch-runtime/build-info.json').read_text())
        if 'mount-net-lifecycle-v1' in metadata.get('capabilities', []):
            alternate, alternate_repeats = [], []
            for mode in modes:
                alternate.append(case(mode, base, start, finish, directory='mount-net-' + mode, namespace_mode='mount-net'))
                if squashfs.attachments() != loops or Path('/proc/self/mountinfo').read_text() != mounts:
                    raise RuntimeError('Mount/network controller changed caller loops/mounts: ' + mode)
            for index in range(2):
                alternate_repeats.append(case('deadline', base, start, finish, directory='mount-net-deadline-repeat-' + str(index + 1), namespace_mode='mount-net'))
                if squashfs.attachments() != loops or Path('/proc/self/mountinfo').read_text() != mounts:
                    raise RuntimeError('Mount/network repeated deadline changed caller loops/mounts')
            mount_net = {'passed': True, 'errors': [], 'cases': alternate, 'deadline_repeats': alternate_repeats}
    except BaseException as error:
        import traceback
        traceback.print_exc()
        errors.append(type(error).__name__ + ': ' + str(error))
    finally:
        foreground_vm.reset({path: bytes.fromhex(value) for path, value in original.items() if value is not None})
    if foreground_vm.snapshot() != original:
        errors.append('Controller fixture did not restore original guest OS fields')
    record(root / 'controller-scope.json', {'passed': not errors, 'errors': errors, 'cases': results, 'deadline_repeats': repeats, 'mount_net': mount_net, 'scope': 'Exact frozen shared runtime and ARM clients on generic guest/FAT; normal/loader/status/exec/parent death/deadline ownership, including mount/network guardian route for capable candidates; not physical frontend/GPU or package acceptance'})
    return int(bool(errors))
