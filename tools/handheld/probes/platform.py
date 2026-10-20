"""Read-only bridge prerequisites; namespace changes affect only a child process."""

import json
import os
from pathlib import Path
import subprocess
import sys
import signal
import stat


def foreground_state(path):
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC | os.O_NOFOLLOW)
    except FileNotFoundError:
        return {'exists': False}
    except OSError as error:
        return {'exists': True, 'error': str(error)}
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > 4096:
            return {'exists': True, 'error': 'Expected a small regular foreground-state file'}
        return {'exists': True, 'value': os.read(fd, 4096).decode(errors='replace'), 'device': info.st_dev, 'inode': info.st_ino}
    finally:
        os.close(fd)


def inspect_platform(namespace_source):
    # Exercise the production unshare/fork/private-proc/lifecycle, in a fresh
    # child only. No SD2 paths, sockets or payloads are created by this probe.
    child = namespace_source + "\nimport json\ndef report(context):\n print(json.dumps(scope_record(context)),flush=True)\n return 0\nsys.exit(run(report))\n"
    process = subprocess.Popen([sys.executable, '-B', '-c', child], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        stdout, stderr = process.communicate(timeout=10)
    except BaseException:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.communicate()
        raise
    try:
        receipt = json.loads(stdout)
    except ValueError:
        receipt = None
    passed = False
    if process.returncode == 0 and receipt is not None:
        contract = {'__name__': 'platform_namespace_contract'}
        exec(compile(namespace_source, '<namespace-contract>', 'exec'), contract)
        passed = contract['valid_scope'](receipt)
    processes = []
    for path in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            argv = path.read_bytes().replace(b"\0", b" ").decode(errors="replace").strip()
        except OSError:
            continue
        if argv:
            processes.append({"pid": int(path.parent.name), "argv": argv})
    namespaces, namespace_errors = {}, {}
    for name in ['mnt', 'pid', 'net', 'ipc']:
        try:
            namespaces[name] = os.readlink('/proc/self/ns/' + name)
        except OSError as error:
            namespaces[name] = None
            namespace_errors[name] = str(error)
    return {
        "schema": 1, "kind": "device-bridge-prerequisites", "device_writes": False,
        "namespace_probe": {"passed": passed, "exit_code": process.returncode, "stdout": stdout, "stderr": stderr, "receipt": receipt},
        "namespaces": namespaces, "namespace_errors": namespace_errors,
        "processes": sorted(processes, key=lambda item: item["pid"]),
        "mounts": Path("/proc/mounts").read_text(),
        "filesystems": Path('/proc/filesystems').read_text(),
        "foreground": {path: foreground_state(path) for path in ['/run/muos/system/foreground_process', '/opt/muos/config/system/foreground_process']},
        "sdl_settings": {key: foreground_state('/opt/muos/device/config/sdl/' + name) for key, name in [('SDL_ROTATION', 'rotation'), ('SDL_HQ_SCALER', 'scaler'), ('SDL_BLITTER_DISABLED', 'blitter_disabled')]},
        "device_mode": foreground_state('/opt/muos/config/boot/device_mode'),
        "tools": {path: Path(path).is_dir() if path == '/dev/shm' else Path(path).exists() for path in ["/usr/bin/unshare", "/bin/unshare", "/usr/bin/unsquashfs", "/usr/bin/timeout", "/bin/mount", "/dev/uinput", "/dev/shm", '/dev/loop-control']},
    }
