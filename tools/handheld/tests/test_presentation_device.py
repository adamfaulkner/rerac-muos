"""SD2 presentation preflight, disconnected transport and bounded evidence guards."""

import base64
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import build
import deploy
import device
import egl
import surface
import presentation
import presentation_run
import deploy_run
import fixture_run
import device_run
import signal


class PresentationTransfer(unittest.TestCase):
    def test_runtime_image_reuse_only_clean_unattached_owned_image(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runs = root / 'rerac/lab/runs'
            old = runs / '20261021T051836Z-device-game-6554e89e97e8'
            old.mkdir(parents=True)
            image = old / 'runtime.squashfs'
            image.write_bytes(b'synthetic runtime image')
            identifier = hashlib.sha256(image.read_bytes()).hexdigest()
            info = image.stat()
            (old / 'manifest.json').write_text(json.dumps({'kind': 'rerac-owned-device-run', 'device_path': str(old)}))
            (old / 'loop-lease.json').write_text(json.dumps({'image': str(image), 'sha256': identifier,
                'device': '/dev/loop0', 'device_id': info.st_dev, 'inode': info.st_ino, 'cleanup': 'loop-cleanup-0.json'}))
            cleanup = {'released': True, 'owned_when_closing': True, 'error': None,
                'device': '/dev/loop0', 'owned_image_device': info.st_dev, 'owned_image_inode': info.st_ino}
            (old / 'loop-cleanup-0.json').write_text(json.dumps(cleanup))
            (old / 'controller-result.json').write_text(json.dumps({'runtime_clean': True, 'forced': False}))
            (old / 'result.json').write_text(json.dumps({'passed': True, 'device_path': str(old),
                'artifacts': {'runtime.squashfs': {'size': info.st_size, 'sha256': identifier, 'content_reverified': False}}}))
            with patch.object(presentation_run, 'image_is_attached', return_value=False):
                self.assertEqual(presentation_run.reusable_runtime_image(runs, identifier, info.st_size), image)
                cleanup['released'] = False
                (old / 'loop-cleanup-0.json').write_text(json.dumps(cleanup))
                self.assertIsNone(presentation_run.reusable_runtime_image(runs, identifier, info.st_size))
                cleanup['released'] = True
                (old / 'loop-cleanup-0.json').write_text(json.dumps(cleanup))
            with patch.object(presentation_run, 'image_is_attached', return_value=True):
                with self.assertRaisesRegex(RuntimeError, 'remains attached'):
                    presentation_run.reusable_runtime_image(runs, identifier, info.st_size)
            with patch.object(presentation_run, 'image_is_attached', side_effect=OSError('loop status unavailable')):
                with self.assertRaisesRegex(OSError, 'loop status unavailable'):
                    presentation_run.reusable_runtime_image(runs, identifier, info.st_size)
            with patch.object(presentation_run, 'image_is_attached', return_value=False):
                selected = presentation_run.reusable_runtime_image(runs, identifier, info.st_size)
                new = runs / 'new'
                new.mkdir()
                selected.rename(new / 'runtime.squashfs')
                self.assertEqual((new / 'runtime.squashfs').stat().st_ino, info.st_ino)
                self.assertFalse(image.exists())

    def test_runtime_image_checkout_is_exclusive(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            helpers = {'SD2': root, 'directories': device_run.directories}
            with presentation_run.runtime_image_lock(helpers):
                with self.assertRaisesRegex(ValueError, 'checkout is active'):
                    with presentation_run.runtime_image_lock(helpers):
                        self.fail('second checkout unexpectedly acquired lock')
            with presentation_run.runtime_image_lock(helpers):
                pass

    def test_engine_abi_receipt_reuse_requires_same_frozen_inputs(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidate = root / 'work/handheld/20261020-build-test/candidate'
            candidate.mkdir(parents=True)
            manifest = candidate / 'build-info.json'
            manifest.write_text('{"kind":"handheld-engine-candidate"}')
            source_hashes = {}
            for name in ('build', 'elf', 'runner', 'cpu', 'common', 'main'):
                relative = f'tools/handheld/src/{name}.py'
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(name)
                source_hashes[relative] = presentation.sha256(path)
            source = {'cross_image_id': 'sdk-test', 'source_sha256': source_hashes}
            (candidate.parent / 'source.json').write_text(json.dumps(source))
            previous = root / 'work/handheld/20261020-abi-test'
            previous.mkdir()
            (previous / 'source.json').write_text(json.dumps(source))
            profile = {'id': 'device-test'}
            (previous / 'profile.json').write_text(json.dumps(profile))
            (previous / 'request.json').write_text(json.dumps({'argv': ['abi', '--candidate', str(candidate.relative_to(root))]}))
            (previous / 'result.json').write_text(json.dumps({'lane': 'abi', 'passed': True, 'errors': []}))
            cases = {'version': 0, 'usage': 2, 'missing': 3, 'format': 4}
            report = {'candidate_manifest_sha256': presentation.sha256(manifest), 'errors': [],
                      'results': [{'name': name, 'passed': True, 'exit_code': status, 'expected': status}
                                  for name, status in cases.items()]}
            (previous / 'abi-results.json').write_text(json.dumps(report))
            with patch.object(presentation, 'REPO', root):
                first = root / 'first'
                first.mkdir()
                self.assertTrue(presentation.reuse_engine_abi(first, profile, candidate))
                self.assertEqual(json.loads((first / 'abi-reuse.json').read_text())['candidate_manifest_sha256'], report['candidate_manifest_sha256'])
                (root / 'tools/handheld/src/build.py').write_text('changed')
                second = root / 'second'
                second.mkdir()
                self.assertFalse(presentation.reuse_engine_abi(second, profile, candidate))
                self.assertFalse((second / 'abi-reuse.json').exists())

    def result(self, name='client.log', data=b'collected evidence'):
        return {'returned': {name: base64.b64encode(data).decode()}, 'artifacts': {name: {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}}}

    def test_returned_evidence_is_verified_and_existing_files_are_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / 'device'
            result = self.result()
            presentation.receive_artifacts(output, result)
            self.assertEqual((output / 'client.log').read_bytes(), b'collected evidence')
            with self.assertRaises(FileExistsError):
                presentation.receive_artifacts(output, self.result(data=b'changed'))
            self.assertEqual((output / 'client.log').read_bytes(), b'collected evidence')

    def test_escaped_corrupt_and_oversized_evidence_is_rejected(self):
        for mode in ['escape', 'hash', 'size', 'missing-record', 'base64', 'large']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                result = self.result('../outside' if mode == 'escape' else 'client.log')
                if mode == 'hash':
                    result['artifacts']['client.log']['sha256'] = '0' * 64
                elif mode == 'size':
                    result['artifacts']['client.log']['size'] += 1
                elif mode == 'missing-record':
                    result['artifacts'] = {}
                elif mode == 'base64':
                    result['returned']['client.log'] = 'invalid base64!'
                elif mode == 'large':
                    result['returned']['client.log'] = 'a' * (6 * 1024**2 + 1)
                with self.assertRaises(ValueError):
                    presentation.receive_artifacts(Path(temp) / 'device', result)
                self.assertFalse((Path(temp) / 'outside').exists())

    def test_disconnected_device_stops_before_inspection_abi_and_upload(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            access = root / 'work' / 'handheld' / 'access'
            access.mkdir(parents=True)
            (access / (hashlib.sha256(b'192.0.2.11').hexdigest()[:24] + '.known_hosts')).write_text('synthetic enrolled key')
            with patch.object(presentation, 'REPO', root), patch.object(build, 'validate_candidate', return_value={}), patch.object(presentation, 'validate', return_value=(root, {'capabilities': [presentation.SURFACE_CAPABILITY]})), patch.object(presentation, 'run_logged', return_value=255), patch.object(device, 'platform') as inspection, patch.object(egl, 'abi') as abi, patch.object(deploy, 'candidate') as upload, patch.dict(os.environ, {'RC_HANDHELD_HOST': '192.0.2.11'}):
                errors = presentation.device_egl(root, {}, root, root, lambda *_: ['synthetic-ssh'])
            self.assertIn('SSH preflight', errors[0])
            inspection.assert_not_called()
            abi.assert_not_called()
            upload.assert_not_called()

    def test_synthetic_bootstrap_uses_immutable_releases_and_returns_verified_run_files(self):
        for mode in ['egl', 'surface', 'game']:
            with self.subTest(mode=mode):
                self.bootstrap(mode)

    def test_preinstalled_game_corruption_stops_before_controller_or_run_creation(self):
        self.bootstrap('game', corrupt_release=True)

    def test_runtime_image_reuse_in_game_bootstrap(self):
        self.bootstrap('game', reuse_image=True)

    def bootstrap(self, mode, *, corrupt_release=False, reuse_image=False):
        with tempfile.TemporaryDirectory() as temp, patch.object(device_run, 'SD2', Path(temp)):
            root = Path(temp)
            installed = root / 'installed'
            installed.mkdir()
            inputs = {}
            for name in ['image', 'module', 'egl', 'sdl']:
                path = installed / name
                path.write_bytes(b'synthetic installed input: ' + name.encode())
                inputs[name] = str(path)
            program = """import json,os,sys
from pathlib import Path
r=json.loads(Path(sys.argv[1]).read_text())
root=Path(r['root'])
assert os.environ['RC_SAVE_DIR']=='0' and os.environ['RC_CACHE']=='0'
assert 'LD_PRELOAD' not in os.environ
if 'game' in r:
 assert r['arguments']==['--data-dir',r['game']['dataset']]
 assert r['memory_limit_bytes']==600*1024**2 and r['graphics'] is True
 assert r['game']['level']==1 and r['shell']=='desktop'
 assert r['deadline']==300
 assert (root/'dataset-verified.json').is_file()
else:
 assert Path(r['arguments'][1]).parent==root
 if 'surface-probe' in r['executable']:
  assert r['arguments'][2:]==['--x11']
 else:
  assert Path(r['arguments'][3]).parent==root
(root/'client.log').write_text('synthetic transport fixture; no GPU')
(root/'controller-result.json').write_text(json.dumps({'passed':True}))
"""
            release_requests = {}
            application = 'game' if mode == 'game' else 'probe'
            for prefix, kind, contents in [
                (application, 'handheld-engine-candidate' if mode == 'game' else egl.KIND if mode == 'egl' else surface.KIND, {'rerac.aarch64' if mode == 'game' else mode + '-probe.aarch64': b'synthetic application'}),
                ('runtime', presentation.KIND, {'seatd.aarch64': b'synthetic seatd', 'runtime/launch.py': program.encode()}),
            ]:
                contents['build-info.json'] = json.dumps({'kind': kind, 'features': ['rc-engine/vertex-data-textures'] if prefix == 'game' else [], 'capabilities': ['x11-selection-v1', 'global-egl-loader-v1', presentation.X11_CAPABILITY, presentation.SURFACE_CAPABILITY, presentation.MOUNT_NET_CAPABILITY, presentation.CLEANUP_CAPABILITY, presentation.MEMORY_CAPABILITY, presentation.GAME_CAPABILITY, presentation.GAME_STARTUP_CAPABILITY]}).encode()
                files = {name: {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'executable': name.endswith('.aarch64')} for name, data in contents.items()}
                identifier = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
                release = root / 'rerac/lab/releases' / ('sha256-' + identifier)
                release.mkdir(parents=True)
                for name, data in contents.items():
                    path = release / name
                    path.parent.mkdir(exist_ok=True)
                    path.write_bytes(data)
                (release / 'deployment.json').write_text(json.dumps({'kind': 'rerac-immutable-device-release', 'release_id': identifier, 'files': files, 'device_path': str(release)}))
                release_requests['runtime_files_manifest' if prefix == 'runtime' else application + '_files'] = files
                release_requests[prefix + '_release_id'] = identifier
            request = {'run_id': '20261017T120000Z-device-' + mode + '-0123456789ab', 'host_evidence': 'synthetic host run', 'source_revision': 'synthetic', 'runtime_files': [{'path': path, 'size': Path(path).stat().st_size, 'sha256': device_run.digest(path)} for path in inputs.values()], **inputs, **release_requests}
            if reuse_image:
                previous = root / 'rerac/lab/runs/20261016T120000Z-device-game-0123456789ab'
                previous.mkdir(parents=True)
                prior_image = previous / 'runtime.squashfs'
                prior_image.write_bytes((installed / 'image').read_bytes())
                info = prior_image.stat()
                expected = device_run.digest(prior_image)
                (previous / 'manifest.json').write_text(json.dumps({'kind': 'rerac-owned-device-run', 'device_path': str(previous)}))
                (previous / 'loop-lease.json').write_text(json.dumps({'image': str(prior_image), 'sha256': expected,
                    'device': '/dev/loop0', 'device_id': info.st_dev, 'inode': info.st_ino, 'cleanup': 'loop-cleanup-0.json'}))
                (previous / 'loop-cleanup-0.json').write_text(json.dumps({'released': True, 'owned_when_closing': True,
                    'error': None, 'device': '/dev/loop0', 'owned_image_device': info.st_dev, 'owned_image_inode': info.st_ino}))
                (previous / 'controller-result.json').write_text(json.dumps({'runtime_clean': True, 'forced': False}))
                (previous / 'result.json').write_text(json.dumps({'passed': True, 'device_path': str(previous),
                    'artifacts': {'runtime.squashfs': {'size': info.st_size, 'sha256': expected}}}))
            if mode == 'game':
                content = b'synthetic private fixture'
                files = {'extract-info.json': {'size': len(content), 'sha1': hashlib.sha1(content).hexdigest(), 'sha256': hashlib.sha256(content).hexdigest(), 'executable': False}}
                identifier = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
                dataset = root / 'rerac/gamedata/datasets' / ('sha256-' + identifier)
                dataset.mkdir(parents=True)
                (dataset / 'extract-info.json').write_bytes(content)
                data = {'dataset_id': identifier, 'device_path': str(dataset), 'files': files, 'table_sha256': 'a' * 64}
                (dataset / 'dataset.json').write_text(json.dumps({'kind': 'rerac-immutable-device-dataset', **data}))
                request.update(workload_kind='game', dataset=data, level=1,
                               exploratory_session='synthetic-session')
            else:
                request['probe_kind'] = mode
            original = {'exists': True, 'value': 'muxfrontend\n', 'inode': 12, 'device': 34}
            observed = {'foreground': {'/run/muos/system/foreground_process': original}, 'sdl_settings': {'SDL_ROTATION': '0'}, 'device_mode': {'value': '0'}}
            helpers = {**device_run.__dict__, 'verify_device': lambda *_: ({'mount': 'synthetic SD2'}, {'identity': 'synthetic'})}
            previous = signal.getsignal(signal.SIGTERM)
            try:
                with patch.object(presentation_run, 'ready_frontend', return_value=observed), \
                     patch.object(presentation_run, 'image_is_attached', return_value=False), \
                     patch('benchmark_session.verify', return_value={'session': 'synthetic-session',
                           'verification_mode': 'session-seeded', 'all_bytes_verified': False,
                           'full_verification_run': 'synthetic-verified-run', 'receipt_sha256': 'b' * 64}):
                    if corrupt_release:
                        installed_game = root / 'rerac/lab/releases' / ('sha256-' + request['game_release_id'])
                        (installed_game / 'rerac.aarch64').write_bytes(b'changed installed binary')
                        with patch.object(presentation_run.subprocess, 'Popen') as controller, self.assertRaisesRegex(ValueError, 'Existing release content differs'):
                            presentation_run.execute(request, lambda: {}, helpers, deploy_run.__dict__, lambda *_: original, fixture_run.__dict__)
                        controller.assert_not_called()
                        self.assertFalse(helpers['run_path'](request['run_id']).exists())
                        return
                    result = presentation_run.execute(request, lambda: {}, helpers, deploy_run.__dict__, lambda path: original if path in observed['foreground'] else {'exists': False}, fixture_run.__dict__ if mode == 'game' else None)
            finally:
                signal.signal(signal.SIGTERM, previous)
            self.assertTrue(result['passed'], result)
            output = root / 'received'
            presentation.receive_artifacts(output, result)
            self.assertEqual((output / 'client.log').read_text(), 'synthetic transport fixture; no GPU')
            self.assertTrue(presentation.check_runtime_result(output), 'A synthetic transport envelope alone must not establish runtime/GPU acceptance')
            manifest = json.loads((Path(result['device_path']) / 'manifest.json').read_text())
            configuration = json.loads((Path(result['device_path']) / 'launch-request.json').read_text())
            self.assertEqual(configuration['shell'], 'desktop')
            if reuse_image:
                moved = Path(result['device_path']) / 'runtime.squashfs'
                receipt = json.loads((Path(result['device_path']) / 'runtime-image-reuse.json').read_text())
                self.assertEqual(receipt['source'], str(prior_image))
                self.assertEqual(receipt['copied_bytes'], 0)
                self.assertEqual(moved.stat().st_ino, info.st_ino)
                self.assertFalse(prior_image.exists())
            self.assertEqual(manifest[application + '_release_id'], request[application + '_release_id'])
            self.assertIn('userdata', manifest['cleanup'])
            if mode == 'surface':
                self.assertIn('surface-report.json', manifest['owned_paths'])
                self.assertIn('surface-readback-2.rgba', manifest['owned_paths'])
                self.assertNotIn('egl-report.json', manifest['owned_paths'])
            elif mode == 'game':
                self.assertIn('frame.png', manifest['owned_paths'])
                self.assertIn('memory-cleanup.json', manifest['owned_paths'])
                self.assertEqual(configuration['game']['dataset_id'], identifier)
                self.assertEqual((dataset / 'extract-info.json').read_bytes(), content)
            self.assertEqual((installed / 'image').read_bytes(), b'synthetic installed input: image')

    def test_old_surface_or_runtime_candidates_stop_before_ssh(self):
        for probe_caps, runtime_caps in [([], [presentation.X11_CAPABILITY, presentation.SURFACE_CAPABILITY]), (['x11-selection-v1'], []), (['x11-selection-v1'], [presentation.X11_CAPABILITY]), ([], [])]:
            with tempfile.TemporaryDirectory() as temp, self.subTest(probe=probe_caps, runtime=runtime_caps):
                root = Path(temp)
                with patch.object(build, 'validate_candidate', return_value={'capabilities': probe_caps}), patch.object(presentation, 'validate', return_value=(root, {'capabilities': runtime_caps})), patch.object(presentation, 'run_logged') as transport:
                    errors = presentation.device_surface(root, {}, root, root, lambda *_: ['synthetic-ssh'])
                self.assertIn('X11-capable', errors[0])
                transport.assert_not_called()

    def test_egl_requires_managed_runtime_before_transport(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.object(build, 'validate_candidate', return_value={}), patch.object(presentation, 'validate', return_value=(root, {})), patch.object(presentation, 'run_logged') as transport:
                errors = presentation.device_egl(root, {}, root, root, lambda *_: ['synthetic-ssh'])
            self.assertEqual(errors, ['Device window requires a runtime with managed desktop shell support'])
            transport.assert_not_called()

    def test_empty_partial_or_nonobject_reserved_report_is_a_failed_contract(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'surface-report.json'
            self.assertEqual(presentation.read_report(path), {})
            for text in ['', '{"passed":', '[]', 'null', 'true']:
                path.write_text(text)
                self.assertTrue(surface.check_report(presentation.read_report(path)))

    def test_busy_connected_device_stops_before_abi_and_upload(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            access = root / 'work' / 'handheld' / 'access'
            access.mkdir(parents=True)
            (access / (hashlib.sha256(b'192.0.2.11').hexdigest()[:24] + '.known_hosts')).write_text('synthetic enrolled key')

            def inspect(output, *_):
                (output / 'platform.json').write_text(json.dumps({'platform': {'foreground': {'modern': {'exists': True, 'value': 'user-game'}}, 'device_mode': {'value': '0'}}}))
                return []

            with patch.object(presentation, 'REPO', root), patch.object(build, 'validate_candidate', return_value={}), patch.object(presentation, 'validate', return_value=(root, {'capabilities': [presentation.SURFACE_CAPABILITY]})), patch.object(presentation, 'run_logged', return_value=0), patch.object(device, 'platform', side_effect=inspect), patch.object(egl, 'abi') as abi, patch.object(deploy, 'candidate') as upload, patch.dict(os.environ, {'RC_HANDHELD_HOST': '192.0.2.11'}):
                errors = presentation.device_egl(root, {}, root, root, lambda *_: ['synthetic-ssh'])
            self.assertIn('idle stock frontend', errors[0])
            abi.assert_not_called()
            upload.assert_not_called()


class PresentationForeground(unittest.TestCase):
    def state(self, path):
        if path.endswith('foreground_process'):
            return {'exists': True, 'value': 'muxfrontend\n', 'inode': 12, 'device': 34}
        if path.endswith('/device_mode') or path.endswith('/rotation') or path.endswith('/scaler'):
            return {'exists': True, 'value': '0\n'}
        return {'exists': True, 'value': '1\n'}

    def test_busy_frontend_display_mode_and_unknown_sdl_fail_before_process_access(self):
        for mode in ['busy', 'display', 'sdl', 'absent']:
            def read(path):
                if path.endswith('foreground_process') and mode in ['busy', 'absent']:
                    return {'exists': False} if mode == 'absent' else {'exists': True, 'value': 'user-game'}
                if mode == 'display' and path.endswith('/device_mode'):
                    return {'exists': True, 'value': '1'}
                if mode == 'sdl' and path.endswith('/rotation'):
                    return {'exists': True, 'value': 'unrecognized'}
                return self.state(path)
            with self.subTest(mode=mode), patch.object(Path, 'glob') as processes, self.assertRaises(ValueError):
                presentation_run.ready_frontend({'frontend_sha256': 'synthetic'}, read, lambda _: 'synthetic')
            processes.assert_not_called()
