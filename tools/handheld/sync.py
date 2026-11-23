#!/usr/bin/env python3
"""Delta-copy files over SSH into an owned destination. Resumable, no deletions."""

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess

ROOT = Path(__file__).resolve().parents[2]
SD2_SYNC = PurePosixPath('/mnt/sdcard/rerac/lab/sync')

# The receiver opens the destination only after this check, including on retry.
# muOS has Python and rsync but generic SSH targets only need rsync.
SSH_GUARD = r'''
root=$1
shift
check=$root
while [ "$check" != / ]; do
    if [ -L "$check" ] || { [ -e "$check" ] && [ ! -d "$check" ]; }; then
        echo "Destination path is linked or not a directory" >&2
        exit 2
    fi
    check=${check%/*}
    [ -n "$check" ] || check=/
done
if [ -d "$root" ]; then
    unsafe=$(find "$root" \( -type l -o \( -type f -links +1 \) \) -print) || exit 2
    if [ -n "$unsafe" ]; then
        echo "Destination contains symlinks or hard-linked files" >&2
        exit 2
    fi
fi
exec rsync "$@"
'''

SD2_GUARD = '''
import os, sys
from pathlib import Path
root = Path(sys.argv.pop(1))
rows = [row.split() for row in Path("/proc/mounts").read_text().splitlines()]
matches = [row for row in rows if row[1] == "/mnt/sdcard"]
if (len(matches) != 1 or matches[0][:3] != ["/dev/mmcblk1p1", "/mnt/sdcard", "vfat"]
        or not "rw" in matches[0][3].split(",") or "noexec" in matches[0][3].split(",")):
    raise SystemExit("Expected mounted writable executable SD2")
if any(p.is_symlink() for p in (root, *root.parents)):
    raise SystemExit("SD2 transfer target follows a symlink")
root.mkdir(parents=True, exist_ok=True)
if any(p.is_symlink() for p in root.rglob("*")):
    raise SystemExit("SD2 transfer target contains a symlink")
os.execvp("rsync", ["rsync", *sys.argv[1:]])
'''


def safe_remote_path(value):
    path = PurePosixPath(value)
    if (not path.is_absolute() or path == PurePosixPath('/')
            or str(path) != value.rstrip('/') or '..' in path.parts):
        raise ValueError('Use an absolute destination directory below the remote root')
    return path


def command(source, target, destination, *, console=False, dry_run=False, ssh=None):
    original = Path(source)
    if original.is_symlink():
        raise ValueError('Use a regular source file or directory')
    source = original.resolve(strict=True)
    if not source.is_file() and not source.is_dir():
        raise ValueError('Use a regular source file or directory')
    if source.is_dir():
        for path in source.rglob('*'):
            if path.is_symlink() or not (path.is_file() or path.is_dir()):
                raise ValueError(f'Source entry is not a regular file or directory: {path}')
    path = safe_remote_path(destination)
    if not re.fullmatch(r'(?:[A-Za-z0-9_.-]+@)?(?:[A-Za-z0-9][A-Za-z0-9_.-]*|\[[0-9A-Fa-f:]+\])', target):
        raise ValueError('Use a hostname, SSH alias, or user@host')
    options = ['--recursive', '--times', '--checksum', '--inplace', '--no-whole-file',
               '--protect-args', '--itemize-changes', '--stats', '--timeout=120']
    if dry_run:
        options.append('--dry-run')
    if console:
        if not path.is_relative_to(SD2_SYNC) or path == SD2_SYNC:
            raise ValueError(f'Use an owned transfer directory below {SD2_SYNC}')
        if dry_run:
            guard = SD2_GUARD.replace('root.mkdir(parents=True, exist_ok=True)', '')
        else:
            guard = SD2_GUARD
        options += ['--rsync-path=' + shlex.join(['python3', '-B', '-c', guard, str(path)])]
    else:
        options += ['--perms', '--rsync-path=' + shlex.join(['sh', '-c', SSH_GUARD, 'rerac-sync', str(path)])]
    if ssh:
        options += ['-e', shlex.join(ssh)]
    return ['rsync', *options, '--', str(source) + ('/' if source.is_dir() else ''),
            f'{target}:{path}/']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path, help='File, or directory whose contents will be copied')
    parser.add_argument('destination', help='host:/absolute/directory or /mnt/sdcard/rerac/lab/sync/NAME with --console')
    parser.add_argument('--console', action='store_true', help='Use the enrolled RG40XX H and validate its SD2 mount')
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    env = dict(os.environ)
    try:
        if args.console:
            import sys
            sys.path.insert(0, str(ROOT / 'tools/handheld/src'))
            from main import ssh_argv
            host = os.environ.get('RC_HANDHELD_HOST')
            if not host:
                config = ROOT / 'work/handheld/workflow.json'
                if not config.is_file():
                    raise ValueError('Configure the handheld workflow or supply RC_HANDHELD_HOST')
                host = json.loads(config.read_text())['host']
            key = ROOT / 'work/handheld/access' / (hashlib.sha256(host.encode()).hexdigest()[:24] + '.known_hosts')
            if not key.is_file() or not key.stat().st_size:
                raise ValueError('Console transfer requires its enrolled SSH host key')
            target, destination = 'root@' + (f'[{host}]' if ':' in host else host), args.destination
            ssh = ssh_argv(host, key, '')[:-2]
            env['SSHPASS'] = env.pop('RC_HANDHELD_PASSWORD', 'root')
        else:
            host, separator, destination = args.destination.rpartition(':/')
            if not separator:
                raise ValueError('Use host:/absolute/directory as the destination')
            target, destination = host, '/' + destination
            ssh = ['ssh', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8']
        return subprocess.run(command(args.source, target, destination, console=args.console,
                                      dry_run=args.dry_run, ssh=ssh), env=env, check=False).returncode
    except (KeyError, OSError, ValueError) as error:
        parser.exit(2, f'copy failed: {error}\n')


if __name__ == '__main__':
    raise SystemExit(main())
