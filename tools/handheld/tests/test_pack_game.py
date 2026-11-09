import importlib.util
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


PATH = Path(__file__).resolve().parents[1] / 'pack_game.py'
spec = importlib.util.spec_from_file_location('pack_game', PATH)
pack_game = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pack_game)


class PackedGameCandidate(unittest.TestCase):
    def fixture(self, root):
        source = root / 'candidate'
        source.mkdir()
        (source / 'rerac.aarch64').write_bytes(b'arm executable')
        (source / 'build-info.json').write_text(json.dumps({
            'kind': 'handheld-engine-candidate', 'target': 'aarch64-unknown-linux-gnu',
            'profile_id': 'example', 'files': {'rerac.aarch64': {'sha256': hashlib.sha256(b'arm executable').hexdigest(), 'size': 14}},
            'features': ['rc-engine/vertex-data-textures'],
        }))
        return source

    def test_frozen_candidate_packaging_and_failure_cleanup(self):
        with tempfile.TemporaryDirectory(dir=pack_game.LAB) as tmp:
            root = Path(tmp)
            source = self.fixture(root)
            output = root / 'packed'

            def fake_mksquashfs(command, **_kwargs):
                self.assertEqual(command[0], 'mksquashfs')
                Path(command[2]).write_bytes(b'hsqsexample')

            with patch.object(pack_game.subprocess, 'run', side_effect=fake_mksquashfs):
                info = pack_game.package(source, output)
            self.assertEqual(info['kind'], 'handheld-engine-squashfs-candidate')
            self.assertEqual(info['image_entrypoint'], 'rerac.aarch64')
            self.assertEqual(info['original_executable']['sha256'], hashlib.sha256(b'arm executable').hexdigest())
            self.assertEqual(info['files']['game.squashfs']['size'], 11)
            self.assertEqual(json.loads((output / 'build-info.json').read_text()), info)
            with self.assertRaises(ValueError):
                pack_game.package(source, output)

            failed = root / 'failed'
            with patch.object(pack_game.subprocess, 'run', side_effect=subprocess.CalledProcessError(1, 'mksquashfs')):
                with self.assertRaises(subprocess.CalledProcessError):
                    pack_game.package(source, failed)
            self.assertFalse(failed.exists())

    def test_rejects_unsafe_source_and_output(self):
        with tempfile.TemporaryDirectory(dir=pack_game.LAB) as tmp:
            root = Path(tmp)
            source = self.fixture(root)
            (source / 'link').symlink_to(source / 'rerac.aarch64')
            with self.assertRaises(ValueError):
                pack_game.package(source, root / 'packed')
            with self.assertRaises(ValueError):
                pack_game.package(source, Path('/tmp/outside-handheld-work'))
            (source / 'link').unlink()
            (source / 'rerac.aarch64').write_bytes(b'changed after freeze')
            with self.assertRaises(ValueError):
                pack_game.package(source, root / 'packed')
            self.assertFalse((root / 'packed').exists())
