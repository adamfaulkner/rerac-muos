"""Actual ARM headless/X11 startup inside the common namespace runtime."""

import json
import os
from pathlib import Path
import subprocess
import sys

from common import REPO, write_json
from bridge import command
from runner import target_environment
sys.path.insert(0, str(REPO / 'crates/rc-engine/handheld'))
import namespaces
import weston


MARKER = 'X11 contract passed: private server protocol 11, map, 64x64 to 128x96 resize, sync, destroy and disconnect'


def scoped_command(binary, bundle, root, arguments):
    argv = command(binary, bundle, root / 'tmp', arguments)
    argv[argv.index(str(root / 'tmp') + ':/tmp')] = '/tmp'
    offset = argv.index('-w')
    argv[offset:offset] = ['-b', f'{root}:/bridge/run', '-b', '/dev/shm', '-b', '/run']
    return argv


def body(request, context):
    root, bundle, binary = [Path(request[key]) for key in ['root', 'bundle', 'client']]
    namespaces.setup_paths(root)
    weston.resources(bundle)
    env = weston.environment('/bridge/runtime')
    env['PROOT_NO_SECCOMP'] = '1'
    argv = scoped_command(bundle / 'wp_weston', bundle, root, ['--backend=headless', '--renderer=noop', '--shell=kiosk-shell.so', '--no-config', '--idle-time=0', '--socket=wayland-rerac', '--xwayland', '--log=/bridge/run/weston.log'])
    seat_arguments = scoped_command(bundle / 'seatd', bundle, root, [])
    write_json(root / 'server-command.json', {'argv': argv, 'seatd_argv': seat_arguments, 'environment': {key: value for key, value in env.items() if key.startswith(('WESTON_', 'XWAYLAND_', 'SEATD_', 'LIBSEAT_')) or key in ['XDG_RUNTIME_DIR', 'LD_LIBRARY_PATH', 'XKB_CONFIG_ROOT']}, 'namespaces': {'before': context['before'], 'after': context['after']}})

    def client(display):
        client_env = {**env, 'DISPLAY': display}
        args = scoped_command(binary, bundle, root, [])
        write_json(root / 'client-command.json', {'argv': args, 'display': display})
        with (root / 'client.log').open('xb') as log:
            process = subprocess.run(args, env=client_env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, timeout=15)
        text = (root / 'client.log').read_text(errors='replace')
        passed = process.returncode == 0 and MARKER in text
        write_json(root / 'protocol.json', {'passed': passed, 'exit_code': process.returncode, 'display': display, 'scope': 'Exact pinned ARM headless/Xwayland and real ARM Xlib client protocol/geometry; no EGL, Mali, input, audio or physical display'})
        return 0 if passed else 1

    return weston.server(argv, env, root, client, context, seat_arguments)


if __name__ == '__main__':
    request = json.loads(Path(sys.argv[1]).read_text())
    sys.exit(namespaces.run(lambda context: body(request, context)))
