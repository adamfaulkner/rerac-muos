"""Own a private native Xwayland server beneath the validation Wayland output."""

import json
import errno
import os
from pathlib import Path
import re
import select
import signal
import socket
import subprocess
import sys
import time

from common import REPO, write_json
sys.path.insert(0, str(REPO / 'crates/rc-engine/handheld'))
from namespaces import Linux


def interrupted(_signum, _frame):
    raise KeyboardInterrupt


def run(root, fault, software, surface=False):
    for signum in [signal.SIGTERM, signal.SIGINT, signal.SIGHUP]:
        signal.signal(signum, interrupted)
    reader, writer = os.pipe2(os.O_CLOEXEC)
    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    # The dev container deliberately mounts its host X11 directory read-only.
    # Supply a real, exclusively bound abstract socket; no shared filesystem
    # socket or host display is opened or modified by this server.
    for _ in range(32):
        display = 10000 + int.from_bytes(os.urandom(2), 'little') % 50000
        try:
            listener.bind('\0/tmp/.X11-unix/X' + str(display))
            break
        except OSError as error:
            if error.errno != errno.EADDRINUSE:
                raise
    else:
        raise RuntimeError('No owned abstract X11 socket available')
    listener.listen(8)
    graphics = ['-shm', '-extension', 'GLX'] if software else ['-glamor', 'es']
    argv = ['Xwayland', ':' + str(display), '-geometry', '640x480', *graphics, '-nolisten', 'tcp', '-nolisten', 'unix', '-nolisten', 'local', '-listenfd', str(listener.fileno()), '-terminate', '-displayfd', str(writer)]
    write_json(root / 'x11-command.json', {'argv': argv, 'scope': 'Owned rootful Xwayland on private native Wayland output; no host desktop or target runtime'})
    parent = os.getpid()

    def parent_death():
        Linux().prctl(1, signal.SIGKILL)
        if os.getppid() != parent:
            os._exit(125)

    with (root / 'x11.log').open('xb') as log:
        server = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True, pass_fds=(writer, listener.fileno()), preexec_fn=parent_death)
        os.close(writer)
        forced = False
        client_code = None
        try:
            deadline, value = time.monotonic() + 10, b''
            while b'\n' not in value and time.monotonic() < deadline:
                if server.poll() is not None:
                    raise RuntimeError('Private Xwayland exited before readiness')
                if select.select([reader], [], [], 0.05)[0]:
                    data = os.read(reader, 32)
                    if not data:
                        raise RuntimeError('Private Xwayland closed its readiness pipe')
                    value += data
            if not re.fullmatch(rb'[0-9]{1,5}\n', value) or int(value) != display:
                raise RuntimeError('No valid private X11 display readiness')
            env = {**os.environ, 'DISPLAY': ':' + value.decode().strip()}
            # Keep Wayland for Xwayland's parent only. The application must
            # exercise X11 even when winit also has Wayland compiled in.
            env.pop('WAYLAND_DISPLAY', None)
            env.pop('WAYLAND_SOCKET', None)
            if surface:
                client = [str(root / 'candidate/surface-probe'), '--report', str(root / 'surface-report.json'), '--x11']
            else:
                client = [str(root / 'candidate/egl-probe'), '--report', str(root / 'egl-report.json'), '--readback', str(root / 'egl-readback.rgba')]
            if fault:
                client.append('--invalid-shader')
            write_json(root / 'client-command.json', {'argv': client, 'display': env['DISPLAY']})
            with (root / 'client.log').open('xb') as output:
                child = subprocess.Popen(client, env=env, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT)
                try:
                    client_code = child.wait(timeout=40 if surface else 25)
                finally:
                    if child.poll() is None:
                        child.kill()
                        child.wait()
            # -terminate makes normal/failed client disconnect a clean server
            # shutdown, with no process-name kills or suppressed exit status.
            server.wait(timeout=5)
        finally:
            os.close(reader)
            if server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()
                    forced = True
            write_json(root / 'x11-exit.json', {'exit_code': server.returncode, 'forced': forced, 'client_exit_code': client_code})
            listener.close()
    if server.returncode or forced:
        raise RuntimeError('Private Xwayland did not exit cleanly')
    return client_code


if __name__ == '__main__':
    sys.exit(run(Path(sys.argv[1]), '--fault' in sys.argv[2:], '--software' in sys.argv[2:], '--surface' in sys.argv[2:]))
