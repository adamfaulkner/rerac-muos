"""Pinned Westonpack preparation and target-userspace startup contracts."""

import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys

from common import REPO, run_logged, sha256, write_json
from cpu import validate_lab
from runner import a53_command, target_environment
from tree import index_tree
from build import freeze_source
from elf import audit
sys.path.insert(0, str(REPO / 'crates/rc-engine/handheld'))
from weston import STOP_MARKER


ARCHIVE = 'weston_pkg_0.2.squashfs'


def audit_logs(root, *, owned_root=None):
    """Noop X11 protocol lane only: classify exact expected server messages."""
    rejected, expected = [], []
    shutdown_lines = {
        '(EE) failed to write to XWayland fd: Broken pipe',
        '(EE) failed to read Wayland events: Connection reset by peer',
        '(EE) failed to read Wayland events: Broken pipe',
    }
    for name in ['weston.stdout', 'weston.log', 'seatd.stdout']:
        path = root / name
        if not path.is_file():
            continue
        stopping = False
        for line in path.read_text(errors='replace').splitlines():
            if line == STOP_MARKER:
                stopping = True
            diagnostic = line.replace(str(owned_root).rstrip('/') + '/', '<owned-run>/') if owned_root is not None else line
            if not re.search(r'Assertion.*failed|Segmentation fault|panicked|Traceback|\bERROR\b|\(EE\)|\bfailed\b', diagnostic, re.I):
                continue
            row = {'log': name, 'line': line}
            if name == 'weston.stdout' and (line == 'Failed to initialize glamor, falling back to sw' or (stopping and line in shutdown_lines)):
                expected.append(row)
            else:
                rejected.append(row)
    return {'fatal_lines': rejected, 'expected_noop_lines': expected, 'scope': 'Exact Xwayland software-glamor fallback and post-stop disconnect only; never use this exemption for client graphics or device/shader errors'}


def protocol_headers(run):
    """Fill only an omitted Architecture: all header package in a new overlay."""
    if Path('/opt/handheld/sysroot/usr/include/X11/X.h').is_file():
        write_json(run / 'protocol-headers.json', {'overlay': None, 'scope': 'Complete SDK already supplies X11 protocol headers'})
        return []
    package = 'x11proto-dev'
    architecture, version = subprocess.check_output(['dpkg-query', '-W', '-f=${Architecture} ${Version}', package], text=True).split(' ', 1)
    if architecture != 'all':
        raise ValueError('Refusing architecture-specific native headers in the cross SDK overlay')
    overlay = run / 'sdk-overlay/usr/include'
    files = {}
    for name in subprocess.check_output(['dpkg-query', '-L', package], text=True).splitlines():
        path = Path(name)
        if not name.startswith('/usr/include/X11/') or path.suffix != '.h':
            continue
        if path.is_symlink() or not path.is_file():
            raise ValueError('Unexpected protocol header path: ' + name)
        relative = path.relative_to('/usr/include')
        target = overlay / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, target)
        files[str(relative)] = sha256(target)
    if not (overlay / 'X11/X.h').is_file():
        raise ValueError('Architecture-independent package lacks required X11 protocol headers')
    write_json(run / 'protocol-headers.json', {'package': package, 'architecture': architecture, 'version': version, 'overlay': str(overlay), 'files': files, 'scope': 'Only architecture-independent headers from the pinned image; ARM headers/libraries and original SDK remain intact'})
    return ['-I', str(overlay)]


def verified_input(profile, fetched, name):
    if name not in [ARCHIVE, 'mod_muOS.txt']:
        raise ValueError('Unsupported pinned bridge input')
    fetched = Path(fetched).resolve()
    if not fetched.is_relative_to(REPO / 'work/handheld'):
        raise ValueError('Use a verified fetch-runtime run under the handheld evidence directory')
    pin = profile['pins']['device_inventory']
    if sha256(REPO / pin['path']) != pin['sha256']:
        raise ValueError('Device inventory pin changed')
    inventory = json.loads((REPO / pin['path']).read_text())
    expected = next(record for record in inventory['files'] if record['path'].endswith('/' + name))
    archive = fetched / 'inputs' / name
    if archive.is_symlink() or archive.stat().st_size != expected['size'] or sha256(archive) != expected['sha256']:
        raise ValueError('Bridge runtime/module differs from the pinned device input')
    return archive, expected


def verified_archive(profile, fetched):
    return verified_input(profile, fetched, ARCHIVE)


def extract_bundle(run, profile, fetched):
    archive, expected = verified_archive(profile, fetched)
    output = run / 'westonpack'
    argv = ['unsquashfs', '-no-progress', '-d', str(output), str(archive)]
    write_json(run / 'runtime-input.json', {'archive': str(archive), 'device_path': expected['path'], 'sha256': expected['sha256'], 'size': expected['size'], 'extract_argv': argv, 'scope': 'New lab-only extraction of the exact installed runtime; original retained'})
    if run_logged(argv, run / 'extract.log', timeout=90):
        raise ValueError('Westonpack extraction failed')
    index = index_tree(output, 'westonpack-runtime', expected['path'], (output / 'version.txt').read_text().strip())
    write_json(run / 'runtime-index.json', index)
    return output


