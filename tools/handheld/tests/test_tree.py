"""Synthetic guest filesystem tests; absolute links never access host files."""

from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from tree import check_runtime_match, index_tree, lookup_guest, verify_tree


class RootfsIndex(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / "usr/lib").mkdir(parents=True)
        (self.root / "usr/lib/libc.so.6").write_bytes(b"synthetic guest libc")
        (self.root / "lib").symlink_to("usr/lib")

    def index(self):
        return index_tree(self.root, "runtime-rootfs", "synthetic://test", "1")

    def test_absolute_and_relative_links_are_resolved_in_guest(self):
        (self.root / "usr/lib/absolute").symlink_to("/usr/lib/libc.so.6")
        (self.root / "usr/lib/relative").symlink_to("libc.so.6")
        index = self.index()
        entries = index["entries"]
        expected = entries["usr/lib/libc.so.6"]
        for path in ["/lib/libc.so.6", "/lib/absolute", "/usr/lib/relative"]:
            self.assertEqual(lookup_guest(entries, path), expected)

    def test_guest_symlink_loops_are_rejected(self):
        (self.root / "usr/lib/a").symlink_to("b")
        (self.root / "usr/lib/b").symlink_to("a")
        with self.assertRaises(ValueError):
            lookup_guest(self.index()["entries"], "/lib/a")

    def test_changed_and_added_files_invalidate_index(self):
        index = self.index()
        self.assertEqual(verify_tree(index), [])
        (self.root / "usr/lib/extra").write_bytes(b"added")
        self.assertTrue(verify_tree(index))
        (self.root / "usr/lib/extra").unlink()
        (self.root / "usr/lib/libc.so.6").write_bytes(b"changed")
        self.assertTrue(verify_tree(index))

    def test_rootfs_must_match_device_hashes(self):
        index = self.index()
        entry = index["entries"]["usr/lib/libc.so.6"]
        device = {"files": [{"path": "/lib/libc.so.6", "sha256": entry["sha256"]}]}
        self.assertEqual(check_runtime_match(index, device), [])
        device["files"][0]["sha256"] = "0" * 64
        self.assertTrue(check_runtime_match(index, device))
        self.assertTrue(check_runtime_match(index, {"files": []}))

    def test_index_does_not_follow_external_links(self):
        (self.root / "external").symlink_to("/missing-synthetic-directory")
        entries = self.index()["entries"]
        self.assertEqual(entries["external"]["kind"], "symlink")
        self.assertIsNone(lookup_guest(entries, "/external/file"))
