"""The native pair must only start its control after the requested gate."""

import json
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import native_pair


class NativePair(unittest.TestCase):
    def test_early_gate_fails_closed_for_late_or_untimed_activation(self):
        prefix = 'visible world indices:'
        marker = 'experimental: active'
        window = 'performance window: begin'
        intervals = [2.5] * 3000
        self.assertTrue(native_pair.active_in_gate(marker + '\n' + window, marker, 'early', prefix, intervals))
        early = '\n'.join([window] + [prefix] * 20 + [marker])
        late = '\n'.join([window] + [prefix] * 34 + [marker])
        self.assertTrue(native_pair.active_in_gate(early, marker, 'early', prefix, intervals))
        self.assertFalse(native_pair.active_in_gate(late, marker, 'early', prefix, intervals))
        self.assertFalse(native_pair.active_in_gate(window + '\n' + marker, marker, 'early', prefix, intervals))
        self.assertFalse(native_pair.active_in_gate(window, marker, 'any', prefix, intervals))

    def test_control_uses_on_candidate_only_after_passed_gate(self):
        with tempfile.TemporaryDirectory() as temp:
            on, off = Path(temp) / 'on', Path(temp) / 'off'
            (on / 'candidate').mkdir(parents=True)
            off.mkdir()
            (on / 'performance-result.json').write_text(json.dumps({'report': {'frame_intervals_ms': [2.5] * 100}}))
            (on / 'render.log').write_text('experimental: active\nperformance window: begin\n')
            calls = []
            def fake_run(args, env):
                calls.append((list(args), dict(env)))
                return on if len(calls) == 1 else off
            args = ['--switch', 'RERAC_NATIVE_EXAMPLE', '--marker', 'experimental: active',
                    '--gate', 'early', '--frame-summary', 'visible world indices:',
                    '--', 'vertex-data-render', '--level', '11', '--performance-seconds', '45']
            with patch.object(native_pair, 'run_harness', side_effect=fake_run):
                self.assertEqual(native_pair.main(args), 0)
            self.assertEqual(len(calls), 2)
            self.assertEqual(calls[0][1]['RERAC_NATIVE_EXAMPLE'], '1')
            self.assertNotIn('RERAC_NATIVE_EXAMPLE', calls[1][1])
            self.assertEqual(calls[1][0][-2:], ['--candidate', str(on / 'candidate')])
            (on / 'render.log').write_text('performance window: begin\nno activation\n')
            calls.clear()
            with patch.object(native_pair, 'run_harness', side_effect=fake_run):
                self.assertEqual(native_pair.main(args), 1)
            self.assertEqual(len(calls), 1)

    def test_rejects_empty_marker_and_abbreviated_managed_options(self):
        base = ['--switch', 'RERAC_NATIVE_EXAMPLE', '--marker', 'active', '--gate', 'any',
                '--', 'vertex-data-render', '--performance-seconds', '45']
        cases = [base[:3] + [''] + base[4:], base + ['--cand', 'other'], base + ['--repea=2']]
        with patch.object(native_pair, 'run_harness') as run:
            for args in cases:
                with self.assertRaises(SystemExit):
                    native_pair.main(args)
            run.assert_not_called()

    def test_capture_pair_with_any_gate_does_not_require_performance_report(self):
        with tempfile.TemporaryDirectory() as temp:
            on, off = Path(temp) / 'on', Path(temp) / 'off'
            (on / 'candidate').mkdir(parents=True)
            off.mkdir()
            (on / 'render.log').write_text('experimental: active\n')
            args = ['--switch', 'RERAC_NATIVE_EXAMPLE', '--marker', 'experimental: active',
                    '--gate', 'any', '--', 'vertex-data-render', '--capture-frame', '900']
            with patch.object(native_pair, 'run_harness', side_effect=[on, off]) as run:
                self.assertEqual(native_pair.main(args), 0)
            self.assertEqual(run.call_count, 2)
            self.assertEqual(run.call_args_list[1].args[0][-2:], ['--candidate', str(on / 'candidate')])

    def test_reuses_supplied_frozen_candidate_for_both_runs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidate = root / 'work/handheld/source/candidate'
            candidate.mkdir(parents=True)
            on, off = root / 'on', root / 'off'
            on.mkdir()
            off.mkdir()
            (on / 'performance-result.json').write_text(json.dumps({'report': {'frame_intervals_ms': [2.5] * 100}}))
            (on / 'render.log').write_text('experimental: active\n')
            calls = []
            def fake_run(args, env):
                calls.append((list(args), dict(env)))
                return on if len(calls) == 1 else off
            args = ['--switch', 'RERAC_NATIVE_EXAMPLE', '--marker', 'experimental: active', '--gate', 'any',
                    '--candidate', str(candidate), '--', 'vertex-data-render', '--performance-seconds', '45']
            with patch.object(native_pair.Path, 'cwd', return_value=root), \
                 patch.object(native_pair, 'run_harness', side_effect=fake_run):
                self.assertEqual(native_pair.main(args), 0)
            self.assertEqual(len(calls), 2)
            for call, _ in calls:
                self.assertEqual(call[-2:], ['--candidate', str(candidate)])

    def test_harness_requires_one_matching_lane_and_passing_result(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run = root / 'work/handheld/20261106T000000Z-vertex-data-render-123456789abc'
            run.mkdir(parents=True)
            result = run / 'result.json'
            result.write_text(json.dumps({'passed': True, 'lane': 'vertex-data-render'}))
            class FakeProc:
                pid = 123
                def __init__(self, text, code=0): self.stdout, self.code = io.StringIO(text), code
                def wait(self): return self.code
            line = f'handheld vertex-data-render: {run}\n'
            def execute(output, code=0):
                with patch.object(native_pair.Path, 'cwd', return_value=root), \
                     patch.object(native_pair.subprocess, 'Popen', return_value=FakeProc(output, code)):
                    return native_pair.run_harness(['vertex-data-render'], {})
            self.assertEqual(execute(line), run)
            for output, code in [(line + line, 0), (line.replace('vertex-data-render:', 'storage-render:'), 0), (line, 1)]:
                with self.assertRaises(RuntimeError): execute(output, code)
            result.write_text(json.dumps({'passed': True, 'lane': 'storage-render'}))
            with self.assertRaises(RuntimeError): execute(line)

    def test_interruption_signals_owned_group_before_reaping(self):
        class BrokenOutput:
            def __iter__(self): raise KeyboardInterrupt
            def fileno(self): return 10
        class FakeProc:
            pid = 12345
            returncode = None
            stdout = BrokenOutput()
            def wait(self): return 0
        with patch.object(native_pair.subprocess, 'Popen', return_value=FakeProc()) as spawn, \
             patch.object(native_pair.os, 'killpg') as kill, \
             patch.object(native_pair.select, 'select', return_value=([FakeProc.stdout], [], [])), \
             patch.object(native_pair.os, 'read', return_value=b''):
            with self.assertRaises(KeyboardInterrupt):
                native_pair.run_harness(['vertex-data-render'], {})
        self.assertTrue(spawn.call_args.kwargs['start_new_session'])
        kill.assert_called_once_with(12345, native_pair.signal.SIGTERM)


if __name__ == '__main__':
    unittest.main()
