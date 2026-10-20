"""Read-only final inventory, including the result written after artifact capture."""
import base64
import hashlib
import json
from pathlib import Path
import stat
import time


def snapshot(request):
    mount = [line.split() for line in Path('/proc/mounts').read_text().splitlines() if line.split()[1] == '/mnt/sdcard']
    assert len(mount) == 1 and mount[0][0] == '/dev/mmcblk1p1' and 'rw' in mount[0][3].split(',')
    assert Path('/proc/sys/kernel/random/boot_id').read_text().strip() == request['boot_id']
    assert Path('/opt/muos/config/system/foreground_process').read_text().strip() == 'muxfrontend'
    for path in Path('/sys/block').glob('loop*/loop/backing_file'):
        assert '/rerac/lab/' not in path.read_text()
    result = {'device_writes': False, 'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
              'boot_id': request['boot_id'], 'mount': mount[0], 'entries': []}
    for entry in request['entries']:
        root = Path('/mnt/sdcard/rerac/lab') / entry['kind'] / entry['name']
        assert root.is_dir() and all(not p.is_symlink() for p in [root, *root.parents])
        files, metadata = {}, {}
        paths = sorted(root.rglob('*'))
        assert len(paths) <= 4096
        for path in paths:
            assert not path.is_symlink()
            if path.is_dir():
                continue
            assert stat.S_ISREG(path.stat().st_mode)
            digest = hashlib.sha256()
            with path.open('rb') as source:
                for block in iter(lambda: source.read(1048576), b''):
                    digest.update(block)
            name = path.relative_to(root).as_posix()
            files[name] = {'size': path.stat().st_size, 'sha256': digest.hexdigest()}
            if name in ('manifest.json', 'inventory.json', 'result.json', 'deployment.json', 'build-info.json'):
                assert files[name]['size'] <= 2 * 1024**2
                metadata[name] = base64.b64encode(path.read_bytes()).decode()
        result['entries'].append({**entry, 'device_path': str(root), 'files': files, 'metadata': metadata,
                                  'file_count': len(files), 'total_bytes': sum(v['size'] for v in files.values())})
    result['storage_counts'] = {kind: len(list((Path('/mnt/sdcard/rerac/lab') / kind).iterdir())) for kind in ('runs', 'releases')}
    return result
