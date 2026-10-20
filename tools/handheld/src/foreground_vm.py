"""Disposable ARM guest fixtures for the unmodified pinned muOS module."""

import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

sys.path.insert(0, '/lab/runtime-code')
import foreground
from namespaces import Linux, BIND, REMOUNT, RDONLY


BASE = Path('/lab/foreground-cases')
REPORT = Path('/lab/owned/foreground-scope.json')
ALLOWED = ['muxplore']


def record(path, value):
    with path.open('x') as output:
        json.dump(value, output)


def guest_only():
    if os.uname().machine != 'aarch64' or os.uname().release != '6.1.0-50-arm64' or not Path('/lab/guest-request.json').is_file():
        raise RuntimeError('Foreground OS fixtures run only in the disposable generic ARM guest')


def reset(values):
    guest_only()
    for path in foreground.FILES:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() or path.is_symlink():
            path.unlink()
        if str(path) in values:
            path.write_bytes(values[str(path)])


def snapshot():
    return {str(path): path.read_bytes().hex() if path.is_file() and not path.is_symlink() else None for path in foreground.FILES}


def defaults(mode=None):
    values = {str(path): b'muxplore' for path in foreground.FILES}
    if mode in ['modern-only', 'appeared-field']:
        values.pop(str(foreground.FILES[1]))
    elif mode == 'legacy-only':
        values.pop(str(foreground.FILES[0]))
    elif mode == 'busy':
        values[str(foreground.FILES[0])] = b'user-game'
    return values


def lease(root, executable):
    pin = json.loads(Path('/lab/foreground-input.json').read_text())
    return foreground.ForegroundLease('/lab/mod_muOS.txt', pin['sha256'], executable, root, ALLOWED)


def launch(argv, start, finish):
    guest_only()
    Linux().prctl(36, 1)
    BASE.mkdir()
    # These are simulated OS fields in a disposable qcow2 guest, not a frontend
    # service. No physical device or user content is mounted in this VM.
    original = snapshot()
    record(BASE / 'fixture-before.json', original)
    reset(defaults())
    before = snapshot()
    root = BASE / 'normal'
    root.mkdir()
    code, registered = None, {}
    try:
        with lease(root, Path('/lab/x11-client.aarch64')):
            registered = snapshot()
            if any(bytes.fromhex(value or '').decode() != 'x11-client.aarch64' for value in registered.values()):
                raise RuntimeError('Actual ARM client name was not registered')
            code = finish(start(argv, sys.stdout), 45)
    finally:
        after = snapshot()
        cleanup_path = root / 'foreground-cleanup.json'
        cleanup = json.loads(cleanup_path.read_text()) if cleanup_path.is_file() else None
        record(root / 'result.json', {'passed': code == 0 and before == after, 'exit_code': code, 'before': before, 'registered': registered, 'after': after, 'cleanup': cleanup})
    if before != after:
        raise RuntimeError('Normal bridge foreground state did not restore')
    return code


def child(mode, root):
    guest_only()
    executable = root / 'app.sh'
    executable.write_text('#!/bin/sh\nexit 7\n')
    executable.chmod(0o755)
    original = foreground.invoke
    if mode == 'during-registration':
        def invoke(*arguments):
            record(root / 'phase.json', {'phase': 'registering'})
            time.sleep(0.3)
            return original(*arguments)
        foreground.invoke = invoke
    elif mode == 'appeared-field':
        def invoke(*arguments):
            record(root / 'phase.json', {'phase': 'isolated'})
            deadline = time.monotonic() + 5
            while not (root / 'continue.json').is_file():
                if time.monotonic() > deadline:
                    raise RuntimeError('New foreground field fixture did not arrive')
                time.sleep(0.02)
            return original(*arguments)
        foreground.invoke = invoke
    elif mode == 'helper-failure':
        def invoke(*arguments):
            # Only this watcher's already-private bind mount becomes read-only.
            # The real module writes modern state, then fails on legacy state.
            Linux().mount(None, foreground.FILES[1], flags=BIND | REMOUNT | RDONLY)
            return original(*arguments)
        foreground.invoke = invoke
    try:
        with lease(root, executable):
            if mode == 'after-registration':
                record(root / 'phase.json', {'phase': 'registered'})
                time.sleep(60)
            elif mode == 'foreign-value':
                foreground.FILES[0].write_bytes(b'another-port')
            elif mode == 'path-replaced':
                foreground.FILES[0].unlink()
                foreground.FILES[0].write_bytes(b'another-port')
            elif mode == 'body-error':
                raise RuntimeError('expected injected body failure')
            else:
                result = subprocess.run([str(executable)], check=False, timeout=5)
                if result.returncode != 7:
                    raise RuntimeError('Application status changed')
    except ValueError:
        if mode == 'busy':
            return 9
        raise
    except RuntimeError as error:
        if mode == 'body-error' and str(error) == 'expected injected body failure':
            return 8
        if mode == 'helper-failure' and 'Foreground registration failed' in str(error):
            return 9
        raise
    return 7


