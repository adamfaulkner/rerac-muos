"""Small read-only state queries and exact PGO scratch custody for workflow.py."""

import gzip
import json
from pathlib import Path
import re
import shutil
import sys


PORT = Path('/mnt/sdcard/rerac/port')
RELEASES = PORT.parent / 'lab/releases'


def idle():
    check_mount(Path('/proc/mounts').read_text())
    if (Path('/opt/muos/config/system/foreground_process').read_text().strip() != 'muxfrontend'
            or any(Path(name).exists() or Path(name).is_symlink()
                   for name in ('/tmp/app_go', '/tmp/rom_go', '/tmp/safe_quit'))):
        raise RuntimeError('Return the handheld to its idle muOS menu')
    for path in Path('/proc').glob('[0-9]*/exe'):
        try:
            executable = path.readlink()
        except OSError:
            continue
        if str(executable).startswith(str(PORT.parent / 'lab') + '/') or executable.name == 'rerac.aarch64':
            raise RuntimeError('A ReRAC process is active')


def state(session, dataset_id):
    idle()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', session):
        raise ValueError('Invalid session name')
    session_dir = PORT.parent / 'lab/sessions' / session
    directories(session_dir, create=False)
    receipt = session_dir / 'verification.json'
    if receipt.is_symlink() or not receipt.is_file():
        raise ValueError('The prior dataset session receipt is unavailable on SD2')
    identity = json.loads(receipt.read_text())['identity']
    if (identity.get('kind') != 'rerac-exploratory-session' or identity.get('session') != session
            or identity.get('dataset_id') != dataset_id):
        raise ValueError('The recorded dataset session differs from setup')
    directories(PORT, create=False)
    directories(RELEASES, create=False)
    installation = PORT / 'installation.json'
    if installation.is_symlink():
        raise ValueError('Installation record is linked')
    request = json.loads(installation.read_text())['request']
    installed = request['executable']
    if not re.fullmatch(r'/mnt/sdcard/rerac/lab/releases/sha256-[0-9a-f]{64}/rerac\.aarch64', installed):
        raise ValueError('Expected an existing native ReRAC Ports installation')
    games = []
    for release in sorted(RELEASES.iterdir()):
        if release.is_symlink() or not re.fullmatch(r'sha256-[0-9a-f]{64}', release.name):
            continue
        manifest = release / 'deployment.json'
        if manifest.is_symlink() or not manifest.is_file():
            continue
        records = json.loads(manifest.read_text())
        if (records.get('kind') != 'rerac-immutable-device-release'
                or records.get('device_path') != str(release)
                or records.get('release_id') != release.name.removeprefix('sha256-')):
            continue
        executable = records.get('files', {}).get('rerac.aarch64')
        if executable and (release / 'rerac.aarch64').is_file() and not (release / 'rerac.aarch64').is_symlink():
            games.append({'release_id': records['release_id'], 'executable': executable,
                          'mtime': manifest.stat().st_mtime})
    return {'installed': installed, 'sha256': request['executable_sha256'], 'games': games}


def scratch(run_id, size):
    idle()
    run = run_path(run_id)
    directory = Path('/run') / ('rerac-pgo-' + run_id)
    directories(run, create=False)
    directories(directory, create=False)
    if not any(row.split()[1:3] == ['/run', 'tmpfs'] for row in Path('/proc/mounts').read_text().splitlines()):
        raise RuntimeError('PGO scratch is not on the expected tmpfs')
    ready = run / 'pgo-ready.json'
    controller = run / 'controller-result.json'
    if ready.is_symlink() or controller.is_symlink():
        raise ValueError('PGO run records must be regular files')
    profile = directory / 'game.profraw'
    expected = {'profile': str(profile), 'size': size, 'exit_code': 0}
    if (json.loads(ready.read_text()) != expected or json.loads(controller.read_text()).get('passed') is not True
            or set(directory.iterdir()) != {profile} or profile.is_symlink()
            or not profile.is_file() or not 0 < profile.stat().st_size == size <= 160 * 1024**2):
        raise ValueError('PGO profile is missing, incomplete or belongs to a different run')
    return profile


def stream_profile(run_id, size):
    profile = scratch(run_id, size)
    with profile.open('rb') as source, gzip.GzipFile(fileobj=sys.stdout.buffer, mode='wb', compresslevel=1) as output:
        shutil.copyfileobj(source, output, 1024**2)


def remove_profile(run_id, size, sha):
    profile = scratch(run_id, size)
    if digest(profile) != sha:
        raise ValueError('Retrieved PGO profile differs from device bytes')
    profile.unlink()
    profile.parent.rmdir()
    print(json.dumps({'removed': str(profile), 'sha256': sha}))
