import importlib.util
from pathlib import Path
import stat
import struct
import unittest
from unittest.mock import patch


source = Path(__file__).resolve().parents[3] / 'crates/rc-engine/handheld/framebuffer.py'
spec = importlib.util.spec_from_file_location('rerac_framebuffer', source)
framebuffer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(framebuffer)


class FramebufferLeaseTest(unittest.TestCase):
    def run_lease(self, memory, *, fail_worker):
        mode = bytearray(160)
        struct.pack_into('=7I', mode, 0, 640, 480, 640, 960, 0, 480, 32)
        fixed = bytearray(80)
        struct.pack_into('=I', fixed, 24, memory)
        struct.pack_into('=I', fixed, 48, 2560)
        original = bytes(mode)
        writes = []

        def ioctl(fd, command, data, mutate):
            self.assertEqual(fd, 7)
            self.assertTrue(mutate)
            if command == framebuffer.GET_VAR:
                data[:] = mode
            elif command == framebuffer.GET_FIX:
                data[:] = fixed
            else:
                self.assertEqual(command, framebuffer.PUT_VAR)
                writes.append(bytes(data))
                mode[:] = data

        with (patch.object(framebuffer.os, 'open', return_value=7),
              patch.object(framebuffer.os, 'fstat') as fstat,
              patch.object(framebuffer.os, 'close') as close,
              patch.object(framebuffer.fcntl, 'ioctl', side_effect=ioctl)):
            fstat.return_value.st_mode = stat.S_IFCHR
            if fail_worker:
                with self.assertRaisesRegex(RuntimeError, 'worker stopped'):
                    with framebuffer.four_buffers() as paced:
                        self.assertTrue(paced)
                        self.assertEqual(framebuffer.geometry(mode)[3:6], (1920, 0, 0))
                        raise RuntimeError('worker stopped')
            else:
                with framebuffer.four_buffers() as paced:
                    self.assertFalse(paced)
            close.assert_called_once_with(7)
        self.assertEqual(bytes(mode), original)
        return writes

    def test_worker_failure_restores_the_original_mode(self):
        writes = self.run_lease(2560 * 480 * 6, fail_worker=True)
        self.assertEqual([framebuffer.geometry(mode)[3:6] for mode in writes],
                         [(1920, 0, 0), (960, 0, 480)])

    def test_insufficient_backing_keeps_stock_mode(self):
        self.assertEqual(self.run_lease(2560 * 480 * 2, fail_worker=False), [])
