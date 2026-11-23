"""Generic ARM system lab, with immutable boot inputs and per-run disk overlays."""

import gzip
import json
import re
from pathlib import Path
import shutil
import subprocess

from common import REPO, run_logged, sha256, write_json
from cpu import validate_lab
from runner import readonly_mount
from build import freeze_source
from bridge import extract_bundle, build_client, audit_logs, verified_archive, verified_input
import seatd
import initrd as boot_initrd


BASE_URL = 'https://deb.debian.org/debian/dists/bookworm/main/installer-arm64/20230607+deb12u15/images/'
BOOT = {
    'linux': '84b9c190bb4589c4a9527e3191fec051f9f115e88f0a3e8afae96ba0dfb4dfef',
    'initrd.gz': '3b451f2098ae2e3ccf76b618ba742184d795393c25d6b229130ab106bc33ffa5',
}
MODULE_PACKAGE = {
    'file': 'linux-image-6.1.0-50-arm64_6.1.176-1_arm64.deb',
    'url': 'https://deb.debian.org/debian/pool/main/l/linux-signed-arm64/linux-image-6.1.0-50-arm64_6.1.176-1_arm64.deb',
    'sha256': '914f75b57a8e165d85fb910c3e2dcc7000a05a9fea3f42f90b26e8dd590d5f06',
}
FAT_FORMATTER = {
    'file': 'dosfstools_4.2-1_amd64.deb',
    'url': 'https://deb.debian.org/debian/pool/main/d/dosfstools/dosfstools_4.2-1_amd64.deb',
    'sha256': '71b0471242f7bb777264cdab55c141f1fc043b443105633a38708e125f90c4ea',
    'size': 141936,
}


def module_overlay(run, previous=None):
    package = run / MODULE_PACKAGE['file']
    if previous:
        shutil.copy2(previous / package.name, package)
    elif run_logged(['curl', '-fL', '--retry', '2', '--connect-timeout', '10', '--max-time', '180', MODULE_PACKAGE['url'], '-o', str(package)], run / 'kernel-package.fetch.log', timeout=190):
        raise ValueError('Matching kernel module package download failed')
    if sha256(package) != MODULE_PACKAGE['sha256']:
        raise ValueError('Kernel package differs from the official package metadata pin')
    extracted = run / 'kernel-package'
    if run_logged(['dpkg-deb', '-x', str(package), str(extracted)], run / 'kernel-package.extract.log', timeout=60):
        raise ValueError('Kernel package extraction failed')
    modules = extracted / 'lib/modules/6.1.0-50-arm64'
    names = {path.stem.replace('-', '_'): str(path.relative_to(modules)) for path in modules.rglob('*.ko')}
    builtin = {Path(line).stem.replace('-', '_') for line in (modules / 'modules.builtin').read_text().splitlines()}
    ordered, visiting = [], set()

    def include(name):
        name = name.replace('-', '_')
        if name in builtin or names.get(name) in ordered:
            return
        if name not in names or name in visiting:
            raise ValueError('Unknown or cyclic kernel module dependency: ' + name)
        visiting.add(name)
        text = subprocess.check_output(['aarch64-linux-gnu-readelf', '-p', '.modinfo', str(modules / names[name])], text=True, timeout=15)
        dependencies = re.findall(r'\]\s+depends=([^\n]*)', text)
        if len(dependencies) != 1 or 'vermagic=6.1.0-50-arm64 ' not in text:
            raise ValueError('Missing module dependency/version metadata: ' + name)
        for dependency in filter(None, dependencies[0].strip().split(',')):
            include(dependency)
        visiting.remove(name)
        ordered.append(names[name])

    for name in ['virtio_pci', 'virtio_blk', '9pnet_virtio', '9p', 'crc32c_generic', 'ext4', 'loop', 'squashfs', 'vfat', 'nls_cp437', 'nls_ascii']:
        include(name)
    stage = run / 'module-overlay'
    stage.mkdir()
    paths = []
    script = ['#!/bin/sh']
    for name in ordered:
        relative = Path('lib/modules/6.1.0-50-arm64') / name
        target = stage / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(modules / name, target)
        paths.append(str(relative))
        script.append(f'insmod /{relative} || fail module-{Path(name).name}')
    (stage / 'rerac-modules.sh').write_text('\n'.join(script) + '\n')
    addon = run / 'vm-modules.cpio'
    # Kernel initramfs extraction requires parent-directory records before files.
    if run_logged(['bsdtar', '--format=newc', '-cf', str(addon), '-C', str(stage), '.'], run / 'module-overlay.log', timeout=15):
        raise ValueError('VM module overlay packing failed')
    compressed = run / 'vm-modules.cpio.gz'
    with compressed.open('xb') as output:
        output.write(gzip.compress(addon.read_bytes(), mtime=0))
    return {'package': MODULE_PACKAGE, 'sha256': sha256(compressed), 'files': {name: sha256(stage / name) for name in paths}}


