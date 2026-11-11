"""Interactive muOS entry for the private SD2 installation."""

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


def main():
    # Never create a directory on SD1 if SD2 is missing.
    mounts = [line.split() for line in Path('/proc/mounts').read_text().splitlines()]
    if not any(row[1] == '/mnt/sdcard' and 'rw' in row[3].split(',') for row in mounts):
        raise RuntimeError('SD2 is not mounted read/write at /mnt/sdcard')
    protected = [PORT, *PORT.parents, PORT / 'play.lock', PORT / 'settings.toml',
                 PORT / 'memcard', PORT / 'sessions', PORT / 'brightness.txt',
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
    settings = PORT / 'settings.toml'
    # Exclusive creation preserves a player's existing preferences.
    try:
        with settings.open('x') as output:
            output.write('resolution = window\naspect = 4:3\nfullscreen = 1\nanti_aliasing = off\ndetail = reduced\ntextures = original\n')
    except FileExistsError:
        pass
    (PORT / 'memcard').mkdir(exist_ok=True)
    sessions = PORT / 'sessions'
    sessions.mkdir(exist_ok=True)
    name = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ-') + str(os.getpid())
    root = sessions / name
    root.mkdir()
    for name in ('runtime', 'tmp/.X11-unix', 'ipc'):
        (root / name).mkdir(parents=True)
    brightness_file = PORT / 'brightness.txt'
    brightness = brightness_file.read_text().strip() if brightness_file.exists() else '1'
    if brightness not in ('0', '1', '2'):
        raise ValueError('brightness.txt must contain 0, 1, or 2')
    request = dict(config['request'])
    request.update(root=str(root), interactive=True, brightness=brightness,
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
