"""Version-matched native Mesa control; never a target or product runtime."""

import json
import os
from pathlib import Path
import platform
import pwd
import re
import shutil
import subprocess

from build import freeze_source
from common import REPO, run_logged, sha256, write_json
from cpu import validate_lab
from elf import parse, search_paths_allowed


KIND = 'native-mesa-software-control'
SNAPSHOT = '20261016T000000Z'
ROOT_PACKAGES = ('libegl-mesa0', 'libgl1-mesa-dri', 'libllvm15')
ROOT_LIBRARIES = {'libEGL_mesa.so.0', 'libglapi.so.0', 'libgbm.so.1', 'swrast_dri.so'}
CORE = {'libc.so.6', 'libm.so.6', 'libpthread.so.0', 'libdl.so.2', 'librt.so.1', 'ld-linux-x86-64.so.2', 'libgcc_s.so.1', 'libstdc++.so.6'}


def package_info(path):
    text = subprocess.check_output(['dpkg-deb', '-f', str(path), 'Package', 'Version', 'Architecture', 'Source'], text=True, timeout=15)
    fields = dict(line.split(': ', 1) for line in text.splitlines() if ': ' in line)
    return {**fields, 'sha256': sha256(path), 'size': path.stat().st_size}


def library(root, name):
    if '/' in name or name in ('', '.', '..'):
        raise ValueError('Unsafe native library name')
    matches = set()
    for path in root.rglob(name):
        resolved = path.resolve()
        if not resolved.is_relative_to(root):
            raise ValueError('Native library symlink escapes extracted input')
        if resolved.is_file():
            matches.add(resolved)
    if len(matches) != 1:
        raise ValueError('Missing or ambiguous native library: ' + name)
    return matches.pop()


def validate_runtime(stage, profile):
    stage = Path(stage).resolve(strict=True)
    if not stage.is_relative_to(REPO / 'work/handheld'):
        raise ValueError('Use a frozen native software runtime under work/handheld')
    info = json.loads((stage / 'runtime.json').read_text())
    if info.get('kind') != KIND or info.get('architecture') != 'amd64':
        raise ValueError('Not a native software control runtime')
    paths = list(stage.rglob('*'))
    if any(path.is_symlink() for path in paths) or {str(path.relative_to(stage)) for path in paths if path.is_file() and path != stage / 'runtime.json'} != set(info['files']):
        raise ValueError('Native software runtime file set changed')
    for name, expected in info['files'].items():
        path = stage / name
        if Path(name).is_absolute() or '..' in Path(name).parts or not path.resolve().is_relative_to(stage) or sha256(path) != expected:
            raise ValueError('Native software runtime content changed: ' + name)
    if json.loads((stage / 'profile.json').read_text()) != profile:
        raise ValueError('Native software runtime profile differs')
    if set(CORE) & set(info['libraries']):
        raise ValueError('Native control must retain the native container loader/libc')
    if not ROOT_LIBRARIES <= set(info['libraries']) or {name for name in info['files'] if name.startswith('lib/')} != {'lib/' + name for name in info['libraries']}:
        raise ValueError('Native software library inventory differs')
    if any(record['sha256'] != info['files']['lib/' + name] for name, record in info['libraries'].items()):
        raise ValueError('Native software library digest differs')
    if json.loads((stage / 'egl-mesa.json').read_text()) != {'file_format_version': '1.0.0', 'ICD': {'library_path': str(stage / 'lib/libEGL_mesa.so.0')}}:
        raise ValueError('Native EGL vendor does not select the frozen prefix')
    return stage, info


def check_driver(info, log):
    mesa = info['packages']['libegl-mesa0']['Version'].split('-')[0]
    llvm = info['packages']['libllvm15']['Version'].split(':')[-1].split('-')[0]
    errors = []
    if not re.search(r'GL renderer:.*OpenGL ES 3\.2 Mesa ' + re.escape(mesa) + r'(?:\s|;)', log):
        errors.append('Native control did not load the pinned Mesa version')
    if not re.search(r'GL adapter: llvmpipe \(LLVM ' + re.escape(llvm) + r',', log):
        errors.append('Native control did not load the pinned llvmpipe LLVM version')
    return errors


