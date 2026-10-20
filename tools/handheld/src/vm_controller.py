"""Guest-only loop lifecycle tests and supervisor for the real ARM bridge."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time
import traceback

sys.path.insert(0, '/lab/runtime-code')
import namespaces
import squashfs


ROOT = Path(json.loads(Path('/lab/guest-request.json').read_text()).get('owned_root', '/lab/owned'))


def record(path, value):
    with path.open('x') as output:
        json.dump(value, output)


def start(arguments, log):
    parent = os.getpid()

    def parent_death():
        # This stdlib supervisor is single threaded. The check closes the
        # parent-died-before-prctl race without relying on a newer pidfd API.
        namespaces.Linux().prctl(1, signal.SIGKILL)
        if os.getppid() != parent:
            os._exit(125)

    return subprocess.Popen(arguments, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True, preexec_fn=parent_death)


def finish(child, timeout):
    try:
        return child.wait(timeout=timeout)
    finally:
        if child.poll() is None:
            os.killpg(child.pid, signal.SIGKILL)
            child.wait()


def fault(mode, root):
    image = root / 'synthetic.squashfs'
    if mode == 'mounted-kill':
        shutil.copy2(ROOT / 'runtime.squashfs', image)
        expected = json.loads(Path('/lab/runtime-input.json').read_text())['sha256']
    else:
        data = b'hsqs' + bytes(4092)
        image.write_bytes(data)
        expected = hashlib.sha256(data).hexdigest()
    original = squashfs.arm_autoclear

    def interrupt(fd, token):
        if mode == 'after-arm':
            original(fd, token)
        os.kill(os.getpid(), signal.SIGKILL)

    if mode in ['before-arm', 'after-arm']:
        squashfs.arm_autoclear = interrupt
    try:
        with squashfs.LoopLease(image, expected, root) as owned:
            if mode == 'mounted-kill':
                (root / 'runtime').mkdir()
                with (root / 'mount-worker.log').open('xb') as log:
                    child = start([sys.executable, '-B', '/lab/vm_controller.py', '--mount-worker', str(root), owned.device], log)
                    record(root / 'mount-worker.json', {'pid': child.pid})
                    finish(child, 60)
                raise RuntimeError('Mounted death test ended before controller was killed')
            raise RuntimeError('expected injected body failure')
    except RuntimeError as error:
        if str(error) == 'expected injected body failure':
            return 7
        raise
    raise RuntimeError('Fault injection did not execute')


def fault_case(mode, baseline):
    root = Path('/lab/loop-faults') / mode
    root.mkdir(parents=True)
    with (root / 'worker.log').open('xb') as log:
        child = start([sys.executable, '-B', '/lab/vm_controller.py', '--fault', mode, str(root)], log)
        try:
            if mode == 'mounted-kill':
                deadline = time.monotonic() + 15
                while time.monotonic() < deadline:
                    try:
                        ready = json.loads((root / 'mounted.json').read_text())
                        if ready.get('read_only') is not True or ready.get('pid') != 1:
                            raise RuntimeError('Mounted child has an incomplete readiness receipt')
                        break
                    except (FileNotFoundError, json.JSONDecodeError):
                        if child.poll() is not None:
                            raise RuntimeError('Mounted child exited before readiness')
                        time.sleep(0.02)
                else:
                    raise RuntimeError('Mounted child did not become ready')
                child.kill()
            status = finish(child, 15)
        finally:
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait()
    expected = 7 if mode == 'exception' else -signal.SIGKILL
    if status != expected:
        raise RuntimeError(f'Loop {mode}: expected {expected}, got {status}')
    report = None
    deadline = time.monotonic() + 7
    while time.monotonic() < deadline:
        try:
            report = json.loads((root / 'loop-cleanup-0.json').read_text())
            break
        except (FileNotFoundError, json.JSONDecodeError):
            time.sleep(0.02)
    if not report or report.get('released') is not True or report.get('error'):
        raise RuntimeError('Incomplete loop cleanup after ' + mode)
    reaped = {}
    if mode != 'exception':
        pids = [report['watcher_pid']]
        if mode == 'mounted-kill':
            pids += [json.loads((root / 'mount-worker.json').read_text())['pid'], json.loads((root / 'mounted.json').read_text())['outer_pid']]
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            # Adopted descendants; the live sentinel watcher stays untouched.
            pid, value = os.waitpid(-1, os.WNOHANG)
            if pid:
                reaped[pid] = os.waitstatus_to_exitcode(value)
            if all(not Path('/proc', str(pid)).exists() for pid in pids):
                break
            time.sleep(0.02)
        if any(Path('/proc', str(pid)).exists() for pid in pids) or reaped.get(report['watcher_pid']) != 0:
            raise RuntimeError('A loop watcher or owned mount worker remained, including a zombie')
        if mode == 'mounted-kill' and any((root / 'runtime').iterdir()):
            raise RuntimeError('Mounted worker view survived controller death')
    if squashfs.attachments() != baseline:
        raise RuntimeError('Loop fault leaked an attachment or altered the sentinel')
    return {'mode': mode, 'exit_code': status, 'passed': True, 'cleanup': report, 'reaped': reaped}


def mount_worker(root, device):
    def body(context):
        lease = json.loads((root / 'loop-lease.json').read_text())
        squashfs.mount_runtime(device, root / 'runtime', context, lease)
        if not os.statvfs(root / 'runtime').f_flag & os.ST_RDONLY:
            raise RuntimeError('Fault fixture mount is not read-only')
        outer_pid = int(os.readlink('self', dir_fd=context['outer_proc']))
        record(root / 'mounted.json', {'outer_pid': outer_pid, 'pid': os.getpid(), 'device': device, 'read_only': True})
        time.sleep(60)
        return 0
    return namespaces.run(body)


def main():
    request = json.loads(Path('/lab/guest-request.json').read_text())
    if not request['runtime_image']:
        return launch_worker([sys.executable, '-B', '/lab/vm_worker.py'])
    namespaces.Linux().prctl(36, 1)  # Owned guest controller only: subreaper.
    before = squashfs.attachments()
    mounts = Path('/proc/self/mountinfo').read_text()
    source = ROOT / 'runtime.squashfs'
    expected = json.loads(Path('/lab/runtime-input.json').read_text())['sha256']
    sentinel = Path('/lab/loop-sentinel')
    sentinel.mkdir()
    image = sentinel / 'runtime.squashfs'
    shutil.copy2(source, image)
    target = sentinel / 'runtime'
    target.mkdir()
    errors, cases, retained = [], [], {}
    linux = namespaces.Linux()
    try:
        with squashfs.LoopLease(image, expected, sentinel) as other:
            # This deliberate fixture is in the disposable guest's caller
            # namespace. The actual runtime mount below uses the production
            # fresh-namespace guard. No host loop device is exposed to QEMU.
            linux.mount(other.device, target, 'squashfs', namespaces.RDONLY | namespaces.NOSUID | namespaces.NODEV)
            try:
                sentinel_hash = hashlib.sha256((target / 'wp_weston').read_bytes()).hexdigest()
                baseline = squashfs.attachments()
                with squashfs.LoopLease(source, expected, ROOT) as owned:
                    retained['owned_device'] = owned.device
                    code = launch_worker([sys.executable, '-B', '/lab/vm_worker.py', owned.device])
                if code:
                    raise RuntimeError('Mounted-runtime bridge worker failed: ' + str(code))
                if any((ROOT / 'runtime').iterdir()) or squashfs.attachments() != baseline:
                    raise RuntimeError('Runtime mount/loop escaped the owned worker')
                for mode in ['before-arm', 'after-arm', 'exception', 'mounted-kill']:
                    cases.append(fault_case(mode, baseline))
                after_hash = hashlib.sha256((target / 'wp_weston').read_bytes()).hexdigest()
                retained.update(sentinel_device=other.device, sentinel_mounted=True, sentinel_binary_before=sentinel_hash, sentinel_binary_after=after_hash, caller_attachments=baseline)
                if after_hash != sentinel_hash:
                    raise RuntimeError('The unrelated mounted runtime changed')
            finally:
                linux.unmount(target)
    except BaseException as error:
        traceback.print_exc()
        errors.append(type(error).__name__ + ': ' + str(error))
    after = squashfs.attachments()
    if before != after or mounts != Path('/proc/self/mountinfo').read_text():
        errors.append('Guest caller mounts/loop attachments changed')
    record(ROOT / 'loop-scope.json', {'passed': not errors, 'errors': errors, 'before': before, 'after': after, 'fault_cases': cases, 'retained': retained, 'scope': 'Real generic ARM kernel loop/SquashFS, pre/post-autoclear and mounted controller death, exception cleanup, unrelated mounted loop retained; not stock kernel/hardware acceptance'})
    return int(bool(errors))


def launch_worker(arguments):
    request = json.loads(Path('/lab/guest-request.json').read_text())
    if request.get('foreground'):
        import foreground_vm
        return foreground_vm.launch(arguments, start, finish)
    return finish(start(arguments, sys.stdout), 1260 if request.get('software') == 'game' else 120 if request.get('software') else 45)


if __name__ == '__main__':
    if len(sys.argv) == 4 and sys.argv[1] == '--fault':
        sys.exit(fault(sys.argv[2], Path(sys.argv[3])))
    if len(sys.argv) == 4 and sys.argv[1] == '--mount-worker':
        sys.exit(mount_worker(Path(sys.argv[2]), sys.argv[3]))
    request = json.loads(Path('/lab/guest-request.json').read_text())
    if request.get('vfat'):
        import vm_storage
        vm_storage.prepare(ROOT)
        if request.get('foreground'):
            import foreground_vm
            foreground_vm.BASE = ROOT / 'foreground-cases'
            foreground_vm.REPORT = ROOT / 'foreground-scope.json'
    try:
        code = main()
        if request.get('foreground'):
            import foreground_vm
            foreground_code = foreground_vm.suite(start, finish)
            code = code or foreground_code
        if request.get('launch_runtime'):
            import launch_vm
            controller_code = launch_vm.suite(ROOT, start, finish)
            code = code or controller_code
        if request.get('memory_scope'):
            import memory_vm
            memory_code = memory_vm.suite(ROOT, start, finish)
            code = code or memory_code
    finally:
        if request.get('vfat'):
            vm_storage.copy_files(ROOT, Path('/lab/owned'))
    sys.exit(code)
