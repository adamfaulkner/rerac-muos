#!/usr/bin/env python3
"""Run on the handheld: guarded deletion of explicitly named ReRAC lab paths.

Pass exact release/run directory paths as arguments; never include the retained
runtime image, shared dataset or user files. Emits one JSON receipt. Stream this
script over the established pinned SSH connection rather than copying it to SD.
"""
import json, os, stat, sys, time
from pathlib import Path


def validate_targets(targets):
    import re
    if not targets or len(set(targets)) != len(targets):
        raise ValueError('Pass one or more distinct, exact owned lab paths')
    for raw in targets:
        path = Path(raw)
        release = path.parent == Path('/mnt/sdcard/rerac/lab/releases') and re.fullmatch(r'sha256-[0-9a-f]{64}', path.name)
        run = path.parent == Path('/mnt/sdcard/rerac/lab/runs') and re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-[a-z0-9-]+', path.name)
        if not (release or run) or str(path) != raw:
            raise ValueError(f'Invalid exact owned lab target: {raw}')
    return targets


def writable_sd2(mount):
    if len(mount) < 4:
        return False
    options = set(mount[3].split(','))
    return (mount[0] == '/dev/mmcblk1p1' and mount[1] == '/mnt/sdcard'
            and mount[2] == 'vfat' and 'rw' in options
            and 'ro' not in options and 'noexec' not in options)


def conflicting_mount(targets, mountpoints):
    """Reject nested mounts above or inside a selected deletion target."""
    for point in mountpoints:
        if not point.startswith('/mnt/sdcard/'):
            continue
        for target in targets:
            if point == target or point.startswith(target + '/') or target.startswith(point + '/'):
                return point
    return None


def is_lab_process(pid, exe, argv, own_pid, own_ancestors, targets):
    import shlex
    lab = '/mnt/sdcard/rerac/lab/'
    if lab in exe:
        return True
    if not any(lab in arg for arg in argv):
        return False
    if pid == own_pid:
        return False
    # Only the SSH shell that carries this exact streamed Python command may
    # mention targets in its argv. Other ancestors can themselves be workers.
    command = None
    if pid in own_ancestors and Path(exe).name in ('sh', 'bash', 'busybox'):
        if len(argv) == 3 and Path(argv[0]).name in ('sh', 'bash') and argv[1] == '-c':
            command = argv[2]
        elif len(argv) == 4 and Path(exe).name == 'busybox' and argv[1:3] == ['sh', '-c']:
            command = argv[3]
    if command is not None:
        try:
            if shlex.split(command) == ['python3', '-', *targets]:
                return False
        except ValueError:
            pass
    return True


