"""Host file-transfer orchestration only; no builds, tests or package installs.

Upload one already-validated archive into a prepared owned SD2 staging run.
The remote wrapper rechecks SD2/ownership before every rsync server execution.
The separate container device-data lane verifies/decompresses/publishes later.
"""

import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import shlex
import shutil
import subprocess


REPO = Path(__file__).resolve().parents[3]


def digest(path):
    result = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024**2), b''):
            result.update(block)
    return result.hexdigest()


def prepare(stage):
    stage = Path(stage).resolve(strict=True)
    if not stage.is_relative_to(REPO / 'work/handheld'):
        raise ValueError('Use an owned host device-data-stage evidence run')
    result = json.loads((stage / 'device-result.json').read_text())
    request = json.loads((stage / 'deployment.json').read_text())
    if json.loads((stage / 'result.json').read_text()).get('passed') is not True or result.get('passed') is not True or result.get('stage_only') is not True:
        raise ValueError('Archive staging did not pass')
    expected = result['manifest']
    remote = '/mnt/sdcard/rerac/lab/runs/' + stage.name
    if not re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-device-data-stage-[a-f0-9]{12}', stage.name) or expected.get('kind') != 'rerac-owned-device-data-stage' or result.get('device_path') != remote or expected.get('device_path') != remote or result.get('archive') != remote + '/fixtures.tar.gz':
        raise ValueError('Staging evidence names a different owned SD2 path')
    origin = json.loads((stage / 'archive-origin.json').read_text())
    archive = Path(origin['archive'])
    # Container and host share only this repository's evidence paths.
    if archive.is_relative_to('/workspace/rerac'):
        archive = REPO / archive.relative_to('/workspace/rerac')
    archive = archive.resolve(strict=True)
    if not archive.is_relative_to(REPO / 'work/handheld') or not archive.is_file() or archive.stat().st_size != request['archive_size'] or digest(archive) != request['archive_sha256'] or any(expected.get(key) != request.get(key) for key in ['dataset_id', 'archive_size', 'archive_sha256']):
        raise ValueError('Staging/archive bytes differ from the verified request')
    host = request['host']
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.:-]{0,252}', host):
        raise ValueError('Unsafe enrolled host name')
    known = REPO / 'work/handheld/access' / (hashlib.sha256(host.encode()).hexdigest()[:24] + '.known_hosts')
    if digest(known) != request['known_hosts_sha256']:
        raise ValueError('Enrolled device host key changed')
    guard = ('import os,json,stat,sys\nfrom pathlib import Path\n'
             'rows=[line.split() for line in Path("/proc/mounts").read_text().splitlines()]\n'
             'matches=[row for row in rows if row[1]=="/mnt/sdcard"]\n'
             'assert len(matches)==1 and matches[0][0]=="/dev/mmcblk1p1" and "rw" in matches[0][3].split(",") and "noexec" not in matches[0][3].split(","),"SD2 is not mounted correctly"\n'
             'root=Path(' + repr(remote) + ')\n'
             'assert root.is_dir() and all(not p.is_symlink() for p in [root,*root.parents]),"Unsafe owned staging path"\n'
             'assert not (root/"manifest.json").is_symlink()\n'
             'assert json.loads((root/"manifest.json").read_text())==json.loads(' + repr(json.dumps(expected)) + '),"Staging ownership changed"\n'
             'target=root/"fixtures.tar.gz"\n'
             'assert not target.is_symlink() and (not target.exists() or (stat.S_ISREG(target.stat().st_mode) and target.stat().st_size<=' + str(request['archive_size']) + ')),"Unsafe or oversized partial archive"\n'
             'assert sys.argv[-1]==str(target),"Rsync destination differs"\n'
             'os.execv("/usr/bin/rsync",["rsync",*sys.argv[1:]])\n')
    ssh = ['sshpass', '-e', 'ssh', '-F', '/dev/null', '-T', '-p', '22']
    for option in ['PreferredAuthentications=password', 'PubkeyAuthentication=no', 'NumberOfPasswordPrompts=1', 'ConnectTimeout=6', 'ServerAliveInterval=10', 'ServerAliveCountMax=6', 'StrictHostKeyChecking=yes', 'UserKnownHostsFile=' + str(known)]:
        ssh += ['-o', option]
    command = ['rsync', '--partial', '--append-verify', '--timeout=120', '--info=progress2', '--rsync-path=python3 -B -c ' + shlex.quote(guard), '-e', shlex.join(ssh), str(archive), 'root@' + host + ':' + result['archive']]
    return stage, command


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('--continue', dest='resume', action='store_true', help='Continue after a terminal attempt set; keep all original receipts/logs')
    args = parser.parse_args()
    if any(shutil.which(name) is None for name in ['rsync', 'sshpass', 'ssh']):
        raise SystemExit('Host transfer requires existing rsync, sshpass and ssh; no packages installed')
    stage, command = prepare(args.stage)
    lock = (stage / 'rsync.lock').open('a+')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    attempts = [int(match[1]) for path in stage.glob('rsync-attempt-*.log') if (match := re.fullmatch(r'rsync-attempt-(\d+)\.log', path.name))]
    if attempts and not args.resume:
        raise SystemExit('Previous attempt set exists; inspect it and use --continue after its process is terminal')
    first = max(attempts, default=0) + 1
    suffix = '-' + str(first) if args.resume else ''
    with (stage / ('rsync-command' + suffix + '.json')).open('x') as output:
        json.dump({'argv': command, 'scope': 'Owned SD2 archive transfer only; final dataset verification/publication is separate'}, output)
    env = dict(os.environ)
    env['SSHPASS'] = env.pop('RC_HANDHELD_PASSWORD', 'root')
    results = []
    interrupted = False
    for attempt in range(first, first + 3):
        with (stage / ('rsync-attempt-' + str(attempt) + '.log')).open('xb') as output:
            child = subprocess.Popen(command, stdout=output, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=env, start_new_session=True)
            try:
                status = child.wait(timeout=2400)
            except subprocess.TimeoutExpired:
                status = 124
            except KeyboardInterrupt:
                status, interrupted = 130, True
            finally:
                if child.poll() is None:
                    os.killpg(child.pid, signal.SIGTERM)
                    try:
                        child.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        os.killpg(child.pid, signal.SIGKILL)
                        child.wait()
        results.append({'attempt': attempt, 'exit_code': status})
        with (stage / ('rsync-attempt-' + str(attempt) + '.json')).open('x') as output:
            json.dump(results[-1], output)
        if status == 0 or interrupted:
            break
    with (stage / ('rsync-result' + suffix + '.json')).open('x') as output:
        json.dump({'passed': status == 0, 'attempts': results, 'scope': 'Archive transport only; not dataset verification/publication'}, output)
    raise SystemExit(status)


if __name__ == '__main__':
    main()
