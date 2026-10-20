"""Separate bounded game-data receiver; never executes a candidate."""

import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sys

from deploy_run import HashedReader, unpack_payload, validate_records


MAXIMUM_BYTES = 8 * 1024**3


def stage_archive(request, collect, helpers):
    total = validate_fixture_files(request['files'])
    if type(request.get('archive_size')) is not int or not 0 < request['archive_size'] <= MAXIMUM_BYTES or not re.fullmatch('[a-f0-9]{64}', request.get('archive_sha256', '')):
        raise ValueError('Invalid bounded staged archive')
    mount, inventory = helpers['verify_device'](request, collect)
    free = os.statvfs(helpers['SD2'])
    if free.f_bavail * free.f_frsize < total + request['archive_size'] + 256 * 1024**2:
        raise ValueError('Insufficient SD2 space for archive plus complete decoded data')
    root = helpers['run_path'](request['run_id'])
    helpers['directories'](root.parent)
    root.mkdir(exist_ok=False)
    manifest = {'schema': 1, 'kind': 'rerac-owned-device-data-stage', 'purpose': 'Resumable private game-data archive upload; no extraction or execution', 'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'device_path': str(root), 'host_evidence': request['host_evidence'], 'mount': mount, 'dataset_id': request['dataset_id'], 'archive_size': request['archive_size'], 'archive_sha256': request['archive_sha256'], 'owned_paths': ['manifest.json', 'inventory.json', 'fixtures.tar.gz'], 'cleanup': 'Mutable incomplete transfer belongs only to this exact staging run. Preserve until dataset publication; afterward this exact run is disposable, independently of the shared gamedata dataset.'}
    helpers['json_file'](root / 'manifest.json', manifest)
    helpers['json_file'](root / 'inventory.json', inventory)
    return {'schema': 1, 'passed': True, 'stage_only': True, 'device_path': str(root), 'archive': str(root / 'fixtures.tar.gz'), 'manifest': manifest}


def deploy_staged(request, stage_id, collect, helpers):
    helpers['verify_device'](request, collect)
    stage = helpers['run_path'](stage_id)
    helpers['directories'](stage, create=False)
    if (stage / 'manifest.json').is_symlink():
        raise ValueError('Staged archive manifest is linked')
    manifest = json.loads((stage / 'manifest.json').read_text())
    if manifest.get('kind') != 'rerac-owned-device-data-stage' or manifest.get('device_path') != str(stage) or any(manifest.get(key) != request.get(key) for key in ['dataset_id', 'archive_size', 'archive_sha256']):
        raise ValueError('Staged archive ownership/expected bytes differ')
    archive = stage / 'fixtures.tar.gz'
    if archive.is_symlink() or not archive.is_file() or archive.stat().st_size != request['archive_size']:
        raise ValueError('Staged archive is missing, linked or incomplete')
    with archive.open('rb') as source:
        result = deploy(request, collect, source, helpers)
    return {**result, 'staged_archive': str(archive)}


def validate_fixture_files(files):
    total = validate_records(files, 4096, MAXIMUM_BYTES)
    if 'extract-info.json' not in files or any(name.casefold() == 'dataset.json' or name.startswith('cache/') for name in files):
        raise ValueError('Fixture manifest lacks format metadata or includes reserved/generated files')
    if any(row.get('executable') is not False or not re.fullmatch('[a-f0-9]{40}', row.get('sha1', '')) for row in files.values()):
        raise ValueError('Fixture records require SHA-1/256 and must not be executable')
    return total


def verify_dataset(dataset, files, dataset_id, digest, table_sha256):
    if dataset.is_symlink() or not dataset.is_dir():
        raise ValueError('Dataset must be an existing immutable directory')
    paths = list(dataset.rglob('*'))
    if any(path.is_symlink() for path in paths) or {str(path.relative_to(dataset)) for path in paths if path.is_file()} != {*files, 'dataset.json'}:
        raise ValueError('Existing dataset has links or a different file set')
    verified = 0
    total = sum(row['size'] for row in files.values())
    print(f'device dataset verification: 0/{len(files)} files, 0/{total} bytes', file=sys.stderr, flush=True)
    for number, (name, row) in enumerate(files.items(), 1):
        path = dataset / name
        if path.stat().st_size != row['size'] or digest(path) != row['sha256']:
            raise ValueError('Existing dataset bytes differ; refusing overwrite')
        verified += row['size']
        if number % 256 == 0 or number == len(files):
            print(f'device dataset verification: {number}/{len(files)} files, {verified}/{total} bytes', file=sys.stderr, flush=True)
    receipt = json.loads((dataset / 'dataset.json').read_text())
    if receipt.get('kind') != 'rerac-immutable-device-dataset' or receipt.get('dataset_id') != dataset_id or receipt.get('files') != files or receipt.get('device_path') != str(dataset) or receipt.get('table_sha256') != table_sha256:
        raise ValueError('Existing dataset provenance differs')


def deploy(request, collect, source, helpers):
    files = request['files']
    total = validate_fixture_files(files)
    dataset_id = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if request.get('dataset_id') != dataset_id or not re.fullmatch('[a-f0-9]{64}', request.get('table_sha256', '')):
        raise ValueError('Fixture manifest/table digest differs')
    if type(request.get('archive_size')) is not int or not 0 < request['archive_size'] <= MAXIMUM_BYTES:
        raise ValueError('Invalid bounded fixture archive size')
    mount, inventory = helpers['verify_device'](request, collect)
    dataset = helpers['SD2'] / 'rerac/gamedata/datasets' / ('sha256-' + dataset_id)
    helpers['directories'](dataset.parent, create=False)
    if dataset.exists() or dataset.is_symlink():
        verify_dataset(dataset, files, dataset_id, helpers['digest'], request['table_sha256'])
        return {'schema': 1, 'passed': True, 'reused': True, 'dataset_id': dataset_id, 'device_path': str(dataset)}
    available = os.statvfs(helpers['SD2'])
    if available.f_bavail * available.f_frsize < total + 256 * 1024**2:
        raise ValueError('Insufficient SD2 space for complete game-data deployment')
    helpers['directories'](dataset.parent)
    run = helpers['run_path'](request['run_id'])
    helpers['directories'](run.parent)
    run.mkdir(exist_ok=False)
    incoming = run / 'incoming'
    incoming.mkdir()
    helpers['json_file'](run / 'manifest.json', {'schema': 1, 'kind': 'rerac-owned-device-run', 'purpose': 'Private complete validated game-data upload; no cache, settings, saves or execution', 'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'device_path': str(run), 'host_evidence': request['host_evidence'], 'mount': mount, 'dataset_id': dataset_id, 'intended_dataset': str(dataset), 'files': files, 'table_sha256': request['table_sha256'], 'owned_paths': ['manifest.json', 'inventory.json', 'result.json', 'incoming/'], 'cleanup': 'Only this exact upload run and incomplete incoming tree are disposable. Preserve the published dataset and all user data; dataset dependencies have their own receipt.'})
    helpers['json_file'](run / 'inventory.json', inventory)
    try:
        reader = HashedReader(source, request['archive_size'])
        unpack_payload(incoming, files, reader, validator=validate_fixture_files)
        while reader.read(1024**2):
            pass
        if reader.count != request['archive_size'] or reader.hash.hexdigest() != request['archive_sha256']:
            raise ValueError('Fixture archive hash/size differs')
        info = json.loads((incoming / 'extract-info.json').read_text())
        if info.get('disc') != 'SCUS_971.99' or info.get('data_format') != 1 or type(info.get('ntsc_only')) is not bool:
            raise ValueError('Unsupported complete fixture data format')
        helpers['json_file'](incoming / 'dataset.json', {'schema': 1, 'kind': 'rerac-immutable-device-dataset', 'dataset_id': dataset_id, 'device_path': str(dataset), 'upload_run': str(run), 'host_evidence': request['host_evidence'], 'files': files, 'table_sha256': request['table_sha256'], 'extract_info': info, 'cleanup': 'Shared validated game data. Preserve while any run or installation depends on it; never remove gamedata/userdata parents as lab cleanup.'})
        incoming.rename(dataset)
        result = {'schema': 1, 'passed': True, 'reused': False, 'dataset_id': dataset_id, 'device_path': str(dataset), 'upload_run': str(run), 'bytes': total, 'files': len(files)}
    except Exception as error:
        result = {'schema': 1, 'passed': False, 'device_path': str(run), 'error': type(error).__name__ + ': ' + str(error)}
    helpers['json_file'](run / 'result.json', result)
    return result
