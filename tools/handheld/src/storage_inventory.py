"""Resumable final inventory of a finished game run and its immutable inputs."""
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess

from common import REPO, write_json


def reference_request(reference, profile):
    reference = Path(reference).resolve(strict=True)
    if not reference.is_relative_to(REPO / 'work/handheld') or any(p.is_symlink() for p in [reference, *reference.parents]):
        raise ValueError('Inventory needs an owned physical run reference')
    if json.loads((reference / 'profile.json').read_text()) != profile:
        raise ValueError('Inventory reference profile differs')
    origin = json.loads((reference / 'device-request.json').read_text())
    result = json.loads((reference / 'device-result.json').read_text())
    if result.get('passed') is not True or result.get('device_path') != '/mnt/sdcard/rerac/lab/runs/' + reference.name:
        raise ValueError('Inventory requires completed remote execution')
    if not re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-device-game-[a-f0-9]{12}', reference.name):
        raise ValueError('Inventory needs a physical game run')
    entries = [{'name': reference.name, 'kind': 'runs'}]
    for key in ('game_release_id', 'runtime_release_id'):
        identifier = origin[key]
        if not re.fullmatch('[a-f0-9]{64}', identifier):
            raise ValueError('Invalid immutable inventory input')
        entries.append({'name': 'sha256-' + identifier, 'kind': 'releases'})
    return {'entries': entries, 'boot_id': json.loads((reference / 'device/preflight.json').read_text())['boot_id']}


def receive(run, request, result):
    if result.get('device_writes') is not False or result.get('boot_id') != request['boot_id'] or len(result.get('entries', [])) != len(request['entries']):
        raise ValueError('Incomplete read-only inventory')
    for expected, entry in zip(request['entries'], result['entries']):
        if any(entry.get(k) != v for k, v in expected.items()) or entry.get('device_path') != '/mnt/sdcard/rerac/lab/' + expected['kind'] + '/' + expected['name']:
            raise ValueError('Inventory returned a different owned path')
        folder = run / 'metadata' / expected['name']
        folder.mkdir(parents=True, exist_ok=False)
        for name, encoded in entry.pop('metadata').items():
            if name not in ('manifest.json', 'inventory.json', 'result.json', 'deployment.json', 'build-info.json'):
                raise ValueError('Unexpected inventory metadata')
            data = base64.b64decode(encoded, validate=True)
            record = entry['files'][name]
            if len(data) != record['size'] or hashlib.sha256(data).hexdigest() != record['sha256']:
                raise ValueError('Inventory metadata hash mismatch')
            (folder / name).write_bytes(data)
        if entry['file_count'] != len(entry['files']) or entry['total_bytes'] != sum(v['size'] for v in entry['files'].values()):
            raise ValueError('Inventory counts differ')
        for name, record in entry['files'].items():
            path = PurePosixPath(name)
            if path.is_absolute() or '..' in path.parts or str(path) != name or not re.fullmatch('[a-f0-9]{64}', record['sha256']):
                raise ValueError('Unsafe inventory file record')
    result['passed'] = True
    write_json(run / 'storage-retrieval-result.json', result)


def collect(run, profile, reference, ssh_argv, *, confirm_menu=True):
    request = reference_request(reference, profile)
    write_json(run / 'inventory-request.json', request)
    host = os.environ.get('RC_HANDHELD_HOST', '192.0.2.11')
    known = REPO / 'work/handheld/access' / (hashlib.sha256(host.encode()).hexdigest()[:24] + '.known_hosts')
    if not known.is_file() or not known.stat().st_size:
        raise ValueError('Inventory needs the enrolled host key')
    source = (REPO / 'tools/handheld/probes/storage_inventory.py').read_text()
    source += '\nprint(json.dumps(snapshot(json.loads(' + repr(json.dumps(request)) + '))))\n'
    (run / 'device-script.py').write_text(source)
    with (run / 'inventory-response.json').open('xb') as output, (run / 'ssh.log').open('xb') as errors:
        status = subprocess.run(ssh_argv(host, known, 'timeout 180 python3 -B -', bulk=True), input=source.encode(), stdout=output,
                                stderr=errors, timeout=200, env=dict(os.environ, SSHPASS=os.environ.get('RC_HANDHELD_PASSWORD', 'root')))
    if status.returncode:
        return ['Final SD2 inventory failed; inspect SSH log']
    receive(run, request, json.loads((run / 'inventory-response.json').read_text()))
    if confirm_menu:
        import device
        post = run / 'postcheck'
        post.mkdir()
        errors = device.status(post, profile, ssh_argv, settle_seconds=5)
        if not errors and (not json.loads((post / 'status-summary.json').read_text())['native_menu_ready'] or
                           any(row['boot_id'] != request['boot_id'] for row in json.loads((post / 'status.json').read_text())['snapshots'])):
            errors.append('Native menu/boot changed after final inventory')
        return errors
    return []
