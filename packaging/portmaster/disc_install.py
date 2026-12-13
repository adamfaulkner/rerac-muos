"""Install an owned disc on the same volume as the player's save directory."""

import ctypes
import json
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import tempfile


SUPPORTED_DISC = {
    'serial': 'SCUS97199', 'region': 'NTSC-U', 'version': '1.00',
    'game': 'rac1', 'supported': True,
    'elf_sha1': '72fd1de379dafd8f243dceeb3be50980f3fd3cd5',
}
MINIMUM_FREE = 5 * 1024 ** 3
STAGING_MARKER = '.rerac-disc-install'
STAGING_CONTENT = b'ReRAC disc installer v1\n'


class InstallError(RuntimeError):
    pass


class Cancelled(InstallError):
    pass


def unlinked(path):
    return not any(entry.is_symlink() for entry in (path, *path.parents))


def regular(path):
    return unlinked(path) and path.is_file()


def supported_disc(event):
    serial = ''.join(char for char in event.get('serial', '').upper() if char.isascii() and char.isalnum())
    return all((serial if key == 'serial' else event.get(key)) == value for key, value in SUPPORTED_DISC.items())


def select_iso(inbox):
    images = sorted(path for path in inbox.iterdir() if path.suffix.lower() == '.iso')
    if len(images) != 1:
        raise InstallError('Put one PS2 ISO in the rerac folder on the port card. Move any extra ISOs out of that folder.')
    if not regular(images[0]):
        raise InstallError('The ISO must be a regular file on the port card.')
    return images[0]


def installed(data):
    if not unlinked(data):
        raise InstallError('The game data path contains a symbolic link.')
    if not data.exists():
        return False
    info = data / 'extract-info.json'
    try:
        receipt = json.loads(info.read_text()) if regular(info) and info.stat().st_size < 4096 else {}
        valid = (isinstance(receipt, dict) and type(receipt.get('data_format')) is int
                 and receipt['data_format'] == 1 and receipt.get('game') == 'rac1'
                 and receipt.get('disc') == 'SCUS_971.99' and regular(data / 'toc.bin'))
    except (OSError, ValueError):
        valid = False
    if not valid:
        raise InstallError('Installed data is incomplete. Move the v1-scus-97199 folder out of rerac/player/data and launch again with your ISO.')
    return True


def extract_events(argv, screen, log):
    """Consume UTF-8 JSON lines while polling the handheld's cancel button."""
    last = None
    disc = None
    with (subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=log) as child,
          selectors.DefaultSelector() as selector):
        try:
            selector.register(child.stdout, selectors.EVENT_READ)
            pending = b''
            while True:
                if screen.cancelled():
                    raise Cancelled('Installation cancelled. Your ISO and saves are safe.')
                if not selector.select(timeout=0.1):
                    continue
                data = os.read(child.stdout.fileno(), 8192)
                if not data:
                    break
                pending += data
                lines = pending.split(b'\n')
                pending = lines.pop()
                if len(pending) > 16384:
                    raise InstallError('The extractor returned an invalid progress message.')
                for line in lines:
                    event = json.loads(line)
                    kind = event.get('type')
                    if kind == 'disc':
                        disc = event
                        if not supported_disc(disc):
                            raise InstallError('Use the North American Ratchet & Clank PS2 disc SCUS-97199 version 1.00.')
                    if kind == 'progress':
                        total = max(event['total'], 1)
                        percent = 100 * event['done'] // total
                        message = 'Identifying your disc' if event['stage'] == 'identify' else 'Installing game data'
                        progress = (message, percent)
                        if progress != last:
                            screen.show(message, percent)
                            last = progress
                    if kind == 'error':
                        log.write(line + b'\n')
                    if kind == 'done':
                        last = 'done'
            status = child.wait()
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
    if pending or status or last != 'done' or disc is None:
        if status == 31:
            raise InstallError('The port card ran out of space. Free at least 5 GiB after copying your ISO.')
        if status in (10, 11, 20, 21, 40):
            raise InstallError('Disc verification failed. Use a complete plain ISO of SCUS-97199 version 1.00.')
        raise InstallError('Disc installation failed. See rerac/player/install.log for details.')


def sync_volume(path):
    """Commit the files and the same-volume rename on FAT and exFAT."""
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW
    fd = os.open(path, flags)
    try:
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.syncfs(fd) != 0:
            raise OSError(ctypes.get_errno(), 'Could not flush game data to the SD card')
    finally:
        os.close(fd)


def remove_interrupted(data_parent):
    for staging in data_parent.glob('.extracting-*'):
        marker = staging / STAGING_MARKER
        if regular(marker) and marker.stat().st_size == len(STAGING_CONTENT) and marker.read_bytes() == STAGING_CONTENT:
            shutil.rmtree(staging)


def install(extractor, inbox, destination, screen, log):
    """Call under the install/play lock, with the destination volume mounted."""
    if installed(destination):
        return destination
    iso = select_iso(inbox)
    parent = destination.parent
    parent.mkdir(parents=True, exist_ok=True)
    if not unlinked(parent):
        raise InstallError('The game data directory contains a symbolic link.')
    remove_interrupted(parent)
    if shutil.disk_usage(parent).free < MINIMUM_FREE:
        raise InstallError('Free 5 GiB on the port card after copying the ISO and try again.')
    screen.show('Reading your PS2 disc', 0)
    extract_events([str(extractor), 'identify', '--iso', str(iso), '--json'], screen, log)
    argv = [str(extractor), 'extract', '--iso', str(iso), '--archive-only', '--threads', '1', '--json']
    with tempfile.TemporaryDirectory(prefix='.extracting-', dir=parent) as name:
        staging = Path(name)
        (staging / STAGING_MARKER).write_bytes(STAGING_CONTENT)
        archive = staging / 'archive'
        extract_events([*argv, '--out', str(archive)], screen, log)
        if not installed(archive):
            raise InstallError('The extractor did not produce a complete game installation.')
        screen.show('Finishing installation', 100)
        sync_volume(staging)
        if destination.exists() or destination.is_symlink():
            raise InstallError('The game data folder appeared during installation. Restart the port.')
        archive.rename(destination)
        sync_volume(parent)
    return destination
