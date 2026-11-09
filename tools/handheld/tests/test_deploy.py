"""Exercise streamed transfer integrity and cleanup scope without hardware."""

import hashlib
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import device_run
from deploy import CANDIDATES, candidate, candidate_files
from deploy_run import HashedReader, deploy, deploy_staged, stage_archive, unpack_payload, validate_files, reuse_release_receipt
from common import sha256


def record(contents):
    return {"size": len(contents), "sha256": hashlib.sha256(contents).hexdigest(), "executable": False}


class RecordedReleaseReuse(unittest.TestCase):
    def test_reuses_matching_receipt_without_reading_payload_and_rejects_mismatch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / 'release'
            root.mkdir()
            files = {'app': record(b'old')}
            receipt = {'kind': 'rerac-immutable-device-release', 'release_id': 'a' * 64,
                       'device_path': str(root), 'files': files}
            (root / 'deployment.json').write_text(json.dumps(receipt))
            # No app file exists: reuse reads only the publication receipt.
            reuse_release_receipt(root, files, 'a' * 64)
            with self.assertRaisesRegex(ValueError, 'receipt differs'):
                reuse_release_receipt(root, files, 'b' * 64)


def archive(entries):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w:gz") as stream:
        for name, contents, kind in entries:
            entry = tarfile.TarInfo(name)
            entry.type = kind
            entry.size = len(contents) if kind == tarfile.REGTYPE else 0
            if kind in (tarfile.SYMTYPE, tarfile.LNKTYPE):
                entry.linkname = "../outside"
            stream.addfile(entry, io.BytesIO(contents))
    return output.getvalue()