def main():
    outcome = []
    current_target = None
    try:
        targets = validate_targets(sys.argv[1:])
        import re
        rows = [line.split() for line in Path('/proc/mounts').read_text().splitlines()]
        rows = [row for row in rows if len(row) >= 4]
        # Linux escapes spaces, backslashes and other special characters in
        # proc mount paths as three-digit octal sequences.
        mountpoints = [re.sub(r'\\([0-7]{3})', lambda m: chr(int(m.group(1), 8)), row[1]) for row in rows]
        mounts = [row for row, point in zip(rows, mountpoints) if point == '/mnt/sdcard']
        if len(mounts) != 1:
            raise RuntimeError(f'Expected one SD2 mount, found {len(mounts)}')
        mount = mounts[0]
        if not writable_sd2(mount):
            raise RuntimeError(f'Wrong or non-writable SD2 mount: {mount}')
        if conflict := conflicting_mount(targets, mountpoints):
            raise RuntimeError(f'Nested mount overlaps a cleanup target: {conflict}')

        fg_paths = ['/opt/muos/config/system/foreground_process', '/run/muos/system/foreground_process']
        foreground = {}
        for raw in fg_paths:
            p = Path(raw)
            if p.exists():
                if p.is_symlink():
                    raise RuntimeError(f'Foreground marker is symlinked: {raw}')
                value = p.read_text().strip()
                foreground[raw] = value
                if value != 'muxfrontend':
                    raise RuntimeError(f'Foreground is not idle muxfrontend: {raw}={value!r}')
        if '/opt/muos/config/system/foreground_process' not in foreground:
            raise RuntimeError('Required muOS foreground marker is absent')

        act = Path('/tmp/act_go')
        if act.is_symlink() or not act.is_file() or not stat.S_ISREG(act.stat().st_mode):
            raise RuntimeError('/tmp/act_go is not a regular idle action file')
        action = act.read_text().strip()
        if action != 'launcher':
            raise RuntimeError(f'/tmp/act_go is busy or unexpected: {action!r}')
        ipc = ['/tmp/app_go', '/tmp/rom_go', '/tmp/safe_quit']
        if any(Path(p).exists() or Path(p).is_symlink() for p in ipc):
            raise RuntimeError('A native application/ROM/quit IPC request is pending')

        frontend_exe = '/opt/muos/frontend/muxfrontend'
        frontends = []
        owned_processes = []
        # The streamed Python command and its SSH shell can contain the exact
        # target paths in argv; neither is a running game or lab worker.
        own_ancestors = set()
        own_pid = os.getpid()
        pid = own_pid
        while pid > 1 and pid not in own_ancestors:
            own_ancestors.add(pid)
            try:
                pid = int((Path('/proc') / str(pid) / 'stat').read_text().split(') ', 1)[1].split()[1])
            except (OSError, IndexError, ValueError):
                break
        for proc in Path('/proc').glob('[0-9]*'):
            try:
                pid = int(proc.name)
                argv = [x.decode(errors='replace') for x in (proc / 'cmdline').read_bytes().split(b'\0') if x]
                if not argv:
                    continue
                fields = (proc / 'stat').read_text().split(') ', 1)[1].split()
                state = fields[0]
                exe = os.readlink(proc / 'exe')
                row = {'pid': pid, 'state': state, 'exe': exe, 'argv': argv}
                if exe == frontend_exe and state not in ('Z', 'X'):
                    frontends.append(row)
                if is_lab_process(pid, exe, argv, own_pid, own_ancestors, targets):
                    owned_processes.append(row)
            except (OSError, ProcessLookupError):
                continue
        if len(frontends) != 1 or frontends[0]['state'] in ('T', 't') or frontends[0]['argv'] != [frontend_exe, 'muxfrontend']:
            raise RuntimeError(f'Expected exactly one live exact muxfrontend command: {frontends}')
        parent_pid = int((Path('/proc') / str(frontends[0]['pid']) / 'stat').read_text().split(') ', 1)[1].split()[1])
        parent = Path('/proc') / str(parent_pid)
        parent_argv = [x.decode(errors='replace') for x in (parent / 'cmdline').read_bytes().split(b'\0') if x]
        if parent_argv != ['/bin/sh', '/opt/muos/script/mux/frontend.sh']:
            raise RuntimeError(f'Frontend is not owned by the expected muOS launcher loop: {parent_argv}')
        if owned_processes:
            raise RuntimeError(f'Owned lab worker/process is active: {owned_processes}')

        owned_loops = []
        for backing in Path('/sys/block').glob('loop*/loop/backing_file'):
            try:
                value = backing.read_text().strip()
                if '/mnt/sdcard/rerac/lab/' in value:
                    owned_loops.append({'path': str(backing), 'backing': value})
            except OSError:
                continue
        if owned_loops:
            raise RuntimeError(f'Owned lab loop is active: {owned_loops}')

        lab_root = Path('/mnt/sdcard/rerac/lab')
        if lab_root.resolve(strict=True) != lab_root:
            raise RuntimeError('ReRAC lab root resolves outside its SD2 location')
        for raw in targets:
            current_target = raw
            path = Path(raw)
            if path.parent.resolve(strict=True) != path.parent or path.parent.parent != lab_root:
                raise RuntimeError(f'Target parent escaped exact lab directory: {raw}')
            try:
                info = path.lstat()
            except FileNotFoundError:
                outcome.append({'path': raw, 'status': 'absent'})
                continue
            if stat.S_ISLNK(info.st_mode) or not stat.S_ISDIR(info.st_mode):
                raise RuntimeError(f'Exact cleanup target is not a real directory: {raw}')
            import shutil
            shutil.rmtree(raw)
            outcome.append({'path': raw, 'status': 'removed'})

        print(json.dumps({'schema': 1, 'passed': True, 'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'mount': mount, 'foreground': foreground, 'action': {'path': str(act), 'value': action}, 'frontend': frontends[0], 'frontend_parent_argv': parent_argv, 'owned_lab_processes': owned_processes, 'owned_lab_loops': owned_loops, 'targets': outcome}, sort_keys=True))
    except Exception as exc:
        print(json.dumps({'schema': 1, 'passed': False, 'error': type(exc).__name__ + ': ' + str(exc),
                          'targets_completed': outcome, 'failed_target': current_target}, sort_keys=True))
        sys.exit(2)


if __name__ == '__main__':
    main()
