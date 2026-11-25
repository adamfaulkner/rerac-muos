"""Switch an idle existing SD2 Ports installation to a published native build.

Read a small JSON payload from stdin; print a before/after receipt for host
retention. The game/runtime releases must already be deployed. No data scan,
runtime-image transfer or save migration is performed. Optional brightness sets
the supported display curve without changing the player's other settings.
Set preserve_settings=true for a bug-fix update that keeps all existing game
preferences and performance configuration; unchanged files are not rewritten.
"""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import sys

PORT = Path('/mnt/sdcard/rerac/port')


def native_settings(text):
    desired = dict(resolution='window', aspect='4:3', fullscreen='1',
                   anti_aliasing='off', detail='reduced', textures='original')
    lines = []
    seen = set()
    for line in text.splitlines():
        key = line.split('=', 1)[0].strip() if '=' in line and not line.lstrip().startswith('#') else None
        if key in desired:
            if key not in seen:
                lines.append(f'{key} = {desired[key]}')
                seen.add(key)
        else:
            lines.append(line)
    lines.extend(f'{key} = {value}' for key, value in desired.items() if key not in seen)
    return '\n'.join(lines) + '\n'


def main(payload=None):
    if payload is None:
        payload = json.load(sys.stdin)
    required = {'expected_executable', 'executable', 'sha256'}
    if not required <= set(payload) or set(payload) - required - {'preserve_settings', 'brightness', 'launcher', 'readme'}:
        raise ValueError('Unexpected update payload')
    preserve_settings = payload.get('preserve_settings', 'launcher' not in payload)
    if not isinstance(preserve_settings, bool):
        raise ValueError('preserve_settings must be a boolean')
    if 'brightness' in payload and payload['brightness'] not in ('0', '1', '2'):
        raise ValueError('Brightness must be 0, 1 or 2')
    for key in ('expected_executable', 'executable'):
        if not re.fullmatch(r'/mnt/sdcard/rerac/lab/releases/sha256-[a-f0-9]{64}/rerac\.aarch64', payload[key]):
            raise ValueError('Expected published SD2 game release')
    if not re.fullmatch(r'[a-f0-9]{64}', payload['sha256']):
        raise ValueError('Invalid candidate executable digest')
    mounts = [row for row in (line.split() for line in Path('/proc/mounts').read_text().splitlines())
              if row[1] == '/mnt/sdcard']
    if (len(mounts) != 1 or mounts[0][:3] != ['/dev/mmcblk1p1', '/mnt/sdcard', 'vfat']
            or 'rw' not in mounts[0][3].split(',') or 'noexec' in mounts[0][3].split(',')):
        raise RuntimeError('Expected mounted writable executable SD2')
    executable = Path(payload['executable'])
    for path in [PORT, *PORT.parents, PORT / 'play.lock', executable, *executable.parents]:
        if path.is_symlink(): raise ValueError('Unexpected installation symlink')
    if not executable.is_file(): raise ValueError('Deploy the candidate first')
    digest = hashlib.sha256()
    with executable.open('rb') as source:
        for block in iter(lambda: source.read(1024**2), b''):
            digest.update(block)
    if digest.hexdigest() != payload['sha256']:
        raise ValueError('Published executable differs from the requested build')
    with (PORT / 'play.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if Path('/opt/muos/config/system/foreground_process').read_text().strip() != 'muxfrontend':
            raise RuntimeError('Do not update an active application')
        if any(Path(path).exists() for path in ('/tmp/app_go', '/tmp/rom_go', '/tmp/safe_quit')):
            raise RuntimeError('A native launch is pending')
        names = ('installation.json', 'settings.toml', 'rerac_port.py', 'README.md', 'brightness.txt')
        before = {}
        for name in names:
            path = PORT / name
            if path.is_symlink(): raise ValueError('Unexpected installation symlink')
            before[name] = path.read_text() if path.exists() else None
        config = json.loads(before['installation.json'])
        if config['request']['executable'] != payload['expected_executable']:
            raise RuntimeError('Installed selection changed since preparation')
        config['request']['executable'] = payload['executable']
        config['request']['executable_sha256'] = payload['sha256']
        performance = config['request']['game'].get('performance')
        if not preserve_settings and performance is not None:
            performance.update(height=480, aa='off', minimal_detail=False, audio=True)
        after = {'installation.json': json.dumps(config, indent=2) + '\n'}
        for key, filename in (('launcher', 'rerac_port.py'), ('readme', 'README.md')):
            if key in payload:
                after[filename] = payload[key]
        if 'brightness' in payload:
            after['brightness.txt'] = payload['brightness'] + '\n'
        if not preserve_settings:
            after['settings.toml'] = native_settings(before['settings.toml'] or '')
        if 'rerac_port.py' in after:
            compile(after['rerac_port.py'], str(PORT / 'rerac_port.py'), 'exec')
        # Stage all small files first, then publish the executable selection last.
        staged = []
        try:
            for name, text in after.items():
                if text == before[name]: continue
                target = PORT / (name + '.native-update.tmp')
                with target.open('x') as output:
                    output.write(text)
                    output.flush()
                    os.fsync(output.fileno())
                staged.append(target)
            for name in ('settings.toml', 'rerac_port.py', 'README.md', 'brightness.txt', 'installation.json'):
                if name in after and after[name] != before[name]:
                    os.replace(PORT / (name + '.native-update.tmp'), PORT / name)
        finally:
            for path in staged:
                if path.exists(): path.unlink()
        print(json.dumps({'updated': True, 'before': before, 'after': after,
                          'runtime_controller_unchanged': config['controller'],
                          'save_directory_untouched': str(PORT / 'memcard')}), flush=True)


if __name__ == '__main__':
    main()
