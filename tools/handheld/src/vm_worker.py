"""Trusted task worker in a generic ARM guest with the pinned muOS userspace."""

import json
import errno
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, '/lab/runtime-code')
import namespaces
import weston
import squashfs
import client as graphics_client


ROOT = Path(json.loads(Path('/lab/guest-request.json').read_text()).get('owned_root', '/lab/owned'))
BUNDLE = Path('/lab/westonpack')
MARKER = 'X11 contract passed: private server protocol 11, map, 64x64 to 128x96 resize, sync, destroy and disconnect'


def record(name, value):
    with (ROOT / name).open('x') as output:
        json.dump(value, output)


def body(context):
    bundle = BUNDLE
    if len(sys.argv) == 2:
        bundle = ROOT / 'runtime'
        lease = json.loads((ROOT / 'loop-lease.json').read_text())
        squashfs.mount_runtime(sys.argv[1], bundle, context, lease)
        flags = os.statvfs(bundle).f_flag
        try:
            with (bundle / '.rerac-readonly-probe').open('xb'):
                pass
        except OSError as error:
            if error.errno != errno.EROFS:
                raise
            rejected = error.errno
        else:
            raise RuntimeError('Runtime mount unexpectedly accepted a write')
        if not flags & os.ST_RDONLY:
            raise RuntimeError('Runtime mount does not report read-only filesystem flags')
        record('runtime-mount.json', {'read_only': True, 'write_errno': rejected, 'device': sys.argv[1], 'filesystem_flags': flags, 'mountpoint': str(bundle)})
    request = json.loads(Path('/lab/guest-request.json').read_text())
    paths = namespaces.setup_paths(ROOT, loader_tmp=request.get('crusty_loader', False))
    weston.resources(bundle)
    shell = 'desktop' if request.get('software') in ('surface', 'game') else 'kiosk'
    env = weston.environment(bundle, temporary=paths['temporary'], shell=shell)
    os.chdir(bundle)
    argv = [str(bundle / 'wp_weston'), '--backend=headless', '--renderer=noop', '--shell=' + shell + '-shell.so', '--no-config', '--idle-time=0', '--socket=wayland-rerac', '--xwayland', '--log=' + str(ROOT / 'weston.log')]
    record('server-command.json', {'argv': argv, 'namespaces': {'before': context['before'], 'after': context['after']}})

    def client(display):
        software_code = 0
        if request.get('software'):
            import software_vm
            software_code = software_vm.run(ROOT, display, env)
        if request.get('crusty_loader'):
            client_env = graphics_client.environment(bundle, display, '/usr/lib/libEGL.so.1', '/usr/lib/libSDL2-2.0.so.0')
            with (ROOT / 'loader.log').open('xb') as log:
                loader = subprocess.run(['/lab/crusty-loader.aarch64'], env=client_env, stdout=log, stderr=subprocess.STDOUT, timeout=15)
            lines = (ROOT / 'loader.log').read_text(errors='replace').splitlines()
            reports = [json.loads(line.removeprefix('RERAC_CRUSTY_LOADER ')) for line in lines if line.startswith('RERAC_CRUSTY_LOADER ')]
            if loader.returncode != 0 or len(reports) != 1:
                raise RuntimeError('Actual ARM Crusty loader failed: ' + str(loader.returncode))
            record('loader.json', reports[0])
            aliases = [Path('/tmp/CRUSTY_LIBEGL64.so'), Path('/tmp/CRUSTY_LIBSDL64.so')]
            ordinary = {}
            for key, folder in [('TMPDIR', ''), ('HOME', 'home'), ('XDG_CACHE_HOME', 'cache'), ('XDG_CONFIG_HOME', 'config'), ('XDG_DATA_HOME', 'data')]:
                payload = Path(client_env[key]) / 'ordinary-loader-payload'
                expected = (key + ' stays on the run disk').encode()
                payload.write_bytes(expected)
                saved = ROOT / 'tmp' / folder / payload.name
                ordinary[key] = saved.read_bytes() == expected and saved.stat().st_dev == payload.stat().st_dev == (ROOT / 'tmp').stat().st_dev
            record('loader-storage.json', {'private_aliases': all(path.is_symlink() and path.lstat().st_dev != (ROOT / 'tmp').stat().st_dev for path in aliases), 'ordinary_on_disk': all(ordinary.values()), 'ordinary': ordinary, 'scope': 'Private tmpfs loader aliases; TMPDIR/home/cache/config/data binds reach owned run disk'})
        with (ROOT / 'client.log').open('xb') as log:
            child = subprocess.run(['/lab/x11-client.aarch64'], env={**env, 'DISPLAY': display}, stdout=log, stderr=subprocess.STDOUT, timeout=15)
        passed = child.returncode == 0 and MARKER in (ROOT / 'client.log').read_text(errors='replace')
        record('protocol.json', {'passed': passed, 'exit_code': child.returncode, 'display': display})
        return 0 if passed and software_code == 0 else 1

    return weston.server(argv, env, ROOT, client, context, [request['seatd']])


if __name__ == '__main__':
    record('guest.json', {'uname': list(os.uname()), 'pid': os.getpid(), 'cpuinfo': Path('/proc/cpuinfo').read_text(), 'meminfo': Path('/proc/meminfo').read_text(), 'scope': 'QEMU virt generic kernel; exact muOS userspace, no H700/Mali or physical display'})
    sys.exit(namespaces.run(body))
