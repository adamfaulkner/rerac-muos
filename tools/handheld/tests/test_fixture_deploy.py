"""Distinct data bounds, integrity, immutable reuse and cleanup ownership."""

import hashlib
import io
import json
from pathlib import Path
import sys
import subprocess
import shlex
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import device_run
import fixture_run
import fixture_device
import rsync_data
from deploy_run import validate_files
from test_deploy import archive
import tarfile


def record(data):
    return {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'sha1': hashlib.sha1(data).hexdigest(), 'executable': False}


class FixtureTransfer(unittest.TestCase):
    def test_host_rsync_rejects_changed_archive_metadata_path_or_host_key(self):
        for change in [None, 'archive', 'metadata', 'destination', 'host-key']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(change=change):
                root = Path(temp)
                evidence = root / 'work' / 'handheld'
                stage = evidence / '20261017T203451Z-device-data-stage-0123456789ab'
                stage.mkdir(parents=True)
                archive_path = evidence / 'archive.tar.gz'
                archive_path.write_bytes(b'synthetic complete archive')
                host = '192.0.2.11'
                known = evidence / 'access' / (hashlib.sha256(host.encode()).hexdigest()[:24] + '.known_hosts')
                known.parent.mkdir()
                known.write_text('enrolled key')
                remote = '/mnt/sdcard/rerac/lab/runs/' + stage.name
                values = {'dataset_id': 'a' * 64, 'archive_size': archive_path.stat().st_size, 'archive_sha256': hashlib.sha256(archive_path.read_bytes()).hexdigest()}
                manifest = {'kind': 'rerac-owned-device-data-stage', 'device_path': remote, **values}
                result = {'passed': True, 'stage_only': True, 'device_path': remote, 'archive': remote + '/fixtures.tar.gz', 'manifest': manifest}
                request = {**values, 'host': host, 'known_hosts_sha256': hashlib.sha256(known.read_bytes()).hexdigest()}
                if change == 'archive': archive_path.write_bytes(b'changed archive')
                if change == 'metadata': manifest['dataset_id'] = 'b' * 64
                if change == 'destination': result['archive'] = '/mnt/mmc/unrelated'
                if change == 'host-key': known.write_text('changed key')
                for name, data in [('result.json', {'passed': True}), ('device-result.json', result), ('deployment.json', request), ('archive-origin.json', {'archive': str(archive_path)})]:
                    (stage / name).write_text(json.dumps(data))
                with patch.object(rsync_data, 'REPO', root):
                    if change:
                        with self.assertRaises(ValueError): rsync_data.prepare(stage)
                    else:
                        _, command = rsync_data.prepare(stage)
                        self.assertIn('--append-verify', command)
                        self.assertEqual(command[-1], 'root@' + host + ':' + remote + '/fixtures.tar.gz')
                        wrapper = next(value for value in command if value.startswith('--rsync-path='))
                        self.assertIn('/dev/mmcblk1p1', wrapper)
                        self.assertIn('/proc/mounts', wrapper)

    def test_staged_archive_requires_exact_ownership_and_completeness_before_publication(self):
        data = json.dumps({'disc': 'SCUS_971.99', 'data_format': 1, 'ntsc_only': False}).encode()
        files = {'extract-info.json': record(data)}
        payload = archive([('extract-info.json', data, tarfile.REGTYPE)])
        request = {'files': files, 'dataset_id': hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()).hexdigest(), 'table_sha256': 'a' * 64, 'archive_size': len(payload), 'archive_sha256': hashlib.sha256(payload).hexdigest(), 'run_id': '20261017T203000Z-device-data-stage-0123456789ab', 'host_evidence': 'synthetic'}
        with tempfile.TemporaryDirectory() as temp, patch.object(device_run, 'SD2', Path(temp)):
            helpers = {**device_run.__dict__, 'verify_device': lambda *_: ({}, {})}
            staged = fixture_run.stage_archive(request, lambda: {}, helpers)
            self.assertTrue(staged['stage_only'])
            finalize = {**request, 'run_id': '20261017T203001Z-device-data-0123456789ab'}
            for blob in [None, payload[:-1]]:
                if blob is not None:
                    Path(staged['archive']).write_bytes(blob)
                with self.assertRaises(ValueError):
                    fixture_run.deploy_staged(finalize, request['run_id'], lambda: {}, helpers)
                self.assertFalse(helpers['run_path'](finalize['run_id']).exists())
            Path(staged['archive']).write_bytes(payload)
            with self.assertRaises(ValueError):
                fixture_run.deploy_staged({**finalize, 'archive_sha256': '0' * 64}, request['run_id'], lambda: {}, helpers)
            result = fixture_run.deploy_staged(finalize, request['run_id'], lambda: {}, helpers)
            self.assertTrue(result['passed'])
            self.assertEqual(Path(result['device_path'], 'extract-info.json').read_bytes(), data)
            self.assertEqual(Path(staged['archive']).read_bytes(), payload)

    def test_framed_stdin_accepts_a_large_manifest_and_rejects_oversized_headers(self):
        contents = {'extract-info.json': json.dumps({'disc': 'SCUS_971.99', 'data_format': 1, 'ntsc_only': False}).encode()}
        contents.update({'levels/0/' + str(index) + '.bin': b'' for index in range(1024)})
        files = {name: record(data) for name, data in contents.items()}
        payload = archive([(name, data, tarfile.REGTYPE) for name, data in contents.items()])
        request = {'files': files, 'dataset_id': hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()).hexdigest(), 'table_sha256': 'a' * 64, 'archive_size': len(payload), 'archive_sha256': hashlib.sha256(payload).hexdigest(), 'run_id': '20261017T202500Z-device-data-0123456789ab', 'host_evidence': 'synthetic'}
        header = json.dumps(request).encode() + b'\n'
        self.assertGreater(len(header), 128 * 1024)
        script = fixture_device.bootstrap_script()
        self.assertLess(len(shlex.quote(script).encode()), 96 * 1024)
        for wire, expected in [(header + payload, True), (b' ' * (2 * 1024**2 + 1), False)]:
            with tempfile.TemporaryDirectory() as temp:
                overrides = ('import pathlib\n'
                             'sys.modules["device_helpers"].SD2=pathlib.Path(' + repr(temp) + ')\n'
                             'sys.modules["device_helpers"].verify_device=lambda *_: ({"mount":"synthetic"},{})\n'
                             'sys.modules["device_collector"].collect=lambda: {}\n')
                fixture_script = script.replace('line=sys.stdin.buffer.readline', overrides + 'line=sys.stdin.buffer.readline', 1)
                result = subprocess.run([sys.executable, '-B', '-c', fixture_script], input=wire, capture_output=True, timeout=20)
                if expected:
                    self.assertEqual(result.returncode, 0, result.stderr.decode())
                    receipt = json.loads(result.stdout)
                    self.assertTrue(receipt['passed'])
                    self.assertEqual(receipt['files'], 1025)
                else:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertEqual(list(Path(temp).iterdir()), [])

    def test_separate_data_contract_keeps_ordinary_candidate_bounds(self):
        files = {'extract-info.json': record(b'{}')}
        files.update({'levels/0/' + str(index) + '.bin': {**record(b''), 'size': 256 * 1024**2} for index in range(5)})
        self.assertGreater(fixture_run.validate_fixture_files(files), 1024**3)
        with self.assertRaises(ValueError):
            validate_files(files)
        many = {'extract-info.json': record(b'{}'), **{str(i) + '.bin': record(b'') for i in range(1024)}}
        fixture_run.validate_fixture_files(many)
        with self.assertRaises(ValueError):
            validate_files(many)
        for mutated in [{}, {'extract-info.json': record(b'{}'), 'cache/generated': record(b'')},
                        {'extract-info.json': record(b'{}'), 'Dataset.JSON': record(b'')},
                        {'extract-info.json': {**record(b'{}'), 'executable': True}},
                        {'extract-info.json': {**record(b'{}'), 'sha1': 'wrong'}}]:
            with self.assertRaises(ValueError):
                fixture_run.validate_fixture_files(mutated)

    def test_atomic_dataset_reuse_and_changed_data_never_overwrite(self):
        info = json.dumps({'disc': 'SCUS_971.99', 'data_format': 1, 'ntsc_only': False}).encode()
        contents = {'extract-info.json': info, 'levels/0/world.bin': b'synthetic private data'}
        files = {name: record(data) for name, data in contents.items()}
        payload = archive([(name, data, tarfile.REGTYPE) for name, data in contents.items()])
        identifier = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        request = {'files': files, 'dataset_id': identifier, 'table_sha256': 'a' * 64, 'archive_size': len(payload), 'archive_sha256': hashlib.sha256(payload).hexdigest(), 'run_id': '20261017T201600Z-device-data-0123456789ab', 'host_evidence': 'synthetic'}
        with tempfile.TemporaryDirectory() as temp, patch.object(device_run, 'SD2', Path(temp)):
            helpers = {**device_run.__dict__, 'verify_device': lambda *_: ({'mount': 'synthetic SD2'}, {})}
            first = fixture_run.deploy(request, lambda: {}, io.BytesIO(payload), helpers)
            self.assertTrue(first['passed'])
            dataset = Path(first['device_path'])
            self.assertEqual((dataset / 'levels/0/world.bin').read_bytes(), contents['levels/0/world.bin'])
            self.assertFalse((Path(first['upload_run']) / 'incoming').exists())
            self.assertTrue(fixture_run.deploy(request, lambda: {}, io.BytesIO(), helpers)['reused'])
            (dataset / 'levels/0/world.bin').write_bytes(b'changed by user')
            with self.assertRaises(ValueError):
                fixture_run.deploy(request, lambda: {}, io.BytesIO(), helpers)
            self.assertEqual((dataset / 'levels/0/world.bin').read_bytes(), b'changed by user')
        with tempfile.TemporaryDirectory() as temp, patch.object(device_run, 'SD2', Path(temp)):
            helpers = {**device_run.__dict__, 'verify_device': lambda *_: ({}, {})}
            failed = fixture_run.deploy({**request, 'archive_sha256': '0' * 64}, lambda: {}, io.BytesIO(payload), helpers)
            self.assertFalse(failed['passed'])
            self.assertTrue((Path(failed['device_path']) / 'incoming/extract-info.json').is_file())
            self.assertFalse((Path(temp) / 'rerac/gamedata/datasets' / ('sha256-' + identifier)).exists())

    def test_disconnected_device_fails_before_fixture_reads_or_archive_creation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            access = root / 'work' / 'handheld' / 'access'
            access.mkdir(parents=True)
            (access / (hashlib.sha256(b'192.0.2.11').hexdigest()[:24] + '.known_hosts')).write_text('enrolled')
            with patch.object(fixture_device, 'REPO', root), patch.object(fixture_device, 'run_logged', return_value=255), patch.object(fixture_device, 'fixture_inventory') as fixtures, patch.object(fixture_device.subprocess, 'Popen') as transport:
                self.assertIn('preflight', fixture_device.deploy(root, {}, root / 'absent-data', lambda *_: [])[0])
            fixtures.assert_not_called()
            transport.assert_not_called()
