"""Negative lifecycle guards; real kernel isolation is the bridge-scope lane."""

import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
import tempfile
import subprocess
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'crates/rc-engine/handheld'))
import namespaces
import weston
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from bridge import audit_logs


class NamespaceGuards(unittest.TestCase):
    def test_missing_optional_namespaces_and_scope_contract(self):
        def link(path):
            if path.endswith(('/pid', '/ipc')):
                raise FileNotFoundError(path)
            return path.rsplit('/', 1)[1] + ':[1]'
        with patch.object(namespaces.os, 'readlink', side_effect=link):
            before = namespaces.identity()
        self.assertIsNone(before['pid'])
        self.assertIsNone(before['ipc'])
        after = {**before, 'mnt': 'mnt:[2]', 'net': 'net:[2]'}
        scope = {'pid': 20, 'guardian_pid': 19, 'subreaper': True, 'mode': 'mount-net', 'before': before, 'after': after}
        self.assertTrue(namespaces.valid_scope(scope))
        for change in [{'mode': 'foreign'}, {'guardian_pid': 20}, {'pid': True}, {'subreaper': False}, {'after': before}, {'before': {'mnt': 'mnt:[1]', 'net': 'net:[1]'}}, {'after': {**after, 'pid': 'pid:[2]'}}]:
            with self.subTest(change=change):
                self.assertFalse(namespaces.valid_scope({**scope, **change}))
        with patch.object(namespaces.os, 'readlink', side_effect=FileNotFoundError):
            with self.assertRaises(FileNotFoundError):
                namespaces.identity()

    def test_subreaper_cleanup_is_rejected_outside_owned_entry(self):
        with patch.object(namespaces.os, 'kill') as kill, self.assertRaises(RuntimeError):
            namespaces._cleanup_adopted()
        kill.assert_not_called()

    def test_child_ownership_parses_commands_with_closing_parentheses(self):
        with tempfile.TemporaryDirectory() as temp:
            paths = []
            for pid, parent in [(101, 42), (102, 1)]:
                path = Path(temp) / str(pid) / 'stat'
                path.parent.mkdir()
                path.write_bytes(f'{pid} (name ) S 42 misleading'.encode() + bytes([255]) + f') S {parent} 0 0 0\n'.encode())
                paths.append(path)
            with patch.object(namespaces.Path, 'glob', return_value=paths), patch.object(namespaces.os, 'getpid', return_value=42):
                self.assertEqual(namespaces._direct_children(), [101])

    def test_existing_pid1_cannot_enter_or_cleanup_ancestor_namespace(self):
        with patch.object(namespaces.os, 'getpid', return_value=1), patch.object(namespaces, 'identity', return_value={'pid': 'pid:[123]'}), patch.object(namespaces.os, 'kill') as kill:
            with self.assertRaises(ValueError):
                namespaces.run(lambda _: 0)
            with self.assertRaises(RuntimeError):
                namespaces.cleanup_children({'pid': 'pid:[123]'})
            kill.assert_not_called()

    def test_worker_cannot_cleanup_as_ordinary_process(self):
        with patch.object(namespaces.os, 'getpid', return_value=42), patch.object(namespaces.os, 'kill') as kill:
            with self.assertRaises(RuntimeError):
                namespaces.cleanup_children({'pid': 'pid:[123]'})
            kill.assert_not_called()

    def test_readonly_tree_keeps_locked_flags_and_ignores_other_mounts(self):
        text = '1 0 0:1 / /owned/borrowed-run rw,noexec,relatime - tmpfs tmpfs rw\n2 1 0:2 / /owned/borrowed-run/nested rw,noatime - tmpfs tmpfs rw\n3 0 0:3 / /unrelated rw - ext4 x rw\n'
        linux = SimpleNamespace(mount=unittest.mock.Mock())
        with patch.object(Path, 'read_text', return_value=text):
            namespaces.readonly_tree(linux, Path('/owned/borrowed-run'))
        rows = linux.mount.call_args_list
        self.assertEqual([row.args[1] for row in rows], ['/owned/borrowed-run/nested', '/owned/borrowed-run'])
        for row in rows:
            self.assertTrue(row.kwargs['flags'] & namespaces.RDONLY)
        self.assertTrue(rows[0].kwargs['flags'] & 1024)
        self.assertTrue(rows[1].kwargs['flags'] & namespaces.NOEXEC)


