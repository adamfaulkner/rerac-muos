"""SD2 presentation preflight, disconnected transport and bounded evidence guards."""

import base64
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import build
import deploy
import device
import egl
import surface
import presentation
import presentation_run
import deploy_run
import fixture_run
import device_run
import signal


class PresentationTransfer(unittest.TestCase):
    def test_nebula_simplifier_rejects_old_game_before_transport(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidate, runtime = root / 'game', root / 'runtime'
            candidate.mkdir()
            runtime.mkdir()
            info = {'kind': 'handheld-engine-candidate', 'capabilities': [presentation.PERFORMANCE_CAPABILITY]}
            runtime_info = {'capabilities': [presentation.REUSE_RELEASE_PROVENANCE_CAPABILITY, presentation.PROP_SIMPLIFY_CAPABILITY]}
            with patch.object(build, 'validate_candidate', return_value=info), \
                 patch.object(presentation, 'validate', return_value=(runtime, runtime_info)), \
                 patch.object(presentation, 'ssh_argv', create=True) as ssh:
                errors = presentation.device_workload(root, {}, candidate, runtime, ssh, workload='game',
                    dataset={}, level=6, performance={'prop_simplify': True})
            self.assertEqual(errors, ['Nebula prop simplification requires a supporting game candidate; no device writes attempted'])
            ssh.assert_not_called()

    def test_dense_palette_rejects_old_game_before_transport(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidate = root / 'game'
            runtime = root / 'runtime'
            candidate.mkdir()
            runtime.mkdir()
            info = {'kind': 'handheld-engine-candidate', 'capabilities': [presentation.PERFORMANCE_CAPABILITY]}
            runtime_info = {'capabilities': [presentation.REUSE_RELEASE_PROVENANCE_CAPABILITY,
                                            presentation.PERFORMANCE_CAPABILITY, presentation.PERFORMANCE_DIAGNOSTICS_CAPABILITY]}
            with patch.object(build, 'validate_candidate', return_value=info), \
                 patch.object(presentation, 'validate', return_value=(runtime, runtime_info)), \
                 patch.object(presentation, 'ssh_argv', create=True) as ssh:
                errors = presentation.device_workload(root, {}, candidate, runtime, ssh, workload='game',
                    dataset={}, level=9, performance={'dense_dynamic_palette': True})
            self.assertEqual(errors, ['Dense dynamic palette requires a supporting game candidate; no device writes attempted'])
            ssh.assert_not_called()

    def test_dense_auto_rejects_manual_only_game_before_transport(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidate, runtime = root / 'game', root / 'runtime'
            candidate.mkdir()
            runtime.mkdir()
            info = {'kind': 'handheld-engine-candidate', 'capabilities': [presentation.PERFORMANCE_CAPABILITY, 'dense-dynamic-palette-v1']}
            runtime_info = {'capabilities': [presentation.REUSE_RELEASE_PROVENANCE_CAPABILITY,
                                            presentation.PERFORMANCE_CAPABILITY, presentation.PERFORMANCE_DIAGNOSTICS_CAPABILITY]}
            with patch.object(build, 'validate_candidate', return_value=info), \
                 patch.object(presentation, 'validate', return_value=(runtime, runtime_info)), \
                 patch.object(presentation, 'ssh_argv', create=True) as ssh:
                errors = presentation.device_workload(root, {}, candidate, runtime, ssh, workload='game',
                    dataset={}, level=9, performance={'dense_dynamic_palette_auto': True})
            self.assertEqual(errors, ['Automatic dense dynamic palette requires a supporting game candidate; no device writes attempted'])
            ssh.assert_not_called()

    def test_planet_policy_rejects_old_game_before_transport(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidate = root / 'game'
            runtime = root / 'runtime'
            candidate.mkdir()
            runtime.mkdir()
            performance = {'planet_policy': {'schema': 1, 'lod1': 256, 'terrain_u16': 256, 'prop_u16': 256}}
            with patch.object(build, 'validate_candidate', return_value={'kind': 'handheld-engine-candidate', 'capabilities': []}), \
                 patch.object(presentation, 'validate', return_value=(runtime, {})), \
                 patch.object(presentation, 'ssh_argv', create=True) as ssh:
                errors = presentation.device_workload(root, {}, candidate, runtime, ssh, workload='game',
                    dataset={}, level=8, performance=performance)
            self.assertEqual(errors, ['Planet policy requires a compatible game candidate; no device writes attempted'])
            ssh.assert_not_called()

    def test_runtime_image_reuse_across_vfat_reboot_uses_clean_recorded_provenance(self):
        with tempfile.TemporaryDirectory() as temp:
            runs = Path(temp) / 'runs'
            old = runs / '20261106T030221Z-device-game-recorded'
            old.mkdir(parents=True)
            image = old / 'runtime.squashfs'
            image.write_bytes(b'runtime fixture')
            info = image.stat()
            digest = 'a' * 64  # Existing receipt, never recomputed from the image.
            prior_boot = 'ac3a720e-1dd3-495c-a89f-70e90a2f0de9'
            current_boot = '48366715-f712-4412-a483-711d4f7c777a'
            lease = {'image': str(image), 'sha256': digest, 'device': '/dev/loop0',
                     'device_id': info.st_dev, 'inode': info.st_ino + 1, 'cleanup': 'loop-cleanup-0.json'}
            records = {
                'preflight.json': {'boot_id': prior_boot},
                'manifest.json': {'kind': 'rerac-owned-device-run', 'device_path': str(old)},
                'loop-lease.json': lease,
                'loop-cleanup-0.json': {'released': True, 'owned_when_closing': True, 'error': None,
                    'device': '/dev/loop0', 'owned_image_device': lease['device_id'], 'owned_image_inode': lease['inode']},
                'controller-result.json': {'runtime_clean': True, 'forced': False},
                'result.json': {'passed': True, 'device_path': str(old),
                    'artifacts': {'runtime.squashfs': {'size': info.st_size, 'sha256': digest}}},
            }
            for name, value in records.items():
                (old / name).write_text(json.dumps(value))
            with patch.object(presentation_run, 'image_is_attached', return_value=False), \
                 patch.object(presentation_run, 'current_boot_id', return_value=current_boot), \
                 patch.object(presentation_run, 'expected_sd2_vfat', return_value=True):
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, digest, info.st_size))
                provenance = {}
                self.assertEqual(presentation_run.reusable_runtime_image(runs, digest, info.st_size,
                    allow_cross_boot=True, provenance=provenance), image)
                self.assertEqual((provenance['prior_boot'], provenance['current_boot']), (prior_boot, current_boot))
                self.assertEqual((provenance['prior_inode'], provenance['current_inode']), (lease['inode'], info.st_ino))
                self.assertIs(provenance['content_reverified'], False)
                with patch.object(presentation_run, 'current_boot_id', return_value=prior_boot):
                    self.assertIsNone(presentation_run.reusable_runtime_image(runs, digest, info.st_size, allow_cross_boot=True))
                with patch.object(presentation_run, 'expected_sd2_vfat', return_value=False):
                    self.assertIsNone(presentation_run.reusable_runtime_image(runs, digest, info.st_size, allow_cross_boot=True))
                (old / 'preflight.json').write_text('[]')
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, digest, info.st_size, allow_cross_boot=True))
                (old / 'preflight.json').write_text(json.dumps(records['preflight.json']))
                with patch.object(presentation_run, 'image_is_attached', return_value=True):
                    with self.assertRaisesRegex(RuntimeError, 'remains attached'):
                        presentation_run.reusable_runtime_image(runs, digest, info.st_size, allow_cross_boot=True)
                records['loop-cleanup-0.json']['released'] = False
                (old / 'loop-cleanup-0.json').write_text(json.dumps(records['loop-cleanup-0.json']))
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, digest, info.st_size, allow_cross_boot=True))

    def test_failed_compressed_checkout_reuses_only_journaled_detached_runtime(self):
        with tempfile.TemporaryDirectory() as temp:
            runs = Path(temp) / 'runs'
            previous = runs / '20261105T060000Z-device-game-previous'
            failed = runs / '20261105T061000Z-device-game-failed'
            previous.mkdir(parents=True)
            failed.mkdir()
            source, image = previous / 'runtime.squashfs', failed / 'runtime.squashfs'
            source.write_bytes(b'hsqs runtime')
            original = source.stat()
            digest = hashlib.sha256(source.read_bytes()).hexdigest()
            def record(root, name, data):
                (root / name).write_text(json.dumps(data))
            prior_lease = {'image': str(source), 'sha256': digest, 'device': '/dev/loop0',
                           'device_id': original.st_dev, 'inode': original.st_ino, 'cleanup': 'loop-cleanup-0.json'}
            prior_cleanup = {'released': True, 'owned_when_closing': True, 'error': None, 'device': '/dev/loop0',
                             'owned_image_device': original.st_dev, 'owned_image_inode': original.st_ino}
            record(previous, 'manifest.json', {'kind': 'rerac-owned-device-run', 'device_path': str(previous)})
            record(previous, 'loop-lease.json', prior_lease)
            record(previous, 'loop-cleanup-0.json', prior_cleanup)
            record(previous, 'controller-result.json', {'runtime_clean': True, 'forced': False})
            record(previous, 'result.json', {'passed': True, 'device_path': str(previous),
                'artifacts': {'runtime.squashfs': {'size': original.st_size, 'sha256': digest}}})
            source.rename(image)
            moved = image.stat()
            record(failed, 'manifest.json', {'kind': 'rerac-owned-device-run', 'device_path': str(failed)})
            record(failed, 'result.json', {'passed': False, 'device_path': str(failed)})
            record(failed, 'controller-result.json', {'game_image_clean': True})
            record(failed, 'runtime-image-move.json', {'source': str(source), 'destination': str(image),
                'source_device': original.st_dev, 'source_inode': original.st_ino, 'size': original.st_size})
            reuse = {'source': str(source), 'destination': str(image), 'copied_bytes': 0,
                     'device': moved.st_dev, 'inode': moved.st_ino, 'size': moved.st_size}
            record(failed, 'runtime-image-reuse.json', reuse)
            game = {'lease': {'device': '/dev/loop1', 'device_id': 2, 'inode': 3, 'flags': 5},
                    'loop_cleanup': {'released': True, 'owned_when_closing': True, 'error': None,
                        'device': '/dev/loop1', 'owned_image_device': 2, 'owned_image_inode': 3, 'observed_flags': 5}}
            record(failed, 'game-image-result.json', game)
            with patch.object(presentation_run, 'image_is_attached', return_value=False):
                self.assertEqual(presentation_run.reusable_runtime_image(runs, digest, moved.st_size), image)
                reuse['inode'] += 1
                record(failed, 'runtime-image-reuse.json', reuse)
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, digest, moved.st_size))
                reuse['inode'] -= 1
                record(failed, 'runtime-image-reuse.json', reuse)
                (failed / 'loop-cleanup-0.json').write_text('{}')
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, digest, moved.st_size),
                                  'a partial runtime loop attempt must not be reused')
                (failed / 'loop-cleanup-0.json').unlink()
                game['loop_cleanup']['released'] = False
                record(failed, 'game-image-result.json', game)
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, digest, moved.st_size))
            game['loop_cleanup']['released'] = True
            record(failed, 'game-image-result.json', game)
            with patch.object(presentation_run, 'image_is_attached', return_value=False):
                record(failed, 'game-image-result.json', {'lease': None, 'loop_cleanup': {}})
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, digest, moved.st_size))
                record(failed, 'game-image-result.json', [])
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, digest, moved.st_size))
                record(failed, 'game-image-result.json', game)
            with patch.object(presentation_run, 'image_is_attached', return_value=True):
                with self.assertRaisesRegex(RuntimeError, 'remains attached'):
                    presentation_run.reusable_runtime_image(runs, digest, moved.st_size)
            # The same evidence-only failure already accepted by normal reuse
            # remains a valid anchor for a recovered checkout.
            evidence = {'passed': False, 'exit_code': 0,
                'error': 'Presentation evidence exceeds its return bound; retrieve the exact SD2 run',
                'device_path': str(previous), 'artifacts': {'runtime.squashfs': {'size': original.st_size, 'sha256': digest}}}
            record(previous, 'result.json', evidence)
            record(previous, 'controller-result.json', {'passed': True, 'runtime_clean': True, 'forced': False})
            with patch.object(presentation_run, 'image_is_attached', return_value=False):
                self.assertEqual(presentation_run.reusable_runtime_image(runs, digest, moved.st_size), image)
                invalid = {**evidence, 'artifacts': {'runtime.squashfs': None}}
                record(previous, 'result.json', invalid)
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, digest, moved.st_size))
                record(previous, 'result.json', evidence)

            # A second failed checkout can follow the first journal, without
            # assuming FAT preserves inode numbers across the renames.
            second = runs / '20261105T062000Z-device-game-failed-again'
            second.mkdir()
            source_info = image.stat()
            second_image = second / 'runtime.squashfs'
            image.rename(second_image)
            destination_info = second_image.stat()
            # FAT can assign a different inode on the first rename. Model that
            # in both sides of the intermediate custody link even though this
            # host filesystem kept the same real inode.
            intermediate_inode = source_info.st_ino + 12345
            reuse['inode'] = intermediate_inode
            record(failed, 'runtime-image-reuse.json', reuse)
            record(second, 'manifest.json', {'kind': 'rerac-owned-device-run', 'device_path': str(second)})
            record(second, 'result.json', {'passed': False, 'device_path': str(second)})
            record(second, 'controller-result.json', {'game_image_clean': True})
            record(second, 'game-image-result.json', game)
            move = {'source': str(image), 'destination': str(second_image), 'source_device': source_info.st_dev,
                    'source_inode': intermediate_inode, 'size': source_info.st_size}
            record(second, 'runtime-image-move.json', move)
            record(second, 'runtime-image-reuse.json', {'source': str(image), 'destination': str(second_image),
                'copied_bytes': 0, 'device': destination_info.st_dev, 'inode': destination_info.st_ino,
                'size': destination_info.st_size})
            with patch.object(presentation_run, 'image_is_attached', return_value=False):
                self.assertEqual(presentation_run.reusable_runtime_image(runs, digest, destination_info.st_size), second_image)
                move['source_inode'] += 1
                record(second, 'runtime-image-move.json', move)
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, digest, destination_info.st_size))

    def test_runtime_image_reuse_only_clean_unattached_owned_image(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runs = root / 'rerac/lab/runs'
            old = runs / '20261021T051836Z-device-game-6554e89e97e8'
            old.mkdir(parents=True)
            image = old / 'runtime.squashfs'
            image.write_bytes(b'synthetic runtime image')
            identifier = hashlib.sha256(image.read_bytes()).hexdigest()
            info = image.stat()
            (old / 'manifest.json').write_text(json.dumps({'kind': 'rerac-owned-device-run', 'device_path': str(old)}))
            (old / 'loop-lease.json').write_text(json.dumps({'image': str(image), 'sha256': identifier,
                'device': '/dev/loop0', 'device_id': info.st_dev, 'inode': info.st_ino, 'cleanup': 'loop-cleanup-0.json'}))
            cleanup = {'released': True, 'owned_when_closing': True, 'error': None,
                'device': '/dev/loop0', 'owned_image_device': info.st_dev, 'owned_image_inode': info.st_ino}
            (old / 'loop-cleanup-0.json').write_text(json.dumps(cleanup))
            (old / 'controller-result.json').write_text(json.dumps({'runtime_clean': True, 'forced': False}))
            (old / 'result.json').write_text(json.dumps({'passed': True, 'device_path': str(old),
                'artifacts': {'runtime.squashfs': {'size': info.st_size, 'sha256': identifier, 'content_reverified': False}}}))
            with patch.object(presentation_run, 'image_is_attached', return_value=False):
                self.assertEqual(presentation_run.reusable_runtime_image(runs, identifier, info.st_size), image)
                # An oversized returned log is a collection failure, not an
                # unsafe loop lease. Reuse only when the controller succeeded.
                result = {'passed': False, 'exit_code': 0,
                    'error': 'Presentation evidence exceeds its return bound; retrieve the exact SD2 run',
                    'device_path': str(old),
                    'artifacts': {'runtime.squashfs': {'size': info.st_size, 'sha256': identifier}}}
                (old / 'result.json').write_text(json.dumps(result))
                (old / 'controller-result.json').write_text(json.dumps({'passed': True, 'runtime_clean': True, 'forced': False}))
                self.assertEqual(presentation_run.reusable_runtime_image(runs, identifier, info.st_size), image)
                (old / 'controller-result.json').write_text(json.dumps({'passed': False, 'runtime_clean': True, 'forced': False}))
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, identifier, info.st_size))
                (old / 'controller-result.json').write_text(json.dumps({'passed': True, 'runtime_clean': True, 'forced': False}))
                result['error'] = 'unrelated runtime failure'
                (old / 'result.json').write_text(json.dumps(result))
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, identifier, info.st_size))
                # A failed observation of the stock menu can leave a detached,
                # otherwise clean image. Keep the failure, but allow its reuse
                # only with the exact observed error and all lifecycle receipts.
                error = 'JSONDecodeError: Expecting value: line 1 column 1 (char 0)'
                result.update(error=error, exit_code=1)
                (old / 'result.json').write_text(json.dumps(result))
                controller = {'passed': True, 'runtime_clean': True, 'memory_clean': True,
                    'forced': False, 'timed_out': False, 'exit_code': 0, 'error': None,
                    'application_exit_code': 0, 'worker_exit_code': 0}
                (old / 'controller-result.json').write_text(json.dumps(controller))
                receipts = {
                    'native-handoff.json': {'passed': False, 'error': error},
                    'native-app-exit.json': {'exit_code': 0, 'forced': False, 'error': None},
                    'foreground-cleanup.json': {'registered': True, 'helper_exit_code': 0,
                        'cleanup_complete': True, 'error': None, 'states': [{'action': 'restored'}]},
                    'memory-cleanup.json': {'released': True, 'group_removed': True,
                        'controller_unmounted': True, 'ipc_unmounted': True, 'error': None,
                        'final': {'processes': []}, 'parent_controls_before': {'swappiness': 8},
                        'parent_controls_after': {'swappiness': 8}},
                }
                for name, receipt in receipts.items():
                    (old / name).write_text(json.dumps(receipt))
                self.assertEqual(presentation_run.reusable_runtime_image(runs, identifier, info.st_size), image)
                saved_image = old / 'original-image'
                image.rename(saved_image)
                image.write_bytes(b'synthetic runtime image')
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, identifier, info.st_size),
                    'a replacement inode cannot inherit the old loop receipt')
                image.unlink()
                saved_image.rename(image)
                foreground_path = old / 'foreground-cleanup.json'
                saved_receipt = root / 'foreground-copy.json'
                saved_receipt.write_text(json.dumps(receipts['foreground-cleanup.json']))
                foreground_path.unlink()
                foreground_path.symlink_to(saved_receipt)
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, identifier, info.st_size),
                    'a symlinked lifecycle receipt is not trusted')
                foreground_path.unlink()
                foreground_path.write_text(json.dumps(receipts['foreground-cleanup.json']))
                for name, field, bad in [
                    ('native-handoff.json', 'error', 'other error'),
                    ('native-app-exit.json', 'forced', True),
                    ('foreground-cleanup.json', 'cleanup_complete', False),
                    ('memory-cleanup.json', 'released', False),
                    ('memory-cleanup.json', 'final', {'processes': [123]}),
                    ('memory-cleanup.json', 'parent_controls_after', {'swappiness': 0}),
                ]:
                    damaged = {**receipts[name], field: bad}
                    (old / name).write_text(json.dumps(damaged))
                    self.assertIsNone(presentation_run.reusable_runtime_image(runs, identifier, info.st_size), name)
                    (old / name).write_text(json.dumps(receipts[name]))
                controller['memory_clean'] = False
                (old / 'controller-result.json').write_text(json.dumps(controller))
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, identifier, info.st_size))
                controller['memory_clean'] = True
                controller['exit_code'] = 1
                (old / 'controller-result.json').write_text(json.dumps(controller))
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, identifier, info.st_size))
                controller['exit_code'] = 0
                (old / 'controller-result.json').write_text(json.dumps(controller))
                # A killed application may leave a fully detached runtime;
                # keep the failed result but reuse only with clean custody.
                killed = {'passed': False, 'runtime_clean': True, 'game_image_clean': True,
                    'memory_clean': True, 'forced': False, 'timed_out': False,
                    'exit_code': 137, 'error': None, 'application_exit_code': -9,
                    'worker_exit_code': 137}
                result.update(passed=False, exit_code=137, error=None)
                (old / 'result.json').write_text(json.dumps(result))
                (old / 'controller-result.json').write_text(json.dumps(killed))
                self.assertEqual(presentation_run.reusable_runtime_image(runs, identifier, info.st_size), image)
                for field, bad in [('game_image_clean', False), ('memory_clean', False),
                                   ('forced', True), ('timed_out', True), ('application_exit_code', -15)]:
                    (old / 'controller-result.json').write_text(json.dumps({**killed, field: bad}))
                    self.assertIsNone(presentation_run.reusable_runtime_image(runs, identifier, info.st_size), field)
                # Uncompressed launches have no game-image lease or cleanup
                # field. Their own request must prove that no image was used.
                uncompressed = {key: value for key, value in killed.items() if key != 'game_image_clean'}
                (old / 'controller-result.json').write_text(json.dumps(uncompressed))
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, identifier, info.st_size))
                launch = {'kind': 'rerac-owned-presentation-request', 'root': str(old),
                    'image': str(image), 'executable': '/mnt/sdcard/rerac/lab/releases/sha256-' + 'a' * 64 + '/rerac.aarch64'}
                (old / 'launch-request.json').write_text(json.dumps(launch))
                self.assertEqual(presentation_run.reusable_runtime_image(runs, identifier, info.st_size), image)
                (old / 'launch-request.json').write_text(json.dumps({**launch, 'game_image': '/tmp/game.squashfs'}))
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, identifier, info.st_size))
                (old / 'launch-request.json').write_text(json.dumps(launch))
                (old / 'game-image-result.json').write_text('{}')
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, identifier, info.st_size))
                (old / 'game-image-result.json').unlink()
                (old / 'launch-request.json').unlink()
                (old / 'controller-result.json').write_text(json.dumps(killed))
                (old / 'memory-cleanup.json').write_text(json.dumps({**receipts['memory-cleanup.json'], 'released': False}))
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, identifier, info.st_size))
                (old / 'memory-cleanup.json').write_text(json.dumps(receipts['memory-cleanup.json']))
                result['passed'] = True
                (old / 'result.json').write_text(json.dumps(result))
                (old / 'result.json').write_text(json.dumps({**result, 'artifacts': {'runtime.squashfs': None}}))
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, identifier, info.st_size))
                (old / 'result.json').write_text(json.dumps(result))
                cleanup['released'] = False
                (old / 'loop-cleanup-0.json').write_text(json.dumps(cleanup))
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, identifier, info.st_size))
                cleanup['released'] = True
                (old / 'loop-cleanup-0.json').write_text(json.dumps(cleanup))
            with patch.object(presentation_run, 'image_is_attached', return_value=True):
                with self.assertRaisesRegex(RuntimeError, 'remains attached'):
                    presentation_run.reusable_runtime_image(runs, identifier, info.st_size)
            with patch.object(presentation_run, 'image_is_attached', side_effect=OSError('loop status unavailable')):
                with self.assertRaisesRegex(OSError, 'loop status unavailable'):
                    presentation_run.reusable_runtime_image(runs, identifier, info.st_size)
            with patch.object(presentation_run, 'image_is_attached', return_value=False):
                selected = presentation_run.reusable_runtime_image(runs, identifier, info.st_size)
                new = runs / 'new'
                new.mkdir()
                selected.rename(new / 'runtime.squashfs')
                self.assertEqual((new / 'runtime.squashfs').stat().st_ino, info.st_ino)
                self.assertFalse(image.exists())

    def test_runtime_image_checkout_is_exclusive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            helpers = {'SD2': root, 'directories': device_run.directories}
            with presentation_run.runtime_image_lock(helpers):
                with self.assertRaisesRegex(ValueError, 'checkout is active'):
                    with presentation_run.runtime_image_lock(helpers):
                        self.fail('second checkout unexpectedly acquired lock')
            with presentation_run.runtime_image_lock(helpers):
                pass

    def test_engine_abi_receipt_reuse_requires_same_frozen_inputs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidate = root / 'work/handheld/20261020-build-test/candidate'
            candidate.mkdir(parents=True)
            manifest = candidate / 'build-info.json'
            manifest.write_text('{"kind":"handheld-engine-candidate"}')
            source_hashes = {}
            for name in ('build', 'elf', 'runner', 'cpu', 'common', 'main'):
                relative = f'tools/handheld/src/{name}.py'
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(name)
                source_hashes[relative] = presentation.sha256(path)
            source = {'cross_image_id': 'sdk-test', 'source_sha256': source_hashes}
            (candidate.parent / 'source.json').write_text(json.dumps(source))
            previous = root / 'work/handheld/20261020-abi-test'
            previous.mkdir()
            (previous / 'source.json').write_text(json.dumps(source))
            profile = {'id': 'device-test'}
            (previous / 'profile.json').write_text(json.dumps(profile))
            (previous / 'request.json').write_text(json.dumps({'argv': ['abi', '--candidate', str(candidate.relative_to(root))]}))
            (previous / 'result.json').write_text(json.dumps({'lane': 'abi', 'passed': True, 'errors': []}))
            cases = {'version': 0, 'usage': 2, 'missing': 3, 'format': 4}
            report = {'candidate_manifest_sha256': presentation.sha256(manifest), 'errors': [],
                      'results': [{'name': name, 'passed': True, 'exit_code': status, 'expected': status}
                                  for name, status in cases.items()]}
            (previous / 'abi-results.json').write_text(json.dumps(report))
            with patch.object(presentation, 'REPO', root):
                first = root / 'first'
                first.mkdir()
                self.assertTrue(presentation.reuse_engine_abi(first, profile, candidate))
                self.assertEqual(json.loads((first / 'abi-reuse.json').read_text())['candidate_manifest_sha256'], report['candidate_manifest_sha256'])
                (root / 'tools/handheld/src/build.py').write_text('changed')
                second = root / 'second'
                second.mkdir()
                self.assertFalse(presentation.reuse_engine_abi(second, profile, candidate))
                self.assertFalse((second / 'abi-reuse.json').exists())

    def result(self, name='client.log', data=b'collected evidence'):
        return {'returned': {name: base64.b64encode(data).decode()}, 'artifacts': {name: {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}}}

    def test_returned_evidence_is_verified_and_existing_files_are_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'device'
            result = self.result()
            presentation.receive_artifacts(output, result)
            self.assertEqual((output / 'client.log').read_bytes(), b'collected evidence')
            with self.assertRaises(FileExistsError):
                presentation.receive_artifacts(output, self.result(data=b'changed'))
            self.assertEqual((output / 'client.log').read_bytes(), b'collected evidence')

    def test_escaped_corrupt_and_oversized_evidence_is_rejected(self):
        for mode in ['escape', 'hash', 'size', 'missing-record', 'base64', 'large']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                result = self.result('../outside' if mode == 'escape' else 'client.log')
                if mode == 'hash':
                    result['artifacts']['client.log']['sha256'] = '0' * 64
                elif mode == 'size':
                    result['artifacts']['client.log']['size'] += 1
                elif mode == 'missing-record':
                    result['artifacts'] = {}
                elif mode == 'base64':
                    result['returned']['client.log'] = 'invalid base64!'
                elif mode == 'large':
                    result['returned']['client.log'] = 'a' * (6 * 1024**2 + 1)
                with self.assertRaises(ValueError):
                    presentation.receive_artifacts(Path(temp) / 'device', result)
                self.assertFalse((Path(temp) / 'outside').exists())

    def test_disconnected_device_stops_before_inspection_abi_and_upload(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            access = root / 'work' / 'handheld' / 'access'
            access.mkdir(parents=True)
            (access / (hashlib.sha256(b'192.0.2.11').hexdigest()[:24] + '.known_hosts')).write_text('synthetic enrolled key')
            with patch.object(presentation, 'REPO', root), patch.object(build, 'validate_candidate', return_value={}), patch.object(presentation, 'validate', return_value=(root, {'capabilities': [presentation.SURFACE_CAPABILITY]})), patch.object(presentation, 'run_logged', return_value=255), patch.object(device, 'platform') as inspection, patch.object(egl, 'abi') as abi, patch.object(deploy, 'candidate') as upload, patch.dict(os.environ, {'RC_HANDHELD_HOST': '192.0.2.11'}):
                errors = presentation.device_egl(root, {}, root, root, lambda *_: ['synthetic-ssh'])
            self.assertIn('SSH preflight', errors[0])
            inspection.assert_not_called()
            abi.assert_not_called()
            upload.assert_not_called()

    def test_synthetic_bootstrap_uses_immutable_releases_and_returns_verified_run_files(self):
        for mode in ['egl', 'surface', 'game']:
            with self.subTest(mode=mode):
                self.bootstrap(mode)

    def test_preinstalled_game_corruption_stops_before_controller_or_run_creation(self):
        self.bootstrap('game', corrupt_release=True)

    def test_runtime_image_reuse_in_game_bootstrap(self):
        self.bootstrap('game', reuse_image=True)

    def test_compressed_game_bootstrap_defers_runtime_checkout(self):
        self.bootstrap('game', reuse_image=True, compressed=True)

    def test_recorded_game_refuses_automatic_runtime_image_copy(self):
        self.bootstrap('game', refuse_copy=True)

    def bootstrap(self, mode, *, corrupt_release=False, reuse_image=False, refuse_copy=False, compressed=False):
        with tempfile.TemporaryDirectory() as temp, patch.object(device_run, 'SD2', Path(temp)):
            root = Path(temp)
            installed = root / 'installed'
            installed.mkdir()
            inputs = {}
            for name in ['image', 'module', 'egl', 'sdl']:
                path = installed / name
                path.write_bytes(b'synthetic installed input: ' + name.encode())
                inputs[name] = str(path)
            program = """import json,os,sys
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_text())
root=Path(r['root'])
assert os.environ['RC_SAVE_DIR']=='0' and os.environ['RC_CACHE']=='0'
assert 'LD_PRELOAD' not in os.environ
if 'game_image' in r:
 src=Path(r['runtime_image_source']); dst=Path(r['image'])
 assert src.is_file() and not dst.exists()
 os.rename(src,dst)
 (root/'runtime-image-reuse.json').write_text(json.dumps({'source':str(src),'destination':str(dst),'copied_bytes':0}))
 (root/'game-image-result.json').write_text(json.dumps({'passed':True}))
if 'game' in r:
 assert r['arguments']==['--data-dir',r['game']['dataset']]
 assert r['memory_limit_bytes']==600*1024**2 and r['graphics'] is True
 assert r['game']['level']==1 and r['shell']=='desktop'
 assert r['deadline']==300
 assert (root/'dataset-verified.json').is_file()
else:
 assert Path(r['arguments'][1]).parent==root
 if 'surface-probe' in r['executable']:
  assert r['arguments'][2:]==['--x11']
 else:
  assert Path(r['arguments'][3]).parent==root
(root/'client.log').write_text('synthetic transport fixture; no GPU')
(root/'controller-result.json').write_text(json.dumps({'passed':True,'game_image_clean':True}))
"""
            release_requests = {}
            application = 'game' if mode == 'game' else 'probe'
            for prefix, kind, contents in [
                (application, 'handheld-engine-squashfs-candidate' if compressed else 'handheld-engine-candidate' if mode == 'game' else egl.KIND if mode == 'egl' else surface.KIND, {'game.squashfs' if compressed else 'rerac.aarch64' if mode == 'game' else mode + '-probe.aarch64': b'synthetic application'}),
                ('runtime', presentation.KIND, {'seatd.aarch64': b'synthetic seatd', 'runtime/launch.py': program.encode(), **({'runtime/game_image.py': program.encode()} if compressed else {})}),
            ]:
                info = {'kind': kind, 'features': ['rc-engine/vertex-data-textures'] if prefix == 'game' else [], 'capabilities': ['x11-selection-v1', 'global-egl-loader-v1', presentation.X11_CAPABILITY, presentation.SURFACE_CAPABILITY, presentation.MOUNT_NET_CAPABILITY, presentation.CLEANUP_CAPABILITY, presentation.MEMORY_CAPABILITY, presentation.GAME_CAPABILITY, presentation.GAME_STARTUP_CAPABILITY, presentation.COMPRESSED_GAME_CAPABILITY]}
                if compressed and prefix == 'game':
                    info.update(files={'game.squashfs': {}}, image_entrypoint='rerac.aarch64', compression='gzip', original_executable={'sha256': 'a' * 64})
                contents['build-info.json'] = json.dumps(info).encode()
                files = {name: {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'executable': name.endswith('.aarch64')} for name, data in contents.items()}
                identifier = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
                release = root / 'rerac/lab/releases' / ('sha256-' + identifier)
                release.mkdir(parents=True)
                for name, data in contents.items():
                    path = release / name
                    path.parent.mkdir(exist_ok=True)
                    path.write_bytes(data)
                (release / 'deployment.json').write_text(json.dumps({'kind': 'rerac-immutable-device-release', 'release_id': identifier, 'files': files, 'device_path': str(release)}))
                release_requests['runtime_files_manifest' if prefix == 'runtime' else application + '_files'] = files
                release_requests[prefix + '_release_id'] = identifier
            request = {'run_id': '20261017T120000Z-device-' + mode + '-0123456789ab', 'host_evidence': 'synthetic host run', 'source_revision': 'synthetic', 'runtime_files': [{'path': path, 'size': Path(path).stat().st_size, 'sha256': device_run.digest(path)} for path in inputs.values()], **inputs, **release_requests}
            if reuse_image:
                previous = root / 'rerac/lab/runs/20261016T120000Z-device-game-0123456789ab'
                previous.mkdir(parents=True)
                prior_image = previous / 'runtime.squashfs'
                prior_image.write_bytes((installed / 'image').read_bytes())
                info = prior_image.stat()
                expected = device_run.digest(prior_image)
                (previous / 'manifest.json').write_text(json.dumps({'kind': 'rerac-owned-device-run', 'device_path': str(previous)}))
                (previous / 'loop-lease.json').write_text(json.dumps({'image': str(prior_image), 'sha256': expected,
                    'device': '/dev/loop0', 'device_id': info.st_dev, 'inode': info.st_ino, 'cleanup': 'loop-cleanup-0.json'}))
                (previous / 'loop-cleanup-0.json').write_text(json.dumps({'released': True, 'owned_when_closing': True,
                    'error': None, 'device': '/dev/loop0', 'owned_image_device': info.st_dev, 'owned_image_inode': info.st_ino}))
                (previous / 'controller-result.json').write_text(json.dumps({'runtime_clean': True, 'forced': False}))
                (previous / 'result.json').write_text(json.dumps({'passed': True, 'device_path': str(previous),
                    'artifacts': {'runtime.squashfs': {'size': info.st_size, 'sha256': expected}}}))
            if mode == 'game':
                content = b'synthetic private fixture'
                files = {'extract-info.json': {'size': len(content), 'sha1': hashlib.sha1(content).hexdigest(), 'sha256': hashlib.sha256(content).hexdigest(), 'executable': False}}
                identifier = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
                dataset = root / 'rerac/gamedata/datasets' / ('sha256-' + identifier)
                dataset.mkdir(parents=True)
                (dataset / 'extract-info.json').write_bytes(content)
                data = {'dataset_id': identifier, 'device_path': str(dataset), 'files': files, 'table_sha256': 'a' * 64}
                (dataset / 'dataset.json').write_text(json.dumps({'kind': 'rerac-immutable-device-dataset', **data}))
                request.update(workload_kind='game', dataset=data, level=1,
                               exploratory_session='synthetic-session')
                if compressed:
                    request['reuse_recorded_inputs'] = True
                if refuse_copy:
                    request['reuse_recorded_inputs'] = True
            else:
                request['probe_kind'] = mode
            original = {'exists': True, 'value': 'muxfrontend\n', 'inode': 12, 'device': 34}
            observed = {'foreground': {'/run/muos/system/foreground_process': original}, 'sdl_settings': {'SDL_ROTATION': '0'}, 'device_mode': {'value': '0'}}
            helpers = {**device_run.__dict__, 'verify_device': lambda *_: ({'mount': 'synthetic SD2'}, {'identity': 'synthetic'})}
            previous = signal.getsignal(signal.SIGTERM)
            try:
                with patch.object(presentation_run, 'ready_frontend', return_value=observed), \
                     patch.object(presentation_run, 'image_is_attached', return_value=False), \
                     patch('benchmark_session.verify', return_value={'session': 'synthetic-session',
                           'verification_mode': 'session-seeded', 'all_bytes_verified': False,
                           'full_verification_run': 'synthetic-verified-run', 'receipt_sha256': 'b' * 64}):
                    if corrupt_release:
                        installed_game = root / 'rerac/lab/releases' / ('sha256-' + request['game_release_id'])
                        (installed_game / 'rerac.aarch64').write_bytes(b'changed installed binary')
                        with patch.object(presentation_run.subprocess, 'Popen') as controller, self.assertRaisesRegex(ValueError, 'Existing release content differs'):
                            presentation_run.execute(request, lambda: {}, helpers, deploy_run.__dict__, lambda *_: original, fixture_run.__dict__)
                        controller.assert_not_called()
                        self.assertFalse(helpers['run_path'](request['run_id']).exists())
                        return
                    if refuse_copy:
                        with patch.object(presentation_run.subprocess, 'Popen') as controller, self.assertRaisesRegex(ValueError, 'refusing an automatic 55 MB copy'):
                            presentation_run.execute(request, lambda: {}, helpers, deploy_run.__dict__, lambda *_: original, fixture_run.__dict__)
                        controller.assert_not_called()
                        self.assertFalse(helpers['run_path'](request['run_id']).exists())
                        return
                    result = presentation_run.execute(request, lambda: {}, helpers, deploy_run.__dict__, lambda path: original if path in observed['foreground'] else {'exists': False}, fixture_run.__dict__ if mode == 'game' else None)
            finally:
                signal.signal(signal.SIGTERM, previous)
            self.assertTrue(result['passed'], result)
            output = root / 'received'
            presentation.receive_artifacts(output, result)
            self.assertEqual((output / 'client.log').read_text(), 'synthetic transport fixture; no GPU')
            self.assertTrue(presentation.check_runtime_result(output), 'A synthetic transport envelope alone must not establish runtime/GPU acceptance')
            manifest = json.loads((Path(result['device_path']) / 'manifest.json').read_text())
            configuration = json.loads((Path(result['device_path']) / 'launch-request.json').read_text())
            self.assertEqual(configuration['shell'], 'desktop')
            if reuse_image:
                moved = Path(result['device_path']) / 'runtime.squashfs'
                receipt = json.loads((Path(result['device_path']) / 'runtime-image-reuse.json').read_text())
                self.assertEqual(receipt['source'], str(prior_image))
                self.assertEqual(receipt['copied_bytes'], 0)
                self.assertEqual(moved.stat().st_ino, info.st_ino)
                self.assertFalse(prior_image.exists())
            self.assertEqual(manifest[application + '_release_id'], request[application + '_release_id'])
            self.assertIn('userdata', manifest['cleanup'])
            if mode == 'surface':
                self.assertIn('surface-report.json', manifest['owned_paths'])
                self.assertIn('surface-readback-2.rgba', manifest['owned_paths'])
                self.assertNotIn('egl-report.json', manifest['owned_paths'])
            elif mode == 'game':
                self.assertIn('frame.png', manifest['owned_paths'])
                self.assertIn('memory-cleanup.json', manifest['owned_paths'])
                self.assertEqual(configuration['game']['dataset_id'], identifier)
                self.assertEqual((dataset / 'extract-info.json').read_bytes(), content)
            self.assertEqual((installed / 'image').read_bytes(), b'synthetic installed input: image')

    def test_old_surface_or_runtime_candidates_stop_before_ssh(self):
        for probe_caps, runtime_caps in [([], [presentation.X11_CAPABILITY, presentation.SURFACE_CAPABILITY]), (['x11-selection-v1'], []), (['x11-selection-v1'], [presentation.X11_CAPABILITY]), ([], [])]:
            with tempfile.TemporaryDirectory() as temp, self.subTest(probe=probe_caps, runtime=runtime_caps):
                root = Path(temp)
                with patch.object(build, 'validate_candidate', return_value={'capabilities': probe_caps}), patch.object(presentation, 'validate', return_value=(root, {'capabilities': runtime_caps})), patch.object(presentation, 'run_logged') as transport:
                    errors = presentation.device_surface(root, {}, root, root, lambda *_: ['synthetic-ssh'])
                self.assertIn('X11-capable', errors[0])
                transport.assert_not_called()

    def test_egl_requires_managed_runtime_before_transport(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.object(build, 'validate_candidate', return_value={}), patch.object(presentation, 'validate', return_value=(root, {})), patch.object(presentation, 'run_logged') as transport:
                errors = presentation.device_egl(root, {}, root, root, lambda *_: ['synthetic-ssh'])
            self.assertEqual(errors, ['Device window requires a runtime with managed desktop shell support'])
            transport.assert_not_called()

    def test_empty_partial_or_nonobject_reserved_report_is_a_failed_contract(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'surface-report.json'
            self.assertEqual(presentation.read_report(path), {})
            for text in ['', '{"passed":', '[]', 'null', 'true']:
                path.write_text(text)
                self.assertTrue(surface.check_report(presentation.read_report(path)))

    def test_busy_connected_device_stops_before_abi_and_upload(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            access = root / 'work' / 'handheld' / 'access'
            access.mkdir(parents=True)
            (access / (hashlib.sha256(b'192.0.2.11').hexdigest()[:24] + '.known_hosts')).write_text('synthetic enrolled key')

            def inspect(output, *_):
                (output / 'platform.json').write_text(json.dumps({'platform': {'foreground': {'modern': {'exists': True, 'value': 'user-game'}}, 'device_mode': {'value': '0'}}}))
                return []

            with patch.object(presentation, 'REPO', root), patch.object(build, 'validate_candidate', return_value={}), patch.object(presentation, 'validate', return_value=(root, {'capabilities': [presentation.SURFACE_CAPABILITY]})), patch.object(presentation, 'run_logged', return_value=0), patch.object(device, 'platform', side_effect=inspect), patch.object(egl, 'abi') as abi, patch.object(deploy, 'candidate') as upload, patch.dict(os.environ, {'RC_HANDHELD_HOST': '192.0.2.11'}):
                errors = presentation.device_egl(root, {}, root, root, lambda *_: ['synthetic-ssh'])
            self.assertIn('idle stock frontend', errors[0])
            abi.assert_not_called()
            upload.assert_not_called()


class PresentationForeground(unittest.TestCase):
    def state(self, path):
        if path.endswith('foreground_process'):
            return {'exists': True, 'value': 'muxfrontend\n', 'inode': 12, 'device': 34}
        if path.endswith('/device_mode') or path.endswith('/rotation') or path.endswith('/scaler'):
            return {'exists': True, 'value': '0\n'}
        return {'exists': True, 'value': '1\n'}

    def test_busy_frontend_display_mode_and_unknown_sdl_fail_before_process_access(self):
        for mode in ['busy', 'display', 'sdl', 'absent']:
            def read(path):
                if path.endswith('foreground_process') and mode in ['busy', 'absent']:
                    return {'exists': False} if mode == 'absent' else {'exists': True, 'value': 'user-game'}
                if mode == 'display' and path.endswith('/device_mode'):
                    return {'exists': True, 'value': '1'}
                if mode == 'sdl' and path.endswith('/rotation'):
                    return {'exists': True, 'value': 'unrecognized'}
                return self.state(path)
            with self.subTest(mode=mode), patch.object(Path, 'glob') as processes, self.assertRaises(ValueError):
                presentation_run.ready_frontend({'frontend_sha256': 'synthetic'}, read, lambda _: 'synthetic')
            processes.assert_not_called()
