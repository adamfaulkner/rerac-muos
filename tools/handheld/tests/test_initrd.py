"""The derived boot image retains exact inputs and rejects damaged metadata."""

import stat
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import initrd


def entry(name, mode=0, payload=b'', device=(0, 0)):
    name = name.encode() + b'\0'
    fields = [1, mode, 0, 0, 1, 0, len(payload), 0, 0, *device, len(name), 0]
    data = b'070701' + ''.join(f'{field:08x}' for field in fields).encode() + name
    data += bytes(-len(data) % 4)
    data += payload
    return data + bytes(-len(data) % 4)


def boot_entries():
    entries = [(path, entry(path, stat.S_IFDIR | 0o755)) for path in ['.', 'bin', 'lib', 'lib/aarch64-linux-gnu', 'dev']]
    for path in ['bin/busybox', 'lib/aarch64-linux-gnu/libc.so.6', 'lib/aarch64-linux-gnu/ld-linux-aarch64.so.1']:
        entries.append((path, entry(path, stat.S_IFREG | 0o755, b'synthetic pinned ELF bytes')))
    entries.append(('lib/ld-linux-aarch64.so.1', entry('lib/ld-linux-aarch64.so.1', stat.S_IFLNK | 0o777, b'aarch64-linux-gnu/ld-linux-aarch64.so.1')))
    entries.append(('dev/console', entry('dev/console', stat.S_IFCHR | 0o644, device=(5, 1))))
    entries.append(('dev/null', entry('dev/null', stat.S_IFCHR | 0o644, device=(1, 3))))
    return entries


class MinimalBoot(unittest.TestCase):
    def test_exact_records_survive_without_unused_installer_payload(self):
        records = boot_entries()
        trailer = entry('TRAILER!!!')
        unused = entry('usr/lib/unused-installer-input', stat.S_IFREG | 0o644, bytes(65536))
        selected, receipt = initrd.select_newc(b''.join(record for _, record in records) + unused + trailer)
        self.assertEqual(selected, b''.join(record for _, record in records) + trailer)
        self.assertEqual(receipt['omitted_payload_bytes'], 65536)
        self.assertEqual(receipt['omitted_entries'], 1)
        self.assertEqual(len(receipt['files']), 11)

    def test_missing_duplicate_or_redirected_boot_records_fail(self):
        records = boot_entries()
        for failure in ['missing', 'duplicate', 'loader-escape', 'wrong-console', 'truncated', 'wrong-magic']:
            with self.subTest(failure=failure), self.assertRaises(ValueError):
                changed = list(records)
                if failure == 'missing':
                    changed.pop()
                elif failure == 'duplicate':
                    changed.append(changed[5])
                elif failure == 'loader-escape':
                    changed[8] = ('lib/ld-linux-aarch64.so.1', entry('lib/ld-linux-aarch64.so.1', stat.S_IFLNK | 0o777, b'../../outside-loader'))
                elif failure == 'wrong-console':
                    changed[9] = ('dev/console', entry('dev/console', stat.S_IFCHR | 0o644, device=(5, 2)))
                data = b''.join(record for _, record in changed) + entry('TRAILER!!!')
                if failure == 'truncated':
                    data = data[:-4]
                elif failure == 'wrong-magic':
                    data = b'000000' + data[6:]
                initrd.select_newc(data)
