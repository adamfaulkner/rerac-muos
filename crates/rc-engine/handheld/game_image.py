"""Launch a compressed SD2 game release without extracting it to the card.

The image lease watcher starts in the caller's original mount namespace. The
controller then mounts the image only in its private namespace; launch.py and
its worker inherit that view. Normal cleanup unmounts before releasing the
second loop lease. The usual runtime image has its own independent lease.
"""

import json
import os
from pathlib import Path
import re
import signal
import stat
import sys

import launch
import namespaces
import squashfs


def runtime_source_is_owned(source, root):
    return (source.name == 'runtime.squashfs'
            and source.parent.parent == Path('/mnt/sdcard/rerac/lab/runs')
            and bool(re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-[a-z0-9-]+', source.parent.name))
            and source.parent != root)


def validate_image_request(request):
    root = Path(request['root'])
    image = Path(request['game_image'])
    runtime_source = Path(request['runtime_image_source'])
    lease_dir = root / 'game-lease'
    mountpoint = root / 'game-root'
    if (request.get('game') is None or request.get('reuse_recorded_inputs') is not True
            or request.get('executable') != str(mountpoint / 'rerac.aarch64')
            or request.get('image') != str(root / 'runtime.squashfs')
            or not runtime_source_is_owned(runtime_source, root)
            or not squashfs.game_lease_paths(image, lease_dir, request.get('game_release_id'))
            or not lease_dir.is_dir() or not mountpoint.is_dir()
            or any(path.is_symlink() for path in [lease_dir, mountpoint, root, runtime_source, *runtime_source.parents, *root.parents])
            or any(mountpoint.iterdir())):
        raise ValueError('Compressed game request requires exact empty owned SD2 paths')
    launch.regular(image, request.get('game_image_sha256'), verify_content=False)
    runtime = launch.regular(runtime_source, request.get('image_sha256'), verify_content=False)
    runtime_info = runtime.stat()
    if not stat.S_ISREG(runtime_info.st_mode) or runtime_info.st_nlink != 1 or (root / 'runtime.squashfs').exists():
        raise ValueError('Reusable runtime image is unavailable or its destination is occupied')
    return root, image, lease_dir, mountpoint, runtime


def mount_game(lease, mountpoint, before):
    after = namespaces.identity()
    if not before.get('mnt') or not after.get('mnt') or before['mnt'] == after['mnt']:
        raise RuntimeError('Compressed game mount requires a new private mount namespace')
    receipt = json.loads((lease.output / 'loop-lease.json').read_text())
    if lease.device != receipt.get('device'):
        raise ValueError('Compressed game loop identity differs from its lease')
    fd = os.open(lease.device, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        values = squashfs.status(fd)
        if ((values[0], values[1]) != (receipt['device_id'], receipt['inode'])
                or values[8] & (squashfs.READ_ONLY | squashfs.AUTOCLEAR) != squashfs.READ_ONLY | squashfs.AUTOCLEAR):
            raise ValueError('Compressed game loop lost its owned read-only attachment')
        namespaces.Linux().mount(lease.device, mountpoint, 'squashfs',
                                 namespaces.RDONLY | namespaces.NOSUID | namespaces.NODEV)
    finally:
        os.close(fd)
    try:
        if not os.statvfs(mountpoint).f_flag & os.ST_RDONLY:
            raise RuntimeError('Compressed game image is not mounted read-only')
    except BaseException:
        namespaces.Linux().unmount(mountpoint)
        raise


def supervise(request, request_path):
    root, image, lease_dir, mountpoint, runtime = validate_image_request(request)
    loop = None
    status, error, mounted = 1, None, False
    previous = {}

    def interrupted(_signum, _frame):
        raise KeyboardInterrupt

    for signum in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        previous[signum] = signal.signal(signum, interrupted)
    try:
        # Enter the lease before unshare: its watcher must not keep the private
        # mount namespace alive if this controller is killed.
        with squashfs.LoopLease(image, request['game_image_sha256'], lease_dir,
                                verify_content=False, game_release_id=request['game_release_id']) as loop:
            before = namespaces.identity()
            linux = namespaces.Linux()
            linux.checked(linux.libc.unshare(namespaces.NEWNS), 'unshare compressed-game mount')
            linux.mount(None, '/', flags=namespaces.PRIVATE | namespaces.REC)
            try:
                # A signal between a successful mount and setting the flag
                # would otherwise skip unmount and strand the loop watcher.
                old_mask = signal.pthread_sigmask(signal.SIG_BLOCK, (signal.SIGTERM, signal.SIGINT, signal.SIGHUP))
                try:
                    mount_game(loop, mountpoint, before)
                    mounted = True
                finally:
                    signal.pthread_sigmask(signal.SIG_SETMASK, old_mask)
                binary = launch.regular(request['executable'], request['executable_sha256'], verify_content=False)
                if not os.access(binary, os.X_OK):
                    raise ValueError('Compressed game entrypoint is not executable')
                destination = root / 'runtime.squashfs'
                original = runtime.stat()
                launch.record(root / 'runtime-image-move.json', {'source': str(runtime),
                    'destination': str(destination), 'source_device': original.st_dev,
                    'source_inode': original.st_ino, 'size': original.st_size,
                    'purpose': 'Planned zero-copy runtime custody transfer'})
                old_mask = signal.pthread_sigmask(signal.SIG_BLOCK, (signal.SIGTERM, signal.SIGINT, signal.SIGHUP))
                try:
                    os.rename(runtime, destination)
                    moved = destination.stat()
                    launch.record(root / 'runtime-image-reuse.json', {'source': str(runtime),
                        'destination': str(destination), 'copied_bytes': 0,
                        'device': moved.st_dev, 'inode': moved.st_ino, 'size': moved.st_size})
                finally:
                    signal.pthread_sigmask(signal.SIG_SETMASK, old_mask)
                status = launch.supervise(request, request_path)
            finally:
                if mounted:
                    old_mask = signal.pthread_sigmask(signal.SIG_BLOCK, (signal.SIGTERM, signal.SIGINT, signal.SIGHUP))
                    try:
                        linux.unmount(mountpoint)
                        mounted = False
                    finally:
                        signal.pthread_sigmask(signal.SIG_SETMASK, old_mask)
    except KeyboardInterrupt:
        status, error = 130, 'Compressed game controller interrupted'
    except BaseException as failure:
        status, error = 1, type(failure).__name__ + ': ' + str(failure)
    finally:
        for signum, handler in previous.items():
            signal.signal(signum, handler)
    cleanup_path = loop.cleanup_path if loop is not None else None
    cleanup = json.loads(cleanup_path.read_text()) if cleanup_path is not None and cleanup_path.is_file() else {}
    lease_path = lease_dir / 'loop-lease.json'
    lease = json.loads(lease_path.read_text()) if lease_path.is_file() else {}
    clean = (not mounted and cleanup.get('released') is True and cleanup.get('error') is None
             and cleanup.get('owned_when_closing') is True
             and (cleanup.get('owned_image_device'), cleanup.get('owned_image_inode')) == (lease.get('device_id'), lease.get('inode'))
             and cleanup.get('observed_flags') == lease.get('flags')
             and bool(lease.get('device_id')) and bool(lease.get('inode')))
    if not clean and error is None:
        status, error = 1, 'Compressed game loop or mount cleanup was incomplete'
    report_path = root / 'controller-result.json'
    report = json.loads(report_path.read_text()) if report_path.is_file() else {'schema': 1}
    report.update(passed=bool(report.get('passed') and clean and error is None), exit_code=status,
                  game_image_clean=clean, game_image_error=error)
    if error is not None:
        report['error'] = error
    temporary = root / 'controller-result.game-image.tmp'
    with temporary.open('x') as output:
        json.dump(report, output, sort_keys=True)
        output.write('\n')
    os.replace(temporary, report_path)
    with (root / 'game-image-result.json').open('x') as output:
        json.dump({'passed': clean and error is None, 'error': error, 'lease': lease, 'loop_cleanup': cleanup}, output)
    return status


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise ValueError('Usage: game_image.py OWNED_REQUEST.json')
    path = Path(sys.argv[1]).resolve(strict=True)
    sys.exit(supervise(json.loads(path.read_text()), path))
