"""Derive a small boot filesystem from the verified Debian installer input.

Keep the exact original BusyBox, its GNU loader/libc and initial console nodes.
The full installer stays intact as a pinned input, rather than occupying RAM
throughout a game run whose init process deliberately remains outside chroot.
"""

import gzip
import hashlib
import stat

from common import sha256, write_json


FILES = {'bin/busybox', 'lib/aarch64-linux-gnu/libc.so.6', 'lib/aarch64-linux-gnu/ld-linux-aarch64.so.1'}
DIRECTORIES = {'.', 'bin', 'lib', 'lib/aarch64-linux-gnu', 'dev'}
LINK = 'lib/ld-linux-aarch64.so.1'
NODES = {'dev/console': (5, 1), 'dev/null': (1, 3)}
REQUIRED = FILES | DIRECTORIES | {LINK} | NODES.keys()


def select_newc(data):
    selected, records, seen = bytearray(), [], set()
    position, omitted_bytes, omitted_entries = 0, 0, 0
    while True:
        start = position
        header = data[position:position + 110]
        if len(header) != 110 or header[:6] != b'070701':
            raise ValueError('Expected a complete newc boot archive')
        fields = [int(header[index:index + 8], 16) for index in range(6, 110, 8)]
        size, name_size = fields[6], fields[11]
        if not 1 <= name_size <= 4096:
            raise ValueError('Invalid boot archive name length')
        name_end = position + 110 + name_size
        name = data[position + 110:name_end]
        position = (name_end + 3) & ~3
        payload = data[position:position + size]
        position = (position + size + 3) & ~3
        if len(name) != name_size or not name.endswith(b'\0') or b'\0' in name[:-1] or len(payload) != size or position > len(data):
            raise ValueError('Truncated or malformed boot archive entry')
        path = name[:-1].decode('utf-8')
        if path == 'TRAILER!!!':
            if size or REQUIRED != seen:
                raise ValueError('Missing required boot members: ' + str(sorted(REQUIRED - seen)))
            selected.extend(data[start:position])
            return bytes(selected), {'files': records, 'payload_bytes': sum(row['size'] for row in records), 'omitted_payload_bytes': omitted_bytes, 'omitted_entries': omitted_entries}
        path = path.removeprefix('./')
        if path not in REQUIRED:
            omitted_bytes += size
            omitted_entries += 1
            continue
        if path in seen:
            raise ValueError('Duplicate required boot member: ' + path)
        seen.add(path)
        kind = stat.S_IFMT(fields[1])
        valid = (path in FILES and kind == stat.S_IFREG and 0 < size <= 4 * 1024**2
                 or path in DIRECTORIES and kind == stat.S_IFDIR and size == 0
                 or path == LINK and kind == stat.S_IFLNK and payload == b'aarch64-linux-gnu/ld-linux-aarch64.so.1'
                 or path in NODES and kind == stat.S_IFCHR and size == 0 and tuple(fields[9:11]) == NODES[path])
        if not valid:
            raise ValueError('Unexpected boot member type/content: ' + path)
        selected.extend(data[start:position])
        records.append({'path': path, 'mode': fields[1], 'size': size, 'record_sha256': hashlib.sha256(data[start:position]).hexdigest()})


def derive(run, original):
    data, receipt = select_newc(gzip.decompress(original.read_bytes()))
    result = run / 'minimal-initrd.cpio.gz'
    with result.open('xb') as output:
        output.write(gzip.compress(data, mtime=0))
    write_json(run / 'minimal-initrd.json', {**receipt, 'source_sha256': sha256(original), 'sha256': sha256(result), 'scope': 'Exact selected records from verified Debian boot archive; no product/fixture/quality changes, extra RAM or swap'})
    return result
