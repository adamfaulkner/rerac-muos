"""Session reuse must fail on changed media/files and cannot prove acceptance."""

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
        dataset = root / 'rerac/gamedata/datasets/test'
        dataset.mkdir(parents=True)
        (dataset / 'dataset.json').write_text('synthetic receipt')
        (dataset / 'file').write_bytes(b'original')
        data = {'dataset_id': 'a' * 64, 'table_sha256': 'b' * 64,
                'files': {'file': {'size': 8, 'sha256': device_run.digest(dataset / 'file')}}}
        verify = Mock()
        helpers = {**device_run.__dict__}
        return dataset, data, {'verify_dataset': verify}, helpers, verify

    def test_first_use_hashes_then_reuse_checks_metadata_without_hashing_contents(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(device_run, 'SD2', Path(temp)):
            dataset, data, datasets, helpers, checked = self.fixture(Path(temp))
            first = benchmark_session.verify('session1', {'run_id': 'first'}, dataset, data, datasets, helpers, ['mount'])
            second = benchmark_session.verify('session1', {'run_id': 'second'}, dataset, data, datasets, helpers, ['mount'])
            checked.assert_called_once()
            self.assertTrue(first['all_bytes_verified'])
            self.assertFalse(second['all_bytes_verified'])
            self.assertEqual(second['full_verification_run'], 'first')
            self.assertEqual(second['verification_mode'], 'session-metadata')

    def test_mutation_expiry_and_media_changes_invalidate_existing_session(self):
        for mode in ('contents', 'extra', 'receipt', 'mount', 'expired', 'symlink'):
            with tempfile.TemporaryDirectory() as temp, patch.object(device_run, 'SD2', Path(temp)), self.subTest(mode=mode):
                dataset, data, datasets, helpers, checked = self.fixture(Path(temp))
                benchmark_session.verify('session1', {'run_id': 'first'}, dataset, data, datasets, helpers, ['mount'])
                if mode == 'contents':
                    (dataset / 'file').write_bytes(b'modified')
                elif mode == 'extra':
                    (dataset / 'extra').write_bytes(b'new')
                elif mode == 'receipt':
                    (dataset / 'dataset.json').write_text('changed receipt')
                elif mode == 'symlink':
                    (dataset / 'file').rename(dataset / 'original')
                    (dataset / 'file').symlink_to(dataset / 'original')
                manager = patch.object(benchmark_session.time, 'time', return_value=0) if mode == 'expired' else patch.object(benchmark_session.time, 'time', wraps=benchmark_session.time.time)
                with manager, self.assertRaises(ValueError):
                    benchmark_session.verify('session1', {'run_id': 'second'}, dataset, data, datasets, helpers, ['other'] if mode == 'mount' else ['mount'])
                checked.assert_called_once()

    def test_exploratory_measurement_never_sets_target_met_even_when_fast(self):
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
