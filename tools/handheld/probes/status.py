"""Read-only device state for launch decisions and delayed menu checks."""

import hashlib
import json
import os
from pathlib import Path
import time


def inspect_status():
    result = {'utc': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
              'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
              'mounts': [line.split() for line in Path('/proc/mounts').read_text().splitlines() if line.split()[1] == '/mnt/sdcard'],
              'frontends': [], 'frameworks': [], 'owned_processes': [], 'owned_loops': [], 'ipc': {}, 'memory': {}}
    for path in Path('/proc').glob('[0-9]*'):
        try:
            args = [value.decode(errors='replace') for value in (path / 'cmdline').read_bytes().split(b'\0') if value]
            if not args:
                continue
            fields = (path / 'stat').read_text().split(') ', 1)[1].split()
            row = {'pid': int(path.name), 'argv': args, 'state': fields[0], 'parent': int(fields[1]), 'start': fields[19], 'wait': (path / 'wchan').read_text().strip()}
            if args[0].startswith('/opt/muos/frontend/mux'):
                result['frontends'].append(row)
            if '/opt/muos/script/mux/frontend.sh' in args:
                result['frameworks'].append(row)
            if any('/mnt/sdcard/rerac/lab/' in arg for arg in args):
                result['owned_processes'].append(row)
        except OSError:
            pass
    for path in Path('/sys/block').glob('loop*/loop/backing_file'):
        value = path.read_text().strip()
        if '/rerac/lab/' in value:
            result['owned_loops'].append({'path': str(path), 'backing': value})
    for name in ['/tmp/act_go', '/tmp/app_go', '/tmp/safe_quit', '/opt/muos/config/system/foreground_process', '/opt/muos/config/settings/power/screensaver']:
        path = Path(name)
        result['ipc'][name] = {'exists': path.exists(), 'text': path.read_text()[:4096] if path.is_file() and not path.is_symlink() else None}
    for line in Path('/proc/meminfo').read_text().splitlines():
        key, value = line.split(':', 1)
        if key in ['MemTotal', 'MemAvailable', 'CmaTotal', 'CmaFree', 'SwapTotal']:
            result['memory'][key] = value.strip()
    usage = os.statvfs('/mnt/sdcard')
    result['available_sd2_bytes'] = usage.f_bavail * usage.f_frsize
    return result


def report(settle_seconds=0, interval_seconds=1):
    if settle_seconds:
        time.sleep(settle_seconds)
    snapshots = []
    for sample in range(3):
        snapshots.append(inspect_status())
        if sample < 2:
            time.sleep(interval_seconds)
    scripts = {}
    for name in ['/opt/muos/script/mux/frontend.sh', '/opt/muos/script/var/func.sh']:
        path = Path(name)
        if path.is_file() and path.stat().st_size <= 256 * 1024:
            contents = path.read_bytes()
            scripts[name] = {'sha256': hashlib.sha256(contents).hexdigest(), 'contents': contents.decode(errors='replace')}
    return {'schema': 1, 'device_writes': False, 'snapshots': snapshots, 'firmware_scripts': scripts}
