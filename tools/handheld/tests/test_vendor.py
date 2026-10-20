"""The focused dependency patch must reconstruct the exact published sources."""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[3]


class VendorProvenance(unittest.TestCase):
    def test_bevy_patch_reverses_to_pinned_source_and_licenses(self):
        upstream = json.loads((REPO / 'vendor/bevy-render.upstream.json').read_text())
        self.assertEqual(upstream['version'], '0.19.1')
        self.assertEqual(upstream['archive_sha256'], 'fc86a32b2eef9859e1e7d323c6d1a9150fe77aa17c30fd05abebc12f645929dc')
        self.assertIn('LICENSE-MIT', upstream['files'])
        self.assertIn('LICENSE-APACHE', upstream['files'])
        source = REPO / 'vendor/bevy-render'
        self.assertFalse(source.is_symlink())
        self.assertFalse(any(path.is_symlink() for path in source.rglob('*')))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / 'vendor/bevy-render'
            shutil.copytree(source, target)
            subprocess.run(['git', 'init', '-q', str(root)], check=True, capture_output=True, timeout=10)
            patch = REPO / 'vendor/bevy-render.patch'
            subprocess.run(['git', 'apply', '--reverse', '--check', str(patch)], cwd=root, check=True, capture_output=True, timeout=10)
            subprocess.run(['git', 'apply', '--reverse', str(patch)], cwd=root, check=True, capture_output=True, timeout=10)
            actual = {str(path.relative_to(target)): hashlib.sha256(path.read_bytes()).hexdigest() for path in target.rglob('*') if path.is_file()}
            self.assertEqual(actual, upstream['files'])
