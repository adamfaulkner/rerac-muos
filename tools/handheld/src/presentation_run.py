"""SSH-embedded executor for exact frozen window probes and runtime on SD2."""

import base64
import ctypes
import datetime
import errno
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import stat
import struct
import subprocess
import sys
import time
from contextlib import contextmanager
from types import SimpleNamespace


@contextmanager
def runtime_image_lock(helpers):
    """Serialize checkout of the one reusable SD2 runtime image."""
    lab = helpers['SD2'] / 'rerac/lab'
    helpers['directories'](lab)
    fd = os.open(lab / '.runtime-image.lock', os.O_CREAT | os.O_RDWR | os.O_CLOEXEC | os.O_NOFOLLOW, 0o600)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError('Unsafe runtime image lock')
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError('Another owned runtime image checkout is active') from None
        yield
    finally:
        os.close(fd)


def image_is_attached(image):
    """Check inode identity, not a mutable loop backing-file pathname."""
    for entry in Path('/sys/block').glob('loop[0-9]*'):
        try:
            fd = os.open('/dev/' + entry.name, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
        except FileNotFoundError:
            if (entry / 'loop/backing_file').exists():
                raise RuntimeError('Cannot inspect an attached loop without its device node') from None
            continue
        try:
            data = bytearray(232)  # Linux loop_info64
            try:
                fcntl.ioctl(fd, 0x4C05, data, True)  # LOOP_GET_STATUS64
            except OSError as error:
                if error.errno == errno.ENXIO:
                    continue
                raise
            device, inode = struct.unpack_from('<QQ', data)
            if (device, inode) == (image.st_dev, image.st_ino):
                return True
        finally:
            os.close(fd)
    return False


def clean_foreground_and_memory(old):
    names = ['foreground-cleanup.json', 'memory-cleanup.json']
    if any((old / name).is_symlink() for name in names):
        return False
    foreground, memory = (json.loads((old / name).read_text()) for name in names)
    if not isinstance(foreground, dict) or not isinstance(memory, dict):
        return False
    states = foreground.get('states')
    return (foreground.get('registered') is True and foreground.get('helper_exit_code') == 0
        and foreground.get('cleanup_complete') is True and foreground.get('error') is None
        and isinstance(states, list) and bool(states)
        and all(isinstance(state, dict) and state.get('action') == 'restored' for state in states)
        and memory.get('released') is True and memory.get('group_removed') is True
        and memory.get('controller_unmounted') is True and memory.get('ipc_unmounted') is True
        and memory.get('error') is None and isinstance(memory.get('final'), dict)
        and memory['final'].get('processes') == [] and 'parent_controls_before' in memory
        and 'parent_controls_after' in memory and memory['parent_controls_before'] == memory['parent_controls_after'])


def clean_killed_application(old, result, controller):
    """Reuse the detached runtime after the client was killed and cleanup finished."""
    image_clean = controller.get('game_image_clean') is True
    if 'game_image_clean' not in controller:
        # An uncompressed game never leases a separate game image. Require the
        # original request to prove that shape; absence of a cleanup receipt
        # alone must not make a compressed or ambiguous launch eligible.
        request_path = old / 'launch-request.json'
        try:
            if not request_path.is_symlink():
                request = json.loads(request_path.read_text())
                executable = request.get('executable', '')
                image_clean = (request.get('kind') == 'rerac-owned-presentation-request'
                    and request.get('root') == str(old)
                    and request.get('image') == str(old / 'runtime.squashfs')
                    and isinstance(executable, str)
                    and re.fullmatch(r'/mnt/sdcard/rerac/lab/releases/sha256-[a-f0-9]{64}/rerac\.aarch64', executable) is not None
                    and 'game_image' not in request and 'game_image_sha256' not in request
                    and not (old / 'game-image-result.json').exists()
                    and not (old / 'game-image-result.json').is_symlink())
        except (OSError, ValueError, TypeError, AttributeError):
            pass
    return (result.get('passed') is False and result.get('exit_code') == 137
        and result.get('error') is None and controller.get('passed') is False
        and controller.get('exit_code') == 137 and controller.get('worker_exit_code') == 137
        and controller.get('application_exit_code') == -9 and controller.get('error') is None
        and controller.get('forced') is False and controller.get('timed_out') is False
        and controller.get('runtime_clean') is True and image_clean
        and controller.get('memory_clean') is True and clean_foreground_and_memory(old))


def clean_handoff_observation_failure(old, result, controller):
    """A failed menu observation does not dirty a cleanly detached image.

    This recognizes only the observed JSON-decode handoff failure. The next
    launch still checks the live frontend; this does not change the old result.
    """
    error = 'JSONDecodeError: Expecting value: line 1 column 1 (char 0)'
    if (result.get('passed') is not False or result.get('exit_code') != 1
            or result.get('error') != error or controller.get('passed') is not True
            or controller.get('runtime_clean') is not True or controller.get('memory_clean') is not True
            or controller.get('forced') is not False or controller.get('timed_out') is not False
            or controller.get('exit_code') != 0 or controller.get('error') is not None
            or controller.get('application_exit_code') != 0 or controller.get('worker_exit_code') != 0):
        return False
    names = ['native-handoff.json', 'native-app-exit.json']
    if any((old / name).is_symlink() for name in names):
        return False
    handoff, app = (json.loads((old / name).read_text()) for name in names)
    if not all(isinstance(value, dict) for value in (handoff, app)):
        return False
    return (handoff.get('passed') is False and handoff.get('error') == error
        and app.get('exit_code') == 0 and app.get('forced') is False and app.get('error') is None
        and clean_foreground_and_memory(old))


def recovered_runtime_image(run, runs, image, info, expected_sha256, expected_size, seen=None):
    """Recognize a completed compressed-run failure before runtime leasing.

    The move journal and completed zero-copy receipt must bind this exact file
    to a previously clean owned loop. No game dataset or image hash is read.
    """
    seen = set() if seen is None else seen
    if run in seen or len(seen) >= 8:
        return False
    seen.add(run)
    names = ['manifest.json', 'result.json', 'controller-result.json', 'game-image-result.json',
             'runtime-image-move.json', 'runtime-image-reuse.json']
    if (not re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-[a-z0-9-]+', run.name)
            or any((run / name).is_symlink() for name in names)
            or (run / 'loop-lease.json').exists() or (run / 'loop-lease.json').is_symlink()
            or any((run / ('loop-cleanup-' + str(index) + '.json')).exists()
                   or (run / ('loop-cleanup-' + str(index) + '.json')).is_symlink() for index in range(8))):
        return False
    try:
        manifest, result, controller, game, move, reuse = [json.loads((run / name).read_text()) for name in names]
        if not all(isinstance(row, dict) for row in (manifest, result, controller, game, move, reuse)):
            return False
        source = Path(move['source'])
        previous = source.parent
        if (source.name != 'runtime.squashfs' or previous.parent != runs or previous == run
                or not re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-[a-z0-9-]+', previous.name)
                or source.exists() or source.is_symlink() or previous.is_symlink()):
            return False
        game_lease, game_cleanup = game.get('lease', {}), game.get('loop_cleanup', {})
        if not isinstance(game_lease, dict) or not isinstance(game_cleanup, dict):
            return False
        valid_hop = (manifest.get('kind') == 'rerac-owned-device-run' and manifest.get('device_path') == str(run)
            and result.get('passed') is False and result.get('device_path') == str(run)
            and controller.get('game_image_clean') is True
            and game_cleanup.get('released') is True and game_cleanup.get('owned_when_closing') is True
            and game_cleanup.get('error') is None and game_cleanup.get('device') == game_lease.get('device')
            and isinstance(game_lease.get('device'), str) and re.fullmatch(r'/dev/loop[0-9]+', game_lease['device']) is not None
            and type(game_lease.get('device_id')) is int and type(game_lease.get('inode')) is int
            and type(game_lease.get('flags')) is int and game_lease['flags'] & 5 == 5
            and game_cleanup.get('observed_flags') == game_lease.get('flags')
            and (game_cleanup.get('owned_image_device'), game_cleanup.get('owned_image_inode')) == (game_lease.get('device_id'), game_lease.get('inode'))
            and move.get('destination') == str(image) and reuse.get('source') == str(source)
            and reuse.get('destination') == str(image) and reuse.get('copied_bytes') == 0
            and (reuse.get('device'), reuse.get('inode'), reuse.get('size')) == (info.st_dev, info.st_ino, expected_size)
            and type(move.get('source_device')) is int and type(move.get('source_inode')) is int and move.get('size') == expected_size)
        if not valid_hop:
            return False
        source_info = SimpleNamespace(st_dev=move['source_device'], st_ino=move['source_inode'], st_size=expected_size)
        prior_lease = previous / 'loop-lease.json'
        if prior_lease.is_symlink():
            return False
        if not prior_lease.exists():
            return recovered_runtime_image(previous, runs, source, source_info, expected_sha256, expected_size, seen)
        prior_names = ['manifest.json', 'loop-lease.json', 'controller-result.json', 'result.json']
        if any((previous / name).is_symlink() for name in prior_names):
            return False
        prior_manifest, lease, prior_controller, prior_result = [json.loads((previous / name).read_text()) for name in prior_names]
        if not all(isinstance(row, dict) for row in (prior_manifest, lease, prior_controller, prior_result)):
            return False
        name = lease.get('cleanup', '')
        if not isinstance(name, str) or not re.fullmatch(r'loop-cleanup-[0-7]\.json', name) or (previous / name).is_symlink():
            return False
        cleanup = json.loads((previous / name).read_text())
        artifacts = prior_result.get('artifacts', {})
        if not isinstance(cleanup, dict) or not isinstance(artifacts, dict) or not isinstance(artifacts.get('runtime.squashfs', {}), dict):
            return False
        evidence_only = (prior_result.get('passed') is False and prior_result.get('exit_code') == 0
            and prior_result.get('error') == 'Presentation evidence exceeds its return bound; retrieve the exact SD2 run'
            and prior_controller.get('passed') is True)
        accepted = (prior_result.get('passed') is True or evidence_only
            or clean_handoff_observation_failure(previous, prior_result, prior_controller)
            or clean_killed_application(previous, prior_result, prior_controller))
        return (prior_manifest.get('kind') == 'rerac-owned-device-run' and prior_manifest.get('device_path') == str(previous)
            and lease.get('image') == str(source) and lease.get('sha256') == expected_sha256
            and (source_info.st_dev, source_info.st_ino) == (lease.get('device_id'), lease.get('inode'))
            and prior_controller.get('runtime_clean') is True and prior_controller.get('forced') is False
            and accepted and prior_result.get('device_path') == str(previous)
            and artifacts.get('runtime.squashfs', {}).get('size') == expected_size
            and artifacts.get('runtime.squashfs', {}).get('sha256') == expected_sha256
            and cleanup.get('released') is True and cleanup.get('owned_when_closing') is True
            and cleanup.get('error') is None and cleanup.get('device') == lease.get('device')
            and (cleanup.get('owned_image_device'), cleanup.get('owned_image_inode')) == (lease.get('device_id'), lease.get('inode')))
    except (OSError, KeyError, ValueError, TypeError, json.JSONDecodeError):
        return False


def current_boot_id():
    return Path('/proc/sys/kernel/random/boot_id').read_text().strip()


def expected_sd2_vfat(device_id):
    """The already-required physical SD2 mount, not another filesystem."""
    rows = [line.split() for line in Path('/proc/mounts').read_text().splitlines()]
    return (['/dev/mmcblk1p1', '/mnt/sdcard', 'vfat'] in [row[:3] for row in rows]
            and os.stat('/mnt/sdcard').st_dev == device_id)


def retained_image_identity(old, info, lease, allow_cross_boot, provenance=None):
    if (info.st_dev, info.st_ino) == (lease.get('device_id'), lease.get('inode')):
        return True
    if not allow_cross_boot or type(lease.get('device_id')) is not int or type(lease.get('inode')) is not int:
        return False
    # VFAT synthesizes inode numbers and can assign a new one after remount.
    # Under explicit recorded-provenance reuse, trust the exact owned path and
    # clean prior lease across a confirmed reboot; do not reread image content.
    preflight = old / 'preflight.json'
    if preflight.is_symlink():
        return False
    try:
        recorded = json.loads(preflight.read_text())
        if not isinstance(recorded, dict):
            return False
        prior = recorded.get('boot_id')
        current = current_boot_id()
        pattern = r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}'
        valid = (isinstance(prior, str) and re.fullmatch(pattern, prior) is not None
                 and re.fullmatch(pattern, current) is not None and prior != current
                 and expected_sd2_vfat(info.st_dev))
        if valid and provenance is not None:
            provenance.update(mode='recorded-provenance-cross-boot', prior_boot=prior, current_boot=current,
                              prior_device=lease['device_id'], prior_inode=lease['inode'],
                              current_device=info.st_dev, current_inode=info.st_ino,
                              content_reverified=False)
        return valid
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return False


