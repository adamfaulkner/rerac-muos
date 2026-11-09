"""Native application queue ownership and rollback, without touching firmware."""

import ast
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import muos_app_run as app
import muos_app


class NativeAppQueue(unittest.TestCase):
    def test_exit_json_waits_for_complete_write_without_masking_bad_reports(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'native-app-exit.json'
            expected = {'exit_code': 0, 'error': None, 'forced': False}
            path.write_text('{"exit_code":')
            with patch.object(app.time, 'sleep', side_effect=lambda _: path.write_text(json.dumps(expected))) as sleep:
                self.assertEqual(app.wait_for_complete_json(path, app.time.monotonic() + 5), expected)
            sleep.assert_called_once()
            path.write_text('')
            fragments = iter(['{"exit_code":', json.dumps(expected)])
            with patch.object(app.time, 'sleep', side_effect=lambda _: path.write_text(next(fragments))) as sleep:
                self.assertEqual(app.wait_for_complete_json(path, app.time.monotonic() + 5), expected)
            self.assertEqual(sleep.call_count, 2)
            path.write_text('{')
            with self.assertRaises(json.JSONDecodeError):
                app.wait_for_complete_json(path, app.time.monotonic() + 5, partial_grace=0)
            with patch.object(app.time, 'monotonic', side_effect=[0, 2.1]), \
                    patch.object(app.time, 'sleep', side_effect=lambda _: path.unlink()):
                with self.assertRaises(json.JSONDecodeError):
                    app.wait_for_complete_json(path, 10)
            path.write_text('{')
            with patch.object(app.time, 'monotonic', side_effect=[0, 1]), patch.object(app.time, 'sleep'):
                with self.assertRaises(json.JSONDecodeError):
                    app.wait_for_complete_json(path, .5)
            path.unlink()
            with self.assertRaises(TimeoutError):
                app.wait_for_complete_json(path, app.time.monotonic() - 1)

    def test_native_ownership_audit_preserves_game_failure_and_rejects_bad_handoffs(self):
        framework = {'pid': 10, 'start': '20', 'argv': ['/bin/sh', '/opt/muos/script/mux/frontend.sh']}
        reports = {
            'native-handoff': {'passed': True, 'error': None, 'framework': framework,
                'frontend_before': {'pid': 11}, 'frontend_after': [{'pid': 13, 'parent': 10, 'state': 'S'}],
                'screensaver_before_hex': '30', 'screensaver_after_hex': '30'},
            'native-app-entered': {'parent': copy.deepcopy(framework), 'frontend_processes': [], 'foreground': 'rerac-launcher'},
            'native-app-exit': {'exit_code': 137, 'error': None, 'forced': False},
            'controller-result': {'exit_code': 137},
        }
        for mode in ['game-failure', 'wrong-parent', 'live-ui', 'old-menu', 'wrong-menu-parent', 'stopped-menu', 'io-only-menu', 'preference-changed', 'status-lost', 'forced']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                values = copy.deepcopy(reports)
                if mode == 'wrong-parent':values['native-app-entered']['parent']['pid'] = 99
                elif mode == 'live-ui':values['native-app-entered']['frontend_processes'] = [11]
                elif mode == 'old-menu':values['native-handoff']['frontend_after'][0]['pid'] = 11
                elif mode == 'wrong-menu-parent':values['native-handoff']['frontend_after'][0]['parent'] = 99
                elif mode == 'stopped-menu':values['native-handoff']['frontend_after'][0]['state'] = 'T'
                elif mode == 'io-only-menu':values['native-handoff']['frontend_after'][0]['state'] = 'D'
                elif mode == 'preference-changed':values['native-handoff']['screensaver_after_hex'] = '3930'
                elif mode == 'status-lost':values['native-app-exit']['exit_code'] = 0
                elif mode == 'forced':values['native-app-exit']['forced'] = True
                root = Path(temp)
                for name, value in values.items():
                    (root / (name + '.json')).write_text(json.dumps(value))
                self.assertEqual(bool(muos_app.check_handoff(root)), mode != 'game-failure')

    def test_graphics_preserves_ready_menu_observation_across_later_io_wait(self):
        framework = {'pid': 10, 'start': '20', 'argv': ['/bin/sh', app.FRAMEWORK]}
        old = {'pid': 11, 'parent': 10, 'start': '21', 'exe': str(app.FRONTEND), 'state': 'S'}
        ready = {'pid': 13, 'parent': 10, 'start': '25', 'exe': str(app.FRONTEND), 'state': 'S'}
        waiting = {**ready, 'state': 'D'}
        for menu_ready in [True, False]:
            with tempfile.TemporaryDirectory() as temp, self.subTest(menu_ready=menu_ready):
                root = Path(temp)
                foreground, saver = root / 'foreground', root / 'saver'
                foreground.write_text('muxfrontend')
                saver.write_bytes(b'0')
                def path(value):
                    return {'/opt/muos/config/system/foreground_process': foreground,
                            '/opt/muos/config/settings/power/screensaver': saver}.get(str(value), Path(value))
                def record(name, value):
                    with name.open('x') as output:
                        json.dump(value, output)
                record(root / 'native-app-exit.json', {'exit_code': 0, 'error': None, 'forced': False})
                record(root / 'controller-result.json', {'exit_code': 0})
                record(root / 'native-app-entered.json', {'parent': framework, 'frontend_processes': [], 'foreground': 'rerac-launcher'})
                with patch.object(app, 'Path', side_effect=path), \
                        patch.multiple(app, APP=root / 'app', ROM=root / 'rom', ACK=root / 'ack'), \
                        patch.object(app, 'frontends', side_effect=[[old], [ready if menu_ready else waiting], [waiting]]), \
                        patch.object(app, 'process', side_effect=[framework, old]), \
                        patch.object(app, 'queue', return_value={}), \
                        patch.object(app, 'acknowledge', return_value={}), \
                        patch.object(app, 'rollback'), patch.object(app.os, 'kill'), \
                        patch.object(app.time, 'monotonic', side_effect=[0, 0, 0, 16]):
                    status, error = app.graphics({'native_handoff': {}}, root, {'deadline': 1}, root / 'runtime', {'frontend': old}, {'json_file': record})
                report = json.loads((root / 'native-handoff.json').read_text())
                self.assertEqual(report['frontend_final_observation'], [waiting])
                self.assertEqual(report['frontend_after'], [ready if menu_ready else waiting])
                self.assertEqual(report['passed'], menu_ready)
                self.assertEqual(status, 0)
                self.assertEqual(error is None, menu_ready)
                self.assertEqual(muos_app.check_handoff(root) == [], menu_ready)

    def test_real_controller_status_is_preserved_and_timeout_reaps_owned_child(self):
        for code, timeout in [(7, 5), (0, .1)]:
            with tempfile.TemporaryDirectory() as temp, self.subTest(code=code):
                root = Path(temp)
                controller = root / 'controller.py'
                controller.write_text('import time\n' + ('time.sleep(30)\n' if timeout < 1 else '') + 'raise SystemExit(' + str(code) + ')\n')
                result = app.control(root, str(controller), timeout)
                self.assertEqual(result, 124 if timeout < 1 else code)
                receipt = json.loads((root / 'native-app-exit.json').read_text())
                self.assertFalse(receipt['forced'])
                process = json.loads((root / 'controller-process.json').read_text())
                self.assertFalse((Path('/proc') / str(process['pid'])).exists())

    def test_required_quit_ack_is_exclusive_and_preserves_an_existing_marker(self):
        with tempfile.TemporaryDirectory() as temp:
            marker = Path(temp) / 'safe_quit'
            result = app.acknowledge(marker)
            self.assertEqual(marker.read_bytes(), b'')
            self.assertEqual(marker.stat().st_ino, result['inode'])
            with self.assertRaises(FileExistsError):
                app.acknowledge(marker)
            self.assertEqual(marker.stat().st_ino, result['inode'])

    def setup_paths(self, directory):
        root = Path(directory)
        paths = {name: root / name for name in ['act', 'app', 'rom']}
        paths['act'].write_bytes(b'power\n')
        return paths

    def test_native_queue_and_rollback_restore_exact_action_inode_and_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = self.setup_paths(temp)
            before = paths['act'].stat().st_ino
            state = app.queue(Path(temp) / 'owned-run', **paths)
            self.assertEqual(paths['app'].read_text(), str(Path(temp) / 'owned-run') + '\n')
            self.assertEqual(paths['act'].read_bytes(), b'app\n')
            self.assertTrue(app.rollback(state, act=paths['act'], app=paths['app']))
            self.assertEqual(paths['act'].stat().st_ino, before)
            self.assertEqual(paths['act'].read_bytes(), b'power\n')
            self.assertFalse(paths['app'].exists())

    def test_pending_app_content_and_link_are_preserved_before_any_write(self):
        for name, linked in [('app', False), ('rom', False), ('app', True)]:
            with tempfile.TemporaryDirectory() as temp, self.subTest(name=name, linked=linked):
                paths = self.setup_paths(temp)
                if linked:
                    paths[name].symlink_to(Path(temp) / 'absent')
                else:
                    paths[name].write_bytes(b'foreign request')
                with self.assertRaises(ValueError):
                    app.queue(Path(temp) / 'owned-run', **paths)
                self.assertEqual(paths['act'].read_bytes(), b'power\n')

    def test_io_failure_rolls_back_our_queued_request_and_action(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = self.setup_paths(temp)
            with patch.object(app.os, 'fsync', side_effect=[None, OSError('injected failure'), None]), self.assertRaises(OSError):
                app.queue(Path(temp) / 'owned-run', **paths)
            self.assertEqual(paths['act'].read_bytes(), b'power\n')
            self.assertFalse(paths['app'].exists())

    def test_foreign_replacement_is_never_removed_or_rolled_back(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = self.setup_paths(temp)
            state = app.queue(Path(temp) / 'owned-run', **paths)
            replacement = Path(temp) / 'replacement'
            replacement.write_text('foreign app\n')
            replacement.replace(paths['app'])
            self.assertFalse(app.rollback(state, act=paths['act'], app=paths['app']))
            self.assertEqual(paths['app'].read_text(), 'foreign app\n')
            self.assertEqual(paths['act'].read_bytes(), b'app\n')

    def test_consumed_queue_does_not_restore_a_completed_native_action(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = self.setup_paths(temp)
            state = app.queue(Path(temp) / 'owned-run', **paths)
            paths['app'].unlink()
            paths['act'].write_bytes(b'appmenu\n')
            self.assertFalse(app.rollback(state, act=paths['act'], app=paths['app']))
            self.assertEqual(paths['act'].read_bytes(), b'appmenu\n')

    def test_symlink_and_busy_action_fail_before_queue_creation(self):
        for mode in ['link', 'busy']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                paths = self.setup_paths(temp)
                if mode == 'link':
                    paths['act'].rename(Path(temp) / 'real')
                    paths['act'].symlink_to(Path(temp) / 'real')
                else:
                    paths['act'].write_bytes(b'shutdown\n')
                with self.assertRaises((OSError, ValueError)):
                    app.queue(Path(temp) / 'owned-run', **paths)
                self.assertFalse(paths['app'].exists())

    def test_firmware_drift_fails_before_frontend_selection_or_device_writes(self):
        helpers = {'verify_device': lambda *_: ({}, {}), 'digest': lambda *_: 'changed'}
        with patch.object(app, 'frontends') as frontends, self.assertRaisesRegex(ValueError, 'input changed'):
            app.execute({'handoff_files': {'/pinned-input': 'expected'}}, lambda: {}, helpers)
        frontends.assert_not_called()

    def test_probe_source_and_real_process_argv_preserve_nul_separation(self):
        ast.parse(app.APP_SOURCE)
        current = app.process(os.getpid())
        self.assertEqual(current['argv'], [x.decode() for x in Path('/proc/self/cmdline').read_bytes().split(b'\0') if x])
        self.assertEqual(current['parent'], os.getppid())