def prepare(run, profile):
    validate_lab(profile)
    if platform.machine() != 'x86_64':
        raise ValueError('Native software control preparation requires the x86-64 cross container')
    if SNAPSHOT not in profile['pins']['development_sysroot']['origin']:
        raise ValueError('Native snapshot differs from the pinned ARM SDK')
    if shutil.disk_usage(run).free < 1024**3:
        raise ValueError('Native control preparation needs at least 1 GiB free')
    freeze_source(run)
    original = {}
    for name in ROOT_PACKAGES:
        paths = list(Path('/opt/handheld/debs').glob(name + '_*.deb'))
        if len(paths) != 1:
            raise ValueError('Missing exact ARM SDK package: ' + name)
        original[name] = package_info(paths[0])
        if original[name]['Architecture'] != 'arm64':
            raise ValueError('Expected ARM SDK source package')
    write_json(run / 'arm-package-versions.json', original)
    state, cache, sources, config = run / 'apt-state', run / 'apt-cache', run / 'apt-sources', run / 'apt-conf.d'
    for path in [state / 'lists/partial', cache / 'archives/partial', sources, config]:
        path.mkdir(parents=True)
    (run / 'apt.conf').write_text(f'Dir::Etc::parts "{config}";\nDir::Etc::main "/dev/null";\n')
    (state / 'status').touch()
    keyring = Path('/usr/share/keyrings/debian-archive-keyring.gpg')
    text = ''
    for archive, suites in [('debian', 'bookworm bookworm-updates'), ('debian-security', 'bookworm-security')]:
        text += f'Types: deb\nURIs: https://snapshot.debian.org/archive/{archive}/{SNAPSHOT}\nSuites: {suites}\nComponents: main\nArchitectures: amd64\nSigned-By: {keyring}\nCheck-Valid-Until: no\n\n'
    (sources / 'native.sources').write_text(text)
    options = [
        '-o', 'Dir::Etc::sourcelist=/dev/null', '-o', 'Dir::Etc::sourceparts=' + str(sources),
        '-o', 'Dir::State::lists=' + str(state / 'lists'), '-o', 'Dir::State::status=' + str(state / 'status'),
        '-o', 'Dir::Cache::archives=' + str(cache / 'archives'),
        '-o', 'Dir::Cache::pkgcache=' + str(cache / 'pkgcache.bin'),
        '-o', 'Dir::Cache::srcpkgcache=' + str(cache / 'srcpkgcache.bin'),
        '-o', 'APT::Architecture=amd64', '-o', 'APT::Sandbox::User=' + pwd.getpwuid(os.getuid()).pw_name,
        '-o', 'Acquire::Languages=none', '-o', 'Acquire::Retries=2', '-o', 'Acquire::https::Timeout=45',
        '-o', 'Debug::NoLocking=1',
    ]
    update = ['apt-get', *options, 'update', '--error-on=any']
    download = ['apt-get', *options, '--assume-yes', '--download-only', '--no-install-recommends', 'install',
                *(name + ':amd64=' + original[name]['Version'] for name in ROOT_PACKAGES)]
    apt_env = {**os.environ, 'APT_CONFIG': str(run / 'apt.conf')}
    write_json(run / 'apt-command.json', {'update': update, 'download': download, 'environment': {'APT_CONFIG': apt_env['APT_CONFIG']}, 'keyring_sha256': sha256(keyring), 'scope': 'Signed frozen snapshot, isolated APT config/lists/status/cache in this owned run; download/extract only, no package installation or SDK changes'})
    if run_logged(update, run / 'apt-update.log', timeout=300, env=apt_env):
        return ['Native control snapshot index fetch failed']
    if run_logged(download, run / 'apt-download.log', timeout=600, env=apt_env):
        return ['Native control package download failed']
    packages = {}
    extracted = run / 'native-deb-input'
    extracted.mkdir()
    for path in sorted((cache / 'archives').glob('*.deb')):
        record = package_info(path)
        if record['Architecture'] not in ('amd64', 'all'):
            raise ValueError('Foreign architecture in native input')
        packages[record['Package']] = record
        subprocess.run(['dpkg-deb', '-x', str(path), str(extracted)], check=True, timeout=120)
    if any(packages.get(name, {}).get('Version') != original[name]['Version'] for name in ROOT_PACKAGES):
        raise ValueError('Native Mesa/LLVM package versions differ from ARM')
    write_json(run / 'native-packages.json', packages)
    write_json(run / 'apt-indexes.json', {str(p.relative_to(state)): sha256(p) for p in sorted((state / 'lists').glob('*')) if p.is_file()})
    stage, libraries = run / 'native-software', {}
    libs = stage / 'lib'
    libs.mkdir(parents=True)
    diagnostics = run / 'native-elf'
    diagnostics.mkdir()
    pending = sorted(ROOT_LIBRARIES)
    while pending:
        name = pending.pop()
        if name in CORE or name in libraries:
            continue
        source = library(extracted, name)
        output = subprocess.check_output(['readelf', '-h', '-d', '--version-info', '--wide', str(source)], text=True, timeout=30)
        (diagnostics / (name + '.txt')).write_text(output)
        elf = parse(output)
        if elf['machine'] != 'Advanced Micro Devices X86-64' or not elf['little_endian'] or not search_paths_allowed(elf['search_paths'], libs / name, libs):
            raise ValueError('Invalid native software ELF: ' + name)
        shutil.copy2(source, libs / name)
        libraries[name] = {'input': str(source.relative_to(extracted)), 'sha256': sha256(libs / name), 'needed': elf['needed']}
        pending.extend(set(elf['needed']) | set(elf['required']))
    licenses = stage / 'licenses'
    licenses.mkdir()
    for path in sorted((extracted / 'usr/share/doc').glob('*/copyright')):
        resolved = path.resolve()
        if not resolved.is_relative_to(extracted) or not resolved.is_file():
            raise ValueError('Unsafe native dependency license path')
        shutil.copy2(resolved, licenses / (path.parent.name + '.txt'))
    shutil.copy2(run / 'profile.json', stage / 'profile.json')
    write_json(stage / 'egl-mesa.json', {'file_format_version': '1.0.0', 'ICD': {'library_path': str(libs / 'libEGL_mesa.so.0')}})
    write_json(stage / 'runtime.json', {'kind': KIND, 'architecture': 'amd64', 'snapshot': SNAPSHOT, 'packages': packages, 'arm_packages': original, 'libraries': libraries, 'files': {str(p.relative_to(stage)): sha256(p) for p in sorted(stage.rglob('*')) if p.is_file()}, 'scope': 'Version-matched native software diagnostic only; native container loader/libc retained; never target/product libraries or ARM/Mali/memory acceptance'})
    validate_runtime(stage, profile)
    return []