def reusable_runtime_image(runs, expected_sha256, expected_size, *, allow_cross_boot=False, provenance=None):
    """Find a completed owned image whose loop watcher proved clean release.

    A rename gives the next run exclusive ownership without rewriting 55 MB.
    A failed evidence return does not invalidate a clean controller/loop
    teardown; unrelated failures and attached images are never reused.
    """
    if not runs.exists():
        return None
    for old in sorted(runs.iterdir(), reverse=True):
        candidate_provenance = {}
        try:
            if old.is_symlink() or not old.is_dir():
                continue
            image = old / 'runtime.squashfs'
            if image.is_symlink():
                continue
            info = image.stat()
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size != expected_size:
                continue
            if recovered_runtime_image(old, runs, image, info, expected_sha256, expected_size):
                if image_is_attached(info):
                    raise RuntimeError('Recovered owned runtime image remains attached to a loop device')
                return image
            if any((old / name).is_symlink() for name in ['manifest.json', 'loop-lease.json', 'controller-result.json', 'result.json']):
                continue
            manifest = json.loads((old / 'manifest.json').read_text())
            lease = json.loads((old / 'loop-lease.json').read_text())
            controller = json.loads((old / 'controller-result.json').read_text())
            result = json.loads((old / 'result.json').read_text())
            if not all(isinstance(row, dict) for row in (manifest, lease, controller, result)):
                continue
            cleanup_name = lease.get('cleanup', '')
            if not isinstance(cleanup_name, str) or not re.fullmatch(r'loop-cleanup-[0-7]\.json', cleanup_name):
                continue
            if (old / cleanup_name).is_symlink():
                continue
            cleanup = json.loads((old / cleanup_name).read_text())
            artifacts = result.get('artifacts', {})
            if not isinstance(cleanup, dict) or not isinstance(artifacts, dict) or not isinstance(artifacts.get('runtime.squashfs', {}), dict):
                continue
            evidence_only_failure = (result.get('passed') is False
                and result.get('error') == 'Presentation evidence exceeds its return bound; retrieve the exact SD2 run'
                and result.get('exit_code') == 0 and controller.get('passed') is True)
            handoff_observation_failure = clean_handoff_observation_failure(old, result, controller)
            killed_application = clean_killed_application(old, result, controller)
            if (manifest.get('kind') != 'rerac-owned-device-run' or manifest.get('device_path') != str(old)
                    or lease.get('image') != str(image) or lease.get('sha256') != expected_sha256
                    or not retained_image_identity(old, info, lease, allow_cross_boot, candidate_provenance)
                    or controller.get('runtime_clean') is not True or controller.get('forced') is not False
                    or not (result.get('passed') is True or evidence_only_failure or handoff_observation_failure or killed_application) or result.get('device_path') != str(old)
                    or artifacts.get('runtime.squashfs', {}).get('size') != expected_size
                    or artifacts.get('runtime.squashfs', {}).get('sha256') != expected_sha256
                    or cleanup.get('released') is not True or cleanup.get('owned_when_closing') is not True
                    or cleanup.get('error') is not None or cleanup.get('device') != lease.get('device')
                    or cleanup.get('owned_image_device') != lease.get('device_id')
                    or cleanup.get('owned_image_inode') != lease.get('inode')):
                continue
        except (OSError, ValueError, TypeError, json.JSONDecodeError):
            continue
        # Failure to inspect loop state must stop the run, not silently cause
        # another large copy or reuse a possibly active image.
        if image_is_attached(info):
            raise RuntimeError('Completed owned runtime image remains attached to a loop device')
        if provenance is not None and candidate_provenance:
            provenance.update(candidate_provenance)
        return image
    return None


