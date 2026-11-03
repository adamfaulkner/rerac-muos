"""A data upload, graphics probe or log marker cannot substitute for a game."""

import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import build
import game_device
import presentation
import presentation_run


class FullGameInputs(unittest.TestCase):
    def test_device_game_forwards_explicit_options_to_runtime(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime = root / 'runtime'
            reference = root / 'reference'
            runtime.mkdir()
            reference.mkdir()
            (runtime / 'runtime').mkdir()
            (runtime / 'runtime/client.py').write_bytes((game_device.REPO / 'crates/rc-engine/handheld/client.py').read_bytes())
            manifest = runtime / 'build-info.json'
            manifest.write_text('{}')
            (reference / 'runtime-candidate.json').write_text(json.dumps({'manifest_sha256': hashlib.sha256(manifest.read_bytes()).hexdigest()}))
            info = {'capabilities': [presentation.GAME_CAPABILITY, presentation.PERFORMANCE_DIAGNOSTICS_CAPABILITY]}
            original = {'seconds': 15, 'height': 192}
            for variable, field, option, enabled in [
                ('RERAC_HANDHELD_DISABLE_MOBY_METAL', 'disable_moby_metal', '0', False),
                ('RERAC_HANDHELD_DISABLE_MOBY_METAL', 'disable_moby_metal', '1', True),
                ('RERAC_HANDHELD_DIRECT_PRESENT', 'direct_present', '0', False),
                ('RERAC_HANDHELD_DIRECT_PRESENT', 'direct_present', '1', True),
                ('RERAC_HANDHELD_MINIMAL_DETAIL', 'minimal_detail', '0', False),
                ('RERAC_HANDHELD_MINIMAL_DETAIL', 'minimal_detail', '1', True),
                ('RERAC_HANDHELD_TERRAIN_LOD1', 'terrain_lod1', '0', False),
                ('RERAC_HANDHELD_TERRAIN_LOD1', 'terrain_lod1', '1', True),
                ('RERAC_HANDHELD_OMIT_SHRUBS', 'omit_shrubs', '0', False),
                ('RERAC_HANDHELD_OMIT_SHRUBS', 'omit_shrubs', '1', True),
                ('RERAC_HANDHELD_WHOLE_SYSTEM_TIMINGS', 'whole_system_timings', '0', False),
                ('RERAC_HANDHELD_WHOLE_SYSTEM_TIMINGS', 'whole_system_timings', '1', True),
            ]:
                run = root / ('run-' + field + '-' + option)
                run.mkdir()
                with self.subTest(field=field, option=option), patch.dict('os.environ', {
                        'RERAC_HANDHELD_DISABLE_MOBY_METAL': '0', 'RERAC_HANDHELD_DIRECT_PRESENT': '0', 'RERAC_HANDHELD_WHOLE_SYSTEM_TIMINGS': '0', variable: option}), \
                     patch.object(presentation, 'validate', return_value=(runtime, info)), \
                     patch.object(presentation, 'verify_runtime', return_value=[]), \
                     patch.object(game_device, 'dataset_reference', return_value={'dataset_id': 'fixture'}), \
                     patch.object(presentation, 'device_workload', return_value=[]) as workload:
                    errors = game_device.device(run, {}, root, runtime, reference, root, None,
                        performance=original, exploratory_session='session')
                self.assertEqual(errors, [])
                forwarded = workload.call_args.kwargs['performance']
                self.assertEqual(forwarded.get(field, False), enabled)
                self.assertNotIn(field, original)

    def test_old_exact_runtime_cannot_reintroduce_dataset_rechecks(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime = root / 'runtime'
            (runtime / 'runtime').mkdir(parents=True)
            (runtime / 'runtime/client.py').write_text('old dataset-checking client')
            info = {'capabilities': [presentation.GAME_CAPABILITY]}
            with patch.object(presentation, 'validate', return_value=(runtime, info)), \
                 patch.object(presentation, 'verify_runtime') as verify_runtime:
                errors = game_device.device(root, {}, root, runtime, root, root, None,
                                            performance={'seconds': 15}, exploratory_session='session')
            self.assertTrue(any('no-dataset-recheck client' in error for error in errors))
            verify_runtime.assert_not_called()

    def test_metal_off_is_explicit_and_recorded_only_for_exploratory_performance(self):
        original = {'seconds': 15, 'height': 192}
        self.assertIs(game_device.metal_performance_option(original, 'session', None), original)
        self.assertIs(game_device.metal_performance_option(original, 'session', '0'), original)
        self.assertEqual(game_device.metal_performance_option(original, 'session', '1'),
            {**original, 'disable_moby_metal': True})
        self.assertNotIn('disable_moby_metal', original)
        for performance, session, option in [(None, 'session', '1'), (original, None, '1'), (original, 'session', 'yes')]:
            with self.subTest(performance=performance, session=session, option=option), self.assertRaises(ValueError):
                game_device.metal_performance_option(performance, session, option)

    def test_direct_present_is_explicit_and_recorded_only_for_exploratory_performance(self):
        original = {'seconds': 15, 'height': 192}
        self.assertIs(game_device.direct_present_option(original, 'session', None), original)
        self.assertIs(game_device.direct_present_option(original, 'session', '0'), original)
        self.assertEqual(game_device.direct_present_option(original, 'session', '1'), {**original, 'direct_present': True})
        self.assertNotIn('direct_present', original)
        for performance, session, option in [(None, 'session', '1'), (original, None, '1'), (original, 'session', 'yes')]:
            with self.subTest(performance=performance, session=session, option=option), self.assertRaises(ValueError):
                game_device.direct_present_option(performance, session, option)

    def test_minimal_detail_is_explicit_and_exploratory(self):
        original = {'seconds': 15, 'height': 192}
        self.assertIs(game_device.minimal_detail_option(original, 'session', None), original)
        self.assertIs(game_device.minimal_detail_option(original, 'session', '0'), original)
        self.assertEqual(game_device.minimal_detail_option(original, 'session', '1'), {**original, 'minimal_detail': True})
        for performance, session, option in [(None, 'session', '1'), (original, None, '1'), (original, 'session', 'yes')]:
            with self.subTest(performance=performance, session=session, option=option), self.assertRaises(ValueError):
                game_device.minimal_detail_option(performance, session, option)

    def test_terrain_lod1_is_explicit_and_exploratory(self):
        original = {'seconds': 15, 'height': 192}
        self.assertIs(game_device.terrain_lod1_option(original, 'session', None), original)
        self.assertIs(game_device.terrain_lod1_option(original, 'session', '0'), original)
        self.assertEqual(game_device.terrain_lod1_option(original, 'session', '1'), {**original, 'terrain_lod1': True})
        for performance, session, option in [(None, 'session', '1'), (original, None, '1'), (original, 'session', 'yes')]:
            with self.subTest(performance=performance, session=session, option=option), self.assertRaises(ValueError):
                game_device.terrain_lod1_option(performance, session, option)

    def test_shrub_omission_is_explicit_and_exploratory(self):
        original = {'seconds': 15, 'height': 192}
        self.assertIs(game_device.omit_shrubs_option(original, 'session', None), original)
        self.assertIs(game_device.omit_shrubs_option(original, 'session', '0'), original)
        self.assertEqual(game_device.omit_shrubs_option(original, 'session', '1'), {**original, 'omit_shrubs': True})
        for performance, session, option in [(None, 'session', '1'), (original, None, '1'), (original, 'session', 'yes')]:
            with self.subTest(performance=performance, session=session, option=option), self.assertRaises(ValueError):
                game_device.omit_shrubs_option(performance, session, option)

    def test_whole_system_timings_are_explicit_and_exploratory(self):
        original = {'seconds': 15, 'height': 192}
        self.assertIs(game_device.whole_system_option(original, 'session', None), original)
        self.assertIs(game_device.whole_system_option(original, 'session', '0'), original)
        self.assertEqual(game_device.whole_system_option(original, 'session', '1'), {**original, 'whole_system_timings': True})
        for performance, session, option in [(None, 'session', '1'), (original, None, '1'), (original, 'session', 'yes')]:
            with self.subTest(performance=performance, session=session, option=option), self.assertRaises(ValueError):
                game_device.whole_system_option(performance, session, option)

    def test_performance_cannot_pass_with_slow_game_time_or_uncorroborated_presents(self):
        with tempfile.TemporaryDirectory() as temp:
            base=Path(temp)
            for name,game_hz,present,valid in [('good',60,40,True),('slow-clock',30,40,False),('slow-actual-clock',60,40,False),('missing-actual-clock',60,40,False),('wrong-actual-window',60,40,False),('slow-presents',60,20,False),('missing-presents',60,None,False),('post-window-diagnostics',60,40,True),('post-window-cannot-rescue',60,20,False)]:
                with self.subTest(name=name):
                    root=base/name;root.mkdir()
                    report={'schema':1,'kind':'rerac-normal-clock-performance','seconds':10,'frames':400,'fps':40,'game_ticks':game_hz*10,'game_hz':game_hz,'frame_intervals_ms':[25]*400}
                    (root/'performance.json').write_text(json.dumps(report))
                    (root/'client.log').write_text('' if present is None else (f'GLES completed presents: {present}/s;\n'*3))
                    if name != 'missing-actual-clock':
                        hz = 30 if name == 'slow-actual-clock' else game_hz
                        seconds = 9 if name == 'wrong-actual-window' else 10
                        with (root/'client.log').open('a') as log:
                            log.write(f'performance simulation: {hz*10} Game::counter ticks / {seconds:.6f}s = {hz:.3f} Hz; fixed-schedule ticks {game_hz*10}; world pauses are excluded from Game::counter\n')
                    if name.startswith('post-window'):
                        with (root/'client.log').open('a') as log:
                            log.write('performance complete: measured window ended\nGLES blocking draw profile begin\n')
                            log.write('GLES completed presents: '+('1' if valid else '90')+'/s;\n')
                    errors=game_device.check_performance(root,root,{'seconds':10})
                    self.assertEqual(not errors,valid)
                    if name=='good':
                        report['fps']=100
                        (root/'performance.json').write_text(json.dumps(report))
                        second=root/'forged';second.mkdir()
                        self.assertIn('Malformed',game_device.check_performance(second,root,{'seconds':10})[0])

    def data_fixture(self, root):
        reference = root / 'work' / 'handheld' / 'data-run'
        reference.mkdir(parents=True)
        table = root / 'crates' / 'rc-extract' / 'data' / 'scus_971_99.tsv'
        table.parent.mkdir(parents=True)
        content = b'synthetic committed fixture'
        table.write_text('toc.bin\t' + str(len(content)) + '\t' + hashlib.sha1(content).hexdigest() + '\n')
        row = {'size': len(content), 'sha1': hashlib.sha1(content).hexdigest(), 'sha256': hashlib.sha256(content).hexdigest(), 'executable': False}
        files = {'toc.bin': row, 'extract-info.json': row}
        identifier = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        request = {'files': files, 'dataset_id': identifier, 'table_sha256': game_device.sha256(table)}
        result = {'passed': True, 'dataset_id': identifier, 'device_path': '/mnt/sdcard/rerac/gamedata/datasets/sha256-' + identifier}
        for name, value in [('profile.json', {}), ('result.json', {'passed': True}), ('deployment.json', request), ('device-result.json', result)]:
            (reference / name).write_text(json.dumps(value))
        return reference, request, result

    def test_stage_failed_partial_or_different_data_cannot_reach_game_launch(self):
        for mode in ['stage', 'failed', 'missing-tier0', 'changed-sha1', 'changed-table', 'foreign-path']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                root = Path(temp)
                reference, request, result = self.data_fixture(root)
                with patch.object(game_device, 'REPO', root):
                    self.assertEqual(game_device.dataset_reference(reference, {})['dataset_id'], request['dataset_id'])
                    if mode == 'stage':
                        result['stage_only'] = True
                    elif mode == 'failed':
                        result['passed'] = False
                    elif mode == 'missing-tier0':
                        request['files'].pop('toc.bin')
                    elif mode == 'changed-sha1':
                        request['files']['toc.bin']['sha1'] = '0' * 40
                    elif mode == 'changed-table':
                        request['table_sha256'] = '0' * 64
                    else:
                        result['device_path'] = '/mnt/mmc/foreign-data'
                    (reference / 'device-result.json').write_text(json.dumps(result))
                    (reference / 'deployment.json').write_text(json.dumps(request))
                    with self.assertRaises(ValueError):
                        game_device.dataset_reference(reference, {})

    def test_old_or_wrong_renderer_and_runtime_fail_before_transport(self):
        caps = [presentation.GAME_CAPABILITY, presentation.MEMORY_CAPABILITY, presentation.CLEANUP_CAPABILITY, presentation.MOUNT_NET_CAPABILITY, presentation.SURFACE_CAPABILITY]
        for mode in ['storage-renderer', 'missing-global-egl', 'old-runtime']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                root = Path(temp)
                info = {'features': ['rc-engine/vertex-data-textures'], 'capabilities': ['global-egl-loader-v1']}
                runtime = {'capabilities': caps}
                if mode == 'storage-renderer':
                    info['features'] = []
                elif mode == 'missing-global-egl':
                    info['capabilities'] = []
                else:
                    runtime = {'capabilities': [presentation.SURFACE_CAPABILITY]}
                with patch.object(build, 'validate_candidate', return_value=info), patch.object(presentation, 'validate', return_value=(root, runtime)), patch.object(presentation, 'run_logged') as transport:
                    errors = presentation.device_workload(root, {}, root, root, lambda *_: [], workload='game', dataset={})
                self.assertIn('Game requires', errors[0])
                transport.assert_not_called()

    def test_game_cannot_be_smuggled_through_the_probe_envelope(self):
        with patch.object(presentation, 'device_workload') as workload, self.assertRaises(ValueError):
            presentation.device_window(Path('/unused'), {}, None, None, None, probe_kind='game')
        workload.assert_not_called()
        with self.assertRaises(ValueError):
            presentation_run.execute({'probe_kind': 'game'}, None, {}, {}, None)

    def test_positive_capture_markers_without_pixels_mount_or_budget_do_not_pass(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / 'device'
            output.mkdir()
            (output / 'client.log').write_text('GL adapter: Mali-G31\nGL renderer: OpenGL ES 3.2; 0 storage buffers per shader stage\nscreenshot of frame 180 saved to frame.png\npipelines ready\n')
            dataset = {'dataset_id': 'a' * 64, 'table_sha256': 'b' * 64, 'device_path': '/mnt/sdcard/rerac/gamedata/datasets/sha256-' + 'a' * 64, 'files': {}}
            with patch('bridge.audit_logs', return_value={'fatal_lines': []}):
                errors = game_device.check_capture(root, output, dataset, 1)
            self.assertIn('No completed full-game capture', errors)
            self.assertIn('Game dataset was not mounted read-only in the owned worker', errors)
            self.assertIn('Game memory containment/cleanup evidence is incomplete', errors)
