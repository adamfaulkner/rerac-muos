"""Explicit PGO build flags and provenance, without inspecting game data."""

from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import build


class PgoBuild(unittest.TestCase):
    def test_explicit_pgo_modes_preserve_target_flags(self):
        key = "CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_RUSTFLAGS"
        base = {key: "-C target-cpu=cortex-a53"}
        normal, description = build.pgo_build_environment(base)
        self.assertEqual(normal, base)
        self.assertEqual(description["mode"], "off")
        instrumented, description = build.pgo_build_environment({**base, "RERAC_HANDHELD_PGO_GENERATE": "1"})
        self.assertIn("target-cpu=cortex-a53", instrumented[key])
        self.assertIn("-Cprofile-generate=/dev/shm/rerac-pgo", instrumented[key])
        self.assertEqual(description["mode"], "generate")
        with tempfile.TemporaryDirectory() as temp, patch.object(build, "REPO", Path(temp)):
            profile = Path(temp) / "training.profdata"
            profile.write_bytes(b"synthetic profile")
            optimized, description = build.pgo_build_environment({**base, "RERAC_HANDHELD_PGO_USE": str(profile)})
            self.assertIn("-Cprofile-use=" + str(profile), optimized[key])
            self.assertIn("-pgo-warn-missing-function", optimized[key])
            self.assertEqual(description, {"mode": "use", "profile": str(profile)})
            explicit, description = build.pgo_build_environment(base, profile)
            self.assertEqual(description, {"mode": "use", "profile": str(profile)})
            self.assertEqual(explicit["RERAC_HANDHELD_PGO_USE"], str(profile))
            _, same = build.pgo_build_environment({**base, "RERAC_HANDHELD_PGO_USE": str(profile)}, profile)
            self.assertEqual(same, description)
            other = Path(temp) / "other.profdata"
            other.write_bytes(b"other profile")
            with self.assertRaises(ValueError):
                build.pgo_build_environment({**base, "RERAC_HANDHELD_PGO_USE": str(other)}, profile)
            with self.assertRaises(ValueError):
                build.pgo_build_environment(base, Path(temp))
            with self.assertRaises(ValueError):
                build.pgo_build_environment({"RERAC_HANDHELD_PGO_GENERATE": "1"}, profile)
            with self.assertRaises(FileNotFoundError):
                build.pgo_build_environment(base, profile.with_name("missing.profdata"))
            for shadow in ("RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS"):
                with self.assertRaises(ValueError):
                    build.pgo_build_environment({**base, shadow: ""}, profile)
            with self.assertRaises(ValueError):
                build.pgo_build_environment({key: "-C profile-generate=/tmp/training"}, profile)
            with self.assertRaises(ValueError):
                build.pgo_build_environment({"RERAC_HANDHELD_PGO_GENERATE": "1", "RERAC_HANDHELD_PGO_USE": str(profile)})
        with self.assertRaises(ValueError):
            build.pgo_build_environment({"RERAC_HANDHELD_PGO_GENERATE": "yes"})