def command(binary, bundle, scratch, arguments):
    argv = a53_command(binary, scratch, arguments, cwd='/bridge/runtime')
    position = argv.index('-w')
    argv[position:position] = ['-b', f'{bundle}:/bridge/runtime']
    return argv


def abi(run, profile, fetched):
    validate_lab(profile)
    bundle = extract_bundle(run, profile, fetched)
    results, errors = [], []
    cases = [
        ('weston-version', bundle / 'wp_weston', ['--version'], 'weston', '/bridge/runtime/lib_aarch64'),
        ('weston-help', bundle / 'wp_weston', ['--help'], '--backend', '/bridge/runtime/lib_aarch64'),
        ('xwayland-version', bundle / 'bin/Xwayland', ['-version'], 'Xwayland', '/bridge/runtime/lib_aarch64/graphics/mesa_x11_stub:/bridge/runtime/lib_aarch64'),
    ]
    for name, binary, arguments, marker, libraries in cases:
        scratch = run / ('scratch-' + name)
        argv = command(binary, bundle, scratch, arguments)
        env = target_environment()
        # These guest-only paths do not exist for native PRoot/QEMU's loader.
        env['LD_LIBRARY_PATH'] = libraries
        env.update(HOME='/tmp', XDG_CACHE_HOME='/tmp/cache', XDG_CONFIG_HOME='/tmp/config', XDG_DATA_HOME='/tmp/data')
        status = run_logged(argv, run / (name + '.log'), timeout=30, env=env)
        text = (run / (name + '.log')).read_text(errors='replace')
        passed = status == 0 and marker.lower() in text.lower() and not any(word in text.lower() for word in ['error while loading', 'version `', 'segmentation fault'])
        results.append({'name': name, 'argv': argv, 'library_path': libraries, 'binary_sha256': sha256(binary), 'exit_code': status, 'passed': passed, 'log_sha256': sha256(run / (name + '.log'))})
        if not passed:
            errors.append(f'Pinned ARM runtime startup failed: {name}')
    write_json(run / 'runtime-abi.json', {'results': results, 'errors': errors, 'scope': 'Exact ARM runtime CLI startup under A53/target libc; no compositor, sockets, EGL, GPU, input or presentation initialized'})
    return errors


def build_client(run, profile):
    source = run / 'x11.c'
    shutil.copy2(REPO / 'tools/handheld/probes/x11.c', source)
    binary = run / 'x11-client.aarch64'
    argv = ['/usr/local/bin/handheld-linker', '-O2', '-Wall', '-Wextra', '-Werror', *protocol_headers(run), str(source), '-o', str(binary), '-lX11']
    write_json(run / 'compile-command.json', {'argv': argv, 'scope': 'Lab-only pure Xlib protocol client; no GL/GPU libraries'})
    if run_logged(argv, run / 'compile.log', timeout=60):
        raise ValueError('X11 protocol client compilation failed')
    runtime = json.loads((REPO / profile['pins']['runtime_rootfs']['path']).read_text())
    errors = audit(binary, runtime, run / 'client-elf-closure')
    if errors:
        raise ValueError('; '.join(errors))
    return binary


def start(run, profile, fetched):
    if os.environ.get('RERAC_NAMESPACE_LAB') != '1':
        return ['bridge-start requires the separate rootless namespace lab']
    validate_lab(profile)
    freeze_source(run)
    bundle = extract_bundle(run, profile, fetched)
    binary = build_client(run, profile)
    errors = []
    root = run / 'owned'
    (root / 'tmp/.X11-unix').mkdir(parents=True)
    (root / 'ipc').mkdir()
    write_json(root / 'manifest.json', {'kind': 'rerac-owned-namespace-lab-run', 'purpose': 'Exact pinned ARM headless Weston/Xwayland plus real Xlib client; no GPU or device writes'})
    request = {'root': str(root), 'bundle': str(bundle), 'client': str(binary)}
    write_json(run / 'bridge-request.json', request)
    before = Path('/proc/self/mountinfo').read_text()
    argv = [sys.executable, '-B', str(REPO / 'tools/handheld/src/bridge_worker.py'), str(run / 'bridge-request.json')]
    status = run_logged(argv, run / 'bridge-worker.log', timeout=45)
    if status:
        errors.append(f'Scoped ARM bridge startup/protocol failed ({status}); inspect owned logs and bridge-worker.log')
    if before != Path('/proc/self/mountinfo').read_text() or any((root / 'ipc').iterdir()) or any((root / 'tmp/.X11-unix').iterdir()):
        errors.append('Scoped bridge altered outer mounts or leaked IPC')
    if not errors and json.loads((root / 'protocol.json').read_text()).get('passed') is not True:
        errors.append('Missing successful real X11 protocol client result')
    log_audit = audit_logs(root)
    if log_audit['fatal_lines']:
        errors.append('Runtime startup or teardown has a fatal error; inspect log-audit.json')
    write_json(run / 'log-audit.json', log_audit)
    write_json(run / 'bridge-result.json', {'passed': not errors, 'errors': errors, 'scope': 'Exact ARM userspace/runtime and actual X11 protocol on native lab kernel; no target kernel, GPU, EGL/Bevy presentation, input, audio or performance claim'})
    return errors
