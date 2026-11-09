#!/usr/bin/env python3
"""Package a frozen handheld game as one read-only compressed image.

Run inside the existing handheld development container. This builds a new
candidate on the host; it does not access the device or the game dataset.
"""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

REPO = Path(__file__).resolve().parents[2]
LAB = REPO / 'work' / 'handheld'
sys.path.insert(0, str(REPO / 'tools' / 'handheld' / 'src'))
from build import validate_candidate


def package(source, output):
    source, output = Path(source).resolve(strict=True), Path(output).resolve()
    lab = LAB.resolve(strict=True)
    if not source.is_relative_to(lab) or not output.is_relative_to(lab) or source == output:
        raise ValueError('Candidate and new output must be separate handheld work paths')
    if not source.is_dir() or output.exists() or output.is_relative_to(source):
        raise ValueError('Expected a frozen source directory and a new output directory')
    if any(path.is_symlink() for path in source.rglob('*')):
        raise ValueError('Candidate must not contain symlinks')
    info = json.loads((source / 'build-info.json').read_text())
    if (info.get('kind') != 'handheld-engine-candidate'
            or info.get('target') != 'aarch64-unknown-linux-gnu'
            or not isinstance(info.get('profile_id'), str)
            or not isinstance(info.get('files', {}).get('rerac.aarch64'), dict)):
        raise ValueError('Expected a frozen ARM game candidate with executable provenance')
    # Bind the image to this host candidate's recorded build/ABI identity once
    # when packaging. This does not inspect the separate game dataset.
    validate_candidate(source, {'id': info['profile_id']})

    output.mkdir(parents=True)
    image = output / 'game.squashfs'
    command = ['mksquashfs', str(source), str(image), '-noappend', '-comp', 'gzip',
               '-no-progress', '-processors', '1']
    try:
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
        with image.open('rb') as data:
            digest = hashlib.sha256()
            magic = data.read(4)
            digest.update(magic)
            for block in iter(lambda: data.read(1024 * 1024), b''):
                digest.update(block)
        if magic != b'hsqs':
            raise ValueError('mksquashfs did not produce a SquashFS image')
        original = info['files']['rerac.aarch64']
        descriptor = {key: value for key, value in info.items() if key not in ('kind', 'files')}
        descriptor.update(kind='handheld-engine-squashfs-candidate',
            files={'game.squashfs': {'sha256': digest.hexdigest(), 'size': image.stat().st_size}},
            image_entrypoint='rerac.aarch64', original_candidate=str(source.relative_to(REPO)),
            original_executable=original,
            original_manifest_sha256=hashlib.sha256((source / 'build-info.json').read_bytes()).hexdigest(),
            compression='gzip',
            status='Host-packaged candidate; compressed launch and device performance are not yet qualified')
        (output / 'build-info.json').write_text(json.dumps(descriptor, indent=2, sort_keys=True) + '\n')
        return descriptor
    except BaseException:
        # The directory was created by this invocation and has no user files.
        for path in (output / 'build-info.json', image):
            if path.exists():
                path.unlink()
        output.rmdir()
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    result = package(args.candidate, args.output)
    print(json.dumps({'candidate': args.output, **result['files']['game.squashfs']}, sort_keys=True))


if __name__ == '__main__':
    main()