def prepare(run, profile, reference=None):
    validate_lab(profile)
    if not readonly_mount('/runtime'):
        raise ValueError('VM preparation requires the immutable runtime mount')
    previous = verify_inputs(reference, profile)[0] if reference else None
    inputs = {}
    for name, expected in BOOT.items():
        path = run / name
        url = BASE_URL + 'netboot/debian-installer/arm64/' + name
        if previous:
            shutil.copy2(previous / name, path)
        elif run_logged(['curl', '-fL', '--retry', '2', '--connect-timeout', '10', '--max-time', '180', url, '-o', str(path)], run / (name + '.fetch.log'), timeout=190):
            raise ValueError('Boot input download failed: ' + name)
        if sha256(path) != expected:
            raise ValueError('Boot input differs from the pinned official checksum: ' + name)
        inputs[name] = {'url': url, 'sha256': expected, 'size': path.stat().st_size}
    modules = module_overlay(run, previous)
    formatter = run / FAT_FORMATTER['file']
    if previous and (previous / formatter.name).is_file():
        shutil.copy2(previous / formatter.name, formatter)
    elif run_logged(['curl', '-fL', '--retry', '2', '--connect-timeout', '10', '--max-time', '45', FAT_FORMATTER['url'], '-o', str(formatter)], run / 'formatter.fetch.log', timeout=50):
        raise ValueError('Pinned FAT formatter download failed')
    if formatter.stat().st_size != FAT_FORMATTER['size'] or sha256(formatter) != FAT_FORMATTER['sha256']:
        raise ValueError('FAT formatter differs from official Debian package metadata')
    # mkfs populates a new sparse regular image. It never mounts or alters the
    # source tree, any host block device, or any existing disk image.
    base = run / 'muos-base.ext4'
    if previous:
        if run_logged(['cp', '--reflink=auto', '--sparse=always', str(previous / base.name), str(base)], run / 'base-copy.log', timeout=120):
            raise ValueError('New preserved base image copy failed')
        write_json(run / 'input-origin.json', {'run': str(previous), 'manifest_sha256': sha256(previous / 'vm-inputs.json'), 'scope': 'Verified immutable boot/package/base inputs reused; new module overlay and manifest'})
    else:
        with base.open('xb') as output:
            output.truncate(4 * 1024**3)
        if run_logged(['mkfs.ext4', '-F', '-q', '-d', '/runtime', str(base)], run / 'mkfs.log', timeout=180):
            raise ValueError('New VM base image population failed')
    base.chmod(0o444)
    write_json(run / 'vm-inputs.json', {'schema': 1, 'kind': 'rerac-generic-arm-vm-inputs', 'boot': inputs, 'modules': modules, 'fat_formatter': FAT_FORMATTER, 'base': {'file': base.name, 'sha256': sha256(base), 'size': base.stat().st_size}, 'runtime_pin': profile['pins']['runtime_rootfs'], 'scope': 'Generic Debian kernel and initrd, pinned muOS userspace; not a board boot or the stock 4.9 kernel'})
    return []


def verify_inputs(root, profile):
    root = Path(root).resolve()
    if not root.is_relative_to(REPO / 'work/handheld'):
        raise ValueError('VM inputs must be a preserved handheld evidence run')
    record = json.loads((root / 'vm-inputs.json').read_text())
    if record.get('kind') != 'rerac-generic-arm-vm-inputs' or record.get('runtime_pin') != profile['pins']['runtime_rootfs']:
        raise ValueError('VM userspace provenance differs from the target pin')
    for name, expected in BOOT.items():
        path = root / name
        if path.is_symlink() or sha256(path) != expected:
            raise ValueError('Changed VM boot input: ' + name)
    if any((root / name).is_symlink() for name in ['vm-modules.cpio.gz', MODULE_PACKAGE['file']]) or record.get('modules', {}).get('package') != MODULE_PACKAGE or sha256(root / 'vm-modules.cpio.gz') != record['modules']['sha256'] or sha256(root / MODULE_PACKAGE['file']) != MODULE_PACKAGE['sha256']:
        raise ValueError('Missing or changed matching kernel modules')
    base = root / 'muos-base.ext4'
    if base.is_symlink() or record['base']['file'] != base.name or base.stat().st_size != record['base']['size'] or sha256(base) != record['base']['sha256']:
        raise ValueError('Changed VM base image')
    if 'fat_formatter' in record:
        path = root / FAT_FORMATTER['file']
        if record['fat_formatter'] != FAT_FORMATTER or path.is_symlink() or path.stat().st_size != FAT_FORMATTER['size'] or sha256(path) != FAT_FORMATTER['sha256']:
            raise ValueError('Changed FAT formatter input')
    return root, record