class OwnedProcesses(unittest.TestCase):
    def test_subreaper_cleans_a_detached_orphan_and_preserves_sibling(self):
        source = '''import os,signal,sys
sys.path.insert(0,sys.argv[1])
import namespaces
namespaces.Linux().prctl(36,1)
namespaces._owned_subreapers.add(os.getpid())
reader,writer=os.pipe()
child=os.fork()
if child==0:
 os.close(reader)
 if os.fork()==0:
  os.setsid()
  signal.signal(signal.SIGTERM,signal.SIG_IGN)
  signal.alarm(3)
  os.write(writer,b'R')
  while True: signal.pause()
 os._exit(0)
os.close(writer)
os.waitpid(child,0)
assert os.read(reader,1)==b'R'
os.close(reader)
namespaces._cleanup_adopted()
assert not namespaces._direct_children()
print('owned orphan reaped')
'''
        sibling = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(30)'], start_new_session=True)
        try:
            result = subprocess.run([sys.executable, '-B', '-c', source, str(Path(namespaces.__file__).parent)], capture_output=True, text=True, timeout=6, start_new_session=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('owned orphan reaped', result.stdout)
            self.assertIsNone(sibling.poll())
        finally:
            sibling.terminate()
            sibling.wait(timeout=2)

    def test_parent_coordinator_and_unrelated_similar_process_are_excluded(self):
        tokens = ['--socket=wayland-rerac', '--backend=headless']
        rows = {5: {'ppid': 1, 'start': '50', 'args': ['proot', *tokens]}, 6: {'ppid': 5, 'start': '60', 'args': ['qemu-aarch64', *tokens]}, 7: {'ppid': 6, 'start': '70', 'args': ['forked-helper', *tokens]}, 3: {'ppid': 1, 'start': '30', 'args': ['unrelated', *tokens]}}
        self.assertEqual(weston.server_leader(SimpleNamespace(pid=5), rows), {'pid': 6, 'start': '60'})
        self.assertEqual(weston.server_leader(SimpleNamespace(pid=5), rows, ()), {'pid': 6, 'start': '60'})
        with self.assertRaises(RuntimeError):
            weston.server_leader(SimpleNamespace(pid=9), rows)

    def test_reused_leader_pid_is_never_signalled(self):
        child = unittest.mock.Mock(pid=42)
        child.poll.return_value = None
        child.returncode = 0
        with patch.object(weston, 'process_table', return_value={43: {'start': 'new'}}), patch.object(weston.os, 'kill') as kill:
            self.assertEqual(weston.stop(child, {'pid': 43, 'start': 'old'}), {'exit_code': 0, 'forced': False})
            kill.assert_not_called()

    def test_environment_clears_inherited_render_and_test_controls(self):
        with patch.dict(os.environ, {'RC_SAVE_DIR': '/real-card', 'RC_OMIT': 'shrubs', 'MESA_GL_VERSION_OVERRIDE': '3.2', 'LD_PRELOAD': '/foreign.so', 'DISPLAY': ':user', 'WGPU_BACKEND': 'vulkan', 'CRUSTY_LIBEGL': '/wrong', 'TZ': 'UTC'}, clear=True):
            env = weston.environment('/runtime')
        for name in ['RC_OMIT', 'MESA_GL_VERSION_OVERRIDE', 'LD_PRELOAD', 'DISPLAY', 'WGPU_BACKEND', 'CRUSTY_LIBEGL']:
            self.assertNotIn(name, env)
        self.assertEqual(env['RC_SAVE_DIR'], '0')
        self.assertEqual(env['TZ'], 'UTC')
        self.assertEqual(env['SEATD_SOCK'], '/run/seatd.sock')
        desktop = weston.environment('/runtime', shell='desktop')
        self.assertIn('desktop-shell.so=/runtime/lib_aarch64/weston/desktop-shell.so;', desktop['WESTON_MODULE_MAP'])
        self.assertNotIn('kiosk-shell.so=', desktop['WESTON_MODULE_MAP'])
        with self.assertRaises(ValueError):
            weston.environment('/runtime', shell='foreign/path')


class NoopLogAudit(unittest.TestCase):
    def test_owned_path_words_do_not_hide_real_error_messages(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            owned = '/mnt/sdcard/rerac/lab/runs/task/exec-error'
            path = root / 'weston.stdout'
            path.write_text(owned + '/runtime/library.so: no version information available\n')
            self.assertEqual(audit_logs(root, owned_root=owned)['fatal_lines'], [])
            path.write_text('ERROR: cannot load ' + owned + '/runtime/library.so\n')
            self.assertEqual(len(audit_logs(root, owned_root=owned)['fatal_lines']), 1)

    def test_glamor_fallback_and_exact_disconnect_only_after_stop(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / 'weston.stdout'
            disconnects = ['(EE) failed to read Wayland events: Connection reset by peer', '(EE) failed to read Wayland events: Broken pipe', '(EE) failed to write to XWayland fd: Broken pipe']
            for disconnect in disconnects:
                path.write_text('Failed to initialize glamor, falling back to sw\n' + weston.STOP_MARKER + '\n' + disconnect + '\n')
                result = audit_logs(root)
                self.assertEqual(result['fatal_lines'], [])
                self.assertEqual(len(result['expected_noop_lines']), 2)
            for text in [*disconnects, '(EE) failed to read Wayland events: a different error', 'Assertion failed', 'ERROR: device lost', 'shader failed to compile']:
                path.write_text(text)
                self.assertTrue(audit_logs(root)['fatal_lines'])
            (root / 'seatd.stdout').write_text(disconnect)
            path.write_text(weston.STOP_MARKER + '\n')
            self.assertTrue(audit_logs(root)['fatal_lines'])
