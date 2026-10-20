"""Foreground ownership and evidence guards; real helper execution uses the VM."""

import copy
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'crates/rc-engine/handheld'))
import foreground
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from vm import check_foreground_report


class ForegroundOwnership(unittest.TestCase):
    def close_states(self, states):
        for state in states:
            os.close(state['fd'])
            os.close(state['parent_fd'])

    def test_busy_missing_and_unsafe_state_reject_without_writes_or_fd_leaks(self):
        for mode in ['busy', 'missing', 'symlink', 'oversize', 'directory', 'fifo']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                root = Path(temp)
                first, second = root / 'first', root / 'second'
                first.write_bytes(b'muxplore')
                if mode == 'busy':
                    second.write_bytes(b'user-game')
                elif mode == 'missing':
                    first.unlink()
                elif mode == 'symlink':
                    second.symlink_to(first)
                elif mode == 'oversize':
                    second.write_bytes(bytes(4097))
                elif mode == 'directory':
                    second.mkdir()
                else:
                    os.mkfifo(second)
                descriptors = {path.name for path in Path('/proc/self/fd').iterdir()}
                with patch.object(foreground, 'FILES', [first, second]), self.assertRaises((ValueError, OSError)):
                    foreground.open_states({b'muxplore'})
                self.assertEqual({path.name for path in Path('/proc/self/fd').iterdir()}, descriptors)
                if first.exists():
                    self.assertEqual(first.read_bytes(), b'muxplore')
                if mode == 'busy':
                    self.assertEqual(second.read_bytes(), b'user-game')

    def test_restoration_keeps_exact_bytes_and_preserves_other_owners(self):
        before, marker = b'\t muxplore \n', b'rerac.aarch64'
        for mode in ['owned', 'unchanged', 'foreign', 'replacement', 'removed']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                path = Path(temp) / 'state'
                path.write_bytes(before)
                with patch.object(foreground, 'FILES', [path]):
                    states = foreground.open_states({b'muxplore'})
                try:
                    if mode != 'unchanged':
                        path.write_bytes(b'user-game' if mode == 'foreign' else marker)
                    if mode in ['replacement', 'removed']:
                        path.unlink()
                    if mode == 'replacement':
                        path.write_bytes(b'user-game')
                    result = foreground.restore(states, marker)
                    expected = {'owned': 'restored', 'unchanged': 'already-original', 'foreign': 'preserved-foreign-value', 'replacement': 'preserved-replacement', 'removed': 'preserved-replacement'}[mode]
                    self.assertEqual(result[0]['action'], expected)
                    if mode == 'removed':
                        self.assertFalse(path.exists())
                    else:
                        self.assertEqual(path.read_bytes(), b'user-game' if mode in ['foreign', 'replacement'] else before)
                finally:
                    self.close_states(states)

    def test_stalled_restoration_is_reported_instead_of_looping(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'state'
            path.write_bytes(b'muxplore')
            with patch.object(foreground, 'FILES', [path]):
                states = foreground.open_states({b'muxplore'})
            try:
                path.write_bytes(b'rerac.aarch64')
                with patch.object(foreground.os, 'pwrite', return_value=0), self.assertRaisesRegex(RuntimeError, 'making progress'):
                    foreground.restore(states, b'rerac.aarch64')
            finally:
                self.close_states(states)

    def test_bad_module_executable_and_output_fail_before_os_state_access(self):
        for mode in ['hash', 'module-link', 'oversize', 'executable-link', 'not-executable', 'output-link']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                root = Path(temp)
                module, executable, output = root / 'module.sh', root / 'app', root / 'output'
                module.write_bytes(bytes(128 * 1024 + 1) if mode == 'oversize' else b'pinned')
                expected = hashlib.sha256(module.read_bytes()).hexdigest()
                executable.write_text('#!/bin/sh\nexit 0\n')
                executable.chmod(0o644 if mode == 'not-executable' else 0o755)
                output.mkdir()
                if mode == 'hash':
                    expected = '0' * 64
                for selected, path in [('module-link', module), ('executable-link', executable), ('output-link', output)]:
                    if mode == selected:
                        actual = root / ('original-' + path.name)
                        path.rename(actual)
                        path.symlink_to(actual)
                with patch.object(foreground, 'open_states') as states, self.assertRaises((ValueError, OSError)):
                    foreground.ForegroundLease(module, expected, executable, output, ['muxplore']).__enter__()
                states.assert_not_called()

    def test_pid1_cannot_own_the_outer_foreground_watcher(self):
        with patch.object(foreground.os, 'getpid', return_value=1), patch.object(foreground.os, 'open') as opened, self.assertRaises(RuntimeError):
            foreground.ForegroundLease('/unused', '0' * 64, '/unused', '/', ['muxplore']).__enter__()
        opened.assert_not_called()

    def test_replaced_state_is_rejected_before_private_mounts(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'state'
            path.write_bytes(b'muxplore')
            with patch.object(foreground, 'FILES', [path]):
                states = foreground.open_states({b'muxplore'})
            try:
                path.unlink()
                path.write_bytes(b'user-game')
                linux = unittest.mock.Mock()
                with self.assertRaisesRegex(RuntimeError, 'path changed'):
                    foreground.isolate_fields(linux, states)
                linux.mount.assert_not_called()
                self.assertEqual(path.read_bytes(), b'user-game')
            finally:
                self.close_states(states)


class ForegroundEvidence(unittest.TestCase):
    def valid(self):
        paths = ['/run/muos/system/foreground_process', '/opt/muos/config/system/foreground_process']
        original = {path: b'muxplore'.hex() for path in paths}
        rows = []
        for mode in ['normal', 'modern-only', 'legacy-only', 'body-error', 'during-registration', 'after-registration', 'foreign-value', 'path-replaced', 'busy', 'helper-failure', 'appeared-field']:
            before = dict(original)
            if mode in ['modern-only', 'appeared-field']:
                before[paths[1]] = None
            elif mode == 'legacy-only':
                before[paths[0]] = None
            elif mode == 'busy':
                before[paths[0]] = b'user-game'.hex()
            after = dict(before)
            if mode in ['foreign-value', 'path-replaced']:
                after[paths[0]] = b'another-port'.hex()
            elif mode == 'appeared-field':
                after[paths[1]] = b'another-port'.hex()
            cleanup = {'registered': mode != 'helper-failure', 'cleanup_complete': True, 'watcher_pid': 100, 'helper_exit_code': 1 if mode in ['modern-only', 'helper-failure', 'appeared-field'] else 0, 'error': 'RuntimeError: Pinned muOS helper did not complete foreground registration' if mode == 'helper-failure' else None, 'states': []}
            for index, path in enumerate(paths):
                if before[path] is None:
                    continue
                action = 'restored'
                if index == 0 and mode in ['foreign-value', 'path-replaced']:
                    action = 'preserved-foreign-value' if mode == 'foreign-value' else 'preserved-replacement'
                elif index == 1 and mode == 'helper-failure':
                    action = 'already-original'
                cleanup['states'].append({'path': path, 'device': 12, 'inode': 34 + index, 'action': action})
            code = {'normal': 0, 'body-error': 8, 'during-registration': -9, 'after-registration': -9, 'busy': 9, 'helper-failure': 9}.get(mode, 7)
            rows.append({'mode': mode, 'passed': True, 'exit_code': code, 'before': before, 'after': after, 'cleanup': None if mode == 'busy' else cleanup})
        normal = rows.pop(0)
        normal['registered'] = {path: b'x11-client.aarch64'.hex() for path in paths}
        return {'passed': True, 'errors': [], 'normal': normal, 'cases': rows}

    def test_truncated_or_inconsistent_results_cannot_pass(self):
        self.assertEqual(check_foreground_report(self.valid()), [])
        for mode in ['missing', 'duplicate', 'wrong-status', 'wrong-state', 'no-registration', 'bad-helper-status', 'no-cleanup', 'foreign-overwritten', 'replacement-overwritten', 'appeared-overwritten', 'unexpected-error', 'missing-field', 'busy-watcher', 'wrong-normal-marker']:
            report = copy.deepcopy(self.valid())
            cases = {row['mode']: row for row in report['cases']}
            if mode == 'missing':
                report = {}
            elif mode == 'duplicate':
                report['cases'][-1] = copy.deepcopy(report['cases'][0])
            elif mode == 'wrong-status':
                cases['body-error']['exit_code'] = 0
            elif mode == 'wrong-state':
                cases['after-registration']['after'] = {}
            elif mode == 'appeared-overwritten':
                cases['appeared-field']['after']['/opt/muos/config/system/foreground_process'] = b'app.sh'.hex()
            elif mode == 'no-registration':
                cases['after-registration']['cleanup']['registered'] = False
            elif mode == 'bad-helper-status':
                cases['modern-only']['cleanup']['helper_exit_code'] = 0
            elif mode == 'no-cleanup':
                cases['body-error']['cleanup']['cleanup_complete'] = False
            elif mode in ['foreign-overwritten', 'replacement-overwritten']:
                key = 'foreign-value' if mode == 'foreign-overwritten' else 'path-replaced'
                cases[key]['cleanup']['states'][0]['action'] = 'restored'
            elif mode == 'unexpected-error':
                cases['legacy-only']['cleanup']['error'] = 'unclassified failure'
            elif mode == 'missing-field':
                cases['body-error']['cleanup']['states'].pop()
            elif mode == 'busy-watcher':
                cases['busy']['cleanup'] = report['normal']['cleanup']
            else:
                report['normal']['registered'] = {}
            with self.subTest(mode=mode):
                self.assertTrue(check_foreground_report(report))
