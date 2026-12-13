"""PortMaster entry point for the RG40XX H and RG35XX H package."""

import ctypes
import datetime
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

PORT = Path(__file__).absolute().parent
RUNTIME = PORT / 'bridge/runtime'
if any(path.is_symlink() for root in (PORT, RUNTIME) for path in (root, *root.parents)):
    raise SystemExit('ReRAC install folders must be regular directories on the port card.')
# Python is started with -I so neither the working directory nor user-installed
# modules affect a process launched by the muOS foreground supervisor.
sys.path[:0] = [str(PORT), str(RUNTIME)]
import client
from disc_install import Cancelled, InstallError, install, installed, regular, unlinked
from install_screen import Screen


def require_mount(card):
    rows = (line.split() for line in Path('/proc/mounts').read_text().splitlines())
    if not any(row[1] == str(card) and 'rw' in row[3].split(',') for row in rows):
        raise InstallError('The port card is missing or read-only. Reinsert it and restart muOS.')


def file_hash(path):
    with path.open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def require_digest(path, digest, message):
    if not regular(path) or file_hash(path) != digest:
        raise InstallError(message)


def verify_runtime(config):
    require_digest(client.PUBLIC_RUNTIME, config['image_sha256'],
                   'Install Westonpack 0.2 for AArch64 using the PortMaster Runtime Manager, then launch ReRAC again.')
    require_digest(client.PUBLIC_CONTROL / 'mod_muOS.txt', config['module_sha256'],
                   'This PortMaster muOS module is incompatible. See the release guide for the tested version.')
    require_digest(PORT / 'engine/rerac-extract', config['extractor_sha256'],
                   'The disc extractor is missing or damaged. Reinstall rerac.zip with PortMaster.')


def launch_game(data, config, profile, player):
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    root = player / 'sessions' / f'{stamp}-{os.getpid()}'
    root.mkdir(parents=True)
    for directory in ('runtime', 'tmp/.X11-unix', 'ipc'):
        (root / directory).mkdir(parents=True)
    executable = PORT / 'engine/rerac.aarch64'
    seatd = PORT / 'bridge/seatd.aarch64'
    request = {
        'schema': 1, 'kind': 'rerac-owned-presentation-request', 'public_port': True,
        'root': str(root), 'platform_profile': profile, 'interactive': True,
        'graphics': True, 'shell': 'desktop', 'allowed_frontends': ['rerac-launcher'],
        'arguments': ['--data-dir', str(data)], 'game': {'dataset': str(data), 'level': 0},
        'brightness': '2', 'executable': str(executable), 'seatd': str(seatd),
        'module': str(client.PUBLIC_CONTROL / 'mod_muOS.txt'), 'image': str(client.PUBLIC_RUNTIME),
        'egl': '/usr/lib/libEGL.so.1', 'sdl': '/usr/lib/libSDL2-2.0.so.0',
        'sdl_settings': {'SDL_BLITTER_DISABLED': '1', 'SDL_HQ_SCALER': '0', 'SDL_ROTATION': '0'},
        **{key: config[key] for key in ('executable_sha256', 'seatd_sha256', 'module_sha256', 'image_sha256')},
    }
    request_path = root / 'launch-request.json'
    request_path.write_text(json.dumps(request))
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(('LD_', 'PYTHON', 'RC_', 'WGPU_', 'MESA_', 'CRUSTY_', 'SDL_'))}
    env.update(HOME=str(root), TMPDIR=str(root), NO_COLOR='1')
    parent = os.getpid()

    def parent_death():
        if ctypes.CDLL(None).prctl(1, signal.SIGTERM, 0, 0, 0) != 0 or os.getppid() != parent:
            os._exit(125)

    with (root / 'controller.log').open('xb') as log:
        child = subprocess.Popen([sys.executable, '-E', '-s', '-B', str(RUNTIME / 'launch.py'), str(request_path)],
                                 env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                 start_new_session=True, preexec_fn=parent_death)
        handlers = {}

        def forward(signum, _frame):
            if child.poll() is None:
                child.send_signal(signum)

        try:
            for signum in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
                handlers[signum] = signal.signal(signum, forward)
            status = child.wait()
        finally:
            for signum, handler in handlers.items():
                signal.signal(signum, handler)

    with open_owned(player / 'last-game.log') as summary:
        for name in ('controller.log', 'client.log'):
            path = root / name
            if regular(path):
                with path.open('rb') as source:
                    source.seek(max(0, path.stat().st_size - 256 * 1024))
                    shutil.copyfileobj(source, summary)
    result_file = root / 'controller-result.json'
    if regular(result_file):
        result = json.loads(result_file.read_text())
        if result.get('runtime_clean') is True:
            emergency_exit = (root / 'emergency-exit.json').is_file()
            shutil.rmtree(root)
            if emergency_exit and status == 137:
                return 0
    return status


def open_owned(path, *, append=False):
    flags = os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | os.O_CLOEXEC
    flags |= os.O_APPEND if append else os.O_TRUNC
    return os.fdopen(os.open(path, flags, 0o600), 'ab' if append else 'wb', buffering=0)


def run():
    version = Path('/opt/muos/config/system/version').read_text().strip()
    profiles = {
        ('rg40xx-h', '2601.0_JACARANDA'): client.MUOS_PROFILE,
        ('rg40xx-h', '2606.0_ANDROMEDA'): client.MUOS_RG40_ANDROMEDA_PROFILE,
        ('rg35xx-h', '2606.0_ANDROMEDA'): client.MUOS_ANDROMEDA_PROFILE,
    }
    profile = profiles.get((sys.argv[1], version)) if len(sys.argv) == 2 else None
    if profile is None:
        raise InstallError('Use muOS 2601.0 or 2606.0 on RG40XX H, or 2606.0 on RG35XX H.')
    card = client.PUBLIC_CARDS[profile]
    if PORT != card / client.PUBLIC_INSTALL:
        raise InstallError('Reinstall the port on the card selected for this handheld.')
    require_mount(card)
    player = card / 'rerac/player'
    for path in (player, player / 'memcard', player / 'cache', player / 'sessions'):
        if not unlinked(path):
            raise InstallError('The ReRAC player directory contains a symbolic link.')
        path.mkdir(exist_ok=True, parents=True)
    with open_owned(player / 'play.lock', append=True) as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise InstallError('ReRAC is already running or installing.') from None
        config = json.loads((PORT / 'installation.json').read_text())
        verify_runtime(config)
        data = player / client.PUBLIC_DATA
        if not installed(data):
            with open_owned(player / 'install.log') as log, Screen() as screen:
                data = install(PORT / 'engine/rerac-extract', player.parent, data, screen, log)
        require_mount(card)
        if launch_game(data, config, profile, player) != 0:
            raise InstallError('ReRAC could not start. Check rerac/player/last-game.log on the port card.')


def main():
    if ctypes.CDLL(None).prctl(15, b'rerac-launcher', 0, 0, 0) != 0:
        raise SystemExit('Could not register with the muOS frontend')
    try:
        run()
    except Cancelled as error:
        print(error, file=sys.stderr)
    except (InstallError, OSError, ValueError, RuntimeError) as error:
        message = str(error)
        print(message, file=sys.stderr)
        try:
            with Screen() as screen:
                screen.show(message)
                screen.wait()
        except (OSError, RuntimeError) as display_error:
            print(f'Could not open the installer display: {display_error}', file=sys.stderr)
            time.sleep(1)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
