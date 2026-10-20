"""Surface result contracts with synthetic evidence; no GPU/device claims."""

import contextlib
import copy
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import main as entry
from surface import check_report, readbacks


class SurfaceEvidence(unittest.TestCase):
    def valid_report(self):
        return {"schema": 1, "kind": "rerac-winit-wgpu-surface-probe", "passed": True,
                "backend": "Gl", "window_system": "Wayland", "driver_info": "OpenGL ES 3.2 synthetic", "present_mode": "Fifo",
                "supported_present_modes": ["Fifo"], "requested_storage_buffers": 0,
                "format": "Bgra8UnormSrgb", "supported_formats": ["Bgra8UnormSrgb"],
                "stages": [{"size": size, "presents": 16, "exact_readback_pixels": 4096} for size in [[640, 480], [320, 240], [640, 480]]]}

    def test_complete_report_covers_every_stage(self):
        self.assertEqual(check_report(self.valid_report()), [])
        self.assertTrue(check_report(self.valid_report(), window_system='X11'))
        report = {**self.valid_report(), 'window_system': 'X11'}
        self.assertEqual(check_report(report, window_system='X11'), [])
        self.assertTrue(check_report({**report, 'window_system': 'unknown'}))

    def test_wrong_context_limits_or_surface_modes_fail(self):
        valid = self.valid_report()
        for field, value in [("backend", "Vulkan"), ("driver_info", "4.6 synthetic desktop GL"), ("requested_storage_buffers", 8), ("present_mode", "Immediate"), ("supported_present_modes", []), ("format", "Rgba8Unorm"), ("supported_formats", [])]:
            with self.subTest(field=field):
                report = copy.deepcopy(valid)
                report[field] = value
                self.assertTrue(check_report(report))

    def test_zero_presents_bad_readback_and_missing_resize_fail(self):
        for stage, field, value in [(0, "presents", 0), (1, "size", [640, 480]), (2, "exact_readback_pixels", 4095)]:
            with self.subTest(stage=stage, field=field):
                report = self.valid_report()
                report["stages"][stage][field] = value
                self.assertTrue(check_report(report))
        for report in [{}, {**self.valid_report(), "passed": False}, {**self.valid_report(), "stages": []}]:
            self.assertTrue(check_report(report))

    def test_missing_and_corrupt_gpu_bytes_fail(self):
        with tempfile.TemporaryDirectory() as temp:
            self.assertEqual(len(readbacks(Path(temp))), 3)
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for stage in range(3):
                (root / f"surface-readback-{stage}.rgba").write_bytes(b"\x00" * (64 * 64 * 4))
            self.assertEqual(len(readbacks(root)), 3)
            png = root / "surface-readback-0.png"
            before = png.read_bytes()
            (root / "surface-readback-0.rgba").write_bytes(bytes([123]) * (64 * 64 * 4))
            with self.assertRaises(FileExistsError):
                readbacks(root)
            self.assertEqual(png.read_bytes(), before)

    def test_software_selection_dispatch_and_lane_guard(self):
        for extra, software, x11 in [((), False, False), (("--software",), True, False), (("--x11",), False, True), (("--x11", "--software"), True, True)]:
            with tempfile.TemporaryDirectory() as temp, self.subTest(extra=extra):
                with patch.object(entry, "require_container"), patch.object(entry, "new_run", return_value=Path(temp)), patch.object(entry, "load_profile", return_value={}), patch.object(entry, "source_state", return_value={}), patch.object(entry.surface, "native", return_value=[]) as handler, contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(entry.main(["surface-native", *extra]), 0)
                self.assertEqual(handler.call_args.kwargs, {"software": software, 'x11': x11})
        with patch.object(entry, "new_run") as create, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                entry.main(["device-platform", "--software"])
            create.assert_not_called()
            with self.assertRaises(SystemExit):
                entry.main(["device-platform", "--x11"])
            create.assert_not_called()
