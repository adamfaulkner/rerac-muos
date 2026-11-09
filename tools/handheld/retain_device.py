#!/usr/bin/env python3
"""Stream one exact guarded SD2 cleanup using the enrolled SSH connection.

Run inside rerac-handheld-device with RC_HANDHELD_HOST set. Select targets
from existing run/image-move receipts first; this helper does not inspect game
data or decide which releases and runs may be removed.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import signal
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / 'src'))
from common import REPO, new_run, require_container
from main import ssh_argv
from guarded_retention import validate_targets


def target_from_receipt(receipt, expected_release_id):
    """Resolve a completed receipt only if it identifies the selected release."""
    if not re.fullmatch(r'[a-f0-9]{64}', expected_release_id):
        raise ValueError('Expected a full release ID for the selected receipt')
    path = Path(receipt)
    if not path.is_absolute():
        path = REPO / path
    if (path.name != 'deployment.json' or any(part.is_symlink() for part in [path, *path.parents])
            or not path.resolve(strict=True).is_relative_to(REPO / 'work/handheld')):
        raise ValueError('Release receipt must be an owned deployment.json')
    deployment = json.loads(path.read_text())
    result = json.loads((path.parent / 'result.json').read_text())
    identifier = deployment.get('release_id')
    if result.get('passed') is not True or not isinstance(identifier, str) or not re.fullmatch(r'[a-f0-9]{64}', identifier):
        raise ValueError('Release receipt must identify a completed deployment')
    if identifier != expected_release_id:
        raise ValueError('Release receipt does not identify the selected release ID')
    return '/mnt/sdcard/rerac/lab/releases/sha256-' + identifier


def selected_release_target(selection):
    receipt, separator, identifier = selection.rpartition('=')
    if not separator or not receipt:
        raise ValueError('Use --release-receipt PATH=FULL_RELEASE_ID')
    return target_from_receipt(receipt, identifier)


def command_for(host, known_hosts, targets):
    validate_targets(targets)
    if not known_hosts.is_file() or not known_hosts.stat().st_size:
        raise ValueError('An enrolled handheld host key is required')
    remote = shlex.join(['python3', '-', *targets])
    return ssh_argv(host, known_hosts, remote)


def wait_for_guard(child):
    try:
        return child.wait(timeout=180)
    except BaseException:
        # Keep the leader unreaped while signaling its group. A
        # missing/partial receipt is never treated as successful.
        if child.returncode is None:
            try:
                os.killpg(child.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                child.wait()
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('targets', nargs='*', help='Exact owned SD2 lab run or release directories')
    parser.add_argument('--release-receipt', action='append', default=[], metavar='PATH=FULL_RELEASE_ID', help='Owned completed deployment receipt and its selected release ID; repeatable')
    args = parser.parse_args(argv)
    run = None
    try:
        require_container()
        host = os.environ.get('RC_HANDHELD_HOST', '')
        if not host:
            raise ValueError('Set RC_HANDHELD_HOST to the enrolled handheld')
        known_hosts = REPO / 'work/handheld/access' / (hashlib.sha256(host.encode()).hexdigest()[:24] + '.known_hosts')
        targets = [*args.targets, *(selected_release_target(selection) for selection in args.release_receipt)]
        command = command_for(host, known_hosts, targets)
        run = new_run('guarded-retention')
        request = {'targets': targets, 'release_receipts': args.release_receipt, 'host': host, 'known_hosts': str(known_hosts),
                   'known_hosts_sha256': hashlib.sha256(known_hosts.read_bytes()).hexdigest()}
        (run / 'cleanup-request.json').write_text(json.dumps(request, indent=2) + '\n')
        print(f'Guarded SD2 cleanup: {run}', flush=True)
        env = dict(os.environ)
        env['SSHPASS'] = env.pop('RC_HANDHELD_PASSWORD', 'root')
        with (Path(__file__).parent / 'guarded_retention.py').open('rb') as source, \
             (run / 'cleanup-receipt.json').open('xb') as output, (run / 'stderr.log').open('xb') as error:
            child = subprocess.Popen(command, stdin=source, stdout=output, stderr=error,
                                     env=env, start_new_session=True)
            code = wait_for_guard(child)
        if code:
            raise RuntimeError(f'Guarded cleanup failed (exit {code})')
        receipt = json.loads((run / 'cleanup-receipt.json').read_text())
        if receipt.get('passed') is not True:
            raise RuntimeError('Guarded cleanup did not pass')
        print(f'Guarded SD2 cleanup: {run / "cleanup-receipt.json"}')
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(f'guarded retention: {error}' + (f'; receipt directory: {run}' if run else ''), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print('guarded retention: interrupted; cleanup outcome may be incomplete'
              + (f'; receipt directory: {run}' if run else ''), file=sys.stderr)
        return 130


if __name__ == '__main__':
    def interrupted(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGHUP, interrupted)
    sys.exit(main())
