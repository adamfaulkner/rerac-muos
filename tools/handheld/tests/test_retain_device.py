"""The cleanup launcher must use the enrolled key and exact SD2 targets."""

from pathlib import Path
import json
import sys
import tempfile
import unittest
import signal
import subprocess
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import retain_device


class RetainDevice(unittest.TestCase):
    def test_selected_receipt_supplies_exact_completed_release(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run = root / 'work/handheld/deploy-run'
            run.mkdir(parents=True)
            receipt = run / 'deployment.json'
            receipt.write_text(json.dumps({'release_id': 'a' * 64}))
            (run / 'result.json').write_text(json.dumps({'passed': True}))
            with patch.object(retain_device, 'REPO', root):
                self.assertEqual(retain_device.target_from_receipt(receipt, 'a' * 64),
                                 '/mnt/sdcard/rerac/lab/releases/sha256-' + 'a' * 64)
                self.assertEqual(retain_device.selected_release_target(str(receipt) + '=' + 'a' * 64),
                                 '/mnt/sdcard/rerac/lab/releases/sha256-' + 'a' * 64)
                with self.assertRaisesRegex(ValueError, 'selected release ID'):
                    retain_device.target_from_receipt(receipt, 'b' * 64)
                with self.assertRaisesRegex(ValueError, 'PATH=FULL_RELEASE_ID'):
                    retain_device.selected_release_target(str(receipt))
                receipt.write_text(json.dumps({'release_id': 'a' * 63}))
                with self.assertRaises(ValueError):
                    retain_device.target_from_receipt(receipt, 'a' * 64)
                receipt.write_text(json.dumps({'release_id': 'a' * 64}))
                (run / 'result.json').write_text(json.dumps({'passed': False}))
                with self.assertRaises(ValueError):
                    retain_device.target_from_receipt(receipt, 'a' * 64)
                link = root / 'work/handheld/link'
                link.symlink_to(run, target_is_directory=True)
                with self.assertRaises(ValueError):
                    retain_device.target_from_receipt(link / 'deployment.json', 'a' * 64)

    def test_timeout_terminates_owned_process_group(self):
        child = Mock(pid=1234, returncode=None)
        child.wait.side_effect = [subprocess.TimeoutExpired('ssh', 180), 0]
        with patch.object(retain_device.os, 'killpg') as kill:
            with self.assertRaises(subprocess.TimeoutExpired):
                retain_device.wait_for_guard(child)
        kill.assert_called_once_with(1234, signal.SIGTERM)
        self.assertEqual(child.wait.call_count, 2)

    def test_pinned_key_and_exact_target(self):
        target = '/mnt/sdcard/rerac/lab/runs/20261106T092018Z-device-game-6db58a0ebc02'
        with tempfile.TemporaryDirectory() as temp:
            key = Path(temp) / 'known_hosts'
            with self.assertRaisesRegex(ValueError, 'enrolled'):
                retain_device.command_for('192.0.2.1', key, [target])
            key.write_text('pinned host key\n')
            command = retain_device.command_for('192.0.2.1', key, [target])
            self.assertIn('StrictHostKeyChecking=yes', command)
            self.assertIn('UserKnownHostsFile=' + str(key), command)
            self.assertEqual(command[-1], 'python3 - ' + target)
            with self.assertRaises(ValueError):
                retain_device.command_for('192.0.2.1', key, ['/mnt/sdcard/rerac/data'])


if __name__ == '__main__':
    unittest.main()
