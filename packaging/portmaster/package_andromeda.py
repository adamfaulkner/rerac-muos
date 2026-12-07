"""Package the private SD1 ReRAC port from frozen AArch64 candidates."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tools/handheld/src'), str(ROOT / 'crates/rc-engine/handheld')]

from build import validate_candidate
from client import MUOS_ANDROMEDA_PROFILE, PORT_ROOTS
from common import ANDROMEDA_PORT_CAPABILITY, PROFILE, sha256
from launch import KIND
from presentation import FB_PACING_CAPABILITY, PROP_SIMPLIFY_CAPABILITY, validate as validate_runtime


WESTON_SHA256 = '0bccaeebc11296bb1fe4278c9677cb82965c5a04bcd63745fa09d78228bc1a93'
PORTMASTER_MODULE_SHA256 = 'fb5da57e28bd9bf2a5826a1a280dd16a44e614da8aed7f71b310bb819f3b0b5f'
ENGINE_FEATURES = {'rc-engine/vertex-data-textures', 'rc-engine/native-math'}


def installation(engine_info, runtime_info):
    port = PORT_ROOTS[MUOS_ANDROMEDA_PROFILE]
    dataset = str(port / 'gamedata')
    return {'schema': 1, 'controller': str(port / 'bridge/runtime/launch.py'), 'request': {
        'schema': 1, 'kind': KIND, 'platform_profile': MUOS_ANDROMEDA_PROFILE,
        'graphics': True, 'shell': 'desktop', 'allowed_frontends': ['rerac-launcher'],
        'arguments': ['--data-dir', dataset], 'game': {'dataset': dataset, 'level': 0},
        'executable': str(port / 'engine/rerac.aarch64'),
        'executable_sha256': engine_info['files']['rerac.aarch64']['sha256'],
        'seatd': str(port / 'bridge/seatd.aarch64'),
        'seatd_sha256': runtime_info['files']['seatd.aarch64']['sha256'],
        'module': '/mnt/mmc/MUOS/PortMaster/mod_muOS.txt', 'module_sha256': PORTMASTER_MODULE_SHA256,
        'image_sha256': WESTON_SHA256, 'egl': '/usr/lib/libEGL.so.1', 'sdl': '/usr/lib/libSDL2-2.0.so.0',
    }}


def require_andromeda(engine_info, runtime_info):
    if (ANDROMEDA_PORT_CAPABILITY not in engine_info.get('capabilities', [])
            or set(engine_info['features']) != ENGINE_FEATURES
            or engine_info['optimization'].get('pgo', {}).get('mode') != 'use'):
        raise ValueError('Build the Andromeda engine with native math, the texture renderer, and production PGO')
    required = {ANDROMEDA_PORT_CAPABILITY, FB_PACING_CAPABILITY, PROP_SIMPLIFY_CAPABILITY}
    if not required <= set(runtime_info.get('capabilities', [])) or runtime_info.get('prop_simplifier_variant') != 'standard':
        raise ValueError('Build the standard Andromeda runtime with framebuffer pacing')


def require_preset_receipt(engine, abi_run):
    expected = sha256(engine / 'build-info.json')
    abi = json.loads((abi_run / 'abi-results.json').read_text())
    receipt = abi_run / 'ports-preset.json'
    preset = json.loads(receipt.read_text())
    results = preset['results']
    if (abi['candidate_manifest_sha256'] != expected or abi['errors'] != []
            or preset['candidate_manifest_sha256'] != expected or set(results) != {'sd1', 'sd2'}
            or any(record['passed'] is not True or record['log_sha256'] != sha256(abi_run / f'ports-{card}.log')
                   for card, record in results.items())):
        raise ValueError('Use the passing ARM Ports startup receipt for this exact engine candidate')
    return sha256(receipt)


def write_package(engine, runtime, weston, output, abi_run):
    if output.name != 'rerac.zip':
        raise ValueError('Use the filename rerac.zip for PortMaster autoinstall')
    if output.exists():
        raise FileExistsError(output)
    profile = json.loads(PROFILE.read_text())
    engine_info = validate_candidate(engine, profile)
    runtime, runtime_info = validate_runtime(runtime, profile)
    require_andromeda(engine_info, runtime_info)
    preset_receipt = require_preset_receipt(engine, abi_run)
    if sha256(weston) != WESTON_SHA256:
        raise ValueError('Use the pinned Westonpack 0.2 runtime')
    for binary in (engine / 'rerac.aarch64', runtime / 'seatd.aarch64'):
        if not binary.stat().st_mode & stat.S_IXUSR:
            raise ValueError(f'Candidate executable is missing its owner execute bit: {binary.name}')

    packaging = Path(__file__).resolve().parent
    manifest = {}
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        pending = Path(temporary) / output.name
        with ZipFile(pending, 'x', compression=ZIP_DEFLATED, strict_timestamps=False) as archive:
            def add_file(path, member, *, executable=False):
                if executable:
                    entry = ZipInfo.from_file(path, member, strict_timestamps=False)
                    entry.external_attr |= 0o111 << 16
                    archive.writestr(entry, path.read_bytes(), compress_type=ZIP_DEFLATED)
                else:
                    archive.write(path, member, compress_type=ZIP_STORED if path == weston else ZIP_DEFLATED)
                manifest[member] = sha256(path)

            def add_text(text, member):
                data = text.encode()
                archive.writestr(member, data)
                manifest[member] = hashlib.sha256(data).hexdigest()

            add_file(packaging / 'ReRAC.sh', 'ReRAC.sh', executable=True)
            add_file(packaging / 'rerac_port.py', 'rerac/rerac_port.py')
            add_file(packaging / 'README.andromeda.md', 'rerac/README.md')
            add_file(weston, 'rerac/runtime.squashfs')
            for name in sorted(engine_info['files'].keys() | {'build-info.json'}):
                if name in ('rerac.aarch64', 'build-info.json') or name.startswith(('assets/', 'licenses/')):
                    add_file(engine / name, 'rerac/engine/' + name)
            for name in sorted(runtime_info['files'].keys() | {'build-info.json'}):
                add_file(runtime / name, 'rerac/bridge/' + name)

            add_text(json.dumps(installation(engine_info, runtime_info), indent=2) + '\n', 'rerac/installation.json')
            add_text('Copy your extracted SCUS-97199 disc files into this directory.\n', 'rerac/gamedata/README.txt')
            port = {'version': 2, 'name': output.name, 'items': ['ReRAC.sh', 'rerac'], 'items_opt': None,
                    'attr': {'title': 'ReRAC', 'desc': 'Private ReRAC playtest for the RG35XX H',
                             'inst': 'Copy extracted SCUS-97199 data into ports/rerac/gamedata.',
                             'genres': ['platformer'], 'arch': ['aarch64'], 'rtr': False, 'runtime': None, 'reqs': []}}
            add_text(json.dumps(port, indent=2) + '\n', 'rerac/port.json')
            add_text('<gameList><game><path>./ReRAC.sh</path><name>ReRAC</name></game></gameList>\n', 'rerac/gameinfo.xml')
            archive.writestr('rerac/package-info.json', json.dumps({'target': MUOS_ANDROMEDA_PROFILE,
                             'ports_preset_receipt_sha256': preset_receipt,
                             'sha256': manifest}, indent=2, sort_keys=True) + '\n')
        with ZipFile(pending) as archive:
            for member, expected in manifest.items():
                with archive.open(member) as stream:
                    if hashlib.file_digest(stream, 'sha256').hexdigest() != expected:
                        raise ValueError(f'Package member differs from its input: {member}')
        os.link(pending, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('engine', 'runtime', 'weston', 'output'):
        parser.add_argument(name, type=Path)
    parser.add_argument('--abi', required=True, type=Path, help='Passing ARM ABI run directory for the engine')
    args = parser.parse_args()
    write_package(args.engine, args.runtime, args.weston, args.output, args.abi)
    print(args.output.resolve())


if __name__ == '__main__':
    main()