def wait_json(path, child=None):
    deadline = time.monotonic() + 12
    while time.monotonic() < deadline:
        try:
            return json.loads(path.read_text())
        except (FileNotFoundError, json.JSONDecodeError):
            if child is not None and child.poll() is not None:
                raise RuntimeError('Foreground child ended before its phase receipt')
            time.sleep(0.02)
    raise RuntimeError('Foreground receipt deadline: ' + str(path))


def run_case(mode, start, finish):
    root = BASE / mode
    root.mkdir()
    reset(defaults(mode))
    before = snapshot()
    with (root / 'controller.log').open('xb') as log:
        process = start([sys.executable, '-B', '/lab/foreground_vm.py', '--case', mode, str(root)], log)
        try:
            if mode == 'appeared-field':
                wait_json(root / 'phase.json', process)
                # This is the controller's global namespace, while the helper
                # has already isolated its view of both OS directory trees.
                foreground.FILES[1].write_bytes(b'another-port')
                record(root / 'continue.json', {'created': True})
            if mode in ['during-registration', 'after-registration']:
                wait_json(root / 'phase.json', process)
                process.kill()
            code = finish(process, 20)
        finally:
            if process.poll() is None:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait()
    expected = -9 if mode in ['during-registration', 'after-registration'] else 8 if mode == 'body-error' else 9 if mode in ['busy', 'helper-failure'] else 7
    if code != expected:
        raise RuntimeError(f'Foreground {mode}: expected {expected}, got {code}')
    cleanup = None
    if mode != 'busy':
        cleanup = wait_json(root / 'foreground-cleanup.json')
        if cleanup.get('cleanup_complete') is not True:
            raise RuntimeError('Foreground cleanup incomplete: ' + mode)
        if mode in ['during-registration', 'after-registration']:
            pid, value = os.waitpid(cleanup['watcher_pid'], 0)
            if os.waitstatus_to_exitcode(value) != 0:
                raise RuntimeError('Adopted foreground watcher did not exit cleanly')
        expected_registered = mode != 'helper-failure'
        if cleanup.get('registered') is not expected_registered:
            raise RuntimeError('Unexpected foreground registration result: ' + mode)
    expected_state = dict(before)
    if mode == 'appeared-field':
        expected_state[str(foreground.FILES[1])] = b'another-port'.hex()
    if mode in ['foreign-value', 'path-replaced']:
        expected_state[str(foreground.FILES[0])] = b'another-port'.hex()
        action = 'preserved-foreign-value' if mode == 'foreign-value' else 'preserved-replacement'
        if cleanup['states'][0]['action'] != action:
            raise RuntimeError('Foreground competing state was not identified/preserved')
    if snapshot() != expected_state:
        raise RuntimeError('Foreground state leaked or overwrote another owner: ' + mode)
    if mode in ['modern-only', 'appeared-field'] and cleanup['helper_exit_code'] != 1:
        raise RuntimeError('Legacy-absent helper status was not exercised')
    if mode == 'helper-failure' and [row['action'] for row in cleanup['states']] != ['restored', 'already-original']:
        raise RuntimeError('Actual partial helper writes were not rolled back')
    result = {'mode': mode, 'passed': True, 'exit_code': code, 'before': before, 'after': snapshot(), 'cleanup': cleanup}
    record(root / 'result.json', result)
    return result


def suite(start, finish):
    guest_only()
    results, errors = [], []
    modes = ['modern-only', 'legacy-only', 'body-error', 'during-registration', 'after-registration', 'foreign-value', 'path-replaced', 'busy', 'helper-failure', 'appeared-field']
    try:
        for mode in modes:
            results.append(run_case(mode, start, finish))
    except BaseException as error:
        import traceback
        traceback.print_exc()
        errors.append(str(error))
    original = json.loads((BASE / 'fixture-before.json').read_text())
    reset({path: bytes.fromhex(value) for path, value in original.items() if value is not None})
    if snapshot() != original:
        errors.append('Disposable guest OS fixture did not restore')
    normal = json.loads((BASE / 'normal/result.json').read_text())
    record(REPORT, {'passed': not errors and normal['passed'], 'normal': normal, 'cases': results, 'errors': errors, 'scope': 'Exact pinned muOS module in generic ARM userspace, simulated OS fields and real headless ARM client; byte/lifecycle checks, not physical frontend/menu recovery or package acceptance'})
    return int(bool(errors) or not normal['passed'])


if __name__ == '__main__':
    if len(sys.argv) != 4 or sys.argv[1] != '--case':
        raise ValueError('VM foreground case worker only')
    sys.exit(child(sys.argv[2], Path(sys.argv[3])))
