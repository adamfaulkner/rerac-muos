"""Real ARM cgroup-v1 containment/death cases; no graphics or global tuning."""

import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
import traceback


LIMIT = 48 * 1024**2
MODES = ('allocate', 'oom', 'kill')
ROUTES = ('pid', 'mount-net')


def caller_preserved(before, after):
    # Binding an unused controller can leave its unlimited root registered
    # after unmount. Permit only that root appearance, never task migration or
    # changes to an already registered controller/hierarchy.
    if before == after:
        return True
    old = [line.split(':', 2) for line in before.splitlines()]
    new = [line.split(':', 2) for line in after.splitlines()]
    if any('memory' in row[1].split(',') for row in old):
        return False
    added = [row for row in new if row not in old]
    return (len(added) == 1 and added[0][0].isdigit() and added[0][1:] == ['memory', '/']
            and all(row in new for row in old) and len(new) == len(old) + 1)


def record(path, value):
    with path.open('x') as output:
        json.dump(value, output)


def wait_file(path, child=None, timeout=25):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            return json.loads(path.read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            if child is not None and child.poll() is not None:
                raise RuntimeError('Memory controller exited before receipt: ' + str(path))
            time.sleep(0.02)
    raise RuntimeError('Memory receipt deadline: ' + str(path))


def worker(root, mode, route, directory):
    import memory
    import namespaces

    def body(context):
        namespaces.require_worker(context)
        joined = memory.join_current_process(directory, json.loads((root / 'memory-lease.json').read_text()))
        record(root / 'joined.json', {**joined, 'namespace': namespaces.scope_record(context)})
        script = ('import os,time; from pathlib import Path; '
                  'Path("/proc/self/oom_score_adj").write_text("1000"); '
                  'data=bytearray(' + str((96 if mode == 'oom' else 8) * 1024**2) + '); '
                  'data[::4096]=bytes([17])*len(data[::4096]); '
                  'print("RERAC_MEMORY_ALLOCATION_TOUCHED",len(data),flush=True); ')
        if mode == 'kill':
            script += ('pid=os.fork(); '
                       'os.setsid() if pid == 0 else None; '
                       'print("RERAC_MEMORY_DETACHED_READY",pid,flush=True); time.sleep(90)')
        with (root / 'allocation.log').open('xb') as log:
            child = subprocess.Popen([sys.executable, '-B', '-c', script], stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
            if mode == 'kill':
                deadline = time.monotonic() + 15
                while time.monotonic() < deadline:
                    if 'RERAC_MEMORY_DETACHED_READY 0' in (root / 'allocation.log').read_text():
                        record(root / 'app-ready.json', {'ready': True})
                        break
                    if child.poll() is not None:
                        raise RuntimeError('Detached memory fixture exited before readiness')
                    time.sleep(0.02)
                else:
                    raise RuntimeError('Detached memory fixture readiness deadline')
            status = child.wait(timeout=90 if mode == 'kill' else 25)
        expected = -signal.SIGKILL if mode == 'oom' else 0
        if status != expected:
            raise RuntimeError(f'Memory allocation {mode}: expected {expected}, got {status}')
        record(root / 'allocation-result.json', {'exit_code': status, 'expected': expected, 'passed': True})
        return 0
    return namespaces.run(body, mode=route)


def controller(root, mode, route):
    import launch
    import memory
    with memory.MemoryLease(root, LIMIT) as lease:
        parent = os.getpid()
        with (root / 'namespace-worker.log').open('xb') as log:
            child = subprocess.Popen([sys.executable, '-B', __file__, '--worker', str(root), mode, route, str(lease.directory)], stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True, pass_fds=(lease.directory,), preexec_fn=lambda: launch.parent_death(parent))
            try:
                status = child.wait(timeout=100 if mode == 'kill' else 40)
                if status:
                    raise RuntimeError('Memory namespace worker failed: ' + str(status))
            finally:
                launch.stop_owned(child, grace=4)
        sample = memory.snapshot(lease.directory)
        record(root / 'controller-alive.json', {'pid': os.getpid(), 'membership': memory.membership(Path('/proc/self/cgroup').read_text()), 'sample': sample})
    return 0


def suite(root, start, finish):
    import namespaces
    if os.uname().machine != 'aarch64' or os.uname().release != '6.1.0-50-arm64':
        raise RuntimeError('Memory fault suite is restricted to the disposable ARM guest')
    linux = namespaces.Linux()
    subreaper = linux.is_subreaper()
    linux.prctl(36, 1)
    baseline = Path('/proc/self/mountinfo').read_text()
    before = Path('/proc/self/cgroup').read_text()
    cases, errors = [], []
    base = root / 'memory-cases'
    base.mkdir()
    try:
        for route in ROUTES:
            for mode in MODES:
                directory = base / (route + '-' + mode)
                directory.mkdir()
                with (directory / 'controller.log').open('xb') as log:
                    child = start([sys.executable, '-B', __file__, '--controller', str(directory), mode, route], log)
                    owned = {}
                    try:
                        if mode == 'kill':
                            wait_file(directory / 'app-ready.json', child)
                            import launch_vm
                            owned = launch_vm.descendants(child.pid)
                            if len(owned) < 5:
                                raise RuntimeError('Memory death fixture lacks watcher/guardian/worker/detached application')
                            record(directory / 'owned-processes.json', owned)
                            child.kill()
                        status = finish(child, 55)
                    finally:
                        if child.poll() is None:
                            child.kill()
                            child.wait()
                expected = -signal.SIGKILL if mode == 'kill' else 0
                if status != expected:
                    raise RuntimeError(f'Memory controller {route}/{mode}: expected {expected}, got {status}')
                cleanup = wait_file(directory / 'memory-cleanup.json')
                lease = wait_file(directory / 'memory-lease.json')
                joined = wait_file(directory / 'joined.json')
                allocation = wait_file(directory / 'allocation-result.json') if mode != 'kill' else None
                alive = wait_file(directory / 'controller-alive.json') if mode != 'kill' else None
                if mode == 'kill':
                    import launch_vm
                    reaped = launch_vm.reap(owned)
                    if reaped.get(cleanup['watcher_pid']) != 0:
                        raise RuntimeError('Memory watcher did not exit successfully after controller death')
                else:
                    reaped = {}
                after = Path('/proc/self/cgroup').read_text()
                mount_unchanged = baseline == Path('/proc/self/mountinfo').read_text()
                ipc_empty = not any((directory / 'memory-ipc').iterdir())
                preserved = mount_unchanged and caller_preserved(before, after)
                caller = {'before_membership': before, 'after_membership': after, 'mounts_unchanged': mount_unchanged, 'ipc_empty': ipc_empty, 'preserved': preserved, 'root_registration_remains': before != after}
                record(directory / 'caller-state.json', caller)
                if not preserved or not ipc_empty:
                    raise RuntimeError('Memory lease changed caller mounts/membership or leaked IPC')
                case = {'route': route, 'mode': mode, 'passed': True, 'exit_code': status, 'cleanup': cleanup, 'lease': lease, 'joined': joined, 'allocation': allocation, 'controller_alive': alive, 'reaped': reaped, 'caller': caller}
                record(directory / 'case-result.json', case)
                cases.append(case)
                interim = {'passed': True, 'errors': [], 'cases': [case]}
                failures = check_report(interim, complete=False)
                if failures:
                    raise RuntimeError('; '.join(failures))
    except BaseException as error:
        traceback.print_exc()
        errors.append(type(error).__name__ + ': ' + str(error))
    finally:
        linux.prctl(36, int(subreaper))
    report = {'schema': 1, 'passed': not errors, 'errors': errors, 'cases': cases, 'scope': 'Real cgroup-v1 memory and combined-swap limits, allocation/OOM/controller-death cleanup in both isolation routes on ARM generic kernel; not physical kernel or full-stack memory acceptance'}
    if not errors:
        errors.extend(check_report(report))
        report['passed'] = not errors
    record(root / 'memory-scope.json', report)
    return int(bool(errors))


def check_report(report, *, complete=True):
    from namespaces import valid_scope
    errors = []
    cases = report.get('cases', [])
    if report.get('passed') is not True or report.get('errors') != []:
        errors.append('ARM memory scope failed or is missing')
    expected = {(route, mode) for route in ROUTES for mode in MODES}
    actual = {(row.get('route'), row.get('mode')) for row in cases}
    if (complete and (len(cases) != 6 or actual != expected)) or not actual <= expected:
        errors.append('ARM memory scope lacks exact six-case coverage')
    for row in cases:
        lease, cleanup, joined = (row.get(key, {}) for key in ['lease', 'cleanup', 'joined'])
        values = lease.get('controls', {})
        final = cleanup.get('final', {})
        mode, route = row.get('mode'), row.get('route')
        namespace = joined.get('namespace', {})
        caller = row.get('caller', {})
        if (row.get('passed') is not True or caller.get('preserved') is not True
                or caller.get('mounts_unchanged') is not True or caller.get('ipc_empty') is not True
                or not caller_preserved(caller.get('before_membership', ''), caller.get('after_membership', ''))
                or row.get('exit_code') != (-9 if mode == 'kill' else 0)
                or lease.get('limit_bytes') != LIMIT or cleanup.get('limit_bytes') != LIMIT
                or values.get('limit_in_bytes') != LIMIT or values.get('memsw.limit_in_bytes') != LIMIT
                or values.get('swappiness') != 0 or values.get('move_charge_at_immigrate') != 0
                or values.get('oom_control', {}).get('oom_kill_disable') != '0'
                or any(cleanup.get(key) is not True for key in ['released', 'group_removed', 'controller_unmounted', 'ipc_unmounted'])
                or cleanup.get('error') is not None or final.get('processes') != []
                or not lease.get('parent_controls_before') or cleanup.get('parent_controls_after') != lease.get('parent_controls_before')
                or not 0 < final.get('max_usage_in_bytes', 0) <= LIMIT
                or joined.get('before') != lease.get('parent_path') or joined.get('after') != lease.get('group_path')
                or joined.get('limit_bytes') != LIMIT or namespace.get('mode', 'pid') != route
                or not valid_scope(namespace)):
            errors.append('Memory lease/cleanup/join contract differs: ' + str(route) + '/' + str(mode))
        if mode != 'kill':
            alive, allocation = row.get('controller_alive') or {}, row.get('allocation') or {}
            if alive.get('membership') != lease.get('parent_path') or allocation.get('passed') is not True or allocation.get('exit_code') != (-9 if mode == 'oom' else 0):
                errors.append('Memory allocation/controller survival contract differs: ' + str(mode))
            if mode == 'oom' and max(final.get('failcnt', 0), final.get('memsw.failcnt', 0)) <= 0:
                errors.append('Over-limit allocation did not reach kernel containment')
        elif row.get('reaped', {}).get(str(cleanup.get('watcher_pid')), row.get('reaped', {}).get(cleanup.get('watcher_pid'))) != 0:
            errors.append('Memory controller-death watcher was not reaped successfully')
    return errors


if __name__ == '__main__':
    sys.path.insert(0, '/lab/runtime-code')
    if len(sys.argv) == 5 and sys.argv[1] == '--controller':
        sys.exit(controller(Path(sys.argv[2]), sys.argv[3], sys.argv[4]))
    if len(sys.argv) == 6 and sys.argv[1] == '--worker':
        sys.exit(worker(Path(sys.argv[2]), sys.argv[3], sys.argv[4], int(sys.argv[5])))
    raise SystemExit('Invalid owned memory VM worker invocation')
