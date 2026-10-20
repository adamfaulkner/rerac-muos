"""Prepare a small transport archive against an exact prior candidate."""

import hashlib
import json
import shutil
from pathlib import Path

from common import run_logged, sha256, write_json
from delta_run import validate_delta


def prepare(run, stage, files, base_stage, base_files):
    if not shutil.which('zstd'):
        raise ValueError('Delta preparation needs container-local zstd')
    operations, transport = {}, {}
    folder = run / 'delta'
    folder.mkdir()
    for index, (name, record) in enumerate(files.items()):
        if base_files.get(name) == record:
            operations[name] = {'mode': 'reuse', 'base': name}
            continue
        source = stage / name
        payload_name = f'changes/{index:04d}'
        if record['size'] < 64 * 1024:
            operations[name] = {'mode': 'copy', 'payload': payload_name}
            origin = source
        else:
            full = folder / f'{index:04d}.full.zst'
            command = ['zstd', '-q', '--single-thread', '-3', str(source), '-o', str(full)]
            if run_logged(command, folder / f'{index:04d}.full.log', timeout=120):
                raise ValueError('Delta full-file compression failed')
            origin = full
            operations[name] = {'mode': 'zstd', 'payload': payload_name}
            if name in base_files:
                patch = folder / f'{index:04d}.patch.zst'
                command = ['zstd', '-q', '--single-thread', '-3', '--patch-from=' + str(base_stage / name), str(source), '-o', str(patch)]
                if run_logged(command, folder / f'{index:04d}.patch.log', timeout=120):
                    raise ValueError('Delta patch compression failed')
                if patch.stat().st_size < full.stat().st_size:
                    origin = patch
                    operations[name] = {'mode': 'patch', 'payload': payload_name, 'base': name}
        transport[payload_name] = {'path': str(origin), 'size': origin.stat().st_size, 'sha256': sha256(origin), 'executable': False}
    identifier = hashlib.sha256(json.dumps(base_files, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    delta = {'base_release_id': identifier, 'base_files': base_files, 'transport_files': {name: {k: v for k, v in row.items() if k != 'path'} for name, row in transport.items()}, 'operations': operations}
    from deploy_run import validate_files
    validate_delta(delta, files, validate_files)
    write_json(run / 'delta-plan.json', {'base_stage': str(base_stage), 'delta': delta,
               'transport_bytes': sum(row['size'] for row in transport.values()),
               'output_bytes': sum(row['size'] for row in files.values()),
               'note': 'Reduces transferred bytes; reconstruction still writes a new immutable release on SD2'})
    return delta, {name: Path(row['path']) for name, row in transport.items()}
