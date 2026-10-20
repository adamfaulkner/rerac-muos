"""Device storage invariants using synthetic mounts and temporary directories."""

from pathlib import Path
import contextlib
import io
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from device_run import check_mount, directories, run_path
import main as entry


class DeviceStorage(unittest.TestCase):
    def test_only_mounted_writable_executable_sd2_is_accepted(self):
        self.assertEqual(check_mount("/dev/mmcblk1p1 /mnt/sdcard vfat rw,noatime 0 0")["source"], "/dev/mmcblk1p1")
        for mounts in ["", "/dev/mmcblk0p6 /mnt/mmc exfat rw 0 0", "/dev/mmcblk0p6 /mnt/sdcard exfat rw 0 0", "/dev/mmcblk1p1 /mnt/sdcard vfat ro 0 0", "/dev/mmcblk1p1 /mnt/sdcard vfat rw,noexec 0 0"]:
            with self.subTest(mounts=mounts), self.assertRaises(ValueError):
                check_mount(mounts)

    def test_run_paths_are_unique_sd2_children(self):
        value = "20261017T061000Z-device-gles-0123456789ab"
        self.assertEqual(str(run_path(value)), "/mnt/sdcard/rerac/lab/runs/" + value)
        for value in ["../userdata", "/tmp/probe", "20261017T061000Z-../../escape-0123456789ab", "", "one;rm"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                run_path(value)

    def test_existing_symlink_cannot_redirect_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "outside").mkdir()
            (root / "link").symlink_to(root / "outside", target_is_directory=True)
            with self.assertRaises(ValueError):
                directories(root / "link/new")
            self.assertFalse((root / "outside/new").exists())

    def test_directories_preserve_existing_files(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "existing"
            path.write_text("preserve")
            with self.assertRaises(ValueError):
                directories(path / "child")
            self.assertEqual(path.read_text(), "preserve")


class DeviceDispatch(unittest.TestCase):
    def invoke(self, root, extra=(), failure=None):
        with patch.object(entry, "require_container"), patch.object(entry, "new_run", return_value=root), patch.object(entry, "load_profile", return_value={"id": "synthetic"}), patch.object(entry, "source_state", return_value={}), patch.object(entry.hardware_device, "gles", return_value=[], side_effect=failure) as handler, contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            status = entry.main(["device-gles", *extra])
        return status, handler

    def test_device_lane_dispatches_without_touching_hardware(self):
        for extra, diagnostic, textures in [((), False, False), (("--diagnostic-readonly",), True, False), (("--vertex-textures",), False, True)]:
            with tempfile.TemporaryDirectory() as temp, self.subTest(diagnostic=diagnostic):
                status, handler = self.invoke(Path(temp), extra)
                self.assertEqual(status, 0)
                self.assertEqual(handler.call_args.args[3:], (diagnostic, textures))
                self.assertTrue(json.loads((Path(temp) / "result.json").read_text())["passed"])

    def test_unexpected_probe_error_keeps_a_failure_result(self):
        with tempfile.TemporaryDirectory() as temp:
            status, _ = self.invoke(Path(temp), failure=RuntimeError("synthetic dispatch failure"))
            self.assertEqual(status, 1)
            self.assertFalse(json.loads((Path(temp) / "result.json").read_text())["passed"])
            self.assertIn("synthetic dispatch failure", (Path(temp) / "traceback.log").read_text())
