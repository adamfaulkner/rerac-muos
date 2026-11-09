"""Bounded retention accepts only exact lab paths and the real writable SD2."""

import importlib.util
from pathlib import Path
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'guarded_retention.py'
SPEC = importlib.util.spec_from_file_location('guarded_retention', SCRIPT)
retention = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(retention)


class GuardedRetentionTests(unittest.TestCase):
    def test_only_exact_owned_release_and_run_paths(self):
        release = '/mnt/sdcard/rerac/lab/releases/sha256-' + 'a' * 64
        run = '/mnt/sdcard/rerac/lab/runs/20261105T025221Z-device-game-896d71a1a672'
        self.assertEqual(retention.validate_targets([release, run]), [release, run])
        for targets in ([], [run, run], ['/mnt/sdcard/rerac/gamedata'],
                        ['/mnt/sdcard/rerac/lab/runs/../releases/sha256-' + 'a' * 64],
                        [run + '/runtime.squashfs'],
                        ['/mnt/sdcard/rerac/lab/releases/sha256-ABC']):
            with self.subTest(targets=targets), self.assertRaises(ValueError):
                retention.validate_targets(targets)

    def test_sd2_rw_accepts_implicit_exec_and_rejects_wrong_mounts(self):
        mount = ['/dev/mmcblk1p1', '/mnt/sdcard', 'vfat', 'rw,noatime']
        self.assertTrue(retention.writable_sd2(mount))
        for bad in ([], ['/dev/mmcblk0p1', *mount[1:]],
                    [*mount[:3], 'ro,noatime'], [*mount[:3], 'rw,noexec'],
                    [mount[0], '/mnt/mmc', *mount[2:]]):
            with self.subTest(mount=bad):
                self.assertFalse(retention.writable_sd2(bad))

    def test_nested_mounts_cannot_overlap_a_cleanup_target(self):
        target = '/mnt/sdcard/rerac/lab/runs/20261105T025221Z-device-game-896d71a1a672'
        safe = ['/', '/mnt/sdcard', '/mnt/sdcard/rerac/gamedata']
        self.assertIsNone(retention.conflicting_mount([target], safe))
        for conflict in ('/mnt/sdcard/rerac', '/mnt/sdcard/rerac/lab/runs',
                         target, target + '/mounted-content'):
            with self.subTest(mountpoint=conflict):
                self.assertEqual(retention.conflicting_mount([target], [*safe, conflict]), conflict)

    def test_streaming_ancestors_are_ignored_only_for_path_arguments(self):
        target = '/mnt/sdcard/rerac/lab/runs/20261105T025221Z-device-game-896d71a1a672'
        args = (10, {10, 11, 12}, [target])
        self.assertFalse(retention.is_lab_process(10, '/usr/bin/python3', ['python3', '-', target], *args))
        self.assertFalse(retention.is_lab_process(11, '/bin/sh', ['sh', '-c', 'python3 - ' + target], *args))
        self.assertFalse(retention.is_lab_process(11, '/bin/busybox', ['/bin/sh', '-c', 'python3 - ' + target], *args))
        self.assertFalse(retention.is_lab_process(11, '/bin/busybox', ['busybox', 'sh', '-c', 'python3 - ' + target], *args))
        self.assertTrue(retention.is_lab_process(12, '/usr/bin/python3', ['python3', target + '/worker.py'], *args))
        self.assertTrue(retention.is_lab_process(20, '/usr/bin/python3', ['python3', target], *args))
        self.assertTrue(retention.is_lab_process(11, target + '/rerac', ['rerac'], *args))
        self.assertTrue(retention.is_lab_process(11, '/bin/sh', ['sh', '-c', 'other ' + target], *args))
