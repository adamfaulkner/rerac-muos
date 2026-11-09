"""Session reuse keeps provenance without rechecking game data."""

import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import benchmark_session
import device_run
import game_device


class ExploratorySession(unittest.TestCase):
    def fixture(self, root):
        dataset = root / 'rerac/gamedata/datasets' / ('sha256-' + 'a' * 64)
        dataset.mkdir(parents=True)
        (dataset / 'dataset.json').write_text('synthetic receipt')
        (dataset / 'file').write_bytes(b'original')
        data = {'dataset_id': 'a' * 64, 'table_sha256': 'b' * 64,
                'files': {'file': {'size': 8, 'sha256': device_run.digest(dataset / 'file')}}}
        verify = Mock()
        helpers = {**device_run.__dict__}
        return dataset, data, {'verify_dataset': verify}, helpers, verify

    def test_first_use_requires_prior_verified_run_instead_of_hashing_contents(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(device_run, 'SD2', Path(temp)):
            dataset, data, datasets, helpers, checked = self.fixture(Path(temp))
            with self.assertRaisesRegex(ValueError, 'reference is required'):
                benchmark_session.verify('session1', {'run_id': 'first'}, dataset, data, datasets, helpers, ['mount'])
            checked.assert_not_called()

    def test_recent_strict_run_seeds_exploration_without_hashing_dataset(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(device_run, 'SD2', Path(temp)):
            dataset, data, datasets, helpers, checked = self.fixture(Path(temp))
            run_id = '20261020T183418Z-device-game-ee8cb886ecc6'
            strict = device_run.run_path(run_id)
            strict.mkdir(parents=True)
            boot = Path('/proc/sys/kernel/random/boot_id').read_text().strip()
            receipt_sha = device_run.digest(dataset / 'dataset.json')
            receipts = {
                'preflight.json': {'boot_id': boot},
                'dataset-verified.json': {'all_bytes_verified': True, 'dataset': str(dataset),
                                          'dataset_id': data['dataset_id'], 'table_sha256': data['table_sha256'],
                                          'files': 1, 'receipt_sha256': receipt_sha},
                'result.json': {'passed': True, 'device_path': str(strict)},
                'controller-result.json': {'passed': True, 'forced': False, 'exit_code': 0,
                                           'application_exit_code': 0, 'worker_exit_code': 0},
            }
            for name, contents in receipts.items():
                (strict / name).write_text(json.dumps(contents))
            seed = {'run_id': run_id, 'boot_id': boot,
                    'dataset_verified_sha256': device_run.digest(strict / 'dataset-verified.json')}
            request = {'run_id': 'new', 'seed_reference': seed}
            # Only the historical run receipts are needed, even for first use.
            (dataset / 'file').unlink()
            (dataset / 'dataset.json').unlink()
            first = benchmark_session.verify('seeded', request, dataset, data, datasets, helpers, ['mount'])
            second = benchmark_session.verify('seeded', {'run_id': 'second'}, dataset, data, datasets, helpers, ['mount'])
            checked.assert_not_called()
            self.assertEqual(first['verification_mode'], 'session-seeded')
            self.assertFalse(first['all_bytes_verified'])
            self.assertEqual(first['full_verification_run'], run_id)
            self.assertEqual(second['verification_mode'], 'session-reused')
            with patch.object(benchmark_session.time, 'time', return_value=2**32):
                later = benchmark_session.verify('seeded', {'run_id': 'later'}, dataset, data,
                                                 datasets, helpers, ['mount'])
            self.assertEqual(later['verification_mode'], 'session-reused')
            (dataset / 'file').write_bytes(b'changed!')
            reused = benchmark_session.verify('seeded', {'run_id': 'third'}, dataset, data, datasets, helpers, ['mount'])
            self.assertEqual(reused['verification_mode'], 'session-reused')
            self.assertFalse(reused['all_bytes_verified'])
            (dataset / 'file').unlink()
            (dataset / 'dataset.json').unlink(missing_ok=True)
            self.assertEqual(benchmark_session.verify('seeded', {'run_id': 'fourth'}, dataset, data, datasets, helpers, ['mount'])['verification_mode'], 'session-reused')

    def test_strict_seed_rejects_mismatched_receipt(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(device_run, 'SD2', Path(temp)):
            dataset, data, datasets, helpers, checked = self.fixture(Path(temp))
            seed = {'run_id': '20261020T183418Z-device-game-ee8cb886ecc6',
                    'boot_id': Path('/proc/sys/kernel/random/boot_id').read_text().strip(),
                    'dataset_verified_sha256': '0' * 64}
            with self.assertRaises(ValueError):
                benchmark_session.verify('seeded', {'run_id': 'new', 'seed_reference': seed},
                                         dataset, data, datasets, helpers, ['mount'])
            checked.assert_not_called()

    def test_exploratory_measurement_reports_measured_target_without_data_recheck(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            report = {'schema': 1, 'kind': 'rerac-normal-clock-performance', 'seconds': 10,
                      'frames': 400, 'fps': 40, 'game_ticks': 600, 'game_hz': 60,
                      'frame_intervals_ms': [25] * 400}
            (root / 'performance.json').write_text(json.dumps(report))
            (root / 'render.log').write_text('performance simulation: 600 Game::counter ticks / 10.000000s = 60.000 Hz; fixed-schedule ticks 600;\n' + 'GLES completed presents: 40.0/s;\n' * 3 + 'performance complete:')
            self.assertEqual(game_device.check_performance(root, root, {'seconds': 10}, exploratory=True, log_name='render.log'), [])
            result = json.loads((root / 'performance-result.json').read_text())
            self.assertTrue(result['measured_target_conditions'])
            self.assertFalse(result['target_met'])
            audio_run = root / 'audio'
            audio_run.mkdir()
            self.assertEqual(game_device.check_performance(audio_run, root, {'seconds': 10, 'audio': True}, exploratory=True, log_name='render.log'), [])
            self.assertTrue(json.loads((audio_run / 'performance-result.json').read_text())['target_met'])
            sea_run = root / 'omit-sea'
            sea_run.mkdir()
            self.assertEqual(game_device.check_performance(sea_run, root, {'seconds': 10, 'audio': True, 'omit_sea': True}, exploratory=True, log_name='render.log'), [])
            self.assertFalse(json.loads((sea_run / 'performance-result.json').read_text())['target_met'])
            unlit_run = root / 'unlit'
            unlit_run.mkdir()
            self.assertEqual(game_device.check_performance(unlit_run, root, {'seconds': 10, 'audio': True, 'no_light': True}, exploratory=True, log_name='render.log'), [])
            self.assertFalse(json.loads((unlit_run / 'performance-result.json').read_text())['target_met'])
            native_run = root / 'native'
            native_run.mkdir()
            self.assertEqual(game_device.check_performance(native_run, root, {'seconds': 10}, exploratory=True, physical=False, log_name='render.log'), [])
            native = json.loads((native_run / 'performance-result.json').read_text())
            self.assertTrue(native['measured_target_conditions'])
            self.assertFalse(native['target_met'])