def check_loop_report(evidence, mount):
    errors = []
    if evidence.get('passed') is not True or evidence.get('errors') != [] or evidence.get('before') != evidence.get('after') or 'before' not in evidence:
        errors.append('Runtime loop caller state was not preserved')
    cases = evidence.get('fault_cases', [])
    names = ['before-arm', 'after-arm', 'exception', 'mounted-kill']
    if len(cases) != len(names) or {row.get('mode') for row in cases} != set(names):
        errors.append('Runtime loop fault coverage is incomplete')
    for case in cases:
        expected = 7 if case.get('mode') == 'exception' else -9
        flags = 1 if case.get('mode') == 'before-arm' else 5
        cleanup = case.get('cleanup', {})
        if case.get('passed') is not True or case.get('exit_code') != expected or cleanup.get('released') is not True or cleanup.get('error') is not None or cleanup.get('owned_when_closing') is not True or cleanup.get('observed_flags') != flags:
            errors.append('Runtime loop fault did not cleanly release its own image')
    retained = evidence.get('retained', {})
    if retained.get('sentinel_mounted') is not True or not re.fullmatch(r'[0-9a-f]{64}', retained.get('sentinel_binary_before', '')) or retained['sentinel_binary_before'] != retained.get('sentinel_binary_after') or any(not re.fullmatch(r'/dev/loop[0-9]+', retained.get(key, '')) for key in ['sentinel_device', 'owned_device']) or retained['sentinel_device'] == retained['owned_device']:
        errors.append('Unrelated mounted runtime preservation is unproven')
    if mount.get('read_only') is not True or mount.get('write_errno') != 30 or not mount.get('filesystem_flags', 0) & 1:
        errors.append('Runtime mount did not prove read-only filesystem and write rejection')
    return errors


