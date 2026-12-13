"""Assemble the ReRAC H700 PortMaster package from explicitly selected files."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TARGET = 'aarch64-unknown-linux-gnu'
NAME = 'rerac_h700.zip'
ENTRY = 'ReRAC H700.sh'
PORT = 'rerac_h700'
RUNTIME = 'weston_pkg_0.2.squashfs'
MODULE_DIGEST = 'fb5da57e28bd9bf2a5826a1a280dd16a44e614da8aed7f71b310bb819f3b0b5f'
RUNTIME_DIGEST = '0bccaeebc11296bb1fe4278c9677cb82965c5a04bcd63745fa09d78228bc1a93'
BRIDGE_PY = (
    'client', 'foreground', 'framebuffer', 'launch', 'memory', 'namespaces', 'squashfs', 'weston',
)
SHADERS = (
    'aa_blit', 'actor_data', 'direct_present', 'display_blend', 'effect_blit', 'fade', 'fx_prim',
    'hud', 'menu_snapshot', 'mirror', 'missile_view', 'moby', 'moby_metal', 'particle', 'screen_tint',
    'shadow_resolve', 'shadow_volume', 'shrub', 'shrub_billboard', 'sky', 'sky_stars',
    'swingshot_rope', 'tfrag', 'tie', 'underwater_tint', 'vertex_data', 'water', 'world_atlas',
    'world_lights',
)
BINARY_DESTINATIONS = {
    'rerac.aarch64': 'engine/rerac.aarch64',
    'rerac-extract': 'engine/rerac-extract',
    'seatd.aarch64': 'bridge/seatd.aarch64',
    'libcrusty-cleanup.so': 'bridge/runtime/compat/libcrusty-cleanup.so',
    'libfb-pan.so': 'bridge/runtime/compat/libfb-pan.so',
    'libmeshopt.so': 'bridge/runtime/compat/libmeshopt.so',
}


def read_file(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError(f'Expected regular input file {path.name}')
    return path.read_bytes()


def hexdigest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()


def arm_elf(contents):
    return (len(contents) >= 64 and contents[:7] == b'\x7fELF\x02\x01\x01'
            and struct.unpack_from('<HH', contents, 16) in ((2, 183), (3, 183)))


def assemble(stage, output, version):
    if not re.fullmatch(r'\d+\.\d+\.\d+(?:-(?:rc|beta)\.\d+)?', version):
        raise ValueError('Use a handheld release version such as 0.1.0-rc.1')
    if output.name != NAME or output.exists():
        raise ValueError(f'Choose a new output directory for {NAME}')
    inputs = json.loads(read_file(stage / 'build.json'))
    if (inputs['target'] != TARGET or not re.fullmatch(r'[a-f0-9]{40}', inputs['commit'])
            or not re.fullmatch(r'[a-f0-9]{40}', inputs['upstream_base'])):
        raise ValueError('Candidate provenance must name the AArch64 target and exact source revisions')
    notices = inputs['notices']
    if not isinstance(notices, dict) or not {'seatd-MIT.txt', 'meshoptimizer-MIT.txt', 'cargo-dependencies.json'} <= notices.keys():
        raise ValueError('Candidate is missing its dependency inventory or native library notices')
    if set(inputs['binaries']) != BINARY_DESTINATIONS.keys():
        raise ValueError('Candidate binary manifest does not match the package')

    entries = {}

    def add(name, data, mode=0o644):
        if name in entries:
            raise ValueError(f'Duplicate package entry {name}')
        entries[name] = (data, mode)

    hashes = {}
    for name, member in BINARY_DESTINATIONS.items():
        data = read_file(stage / 'bin' / name)
        hashes[name] = hexdigest(data)
        if not arm_elf(data) or hashes[name] != inputs['binaries'][name]:
            raise ValueError(f'Invalid AArch64 candidate or hash mismatch for {name}')
        add(f'{PORT}/{member}', data, 0o755)

    expected = {'build.json', *(f'bin/{name}' for name in hashes), *(f'licenses/{name}' for name in notices)}
    files = set()
    for path in stage.rglob('*'):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise ValueError('Build input contains a link or special file')
        if path.is_file():
            files.add(path.relative_to(stage).as_posix())
    if files != expected:
        raise ValueError('Build input contains missing or unexpected files')
    for name, sha in notices.items():
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.+_-]{0,170}\.(txt|json)', name):
            raise ValueError(f'Invalid notice filename {name}')
        data = read_file(stage / 'licenses' / name)
        data.decode('utf-8')
        if b'\0' in data or hexdigest(data) != sha:
            raise ValueError(f'Invalid notice file or hash mismatch for {name}')
        add(f'{PORT}/licenses/{name}', data)
    add(f'{PORT}/licenses/ReRAC-ISC.txt', read_file(ROOT / 'LICENSE'))
    fira_notice = read_file(HERE / 'licenses/FiraMono-OFL.txt')
    if hexdigest(fira_notice) != '587dd9548304fd421cd254f7550bd101c1250ffc95417f2f7f92d55b44ecbe53':
        raise ValueError('The embedded Fira Mono attribution differs from the pinned Bevy notice')
    add(f'{PORT}/licenses/FiraMono-OFL.txt', fira_notice)

    add(ENTRY, read_file(HERE / ENTRY), 0o755)
    for name in ('rerac_h700.py', 'disc_install.py', 'install_screen.py', 'README.h700.md', 'gameinfo.h700.xml'):
        member = {'README.h700.md': 'README.md', 'gameinfo.h700.xml': 'gameinfo.xml'}.get(name, name)
        add(f'{PORT}/{member}', read_file(HERE / name))
    for name in BRIDGE_PY:
        add(f'{PORT}/bridge/runtime/{name}.py', read_file(ROOT / f'crates/rc-engine/handheld/{name}.py'))
    assets = ROOT / 'crates/rc-engine/assets'
    add(f'{PORT}/engine/assets/handheld-render.cfg', read_file(assets / 'handheld-render.cfg'))
    for name in SHADERS:
        shader = f'shaders/{name}.wgsl'
        add(f'{PORT}/engine/assets/{shader}', read_file(assets / shader))
    add(f'{PORT}/installation.json', json_bytes({
        'executable_sha256': hashes['rerac.aarch64'], 'extractor_sha256': hashes['rerac-extract'],
        'seatd_sha256': hashes['seatd.aarch64'], 'module_sha256': MODULE_DIGEST,
        'image_sha256': RUNTIME_DIGEST,
    }))
    add(f'{PORT}/port.json', json_bytes({
        'version': 2, 'name': NAME, 'items': [ENTRY, PORT], 'items_opt': None,
        'attr': {'title': 'ReRAC H700', 'desc': 'Unofficial ReRAC port for RG40XX H and RG35XX H on muOS.',
                 'inst': 'Copy one owned SCUS-97199 v1.00 ISO into rerac/ on the same card as the port and start ReRAC H700.',
                 'genres': ['platformer'], 'arch': ['aarch64'], 'rtr': False,
                 'runtime': [RUNTIME], 'reqs': []},
    }))
    add(f'{PORT}/package-info.json', json_bytes({
        'version': version, 'target': TARGET, 'commit': inputs['commit'],
        'upstream_base': inputs['upstream_base'],
        'files': {name: hexdigest(data) for name, (data, _mode) in entries.items()},
    }))

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        pending = Path(temp) / NAME
        with ZipFile(pending, 'x', compression=ZIP_DEFLATED, compresslevel=6) as package:
            for name, (data, mode) in sorted(entries.items()):
                info = ZipInfo(name)
                info.create_system = 3
                info.external_attr = (stat.S_IFREG | mode) << 16
                package.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=6)
        with ZipFile(pending) as package:
            if set(package.namelist()) != entries.keys() or len(package.namelist()) != len(entries):
                raise ValueError('Package file list differs from the reviewed layout')
            for name, (data, mode) in entries.items():
                if package.read(name) != data or (package.getinfo(name).external_attr >> 16) != stat.S_IFREG | mode:
                    raise ValueError(f'Package verification failed for {name}')
        os.link(pending, output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--version', required=True)
    args = parser.parse_args()
    assemble(args.stage, args.output, args.version)
