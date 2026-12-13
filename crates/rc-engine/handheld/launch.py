"""Owned presentation controller. The caller verifies SD2 and immutable inputs.

Invoke in a fresh, single-threaded process outside the worker PID namespace.
The controller owns loop/foreground leases; the worker owns every display and
application process inside its disposable namespaces. No shell wrapper runs.
"""

import hashlib
import fcntl
from contextlib import nullcontext
import json
import os
from pathlib import Path
import resource
import re
import signal
import stat
import subprocess
import sys
import time

import client
import framebuffer
import foreground
import namespaces
import squashfs
import weston
import memory


KIND = 'rerac-owned-presentation-request'
PAN_LIBRARY = Path(__file__).parent / 'compat/libfb-pan.so'


def use_framebuffer_pacing(request):
    settings = request.get('sdl_settings') or {}
    return (request.get('game') is not None and request.get('platform_profile') in client.MUOS_GILRS_MAPPINGS
            and settings.get('SDL_BLITTER_DISABLED') == '1' and settings.get('SDL_ROTATION') == '0'
            and PAN_LIBRARY.is_file() and not PAN_LIBRARY.is_symlink())


def record(path, value):
    with path.open('x') as output:
        json.dump(value, output)


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def regular(path, expected, *, verify_content=True):
    path = Path(path)
    if (not isinstance(expected, str) or not re.fullmatch(r'[0-9a-f]{64}', expected)
            or not path.is_absolute() or any(part.is_symlink() for part in [path, *path.parents])
            or not stat.S_ISREG(path.stat().st_mode) or verify_content and digest(path) != expected):
        raise ValueError('Presentation input differs or has an unsafe path: ' + str(path))
    return path


