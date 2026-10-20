"""Repetitions retain slow samples and stop on incomplete runtime evidence."""

import json
import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import benchmark_series


class RepeatedMeasurements(unittest.TestCase):
    def test_slow_sample_stays_in_distribution_and_cannot_meet_goal(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            values = iter([40, 20, 30])
            def invoke(arguments, outputs):
                self.assertNotIn('--repeat', arguments)
                fps = next(values)
                child = root / str(fps)
                child.mkdir()
                outputs.append(child)
                (child / 'result.json').write_text(json.dumps({'passed': True, 'errors': []}))
                (child / 'performance-result.json').write_text(json.dumps({'report': {'fps': fps, 'frames': fps * 10, 'seconds': 10},
                    'actual_game_hz': 60, 'target_met': False, 'exploratory': True}))
                return 0
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(benchmark_series.execute(root, ['device-game', '--repeat', '3'], 3, invoke), 0)
            report = json.loads((root / 'series-summary.json').read_text())
            self.assertEqual(report['mean_run_fps'], 30)
            self.assertEqual(report['minimum_run_fps'], 20)
            self.assertEqual(report['sample_stdev_fps'], 10)
            self.assertFalse(report['target_met'])

    def test_missing_measurement_stops_before_next_launch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            calls = []
            def invoke(_, outputs):
                calls.append(1)
                child = root / 'failed'
                child.mkdir()
                outputs.append(child)
                (child / 'result.json').write_text(json.dumps({'passed': False, 'errors': ['Runtime failed']}))
                return 1
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(benchmark_series.execute(root, ['device-game', '--repeat=3'], 3, invoke), 1)
            self.assertEqual(len(calls), 1)
