"""Actual namespace self-test worker. No firmware, GPU, input or audio access."""

import json
import os
from pathlib import Path
import socket
import signal
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'crates/rc-engine/handheld'))
import namespaces


def body(request, context):
    root = Path(request['root'])
    paths = namespaces.setup_paths(root)
    assert not Path('/tmp/' + request['sentinel']).exists(), 'Original /tmp leaked into child view'
    # The same abstract socket name is held by the parent. A private network
    # namespace must permit a distinct binding without disturbing that socket.
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as abstract:
        abstract.bind('\0' + request['abstract'])
        abstract.listen(1)
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as unix:
        unix.bind('/tmp/.X11-unix/X42')
        unix.listen(1)
    Path('/tmp/payload.bin').write_bytes(b'ordinary temporary payload stays on the run disk')
    detached = os.fork()
    if detached == 0:
        os.setsid()
        for signum in [signal.SIGTERM, signal.SIGINT, signal.SIGHUP]:
            signal.signal(signum, signal.SIG_DFL)
        outer_pid = int(os.readlink('self', dir_fd=context['outer_proc']))
        fd = os.open('self/stat', os.O_RDONLY, dir_fd=context['outer_proc'])
        with os.fdopen(fd) as source:
            start = source.read().split(') ', 1)[1].split()[19]
        with (root / 'detached.json').open('x') as output:
            json.dump({'pid': outer_pid, 'start_time': start}, output)
        time.sleep(60)
        os._exit(0)
    deadline = time.monotonic() + 2
    while not (root / 'detached.json').exists():
        if time.monotonic() > deadline:
            raise RuntimeError('Detached-child receipt deadline exceeded')
        time.sleep(0.01)
    with (root / 'scope.json').open('x') as output:
        outer_pid = int(os.readlink('self', dir_fd=context['outer_proc']))
        fd = os.open('self/stat', os.O_RDONLY, dir_fd=context['outer_proc'])
        with os.fdopen(fd) as source:
            start = source.read().split(') ', 1)[1].split()[19]
        json.dump({'pid': os.getpid(), 'outer_pid': outer_pid, 'start_time': start, 'namespaces': {'before': context['before'], 'after': context['after']}, 'paths': paths}, output)
    mode = request['mode']
    if mode == 'exec-error':
        subprocess.Popen(['/rerac-no-such-executable'])
    if mode in ['term', 'kill', 'deadline']:
        time.sleep(60)
    return 7 if mode == 'status7' else 0


if __name__ == '__main__':
    request = json.loads(Path(sys.argv[1]).read_text())
    sys.exit(namespaces.run(lambda context: body(request, context)))
