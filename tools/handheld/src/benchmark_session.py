"""Explicitly exploratory dataset reuse; never full-byte acceptance evidence."""

import json
from pathlib import Path
import re
import stat
import time


def fingerprint(dataset, files):
    paths = list(dataset.rglob('*'))
    if any(p.is_symlink() for p in [dataset, *dataset.parents, *paths]):
        raise ValueError('Exploratory dataset contains a symlink')
    actual = {str(p.relative_to(dataset)) for p in paths if p.is_file()}
    if actual != {*files, 'dataset.json'}:
        raise ValueError('Exploratory dataset file set changed')
    result = {}
    for name in sorted(actual):
        info = (dataset / name).stat()
        if not stat.S_ISREG(info.st_mode) or name in files and info.st_size != files[name]['size']:
            raise ValueError('Exploratory dataset type or size changed')
        result[name] = [info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns]
    return result


def verify(identifier, request, dataset, data, datasets, helpers, mount):
    if not isinstance(identifier, str) or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]{0,63}', identifier):
        raise ValueError('Invalid exploratory session identifier')
    root = helpers['SD2'] / 'rerac/lab/sessions' / identifier
    helpers['directories'](root.parent)
    current = {'kind': 'rerac-exploratory-session', 'session': identifier,
               'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
               'mount': mount, 'dataset_id': data['dataset_id'],
               'table_sha256': data['table_sha256'], 'dataset_receipt_sha256': helpers['digest'](dataset / 'dataset.json')}
    before = fingerprint(dataset, data['files'])
    if root.exists():
        helpers['directories'](root, create=False)
        receipt = root / 'verification.json'
        if receipt.is_symlink() or not receipt.is_file():
            raise ValueError('Exploratory session lacks its verification receipt')
        previous = json.loads(receipt.read_text())
        if (previous.get('identity') != current or previous.get('fingerprint') != before
                or not 0 <= time.time() - previous.get('verified_at', 0) <= 7200):
            raise ValueError('Exploratory session changed or expired; start a new session')
        return {'session': identifier, 'verification_mode': 'session-metadata',
                'all_bytes_verified': False, 'full_verification_run': previous['full_verification_run'],
                'scope': 'Exploratory only; file metadata is not proof of unchanged bytes'}
    datasets['verify_dataset'](dataset, data['files'], data['dataset_id'], helpers['digest'], data['table_sha256'])
    if fingerprint(dataset, data['files']) != before:
        raise ValueError('Dataset changed during full session-entry verification')
    root.mkdir(exist_ok=False)
    helpers['json_file'](root / 'verification.json', {'identity': current, 'fingerprint': before,
                         'verified_at': time.time(), 'full_verification_run': request['run_id'],
                         'cleanup': 'Owned exploratory metadata only; preserve shared datasets and releases'})
    return {'session': identifier, 'verification_mode': 'session-full', 'all_bytes_verified': True,
            'full_verification_run': request['run_id'], 'scope': 'Exploratory session entry; full acceptance still requires an ordinary run'}
