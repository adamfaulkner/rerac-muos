"""Memory lease validation/failure guards; real limits and OOM are ARM VM cases."""

import json
import errno
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'crates/rc-engine/handheld'))
import memory
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import memory_vm
import memory_device


class MemoryContract(unittest.TestCase):
    def test_only_initial_unlimited_root_registration_can_differ(self):
        self.assertTrue(memory_vm.caller_preserved('', '1:memory:/\n'))
        self.assertTrue(memory_vm.caller_preserved('2:cpu:/existing\n', '1:memory:/\n2:cpu:/existing\n'))
        for before, after in [('', '1:memory:/foreign\n'), ('1:memory:/\n', '1:memory:/foreign\n'),
                              ('2:cpu:/existing\n', '1:memory:/\n2:cpu:/changed\n'),
                              ('', '1:memory,cpu:/\n'), ('1:memory:/parent\n', '')]:
            self.assertFalse(memory_vm.caller_preserved(before, after))

    def test_normal_unmount_retries_only_busy_and_keeps_a_deadline(self):
        linux = SimpleNamespace(unmount=unittest.mock.Mock(side_effect=[OSError(errno.EBUSY, 'busy'), None]))
        with patch.object(memory.time, 'monotonic', return_value=0), patch.object(memory.time, 'sleep'):
            memory.unmount_when_idle(linux, '/owned/controller', 1)
        self.assertEqual(linux.unmount.call_count, 2)
        for error in [OSError(errno.EPERM, 'denied'), OSError(errno.EBUSY, 'still busy')]:
            linux.unmount.reset_mock(side_effect=True)
            linux.unmount.side_effect = error
            with patch.object(memory.time, 'monotonic', return_value=2), self.assertRaises(OSError):
                memory.unmount_when_idle(linux, '/owned/controller', 1)
            self.assertEqual(linux.unmount.call_count, 1)

    def test_memory_scope_needs_complete_real_receipts(self):
        for report in [{}, {'passed': True, 'errors': [], 'cases': []},
                       {'passed': True, 'errors': [], 'cases': [{'route': route, 'mode': mode, 'passed': True} for route in memory_vm.ROUTES for mode in memory_vm.MODES]}]:
            self.assertTrue(memory_vm.check_report(report))

    def test_physical_probe_rejects_failed_vm_before_transport_or_device_writes(self):
        for passed in [False, True]:
            with tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                reference = root / 'work' / 'handheld' / 'reference'
                (reference / 'owned').mkdir(parents=True)
                (reference / 'profile.json').write_text('{}')
                (reference / 'result.json').write_text(json.dumps({'passed': passed}))
                (reference / 'owned/memory-scope.json').write_text(json.dumps({'passed': True, 'errors': [], 'cases': []}))
                with patch('common.REPO', root), patch.object(memory_device.subprocess, 'Popen') as transport, self.assertRaises(ValueError):
                    memory_device.device(root / 'run', {}, reference, lambda *args: [])
                transport.assert_not_called()

    def valid(self):
        return {'limit_in_bytes': 32 * memory.MIB, 'memsw.limit_in_bytes': 32 * memory.MIB,
                'swappiness': 0, 'move_charge_at_immigrate': 0, 'oom_control': {'oom_kill_disable': '0'}}

    def test_limit_is_bounded_page_aligned_and_not_boolean(self):
        for value in [16 * memory.MIB, 32 * memory.MIB, 600 * memory.MIB, 650 * memory.MIB]:
            self.assertTrue(memory.valid_limit(value))
        for value in [None, True, False, 0, -1, 15 * memory.MIB, 651 * memory.MIB, 32 * memory.MIB + 1, '33554432']:
            self.assertFalse(memory.valid_limit(value))

    def test_v1_membership_preserves_parent_and_rejects_escaped_paths(self):
        self.assertEqual(memory.membership('4:cpu,cpuacct:/outside\n5:memory:/parent/leaf\n'), '/parent/leaf')
        self.assertIsNone(memory.membership('0::/\n'))
        for path in ['relative', '/parent/../outside', '/parent//leaf', '/parent/leaf/']:
            with self.subTest(path=path), self.assertRaises(ValueError):
                memory.membership('5:memory:' + path)

    def test_kernel_readback_must_match_every_required_control(self):
        good = self.valid()
        memory.check_controls(good, 32 * memory.MIB)
        for name, bad in [('limit_in_bytes', 64 * memory.MIB), ('memsw.limit_in_bytes', 64 * memory.MIB),
                          ('swappiness', 60), ('move_charge_at_immigrate', 1), ('oom_control', {'oom_kill_disable': '1'})]:
            changed = {**good, name: bad}
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                memory.check_controls(changed, 32 * memory.MIB)

    def test_join_writes_only_current_pid_and_closes_descriptor(self):
        with tempfile.TemporaryDirectory() as temp:
            fd = os.open(temp, os.O_RDONLY | os.O_DIRECTORY)
            lease = {'directory_identity': {'inode': 12, 'device': 34}, 'limit_bytes': 32 * memory.MIB,
                     'parent_path': '/parent', 'group_path': '/parent/owned'}
            with patch.object(memory, 'descriptor_identity', return_value=lease['directory_identity']), patch.object(memory, 'controls', return_value=self.valid()), patch.object(memory.Path, 'read_text', side_effect=['1:memory:/parent\n', '1:memory:/parent/owned\n']), patch.object(memory, 'write_control') as write:
                result = memory.join_current_process(fd, lease)
            self.assertEqual(result['pid'], os.getpid())
            write.assert_called_once_with(fd, 'cgroup.procs', os.getpid())
            with self.assertRaises(OSError):
                os.fstat(fd)

    def test_wrong_descriptor_or_parent_never_moves_a_process(self):
        for mode in ['identity', 'controls', 'parent']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                fd = os.open(temp, os.O_RDONLY | os.O_DIRECTORY)
                identity = {'inode': 12, 'device': 34}
                lease = {'directory_identity': identity, 'limit_bytes': 32 * memory.MIB,
                         'parent_path': '/parent', 'group_path': '/parent/owned'}
                actual = {} if mode == 'identity' else identity
                values = {} if mode == 'controls' else self.valid()
                with patch.object(memory, 'descriptor_identity', return_value=actual), patch.object(memory, 'controls', return_value=values), patch.object(memory.Path, 'read_text', return_value='1:memory:/foreign\n'), patch.object(memory, 'write_control') as write, self.assertRaises((ValueError, RuntimeError)):
                    memory.join_current_process(fd, lease)
                write.assert_not_called()
                with self.assertRaises(OSError):
                    os.fstat(fd)

    def test_regular_filesystem_descriptor_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            fd = os.open(temp, os.O_RDONLY | os.O_DIRECTORY)
            try:
                with self.assertRaises(ValueError):
                    memory.descriptor_identity(fd)
            finally:
                os.close(fd)

    def test_fork_failure_closes_all_prepared_descriptors(self):
        with tempfile.TemporaryDirectory() as temp:
            before = len(list(Path('/proc/self/fd').iterdir()))
            with patch.object(memory.os, 'fork', side_effect=OSError('synthetic fork failure')), self.assertRaises(OSError):
                memory.MemoryLease(Path(temp), 32 * memory.MIB).__enter__()
            self.assertEqual(len(list(Path('/proc/self/fd').iterdir())), before)

    def test_watcher_never_removes_an_existing_empty_group(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            ipc = root / 'ipc'
            ipc.mkdir()
            existing = ipc / 'controller/owned'

            class FakeLinux:
                libc = SimpleNamespace(unshare=lambda _: 0)
                @staticmethod
                def checked(value, _):
                    assert value == 0
                @staticmethod
                def mount(source, target, filesystem=None, flags=0, data=None):
                    if filesystem == 'cgroup':
                        existing.mkdir()
                @staticmethod
                def unmount(_):
                    pass

            class Channel:
                def send(self, _):
                    pass
                def close(self):
                    pass

            original = Path.read_text
            def read(path, *args, **kwargs):
                if str(path) == '/proc/sys/vm/panic_on_oom':
                    return '0\n'
                if str(path) == '/proc/self/cgroup':
                    return '1:memory:/\n'
                return original(path, *args, **kwargs)

            reader, writer = os.pipe()
            output = root / 'cleanup.json'
            output_fd = os.open(output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            try:
                with patch.object(memory, 'Linux', FakeLinux), patch.object(memory.os, 'setsid'), patch.object(memory.signal, 'signal'), patch.object(memory.Path, 'read_text', read), patch.object(memory.os, '_exit', side_effect=SystemExit), self.assertRaises(SystemExit):
                    memory.watch(reader, Channel(), output_fd, ipc, 'owned', 32 * memory.MIB)
            finally:
                os.close(writer)
            self.assertTrue(existing.is_dir())
            result = json.loads(output.read_text())
            self.assertFalse(result['released'])
            self.assertFalse(result['group_removed'])
            self.assertIn('FileExistsError', result['error'])
