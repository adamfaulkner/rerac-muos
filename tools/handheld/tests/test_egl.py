"""EGL evidence/negative controls, independent of a GPU or device connection."""

import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import egl
import main as entry


class EGLEvidence(unittest.TestCase):
    def valid_report(self):
        return {'schema': 1, 'kind': egl.REPORT_KIND, 'passed': True, 'width': 640, 'height': 480, 'swaps': 16, 'swap_interval': 1, 'min_swap_interval': 0, 'max_swap_interval': 1, 'readback_pixels': 307200, 'triangle_pixels': 86400, 'readback_phase': 15, 'clean_teardown': True, 'physical_scanout_verified': False, 'render_buffer': 'back-buffer', 'thread_handoffs': 2, 'worker_swaps': 1, 'shared_texture_pixels_verified': True, 'readback_scope': 'window back buffer before final successful swap; bottom-left RGBA8', 'version': 'OpenGL ES 3.2 synthetic', 'gl_vendor': 'synthetic', 'renderer': 'synthetic'}

    def pixels(self):
        # Center/radius row form, separate from both C edge functions and the
        # verifier's left/right intersection form.
        return b''.join(bytes((0, 255, 0, 255) if 60 <= y < 420 and abs(x + 0.5 - 320) < (420 - y - 0.5) * 2 / 3 else (0, 0, 255, 255)) for y in range(480) for x in range(640))

    def test_complete_contract_and_incomplete_or_wrong_contexts(self):
        self.assertEqual(egl.check_report(self.valid_report()), [])
        for name, value in [('thread_handoffs', 0), ('shared_texture_pixels_verified', False), ('passed', False), ('width', 320), ('swaps', 0), ('readback_pixels', 1), ('triangle_pixels', 0), ('readback_phase', 0), ('clean_teardown', False), ('physical_scanout_verified', True), ('render_buffer', 'single-buffer'), ('version', '4.6 synthetic desktop GL'), ('gl_vendor', ''), ('renderer', ''), ('min_swap_interval', 2), ('max_swap_interval', 0)]:
            with self.subTest(name=name):
                report = self.valid_report()
                report[name] = value
                self.assertTrue(egl.check_report(report))
        self.assertTrue(egl.check_report({}))
        report = self.valid_report()
        report.pop('worker_swaps')
        self.assertTrue(egl.check_report(report))
        report['worker_swaps'] = 0
        self.assertTrue(egl.check_report(report))

    def test_raw_oracle_and_exclusive_png_are_independent_of_report(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / 'egl-readback.rgba'
            path.write_bytes(self.pixels())
            self.assertEqual(egl.readback(root), [])
            image = root / 'egl-readback.png'
            original = image.read_bytes()
            with Image.open(image) as decoded:
                self.assertEqual(decoded.size, (640, 480))
                self.assertEqual(decoded.getpixel((320, 240)), (0, 255, 0, 255))
                self.assertEqual(decoded.getpixel((0, 0)), (0, 0, 255, 255))
            path.write_bytes(bytes(640 * 480 * 4))
            with self.assertRaises(FileExistsError):
                egl.readback(root)
            self.assertEqual(image.read_bytes(), original)

    def test_missing_partial_and_corrupted_pixels_are_rejected(self):
        for mode in ['missing', 'partial', 'one-pixel']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                root = Path(temp)
                if mode == 'partial':
                    (root / 'egl-readback.rgba').write_bytes(b'incomplete')
                elif mode == 'one-pixel':
                    data = bytearray(self.pixels())
                    data[0] = 255
                    (root / 'egl-readback.rgba').write_bytes(data)
                self.assertTrue(egl.readback(root))

    def test_only_the_intentional_client_shader_error_is_classified(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'client.log').write_text('EGL probe shader compilation failed: 0:2(1): error: syntax error\n')
            self.assertTrue(egl.audit_logs(root)['error_lines'])
            self.assertEqual(egl.audit_logs(root, True)['error_lines'], [])
            for name, text in [('client.log', 'device lost'), ('x11.log', 'EGL probe shader compilation failed: server failure'), ('weston.log', 'failed to initialize allocator')]:
                with self.subTest(name=name):
                    for path in root.glob('*.log'):
                        path.unlink()
                    (root / name).write_text(text)
                    self.assertTrue(egl.audit_logs(root, True)['error_lines'])

    def test_native_positive_and_fault_dispatch_are_distinct(self):
        for lane, software, fault in [('egl-native', False, False), ('egl-native', True, False), ('egl-fault', False, True), ('egl-fault', True, True)]:
            with tempfile.TemporaryDirectory() as temp, self.subTest(lane=lane, software=software):
                root = Path(temp)
                with patch.object(entry, 'require_container'), patch.object(entry, 'new_run', return_value=root), patch.object(entry, 'load_profile', return_value={}), patch.object(entry, 'source_state', return_value={}), patch.object(entry.egl, 'native', return_value=[]) as native, contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(entry.main([lane, *(['--software'] if software else [])]), 0)
                self.assertEqual(native.call_args.kwargs, {'software': software, 'fault': fault})