def validate(request):
    if request.get('kind') != KIND or request.get('schema') != 1 or type(request.get('graphics')) is not bool or not isinstance(request.get('arguments'), list) or len(request['arguments']) > 64 or not all(isinstance(arg, str) and len(arg) <= 4096 and '\0' not in arg for arg in request['arguments']):
        raise ValueError('Invalid owned presentation request')
    reuse = request.get('reuse_recorded_inputs', False)
    if type(reuse) is not bool or reuse and request.get('game') is None:
        raise ValueError('Recorded input reuse requires a game request')
    interactive = request.get('interactive', False)
    if type(interactive) is not bool:
        raise ValueError('Invalid interactive mode')
    public = request.get('public_port', False)
    if type(public) is not bool or public and (not interactive or reuse or request.get('platform_profile') not in client.PUBLIC_CARDS):
        raise ValueError('The public port requires the supported interactive muOS profile and verified inputs')
    maximum_deadline = 300 if request.get('game') is not None else 120
    if isinstance(request.get('game'), dict) and 'performance' in request['game']:
        maximum_deadline += client.validate_performance(request['game']['performance'])['seconds']
    if not interactive and (type(request.get('deadline')) is not int or not 1 <= request['deadline'] <= maximum_deadline):
        raise ValueError('Presentation deadline must be bounded')
    if request.get('shell', 'kiosk') not in ('kiosk', 'desktop'):
        raise ValueError('Unsupported pinned Weston shell')
    if request.get('namespace_mode') not in (None, *namespaces.MODES):
        raise ValueError('Unsupported owned namespace mode')
    client.platform_environment(request.get('platform_profile'))
    if request.get('memory_limit_bytes') is not None and not memory.valid_limit(request['memory_limit_bytes']):
        raise ValueError('Presentation memory limit must be page aligned and between 16 and 650 MiB')
    root = Path(request['root'])
    if not root.is_absolute() or not root.is_dir() or any(path.is_symlink() for path in [root, *root.parents]):
        raise ValueError('Presentation root must be an existing owned absolute directory')
    port_profile = request.get('platform_profile') if interactive else None
    port = client.PUBLIC_CARDS[port_profile] / 'rerac/player' if public else client.PORT_ROOTS[port_profile or client.MUOS_PROFILE]
    if interactive and (root.parent != port / 'sessions'
                        or not re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-[0-9]+', root.name)
                        or request.get('brightness') not in ('0', '1', '2')
                        or request.get('game') is None or not (reuse or public)):
        raise ValueError('Interactive sessions require the installed port and recorded inputs')
    if request.get('game') is not None:
        if not request['graphics'] or request.get('shell') != 'desktop' or (not interactive and request.get('memory_limit_bytes') is None):
            raise ValueError('Game capture requires graphics, desktop shell and a memory ceiling')
        client.validate_game(request['game'], root, request['arguments'], port_profile=port_profile, public=public)
    training = request.get('game', {}).get('performance', {}).get('pgo_training') is True if isinstance(request.get('game'), dict) else False
    directory = request.get('pgo_directory')
    if training:
        expected = Path('/run') / ('rerac-pgo-' + root.name)
        if directory != str(expected) or expected.is_symlink() or not expected.is_dir() or expected.stat().st_uid != os.getuid() or stat.S_IMODE(expected.stat().st_mode) != 0o700:
            raise ValueError('PGO capture requires its exact owned tmpfs directory')
    elif directory is not None:
        raise ValueError('PGO capture directory requires typed training')
    if not isinstance(request.get('allowed_frontends'), list) or not 1 <= len(request['allowed_frontends']) <= 16 or not all(isinstance(value, str) and value for value in request['allowed_frontends']):
        raise ValueError('Explicit frontend allowances are required')
    image = regular(request['image'], request['image_sha256'], verify_content=not reuse)
    expected_image = client.PUBLIC_RUNTIME if public else port / 'runtime.squashfs'
    if (public and image != expected_image) or (image.parent != root and not (interactive and image == expected_image)):
        raise ValueError('Runtime image must be the unique copy directly in the owned run')
    if public:
        install = client.PUBLIC_CARDS[port_profile] / client.PUBLIC_INSTALL
        expected = {'executable': install / 'engine/rerac.aarch64',
                    'seatd': install / 'bridge/seatd.aarch64',
                    'module': client.PUBLIC_CONTROL / 'mod_muOS.txt'}
        if any(Path(request[key]) != path for key, path in expected.items()):
            raise ValueError('The public port requires installed engine, bridge and PortMaster paths')
    for key in ['executable', 'seatd', 'module']:
        path = regular(request[key], request[key + '_sha256'], verify_content=not (reuse and key == 'executable'))
        if key != 'module' and not os.access(path, os.X_OK):
            raise ValueError('Presentation input is not executable: ' + key)
    if request['graphics']:
        # Validate the same explicit library paths/settings before OS writes.
        # The mounted bundle is checked in the worker after its read-only mount.
        if not all(Path(request[key]).is_absolute() and Path(request[key]).is_file() for key in ['egl', 'sdl']):
            raise ValueError('Missing absolute OS EGL/SDL input paths')
    for name in ['runtime', 'tmp', 'tmp/.X11-unix', 'ipc']:
        path = root / name
        if path.is_symlink() or not path.is_dir() or any(path.iterdir()):
            # tmp contains the required empty .X11-unix directory.
            if name != 'tmp' or path.is_symlink() or not path.is_dir() or {p.name for p in path.iterdir()} != {'.X11-unix'}:
                raise ValueError('Expected prepared empty presentation directory: ' + name)
    return root


def parent_death(parent):
    available = namespaces.identity()
    namespaces.Linux().prctl(1, signal.SIGKILL if available['pid'] and available['ipc'] else signal.SIGTERM)
    if os.getppid() != parent:
        os._exit(125)


