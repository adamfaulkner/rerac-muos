"""Real zstd reconstruction and immutable publication under corrupt inputs."""

import hashlib
import io
import json
from pathlib import Path
import random
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import delta
import delta_run
import deploy_run
import device_run


def records(root):
    return {str(p.relative_to(root)): {'size': p.stat().st_size, 'sha256': device_run.digest(p),
            'executable': p.name == 'rerac.aarch64'} for p in sorted(root.rglob('*')) if p.is_file()}


class DeltaPublication(unittest.TestCase):
    def fixture(self, root):
        old, new, run = (root / n for n in ('old', 'new', 'host'))
        for p in (old, new, run):
            p.mkdir()
        original = random.Random(12).randbytes(128 * 1024)
        changed = original[:24000] + b'new-code' + original[24008:]
        for p, data in ((old, original), (new, changed)):
            (p / 'rerac.aarch64').write_bytes(data)
            (p / 'unchanged').write_bytes(b'unchanged shared asset')
            (p / 'config').write_bytes(b'old' if p == old else b'new')
        before, after = records(old), records(new)
        recipe, paths = delta.prepare(run, new, after, old, before)
        self.assertEqual(recipe['operations']['rerac.aarch64']['mode'], 'patch')
        self.assertEqual(recipe['operations']['unchanged']['mode'], 'reuse')
        release = root / 'rerac/lab/releases' / ('sha256-' + recipe['base_release_id'])
        release.mkdir(parents=True)
        for name in before:
            (release / name).write_bytes((old / name).read_bytes())
        (release / 'deployment.json').write_text(json.dumps({'kind': 'rerac-immutable-device-release',
            'release_id': recipe['base_release_id'], 'files': before, 'device_path': str(release)}))
        encoded = io.BytesIO()
        with tarfile.open(fileobj=encoded, mode='w:gz') as archive:
            for name, path in paths.items():
                archive.add(path, arcname=name, recursive=False)
        payload = encoded.getvalue()
        identifier = hashlib.sha256(json.dumps(after, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        request = {'files': after, 'delta': recipe, 'release_id': identifier,
                   'run_id': '20261019T060100Z-deploy-0123456789ab', 'host_evidence': 'synthetic',
                   'archive_size': len(payload), 'archive_sha256': hashlib.sha256(payload).hexdigest()}
        helpers = {**device_run.__dict__, 'verify_device': lambda *_: ({'mount': 'synthetic SD2'}, {})}
        return request, payload, helpers, release, new

    def test_exact_reconstruction_reuse_and_atomic_publication(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(device_run, 'SD2', Path(temp)):
            request, payload, helpers, base, new = self.fixture(Path(temp))
            base_hashes = {p.name: device_run.digest(p) for p in base.iterdir()}
            result = deploy_run.deploy(request, lambda: {}, io.BytesIO(payload), helpers)
            self.assertTrue(result['passed'], result)
            target = Path(result['device_path'])
            self.assertEqual(records(new), {name: row for name, row in records(target).items() if name != 'deployment.json'})
            self.assertEqual(base_hashes, {p.name: device_run.digest(p) for p in base.iterdir()})
            self.assertLess(result['transport_bytes'], 4096)
            self.assertIn('reconstruct_verify_seconds', result['timings'])

    def test_corrupt_base_or_output_never_publishes(self):
        for mode in ('base', 'output', 'archive'):
            with tempfile.TemporaryDirectory() as temp, patch.object(device_run, 'SD2', Path(temp)), self.subTest(mode=mode):
                request, payload, helpers, base, _ = self.fixture(Path(temp))
                if mode == 'base':
                    (base / 'rerac.aarch64').write_bytes(b'corrupt')
                    with self.assertRaises(ValueError):
                        deploy_run.deploy(request, lambda: {}, io.BytesIO(payload), helpers)
                else:
                    if mode == 'output':
                        request['files']['rerac.aarch64']['sha256'] = '0' * 64
                        request['release_id'] = hashlib.sha256(json.dumps(request['files'], sort_keys=True, separators=(',', ':')).encode()).hexdigest()
                    else:
                        request['archive_sha256'] = '0' * 64
                    result = deploy_run.deploy(request, lambda: {}, io.BytesIO(payload), helpers)
                    self.assertFalse(result['passed'])
                self.assertFalse((base.parent / ('sha256-' + request['release_id'])).exists())

    def test_verification_only_decodes_without_large_output_or_publication(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(device_run, 'SD2', Path(temp)):
            request, payload, helpers, base, _ = self.fixture(Path(temp))
            request['verify_only'] = True
            result = deploy_run.deploy(request, lambda: {}, io.BytesIO(payload), helpers)
            self.assertTrue(result['passed'], result)
            self.assertTrue(result['verification_only'])
            self.assertFalse((base.parent / ('sha256-' + request['release_id'])).exists())
            self.assertEqual(list((Path(result['device_path']) / 'incoming').iterdir()), [])

    def test_recipe_cannot_escape_base_or_add_undeclared_payload(self):
        for mode in ('path', 'reuse', 'payload', 'base-id'):
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                request, _, _, _, _ = self.fixture(Path(temp))
                recipe = request['delta']
                if mode == 'path':
                    recipe['operations']['rerac.aarch64']['base'] = '../outside'
                elif mode == 'reuse':
                    recipe['operations']['config'] = {'mode': 'reuse', 'base': 'config'}
                elif mode == 'payload':
                    recipe['transport_files']['changes/foreign'] = {'size': 0, 'sha256': '0' * 64}
                else:
                    recipe['base_release_id'] = '../outside'
                with self.assertRaises(ValueError):
                    delta_run.validate_delta(recipe, request['files'], deploy_run.validate_files)
