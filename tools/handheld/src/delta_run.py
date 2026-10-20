"""Changed-file receiver; reconstruct a new release without modifying its base."""

import hashlib
import json
import os
import re
import subprocess


def validate_delta(delta, files, validator):
    if not isinstance(delta, dict) or set(delta) != {'base_release_id', 'base_files', 'transport_files', 'operations'}:
        raise ValueError('Malformed delta deployment')
    validator(delta['base_files'])
    identifier = hashlib.sha256(json.dumps(delta['base_files'], sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if not isinstance(delta['base_release_id'], str) or not re.fullmatch('[a-f0-9]{64}', delta['base_release_id']) or delta['base_release_id'] != identifier:
        raise ValueError('Delta base identity differs from its manifest')
    wire = delta['transport_files']
    if wire:
        validator(wire)
    elif not isinstance(wire, dict):
        raise ValueError('Malformed delta transport manifest')
    if set(delta['operations']) != set(files):
        raise ValueError('Delta output file set differs')
    referenced = set()
    for name, operation in delta['operations'].items():
        if not isinstance(operation, dict):
            raise ValueError('Malformed delta operation')
        mode = operation.get('mode')
        expected = {'mode', 'base'} if mode == 'reuse' else {'mode', 'payload', 'base'} if mode == 'patch' else {'mode', 'payload'}
        if mode not in ('reuse', 'copy', 'zstd', 'patch') or set(operation) != expected:
            raise ValueError('Malformed delta operation')
        if mode in ('reuse', 'patch') and operation['base'] not in delta['base_files']:
            raise ValueError('Delta refers to an undeclared base file')
        if mode == 'reuse' and files[name] != delta['base_files'][operation['base']]:
            raise ValueError('Delta reuse differs from expected output')
        if mode != 'reuse':
            if operation['payload'] not in wire or operation['payload'] in referenced:
                raise ValueError('Missing or duplicated delta payload')
            referenced.add(operation['payload'])
    if referenced != set(wire):
        raise ValueError('Unreferenced delta transport content')


def reconstruct_delta(incoming, base, payload, delta, files, log_root, *, verify_only=False):
    for name, operation in delta['operations'].items():
        target = incoming / name
        if not verify_only:
            target.parent.mkdir(parents=True, exist_ok=True)
        mode = operation['mode']
        command = None
        if mode in ('zstd', 'patch'):
            command = ['timeout', '120', 'zstd', '-q', '-d', '-c', '-M256MB']
            if mode == 'patch':
                command += ['--patch-from=' + str(base / operation['base']), '--mmap-dict']
            command.append(str(payload / operation['payload']))
        digest, count = hashlib.sha256(), 0
        with (open(os.devnull, 'wb') if verify_only else target.open('xb')) as output:
            if command:
                with (log_root / (hashlib.sha256(name.encode()).hexdigest()[:16] + '.decode.log')).open('xb') as log:
                    child = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=log)
                    try:
                        while block := child.stdout.read(1024 * 1024):
                            count += len(block)
                            if count > files[name]['size']:
                                raise ValueError('Delta output exceeds its declared size')
                            digest.update(block)
                            output.write(block)
                        if child.wait(timeout=125):
                            raise ValueError('Delta decoder failed; inspect decode log')
                    finally:
                        if child.poll() is None:
                            child.kill()
                            child.wait()
                        child.stdout.close()
            else:
                source = base / operation['base'] if mode == 'reuse' else payload / operation['payload']
                with source.open('rb') as stream:
                    while block := stream.read(1024 * 1024):
                        count += len(block)
                        if count > files[name]['size']:
                            raise ValueError('Delta copy exceeds its declared size')
                        digest.update(block)
                        output.write(block)
        if count != files[name]['size'] or digest.hexdigest() != files[name]['sha256']:
            raise ValueError('Reconstructed delta file hash/size differs: ' + name)
        if not verify_only:
            target.chmod(0o755 if files[name].get('executable') else 0o644)
