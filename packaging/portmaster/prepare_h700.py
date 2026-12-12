"""Build the H700 package inputs in the pinned handheld Podman container."""

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

from package_h700 import HERE, ROOT, TARGET, hexdigest, json_bytes, read_file


FEATURES = 'rc-engine/vertex-data-textures,rc-engine/native-math'
BUILD_ARGS = [
    '--locked', '--target', TARGET, '-p', 'rc-engine', '-p', 'rc-extract',
    '--features', FEATURES, '--release', '--config', 'profile.release.lto="thin"',
    '--config', 'profile.release.codegen-units=8', '--jobs', '4',
]
UPSTREAM_BASE = 'ae1e3432a0d5e21bd08d3872d3b04afef98be666'
SEATD_COMMIT = '3e9ef69f14f630a719dd464f3c90a7932f1c8296'
SEATD_ARCHIVE_SHA256 = '5c77f8b7c4cea65197ea734217ebd3d7304ff550a6e8eb837c0417bcf892e17a'


def command(*args):
    return subprocess.check_output(args, cwd=ROOT, text=True).strip()


def compile_engine():
    products = {}
    ids = set()
    with subprocess.Popen(['cargo', 'build', *BUILD_ARGS, '--message-format=json-render-diagnostics'],
                          cwd=ROOT, stdout=subprocess.PIPE, text=True) as build:
        for line in build.stdout:
            event = json.loads(line)
            if event['reason'] != 'compiler-artifact':
                continue
            ids.add(event['package_id'])
            name = event['target']['name']
            if event['executable'] and name in ('rerac', 'rerac-extract'):
                products[name] = Path(event['executable'])
        if build.wait() != 0 or set(products) != {'rerac', 'rerac-extract'}:
            raise ValueError('Cross-build failed to produce both release executables')
    return products, ids


def gather_cargo_notices(stage, ids):
    metadata = json.loads(command('cargo', 'metadata', '--locked', '--format-version=1',
                                  '--filter-platform', TARGET, '--features', FEATURES))
    packages = {entry['id']: entry for entry in metadata['packages']}
    supplements = HERE / 'licenses/dependencies'
    supplemental_sources = json.loads(read_file(supplements / 'sources.json'))
    inventory = []
    for package_id in sorted(ids):
        package = packages[package_id]
        if not (package['source'] or package['name'] in ('bevy_render', 'naga', 'wgpu-hal')):
            # Workspace crates are covered by the ReRAC ISC notice.
            continue
        crate = Path(package['manifest_path']).parent
        files = []
        for path in sorted(crate.iterdir()):
            if path.is_file() and path.name.lower().startswith(('licen', 'copying', 'notice', 'copyright', 'unlicense')):
                files.append(path)
        if package['license_file']:
            path = crate / package['license_file']
            if path not in files:
                files.append(path)
        notices = []
        for index, path in enumerate(files):
            if not path.resolve().is_relative_to(crate.resolve()):
                raise ValueError(f'License path leaves the published crate: {package["name"]}')
            data = path.read_bytes()
            data.decode('utf-8')
            name = f'{package["name"]}-{package["version"]}-{index + 1}.txt'
            (stage / 'licenses' / name).write_bytes(data)
            notices.append({'asset': name, 'original_name': path.name})
        for notice in supplemental_sources.get(package['name'], []):
            filename = notice['file']
            if Path(filename).name != filename or not filename.startswith(f'{package["name"]}-{package["version"]}-'):
                raise ValueError(f'Upstream license inventory needs an update for {package["name"]}')
            data = read_file(supplements / filename)
            if hexdigest(data) != notice['sha256']:
                raise ValueError(f'Upstream notice changed: {filename}')
            asset = f'upstream-{filename}'
            (stage / 'licenses' / asset).write_bytes(data)
            record = {'asset': asset, 'source': notice['url']}
            if 'declaration' in notice:
                record['declaration'] = notice['declaration']
            notices.append(record)
        inventory.append({
            'package': package['name'], 'version': package['version'],
            'license': package['license'], 'repository': package['repository'],
            'notices': notices,
        })
    (stage / 'licenses/cargo-dependencies.json').write_bytes(json_bytes(inventory))