def check_foreground_report(evidence):
    errors = []
    paths = ['/run/muos/system/foreground_process', '/opt/muos/config/system/foreground_process']
    modes = {'modern-only', 'legacy-only', 'body-error', 'during-registration', 'after-registration', 'foreign-value', 'path-replaced', 'busy', 'helper-failure', 'appeared-field'}
    original = {path: b'muxplore'.hex() for path in paths}
    normal = evidence.get('normal', {})
    if evidence.get('passed') is not True or evidence.get('errors') != []:
        errors.append('Foreground VM suite did not pass')
    if normal.get('passed') is not True or normal.get('exit_code') != 0 or normal.get('before') != original or normal.get('after') != original or normal.get('registered') != {path: b'x11-client.aarch64'.hex() for path in paths}:
        errors.append('Actual ARM client foreground registration/restoration is incomplete')
    cases = evidence.get('cases', [])
    if len(cases) != len(modes) or {case.get('mode') for case in cases} != modes:
        errors.append('Foreground fault coverage is incomplete')
    for case in [dict(normal, mode='normal'), *cases]:
        mode = case.get('mode')
        expected = -9 if mode in ['during-registration', 'after-registration'] else 8 if mode == 'body-error' else 9 if mode in ['busy', 'helper-failure'] else 0 if mode == 'normal' else 7
        before = dict(original)
        if mode in ['modern-only', 'appeared-field']:
            before[paths[1]] = None
        elif mode == 'legacy-only':
            before[paths[0]] = None
        elif mode == 'busy':
            before[paths[0]] = b'user-game'.hex()
        after = dict(before)
        if mode in ['foreign-value', 'path-replaced']:
            after[paths[0]] = b'another-port'.hex()
        elif mode == 'appeared-field':
            after[paths[1]] = b'another-port'.hex()
        if case.get('passed') is not True or case.get('exit_code') != expected or case.get('before') != before or case.get('after') != after:
            errors.append('Foreground status/state evidence is inconsistent: ' + str(mode))
        cleanup = case.get('cleanup')
        if mode == 'busy':
            if cleanup is not None:
                errors.append('Busy foreground unexpectedly acquired a watcher')
            continue
        cleanup = cleanup or {}
        helper_status = 1 if mode in ['modern-only', 'helper-failure', 'appeared-field'] else 0
        error = cleanup.get('error')
        allowed_error = error is None or (mode == 'during-registration' and isinstance(error, str) and error.startswith('BrokenPipeError: ')) or (mode == 'helper-failure' and error == 'RuntimeError: Pinned muOS helper did not complete foreground registration')
        if cleanup.get('cleanup_complete') is not True or cleanup.get('registered') is not (mode != 'helper-failure') or cleanup.get('helper_exit_code') != helper_status or not allowed_error or not isinstance(cleanup.get('watcher_pid'), int) or cleanup['watcher_pid'] <= 1:
            errors.append('Foreground watcher/helper cleanup is incomplete: ' + str(mode))
        states = cleanup.get('states', [])
        active = [path for path in paths if before[path] is not None]
        if len(states) != len(active) or [row.get('path') for row in states] != active:
            errors.append('Foreground cleanup field coverage is incomplete: ' + str(mode))
        for row in states:
            action = 'restored'
            if row.get('path') == paths[0] and mode in ['foreign-value', 'path-replaced']:
                action = 'preserved-foreign-value' if mode == 'foreign-value' else 'preserved-replacement'
            elif row.get('path') == paths[1] and mode == 'helper-failure':
                action = 'already-original'
            if row.get('action') != action or not isinstance(row.get('inode'), int) or row['inode'] <= 0 or not isinstance(row.get('device'), int):
                errors.append('Foreground cleanup ownership/action is inconsistent: ' + str(mode))
    return errors


def memory_contract(guest, diagnostic_mib=None):
    if diagnostic_mib not in (None, 2048):
        raise ValueError('Only the explicit 2048 MiB software graphics diagnostic is supported')
    total = re.search(r'^MemTotal:\s+(\d+) kB$', guest.get('meminfo', ''), re.M)
    swap = re.search(r'^SwapTotal:\s+(\d+) kB$', guest.get('meminfo', ''), re.M)
    ceiling = (diagnostic_mib or 1024) * 1024
    floor = 900000 if diagnostic_mib is None else ceiling - 150000
    errors = []
    if not total or not floor <= int(total[1]) <= ceiling:
        errors.append('Missing or unexpected guest memory receipt')
    if not swap or int(swap[1]) != 0:
        errors.append('Guest must report zero swap')
    return {'requested_mib': diagnostic_mib or 1024, 'diagnostic_only': diagnostic_mib is not None, 'capacity_gate_eligible': diagnostic_mib is None, 'feasibility_passed': False, 'errors': errors, 'scope': 'Capacity receipt only; graphics success never establishes the complete 650 MiB port-stack budget, transition or handheld feasibility gate'}


