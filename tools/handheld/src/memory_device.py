"""Small physical memory prerequisite, reusing the VM-proven lease/worker."""

import hashlib
import datetime
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time


def execute(request, collect, helpers):
    import memory
    import memory_vm
    import namespaces
    mount, inventory = helpers['verify_device'](request, collect)
    output = helpers['run_path'](request['run_id'])
    helpers['directories'](output.parent)
    output.mkdir(exist_ok=False)
    helpers['json_file'](output / 'manifest.json', {'schema': 1, 'kind': 'rerac-owned-device-run', 'purpose': '48-MiB memory and combined-swap containment prerequisite; no graphics or game', 'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'device_path': str(output), 'host_evidence': request['host_evidence'], 'mount': mount, 'sources': request['sources'], 'owned_paths': ['manifest.json', 'inventory.json', 'allocate/', 'oom/', 'result.json'], 'cleanup': 'After retrieval, remove only this exact owned run. Preserve shared releases and all game/user data. Private memory mounts and the new limited cgroup must be released.'})
    helpers['json_file'](output / 'inventory.json', inventory)
    before = Path('/proc/self/cgroup').read_text()
    mounts = Path('/proc/self/mountinfo').read_text()
    cases, errors = [], []
    try:
        for mode in ['allocate', 'oom']:
            root = output / mode
            root.mkdir()
            with memory.MemoryLease(root, memory_vm.LIMIT) as lease:
                with (root / 'namespace-worker.log').open('xb') as log:
                    parent = os.getpid()
                    pid = os.fork()
                    if pid == 0:
                        try:
                            os.setsid()
                            os.dup2(log.fileno(), 1)
                            os.dup2(log.fileno(), 2)
                            memory.close_other_descriptors({0, 1, 2, lease.directory})
                            namespaces.Linux().prctl(1, signal.SIGTERM)
                            if os.getppid() != parent:
                                os._exit(125)
                            status = memory_vm.worker(root, mode, 'mount-net', lease.directory)
                            os._exit(status)
                        except BaseException:
                            import traceback
                            traceback.print_exc()
                            os._exit(1)
                    deadline, status = time.monotonic() + 40, None
                    while time.monotonic() < deadline:
                        finished, value = os.waitpid(pid, os.WNOHANG)
                        if finished:
                            status = os.waitstatus_to_exitcode(value)
                            break
                        time.sleep(0.02)
                    if status is None:
                        # Still-unreaped direct child; cannot be an unrelated PID.
                        os.kill(pid, signal.SIGTERM)
                        deadline = time.monotonic() + 4
                        while time.monotonic() < deadline:
                            finished, value = os.waitpid(pid, os.WNOHANG)
                            if finished:
                                break
                            time.sleep(0.02)
                        else:
                            os.kill(pid, signal.SIGKILL)
                            os.waitpid(pid, 0)
                        raise RuntimeError('Physical memory worker deadline exceeded')
                    if status != 0:
                        raise RuntimeError('Physical memory worker failed: ' + str(status))
                alive = {'pid': os.getpid(), 'membership': memory.membership(Path('/proc/self/cgroup').read_text()), 'sample': memory.snapshot(lease.directory)}
                helpers['json_file'](root / 'controller-alive.json', alive)
            after = Path('/proc/self/cgroup').read_text()
            caller = {'before_membership': before, 'after_membership': after, 'mounts_unchanged': mounts == Path('/proc/self/mountinfo').read_text(), 'ipc_empty': not any((root / 'memory-ipc').iterdir()), 'preserved': memory_vm.caller_preserved(before, after), 'root_registration_remains': before != after}
            row = {'route': 'mount-net', 'mode': mode, 'passed': True, 'exit_code': 0, 'cleanup': json.loads((root / 'memory-cleanup.json').read_text()), 'lease': json.loads((root / 'memory-lease.json').read_text()), 'joined': json.loads((root / 'joined.json').read_text()), 'allocation': json.loads((root / 'allocation-result.json').read_text()), 'controller_alive': alive, 'caller': caller, 'reaped': {}}
            helpers['json_file'](root / 'case-result.json', row)
            cases.append(row)
            errors.extend(memory_vm.check_report({'passed': True, 'errors': [], 'cases': [row]}, complete=False))
            if errors:
                break
    except BaseException as error:
        errors.append(type(error).__name__ + ': ' + str(error))
    artifacts, receipts = {}, {}
    for path in sorted(output.rglob('*')):
        if path.is_symlink():
            raise RuntimeError('Unexpected link in owned memory evidence')
        if path.is_file():
            name = str(path.relative_to(output))
            artifacts[name] = {'size': path.stat().st_size, 'sha256': helpers['digest'](path)}
            if path.stat().st_size > 1024 * 1024:
                raise RuntimeError('Memory evidence exceeds bounded receipt size')
            receipts[name] = path.read_text(errors='replace')
    result = {'schema': 1, 'passed': not errors and len(cases) == 2, 'errors': errors, 'device_path': str(output), 'cases': cases, 'artifacts': artifacts, 'receipts': receipts, 'scope': 'Actual stock-kernel 48-MiB allocation/contained-OOM prerequisite; no game, GPU or full-stack memory acceptance'}
    helpers['json_file'](output / 'result.json', result)
    return result


def device(run, profile, reference, ssh_argv):
    from common import REPO, sha256, write_json
    from device_run import stop_group
    import memory_vm
    reference = Path(reference).resolve(strict=True)
    if not reference.is_relative_to(REPO / 'work/handheld') or json.loads((reference / 'profile.json').read_text()) != profile:
        raise ValueError('Physical memory probe requires matching ARM VM evidence')
    report = json.loads((reference / 'owned/memory-scope.json').read_text())
    if json.loads((reference / 'result.json').read_text()).get('passed') is not True or memory_vm.check_report(report):
        raise ValueError('Physical memory probe requires all six passing ARM containment/death cases')
    sources = {}
    for name in ['namespaces', 'memory', 'memory_vm']:
        origin = REPO / ('tools/handheld/src/memory_vm.py' if name == 'memory_vm' else 'crates/rc-engine/handheld/' + name + '.py')
        frozen = reference / ('memory_vm.py' if name == 'memory_vm' else 'runtime-code/' + name + '.py')
        if sha256(origin) != sha256(frozen):
            raise ValueError('Memory probe source differs from the passing ARM VM: ' + name)
        sources[name] = origin.read_text()
    pin = profile['pins']['device_inventory']
    if sha256(REPO / pin['path']) != pin['sha256']:
        raise ValueError('Device inventory pin changed')
    inventory = json.loads((REPO / pin['path']).read_text())
    host = os.environ.get('RC_HANDHELD_HOST', '192.0.2.11')
    known_hosts = REPO / 'work/handheld/access' / (hashlib.sha256(host.encode()).hexdigest()[:24] + '.known_hosts')
    if not known_hosts.is_file() or not known_hosts.stat().st_size:
        raise ValueError('Enroll the device host key before memory execution')
    request = {'identity': profile['identity'], 'runtime_files': inventory['files'], 'run_id': run.name, 'host_evidence': str(run), 'sources': {name: hashlib.sha256(text.encode()).hexdigest() for name, text in sources.items()}}
    write_json(run / 'device-request.json', {**request, 'vm_reference': str(reference), 'host': host, 'known_hosts_sha256': sha256(known_hosts)})
    folder = Path(__file__).parent
    script = 'import sys,json,types\n'
    for name, source in sources.items():
        script += f'module=types.ModuleType({name!r});sys.modules[{name!r}]=module\nexec(compile({source!r},{name!r},"exec"),module.__dict__)\n'
    script += "helpers={'__name__':'device_helpers'};collector={'__name__':'device_collector'}\n"
    for name, variable in [('device_run.py', 'helpers'), ('collect.py', 'collector')]:
        script += f'exec(compile({(folder / name).read_text()!r},{name!r},"exec"),{variable})\n'
    script += Path(__file__).read_text()
    script += f'\nprint(json.dumps(execute(json.loads({json.dumps(request)!r}),collector["collect"],helpers),sort_keys=True))\n'
    path = run / 'device-script.py'
    with path.open('x') as output:
        output.write(script)
    env = dict(os.environ)
    env['SSHPASS'] = env.pop('RC_HANDHELD_PASSWORD', 'root')
    with path.open('rb') as stdin, (run / 'ssh.log').open('xb') as stderr, (run / 'device-result.json').open('xb') as stdout:
        child = subprocess.Popen(ssh_argv(host, known_hosts, 'timeout 140 python3 -B -'), stdin=stdin, stdout=stdout, stderr=stderr, env=env, start_new_session=True)
        try:
            status = child.wait(timeout=150)
        except BaseException:
            stop_group(child)
            raise
    if status:
        return ['Physical memory transport failed (' + str(status) + '); inspect SSH log and the exact SD2 run']
    result = json.loads((run / 'device-result.json').read_text())
    for name, text in result.get('receipts', {}).items():
        path = run / 'retrieved' / name
        if Path(name).is_absolute() or '..' in Path(name).parts:
            raise ValueError('Unsafe physical memory receipt path')
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('x') as output:
            output.write(text)
        if sha256(path) != result['artifacts'][name]['sha256']:
            raise ValueError('Physical memory receipt hash differs')
    errors = memory_vm.check_report(result, complete=False)
    if len(result.get('cases', [])) != 2 or {row.get('mode') for row in result['cases']} != {'allocate', 'oom'}:
        errors.append('Physical allocation/OOM coverage is incomplete')
    return errors