def stage_seatd(stage, seatd):
    info = json.loads(read_file(seatd / 'build-info.json'))
    if (info.get('target') != TARGET or info.get('source_commit') != SEATD_COMMIT
            or info.get('source_archive_sha256') != SEATD_ARCHIVE_SHA256):
        raise ValueError('Use the upstream-pinned seatd candidate from the handheld build')
    for name, output in (
        ('seatd.aarch64', stage / 'bin/seatd.aarch64'),
        ('licenses/seatd-MIT.txt', stage / 'licenses/seatd-MIT.txt'),
    ):
        contents = read_file(seatd / name)
        if hexdigest(contents) != info['files'][name]['sha256']:
            raise ValueError(f'seatd candidate input changed: {name}')
        output.write_bytes(contents)


def prepare(stage, seatd):
    source_paths = ('Cargo.lock', 'Cargo.toml', 'crates', 'packaging/portmaster', 'vendor')
    if command('git', 'status', '--porcelain', '--untracked-files=normal', '--', *source_paths):
        raise ValueError('Commit the product and packaging sources before producing a candidate')
    commit = command('git', 'rev-parse', 'HEAD')
    stage.mkdir(parents=True)
    (stage / 'bin').mkdir()
    (stage / 'licenses').mkdir()
    stage_seatd(stage, seatd)
    products, package_ids = compile_engine()
    for name, path in products.items():
        shutil.copyfile(path, stage / 'bin' / ('rerac.aarch64' if name == 'rerac' else name))
    gather_cargo_notices(stage, package_ids)

    bridge = ROOT / 'crates/rc-engine/handheld'
    native = ['/usr/local/bin/handheld-linker', '-std=c11', '-O2', '-fPIC', '-shared', '-pthread',
              '-Wall', '-Wextra', '-Werror']
    for source, filename in (('crusty_cleanup.c', 'libcrusty-cleanup.so'), ('fb_pan.c', 'libfb-pan.so')):
        subprocess.run([*native, bridge / source, '-o', stage / 'bin' / filename], check=True)
    meshopt = ROOT / 'vendor/meshoptimizer'
    subprocess.run(['/usr/local/bin/handheld-cxx', '-std=c++11', '-O2', '-fPIC', '-shared', '-fno-fast-math',
                    '-ffp-contract=off', meshopt / 'simplifier.cpp', meshopt / 'allocator.cpp',
                    '-o', stage / 'bin/libmeshopt.so'], check=True)
    shutil.copyfile(meshopt / 'LICENSE.md', stage / 'licenses/meshoptimizer-MIT.txt')
    for binary in (stage / 'bin').iterdir():
        subprocess.run(['aarch64-linux-gnu-strip', '--strip-unneeded', binary], check=True)
        binary.chmod(0o755)
    if commit != command('git', 'rev-parse', 'HEAD') or command('git', 'status', '--porcelain', '--', *source_paths):
        raise ValueError('The product or packaging source changed during the build')
    (stage / 'build.json').write_bytes(json_bytes({
        'commit': commit, 'upstream_base': UPSTREAM_BASE, 'target': TARGET,
        'rustc': command('rustc', '--version'), 'cargo_build_args': BUILD_ARGS,
        'binaries': {path.name: hexdigest(path.read_bytes()) for path in (stage / 'bin').iterdir()},
        'notices': {path.name: hexdigest(path.read_bytes()) for path in (stage / 'licenses').iterdir()},
    }))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('--seatd', type=Path, required=True)
    args = parser.parse_args()
    try:
        prepare(args.stage.resolve(), args.seatd.resolve())
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(error, file=sys.stderr)
        sys.exit(1)