class TransferIntegrity(unittest.TestCase):
    def test_deployment_requires_an_explicit_session_host_before_packaging(self):
        with patch.dict('os.environ', {'RC_HANDHELD_HOST': ''}), patch('deploy.candidate_files') as files:
            errors = candidate(Path('/unused'), {}, Path('/unused'), [])
        self.assertIn('RC_HANDHELD_HOST', errors[0])
        files.assert_not_called()

    def test_owned_candidate_archive_cannot_publish_partial_changed_or_foreign_staging(self):
        contents = b'synthetic candidate'
        files = {'rerac.aarch64': record(contents)}
        payload = archive([('rerac.aarch64', contents, tarfile.REGTYPE)])
        request = {'files': files, 'release_id': hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()).hexdigest(), 'archive_size': len(payload), 'archive_sha256': hashlib.sha256(payload).hexdigest(), 'run_id': '20261017T073000Z-deploy-stage-0123456789ab', 'host_evidence': 'synthetic host run'}
        for mode in ['missing', 'partial', 'wrong-kind', 'linked', 'corrupt', 'complete']:
            with tempfile.TemporaryDirectory() as temp, patch.object(device_run, 'SD2', Path(temp)), self.subTest(mode=mode):
                helpers = {**device_run.__dict__, 'verify_device': lambda *_: ({'mount': 'synthetic SD2'}, {})}
                staged = stage_archive(request, lambda: {}, helpers)
                self.assertTrue(staged['stage_only'])
                root = Path(staged['device_path'])
                target = root / 'payload.tar.gz'
                publish = {**request, 'run_id': '20261017T073100Z-deploy-0123456789ac'}
                release = Path(temp) / 'rerac/lab/releases' / ('sha256-' + request['release_id'])
                self.assertFalse(release.exists())
                if mode != 'missing':
                    target.write_bytes(payload[:-1] if mode == 'partial' else payload)
                if mode == 'wrong-kind':
                    owner = json.loads((root / 'manifest.json').read_text())
                    owner['kind'] = 'unrelated'
                    (root / 'manifest.json').write_text(json.dumps(owner))
                elif mode == 'linked':
                    target.rename(Path(temp) / 'foreign.tar.gz')
                    target.symlink_to(Path(temp) / 'foreign.tar.gz')
                elif mode == 'corrupt':
                    # Even a decodable archive with every expected member must
                    # fail the full compressed hash before atomic publication.
                    publish['archive_sha256'] = '0' * 64
                    owner = json.loads((root / 'manifest.json').read_text())
                    owner['archive_sha256'] = publish['archive_sha256']
                    (root / 'manifest.json').write_text(json.dumps(owner))
                if mode in ['missing', 'partial', 'wrong-kind', 'linked']:
                    with self.assertRaises(ValueError):
                        deploy_staged(publish, request['run_id'], lambda: {}, helpers)
                    self.assertFalse(release.exists())
                else:
                    result = deploy_staged(publish, request['run_id'], lambda: {}, helpers)
                    self.assertEqual(result['passed'], mode == 'complete')
                    self.assertEqual(release.exists(), mode == 'complete')
                    self.assertTrue(target.exists())
                    if mode == 'complete':
                        self.assertEqual((release / 'rerac.aarch64').read_bytes(), contents)

    def test_each_candidate_kind_marks_only_its_exact_root_binary(self):
        for kind, binary in CANDIDATES.items():
            if binary is None:
                continue
            with tempfile.TemporaryDirectory() as temp, self.subTest(kind=kind):
                root = Path(temp)
                (root / binary).write_bytes(b"synthetic executable")
                (root / "assets").mkdir()
                (root / "assets" / binary).write_bytes(b"data, not an executable")
                files = {name: {"sha256": sha256(root / name), "size": (root / name).stat().st_size} for name in [binary, "assets/" + binary]}
                (root / "build-info.json").write_text(json.dumps({"kind": kind, "target": "aarch64-unknown-linux-gnu", "profile_id": "test", "files": files}))
                payload = candidate_files(root, {"id": "test"})
                self.assertEqual([name for name, row in payload.items() if row["executable"]], [binary])

    def test_compressed_game_deploys_only_the_readonly_image_and_descriptor(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            image = root / 'game.squashfs'
            image.write_bytes(b'hsqs synthetic')
            info = {'kind': 'handheld-engine-squashfs-candidate', 'target': 'aarch64-unknown-linux-gnu',
                    'profile_id': 'test', 'files': {image.name: {'sha256': sha256(image), 'size': image.stat().st_size}},
                    'image_entrypoint': 'rerac.aarch64', 'compression': 'gzip'}
            (root / 'build-info.json').write_text(json.dumps(info))
            payload = candidate_files(root, {'id': 'test'})
            self.assertEqual(set(payload), {'build-info.json', 'game.squashfs'})
            self.assertFalse(any(row['executable'] for row in payload.values()))
            info['image_entrypoint'] = '../foreign'
            (root / 'build-info.json').write_text(json.dumps(info))
            with self.assertRaises(ValueError):
                candidate_files(root, {'id': 'test'})

    def test_candidate_kind_cannot_relabel_a_different_executable(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            path = root / "rerac.aarch64"
            path.write_bytes(b"synthetic game candidate")
            info = {"kind": "handheld-surface-probe-candidate", "target": "aarch64-unknown-linux-gnu", "profile_id": "test", "files": {path.name: {"sha256": sha256(path), "size": path.stat().st_size}}}
            (root / "build-info.json").write_text(json.dumps(info))
            with self.assertRaisesRegex(ValueError, "exact root executable"):
                candidate_files(root, {"id": "test"})

    def test_paths_links_duplicates_and_extra_entries_cannot_escape(self):
        contents = b"synthetic candidate"
        files = {"rerac.aarch64": record(contents)}
        for entries in [
            [("../outside", contents, tarfile.REGTYPE)],
            [("/outside", contents, tarfile.REGTYPE)],
            [("rerac.aarch64", b"", tarfile.SYMTYPE)],
            [("rerac.aarch64", b"", tarfile.LNKTYPE)],
            [("rerac.aarch64", contents, tarfile.REGTYPE)] * 2,
        ]:
            with tempfile.TemporaryDirectory() as temp, self.subTest(entries=entries):
                with self.assertRaises(ValueError):
                    unpack_payload(Path(temp), files, io.BytesIO(archive(entries)))

    def test_bad_contents_and_missing_files_fail(self):
        files = {"rerac.aarch64": record(b"expected")}
        for entries in [[], [("rerac.aarch64", b"modified", tarfile.REGTYPE)]]:
            with tempfile.TemporaryDirectory() as temp, self.assertRaises(ValueError):
                unpack_payload(Path(temp), files, io.BytesIO(archive(entries)))

    def test_manifest_rejects_path_and_size_hazards_before_extraction(self):
        for files in [
            {"../escape": record(b"")}, {"a/../b": record(b"")}, {"a//b": record(b"")},
            {"/absolute": record(b"")}, {"deployment.json": record(b"")},
            {"a": record(b""), "a/child": record(b"")},
            {"too-large": {"sha256": "0" * 64, "size": 1024**3}},
        ]:
            with self.subTest(files=files), self.assertRaises(ValueError):
                validate_files(files)

    def test_compressed_stream_bound_is_enforced(self):
        stream = HashedReader(io.BytesIO(b"too much"), 3)
        with self.assertRaises(ValueError):
            stream.read(1024)

    def test_fat_aliases_are_rejected_before_creating_payload_files(self):
        for names in [
            ['a', 'A'], ['assets/a', 'Assets/b'], ['tree', 'Tree/child'],
            ['file.'], ['directory./child'], ['Deployment.JSON'],
        ]:
            with tempfile.TemporaryDirectory() as temp, self.subTest(names=names):
                files = {name: record(b'payload') for name in names}
                payload = archive([(name, b'payload', tarfile.REGTYPE) for name in names])
                with self.assertRaises(ValueError):
                    unpack_payload(Path(temp), files, io.BytesIO(payload))
                self.assertEqual(list(Path(temp).iterdir()), [])

    def test_atomic_release_reuse_and_failed_upload_are_separate(self):
        contents = b"synthetic candidate"
        files = {"rerac.aarch64": record(contents)}
        payload = archive([("rerac.aarch64", contents, tarfile.REGTYPE)])
        request = {"files": files, "release_id": hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest(), "archive_size": len(payload), "archive_sha256": hashlib.sha256(payload).hexdigest(), "run_id": "20261017T073000Z-deploy-0123456789ab", "host_evidence": "synthetic-host-run"}
        with tempfile.TemporaryDirectory() as temp, patch.object(device_run, "SD2", Path(temp)):
            helpers = {**device_run.__dict__, "verify_device": lambda *_: ({"mount": "synthetic SD2"}, {"synthetic": True})}
            first = deploy(request, lambda: {}, io.BytesIO(payload), helpers)
            self.assertTrue(first["passed"])
            self.assertFalse(first["reused"])
            release = Path(first["device_path"])
            self.assertEqual((release / "rerac.aarch64").read_bytes(), contents)
            self.assertFalse((Path(first["upload_run"]) / "incoming").exists())
            self.assertTrue((Path(first["upload_run"]) / "manifest.json").is_file())
            second = deploy(request, lambda: {}, io.BytesIO(), helpers)
            self.assertTrue(second["reused"])
            (release / "rerac.aarch64").write_bytes(b"changed")
            with self.assertRaises(ValueError):
                deploy(request, lambda: {}, io.BytesIO(payload), helpers)
            self.assertEqual((release / "rerac.aarch64").read_bytes(), b"changed")

        with tempfile.TemporaryDirectory() as temp, patch.object(device_run, "SD2", Path(temp)):
            helpers = {**device_run.__dict__, "verify_device": lambda *_: ({}, {})}
            failed = deploy({**request, "archive_sha256": "0" * 64}, lambda: {}, io.BytesIO(payload), helpers)
            self.assertFalse(failed["passed"])
            self.assertTrue((Path(failed["device_path"]) / "manifest.json").is_file())
            self.assertTrue((Path(failed["device_path"]) / "incoming/rerac.aarch64").is_file())
            self.assertFalse((Path(temp) / "rerac/lab/releases" / ("sha256-" + request["release_id"])).exists())
