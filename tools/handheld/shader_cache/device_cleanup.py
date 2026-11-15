"""Remove only explicitly listed completed benchmark wrappers from SD2."""
import fcntl
import json
from pathlib import Path
import shutil
import sys
import re

port = Path('/mnt/sdcard/rerac/port')
base = Path('/mnt/sdcard/rerac/lab/runs')
names = json.load(sys.stdin)
if not any(row[1] == '/mnt/sdcard' and 'rw' in row[3].split(',') for row in (line.split() for line in Path('/proc/mounts').read_text().splitlines())):
    raise RuntimeError('SD2 is not mounted read/write')
with (port / 'play.lock').open('a') as lock:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    for name in names:
        if not re.fullmatch(r"shader-cache-[a-zA-Z0-9_-]+-level(?:0[0-9]|1[0-8])-(?:sweep|pull|pause|menu|firstuse)", name):
            raise ValueError('Unexpected benchmark path')
        target = base / name
        if target.is_symlink(): raise ValueError('Unexpected symlink')
        if not target.exists(): continue
        info = json.loads((target / 'manifest.json').read_text())
        if info.get('kind') != 'rerac-native-resolution-comparison' or info.get('save_dir') != '0':
            raise ValueError('Unexpected run manifest')
        result = json.loads((target / 'controller-result.json').read_text())
        if result.get('forced') or not result.get('runtime_clean'):
            raise RuntimeError('Run did not finish cleanly')
        shutil.rmtree(target)
        print('removed', target)
