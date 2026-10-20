"""A native control must not silently use host or target graphics libraries."""

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import main as entry
import native_software as native
from common import sha256


class NativeSoftwareGuards(unittest.TestCase):
    def test_software_prefix_cannot_be_requested_outside_native_game_control(self):
        for args in [['storage-render', '--software-runtime', '/synthetic'], ['device-surface', '--software', '--software-runtime', '/synthetic'], ['surface-native', '--software', '--software-runtime', '/synthetic']]:
            with self.subTest(args=args), patch.object(entry, 'new_run') as create, contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                entry.main(args)
            create.assert_not_called()

    def test_library_resolution_rejects_escape_and_ambiguous_provider(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            outside = root / 'outside'
            outside.write_bytes(b'outside')
            extracted = root / 'extracted'
            extracted.mkdir()
            (extracted / 'libbad.so').symlink_to(outside)
            with self.assertRaises(ValueError): native.library(extracted, 'libbad.so')
            for subdir in ['a', 'b']:
                (extracted / subdir).mkdir()
                (extracted / subdir / 'libmany.so').write_bytes(subdir.encode())
            with self.assertRaises(ValueError): native.library(extracted, 'libmany.so')
            with self.assertRaises(ValueError): native.library(extracted, '../outside')

    def test_mutated_or_extra_runtime_files_and_core_override_are_rejected(self):
        for mode in ['good', 'changed', 'nested-manifest', 'symlink', 'core', 'foreign-arch', 'profile']:
            with tempfile.TemporaryDirectory() as tmp, self.subTest(mode=mode):
                root = Path(tmp)
                stage = root / 'work' / 'handheld' / 'synthetic' / 'native-software'
                (stage / 'lib').mkdir(parents=True)
                profile = {'id': 'synthetic'}
                (stage / 'profile.json').write_text(json.dumps(profile))
                names = native.ROOT_LIBRARIES | ({'libc.so.6'} if mode == 'core' else set())
                for name in names: (stage / 'lib' / name).write_bytes(name.encode())
                (stage / 'egl-mesa.json').write_text(json.dumps({'file_format_version': '1.0.0', 'ICD': {'library_path': str(stage / 'lib/libEGL_mesa.so.0')}}))
                info = {'kind': native.KIND, 'architecture': 'arm64' if mode == 'foreign-arch' else 'amd64', 'libraries': {name: {'sha256': sha256(stage / 'lib' / name)} for name in names}, 'files': {str(p.relative_to(stage)): sha256(p) for p in stage.rglob('*') if p.is_file()}}
                (stage / 'runtime.json').write_text(json.dumps(info))
                if mode == 'changed': (stage / 'lib/libgbm.so.1').write_bytes(b'drift')
                if mode == 'nested-manifest': (stage / 'lib/runtime.json').write_text('{}')
                if mode == 'symlink': (stage / 'unexpected').symlink_to(stage / 'profile.json')
                if mode == 'profile': profile = {'id': 'other'}
                with patch.object(native, 'REPO', root):
                    if mode == 'good': self.assertEqual(native.validate_runtime(stage, profile)[0], stage)
                    else:
                        with self.assertRaises(ValueError): native.validate_runtime(stage, profile)

    def test_actual_driver_versions_must_match_packages(self):
        info = {'packages': {'libegl-mesa0': {'Version': '22.3.6-1+deb12u2'}, 'libllvm15': {'Version': '1:15.0.6-4+b1'}}}
        good = 'GL adapter: llvmpipe (LLVM 15.0.6, 256 bits); vendor 65541\nGL renderer: OpenGL ES 3.2 Mesa 22.3.6; 0 storage buffers per shader stage'
        self.assertEqual(native.check_driver(info, good), [])
        for bad in [good.replace('22.3.6', '25.3.6'), good.replace('15.0.6', '21.1.8'), good.replace('llvmpipe', 'Radeon')]:
            with self.subTest(bad=bad): self.assertTrue(native.check_driver(info, bad))
