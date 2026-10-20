"""Runtime derivation can adapt exact observed metadata, never driver binaries."""

import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from common import sha256
from runtime import assemble_runtime
from tree import index_tree


class RuntimeAssembly(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.root = self.directory / "base"
        (self.root / "etc").mkdir(parents=True)
        (self.root / "lib").mkdir()
        (self.root / "etc/os-release").write_text("VERSION=old\n")
        (self.root / "lib/libc.so.6").write_bytes(b"synthetic-libc")
        self.index = index_tree(self.root, "runtime-rootfs", "synthetic", "1")
        self.device = {
            "files": [{"path": "/etc/os-release", "sha256": hashlib.sha256(b"VERSION=observed\n").hexdigest()},
                      {"path": "/lib/libc.so.6", "sha256": sha256(self.root / "lib/libc.so.6")}],
            "system": {"/etc/os-release": "VERSION=observed"},
        }
        self.run = self.directory / "output"
        self.run.mkdir()

    def test_observed_metadata_is_copied_and_original_preserved(self):
        assemble_runtime(self.index, self.device, self.run)
        self.assertEqual((self.root / "etc/os-release").read_text(), "VERSION=old\n")
        self.assertEqual((self.run / "runtime-rootfs/etc/os-release").read_text(), "VERSION=observed\n")
        self.assertTrue((self.run / "runtime-index.json").is_file())

    def test_unreconstructible_metadata_does_not_get_invented(self):
        self.device["files"][0]["sha256"] = "a" * 64
        with self.assertRaises(ValueError):
            assemble_runtime(self.index, self.device, self.run)
        self.assertFalse((self.run / "runtime-rootfs").exists())

    def test_binary_difference_cannot_be_adapted(self):
        self.device["files"][1]["sha256"] = "b" * 64
        with self.assertRaises(ValueError):
            assemble_runtime(self.index, self.device, self.run)
        self.assertFalse((self.run / "runtime-rootfs").exists())
