"""Read-only foreground inspection and unsupported-kernel diagnostics."""

import importlib.util
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('handheld_platform_probe', Path(__file__).resolve().parents[1] / 'probes/platform.py')
platform = importlib.util.module_from_spec(spec)
spec.loader.exec_module(platform)
foreground_state = platform.foreground_state


class ForegroundInspection(unittest.TestCase):
    def test_existing_missing_large_and_symlink_state_are_read_only(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / 'state'
            self.assertEqual(foreground_state(path), {'exists': False})
            path.write_text('muxplore')
            result = foreground_state(path)
            self.assertEqual(result['value'], 'muxplore')
            self.assertEqual(result['inode'], path.stat().st_ino)
            link = root / 'link'
            link.symlink_to(path)
            self.assertIn('error', foreground_state(link))
            self.assertEqual(path.read_text(), 'muxplore')
            self.assertIn('error', foreground_state(root))
            path.write_bytes(bytes(4097))
            self.assertIn('error', foreground_state(path))


class PlatformDiagnostics(unittest.TestCase):
    def test_missing_pid_namespace_is_reported_without_losing_inspection(self):
        def namespace(path):
            if path.endswith('/pid'):
                raise FileNotFoundError('Stock kernel has no PID namespace')
            return 'synthetic:' + path.rsplit('/', 1)[1]
        child = SimpleNamespace(returncode=1, communicate=lambda **kwargs: ('', 'namespace unavailable'))
        with patch.object(platform.subprocess, 'Popen', return_value=child), patch.object(platform.os, 'readlink', side_effect=namespace), patch.object(platform.Path, 'glob', return_value=[]), patch.object(platform.Path, 'read_text', return_value='synthetic mount evidence'), patch.object(platform, 'foreground_state', return_value={'exists': False}):
            report = platform.inspect_platform('synthetic child source')
        self.assertFalse(report['namespace_probe']['passed'])
        self.assertIsNone(report['namespaces']['pid'])
        self.assertIn('Stock kernel', report['namespace_errors']['pid'])
        self.assertEqual(report['mounts'], 'synthetic mount evidence')
        self.assertFalse(report['device_writes'])
