"""Runtime candidate and controller failure-report guards without device access."""

import copy
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'crates/rc-engine/handheld'))
import launch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import presentation


class ControllerInputs(unittest.TestCase):
    def test_only_known_performance_deadline_bookkeeping_can_be_revalidated(self):
        verdict={'passed':False,'errors':['Actual bounded game-startup request was not exercised','mount-net: Actual bounded game-startup request was not exercised']}
        caps=[presentation.PERFORMANCE_CAPABILITY]
        self.assertTrue(presentation.completed_reference(verdict,caps,[]))
        self.assertFalse(presentation.completed_reference(verdict,[],[]))
        self.assertFalse(presentation.completed_reference(verdict,caps,['actual client failed']))
        self.assertFalse(presentation.completed_reference({'passed':False,'errors':[]},caps,[]))
        self.assertFalse(presentation.completed_reference({**verdict,'errors':verdict['errors']+['guest failed']},caps,[]))

    def test_extended_deadline_is_limited_to_a_typed_memory_bounded_game(self):
        for game, deadline, accepted in [(None, 120, True), (None, 121, False), ({}, 300, True), ({}, 301, False)]:
            with tempfile.TemporaryDirectory() as temp, self.subTest(game=game, deadline=deadline):
                root = Path(temp)
                request = self.request(root)
                request['deadline'] = deadline
                if game is not None:
                    request.update(game=game, graphics=True, shell='desktop', memory_limit_bytes=600 * 1024**2, egl=request['module'], sdl=request['module'])
                # Dataset/path validation has separate negative and real ARM
                # coverage; isolate the new deadline boundary here.
                with patch.object(launch.client, 'validate_game', return_value=root):
                    if accepted:
                        self.assertEqual(launch.validate(request), root)
                    else:
                        with self.assertRaises(ValueError):launch.validate(request)

    def request(self, root):
        for name in ['runtime', 'tmp/.X11-unix', 'ipc']:
            (root / name).mkdir(parents=True)
        request = {'schema': 1, 'kind': launch.KIND, 'root': str(root), 'graphics': False, 'arguments': [], 'allowed_frontends': ['muxplore'], 'deadline': 30}
        for name in ['image', 'executable', 'seatd', 'module']:
            path = root / name
            path.write_bytes(b'synthetic ' + name.encode())
            path.chmod(0o755)
            request[name] = str(path)
            request[name + '_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        return request

    def test_bad_paths_bytes_and_unbounded_controls_fail_before_leases(self):
        for mode in ['hash', 'executable-link', 'directory-link', 'occupied-ipc', 'deadline', 'arguments', 'frontend', 'not-executable', 'graphics-type', 'shell', 'namespace', 'memory-limit']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                root = Path(temp)
                request = self.request(root)
                self.assertEqual(launch.validate(request), root)
                if mode == 'hash':
                    request['image_sha256'] = '0' * 64
                elif mode == 'executable-link':
                    path = Path(request['executable'])
                    path.rename(root / 'actual-executable')
                    path.symlink_to(root / 'actual-executable')
                elif mode == 'directory-link':
                    (root / 'ipc').rmdir()
                    (root / 'ipc').symlink_to(root / 'runtime')
                elif mode == 'occupied-ipc':
                    (root / 'ipc/unrelated').write_bytes(b'preserve')
                elif mode == 'deadline':
                    request['deadline'] = 9999
                elif mode == 'arguments':
                    request['arguments'] = ['bad\0argument']
                elif mode == 'frontend':
                    request['allowed_frontends'] = []
                elif mode == 'graphics-type':
                    request['graphics'] = 1
                elif mode == 'shell':
                    request['shell'] = '../foreign-shell'
                elif mode == 'namespace':
                    request['namespace_mode'] = 'shared-host'
                elif mode == 'memory-limit':
                    request['memory_limit_bytes'] = 900 * 1024**2
                else:
                    Path(request['executable']).chmod(0o644)
                with patch.object(launch.squashfs, 'LoopLease') as loop, patch.object(launch.foreground, 'ForegroundLease') as foreground, self.assertRaises(ValueError):
                    launch.supervise(request, root / 'request.json')
                loop.assert_not_called()
                foreground.assert_not_called()

    def test_pid1_cannot_be_the_outer_controller(self):
        with patch.object(launch.os, 'getpid', return_value=1), patch.object(launch, 'validate') as validate, self.assertRaises(RuntimeError):
            launch.supervise({}, Path('/unused'))
        validate.assert_not_called()

    def test_requested_memory_cannot_be_omitted_or_smuggled_into_worker(self):
        for request, descriptor in [({'root': '/owned', 'memory_limit_bytes': 32 * 1024**2}, None), ({'root': '/owned'}, 1234)]:
            with patch.object(launch.namespaces, 'run') as entry, self.assertRaises(ValueError):
                launch.worker(request, '/dev/loop-owned', descriptor)
            entry.assert_not_called()


class ControllerEvidence(unittest.TestCase):
    def test_game_capability_cannot_pass_without_real_game_data_cases(self):
        self.assertTrue(presentation.check_controller_report(self.valid(), require_game=True))

    def test_memory_capability_requires_actual_receipts_in_every_case(self):
        report = self.valid()
        self.assertTrue(presentation.check_controller_report(report, require_memory=True))
        self.assertEqual(presentation.check_controller_report(report), [])

    def test_old_surface_cannot_reach_transport_with_cleanup_runtime(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            surface = {'capabilities': ['x11-selection-v1']}
            runtime = {'capabilities': [presentation.X11_CAPABILITY, presentation.SURFACE_CAPABILITY, presentation.CLEANUP_CAPABILITY]}
            with patch('build.validate_candidate', return_value=surface), patch.object(presentation, 'validate', return_value=(root / 'runtime', runtime)), patch.object(presentation, 'run_logged') as transport:
                errors = presentation.device_window(root / 'run', {}, root / 'surface', root / 'runtime', lambda *args: [], probe_kind='surface')
            self.assertEqual(errors, ['Cleanup runtime requires a rebuilt surface probe with the global EGL loader; no device writes attempted'])
            transport.assert_not_called()

    def test_partition_scan_flag_preserves_readonly_autoclear_requirements(self):
        for flags in [5, 13]:
            self.assertTrue(presentation.readonly_loop_flags(flags))
        for flags in [None, True, 0, 1, 4, 8, 9, 12, 21, -1]:
            with self.subTest(flags=flags):
                self.assertFalse(presentation.readonly_loop_flags(flags))

    def valid(self):
        original = {path: b'muxplore'.hex() for path in ['/run/muos/system/foreground_process', '/opt/muos/config/system/foreground_process']}
        cases = []
        for mode, code in [('protocol', 0), ('loader', 0), ('status7', 7), ('exec-error', 1), ('kill', -9), ('deadline', 124)]:
            controller = {'passed': mode in ['protocol', 'loader'], 'exit_code': code, 'forced': False, 'runtime_clean': True, 'application_exit_code': {'protocol': 0, 'loader': 0, 'status7': 7, 'exec-error': None, 'deadline': -15}.get(mode), 'error': 'expected failure' if mode in ['exec-error', 'deadline'] else None, 'timed_out': mode == 'deadline'}
            cases.append({'mode': mode, 'passed': True, 'exit_code': code, 'before': original, 'after': original, 'controller': None if mode == 'kill' else controller, 'reaped': {'123': 0}, 'loop': {'released': True, 'error': None, 'owned_when_closing': True, 'observed_flags': 5}, 'foreground': {'registered': True, 'helper_exit_code': 0, 'cleanup_complete': True, 'error': None, 'states': [{'path': path, 'action': 'restored'} for path in original]}})
        repeats = [dict(copy.deepcopy(cases[-1]), directory='deadline-repeat-' + str(index)) for index in [1, 2]]
        return {'passed': True, 'errors': [], 'cases': cases, 'deadline_repeats': repeats}

    def test_incomplete_coverage_wrong_status_and_missing_cleanup_cannot_pass(self):
        self.assertEqual(presentation.check_controller_report(self.valid()), [])
        for mode in ['missing', 'duplicate', 'status', 'foreground', 'loop', 'orphan', 'false-success', 'timeout', 'app-status', 'runtime-clean', 'repeat-omitted', 'repeat-forced']:
            report = copy.deepcopy(self.valid())
            cases = {row['mode']: row for row in report['cases']}
            if mode == 'missing':
                report = {}
            elif mode == 'duplicate':
                report['cases'][-1] = copy.deepcopy(report['cases'][0])
            elif mode == 'status':
                cases['status7']['exit_code'] = 0
            elif mode == 'foreground':
                cases['protocol']['foreground']['states'][0]['action'] = 'preserved-foreign-value'
            elif mode == 'loop':
                cases['loader']['loop']['released'] = False
            elif mode == 'orphan':
                cases['kill']['reaped'] = {}
            elif mode == 'false-success':
                cases['exec-error']['controller']['passed'] = True
            elif mode == 'timeout':
                cases['deadline']['controller']['timed_out'] = False
            elif mode == 'app-status':
                cases['status7']['controller']['application_exit_code'] = 0
            elif mode == 'repeat-omitted':
                report['deadline_repeats'].pop()
            elif mode == 'repeat-forced':
                report['deadline_repeats'][0]['controller']['forced'] = True
            else:
                cases['protocol']['controller']['runtime_clean'] = False
            with self.subTest(mode=mode):
                self.assertTrue(presentation.check_controller_report(report))

    def test_new_runtime_must_prove_both_shell_modes_without_invalidating_old_evidence(self):
        report = self.valid()
        self.assertTrue(presentation.check_controller_report(report, require_surface=True))
        for row in [*report['cases'], *report['deadline_repeats']]:
            row['shell'] = 'desktop' if row['mode'] == 'protocol' else 'kiosk'
        self.assertEqual(presentation.check_controller_report(report, require_surface=True), [])
        report['cases'][0]['shell'] = 'kiosk'
        self.assertTrue(presentation.check_controller_report(report, require_surface=True))

    def test_mount_network_capability_requires_both_complete_lifecycle_routes(self):
        report = self.valid()
        report['mount_net'] = copy.deepcopy(report)
        before = {name: name + ':[1]' for name in ['mnt', 'net', 'pid', 'ipc']}
        for group, mode in [(report, 'pid'), (report['mount_net'], 'mount-net')]:
            for row in [*group['cases'], *group['deadline_repeats']]:
                changed = ['mnt', 'net', 'pid', 'ipc'] if mode == 'pid' else ['mnt', 'net']
                row['namespace'] = {'mode': mode, 'pid': 1 if mode == 'pid' else 20, 'guardian_pid': 19, 'subreaper': mode == 'mount-net', 'before': before, 'after': {name: name + (':[2]' if name in changed else ':[1]') for name in before}}
                row['shell'] = 'desktop' if row['mode'] == 'protocol' else 'kiosk'
                if mode == 'mount-net' and 'directory' in row:
                    row['directory'] = 'mount-net-' + row['directory']
        self.assertEqual(presentation.check_controller_report(report, require_surface=True, require_mount_net=True), [])
        for change in ['missing-route', 'missing-case', 'not-subreaper', 'wrong-namespace', 'leaked-loop', 'no-orphan-reaping']:
            bad = copy.deepcopy(report)
            alternate = bad['mount_net']
            if change == 'missing-route':
                del bad['mount_net']
            elif change == 'missing-case':
                alternate['cases'].pop()
            elif change == 'not-subreaper':
                alternate['cases'][0]['namespace']['subreaper'] = False
            elif change == 'wrong-namespace':
                alternate['cases'][0]['namespace']['after']['mnt'] = before['mnt']
            elif change == 'leaked-loop':
                alternate['cases'][0]['loop']['released'] = False
            else:
                next(row for row in alternate['cases'] if row['mode'] == 'kill')['reaped'] = {}
            with self.subTest(change=change):
                self.assertTrue(presentation.check_controller_report(bad, require_surface=True, require_mount_net=True))