def bridge(run, profile, fetched, inputs, seatd_candidate=None, runtime_image=False, foreground=False, crusty_loader=False, vfat=False, runtime_candidate=None, software_candidate=None, software_level=1, software_data=Path('/game-data'), software_diagnostic_memory_mib=None, software_malloc_arena_max=None, memory_scope=False):
    validate_lab(profile)
    if memory_scope and (runtime_candidate or software_candidate):
        raise ValueError('Memory scope requires current-source helpers, without frozen runtime/software candidates')
    if software_diagnostic_memory_mib not in (None, 2048) or (software_diagnostic_memory_mib and not software_candidate):
        raise ValueError('Larger guest memory is only an explicit software game graphics diagnostic')
    if software_malloc_arena_max not in (None, 2) or (software_malloc_arena_max and not software_candidate):
        raise ValueError('Allocator arena diagnosis requires a software game candidate and the explicit two-arena setting')
    if software_candidate and (not seatd_candidate or runtime_candidate or runtime_image or foreground or crusty_loader):
        raise ValueError('The software overlay is a separate lane from the production runtime/foreground/Crusty contracts')
    if runtime_candidate and (seatd_candidate or not all([runtime_image, foreground, crusty_loader])):
        raise ValueError('Shared runtime controller tests require --runtime-image --foreground --crusty-loader, without --seatd-candidate')
    root, receipt = verify_inputs(inputs, profile)
    freeze_source(run)
    software_mode = None
    if runtime_image:
        archive, pin = verified_archive(profile, fetched)
        (run / 'owned/runtime').mkdir(parents=True)
        shutil.copy2(archive, run / 'owned/runtime.squashfs')
        write_json(run / 'runtime-input.json', {'archive': str(archive), 'device_path': pin['path'], 'sha256': pin['sha256'], 'size': pin['size'], 'scope': 'New unique run-owned image copy for read-only kernel loop mount; no extraction or shared installed loop'})
    else:
        extract_bundle(run, profile, fetched)
    if software_candidate:
        import software
        software_mode = software.prepare(run, profile, software_candidate, level=software_level, data_dir=software_data, malloc_arena_max=software_malloc_arena_max)
    if software_diagnostic_memory_mib and software_mode != 'game':
        raise ValueError('Larger guest memory is only an explicit software game graphics diagnostic')
    if software_mode == 'game':
        write_json(run / 'allocator-policy.json', {'malloc_arena_max': software_malloc_arena_max, 'diagnostic': software_malloc_arena_max is not None, 'production_validated': False, 'scope': 'Owned game child only; ambient glibc/malloc tuning cleared. RAM, swap, scene, quality and frame contract unchanged.'})
    build_client(run, profile)
    selected = '/lab/westonpack/seatd'
    if runtime_candidate:
        import presentation
        candidate, info = presentation.validate(runtime_candidate, profile)
        shutil.copytree(candidate, run / 'launch-runtime')
        write_json(run / 'runtime-candidate.json', {'candidate': str(candidate), 'manifest_sha256': sha256(candidate / 'build-info.json'), 'manifest': info})
        selected = '/lab/launch-runtime/seatd.aarch64'
    if seatd_candidate:
        candidate, info = seatd.validate(seatd_candidate, profile)
        shutil.copy2(candidate / 'seatd.aarch64', run / 'seatd.aarch64')
        write_json(run / 'seatd-origin.json', {'candidate': str(candidate), 'manifest': info, 'manifest_sha256': sha256(candidate / 'build-info.json'), 'scope': 'Private upstream daemon replaces only this run daemon; pinned runtime and original archive remain intact'})
        selected = '/lab/seatd.aarch64'
    if foreground:
        module, pin = verified_input(profile, fetched, 'mod_muOS.txt')
        shutil.copy2(module, run / module.name)
        write_json(run / 'foreground-input.json', {'source': str(module), 'device_path': pin['path'], 'sha256': pin['sha256'], 'size': pin['size'], 'scope': 'Exact pinned module, simulated existing foreground OS fields only inside the disposable guest'})
    if crusty_loader:
        source = run / 'crusty_loader.c'
        shutil.copy2(REPO / 'tools/handheld/probes/crusty_loader.c', source)
        argv = ['/usr/local/bin/handheld-linker', '-std=c11', '-O2', '-g', '-Wall', '-Wextra', '-Werror', str(source), '-o', str(run / 'crusty-loader.aarch64'), '-ldl']
        write_json(run / 'loader-compile-command.json', {'argv': argv, 'source_sha256': sha256(source)})
        if run_logged(argv, run / 'loader-compile.log', timeout=30):
            raise ValueError('Crusty loader probe compilation failed')
        from elf import audit
        runtime = json.loads((REPO / profile['pins']['runtime_rootfs']['path']).read_text())
        if audit(run / 'crusty-loader.aarch64', runtime, run / 'loader-elf-closure'):
            raise ValueError('Crusty loader probe ABI closure failed')
    if vfat:
        if receipt.get('fat_formatter') != FAT_FORMATTER:
            raise ValueError('Prepare fresh VM inputs with the pinned FAT formatter/modules; --reference preserves earlier inputs')
        tool = run / 'format-tool'
        if run_logged(['dpkg-deb', '-x', str(root / FAT_FORMATTER['file']), str(tool)], run / 'formatter.extract.log', timeout=15):
            raise ValueError('Pinned FAT formatter extraction failed')
        disk = run / 'sd2-vfat.raw'
        # Each lifecycle case keeps its own 53-MiB runtime image for audit.
        # Doubling route coverage needs more disposable disk, not guest RAM.
        disk_mib = 1536 if runtime_candidate and presentation.MOUNT_NET_CAPABILITY in info.get('capabilities', []) else 512 if runtime_candidate else 256
        with disk.open('xb') as output:
            output.truncate(disk_mib * 1024**2)
        argv = [str(tool / 'sbin/mkfs.fat'), '-F', '32', '-n', 'RERAC_LAB', str(disk)]
        write_json(run / 'vfat-request.json', {'argv': argv, 'formatter': FAT_FORMATTER, 'disk': disk.name, 'size': disk.stat().st_size, 'mount': '/mnt/sdcard', 'scope': 'New disposable virtual SD2 volume; no host block device or physical card'})
        if run_logged(argv, run / 'formatter.log', timeout=15):
            raise ValueError('Owned FAT disk image creation failed')
    write_json(run / 'guest-request.json', {'seatd': selected, 'runtime_image': runtime_image, 'foreground': foreground, 'crusty_loader': crusty_loader, 'vfat': vfat, 'launch_runtime': bool(runtime_candidate), 'software': software_mode, 'memory_scope': memory_scope, 'owned_root': '/mnt/sdcard/rerac/lab/runs/' + run.name if vfat else '/lab/owned'})
    code = run / 'runtime-code'
    code.mkdir()
    for name in ['namespaces.py', 'weston.py', 'squashfs.py', 'foreground.py', 'client.py', 'launch.py']:
        origin = run / 'launch-runtime/runtime' / name if runtime_candidate else REPO / 'crates/rc-engine/handheld' / name
        shutil.copy2(origin, code / name)
    if not runtime_candidate or presentation.MEMORY_CAPABILITY in info.get('capabilities', []):
        origin = run / 'launch-runtime/runtime/memory.py' if runtime_candidate else REPO / 'crates/rc-engine/handheld/memory.py'
        shutil.copy2(origin, code / 'memory.py')
    if memory_scope:
        shutil.copy2(REPO / 'tools/handheld/src/memory_vm.py', run / 'memory_vm.py')
    shutil.copy2(REPO / 'tools/handheld/src/vm_worker.py', run / 'vm_worker.py')
    shutil.copy2(REPO / 'tools/handheld/src/vm_controller.py', run / 'vm_controller.py')
    shutil.copy2(REPO / 'tools/handheld/src/foreground_vm.py', run / 'foreground_vm.py')
    shutil.copy2(REPO / 'tools/handheld/src/vm_storage.py', run / 'vm_storage.py')
    shutil.copy2(REPO / 'tools/handheld/src/launch_vm.py', run / 'launch_vm.py')
    if software_mode:
        shutil.copy2(REPO / 'tools/handheld/src/software_vm.py', run / 'software_vm.py')
    (run / 'owned/tmp/.X11-unix').mkdir(parents=True)
    (run / 'owned/ipc').mkdir()
    stage = run / 'init-overlay'
    stage.mkdir()
    (stage / 'bin').mkdir()
    for applet in ['sh', 'mkdir', 'mount', 'insmod', 'chroot', 'umount', 'sync', 'poweroff', 'sleep']:
        (stage / 'bin' / applet).symlink_to('busybox')
    shutil.copy2(REPO / 'tools/handheld/probes/vm-init.sh', stage / 'init')
    (stage / 'init').chmod(0o755)
    addon = run / 'init-overlay.cpio'
    if run_logged(['bsdtar', '--format=newc', '-cf', str(addon), '-C', str(stage), 'bin', 'init'], run / 'init-overlay.log', timeout=15):
        raise ValueError('VM init overlay packing failed')
    initrd = run / 'initrd.gz'
    minimal = boot_initrd.derive(run, root / 'initrd.gz')
    with initrd.open('xb') as output:
        with minimal.open('rb') as original:
            shutil.copyfileobj(original, output)
        with (root / 'vm-modules.cpio.gz').open('rb') as modules:
            shutil.copyfileobj(modules, output)
        output.write(gzip.compress(addon.read_bytes(), mtime=0))
    overlay = run / 'root.qcow2'
    if run_logged(['qemu-img', 'create', '-f', 'qcow2', '-F', 'raw', '-b', str(root / 'muos-base.ext4'), str(overlay)], run / 'disk-overlay.log', timeout=15):
        raise ValueError('VM owned disk overlay failed')
    argv = ['qemu-system-aarch64', '-machine', 'virt', '-cpu', 'cortex-a53', '-accel', 'tcg', '-smp', '4', '-m', str(software_diagnostic_memory_mib or 1024), '-display', 'none', '-monitor', 'none', '-serial', 'stdio', '-nic', 'none', '-no-reboot', '-kernel', str(root / 'linux'), '-initrd', str(initrd), '-append', 'console=ttyAMA0 rdinit=/init panic=-1', '-drive', f'if=none,id=root,format=qcow2,file={overlay}', '-device', 'virtio-blk-pci,drive=root', '-virtfs', f'local,path={run},mount_tag=lab,security_model=none,id=lab']
    if vfat:
        argv += ['-drive', f'if=none,id=sd2,format=raw,file={run / "sd2-vfat.raw"}', '-device', 'virtio-blk-pci,drive=sd2']
    if software_mode == 'game':
        fixture = json.loads((run / 'game-fixture.json').read_text())
        argv += ['-virtfs', f'local,path={fixture["root"]},mount_tag=fixtures,security_model=none,readonly=on,id=fixtures']
    version = subprocess.check_output(['qemu-system-aarch64', '--version'], text=True)
    write_json(run / 'vm-command.json', {'argv': argv, 'memory_mib': software_diagnostic_memory_mib or 1024, 'diagnostic_only': software_diagnostic_memory_mib is not None, 'qemu': version, 'inputs': receipt, 'input_run': str(root), 'initrd_sha256': sha256(initrd), 'scope': 'Actual ARM system emulation with generic kernel, private disk overlay, no network/GPU/host devices; writable share restricted to this run; larger-memory diagnostic cannot pass the feasibility gate'})
    # The two namespace routes run all deadline and cleanup cases under TCG.
    # Keep the guest's per-case bounds and allow slower build hosts enough
    # wall time for the complete lifecycle suite.
    if software_mode == 'game':
        vm_timeout = 1320
    elif runtime_candidate and presentation.MOUNT_NET_CAPABILITY in info.get('capabilities', []):
        vm_timeout = 720
    else:
        vm_timeout = 300 if runtime_candidate or software_mode else 180
    status = run_logged(argv, run / 'serial.log', timeout=vm_timeout)
    errors = []
    serial = (run / 'serial.log').read_text(errors='replace')
    if status or 'RERAC_VM_USERSPACE_EXIT=0' not in serial or 'RERAC_VM_CLEAN_UNMOUNT' not in serial or 'RERAC_VM_BOOT_FAILED' in serial or 'Kernel panic' in serial:
        errors.append(f'Generic ARM VM startup/bridge failed ({status}); inspect serial.log and owned logs')
    for name in ['protocol.json', 'server-exit.json', 'seatd-exit.json']:
        path = run / 'owned' / name
        data = json.loads(path.read_text()) if path.is_file() else {}
        if (name == 'protocol.json' and data.get('passed') is not True) or (name != 'protocol.json' and (data.get('exit_code') != 0 or data.get('forced') is not False)):
            errors.append('Incomplete or failed VM contract: ' + name)
    guest_path = run / 'owned/guest.json'
    guest = json.loads(guest_path.read_text()) if guest_path.is_file() else {}
    cpuinfo = guest.get('cpuinfo', '')
    if guest.get('uname', [None] * 5)[2:5:2] != ['6.1.0-50-arm64', 'aarch64'] or len(re.findall(r'^processor\s*:', cpuinfo, re.M)) != 4 or len(re.findall(r'^CPU part\s*:\s*0xd03$', cpuinfo, re.M)) != 4 or re.search(r'^Features.*\batomics\b', cpuinfo, re.M):
        errors.append('Missing or unexpected actual ARM guest kernel/CPU receipt')
    capacity = memory_contract(guest, software_diagnostic_memory_mib)
    write_json(run / 'memory-contract.json', capacity)
    errors.extend(capacity['errors'])
    if any((run / 'owned/ipc').iterdir()) or any((run / 'owned/tmp/.X11-unix').iterdir()):
        errors.append('Owned VM IPC mount contents escaped teardown')
    if runtime_image:
        path = run / 'owned/loop-scope.json'
        evidence = json.loads(path.read_text()) if path.is_file() else {}
        path = run / 'owned/runtime-mount.json'
        mount = json.loads(path.read_text()) if path.is_file() else {}
        errors.extend(check_loop_report(evidence, mount))
    if foreground:
        path = run / 'owned/foreground-scope.json'
        evidence = json.loads(path.read_text()) if path.is_file() else {}
        errors.extend(check_foreground_report(evidence))
    if crusty_loader:
        path = run / 'owned/loader.json'
        evidence = json.loads(path.read_text()) if path.is_file() else {}
        expected = {'kind': 'rerac-crusty-loader', 'passed': True, 'intercepted_methods': 10, 'platform_extension': True, 'os_egl_sdl': True, 'temporary_aliases': 2, 'gpu_initialized': False, 'clean_close': True, 'cleanup_interposition': False}
        if evidence != expected:
            errors.append('Actual ARM Crusty loader/interposition contract is incomplete')
        path = run / 'owned/loader-storage.json'
        storage = json.loads(path.read_text()) if path.is_file() else {}
        if storage.get('ordinary_on_disk') is not True or storage.get('private_aliases') is not True:
            errors.append('Crusty loader paths did not separate ephemeral aliases from ordinary run files')
        for key, folder in [('TMPDIR', ''), ('HOME', 'home'), ('XDG_CACHE_HOME', 'cache'), ('XDG_CONFIG_HOME', 'config'), ('XDG_DATA_HOME', 'data')]:
            path = run / 'owned/tmp' / folder / 'ordinary-loader-payload'
            if storage.get('ordinary', {}).get(key) is not True or path.is_symlink() or not path.is_file() or path.read_bytes() != (key + ' stays on the run disk').encode():
                errors.append('Ordinary client files did not reach the run disk: ' + key)
        path = run / 'owned/loader.log'
        if not path.is_file() or re.search(r'\bERROR\b|\bfailed\b|Segmentation fault|panicked|Traceback|symlink:', path.read_text(errors='replace'), re.I):
            errors.append('Crusty loader logs are missing or contain unexpected errors')
    if vfat:
        path = run / 'owned/storage-scope.json'
        storage = json.loads(path.read_text()) if path.is_file() else {}
        if storage.get('passed') is not True or storage.get('source') != '/dev/vdb' or storage.get('filesystem') != 'vfat' or storage.get('mount') != '/mnt/sdcard' or storage.get('symlink_errno') not in [1, 95] or storage.get('owned_root') != '/mnt/sdcard/rerac/lab/runs/' + run.name or 'RERAC_VM_SD2_CLEAN_UNMOUNT' not in serial:
            errors.append('FAT virtual SD2 storage/lifecycle evidence is incomplete')
    if runtime_candidate:
        path = run / 'owned/controller-scope.json'
        evidence = json.loads(path.read_text()) if path.is_file() else {}
        errors.extend(presentation.check_controller_report(evidence, require_surface=presentation.SURFACE_CAPABILITY in info.get('capabilities', []), require_mount_net=presentation.MOUNT_NET_CAPABILITY in info.get('capabilities', []), require_memory=presentation.MEMORY_CAPABILITY in info.get('capabilities', []), require_game=presentation.GAME_CAPABILITY in info.get('capabilities', []), require_game_startup=presentation.GAME_STARTUP_CAPABILITY in info.get('capabilities', []), require_performance=presentation.PERFORMANCE_CAPABILITY in info.get('capabilities', [])))
        for case in presentation.controller_cases(evidence):
            mode = case.get('mode')
            if mode not in ['protocol', 'loader', 'status7', 'exec-error', 'deadline']:
                continue
            root = run / 'owned/controller-cases' / case.get('directory', mode)
            request = json.loads((root / 'launch-request.json').read_text())
            logs = audit_logs(root, owned_root=request['root'])
            write_json(root / 'host-log-audit.json', logs)
            if logs['fatal_lines']:
                errors.append('Frozen controller server logs contain unexpected errors: ' + mode)
    if memory_scope:
        import memory_vm
        path = run / 'owned/memory-scope.json'
        evidence = json.loads(path.read_text()) if path.is_file() else {}
        errors.extend(memory_vm.check_report(evidence))
    log_audit = audit_logs(run / 'owned')
    if log_audit['fatal_lines']:
        errors.append('Fatal runtime startup/teardown errors')
    write_json(run / 'log-audit.json', log_audit)
    if software_mode:
        if software_mode == 'game' and 'RERAC_VM_FIXTURES_CLEAN_UNMOUNT' not in serial:
            errors.append('Read-only guest fixture share did not unmount cleanly')
        errors.extend(software.check(run, software_mode))
    write_json(run / 'vm-result.json', {'passed': not errors, 'errors': errors, 'scope': 'Pinned ARM userspace headless X11 protocol/teardown on generic virt kernel; not Mali/physical presentation or full package acceptance'})
    return errors
