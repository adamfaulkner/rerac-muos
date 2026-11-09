"""Lab runs reuse their recorded provenance without rescanning inputs."""

from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import cpu


class LabProvenance(unittest.TestCase):
    def test_reuses_pins_without_hashing_or_walking(self):
        profile = {"pins": {
            "runtime_rootfs": {"path": "runtime-receipt.json"},
            "development_sysroot": {"path": "sysroot-receipt.json"},
        }}
        with patch.object(Path, "is_file", return_value=True), \
             patch.object(Path, "is_dir", return_value=True), \
             patch.object(cpu, "sha256", side_effect=AssertionError("unexpected hash")), \
             patch("os.walk", side_effect=AssertionError("unexpected filesystem walk")):
            cpu.validate_lab(profile)

    def test_missing_provenance_or_mount_fails(self):
        with self.assertRaisesRegex(ValueError, "Missing recorded lab provenance"):
            cpu.validate_lab({"pins": {}})
        profile = {"pins": {
            "runtime_rootfs": {"path": "runtime-receipt.json"},
            "development_sysroot": {"path": "sysroot-receipt.json"},
        }}
        with patch.object(Path, "is_file", return_value=True), patch.object(Path, "is_dir", return_value=False):
            with self.assertRaisesRegex(ValueError, "Missing mounted lab input"):
                cpu.validate_lab(profile)
