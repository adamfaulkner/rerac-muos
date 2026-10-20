"""Final inventories must remain within owned evidence and verify received bytes."""
import base64
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import storage_inventory


class FinalInventory(unittest.TestCase):
    def test_external_reference_rejected_before_any_remote_operation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.object(storage_inventory, 'REPO', root / 'repo'):
                with self.assertRaisesRegex(ValueError, 'owned physical run'):
                    storage_inventory.reference_request(root, {})

    def test_corrupt_or_unexpected_metadata_is_never_written(self):
        entry = {'kind': 'runs', 'name': '20261020T000000Z-device-game-0123456789ab'}
        request = {'boot_id': 'test-boot', 'entries': [entry]}
        for name, data, message in [('result.json', b'corrupt', 'hash mismatch'), ('../result.json', b'good', 'Unexpected')]:
            with tempfile.TemporaryDirectory() as temp, self.subTest(name=name):
                root = Path(temp)
                result = {'device_writes': False, 'boot_id': 'test-boot', 'entries': [
                    {**entry, 'device_path': '/mnt/sdcard/rerac/lab/runs/' + entry['name'],
                     'metadata': {name: base64.b64encode(data).decode()},
                     'files': {name: {'size': 4, 'sha256': hashlib.sha256(b'good').hexdigest()}},
                     'file_count': 1, 'total_bytes': 4}]}
                with self.assertRaisesRegex(ValueError, message):
                    storage_inventory.receive(root, request, result)
                self.assertFalse(list(root.rglob('result.json')))
