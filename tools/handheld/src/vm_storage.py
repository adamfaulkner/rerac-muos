"""Disposable guest-only FAT SD2 fixture and append-only evidence retrieval."""

import errno
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat


def digest(path):
    value = hashlib.sha256()
    with path.open('rb') as source:
        for block in iter(lambda: source.read(1024 * 1024), b''):
            value.update(block)
    return value.hexdigest()


def copy_files(source, destination):
    """Copy only ordinary owned files; matching existing evidence is untouched."""
    if source.is_symlink() or not source.is_dir() or destination.is_symlink():
        raise ValueError('Invalid VM evidence root')
    destination.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.rglob('*')):
        target = destination / path.relative_to(source)
        if path.is_symlink() or target.is_symlink():
            raise ValueError('Symlink in VM evidence')
        mode = path.stat().st_mode
        if stat.S_ISDIR(mode):
            target.mkdir(exist_ok=True)
        elif stat.S_ISREG(mode):
            if target.exists():
                if not target.is_file() or path.stat().st_size != target.stat().st_size or digest(path) != digest(target):
                    raise ValueError('Existing VM evidence differs: ' + str(target))
            else:
                with path.open('rb') as original, target.open('xb') as output:
                    shutil.copyfileobj(original, output)
        else:
            raise ValueError('Special file in VM evidence')


def prepare(root):
    if os.uname().machine != 'aarch64' or os.uname().release != '6.1.0-50-arm64' or not Path('/lab/vfat-request.json').is_file():
        raise RuntimeError('FAT SD2 fixture runs only in the disposable generic ARM guest')
    if not re.fullmatch(r'/mnt/sdcard/rerac/lab/runs/[0-9]{8}T[0-9]{6}Z-bridge-vm-[a-f0-9]{12}', str(root)) or any(path.is_symlink() for path in [root, *root.parents]):
        raise ValueError('Invalid disposable SD2 run path')
    mounts = [line.split() for line in Path('/proc/mounts').read_text().splitlines()]
    matches = [fields for fields in mounts if fields[1] == '/mnt/sdcard']
    if len(matches) != 1 or matches[0][0] != '/dev/vdb' or matches[0][2] != 'vfat' or 'rw' not in matches[0][3].split(',') or 'noexec' in matches[0][3].split(','):
        raise RuntimeError('Disposable SD2 is not the expected writable executable FAT virtual disk')
    root.mkdir(parents=True, exist_ok=False)
    copy_files(Path('/lab/owned'), root)
    link = root / 'unsupported-symlink'
    try:
        link.symlink_to(root / 'tmp')
    except OSError as error:
        rejected = error.errno
        if rejected not in [errno.EPERM, errno.EOPNOTSUPP]:
            raise
    else:
        link.unlink()
        raise RuntimeError('The supposed FAT filesystem unexpectedly supports symlinks')
    with (root / 'storage-scope.json').open('x') as output:
        json.dump({'passed': True, 'source': matches[0][0], 'mount': matches[0][1], 'filesystem': matches[0][2], 'options': matches[0][3], 'owned_root': str(root), 'symlink_errno': rejected, 'scope': 'New guest-only FAT virtual SD2 for normal runtime/foreground/loader files and evidence; separate fault/sentinel fixtures use the lab share; no physical card or host block device'}, output)
    with (root / 'manifest.json').open('x') as output:
        json.dump({'schema': 1, 'kind': 'rerac-owned-vm-sd2-run', 'purpose': 'Disposable FAT runtime/foreground/loader integration fixture', 'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'device_path': str(root), 'source_manifest_sha256': digest(Path('/lab/source.json')), 'profile_sha256': digest(Path('/lab/profile.json')), 'host_evidence_run': root.name, 'cleanup': 'Only this exact guest run and its new sd2-vfat.raw disk image are disposable; never target a physical card, the shared runtime, immutable base images or other runs'}, output)
