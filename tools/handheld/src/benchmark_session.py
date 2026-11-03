"""Reuse prior dataset provenance without rechecking the game data."""

import json
from pathlib import Path
import re
import time


def seed_from_verified_run(seed, data, helpers):
    """Reuse a completed full verification as exploratory provenance.

    This reads historical run receipts, not the game data.
    """
    run_id = seed.get('run_id')
    if not isinstance(run_id, str) or not re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-device-game-[a-f0-9]{12}', run_id):
        raise ValueError('Invalid full-verification seed run')
    run = helpers['run_path'](run_id)
    helpers['directories'](run, create=False)
    paths = {name: run / name for name in
             ('preflight.json', 'dataset-verified.json', 'result.json', 'controller-result.json')}
    if any(path.is_symlink() or not path.is_file() for path in paths.values()):
        raise ValueError('Full-verification seed lacks ordinary run receipts')
    verified_path = paths['dataset-verified.json']
    if helpers['digest'](verified_path) != seed.get('dataset_verified_sha256'):
        raise ValueError('Full-verification seed receipt differs from host inventory')
    preflight = json.loads(paths['preflight.json'].read_text())
    verified = json.loads(verified_path.read_text())
    result = json.loads(paths['result.json'].read_text())
    controller = json.loads(paths['controller-result.json'].read_text())
    if (preflight.get('boot_id') != seed.get('boot_id')
            or verified.get('all_bytes_verified') is not True or 'session' in verified
            or verified.get('dataset') != str(helpers['SD2'] / 'rerac/gamedata/datasets' / ('sha256-' + data['dataset_id']))
            or verified.get('dataset_id') != data['dataset_id']
            or verified.get('table_sha256') != data['table_sha256']
            or verified.get('files') != len(data['files'])
            or result.get('passed') is not True
            or result.get('device_path') != str(run)
            or controller.get('passed') is not True or controller.get('forced') is not False
            or any(controller.get(key) != 0 for key in ('exit_code', 'application_exit_code', 'worker_exit_code'))):
        raise ValueError('Full-verification seed identity or lifecycle differs')
    verified_ns = verified_path.stat().st_mtime_ns
    return run_id, verified_ns / 1e9, verified.get('receipt_sha256')


def verify(identifier, request, dataset, data, datasets, helpers, mount):
    if not isinstance(identifier, str) or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_-]{0,63}', identifier):
        raise ValueError('Invalid exploratory session identifier')
    root = helpers['SD2'] / 'rerac/lab/sessions' / identifier
    helpers['directories'](root.parent)
    current = {'kind': 'rerac-exploratory-session', 'session': identifier,
               'mount': mount, 'dataset_id': data['dataset_id'],
               'table_sha256': data['table_sha256']}
    if root.exists():
        helpers['directories'](root, create=False)
        receipt = root / 'verification.json'
        if receipt.is_symlink() or not receipt.is_file():
            raise ValueError('Exploratory session lacks its verification receipt')
        previous = json.loads(receipt.read_text())
        identity = previous.get('identity', {})
        if any(identity.get(key) != current[key] for key in ('kind', 'session', 'dataset_id', 'table_sha256')):
            raise ValueError('Exploratory session provenance differs')
        return {'session': identifier, 'verification_mode': 'session-reused',
                'all_bytes_verified': False, 'full_verification_run': previous['full_verification_run'],
                'receipt_sha256': identity.get('dataset_receipt_sha256'),
                'scope': 'Prior provenance reused; game data was not rechecked'}
    seed = request.get('seed_reference')
    if seed is None:
        raise ValueError('A verified-run reference is required; repeat full dataset hashing is disabled')
    full_run, source_verified_at, receipt_sha256 = seed_from_verified_run(seed, data, helpers)
    mode = 'session-seeded'
    current['dataset_receipt_sha256'] = receipt_sha256
    root.mkdir(exist_ok=False)
    helpers['json_file'](root / 'verification.json', {'identity': current,
                         'verified_at': time.time(), 'full_verification_run': full_run,
                         'source_verified_at': source_verified_at, 'entry_mode': mode,
                         'cleanup': 'Owned exploratory metadata only; preserve shared datasets and releases'})
    return {'session': identifier, 'verification_mode': mode, 'all_bytes_verified': False,
            'full_verification_run': full_run, 'receipt_sha256': receipt_sha256,
            'scope': 'Prior provenance reused; game data was not rechecked'}
