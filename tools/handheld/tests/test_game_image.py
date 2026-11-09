import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'crates/rc-engine/handheld'))
import game_image


class CompressedGameLifecycle(unittest.TestCase):
    def test_launch_unmounts_before_releasing_game_loop_and_reports_failure(self):
        for mode in ('ok', 'launch-fails', 'mount-fails'):
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                root = Path(temp)
                lease_dir, mountpoint = root / 'game-lease', root / 'game-root'
                lease_dir.mkdir()
                mountpoint.mkdir()
                image = root / 'game.squashfs'
                image.write_bytes(b'hsqs')
                old = root / 'old-run'
                old.mkdir()
                runtime = old / 'runtime.squashfs'
                runtime.write_bytes(b'hsqs runtime')
                executable = mountpoint / 'rerac.aarch64'
                request = {'root': str(root), 'game': {}, 'reuse_recorded_inputs': True,
                           'game_image': str(image), 'game_image_sha256': 'a' * 64,
                           'game_release_id': 'b' * 64, 'executable': str(executable),
                           'executable_sha256': 'c' * 64, 'image': str(root / 'runtime.squashfs'),
                           'image_sha256': 'd' * 64, 'runtime_image_source': str(runtime)}
                events = []

                class FakeLoop:
                    device = '/dev/loop2'
                    def __init__(self, _image, _sha, output, **_kwargs):
                        self.output = output
                        self.cleanup_path = output / 'loop-cleanup-0.json'
                    def __enter__(self):
                        events.append('lease')
                        (self.output / 'loop-lease.json').write_text(json.dumps({'device_id': 1, 'inode': 2, 'flags': 5}))
                        return self
                    def __exit__(self, *_args):
                        events.append('release')
                        self.cleanup_path.write_text(json.dumps({'released': True, 'error': None,
                            'owned_when_closing': True, 'owned_image_device': 1, 'owned_image_inode': 2,
                            'observed_flags': 5}))

                class FakeLinux:
                    class Libc:
                        @staticmethod
                        def unshare(_flags): return 0
                    libc = Libc()
                    def checked(self, _status, _operation): pass
                    def mount(self, *_args, **_kwargs): pass
                    def unmount(self, path):
                        self.assert_mount(path)
                        executable.unlink()
                        events.append('unmount')
                    @staticmethod
                    def assert_mount(path):
                        if path != mountpoint: raise AssertionError('unexpected mount')

                def mount(_loop, _point, _before):
                    events.append('mount')
                    if mode == 'mount-fails':
                        raise RuntimeError('test mount failure')
                    executable.write_bytes(b'executable')
                    executable.chmod(0o755)

                def launch(_request, _path):
                    events.append('launch')
                    if mode == 'launch-fails':
                        raise RuntimeError('test launch failure')
                    (root / 'controller-result.json').write_text(json.dumps({'passed': True, 'exit_code': 0}))
                    return 0

                with patch.object(game_image.squashfs, 'game_lease_paths', return_value=True), \
                        patch.object(game_image, 'runtime_source_is_owned', return_value=True), \
                        patch.object(game_image.squashfs, 'LoopLease', FakeLoop), \
                        patch.object(game_image.namespaces, 'Linux', FakeLinux), \
                        patch.object(game_image, 'mount_game', side_effect=mount), \
                        patch.object(game_image.launch, 'supervise', side_effect=launch):
                    status = game_image.supervise(request, root / 'request.json')
                self.assertEqual(events, ['lease', 'mount', 'release'] if mode == 'mount-fails'
                                 else ['lease', 'mount', 'launch', 'unmount', 'release'])
                self.assertEqual(status, 0 if mode == 'ok' else 1)
                report = json.loads((root / 'controller-result.json').read_text())
                self.assertEqual(report['passed'], mode == 'ok')
                self.assertTrue(report['game_image_clean'])
                self.assertEqual(runtime.exists(), mode == 'mount-fails')
