"""Negative ownership guards; actual loop syscalls run only in the ARM VM."""

import copy
import fcntl
import hashlib
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'crates/rc-engine/handheld'))
import squashfs
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from vm import check_loop_report


class LoopOwnership(unittest.TestCase):
    def test_compressed_game_image_and_lease_are_exact_sd2_owned_paths(self):
        release = 'a' * 64
        image = Path('/mnt/sdcard/rerac/lab/releases') / ('sha256-' + release) / 'game.squashfs'
        output = Path('/mnt/sdcard/rerac/lab/runs/20261105T062000Z-device-game-abc/game-lease')
        self.assertTrue(squashfs.game_lease_paths(image, output, release))
        for wrong_image, wrong_output, wrong_release in [
            (image, output.parent.parent / '../game-lease', release),
            (image, output, 'b' * 64),
            (image.parent / 'other.squashfs', output, release),
            (Path('/mnt/mmc/rerac/game.squashfs'), output, release),
            (image, output.parent / 'runtime', release),
        ]:
            with self.subTest(image=wrong_image, output=wrong_output):
                self.assertFalse(squashfs.game_lease_paths(wrong_image, wrong_output, wrong_release))

    def test_compressed_game_rejects_locked_or_already_attached_image(self):
        for mode in ('locked', 'attached'):
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                root = Path(temp)
                image = root / 'game.squashfs'
                image.write_bytes(b'hsqs' + bytes(20))
                lease_dir = root / 'game-lease'
                lease_dir.mkdir()
                image_stat = image.stat()
                existing = {'loop2': [image_stat.st_dev, image_stat.st_ino]} if mode == 'attached' else {}
                with image.open('rb') as held:
                    if mode == 'locked':
                        fcntl.flock(held.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    original_open = os.open
                    with patch.object(squashfs, 'game_lease_paths', return_value=True), \
                            patch.object(squashfs, 'attachments', return_value=existing), \
                            patch.object(squashfs.os, 'open', wraps=original_open) as opened, self.assertRaises(ValueError):
                        squashfs.LoopLease(image, 'a' * 64, lease_dir, verify_content=False,
                                           game_release_id='b' * 64).__enter__()
                    self.assertFalse(any(str(call.args[0]).startswith('/dev/loop') for call in opened.call_args_list))

    def test_recorded_image_reuse_skips_hash_but_keeps_magic_and_inode_guards(self):
        for mode in ['valid', 'magic', 'hardlink', 'symlink']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                root = Path(temp)
                image = root / 'image.squashfs'
                image.write_bytes((b'bad!' if mode == 'magic' else b'hsqs') + bytes(4092))
                if mode == 'hardlink':
                    (root / 'other').hardlink_to(image)
                elif mode == 'symlink':
                    image.rename(root / 'original')
                    image.symlink_to(root / 'original')
                original_open = os.open
                def open_owned(path, *args, **kwargs):
                    if str(path) == '/dev/loop-control':
                        raise RuntimeError('reached loop allocation')
                    return original_open(path, *args, **kwargs)
                expected_error = RuntimeError if mode == 'valid' else ValueError
                with patch.object(squashfs.hashlib, 'sha256', side_effect=AssertionError('unexpected hash')), \
                        patch.object(squashfs.os, 'open', side_effect=open_owned), self.assertRaises(expected_error):
                    squashfs.LoopLease(image, '0' * 64, root, verify_content=False).__enter__()

    def test_bad_hash_magic_and_shared_inode_fail_before_loop_access(self):
        for mode in ['hash', 'magic', 'hardlink', 'symlink']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                root = Path(temp)
                data = (b'bad!' if mode == 'magic' else b'hsqs') + bytes(4092)
                image = root / 'image.squashfs'
                image.write_bytes(data)
                if mode == 'hardlink':
                    (root / 'other').hardlink_to(image)
                elif mode == 'symlink':
                    image.rename(root / 'original')
                    image.symlink_to(root / 'original')
                expected = '0' * 64 if mode == 'hash' else hashlib.sha256(data).hexdigest()
                original_open = os.open
                with patch.object(squashfs.os, 'open', wraps=original_open) as opened, self.assertRaises(ValueError):
                    with squashfs.LoopLease(image, expected, root):
                        self.fail('Bad input reached loop allocation')
                self.assertFalse(any(str(call.args[0]).startswith('/dev/loop') for call in opened.call_args_list))

    def test_pid1_cannot_allocate_a_watcher_in_the_disposable_namespace(self):
        with patch.object(squashfs.os, 'getpid', return_value=1), patch.object(squashfs.os, 'open') as opened, self.assertRaises(RuntimeError):
            squashfs.LoopLease('/unused', '0' * 64, '/').__enter__()
        opened.assert_not_called()

    def test_same_filename_cannot_substitute_for_device_and_inode_identity(self):
        image = SimpleNamespace(st_dev=12, st_ino=34)
        self.assertTrue(squashfs.owns([12, 34], image))
        self.assertFalse(squashfs.owns([12, 35], image))
        self.assertFalse(squashfs.owns([13, 34], image))

    def test_runtime_mount_cannot_run_in_caller_namespace(self):
        with patch.object(squashfs.os, 'getpid', return_value=1), patch.object(squashfs, 'identity', return_value={'mnt': 'same', 'pid': 'same'}), patch.object(squashfs, 'Linux') as linux, self.assertRaises(RuntimeError):
            squashfs.mount_runtime('/dev/loop0', '/unused', {'before': {'mnt': 'same', 'pid': 'same'}}, {})
        linux.assert_not_called()


class LoopEvidence(unittest.TestCase):
    def valid(self):
        report = {'passed': True, 'errors': [], 'before': {}, 'after': {}, 'fault_cases': [{'mode': mode, 'passed': True, 'exit_code': 7 if mode == 'exception' else -9, 'cleanup': {'released': True, 'error': None, 'owned_when_closing': True, 'observed_flags': 1 if mode == 'before-arm' else 5}} for mode in ['before-arm', 'after-arm', 'exception', 'mounted-kill']], 'retained': {'sentinel_mounted': True, 'sentinel_binary_before': 'a' * 64, 'sentinel_binary_after': 'a' * 64, 'sentinel_device': '/dev/loop0', 'owned_device': '/dev/loop1'}}
        return report, {'read_only': True, 'write_errno': 30, 'filesystem_flags': 1}

    def test_missing_coverage_leaked_device_and_writable_mount_are_rejected(self):
        report, mount = self.valid()
        self.assertEqual(check_loop_report(report, mount), [])
        for mode in ['empty', 'omitted', 'duplicate', 'wrong-status', 'leaked', 'changed-caller', 'changed-sentinel', 'same-device', 'write-accepted', 'wrong-errno', 'rw-flags', 'wrong-phase', 'not-owned']:
            report, mount = self.valid()
            if mode == 'empty':
                report = {}
            elif mode == 'omitted':
                report['fault_cases'].pop()
            elif mode == 'duplicate':
                report['fault_cases'][3] = copy.deepcopy(report['fault_cases'][0])
            elif mode == 'wrong-status':
                report['fault_cases'][0]['exit_code'] = 1
            elif mode == 'leaked':
                report['fault_cases'][0]['cleanup']['released'] = False
            elif mode == 'changed-caller':
                report['after'] = {'loop8': [123]}
            elif mode == 'changed-sentinel':
                report['retained']['sentinel_binary_after'] = 'changed'
            elif mode == 'same-device':
                report['retained']['owned_device'] = '/dev/loop0'
            elif mode == 'write-accepted':
                mount['read_only'] = False
            elif mode == 'wrong-errno':
                mount['write_errno'] = 13
            elif mode == 'wrong-phase':
                report['fault_cases'][0]['cleanup']['observed_flags'] = 5
            elif mode == 'not-owned':
                report['fault_cases'][0]['cleanup']['owned_when_closing'] = False
            else:
                mount['filesystem_flags'] = 0
            with self.subTest(mode=mode):
                self.assertTrue(check_loop_report(report, mount))
