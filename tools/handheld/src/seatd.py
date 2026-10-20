"""Private upstream seatd build; never replaces installed system/runtime files."""

import json
from pathlib import Path
import shutil
import tarfile

from common import REPO, run_logged, sha256, write_json
from cpu import validate_lab
from build import freeze_source
from elf import audit
from runner import a53_command, target_environment


COMMIT = '3e9ef69f14f630a719dd464f3c90a7932f1c8296'
SOURCE_SHA256 = '5c77f8b7c4cea65197ea734217ebd3d7304ff550a6e8eb837c0417bcf892e17a'
URL = 'https://codeload.github.com/kennylevinsen/seatd/tar.gz/' + COMMIT
KIND = 'handheld-private-seatd-candidate'
SERVER_FILES = ['common/log.c', 'common/linked_list.c', 'common/terminal.c', 'common/connection.c', 'common/evdev.c', 'common/drm.c', 'common/wscons.c', 'seatd/poller.c', 'seatd/seat.c', 'seatd/client.c', 'seatd/server.c', 'seatd/seatd.c']


def build(run, profile):
    validate_lab(profile)
    freeze_source(run)
    archive = run / 'seatd-source.tar.gz'
    if run_logged(['curl', '-fL', '--retry', '2', '--connect-timeout', '10', '--max-time', '60', URL, '-o', str(archive)], run / 'source-fetch.log', timeout=70):
        raise ValueError('Official seatd source download failed')
    if sha256(archive) != SOURCE_SHA256:
        raise ValueError('Official seatd source differs from the pinned release commit')
    source = run / 'upstream'
    source.mkdir()
    with tarfile.open(archive) as inputs:
        # Trusted commit/hash, plus explicit regular-file/directory extraction.
        for item in inputs:
            parts = Path(item.name).parts
            if parts[0] != 'seatd-' + COMMIT or '..' in parts or not (item.isfile() or item.isdir()):
                raise ValueError('Unexpected seatd source archive entry')
            path = source.joinpath(*parts[1:])
            if item.isdir():
                path.mkdir(parents=True, exist_ok=True)
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                with inputs.extractfile(item) as original, path.open('xb') as output:
                    shutil.copyfileobj(original, output)
    stage = run / 'candidate'
    stage.mkdir()
    binary = stage / 'seatd.aarch64'
    flags = ['/usr/local/bin/handheld-linker', '-std=c11', '-O2', '-g', '-Wall', '-Wextra', '-Werror', '-D_XOPEN_SOURCE=700', '-D__BSD_VISIBLE', '-D_NETBSD_SOURCE', '-DSEATD_VERSION="0.8.0"', '-DSEATD_DEFAULTPATH="/run/seatd.sock"', '-DREL_SRC_DIR=""', '-I', str(source / 'include'), '-I', str(source)]
    argv = [*flags, *[str(source / name) for name in SERVER_FILES], '-o', str(binary), '-lrt']
    write_json(run / 'compile-command.json', {'argv': argv, 'source_commit': COMMIT, 'archive_sha256': SOURCE_SHA256, 'scope': 'Unmodified MIT upstream 0.8.0 daemon, direct equivalent of Meson server_files; bundled libseat/Weston stay intact'})
    if run_logged(argv, run / 'compile.log', timeout=60):
        return ['Private upstream seatd cross-build failed']
    runtime = json.loads((REPO / profile['pins']['runtime_rootfs']['path']).read_text())
    errors = audit(binary, runtime, run / 'elf-closure')
    tests = {'linked_list': ['common/linked_list.c'], 'connection': ['common/connection.c'], 'poller': ['common/linked_list.c', 'seatd/poller.c']}
    results = []
    for name, files in tests.items():
        executable = run / (name + '.aarch64')
        command = [*flags, str(source / ('tests/' + name + '.c')), *[str(source / entry) for entry in files], '-o', str(executable)]
        status = run_logged(command, run / (name + '.compile.log'), timeout=30)
        argv = a53_command(executable, run / ('scratch-' + name))
        if status == 0:
            status = run_logged(argv, run / (name + '.log'), timeout=30, env=target_environment())
        results.append({'name': name, 'exit_code': status, 'argv': argv})
        if status:
            errors.append('Upstream A53 seatd test failed: ' + name)
    write_json(run / 'upstream-tests.json', {'tests': results})
    status = run_logged(a53_command(binary, run / 'scratch-version', ['-v']), run / 'version.log', timeout=15, env=target_environment())
    if status or (run / 'version.log').read_text().strip() != 'seatd version 0.8.0':
        errors.append('Private seatd target-loader version contract failed')
    if errors:
        return errors
    (stage / 'licenses').mkdir()
    shutil.copy2(source / 'LICENSE', stage / 'licenses/seatd-MIT.txt')
    files = {str(path.relative_to(stage)): {'sha256': sha256(path), 'size': path.stat().st_size} for path in stage.rglob('*') if path.is_file()}
    write_json(stage / 'build-info.json', {'kind': KIND, 'target': profile['target'], 'profile_id': profile['id'], 'source_commit': COMMIT, 'source_url': URL, 'source_archive_sha256': SOURCE_SHA256, 'files': files, 'upstream_tests': results, 'scope': 'Private daemon candidate; not installed or a product/game build; input-device lifecycle remains unverified'})
    return []


def validate(stage, profile):
    stage = Path(stage).resolve()
    if not stage.is_relative_to(REPO / 'work/handheld'):
        raise ValueError('Use a preserved private seatd candidate')
    info = json.loads((stage / 'build-info.json').read_text())
    if info.get('kind') != KIND or info.get('profile_id') != profile['id'] or info.get('target') != profile['target'] or info.get('source_commit') != COMMIT or info.get('source_archive_sha256') != SOURCE_SHA256:
        raise ValueError('Private seatd provenance differs')
    paths = list(stage.rglob('*'))
    if any(path.is_symlink() for path in paths) or {str(path.relative_to(stage)) for path in paths if path.is_file()} != set(info['files']) | {'build-info.json'}:
        raise ValueError('Private seatd candidate file set differs')
    if set(info['files']) != {'seatd.aarch64', 'licenses/seatd-MIT.txt'}:
        raise ValueError('Private seatd candidate lacks its exact executable/license')
    for name, entry in info['files'].items():
        path = stage / name
        if path.stat().st_size != entry['size'] or sha256(path) != entry['sha256']:
            raise ValueError('Private seatd candidate changed: ' + name)
    if {case.get('name') for case in info.get('upstream_tests', [])} != {'linked_list', 'connection', 'poller'} or len(info['upstream_tests']) != 3 or any(case.get('exit_code') != 0 for case in info['upstream_tests']):
        raise ValueError('Incomplete upstream seatd tests')
    return stage, info
