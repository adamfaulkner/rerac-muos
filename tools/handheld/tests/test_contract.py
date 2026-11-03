"""Synthetic evidence only: no device, disc, installed game or personal saves."""

import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from common import PROFILE, sha256, write_json
from contract import M0_PINS, check_baseline, check_inventory, check_pins, fixture_inventory, fixture_metadata_inventory, is_pal_copy, load_profile
from main import ssh_argv


class TargetContract(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.profile = load_profile(PROFILE)

    def valid_inventory(self):
        names = ["ld-linux-aarch64.so.1", "libc.so.6", "libstdc++.so.6", "libgcc_s.so.1",
                 "libEGL.so.1", "libGLESv2.so.2", "libMali.so", "libudev.so.1", "libasound.so.2",
                 "libSDL2-2.0.so.0", "control.txt", "mod_muOS.txt", "libgl_muOS.txt", "weston_pkg_0.2.squashfs"]
        return {
            "schema": 1, "kind": "device-inventory", "identity": copy.deepcopy(self.profile["identity"]),
            "files": [{"path": "/inputs/" + name, "sha256": "a" * 64} for name in names],
            "elfs": {"/inputs/libc.so.6": {"exit_code": 0, "stdout": "Machine: AArch64"}},
        }

    def test_profile_is_not_frozen_by_documented_identity(self):
        self.profile["pins"] = {}
        self.assertEqual(len(check_pins(self.profile, self.directory)), len(M0_PINS))

    def test_firmware_drift_and_missing_runtime_are_both_reported(self):
        inventory = self.valid_inventory()
        self.assertEqual(check_inventory(self.profile, inventory), [])
        inventory["identity"]["firmware"] = "2601.1_FUNKY_JACARANDA"
        inventory["files"] = [entry for entry in inventory["files"] if "libEGL" not in entry["path"]]
        errors = check_inventory(self.profile, inventory)
        self.assertTrue(any("identity.firmware" in error for error in errors))
        self.assertIn("Missing runtime input: EGL", errors)

    def test_failed_hash_and_wrong_elf_are_rejected(self):
        inventory = self.valid_inventory()
        inventory["files"][0].pop("sha256")
        inventory["elfs"]["/inputs/libc.so.6"]["stdout"] = "Machine: X86-64"
        self.assertEqual(len(check_inventory(self.profile, inventory)), 3)

    def test_inventory_requires_readelf_success(self):
        inventory = self.valid_inventory()
        inventory["elfs"]["/inputs/libc.so.6"]["exit_code"] = 1
        self.assertTrue(check_inventory(self.profile, inventory))

    def test_pins_detect_changed_contents_and_missing_origin(self):
        path = self.directory / "artifact"
        path.write_bytes(b"original")
        for name in M0_PINS:
            self.profile["pins"][name] = {"path": "artifact", "sha256": sha256(path), "origin": "synthetic", "version": "test-v1"}
        self.assertEqual(check_pins(self.profile, self.directory), [])
        path.write_bytes(b"changed")
        self.assertEqual(len(check_pins(self.profile, self.directory)), len(M0_PINS))
        self.profile["pins"][M0_PINS[0]].pop("origin")
        self.assertTrue(any("provenance" in error for error in check_pins(self.profile, self.directory)))

    def test_symlink_cannot_replace_pinned_file(self):
        path = self.directory / "artifact"
        path.write_bytes(b"original")
        link = self.directory / "alias"
        link.symlink_to(path)
        self.profile["pins"]["firmware_image"] = {"path": str(link), "sha256": sha256(path), "origin": "synthetic", "version": "test-v1"}
        self.assertIn("Missing or changed pinned input: firmware_image", check_pins(self.profile, self.directory))

    def test_unsupported_cpu_and_schema_fail(self):
        path = self.directory / "target.json"
        self.profile["cpu"] = "native"
        path.write_text(json.dumps(self.profile))
        with self.assertRaises(ValueError):
            load_profile(path)
        self.profile["schema"] = 2
        path.write_text(json.dumps(self.profile))
        with self.assertRaises(ValueError):
            load_profile(path)

    def test_evidence_cannot_overwrite_a_previous_result(self):
        path = self.directory / "evidence.json"
        write_json(path, {"passed": False})
        with self.assertRaises(FileExistsError):
            write_json(path, {"passed": True})
        self.assertFalse(json.loads(path.read_text())["passed"])

    def test_ssh_enrolls_once_then_requires_key(self):
        keys = self.directory / "known_hosts"
        argv = ssh_argv("192.0.2.1", keys)
        self.assertIn("StrictHostKeyChecking=accept-new", argv)
        self.assertIn("UserKnownHostsFile=" + str(keys), argv)
        keys.write_text("test-key\n")
        self.assertIn("StrictHostKeyChecking=yes", ssh_argv("192.0.2.1", keys))
        self.assertEqual(argv[-1], "timeout 90 python3 -B -")
        self.assertIn("ControlPath=none", argv)
        self.assertNotIn("-C", argv)
        bulk = ssh_argv("192.0.2.1", keys, "timeout 945 python3 -B -", bulk=True)
        self.assertIn("-C", bulk)
        self.assertIn("IPQoS=none", bulk)
        self.assertIn("StrictHostKeyChecking=yes", bulk)
        self.assertIn("UserKnownHostsFile=" + str(keys), bulk)
        self.assertEqual(bulk[-2:], ["root@192.0.2.1", "timeout 945 python3 -B -"])

    def test_ssh_rejects_option_and_shell_injection(self):
        for host in ["-oProxyCommand=evil", "user@host", "host; command", "$(command)", "host\ncommand"]:
            with self.subTest(host=host), self.assertRaises(ValueError):
                ssh_argv(host, self.directory / "keys")

    def test_baseline_artifacts_are_verified_and_all_levels_required(self):
        reference = {"schema": 1, "kind": "native-baseline", "errors": [], "exit_code": 0, "passed_counts": [12], "artifacts": {}}
        for name in ["source.json", "profile.json", "fixtures.json", "native-tests.log"]:
            path = self.directory / name
            path.write_text(json.dumps({"errors": [], "levels": list(range(19))}))
            reference["artifacts"][name] = sha256(path)
        self.assertEqual(check_baseline(reference, self.directory), [])
        (self.directory / "native-tests.log").write_text("changed")
        self.assertTrue(check_baseline(reference, self.directory))

    def test_zero_test_baseline_is_rejected(self):
        reference = {"schema": 1, "kind": "native-baseline", "errors": [], "exit_code": 0, "passed_counts": [0]}
        self.assertTrue(any("passing fixture run" in error for error in check_baseline(reference, self.directory)))


class Fixtures(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.data = self.directory / "data"
        self.data.mkdir()
        (self.data / "extract-info.json").write_text(json.dumps({"disc": "SCUS_971.99", "data_format": 1, "ntsc_only": False}))
        self.table = self.directory / "table.tsv"
        self.table.write_text("asset.bin\t3\t" + hashlib.sha1(b"abc").hexdigest() + "\n")
        (self.data / "asset.bin").write_bytes(b"abc")

    def test_missing_fixture_is_failure(self):
        self.assertEqual(fixture_inventory(self.data, self.table)["errors"], [])
        (self.data / "asset.bin").unlink()
        self.assertTrue(fixture_inventory(self.data, self.table)["errors"])

    def test_equal_size_corruption_is_failure(self):
        (self.data / "asset.bin").write_bytes(b"abd")
        self.assertTrue(any("hash mismatch" in error for error in fixture_inventory(self.data, self.table)["errors"]))

    def test_empty_and_traversing_tables_are_rejected(self):
        for text in ["# empty\n", "../outside\t3\t" + "a" * 40]:
            self.table.write_text(text)
            with self.assertRaises(ValueError):
                fixture_inventory(self.data, self.table)

    def test_fixture_symlink_escape_is_failure(self):
        (self.data / "asset.bin").unlink()
        outside = self.directory / "outside"
        outside.write_bytes(b"abc")
        (self.data / "asset.bin").symlink_to(outside)
        self.assertTrue(any("escapes" in error for error in fixture_inventory(self.data, self.table)["errors"]))

    def test_wrong_data_format_is_rejected(self):
        (self.data / "extract-info.json").write_text(json.dumps({"disc": "SCUS_971.99", "data_format": 2, "ntsc_only": False}))
        with self.assertRaises(ValueError):
            fixture_inventory(self.data, self.table)

    def test_ntsc_only_matches_extractor_pal_boundaries(self):
        for name in ["levels/01/gameplay_pal.bin", "levels/01/scene/00_pal.bin", "global/credits_images_pal.bin", "global/credits_images_pal/000.bin"]:
            self.assertTrue(is_pal_copy(name), name)
        for index in range(88):
            self.assertEqual(is_pal_copy(f"global/mpegs/{index:03}.bin"), 21 <= index <= 39 or 52 <= index <= 62 or 75 <= index <= 79 or 84 <= index <= 87)
        self.assertFalse(is_pal_copy("levels/01/gameplay_ntsc.bin"))

    def test_ntsc_only_does_not_require_omitted_pal_files(self):
        (self.data / "extract-info.json").write_text(json.dumps({"disc": "SCUS_971.99", "data_format": 1, "ntsc_only": True}))
        with self.table.open("a") as stream:
            stream.write("global/mpegs/021.bin\t10\t" + "a" * 40 + "\n")
        result = fixture_inventory(self.data, self.table)
        self.assertEqual(result["errors"], [])
        self.assertEqual(len(result["files"]), 1)

    def test_metadata_reuse_never_rehashes_fixture_contents(self):
        with self.table.open('a') as stream:
            for level in range(19):
                name = f'levels/{level:02}/tiny.bin'
                path = self.data / name
                path.parent.mkdir(parents=True)
                path.write_bytes(b'x')
                stream.write(f'{name}\t1\t{hashlib.sha1(b"x").hexdigest()}\n')
        verified = fixture_inventory(self.data, self.table)
        self.assertEqual(verified['errors'], [])
        verified_at_ns = time.time_ns()
        with patch('contract.hashlib.sha1', side_effect=AssertionError('fixture bytes were read')):
            result = fixture_metadata_inventory(self.data, self.table, verified, verified_at_ns)
        self.assertEqual(result['errors'], [])
        self.assertFalse(result['all_bytes_verified'])
        path = self.data / 'levels/00/tiny.bin'
        os.utime(path, ns=(verified_at_ns + 5_000_000_000, verified_at_ns + 5_000_000_000))
        changed = fixture_metadata_inventory(self.data, self.table, verified, verified_at_ns)
        self.assertTrue(any('newer' in error for error in changed['errors']))
