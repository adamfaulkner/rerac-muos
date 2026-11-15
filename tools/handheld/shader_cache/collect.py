"""Collect one owned benchmark over SSH; retain transfer failures on the host."""
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile

from common import work, repo, ssh, ssh_env, valid_name
name = sys.argv[1]
valid_name(name)
out = work / name
if not (out / 'device-queue.py').is_file():
    raise ValueError('Expected existing host queue record')
files = ('performance.json', 'last-game.log', 'frame.png', 'controller-result.json', 'namespace.json', 'manifest.json')
if all((out / item).is_file() for item in files):
    print('All six artifacts already collected: ' + name)
    raise SystemExit(0)
remote = '''import io,json,sys,tarfile,time
from pathlib import Path
root=Path('/mnt/sdcard/rerac/lab/runs')/NAME
files=FILES
if root.is_symlink() or not root.is_dir(): raise RuntimeError('Missing owned run')
manifest=json.loads((root/'manifest.json').read_text())
if manifest.get('kind')!='rerac-native-resolution-comparison' or manifest.get('save_dir')!='0': raise RuntimeError('Unexpected manifest')
deadline=time.monotonic()+180
while not all((root/f).is_file() for f in files) and time.monotonic()<deadline:
    time.sleep(2)
available=[f for f in files if (root/f).is_file()]
meta={'run':NAME,'available':available,'missing':[f for f in files if f not in available]}
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|') as archive:
    for filename in available:
        path=root/filename
        if path.is_symlink() or path.stat().st_size>16*1024*1024: raise RuntimeError('Unexpected artifact')
        data=path.read_bytes()
        item=tarfile.TarInfo(filename); item.size=len(data)
        archive.addfile(item,io.BytesIO(data))
    data=json.dumps(meta).encode()
    item=tarfile.TarInfo('collection.json'); item.size=len(data)
    archive.addfile(item,io.BytesIO(data))
'''.replace('NAME', repr(name)).replace('FILES', repr(files))
env = ssh_env()
try:
    result = subprocess.run(ssh, input=remote.encode(), capture_output=True, timeout=205, env=env)
    stdout, stderr, code = result.stdout, result.stderr, result.returncode
except subprocess.TimeoutExpired as error:
    stdout, stderr, code = error.stdout or b'', error.stderr or b'', 124
(out / 'collection-transfer.tar').write_bytes(stdout)
(out / 'collection-stderr.log').write_bytes(stderr)
(out / 'collection-status.json').write_text(json.dumps({'exit_code': code, 'bytes': len(stdout)}, indent=2))
if code:
    sys.stderr.buffer.write(stderr)
    raise SystemExit(code)
with tarfile.open(fileobj=io.BytesIO(stdout), mode='r:') as archive:
    for item in archive:
        if item.name not in (*files, 'collection.json') or not item.isfile() or item.size>16*1024*1024:
            raise ValueError('Unexpected streamed artifact')
        data = archive.extractfile(item).read()
        target = out / item.name
        if target.exists() and target.read_bytes() != data:
            raise ValueError('Refusing to overwrite different frozen artifact: ' + item.name)
        target.write_bytes(data)
meta = json.loads((out / 'collection.json').read_text())
print(json.dumps(meta))
raise SystemExit(1 if meta['missing'] else 0)
