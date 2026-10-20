"""A live app/menu must never enter the absent-menu recovery path."""

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import device


class MenuRecoveryGuards(unittest.TestCase):
    def test_occupied_or_incomplete_reference_never_connects_or_writes_request(self):
        for key in ('frontends', 'owned_processes', 'owned_loops', 'frameworks'):
            with tempfile.TemporaryDirectory() as temp, self.subTest(key=key):
                root = Path(temp)
                reference = root / 'work' / 'handheld' / 'status'
                reference.mkdir(parents=True)
                row = {'frontends': [], 'owned_processes': [], 'owned_loops': [], 'frameworks': [{'pid': 10}]}
                row[key] = [] if key == 'frameworks' else [{'pid': 11}]
                (reference / 'status.json').write_text(json.dumps({'device_writes': False, 'snapshots': [row]}))
                with patch.object(device, 'REPO', root), patch.object(device.subprocess, 'run') as execute, self.assertRaises(ValueError):
                    device.recover_menu(root / 'recovery', {}, reference, lambda *_: [], action='reboot')
                execute.assert_not_called()
                self.assertFalse((root / 'recovery').exists())
