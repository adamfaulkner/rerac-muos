"""Interactive muOS entry for the private Ports installation."""

import ctypes
import datetime
import fcntl
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys

PORT = Path('/mnt/sdcard/rerac/port')
ANDROMEDA_PORT = Path('/mnt/mmc/ports/rerac')
if Path(__file__).parent == ANDROMEDA_PORT:
    PORT = ANDROMEDA_PORT


def play_game(game):
    # The installed controller expects the existing capture envelope. The
    # planet flag lets it locate its meshoptimizer library. Play settings live
    # in the engine's Ports preset.
    return {**game, 'level': 0, 'performance': {
        'seconds': 10, 'height': 480, 'aa': 'off', 'shadows': False,
        'threads': 1, 'tie_cap_planets': True,
    }}


def main():
    # Check the expected card before creating files in its mount directory.
    card = PORT.parents[1]
    mounts = [line.split() for line in Path('/proc/mounts').read_text().splitlines()]
    if not any(row[1] == str(card) and 'rw' in row[3].split(',') for row in mounts):
        raise RuntimeError(f'The ReRAC card at {card} is not mounted read/write')
    protected = [PORT, *PORT.parents, PORT / 'play.lock', PORT / 'memcard', PORT / 'sessions',
                 PORT / 'installation.json', PORT / 'runtime.squashfs',
                 PORT / 'last-controller.log', PORT / 'last-game.log']
    if any(path.is_symlink() for path in protected):
        raise ValueError('ReRAC paths must not be symbolic links')
    for name in ('memcard', 'sessions'):
        path = PORT / name
        if path.exists() and not path.is_dir():
            raise ValueError(f'{path} is not a directory')
    os.chdir(PORT)
    lock = (PORT / 'play.lock').open('a')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if ctypes.CDLL(None).prctl(15, b'rerac-launcher', 0, 0, 0) != 0:
        raise OSError('Could not set the muOS application name')

    config = json.loads((PORT / 'installation.json').read_text())
    if PORT == ANDROMEDA_PORT and not (PORT / 'gamedata/boot/SCUS_971.99').is_file():
        raise RuntimeError(f'Copy the extracted SCUS-97199 disc data into {PORT / "gamedata"}')
    (PORT / 'memcard').mkdir(exist_ok=True)
    sessions = PORT / 'sessions'
    sessions.mkdir(exist_ok=True)
    name = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ-') + str(os.getpid())
    root = sessions / name
    root.mkdir()
    for name in ('runtime', 'tmp/.X11-unix', 'ipc'):
        (root / name).mkdir(parents=True)
    request = dict(config['request'])
    request.update(root=str(root), interactive=True, brightness='2',
                   game=play_game(request['game']),
                   sdl_settings={'SDL_BLITTER_DISABLED': '1', 'SDL_HQ_SCALER': '0', 'SDL_ROTATION': '0'},
                   image=str(PORT / 'runtime.squashfs'), reuse_recorded_inputs=True,
                   memory_limit_bytes=None)
    (root / 'launch-request.json').write_text(json.dumps(request))
    controller = Path(config['controller'])
    env = {key: value for key, value in os.environ.items()
           if not key.startswith(('LD_', 'PYTHON', 'RC_', 'WGPU_', 'MESA_', 'CRUSTY_', 'SDL_'))}
    env.update(HOME=str(root), TMPDIR=str(root), NO_COLOR='1')
    with (root / 'controller.log').open('x') as log:
        parent = os.getpid()
        def parent_death():
            if ctypes.CDLL(None).prctl(1, signal.SIGTERM, 0, 0, 0) != 0 or os.getppid() != parent:
                os._exit(125)
        child = subprocess.Popen([sys.executable, '-B', str(controller), str(root / 'launch-request.json')],
                                 env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                 start_new_session=True, preexec_fn=parent_death)
        def forward(signum, _frame):
            if child.poll() is None:
                os.killpg(child.pid, signum)
        for signum in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(signum, forward)
        status = child.wait()
    # Successful sessions have no remaining owned mounts or processes. Keep a
    # small recent log, but do not accumulate a directory of per-run caches.
    result_path = root / 'controller-result.json'
    if result_path.is_file():
        result = json.loads(result_path.read_text())
        if result.get('runtime_clean') is True and result.get('forced') is False:
            for source, target in ((root / 'controller.log', PORT / 'last-controller.log'),
                                   (root / 'client.log', PORT / 'last-game.log')):
                if source.is_file():
                    with source.open('rb') as f:
                        f.seek(max(0, source.stat().st_size - 512 * 1024))
                        target.write_bytes(f.read())
            shutil.rmtree(root)
    return status


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as error:
        print('ReRAC could not start:', error, file=sys.stderr)
        sys.exit(1)
