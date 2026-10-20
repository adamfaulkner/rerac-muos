"""Probe selection, evidence rejection and scoped execution with synthetic files."""

import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from build import validate_candidate
from common import sha256
import deploy
import deploy_run
import device_run
import probe
import probe_run


class ProbeContract(unittest.TestCase):
    def test_zero_tests_wrong_gpu_missing_marker_and_failure_cannot_pass(self):
        good = probe.MARKER + "\nOpenGL ES 3.2 synthetic Mali-G31\ntest result: ok. 1 passed; 0 failed; 0 ignored\n"
        self.assertTrue(probe_run.complete_output(good, 0))
        for text, status in [(good, 1), (good.replace("1 passed", "0 passed"), 0), (good.replace(probe.MARKER, ""), 0), (good.replace("Mali-G31", "software"), 0), (good.replace("OpenGL ES 3.2", "OpenGL 4.6"), 0)]:
            with self.subTest(text=text, status=status):
                self.assertFalse(probe_run.complete_output(text, status))

    def make_stage(self, root):
        stage = root / "candidate"
        stage.mkdir()
        binary = stage / "vertex-data-probe.aarch64"
        binary.write_bytes(b"synthetic ARM probe stand-in")
        info = {"kind": probe.KIND, "probe": probe.PROBE, "target": "aarch64-unknown-linux-gnu", "profile_id": "synthetic", "features": ["rc-engine/vertex-data-textures"], "arguments": probe.ARGUMENTS, "files": {binary.name: {"sha256": sha256(binary), "size": binary.stat().st_size}}}
        (stage / "build-info.json").write_text(json.dumps(info))
        return stage, info

    def test_probe_is_not_a_game_and_its_filter_cannot_drift(self):
        with tempfile.TemporaryDirectory() as temp:
            stage, info = self.make_stage(Path(temp))
            profile = {"id": "synthetic"}
            self.assertEqual(probe.validate(stage, profile), info)
            with self.assertRaises(ValueError):
                validate_candidate(stage, profile)
            info["arguments"] = ["--list"]
            (stage / "build-info.json").write_text(json.dumps(info))
            with self.assertRaises(ValueError):
                probe.validate(stage, profile)

    def test_disconnected_device_stops_before_abi_archive_or_upload(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            stage, _ = self.make_stage(root)
            run = root / "run"
            run.mkdir()
            access = root / "work" / "handheld" / "access"
            access.mkdir(parents=True)
            (access / (hashlib.sha256(b"192.0.2.11").hexdigest()[:24] + ".known_hosts")).write_text("synthetic key")
            with patch.object(probe, "REPO", root), patch.dict(os.environ, {"RC_HANDHELD_HOST": "192.0.2.11"}), patch.object(probe, "run_logged", return_value=255), patch.object(probe, "abi", side_effect=AssertionError("must not run ABI")), patch.object(deploy, "candidate", side_effect=AssertionError("must not upload")):
                errors = probe.device(run, {"id": "synthetic"}, stage, lambda *_: ["synthetic-ssh"])
            self.assertIn("SSH preflight", errors[0])
            self.assertFalse((run / "upload").exists())


class DeviceProbeScope(unittest.TestCase):
    def setUp(self):
        previous = signal.getsignal(signal.SIGTERM)
        self.addCleanup(signal.signal, signal.SIGTERM, previous)

    def fixture(self, root, kind=probe.KIND):
        # This temporary Python executable asserts actual child isolation and
        # emits synthetic probe text; these tests do not access a GPU/device.
        program = f"#!{sys.executable}\nimport os,sys\nfrom pathlib import Path\nassert sys.argv[1:]=={probe.ARGUMENTS!r}\nassert Path.cwd().name=='scratch'\nassert Path(os.environ['HOME']).parent==Path.cwd()\nassert os.environ['RC_SAVE_DIR']=='0'\nassert 'LD_PRELOAD' not in os.environ\nprint({probe.MARKER!r})\nprint('OpenGL ES 3.2 synthetic Mali-G31')\nprint('test result: ok. 1 passed; 0 failed; 0 ignored')\n"
        info = {"kind": kind, "probe": probe.PROBE, "features": ["rc-engine/vertex-data-textures"], "arguments": probe.ARGUMENTS}
        contents = {"vertex-data-probe.aarch64": program.encode(), "build-info.json": json.dumps(info).encode()}
        files = {name: {"size": len(data), "sha256": hashlib.sha256(data).hexdigest(), "executable": name.endswith(".aarch64")} for name, data in contents.items()}
        release_id = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        release = root / "rerac" / "lab" / "releases" / ("sha256-" + release_id)
        release.mkdir(parents=True)
        for name, data in contents.items():
            path = release / name
            path.write_bytes(data)
            path.chmod(0o755 if files[name]["executable"] else 0o644)
        (release / "deployment.json").write_text(json.dumps({"kind": "rerac-immutable-device-release", "release_id": release_id, "files": files, "device_path": str(release)}))
        request = {"files": files, "release_id": release_id, "run_id": "20261017T090000Z-device-vertex-data-0123456789ab", "host_evidence": "synthetic host run"}
        return request, release

    def helpers(self):
        return {**device_run.__dict__, "verify_device": lambda *_: ({"source": "synthetic SD2"}, {"synthetic": True})}

    def test_completed_probe_keeps_logs_home_and_cleanup_scope_in_one_run(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(device_run, "SD2", Path(temp)):
            request, release = self.fixture(Path(temp))
            result = probe_run.execute(request, lambda: {}, self.helpers(), deploy_run.__dict__)
            self.assertTrue(result["passed"], result)
            output = Path(result["device_path"])
            self.assertTrue((output / "scratch/home").is_dir())
            self.assertTrue((output / "scratch/process.json").is_file())
            manifest = json.loads((output / "manifest.json").read_text())
            self.assertEqual(manifest["release"], str(release))
            self.assertIn("scratch/", manifest["owned_paths"])
            self.assertNotIn("vertex-data-probe.aarch64", manifest["owned_paths"])
            self.assertTrue((release / "vertex-data-probe.aarch64").is_file())

    def test_game_kind_and_changed_release_fail_before_creating_a_probe_run(self):
        for kind, mutate in [("handheld-engine-candidate", False), (probe.KIND, True)]:
            with tempfile.TemporaryDirectory() as temp, patch.object(device_run, "SD2", Path(temp)), self.subTest(kind=kind, mutate=mutate):
                request, release = self.fixture(Path(temp), kind)
                if mutate:
                    (release / "vertex-data-probe.aarch64").write_bytes(b"modified")
                with self.assertRaises(ValueError):
                    probe_run.execute(request, lambda: {}, self.helpers(), deploy_run.__dict__)
                self.assertFalse(device_run.run_path(request["run_id"]).exists())
