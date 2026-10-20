"""FAT fixture evidence transfer must preserve files and reject path escapes."""

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import os

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import vm_storage


class VMStorage(unittest.TestCase):
    def test_evidence_is_copied_and_matching_existing_bytes_are_untouched(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, output = root / 'source', root / 'output'
            (source / 'nested').mkdir(parents=True)
            (source / 'nested/log').write_bytes(b'exact evidence')
            (source / 'empty').mkdir()
            vm_storage.copy_files(source, output)
            original = (output / 'nested/log').stat()
            vm_storage.copy_files(source, output)
            self.assertEqual((output / 'nested/log').read_bytes(), b'exact evidence')
            self.assertEqual((output / 'nested/log').stat().st_mtime_ns, original.st_mtime_ns)
            self.assertTrue((output / 'empty').is_dir())
            (source / 'nested/log').write_bytes(b'changed data')
            with self.assertRaisesRegex(ValueError, 'evidence differs'):
                vm_storage.copy_files(source, output)
            self.assertEqual((output / 'nested/log').read_bytes(), b'exact evidence')

    def test_links_and_special_files_never_escape_the_owned_export(self):
        for mode in ['source-link', 'source-root-link', 'target-link', 'target-root-link', 'fifo']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                root = Path(temp)
                source, output = root / 'source', root / 'output'
                source.mkdir()
                output.mkdir()
                outside = root / 'outside'
                outside.mkdir()
                (outside / 'keep').write_bytes(b'preserve')
                if mode == 'source-link':
                    (source / 'payload').symlink_to(outside / 'keep')
                elif mode == 'source-root-link':
                    source.rmdir()
                    source.symlink_to(outside)
                elif mode == 'target-link':
                    (source / 'payload').write_bytes(b'new payload')
                    (output / 'payload').symlink_to(outside / 'keep')
                elif mode == 'target-root-link':
                    output.rmdir()
                    output.symlink_to(outside)
                else:
                    os.mkfifo(source / 'fifo')
                with self.assertRaises(ValueError):
                    vm_storage.copy_files(source, output)
                self.assertEqual((outside / 'keep').read_bytes(), b'preserve')

    def test_sd2_fixture_cannot_prepare_on_the_host_or_physical_device(self):
        with patch.object(vm_storage.os, 'uname', return_value=type('Identity', (), {'machine': 'aarch64', 'release': '4.9.170'})()), patch.object(Path, 'mkdir') as mkdir, self.assertRaises(RuntimeError):
            vm_storage.prepare(Path('/mnt/sdcard/rerac/lab/runs/invalid'))
        mkdir.assert_not_called()
