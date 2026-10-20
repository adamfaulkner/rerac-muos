"""Cross-architecture comparisons must reject source drift and digest changes."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from common import sha256
from compare import compare_reference


class DigestEvidence(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.native, self.arm, self.output = (root / name for name in ["native", "arm", "comparison"])
        for path in [self.native, self.arm, self.output]:
            path.mkdir()
        self.source = {"source_sha256": {"crates/rc-game/src/lib.rs": "a" * 64, "Cargo.lock": "b" * 64}}
        self.digest = "".join(f"tick {tick} state 0\n" for tick in range(2800))
        (self.native / "hero-digest.txt").write_text(self.digest)
        for name, value in [("source.json", self.source), ("profile.json", {}), ("fixtures.json", {})]:
            (self.native / name).write_text(json.dumps(value))
        (self.native / "native-hero.log").write_text("synthetic success evidence")
        reference = {"kind": "native-hero-reference", "lines": 2800, "audio": 0, "no_idle": 1, "artifacts": {name: sha256(self.native / name) for name in ["hero-digest.txt", "source.json", "profile.json", "fixtures.json", "native-hero.log"]}}
        self.reference = self.native / "hero-reference.json"
        self.reference.write_text(json.dumps(reference))
        (self.arm / "source.json").write_text(json.dumps(self.source))
        (self.arm / "02-hero-result.json").write_text(json.dumps({"exit_code": 0, "passed": 1}))
        (self.arm / "scratch-02-hero").mkdir()
        self.actual = self.arm / "scratch-02-hero/hero-digest.txt"
        self.actual.write_text(self.digest)

    def compare(self):
        return compare_reference(self.reference, self.arm, self.output)

    def test_identical_2800_ticks_pass(self):
        self.assertEqual(self.compare(), [])

    def test_one_changed_tick_fails_with_location(self):
        self.actual.write_text(self.digest.replace("tick 123 state 0", "tick 123 state 1"))
        self.assertTrue(self.compare())
        report = json.loads((self.output / "comparison.json").read_text())
        self.assertEqual(report["differing_lines"], 1)
        self.assertEqual(report["first_differences"][0]["line"], 124)

    def test_truncated_digest_fails_even_with_matching_prefix(self):
        self.actual.write_text("\n".join(self.digest.splitlines()[:-1]) + "\n")
        self.assertTrue(self.compare())

    def test_source_drift_fails_before_comparison(self):
        self.source["source_sha256"]["Cargo.lock"] = "c" * 64
        (self.arm / "source.json").write_text(json.dumps(self.source))
        self.assertTrue(self.compare())

    def test_modified_reference_artifact_fails(self):
        (self.native / "hero-digest.txt").write_text("changed reference")
        self.assertTrue(self.compare())
