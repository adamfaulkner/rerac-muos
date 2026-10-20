"""Run the real mount/process/socket isolation contract in a rootless lab."""

import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import signal
import time
import runpy

from common import REPO, sha256, write_json
from build import freeze_source
from device_run import stop_group
sys.path.insert(0, str(REPO / 'crates/rc-engine/handheld'))
from namespaces import Linux, identity


def same_process(receipt):
    try:
        text = (Path('/proc') / str(receipt['pid']) / 'stat').read_text()
        return text.split(') ', 1)[1].split()[19] == receipt['start_time']
    except FileNotFoundError:
        return False


def ready(child, root):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        try:
            return json.loads((root / 'scope.json').read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            if child.poll() is not None:
                raise RuntimeError('Namespace worker exited before its readiness receipt')
            time.sleep(0.01)
    raise RuntimeError('Namespace readiness deadline exceeded')


def reap_adopted():
    # This controller owns all children. The unrelated sentinel stays live;
    # WNOHANG can only reap completed descendants of this controller.
    deadline = time.monotonic() + 2
    while time.monotonic() < deadline:
        try:
            pid, _ = os.waitpid(-1, os.WNOHANG)
        except ChildProcessError:
            return
        if pid == 0:
            time.sleep(0.01)


def case(run, mode, abstract, sentinel):
    root = run / mode
    (root / 'tmp/.X11-unix').mkdir(parents=True)
    (root / 'ipc').mkdir()
    write_json(root / 'manifest.json', {'kind': 'rerac-owned-namespace-lab-run', 'purpose': f'Real native namespaces/lifecycle: {mode}; no device/GPU claim'})
    request = {'root': str(root), 'sentinel': sentinel.name, 'abstract': abstract, 'mode': mode}
    write_json(root / 'request.json', request)
    argv = [sys.executable, '-B', str(REPO / 'tools/handheld/src/scope_worker.py'), str(root / 'request.json')]
    write_json(root / 'command.json', {'argv': argv, 'scope': 'Child-only mount/PID/network/IPC and actual temporary-file/socket/detached-child tests'})
    with (root / 'scope.log').open('xb') as log:
        child = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            receipt = ready(child, root)
            if mode in ['term', 'kill']:
                child.send_signal(signal.SIGTERM if mode == 'term' else signal.SIGKILL)
            try:
                status = child.wait(timeout=0.2 if mode == 'deadline' else 5)
            except subprocess.TimeoutExpired:
                if mode != 'deadline':
                    raise
                stop_group(child)
                status = 'timeout'
        finally:
            stop_group(child)
            # Parent death can orphan the namespace init in the lab; the
            # controller is a subreaper, so even that forced case is reaped.
            reap_adopted()
    expected = {'ok': 0, 'status7': 7, 'exec-error': 1, 'term': 130, 'kill': -signal.SIGKILL, 'deadline': 'timeout'}[mode]
    errors = []
    if status != expected:
        errors.append(f'{mode}: expected {expected}, got {status}')
    detached = json.loads((root / 'detached.json').read_text())
    if same_process(detached) or same_process({'pid': receipt['outer_pid'], 'start_time': receipt['start_time']}):
        errors.append(f'{mode}: an owned process remained, including a zombie')
    if (root / 'tmp/payload.bin').read_bytes() != b'ordinary temporary payload stays on the run disk':
        errors.append(f'{mode}: temporary payload did not remain on the run disk')
    if any((root / 'ipc').iterdir()) or any((root / 'tmp/.X11-unix').iterdir()):
        errors.append(f'{mode}: private IPC mount contents escaped teardown')
    if receipt['pid'] != 1 or any(receipt['namespaces']['before'][name] == receipt['namespaces']['after'][name] for name in ['mnt', 'pid', 'net', 'ipc']):
        errors.append(f'{mode}: incomplete namespace isolation')
    result = {'mode': mode, 'passed': not errors, 'observed': status, 'exit_code': child.returncode, 'expected': expected, 'errors': errors, 'log_sha256': sha256(root / 'scope.log')}
    write_json(root / 'result.json', result)
    return result


def lab(run):
    if os.environ.get('RERAC_NAMESPACE_LAB') != '1':
        return ['bridge-scope requires the separate rootless namespace lab']
    freeze_source(run)
    Linux().prctl(36, 1)  # PR_SET_CHILD_SUBREAPER, only in this owned test controller.
    before = Path('/proc/self/mountinfo').read_text()
    namespaces_before = identity()
    prerequisite = runpy.run_path(str(REPO / 'tools/handheld/probes/platform.py'))['inspect_platform']((REPO / 'crates/rc-engine/handheld/namespaces.py').read_text())
    write_json(run / 'prerequisites.json', prerequisite)
    if prerequisite['namespace_probe']['passed'] is not True or prerequisite['device_writes'] is not False or before != Path('/proc/self/mountinfo').read_text() or namespaces_before != identity():
        return ['Production read-only platform prerequisite failed or changed caller namespaces/mounts']
    sentinel = Path('/tmp') / run.name
    sentinel.write_bytes(b'preserve unrelated original tmp')
    other = subprocess.Popen(['sleep', '120'], start_new_session=True)
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as abstract:
            abstract.bind('\0' + run.name)
            abstract.listen(1)
            results = [case(run, mode, run.name, sentinel) for mode in ['ok', 'status7', 'exec-error', 'term', 'kill', 'deadline']]
            errors = [error for row in results for error in row['errors']]
            if before != Path('/proc/self/mountinfo').read_text() or namespaces_before != identity() or sentinel.read_bytes() != b'preserve unrelated original tmp' or other.poll() is not None:
                errors.append('Namespace operation changed the outer environment')
            write_json(run / 'isolation.json', {'passed': not errors, 'cases': results, 'errors': errors, 'scope': 'Actual native lab namespace/cleanup contract; not muOS, Westonpack, GPU or VM acceptance'})
            return errors
    finally:
        if other.poll() is None:
            other.terminate()
        other.wait()
        sentinel.unlink()