class EmergencyKeys:
    """Observe Menu and Start on the built-in pad without grabbing input."""

    CODES = {
        client.MUOS_PROFILE: (312, 311),  # Jacaranda raw pad
        **{profile: (316, 315) for profile in client.MUOS_ANDROMEDA_PRODUCTS},  # BTN_MODE and BTN_START
    }

    def __init__(self, profile):
        self.menu, self.start = self.CODES[profile]
        devices = [p for p in Path('/sys/class/input').glob('event*')
                   if (p / 'device/name').read_text().strip() == 'muOS-Keys']
        if profile in client.MUOS_ANDROMEDA_PRODUCTS:
            # muinput hides the raw H700 node but its sysfs entry can remain.
            devices = [p for p in devices if all(
                (p / 'device/id' / key).read_text().strip() == value
                for key, value in [('bustype', '0006'), ('vendor', '756d'),
                                   ('product', client.MUOS_ANDROMEDA_PRODUCTS[profile])])]
        if len(devices) != 1:
            raise RuntimeError('Emergency exit requires the built-in muOS-Keys controller')
        self.fd = os.open('/dev/input/' + devices[0].name,
                          os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC | os.O_NOFOLLOW)
        self.armed = False
        self.requested = False

    def pressed(self):
        held = bytearray(96)
        # EVIOCGKEY: snapshot avoids stale events and SYN_DROPPED recovery.
        fcntl.ioctl(self.fd, 0x80000000 | (len(held) << 16) | (ord('E') << 8) | 0x18, held, True)
        menu = bool(held[self.menu // 8] & (1 << (self.menu % 8)))
        start = bool(held[self.start // 8] & (1 << (self.start % 8)))
        # Do not inherit a launch chord held before the supervisor was ready.
        if not menu and not start:
            self.armed = True
        return self.armed and menu and start

    def close(self):
        os.close(self.fd)


def kill_application(process, timeout=2):
    """Kill our unreaped session leader/group; never signal a discovered PID.

    The worker is single-threaded and is the only reaper, so the child PID/group
    cannot be reused between poll and killpg. Keep the worker/guardian alive.
    """
    if process.poll() is not None:
        return process.returncode
    try:
        os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    # A kernel-uninterruptible child may survive SIGKILL. Report, never hang.
    return process.wait(timeout=timeout)


def wait_application(process, keys, root):
    if keys is None:
        return process.wait()
    while process.poll() is None:
        if keys.pressed():
            # Write the receipt AFTER kill: SD-card I/O must not delay the signal.
            keys.requested = True
            failure = None
            try:
                return kill_application(process)
            except BaseException as error:
                failure = type(error).__name__ + ': ' + str(error)
                raise
            finally:
                record(root / 'emergency-exit.json', {'requested_signal': 'SIGKILL', 'pid': process.pid,
                       'exit_code': process.returncode, 'error': failure,
                       'scope': 'owned application process group'})
        time.sleep(0.02)
    return process.returncode


def stop_owned(child, *, grace):
    if child is None or child.poll() is not None:
        return False
    try:
        # Signal the leader first: the worker parent forwards to its PID-1.
        # A group TERM would deliver a second signal while PID-1 is unwinding
        # application/display cleanup and can interrupt those finally blocks.
        os.kill(child.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        child.wait(timeout=grace)
        return False
    except subprocess.TimeoutExpired:
        kill_application(child)
        return True


def mount_fixed_tie_diagnostic(request, root, context):
    """Hide only fixed-tie rasterization in this worker's private mount view."""
    performance = (request.get('game') or {}).get('performance', {})
    early = performance.get('suppress_tie_vertices') is True
    bank_free = performance.get('approx_tie_fog') is True
    position_only = performance.get('position_only_tie') is True
    clip_depth = performance.get('clip_tie_depth') is True
    fixed_mip = performance.get('fixed_tie_mip') is True
    if not early and not bank_free and not position_only and not clip_depth and not fixed_mip and not performance.get('suppress_tie_raster'):
        return None
    namespaces.require_worker(context)
    executable = Path(request['executable'])
    if not re.fullmatch(r'/mnt/sdcard/rerac/lab/releases/sha256-[a-f0-9]{64}/rerac\.aarch64', str(executable)):
        raise ValueError('Fixed-tie diagnostic requires an uncompressed SD2 game release')
    target = executable.parent / 'assets/shaders/tie.wgsl'
    if any(path.is_symlink() for path in [target, *target.parents]) or not target.is_file():
        raise ValueError('Fixed-tie shader target must be an existing regular release asset')
    with target.open('rb') as source_file:
        original = source_file.read(128 * 1024 + 1)
    modified = client.suppress_fixed_tie_raster(original, early=early, bank_free=bank_free, position_only=position_only, clip_depth=clip_depth, fixed_mip=fixed_mip)
    source = Path(root) / 'ipc/fixed-tie-diagnostic.wgsl'
    with source.open('xb') as output:
        output.write(modified)
    source.chmod(0o400)
    linux = namespaces.Linux()
    linux.mount(source, target, flags=namespaces.BIND)
    linux.mount(None, target, flags=namespaces.BIND | namespaces.REMOUNT | namespaces.RDONLY | namespaces.NOSUID | namespaces.NODEV | namespaces.NOEXEC)
    if not os.statvfs(target).f_flag & os.ST_RDONLY:
        raise RuntimeError('Fixed-tie shader overlay is not read-only')
    kind = 'fixed-tie-fixed-mip' if fixed_mip else 'fixed-tie-clip-depth' if clip_depth else 'fixed-tie-position-only' if position_only else 'fixed-tie-bank-free-fog' if bank_free else 'fixed-tie-vertex-suppression' if early else 'fixed-tie-raster-suppression'
    return {'kind': kind, 'target': str(target),
            'original_sha256': hashlib.sha256(original).hexdigest(),
            'override_sha256': hashlib.sha256(modified).hexdigest(),
            'storage': 'private-ipc-tmpfs', 'read_only': True}


def worker(request, device, memory_directory=None):
    print('owned worker: runtime entry', file=sys.stderr, flush=True)
    root = Path(request['root'])
    if (request.get('memory_limit_bytes') is None) != (memory_directory is None):
        raise ValueError('Memory descriptor and bounded request must be supplied together')

    def body(context):
        namespaces.require_worker(context)
        if memory_directory is not None:
            memory_lease = json.loads((root / 'memory-lease.json').read_text())
            if memory_lease.get('limit_bytes') != request['memory_limit_bytes']:
                raise ValueError('Worker memory lease differs from its request')
            record(root / 'memory-joined.json', memory.join_current_process(memory_directory, memory_lease))
        bundle = root / 'runtime'
        lease = json.loads((root / 'loop-lease.json').read_text())
        squashfs.mount_runtime(device, bundle, context, lease)
        pgo_fd = None
        if request.get('pgo_directory') is not None:
            pgo_fd = os.open(request['pgo_directory'], os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
        try:
            paths = namespaces.setup_paths(root, loader_tmp=request['graphics'])
            if pgo_fd is not None:
                target = Path('/tmp/rr-pgo')
                target.mkdir(mode=0o700)
                linux = namespaces.Linux()
                linux.mount('/proc/self/fd/' + str(pgo_fd), target, flags=namespaces.BIND)
                linux.mount(None, target, flags=namespaces.BIND | namespaces.REMOUNT | namespaces.NOSUID | namespaces.NODEV | namespaces.NOEXEC)
        finally:
            if pgo_fd is not None:
                os.close(pgo_fd)
        interactive = request.get('interactive', False)
        port_profile = request.get('platform_profile') if interactive else None
        public = request.get('public_port', False)
        dataset = client.mount_game(request['game'], root, request['arguments'], context, port_profile=port_profile, public=public) if request.get('game') is not None else None
        shader_override = mount_fixed_tie_diagnostic(request, root, context)
        weston.resources(bundle)
        shell = request.get('shell', 'kiosk')
        env = weston.environment(bundle, temporary=paths['temporary'], shell=shell)
        os.chdir(bundle)
        argv = [str(bundle / 'wp_weston'), '--backend=headless', '--renderer=noop', '--shell=' + shell + '-shell.so', '--no-config', '--idle-time=0', '--socket=wayland-rerac', '--xwayland', '--log=' + str(root / 'weston.log')]
        record(root / 'namespace.json', {**namespaces.scope_record(context), 'paths': paths, 'runtime_read_only': bool(os.statvfs(bundle).f_flag & os.ST_RDONLY), 'dataset': dataset, 'shader_override': shader_override})
        record(root / 'server-command.json', {'argv': argv, 'seatd': request['seatd'], 'shell': shell})

        def application(display):
            cleanup_library = Path(__file__).parent / 'compat/libcrusty-cleanup.so'
            application_env = client.environment(bundle, display, request['egl'], request['sdl'], sdl_settings=request.get('sdl_settings'), cleanup_library=cleanup_library if cleanup_library.is_file() else None, platform_profile=request.get('platform_profile')) if request['graphics'] else {**env, 'DISPLAY': display, **client.platform_environment(request.get('platform_profile'))}
            if os.environ.get('RC_INTERNAL_FB_PACING') == '1':
                if not use_framebuffer_pacing(request) or not cleanup_library.is_file():
                    raise RuntimeError('Framebuffer pacing requires the owned EGL cleanup runtime')
                application_env['LD_PRELOAD'] = str(PAN_LIBRARY.resolve()) + ':' + application_env['LD_PRELOAD']
            if dataset is not None:
                application_env.update(client.play_environment(request['game'], root, request['brightness'], port_profile, public=public) if interactive else client.game_environment(request['game'], root))
            if request.get('pgo_directory') is not None:
                application_env['LLVM_PROFILE_FILE'] = '/tmp/rr-pgo/game.profraw'
            arguments = [request['executable'], *request['arguments']]
            process, status, error = None, None, None
            keys = None
            try:
                profile = request.get('platform_profile')
                if interactive and profile in EmergencyKeys.CODES:
                    keys = EmergencyKeys(profile)
                    # The Andromeda build keeps Start + Select as its save-aware fallback.
                    application_env['RC_HANDHELD_EXIT_CHORD'] = (
                        'fallback' if public or profile == client.MUOS_ANDROMEDA_PROFILE else '0')
                record(root / 'client-command.json', {'argv': arguments, 'display': display, 'graphics': request['graphics'], 'environment': {key: value for key, value in application_env.items() if key.startswith(('RC_', 'WGPU_', 'CRUSTY_', 'SDL_', 'XDG_', 'PIPEWIRE_')) or key in ['HOME', 'TMPDIR', 'LD_LIBRARY_PATH', 'LD_PRELOAD', 'DISPLAY', 'WAYLAND_DISPLAY', 'LC_ALL', 'XLOCALEDIR', 'RUST_LOG']}})
                with (root / 'client.log').open('xb') as log:
                    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
                    process = subprocess.Popen(arguments, env=application_env, cwd=root / 'tmp', stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
                    record(root / 'client-process.json', {'pid': process.pid, 'argv': arguments})
                    status = wait_application(process, keys, root)
                    if request.get('pgo_directory') is not None and status == 0:
                        profile = Path('/tmp/rr-pgo/game.profraw')
                        if profile.is_symlink() or not profile.is_file() or profile.stat().st_size == 0:
                            raise RuntimeError('PGO game exited without a complete profile')
                        record(root / 'pgo-ready.json', {'profile': request['pgo_directory'] + '/game.profraw', 'size': profile.stat().st_size, 'exit_code': status})
            except BaseException as failure:
                error = type(failure).__name__ + ': ' + str(failure)
                raise
            finally:
                if keys is not None:
                    keys.close()
                emergency = keys is not None and keys.requested
                forced = True if emergency else stop_owned(process, grace=2)
                record(root / 'client-exit.json', {'exit_code': process.returncode if process is not None else None, 'forced': forced, 'error': error,
                       'emergency_exit': (root / 'emergency-exit.json').is_file()})
            return status if status >= 0 else 128 - status

        return weston.server(argv, env, root, application, context, [request['seatd']])

    return namespaces.run(body, mode=request.get('namespace_mode'))


def supervise(request, request_path):
    if os.getpid() == 1:
        raise RuntimeError('Presentation controller must run outside the disposable PID namespace')
    root = validate(request)
    child, loop, budget, status, error, forced, timed_out = None, None, None, None, None, False, False
    previous = {}

    def interrupted(_signum, _frame):
        raise KeyboardInterrupt

    for signum in [signal.SIGTERM, signal.SIGINT, signal.SIGHUP]:
        previous[signum] = signal.signal(signum, interrupted)
    try:
        with (memory.MemoryLease(root, request['memory_limit_bytes']) if request.get('memory_limit_bytes') is not None else nullcontext()) as budget, squashfs.LoopLease(request['image'], request['image_sha256'], root, verify_content=not request.get('reuse_recorded_inputs', False), shared_port_runtime=request.get('interactive', False)) as loop:
            pacing = framebuffer.four_buffers() if use_framebuffer_pacing(request) else nullcontext(False)
            with foreground.ForegroundLease(request['module'], request['module_sha256'], request['executable'], root, request['allowed_frontends']), pacing as paced:
                registered = {}
                for path in foreground.FILES:
                    if path.exists():
                        fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
                        try:
                            value = os.pread(fd, 4097, 0)
                        finally:
                            os.close(fd)
                        if value != Path(request['executable']).name.encode():
                            raise RuntimeError('Foreground changed before worker launch')
                        registered[str(path)] = value.hex()
                captured = json.loads((root / 'foreground-lease.json').read_text())['states']
                if set(registered) != {state['path'] for state in captured}:
                    raise RuntimeError('Foreground field set changed before worker launch')
                record(root / 'foreground-registered.json', registered)
                parent = os.getpid()
                argv = [sys.executable, '-B', str(Path(__file__).resolve()), '--worker', str(request_path), loop.device]
                if budget is not None:
                    argv.append(str(budget.directory))
                with (root / 'worker.log').open('xb') as log:
                    env = {key: value for key, value in os.environ.items() if not key.startswith(('LD_', 'PYTHON', 'RC_', 'WGPU_', 'MESA_', 'CRUSTY_', 'SDL_'))}
                    env.update(RC_SETTINGS_FILE='0', RC_SAVE_DIR='0', RC_CACHE='0', RC_AUDIO='0')
                    if paced:
                        env['RC_INTERNAL_FB_PACING'] = '1'
                    child = subprocess.Popen(argv, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True, pass_fds=(budget.directory,) if budget is not None else (), preexec_fn=lambda: parent_death(parent))
                    record(root / 'worker-process.json', {'pid': child.pid, 'argv': argv})
                    try:
                        status = child.wait(timeout=None if request.get('interactive') else request['deadline'])
                    finally:
                        # App (2 s), Weston (2 s), seatd (2 s), namespace reaping
                        # and filesystem work must finish before this deadline.
                        forced = stop_owned(child, grace=15)
    except subprocess.TimeoutExpired:
        error, timed_out, status = 'Presentation worker deadline exceeded', True, 124
    except KeyboardInterrupt:
        error, status = 'Presentation controller interrupted', 130
    except BaseException as failure:
        error, status = type(failure).__name__ + ': ' + str(failure), 1
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)
    reports = {}
    for name in ['client-exit', 'server-exit', 'seatd-exit', 'foreground-cleanup']:
        path = root / (name + '.json')
        reports[name] = json.loads(path.read_text()) if path.is_file() else {}
    loop_cleanup = json.loads(loop.cleanup_path.read_text()) if loop is not None and loop.cleanup_path is not None and loop.cleanup_path.is_file() else {}
    namespace_path = root / 'namespace.json'
    scope = json.loads(namespace_path.read_text()) if namespace_path.is_file() else {}
    memory_path = root / 'memory-cleanup.json'
    memory_cleanup = json.loads(memory_path.read_text()) if memory_path.is_file() else {}
    memory_clean = request.get('memory_limit_bytes') is None or (memory_cleanup.get('released') is True and memory_cleanup.get('error') is None and memory_cleanup.get('final', {}).get('processes') == [] and memory_cleanup.get('parent_controls_before') == memory_cleanup.get('parent_controls_after'))
    clean = not forced and all(reports[name].get('exit_code') == 0 and reports[name].get('forced') is False for name in ['server-exit', 'seatd-exit']) and reports['foreground-cleanup'].get('cleanup_complete') is True and reports['foreground-cleanup'].get('error') is None and scope.get('runtime_read_only') is True and namespaces.valid_scope(scope) and loop_cleanup.get('released') is True and loop_cleanup.get('error') is None and loop_cleanup.get('owned_when_closing') is True
    clean = clean and memory_clean
    application_status = reports['client-exit'].get('exit_code')
    normalized_status = application_status if isinstance(application_status, int) and application_status >= 0 else 128 - application_status if isinstance(application_status, int) else None
    if not error and (not clean or normalized_status != status or reports['client-exit'].get('error') is not None):
        error, status = 'Incomplete or inconsistent owned runtime cleanup/application status', 1
    record(root / 'controller-result.json', {'schema': 1, 'passed': status == 0 and error is None and clean, 'exit_code': status, 'application_exit_code': application_status, 'worker_exit_code': child.returncode if child is not None else None, 'error': error, 'timed_out': timed_out, 'forced': forced, 'runtime_clean': clean, 'memory_limited': request.get('memory_limit_bytes') is not None, 'memory_clean': memory_clean, 'scope': 'Owned runtime and application lifecycle; application output, GPU identity and physical presentation require independent checks'})
    return status if isinstance(status, int) and 0 <= status <= 255 else 1


if __name__ == '__main__':
    if len(sys.argv) in (4, 5) and sys.argv[1] == '--worker':
        request = json.loads(Path(sys.argv[2]).read_text())
        sys.exit(worker(request, sys.argv[3], int(sys.argv[4]) if len(sys.argv) == 5 else None))
    if len(sys.argv) != 2:
        raise ValueError('Usage: launch.py OWNED_REQUEST.json')
    path = Path(sys.argv[1]).resolve(strict=True)
    request = json.loads(path.read_text())
    sys.exit(supervise(request, path))
