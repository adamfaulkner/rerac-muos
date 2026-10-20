"""Stock ALSA/PipeWire connection probe. No PCM samples or mixer changes."""

import base64
import ctypes
import datetime
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys


PCM_PROBE = '''import ctypes,json
from pathlib import Path
alsa=ctypes.CDLL('/usr/lib/libasound.so.2')
alsa.snd_pcm_open.argtypes=[ctypes.POINTER(ctypes.c_void_p),ctypes.c_char_p,ctypes.c_int,ctypes.c_int]
alsa.snd_pcm_open.restype=ctypes.c_int
alsa.snd_pcm_close.argtypes=[ctypes.c_void_p]
alsa.snd_pcm_close.restype=ctypes.c_int
alsa.snd_strerror.argtypes=[ctypes.c_int]
alsa.snd_strerror.restype=ctypes.c_char_p
pcm=ctypes.c_void_p()
# SND_PCM_STREAM_PLAYBACK=0, SND_PCM_NONBLOCK=1. Do not configure or write PCM.
opened=alsa.snd_pcm_open(ctypes.byref(pcm),b'default',0,1)
result={'open_result':opened,'error':alsa.snd_strerror(opened).decode() if opened<0 else None}
result['loaded_libraries']=sorted({line.split()[-1] for line in Path('/proc/self/maps').read_text().splitlines() if any(name in line for name in ['libasound','libpipewire','libspa-'])})
result['close_result']=alsa.snd_pcm_close(pcm) if opened==0 else None
print(json.dumps(result))
'''


def owner():
    status = Path('/proc/asound/card0/pcm0p/sub0/status').read_text()
    match = re.search(r'^owner_pid\s*:\s*(\d+)', status, re.M)
    if not match:
        raise ValueError('Expected existing muOS PipeWire hardware owner')
    pid = int(match[1])
    root = Path('/proc') / str(pid)
    argv = [p.decode() for p in (root / 'cmdline').read_bytes().split(b'\0') if p]
    if not argv or Path(argv[0]).name != 'pipewire':
        raise ValueError('Hardware audio is owned by another application')
    start = (root / 'stat').read_text().split(') ', 1)[1].split()[19]
    return {'pid': pid, 'start': start, 'argv': argv}


def execute(request, collect, helpers):
    mount, inventory = helpers['verify_device'](request, collect)
    if Path('/opt/muos/config/system/foreground_process').read_text().strip() != 'muxfrontend':
        raise ValueError('Audio routing probe requires the idle native menu')
    if not stat.S_ISSOCK(Path('/run/pipewire-0').stat().st_mode):
        raise ValueError('Expected existing muOS PipeWire pathname socket')
    pinned = {record['path']: record['sha256'] for record in request['runtime_files']}
    library = '/usr/lib/libasound.so.2'
    if library not in pinned or helpers['digest'](Path(library)) != pinned[library]:
        raise ValueError('Stock ALSA library differs from pinned runtime')
    before = owner()
    params = Path('/proc/asound/card0/pcm0p/sub0/hw_params').read_text()
    config = helpers['digest'](Path('/etc/asound.conf'))
    root = helpers['run_path'](request['run_id'])
    helpers['directories'](root.parent)
    root.mkdir(exist_ok=False)
    helpers['json_file'](root / 'manifest.json', {
        'schema': 1, 'kind': 'rerac-owned-device-run', 'device_path': str(root),
        'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'host_evidence': request['host_evidence'],
        'purpose': 'Open/close stock ALSA default with private XDG and explicit PipeWire discovery; no audio samples',
        'mount': mount, 'owned_paths': ['manifest.json', 'inventory.json', 'pcm-open.py',
            'private-xdg.log', 'private-xdg.json', 'pipewire-runtime.log', 'pipewire-runtime.json', 'scratch/', 'result.json'],
        'cleanup': 'After retrieval remove only this exact run; preserve all shared releases, datasets and user files.'})
    helpers['json_file'](root / 'inventory.json', inventory)
    script = root / 'pcm-open.py'
    with script.open('x') as target:
        target.write(PCM_PROBE)
    scratch = root / 'scratch'
    for name in ['home', 'runtime', 'cache', 'config', 'data', 'tmp']:
        (scratch / name).mkdir(parents=True, exist_ok=False)
    cases = []
    for name in ['private-xdg', 'pipewire-runtime']:
        env = {key: value for key, value in os.environ.items()
               if not key.startswith(('ALSA_', 'PIPEWIRE_', 'PULSE_', 'XDG_', 'LD_', 'PYTHON'))}
        env.update(HOME=str(scratch / 'home'), XDG_RUNTIME_DIR=str(scratch / 'runtime'),
                   XDG_CACHE_HOME=str(scratch / 'cache'), XDG_CONFIG_HOME=str(scratch / 'config'),
                   XDG_DATA_HOME=str(scratch / 'data'), TMPDIR=str(scratch / 'tmp'))
        if name == 'pipewire-runtime':
            env['PIPEWIRE_RUNTIME_DIR'] = '/run'
        result = {'case': name, 'environment': {key: value for key, value in env.items()
                                               if key.startswith(('ALSA_', 'PIPEWIRE_', 'XDG_'))}}
        with (root / (name + '.log')).open('xb') as log:
            try:
                child = subprocess.run(['/usr/bin/python3', '-B', str(script)], env=env,
                                       stdout=subprocess.PIPE, stderr=log, timeout=15, check=False)
                result.update(exit_code=child.returncode, pcm=json.loads(child.stdout))
            except (subprocess.TimeoutExpired, ValueError) as error:
                result['error'] = str(error)
        helpers['json_file'](root / (name + '.json'), result)
        cases.append(result)
    report = {'schema': 1, 'kind': 'rerac-stock-audio-routing', 'device_path': str(root),
              'cases': cases, 'owner_before': before, 'owner_after': owner(),
              'hw_params_before': params,
              'hw_params_after': Path('/proc/asound/card0/pcm0p/sub0/hw_params').read_text(),
              'config_before': config, 'config_after': helpers['digest'](Path('/etc/asound.conf')),
              'samples_written': 0, 'scope': 'Stock OS library connection only; not private namespace/Westonpack closure, rodio, mixer PCM or physical playback'}
    helpers['json_file'](root / 'result.json', report)
    files = {}
    for path in root.rglob('*'):
        if path.is_dir():
            continue
        if path.is_symlink() or path.parent != root or not stat.S_ISREG(path.stat().st_mode) or path.stat().st_size > 1024**2:
            raise ValueError('Unexpected audio probe output; preserve exact run for inspection')
        data = path.read_bytes()
        files[path.name] = {'size': len(data), 'sha256': helpers['digest'](path),
                            'base64': base64.b64encode(data).decode()}
    return {'report': report, 'files': files}
