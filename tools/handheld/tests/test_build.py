"""A candidate's manifest must describe the exact staged files."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from build import validate_candidate
from common import sha256


class CandidateIntegrity(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.stage = Path(self.temp.name)
        self.binary = self.stage / "rerac.aarch64"
        self.binary.write_bytes(b"synthetic ELF stand-in")
        self.info = {"kind": "handheld-engine-candidate", "target": "aarch64-unknown-linux-gnu", "profile_id": "test", "files": {"rerac.aarch64": {"sha256": sha256(self.binary), "size": self.binary.stat().st_size}}}
        self.save()

    def save(self):
        (self.stage / "build-info.json").write_text(json.dumps(self.info))

    def test_complete_manifest_is_accepted(self):
        self.assertEqual(validate_candidate(self.stage, {"id": "test"}), self.info)

    def test_changed_missing_and_extra_files_fail(self):
        self.binary.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            validate_candidate(self.stage, {"id": "test"})
        self.binary.unlink()
        with self.assertRaises(ValueError):
            validate_candidate(self.stage, {"id": "test"})
        (self.stage / "extra").write_text("extra")
        with self.assertRaises(ValueError):
            validate_candidate(self.stage, {"id": "test"})

    def test_directory_symlink_is_rejected(self):
        (self.stage / "escape").symlink_to(self.stage.parent, target_is_directory=True)
        with self.assertRaises(ValueError):
            validate_candidate(self.stage, {"id": "test"})

    def test_other_profile_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_candidate(self.stage, {"id": "other"})
