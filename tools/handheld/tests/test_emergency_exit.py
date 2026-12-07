"""External emergency exit: real disposable processes, never device access."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'crates/rc-engine/handheld'))
import launch
import weston


class EmergencyExit(unittest.TestCase):
    def test_firmware_chord_requires_release_and_both_buttons(self):
        for profile, expected in ((launch.client.MUOS_PROFILE, (312, 311)),
                                  (launch.client.MUOS_ANDROMEDA_PROFILE, (316, 315))):
            with self.subTest(profile=profile):
                keys = launch.EmergencyKeys.__new__(launch.EmergencyKeys)
                keys.fd, keys.armed = 123, False
                keys.menu, keys.start = launch.EmergencyKeys.CODES[profile]
                self.assertEqual((keys.menu, keys.start), expected)
                held = set(expected)

                def snapshot(fd, request, data, mutate):
                    self.assertEqual(fd, 123)
                    for code in held:
                        data[code // 8] |= 1 << (code % 8)

                with patch.object(launch.fcntl, 'ioctl', side_effect=snapshot):
                    self.assertFalse(keys.pressed())  # inherited launch chord
                    held.remove(keys.start)
                    self.assertFalse(keys.pressed())  # one release is insufficient
                    held.clear()
                    self.assertFalse(keys.pressed())
                    if profile == launch.client.MUOS_ANDROMEDA_PROFILE:
                        held.update((311, 312))  # R1 + L2 on Andromeda
                        self.assertFalse(keys.pressed())
                        held.clear()
                    held.add(keys.menu)
                    self.assertFalse(keys.pressed())
                    held.add(keys.start)
                    self.assertTrue(keys.pressed())

    def test_andromeda_ignores_the_hidden_raw_controller(self):
        with tempfile.TemporaryDirectory() as temp:
            devices = Path(temp)
            for event, identifiers in [('event1', ('0019', '0001', '0001')),
                                       ('event3', ('0006', '756d', '0706'))]:
                device = devices / event / 'device'
                (device / 'id').mkdir(parents=True)
                (device / 'name').write_text('muOS-Keys\n')
                for name, value in zip(('bustype', 'vendor', 'product'), identifiers):
                    (device / 'id' / name).write_text(value + '\n')
            with patch.object(launch, 'Path', return_value=devices), patch.object(launch.os, 'open', return_value=123) as opener:
                keys = launch.EmergencyKeys(launch.client.MUOS_ANDROMEDA_PROFILE)
            self.assertEqual(opener.call_args.args[0], '/dev/input/event3')
            self.assertEqual((keys.menu, keys.start), (316, 315))

    def test_frozen_game_and_its_child_die_but_unrelated_process_survives(self):
        # A disposable parent owns/reaps the entire test process tree. This
        # avoids leaving orphaned grandchildren on the host/container PID1.
        script = r'''
import json, os, signal, subprocess, sys, time
from pathlib import Path
import launch, namespaces
namespaces.Linux().prctl(36, 1)
unrelated = subprocess.Popen([sys.executable, '-c', 'import time;time.sleep(30)'], start_new_session=True)
child_code = "import os,signal,time; signal.signal(signal.SIGTERM,signal.SIG_IGN); p=os.fork(); print('ready',flush=True); time.sleep(30)"
p = subprocess.Popen([sys.executable, '-u', '-c', child_code], start_new_session=True, stdout=subprocess.PIPE)
try:
    assert p.stdout.readline().strip() == b'ready'
    os.killpg(p.pid, signal.SIGSTOP)
    keys = type('Keys', (), {'pressed': lambda self: True})()
    started = time.monotonic()
    status = launch.wait_application(p, keys, Path(sys.argv[1]))
    assert status == -signal.SIGKILL
    assert time.monotonic() - started < 2
    assert unrelated.poll() is None
    # Adopted child must also die: the supervisor killed the whole game group.
    deadline = time.monotonic() + 2
    while True:
        dead, value = os.waitpid(-p.pid, os.WNOHANG)
        if dead:
            assert os.waitstatus_to_exitcode(value) == -signal.SIGKILL
            break
        assert time.monotonic() < deadline
        time.sleep(.01)
finally:
    if p.poll() is None:
        os.killpg(p.pid, signal.SIGKILL)
    p.wait(timeout=2)
    unrelated.kill(); unrelated.wait(timeout=2)
'''
        with tempfile.TemporaryDirectory() as temp:
            env = dict(os.environ, PYTHONPATH=str(Path(launch.__file__).parent))
            run = subprocess.run([sys.executable, '-c', script, temp], env=env,
                                 capture_output=True, timeout=8)
            self.assertEqual(run.returncode, 0, run.stderr.decode())
            receipt = json.loads((Path(temp) / 'emergency-exit.json').read_text())
            self.assertEqual(receipt['requested_signal'], 'SIGKILL')

    def test_normal_exit_does_not_send_signals(self):
        with subprocess.Popen([sys.executable, '-c', 'pass'], start_new_session=True) as p:
            keys = Mock(); keys.pressed.return_value = False
            with patch.object(launch.os, 'killpg') as kill:
                self.assertEqual(launch.wait_application(p, keys, Path('/unused')), 0)
                kill.assert_not_called()

    def test_already_reaped_child_is_never_signalled(self):
        child = Mock(); child.poll.return_value = 0; child.returncode = 0
        with patch.object(launch.os, 'killpg') as kill:
            self.assertEqual(launch.kill_application(child), 0)
            kill.assert_not_called()

    def test_kill_wait_is_bounded_when_kernel_does_not_release_process(self):
        child = Mock(pid=123); child.poll.return_value = None
        child.wait.side_effect = subprocess.TimeoutExpired('dummy', 2)
        with patch.object(launch.os, 'killpg') as kill, self.assertRaises(subprocess.TimeoutExpired):
            launch.kill_application(child)
        kill.assert_called_once_with(123, signal.SIGKILL)
        child.wait.assert_called_once_with(timeout=2)

    def test_compositor_kill_also_has_bounded_wait(self):
        child = Mock(pid=123); child.poll.return_value = None
        child.wait.side_effect = subprocess.TimeoutExpired('dummy', 2)
        with patch.object(weston, 'process_table', return_value={}), patch.object(weston.os, 'killpg'), self.assertRaises(subprocess.TimeoutExpired):
            weston.stop(child, {'pid': 123, 'start': 1})
        self.assertEqual([c.kwargs for c in child.wait.call_args_list], [{'timeout': 2}, {'timeout': 2}])

    def test_emergency_timeout_keeps_cause_for_cleanup(self):
        child = Mock(pid=123, returncode=None); child.poll.return_value = None
        child.wait.side_effect = subprocess.TimeoutExpired('dummy', 2)
        keys = Mock(); keys.pressed.return_value = True; keys.requested = False
        with tempfile.TemporaryDirectory() as temp, patch.object(launch.os, 'killpg'):
            with self.assertRaises(subprocess.TimeoutExpired):
                launch.wait_application(child, keys, Path(temp))
            report = json.loads((Path(temp) / 'emergency-exit.json').read_text())
        self.assertTrue(keys.requested)
        self.assertIn('TimeoutExpired', report['error'])
        self.assertIsNone(report['exit_code'])

    def test_exit_racing_with_kill_is_not_an_error(self):
        child = Mock(pid=123); child.poll.return_value = None; child.wait.return_value = 0
        with patch.object(launch.os, 'killpg', side_effect=ProcessLookupError):
            self.assertEqual(launch.kill_application(child), 0)

    def test_guardian_reaps_detached_stopped_descendant(self):
        script = r'''
import os, signal, subprocess, sys
import launch, namespaces
namespaces.Linux().prctl(36, 1)
namespaces._owned_subreapers.add(os.getpid())
# The grandchild escapes the application's process group, but is still owned
# by the subreaper after its parent dies. It must not escape cleanup.
code = "import os,signal,time; r,w=os.pipe(); pid=os.fork();\nif pid==0:\n os.setsid(); os.write(w,b'R'); os.kill(os.getpid(),signal.SIGSTOP); time.sleep(30)\nelse:\n os.read(r,1); print('ready',flush=True); time.sleep(30)"
p = subprocess.Popen([sys.executable, '-u', '-c', code], start_new_session=True, stdout=subprocess.PIPE)
try:
    assert p.stdout.readline().strip() == b'ready'
    launch.kill_application(p)
    namespaces._cleanup_adopted()
    assert not namespaces._direct_children()
finally:
    if p.poll() is None: launch.kill_application(p)
    namespaces._cleanup_adopted()
'''
        run = subprocess.run([sys.executable, '-c', script], capture_output=True, timeout=8,
                             env=dict(os.environ, PYTHONPATH=str(Path(launch.__file__).parent)))
        self.assertEqual(run.returncode, 0, run.stderr.decode())
