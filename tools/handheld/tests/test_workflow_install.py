"""The selection-only installer preserves existing Ports files."""

import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from common import REPO


class SelectionInstallerTests(unittest.TestCase):
    def test_only_selection_changes_and_digest_mismatch_is_rejected(self):
        spec = importlib.util.spec_from_file_location(
            'update_native_install', REPO / 'packaging/portmaster/update_native_install.py')
        installer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(installer)

        old = '/mnt/sdcard/rerac/lab/releases/sha256-' + '1' * 64 + '/rerac.aarch64'
        new = '/mnt/sdcard/rerac/lab/releases/sha256-' + '2' * 64 + '/rerac.aarch64'
        candidate = b'new executable bytes'
        digest = hashlib.sha256(candidate).hexdigest()
        config = {'request': {'executable': old, 'executable_sha256': '3' * 64,
                              'game': {'performance': {'aa': 'original'}}},
                  'controller': 'existing controller'}
        unchanged = {
            'settings.toml': b'resolution = original\n', 'rerac_port.py': b'existing launcher\n',
            'README.md': b'existing documentation\n', 'brightness.txt': b'2\n',
            'memcard/card': b'existing save',
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            translate = lambda raw: root / str(raw).lstrip('/')
            port = translate(str(installer.PORT))
            port.mkdir(parents=True)
            record = port / 'installation.json'
            record.write_text(json.dumps(config))
            for path, value in unchanged.items():
                (port / path).parent.mkdir(parents=True, exist_ok=True)
                (port / path).write_bytes(value)
            for path, value in [(new, candidate),
                                ('/proc/mounts', b'/dev/mmcblk1p1 /mnt/sdcard vfat rw 0 0\n'),
                                ('/opt/muos/config/system/foreground_process', b'muxfrontend\n')]:
                target = translate(path)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(value)
            request = {'expected_executable': old, 'executable': new, 'sha256': digest}
            with patch.object(installer, 'Path', translate), patch.object(installer, 'PORT', port):
                with self.assertRaisesRegex(ValueError, 'differs from the requested build'):
                    installer.main({**request, 'sha256': '0' * 64})
                self.assertEqual(json.loads(record.read_text()), config)
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    installer.main(request)
                self.assertTrue(json.loads(out.getvalue())['updated'])
            updated = json.loads(record.read_text())
            self.assertEqual(updated, {**config, 'request': {**config['request'],
                             'executable': new, 'executable_sha256': digest}})
            self.assertEqual({path: (port / path).read_bytes() for path in unchanged}, unchanged)