def release_path(request, prefix, helpers, releases):
    files, identifier = request['runtime_files_manifest' if prefix == 'runtime' else prefix + '_files'], request[prefix + '_release_id']
    actual = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if actual != identifier:
        raise ValueError('Presentation release digest differs: ' + prefix)
    root = helpers['SD2'] / 'rerac/lab/releases' / ('sha256-' + identifier)
    helpers['directories'](root.parent, create=False)
    if request.get('reuse_recorded_inputs') is True:
        releases['reuse_release_receipt'](root, files, identifier)
    else:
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
    if (executable.is_symlink() or not executable.is_file()
            or request.get('reuse_recorded_inputs') is not True and digest(executable) != request['frontend_sha256']):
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
    execution_start = time.monotonic()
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
    with runtime_image_lock(helpers):
        return execute_locked(request, helpers, releases, read_state, datasets, execution_start, phases, phase_start, mode, prefix, mount, inventory)


def execute_locked(request, helpers, releases, read_state, datasets, execution_start, phases, phase_start, mode, prefix, mount, inventory):
    probe, probe_info = release_path(request, prefix, helpers, releases)
    runtime, runtime_info = release_path(request, 'runtime', helpers, releases)
    application_kinds = ('handheld-engine-candidate', 'handheld-engine-squashfs-candidate') if mode == 'game' else ('handheld-' + mode + '-probe-candidate',)
    compressed = mode == 'game' and probe_info.get('kind') == 'handheld-engine-squashfs-candidate'
    if probe_info.get('kind') not in application_kinds or runtime_info.get('kind') != 'handheld-bridge-runtime-candidate':
        raise ValueError('Presentation requires the exact window probe and shared runtime kinds')
    if compressed and 'compressed-game-image-v1' not in runtime_info.get('capabilities', []):
        raise ValueError('Compressed game requires the owned image lifecycle runtime')
    game_features = (['rc-engine/vertex-data-textures'], ['rc-engine/vertex-data-textures', 'rc-engine/native-math'])
    if mode == 'game' and (probe_info.get('features') not in game_features or 'global-egl-loader-v1' not in probe_info.get('capabilities', []) or not {'readonly-game-capture-v1', 'owned-memory-limit-v1', 'crusty-native-cleanup-v1', 'mount-net-lifecycle-v1'}.issubset(runtime_info.get('capabilities', []))):
        raise ValueError('Game requires the texture renderer, global EGL, read-only capture and memory-capable runtime')
    if mode == 'surface' and ('x11-selection-v1' not in probe_info.get('capabilities', []) or not {'x11-client-environment-v1', 'managed-surface-v1'}.issubset(runtime_info.get('capabilities', []))):
        raise ValueError('Device surface requires rebuilt X11-capable probe and runtime candidates')
    if 'managed-surface-v1' not in runtime_info.get('capabilities', []):
        raise ValueError('Device window requires a runtime with managed desktop shell support')
    if mode == 'surface' and 'crusty-native-cleanup-v1' in runtime_info.get('capabilities', []) and 'global-egl-loader-v1' not in probe_info.get('capabilities', []):
        raise ValueError('Cleanup runtime requires the rebuilt global EGL surface probe')
    binary = probe / ('rerac.aarch64' if mode == 'game' else mode + '-probe.aarch64')
    seatd = runtime / 'seatd.aarch64'
    if compressed:
        if (probe_info.get('image_entrypoint') != 'rerac.aarch64' or probe_info.get('compression') != 'gzip'
                or set(probe_info.get('files', {})) != {'game.squashfs'}
                or request[prefix + '_files'].get('game.squashfs', {}).get('executable') is not False
                or not isinstance(probe_info.get('original_executable'), dict)):
            raise ValueError('Invalid compressed game image declaration')
    elif request[prefix + '_files'].get(binary.name, {}).get('executable') is not True:
        raise ValueError('Presentation executable declaration differs')
    if request['runtime_files_manifest'].get(seatd.name, {}).get('executable') is not True:
        raise ValueError('Presentation executable declaration differs')
    observed = ready_frontend(request, read_state, helpers['digest'])
    observed['boot_id'] = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
    phases['preflight_releases_seconds'] = time.monotonic() - phase_start
    if 'native_handoff' in request:
        for path, expected in request['native_handoff'].items():
            if Path(path).is_symlink() or helpers['digest'](path) != expected:
                raise ValueError('Pinned native application input changed: ' + path)
    game = None
    verification = None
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
        if request.get('exploratory_session') is None:
            raise ValueError('Game requires an existing exploratory session')
        print('device game preflight: reusing prior dataset provenance without a data check', file=sys.stderr, flush=True)
        phase_start = time.monotonic()
        from benchmark_session import verify
        verification = verify(request['exploratory_session'], request, dataset, data, datasets, helpers, mount)
        phases['dataset_provenance_seconds'] = time.monotonic() - phase_start
        game = {'dataset': str(dataset), 'dataset_id': identifier, 'receipt_sha256': verification['receipt_sha256'], 'level': request['level']}
        if 'performance' in request:
            if 'normal-clock-performance-v1' not in runtime_info.get('capabilities', []) or 'normal-clock-performance-v1' not in probe_info.get('capabilities', []):
                raise ValueError('Normal-clock performance needs matching engine/runtime capabilities')
            game['performance'] = request['performance']
    pinned = {record['path']: record for record in request['runtime_files']}
    for name in ['image', 'module', 'egl', 'sdl']:
        path = request[name]
        if (path not in pinned or not Path(path).is_file()
                or request.get('reuse_recorded_inputs') is not True and helpers['digest'](path) != pinned[path]['sha256']):
            raise ValueError('Unpinned presentation OS input: ' + name)
    runs = helpers['SD2'] / 'rerac/lab/runs'
    helpers['directories'](runs)
    image_provenance = {}
    previous_image = reusable_runtime_image(runs, pinned[request['image']]['sha256'], pinned[request['image']]['size'],
                                            allow_cross_boot=request.get('reuse_recorded_inputs') is True,
                                            provenance=image_provenance)
    if image_provenance:
        observed['runtime_image_provenance'] = image_provenance
    if previous_image is None and mode == 'game' and request.get('reuse_recorded_inputs') is True:
        raise ValueError('No clean reusable runtime image is available; refusing an automatic 55 MB copy')
    available = os.statvfs(helpers['SD2'])
    image_bytes = 0 if previous_image is not None else pinned[request['image']]['size']
    if available.f_bavail * available.f_frsize < image_bytes + 64 * 1024**2:
        raise ValueError('Insufficient SD2 space for the owned runtime/evidence')
    root = helpers['run_path'](request['run_id'])
    helpers['directories'](root.parent)
    root.mkdir(exist_ok=False)
    pgo_directory = None
    if game is not None and game.get('performance', {}).get('pgo_training') is True:
        if probe_info.get('optimization', {}).get('pgo', {}).get('mode') != 'generate':
            raise ValueError('PGO training requires an instrumented game candidate')
        mounts = [line.split() for line in Path('/proc/mounts').read_text().splitlines()]
        if Path('/run').is_symlink() or not any(row[1:3] == ['/run', 'tmpfs'] for row in mounts):
            raise ValueError('PGO training requires the original /run tmpfs')
        pgo_directory = Path('/run') / ('rerac-pgo-' + root.name)
    suite_script = (game or {}).get('performance', {}).get('play_script', '')
    probe_files = ['frame.png'] if mode == 'game' else ['egl-report.json', 'egl-readback.rgba'] if mode == 'egl' else ['surface-report.json', *('surface-readback-' + str(index) + '.rgba' for index in range(3))]
    manifest = {'schema': 1, 'kind': 'rerac-owned-device-run', 'purpose': 'Exact ' + mode + ' GLES window/present/readback through scoped Westonpack; physical scanout/input/audio are separate gates', 'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'device_path': str(root), 'host_evidence': request['host_evidence'], 'source_revision': request['source_revision'], 'mount': mount, prefix + '_release': str(probe), 'runtime_release': str(runtime), prefix + '_release_id': request[prefix + '_release_id'], 'runtime_release_id': request['runtime_release_id'], 'owned_paths': ['manifest.json', 'inventory.json', 'preflight.json', 'phase-timings.json', 'runtime-image-reuse.json', 'runtime.squashfs', 'runtime/', 'tmp/', 'ipc/', 'launch-request.json', 'controller.log', 'controller-process.json', 'controller-result.json', 'worker.log', 'worker-process.json', 'namespace.json', 'server-command.json', 'server-processes.json', 'server-exit.json', 'weston.log', 'weston.stdout', 'seatd-processes.json', 'seatd-exit.json', 'seatd.stdout', 'client-command.json', 'client-process.json', 'client-exit.json', 'client.log', 'loop-lease.json', *('loop-cleanup-' + str(index) + '.json' for index in range(8)), 'foreground-module.sh', 'foreground-helper.log', 'foreground-lease.json', 'foreground-registered.json', 'foreground-cleanup.json', *probe_files, 'result.json'], 'cleanup': 'After evidence retrieval, only this exact run is disposable. Both immutable releases may be shared; preserve all gamedata/userdata, installed OS inputs and unrelated runs.'}
    if 'native_handoff' in request:
        manifest['owned_paths'] += ['handoff.json', 'queue.json', 'quit-ack.json', 'mux_launch.sh', 'native-entry.py', 'native-app.log', 'native-app-entered.json', 'native-app-exit.json', 'native-handoff.json']
        manifest['os_ipc'] = ['/tmp/app_go', '/tmp/act_go', '/tmp/safe_quit']
    if game is not None:
        manifest.update(purpose='Full Rust game frame-180 capture on Mali through owned Westonpack; controls/audio, performance and full-stack memory budget are separate gates', dataset=game)
        manifest['owned_paths'] += ['dataset-verified.json', 'memory-lease.json', 'memory-joined.json', 'memory-cleanup.json', 'memory-ipc/']
        if pgo_directory is not None:
            manifest['owned_paths'] += ['pgo-scratch.json', 'pgo-ready.json']
            manifest['tmpfs_scratch'] = str(pgo_directory)
        if 'performance' in game:
            manifest['purpose'] = 'Bounded normal-clock game performance and final scene capture on physical Mali'
            manifest['owned_paths'].append('performance.json')
            if suite_script.startswith('lab:'):
                manifest['owned_paths'].remove('frame.png')
                if not suite_script.startswith('lab:train:'):
                    manifest['owned_paths'].append('suite-visuals.ppm')
                if suite_script.startswith('lab:glitches:'):
                    manifest['owned_paths'].append('suite-flashes.ppm')
    if compressed:
        manifest['owned_paths'] += ['game-root/', 'game-lease/', 'game-image-result.json', 'runtime-image-move.json']
    helpers['json_file'](root / 'manifest.json', manifest)
    if pgo_directory is not None:
        helpers['json_file'](root / 'pgo-scratch.json', {'directory': str(pgo_directory), 'profile': str(pgo_directory / 'game.profraw'), 'cleanup': 'Retrieve and remove this exact owned tmpfs directory after the game exits.'})
        pgo_directory.mkdir(mode=0o700)
    helpers['json_file'](root / 'inventory.json', inventory)
    helpers['json_file'](root / 'preflight.json', observed)
    if game is not None:
        helpers['json_file'](root / 'dataset-verified.json', {**game, 'files': len(data['files']), 'table_sha256': data['table_sha256'], **verification})
    image = root / 'runtime.squashfs'
    phase_start = time.monotonic()
    if compressed and previous_image is not None:
        # Leave the reusable runtime in its last clean run until the separate
        # compressed game has mounted and its executable has been checked.
        pass
    elif previous_image is not None:
        os.rename(previous_image, image)
        helpers['json_file'](root / 'runtime-image-reuse.json', {'source': str(previous_image), 'destination': str(image), 'copied_bytes': 0})
    else:
        with Path(request['image']).open('rb') as source, image.open('xb') as target:
            for block in iter(lambda: source.read(1024 * 1024), b''):
                target.write(block)
        helpers['json_file'](root / 'runtime-image-reuse.json', {'source': request['image'], 'destination': str(image), 'copied_bytes': pinned[request['image']]['size']})
    phases['runtime_copy_seconds'] = time.monotonic() - phase_start
    for name in ['runtime', 'tmp/.X11-unix', 'ipc']:
        (root / name).mkdir(parents=True)
    if compressed:
        (root / 'game-root').mkdir()
        (root / 'game-lease').mkdir()
        binary = root / 'game-root/rerac.aarch64'
    arguments = ['--data-dir', game['dataset']] if game is not None else ['--report', str(root / probe_files[0])]
    if mode == 'egl':
        arguments += ['--readback', str(root / probe_files[1])]
    elif mode == 'surface':
        arguments += ['--x11']
    binary_sha = probe_info['original_executable']['sha256'] if compressed else request[prefix + '_files'][binary.name]['sha256']
    configuration = {'schema': 1, 'kind': 'rerac-owned-presentation-request', 'root': str(root), 'image': str(image), 'image_sha256': pinned[request['image']]['sha256'], 'module': request['module'], 'module_sha256': pinned[request['module']]['sha256'], 'executable': str(binary), 'executable_sha256': binary_sha, 'seatd': str(seatd), 'seatd_sha256': request['runtime_files_manifest'][seatd.name]['sha256'], 'graphics': True, 'egl': request['egl'], 'sdl': request['sdl'], 'sdl_settings': observed['sdl_settings'], 'allowed_frontends': ['muxfrontend'], 'arguments': arguments, 'deadline': 120 if game is not None else 60}
    if compressed:
        configuration.update(game_image=str(probe / 'game.squashfs'),
            game_image_sha256=request[prefix + '_files']['game.squashfs']['sha256'],
            game_release_id=request[prefix + '_release_id'],
            runtime_image_source=str(previous_image))
    if game is not None:
        configuration.update(game=game, memory_limit_bytes=600 * 1024**2)
        if suite_script.startswith('lab:'):
            # The suite uses the same SDL surface setup as the Ports launcher.
            configuration['sdl_settings'] = {'SDL_BLITTER_DISABLED': '1', 'SDL_HQ_SCALER': '0', 'SDL_ROTATION': '0'}
        if request.get('reuse_recorded_inputs') is True:
            configuration['reuse_recorded_inputs'] = True
        if pgo_directory is not None:
            configuration['pgo_directory'] = str(pgo_directory)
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
                entry = 'game_image.py' if compressed else 'launch.py'
                argv = [sys.executable, '-B', str(runtime / 'runtime' / entry), str(root / 'launch-request.json')]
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
    evidence_start = time.monotonic()
    final = {path: read_state(path) for path in ['/run/muos/system/foreground_process', '/opt/muos/config/system/foreground_process']}
    if any(final[path].get('value') != before['value'] or final[path].get('inode') != before['inode'] or final[path].get('device') != before['device'] for path, before in observed['foreground'].items()):
        error = error or 'Foreground state did not return to its original bytes/inode; foreign state is preserved'
    if {path for path, value in final.items() if value.get('exists')} != set(observed['foreground']):
        error = error or 'Foreground field set changed during the probe; foreign state is preserved'
    artifacts, returned, encodings = {}, {}, {}
    excluded = {'runtime.squashfs', 'manifest.json', 'inventory.json'}
    total = 0
    for path in sorted(root.rglob('*')):
        if path.is_symlink():
            raise ValueError('Unexpected symlink in ordinary device evidence')
        if not path.is_file():
            continue
        relative = str(path.relative_to(root))
        size = path.stat().st_size
        if relative == 'runtime.squashfs' and request.get('reuse_recorded_inputs') is True:
            artifacts[relative] = {'size': size, 'sha256': pinned[request['image']]['sha256'], 'content_reverified': False}
            continue
        if relative.startswith(('tmp/', 'runtime/', 'ipc/', 'game-lease/', 'game-root/')):
            continue
        artifacts[relative] = {'size': size, 'sha256': helpers['digest'](path)}
        if relative in excluded:
            continue
        compressed_log = relative == 'client.log' and suite_script.startswith('lab:') and 4 * 1024**2 < size <= 64 * 1024**2
        if compressed_log:
            import gzip
            payload = gzip.compress(path.read_bytes(), compresslevel=1)
        elif size <= 4 * 1024**2:
            payload = path.read_bytes()
        else:
            error = error or 'Presentation evidence exceeds its return bound; retrieve the exact SD2 run'
            continue
        total += len(payload)
        if len(payload) > 4 * 1024**2 or total > 16 * 1024**2:
            error = error or 'Presentation evidence exceeds its return bound; retrieve the exact SD2 run'
            continue
        if compressed_log:
            encodings[relative] = 'gzip'
        returned[relative] = base64.b64encode(payload).decode()
    controller = json.loads((root / 'controller-result.json').read_text()) if (root / 'controller-result.json').is_file() else {}
    if compressed:
        game_image = json.loads((root / 'game-image-result.json').read_text()) if (root / 'game-image-result.json').is_file() else {}
        if controller.get('game_image_clean') is not True or game_image.get('passed') is not True:
            error = error or 'Compressed game image cleanup evidence is missing or incomplete'
    timings = {
        'execute_seconds': time.monotonic() - execution_start,
        'post_launch_evidence_seconds': time.monotonic() - evidence_start,
    }
    result = {'schema': 1, 'passed': status == 0 and error is None and controller.get('passed') is True, 'exit_code': status, 'error': error, 'device_path': str(root), 'artifacts': artifacts, 'returned': returned, 'encodings': encodings, 'foreground_after': final, 'timings': timings, 'scope': 'Window draw/swap/readback and owned runtime only; host checks pixels/driver/logs separately; no physical scanout/input/audio acceptance'}
    helpers['json_file'](root / 'result.json', {key: value for key, value in result.items() if key != 'returned'})
    return result
