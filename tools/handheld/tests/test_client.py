"""Client environment guards; actual ARM loader execution is the VM lane."""

import os
import hashlib
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'crates/rc-engine/handheld'))
import client


class ClientEnvironment(unittest.TestCase):
    def test_ports_launcher_replaces_legacy_play_settings(self):
        launcher = Path(__file__).resolve().parents[3] / 'packaging/portmaster/rerac_port.py'
        play_game = runpy.run_path(str(launcher))['play_game']
        old = {'dataset': '/test-data', 'level': 6,
               'performance': {'height': 192, 'shadows': True, 'cpu_diagnostics': True}}
        game = play_game(old)
        self.assertEqual(game['level'], 0)
        self.assertEqual(game['dataset'], old['dataset'])
        self.assertEqual(game['performance']['height'], 480)
        self.assertFalse(game['performance']['shadows'])
        self.assertNotIn('cpu_diagnostics', game['performance'])
        self.assertTrue(game['performance']['tie_cap_planets'])
        self.assertEqual(client.play_environment(game, '/tmp/session', '2')['RC_THREADS'], '1')
        self.assertEqual(old['performance']['height'], 192)

    def test_muos_face_buttons_match_playstation_positions(self):
        fields = dict(field.split(':', 1) for field in client.MUOS_GILRS_MAPPING.split(',')[2:] if ':' in field)
        self.assertEqual({key: fields[key] for key in ('a', 'b', 'x', 'y')},
                         {'a': 'b1', 'b': 'b0', 'x': 'b2', 'y': 'b3'})

    def test_interactive_game_uses_card_and_has_no_benchmark_exit(self):
        performance = {'seconds': 10, 'height': 192, 'aa': 'off', 'shadows': False,
                       'threads': 1, 'audio': True, 'play_script': '1-5:cross'}
        game = {'dataset': '/test-data', 'level': 6, 'performance': performance}
        env = client.play_environment(game, '/tmp/session', '1')
        self.assertEqual(env['RC_SAVE_DIR'], '/mnt/sdcard/rerac/port/memcard')
        self.assertEqual(env['RC_SETTINGS_FILE'], '/mnt/sdcard/rerac/port/settings.toml')
        self.assertEqual(env['RC_AUDIO'], '1')
        self.assertEqual(env['RC_DIRECT_PRESENT'], '1')
        self.assertEqual(env['RC_HANDHELD_EXIT_CHORD'], '1')
        for name in ('RC_LEVEL', 'RC_FRONTEND', 'RC_SCENE', 'RC_PLAY_SCRIPT',
                     'RC_PERF_SECONDS', 'RC_PERF_REPORT', 'RC_SCREENSHOT'):
            self.assertNotIn(name, env)
        with self.assertRaises(ValueError):
            client.play_environment(game, '/tmp/session', '3')

    def test_andromeda_ports_play_uses_sd1_and_accepts_only_its_loose_data(self):
        profile = client.MUOS_ANDROMEDA_PROFILE
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            dataset = root / 'gamedata'
            dataset.mkdir()
            game = {'dataset': str(dataset), 'level': 0}
            arguments = ['--data-dir', str(dataset)]
            with patch.dict(client.PORT_ROOTS, {profile: root}):
                env = client.play_environment(game, root, '2', profile)
                self.assertEqual(env['RC_SAVE_DIR'], str(root / 'memcard'))
                self.assertEqual(env['RC_SETTINGS_FILE'], str(root / 'settings.toml'))
                self.assertEqual(client.validate_game(game, root, arguments, port_profile=profile), dataset)
                original = {**game, 'dataset_id': 'a' * 64, 'receipt_sha256': 'b' * 64}
                self.assertEqual(client.validate_game(original, root, arguments, port_profile=profile), dataset)
                with self.assertRaises(ValueError):
                    client.validate_game(game, root, arguments)
                with self.assertRaises(ValueError):
                    client.validate_game({**game, 'dataset': str(root)}, root, arguments, port_profile=profile)

    def test_capture_and_performance_do_not_enable_render_profiler(self):
        game = {'dataset': '/test-data', 'level': 15}
        self.assertEqual(client.game_environment(game, '/tmp')['RC_RENDER_DIAG'], '0')
        performance = {'seconds': 10, 'height': 192, 'aa': 'off', 'shadows': False, 'threads': 1}
        self.assertEqual(client.game_environment({**game, 'performance': performance}, '/tmp')['RC_RENDER_DIAG'], '0')

    def test_planet_policy_is_bounded_typed_and_forwarded_only_with_preset(self):
        base = {'seconds': 10, 'height': 192, 'aa': 'off', 'shadows': False, 'threads': 1}
        policy = {'schema': 1, 'lod1': 260, 'terrain_u16': 256, 'prop_u16': 128}
        performance = {**base, 'tie_cap_planets': True, 'planet_policy': policy}
        env = client.game_environment({'dataset': '/test-data', 'level': 8, 'performance': performance}, '/tmp')
        self.assertEqual(env['RC_PLANET_PERFORMANCE_POLICY'], '1:260:256:128')
        with self.assertRaises(ValueError):
            client.validate_performance({**base, 'planet_policy': policy})
        for invalid in ({**policy, 'schema': True}, {**policy, 'lod1': -1},
                        {**policy, 'prop_u16': 0x80000}, {**policy, 'terrain_u16': 1},
                        {**policy, 'lod1': True}, {**policy, 'extra': 0}):
            with self.assertRaises(ValueError):
                client.validate_performance({**performance, 'planet_policy': invalid})

    def test_terrain_u16_requires_explicit_lod1(self):
        base = {'seconds': 10, 'height': 192, 'aa': 'off', 'shadows': False, 'threads': 1}
        with self.assertRaises(ValueError):
            client.validate_performance({**base, 'terrain_u16': True})
        with self.assertRaises(ValueError):
            client.validate_performance({**base, 'terrain_lod1': True, 'terrain_u16': 1})
        perf = {**base, 'terrain_lod1': True, 'terrain_u16': True}
        client.validate_performance(perf)
        env = client.game_environment({'dataset': '/test-data', 'level': 12, 'performance': perf}, '/tmp')
        self.assertEqual(env['RC_EXPERIMENTAL_TFRAG_U16'], '1')
        env = client.game_environment({'dataset': '/test-data', 'level': 12, 'performance': base}, '/tmp')
        self.assertNotIn('RC_EXPERIMENTAL_TFRAG_U16', env)
        env = client.game_environment({'dataset': '/test-data', 'level': 12, 'performance':
            {**base, 'tie_cap_planets': True, 'terrain_u16': False}}, '/tmp')
        self.assertEqual(env['RC_EXPERIMENTAL_TFRAG_U16'], '0')

    def test_planet_simplifier_uses_only_qualified_runtime_and_honors_overrides(self):
        base = {'seconds': 10, 'height': 192, 'aa': 'off', 'shadows': False, 'threads': 1,
                'tie_cap_planets': True}
        game = {'dataset': '/test-data', 'level': 5, 'performance': base}
        with patch.object(client, 'qualified_planet_simplifier', return_value=True):
            env = client.game_environment(game, '/tmp')
            self.assertEqual(env['RC_EXPERIMENTAL_PROP_SIMPLIFY'], 'auto')
            self.assertTrue(env['RC_PROP_SIMPLIFY_LIBRARY'].endswith('/compat/libmeshopt.so'))
            game['performance'] = {**base, 'prop_simplify': False, 'tie_guarded_hold': False, 'parallel_poses': False}
            env = client.game_environment(game, '/tmp')
            for name in ('RC_EXPERIMENTAL_PROP_SIMPLIFY', 'RC_TIE_GUARDED_HOLD', 'RC_PARALLEL_POSES'):
                self.assertEqual(env[name], '0')
        with patch.object(client, 'qualified_planet_simplifier', return_value=False):
            game['performance'] = base
            self.assertNotIn('RC_EXPERIMENTAL_PROP_SIMPLIFY', client.game_environment(game, '/tmp'))

    def test_planet_simplifier_variant_is_read_from_runtime_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime = root / 'runtime'
            runtime.mkdir()
            with patch.object(client, '__file__', str(runtime / 'client.py')):
                self.assertFalse(client.qualified_planet_simplifier())
                for variant, expected in [('quarter-error', True), ('quarter', False), ('standard', False)]:
                    (root / 'build-info.json').write_text(json.dumps({'prop_simplifier_variant': variant}))
                    self.assertEqual(client.qualified_planet_simplifier(), expected)

    def test_packed_terrain_is_opt_in(self):
        base = {'seconds': 10, 'height': 192, 'aa': 'off', 'shadows': False, 'threads': 1}
        game = {'dataset': '/test-data', 'level': 15, 'performance': base}
        self.assertNotIn('RC_EXPERIMENTAL_PACKED_TFRAG', client.game_environment(game, '/tmp'))
        game['performance'] = {**base, 'packed_tfrag': True}
        client.validate_performance(game['performance'])
        self.assertEqual(client.game_environment(game, '/tmp')['RC_EXPERIMENTAL_PACKED_TFRAG'], '1')
        with self.assertRaises(ValueError):
            client.validate_performance({**base, 'packed_tfrag': 1})

    def test_shared_slabs_require_fresh_indices(self):
        base = {'seconds': 10, 'height': 192, 'aa': 'off', 'shadows': False, 'threads': 1}
        with self.assertRaises(ValueError):
            client.validate_performance({**base, 'mesh_slab_shared': True})
        settings = {**base, 'mesh_slab_shared': True, 'fresh_world_indices': True}
        client.validate_performance(settings)
        env = client.game_environment({'dataset': '/test-data', 'level': 16, 'performance': settings}, '/tmp')
        self.assertEqual(env['RC_MESH_SLAB_SHARED'], '1')
        self.assertEqual(env['RC_WORLD_INDEX_FRESH'], '1')

    def test_experimental_prop_simplification_is_opt_in(self):
        base = {'seconds': 10, 'height': 192, 'aa': 'off', 'shadows': False, 'threads': 1}
        game = {'dataset': '/test-data', 'level': 16, 'performance': base}
        self.assertNotIn('RC_EXPERIMENTAL_PROP_SIMPLIFY', client.game_environment(game, '/tmp'))
        game['performance'] = {**base, 'prop_simplify': True}
        env = client.game_environment(game, '/tmp')
        self.assertEqual(env['RC_EXPERIMENTAL_PROP_SIMPLIFY'], '1')
        self.assertEqual(env['RC_PROP_SIMPLIFY_LIBRARY'], str(Path(client.__file__).parent / 'compat/libmeshopt.so'))
        game['performance'] = {**base, 'prop_simplify': True, 'prop_simplify_split_groups': True}
        self.assertEqual(client.game_environment(game, '/tmp')['RC_PROP_SIMPLIFY_SPLIT_GROUPS'], '1')
        with self.assertRaises(ValueError):
            client.validate_performance({**base, 'prop_simplify': 1})
        with self.assertRaises(ValueError):
            client.validate_performance({**base, 'prop_simplify_split_groups': True})

    def test_fixed_tie_raster_diagnostic_is_exact_and_bounded(self):
        source = (Path(__file__).resolve().parents[3] / 'crates/rc-engine/assets/shaders/tie.wgsl').read_bytes()
        modified = client.suppress_fixed_tie_raster(source)
        addition = (b'#ifdef RERAC_FIXED_BAKED_TIE\n'
                    b'    // Diagnostic only: keep selection and vertex work but clip fixed props.\n'
                    b'    out.position.x = abs(out.position.x) + 2.0 * abs(out.position.w) + 1.0;\n'
                    b'#endif\n')
        self.assertEqual(modified.count(addition), 1)
        self.assertEqual(modified.replace(addition, b'', 1), source)
        for bad in (b'', source + source, b'x' * (128 * 1024 + 1), 'not bytes'):
            with self.assertRaises(ValueError):
                client.suppress_fixed_tie_raster(bad)
        base = {'seconds': 10, 'height': 192, 'aa': 'off', 'shadows': False, 'threads': 1}
        self.assertTrue(client.validate_performance({**base, 'suppress_tie_raster': True})['suppress_tie_raster'])
        with self.assertRaises(ValueError):
            client.validate_performance({**base, 'suppress_tie_raster': 1})
        early = client.suppress_fixed_tie_raster(source, early=True)
        branch = (b'#ifdef RERAC_FIXED_BAKED_TIE\n'
                  b'    out.position = vec4<f32>(2.0, 2.0, 2.0, 1.0);\n'
                  b'    return out;\n#else\n')
        self.assertEqual(early.count(branch), 1)
        self.assertTrue(client.validate_performance({**base, 'suppress_tie_vertices': True})['suppress_tie_vertices'])
        with self.assertRaises(ValueError):
            client.validate_performance({**base, 'suppress_tie_vertices': True, 'suppress_tie_raster': True})
        with self.assertRaises(ValueError):
            client.suppress_fixed_tie_raster(source, early=1)
        bank_free = client.suppress_fixed_tie_raster(source, bank_free=True)
        self.assertIn(b'let lod = vec4<u32>(vlod, 0u, 0u, 0u);', bank_free)
        self.assertIn(b'fog_factor = trunc(max(min(max(in.depth, 0.0) * fp.x + fp.y, fp.w), fp.z)) / 255.0;', bank_free)
        self.assertNotIn(b'let packed = fixed_tie_lods.words[word >> 2u][word & 3u];', bank_free)
        self.assertTrue(client.validate_performance({**base, 'approx_tie_fog': True})['approx_tie_fog'])
        with self.assertRaises(ValueError):
            client.validate_performance({**base, 'approx_tie_fog': True, 'suppress_tie_raster': True})
        with self.assertRaises(ValueError):
            client.suppress_fixed_tie_raster(source, early=True, bank_free=True)
        position = client.suppress_fixed_tie_raster(source, position_only=True)
        self.assertIn(b'out.position = position_world_to_clip(v.position);\n    out.position.x = abs(out.position.x)', position)
        self.assertTrue(client.validate_performance({**base, 'position_only_tie': True})['position_only_tie'])
        with self.assertRaises(ValueError):
            client.validate_performance({**base, 'position_only_tie': True, 'approx_tie_fog': True})
        clip = client.suppress_fixed_tie_raster(source, clip_depth=True)
        self.assertIn(b'out.depth = out.position.w * 1024.0;', clip)
        self.assertTrue(client.validate_performance({**base, 'clip_tie_depth': True})['clip_tie_depth'])
        with self.assertRaises(ValueError):
            client.validate_performance({**base, 'clip_tie_depth': True, 'position_only_tie': True})
        mip = client.suppress_fixed_tie_raster(source, fixed_mip=True)
        self.assertIn(b'out.k = -256.0;', mip)
        self.assertIn(b'textureSampleLevel(tex, tex_sampler, uv, i32(metadata & 255u), level)', mip)
        self.assertTrue(client.validate_performance({**base, 'fixed_tie_mip': True})['fixed_tie_mip'])
        with self.assertRaises(ValueError):
            client.validate_performance({**base, 'fixed_tie_mip': True, 'clip_tie_depth': True})

    def test_muos_mapping_resolves_to_firmware_linux_codes_in_gilrs_order(self):
        # Distilled hardware contract: the firmware's first three SDL buttons
        # are ESC/volume keys; gilrs puts them after the actual BTN_* codes.
        # Comparing Linux codes catches an incorrectly copied SDL index row.
        buttons = [*range(304, 317), 354, 1, 114, 115]
        axes = [2, 3, 4, 5, 16, 17]
        row = client.platform_environment(client.MUOS_PROFILE)['SDL_GAMECONTROLLERCONFIG']
        guid, name, *fields = row.rstrip(',').split(',')
        self.assertEqual(guid, '19000000010000000100000000010000')
        self.assertEqual(name, 'muOS-Keys')
        mapping = dict(field.split(':', 1) for field in fields)
        expected_buttons = {'a': 305, 'b': 304, 'x': 306, 'y': 307,
                            'leftshoulder': 308, 'rightshoulder': 309,
                            'lefttrigger': 314, 'righttrigger': 315,
                            'guide': 312, 'start': 311, 'back': 310,
                            'leftstick': 313, 'rightstick': 316}
        for key, code in expected_buttons.items():
            self.assertEqual(buttons[int(mapping[key][1:])], code, key)
        for key, code in {'leftx': 2, 'lefty': 3, 'rightx': 4, 'righty': 5}.items():
            self.assertEqual(axes[int(mapping[key][1:])], code, key)
        self.assertEqual({key: mapping[key] for key in ['dpup', 'dpleft', 'dpright', 'dpdown']},
                         {'dpup': 'h0.1', 'dpleft': 'h0.8', 'dpright': 'h0.2', 'dpdown': 'h0.4'})
        self.assertNotIn('volumeup', mapping)
        self.assertNotIn('volumedown', mapping)
        self.assertEqual(mapping['platform'], 'Linux')

    def test_andromeda_uses_virtual_pad_and_playstation_positions(self):
        row = client.platform_environment(client.MUOS_ANDROMEDA_PROFILE)['SDL_GAMECONTROLLERCONFIG']
        guid, name, *fields = row.rstrip(',').split(',')
        self.assertEqual((guid, name), ('060000006d750000060700006f730000', 'muOS-Keys'))
        mapping = dict(field.split(':', 1) for field in fields)
        buttons = (304, 305, 307, 308, *range(310, 319))
        expected_codes = {'a': 305, 'b': 304, 'x': 308, 'y': 307,
                          'leftshoulder': 310, 'rightshoulder': 311,
                          'lefttrigger': 312, 'righttrigger': 313,
                          'back': 314, 'start': 315, 'guide': 316,
                          'leftstick': 317, 'rightstick': 318}
        for key, code in expected_codes.items():
            self.assertEqual(buttons[int(mapping[key][1:])], code, key)

    def test_board_mapping_is_explicit_and_does_not_import_user_overrides(self):
        with tempfile.TemporaryDirectory() as temp:
            bundle, egl, sdl, _ = self.fixture(Path(temp))
            with patch.dict(os.environ, {'SDL_GAMECONTROLLERCONFIG': 'foreign mapping', 'PIPEWIRE_RUNTIME_DIR': '/foreign-audio', 'PIPEWIRE_REMOTE': 'foreign', 'ALSA_CONFIG_PATH': '/foreign.conf', 'PULSE_SERVER': 'foreign'}, clear=True):
                ordinary = client.environment(bundle, ':0', egl, sdl)
                adapted = client.environment(bundle, ':0', egl, sdl, platform_profile=client.MUOS_PROFILE)
            self.assertNotIn('SDL_GAMECONTROLLERCONFIG', ordinary)
            self.assertNotIn('PIPEWIRE_RUNTIME_DIR', ordinary)
            self.assertEqual(adapted['SDL_GAMECONTROLLERCONFIG'], client.MUOS_GILRS_MAPPING)
            self.assertEqual(adapted['PIPEWIRE_RUNTIME_DIR'], '/run')
            for key in ['PIPEWIRE_REMOTE', 'ALSA_CONFIG_PATH', 'PULSE_SERVER']:
                self.assertNotIn(key, ordinary)
                self.assertNotIn(key, adapted)
            with self.assertRaises(ValueError):
                client.environment(bundle, ':0', egl, sdl, platform_profile='unverified-board')

    def game_fixture(self, root):
        identifier = 'a' * 64
        dataset = root / 'datasets' / ('sha256-' + identifier)
        dataset.mkdir(parents=True)
        receipt = dataset / 'dataset.json'
        receipt.write_text(json.dumps({'kind': 'rerac-immutable-device-dataset', 'dataset_id': identifier, 'device_path': str(dataset)}))
        game = {'dataset': str(dataset), 'dataset_id': identifier, 'receipt_sha256': hashlib.sha256(receipt.read_bytes()).hexdigest(), 'level': 1}
        return game, dataset, ['--data-dir', str(dataset)]

    def test_game_capture_rejects_arbitrary_environment_paths_and_output_reuse(self):
        for mode in ['extra-env', 'foreign-dataset', 'level-bool', 'level-range', 'arguments', 'receipt-format', 'capture-exists', 'capture-link']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                root = Path(temp)
                game, dataset, arguments = self.game_fixture(root)
                with patch.object(client, 'DATASETS', dataset.parent):
                    self.assertEqual(client.validate_game(game, root, arguments), dataset)
                    if mode == 'extra-env':
                        game['RC_SAVE_DIR'] = '/user-card'
                    elif mode == 'foreign-dataset':
                        game['dataset'] = str(root)
                    elif mode == 'level-bool':
                        game['level'] = True
                    elif mode == 'level-range':
                        game['level'] = 19
                    elif mode == 'arguments':
                        arguments += ['--foreign']
                    elif mode == 'receipt-format':
                        game['receipt_sha256'] = 'invalid'
                    elif mode == 'capture-exists':
                        (root / 'frame.png').write_bytes(b'preserve capture')
                    else:
                        (root / 'frame.png').symlink_to(root / 'nonexistent')
                    with self.assertRaises(ValueError):
                        client.validate_game(game, root, arguments)

    def test_nebula_prop_simplifier_is_explicit_and_level_scoped(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            game, dataset, arguments = self.game_fixture(root)
            game['level'] = 6
            game['performance'] = {'seconds': 10, 'height': 192, 'aa': 'off', 'shadows': False,
                                   'threads': 1, 'prop_simplify': True}
            with patch.object(client, 'DATASETS', dataset.parent):
                self.assertEqual(client.validate_game(game, root, arguments), dataset)
                game['level'] = 5
                with self.assertRaises(ValueError):
                    client.validate_game(game, root, arguments)
                game['level'] = 6
                game['performance']['omit_ties'] = True
                with self.assertRaises(ValueError):
                    client.validate_game(game, root, arguments)

    def test_game_capture_does_not_reread_dataset_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            game, dataset, arguments = self.game_fixture(root)
            (dataset / 'dataset.json').unlink()
            with patch.object(client, 'DATASETS', dataset.parent):
                self.assertEqual(client.validate_game(game, root, arguments), dataset)

    def test_game_mount_requires_the_actual_owned_worker_before_any_mount(self):
        with patch.object(client.namespaces, 'require_worker', side_effect=RuntimeError('foreign scope')), patch.object(client.namespaces, 'Linux') as linux, self.assertRaises(RuntimeError):
            client.mount_game({}, Path('/unused'), [], {})
        linux.assert_not_called()

    def test_performance_uses_normal_clock_and_keeps_storage_isolated(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            game,dataset,arguments = self.game_fixture(root)
            game['performance'] = {'seconds':45,'height':300,'aa':'off','shadows':False,'threads':3}
            with patch.object(client, 'DATASETS', dataset.parent):
                client.validate_game(game,root,arguments)
                env=client.game_environment(game,root)
                self.assertNotIn('RC_SCREENSHOT_FRAME',env)
                self.assertNotIn('RC_DETERMINISTIC',env)
                self.assertEqual(env['RC_PERF_SECONDS'],'45')
                self.assertEqual(env['RC_RESOLUTION'],'300')
                self.assertEqual(env['WGPU_GLES_TIMINGS'],'1')
                self.assertNotIn('RC_MOBY_METAL', env)
                self.assertTrue(all(env[k]=='0' for k in ['RC_AUDIO','RC_SETTINGS_FILE','RC_SAVE_DIR','RC_CACHE']))
                game['performance']['fixed_prop_u16_indices'] = True
                client.validate_game(game, root, arguments)
                game['level'] = 2
                client.validate_game(game, root, arguments)
                game['level'] = 3
                client.validate_game(game, root, arguments)
                game['level'] = 16
                client.validate_game(game, root, arguments)
                game['level'] = 9
                client.validate_game(game, root, arguments)
                game['level'] = 11
                client.validate_game(game, root, arguments)
                game['level'] = 12
                client.validate_game(game, root, arguments)
                game['level'] = 13
                client.validate_game(game, root, arguments)
                game['level'] = 18
                client.validate_game(game, root, arguments)
                game['level'] = 15
                client.validate_game(game, root, arguments)
                game['level'] = 6
                client.validate_game(game, root, arguments)
                game['performance'].pop('fixed_prop_u16_indices')
                game['performance'].update(terrain_lod1=True, terrain_u16=True)
                for level in (2, 3, 12, 13, 18):
                    game['level'] = level
                    client.validate_game(game, root, arguments)
                game['level'] = 5
                client.validate_game(game, root, arguments)
                game['level'] = 19
                with self.assertRaises(ValueError):
                    client.validate_game(game, root, arguments)
                game['performance'].pop('terrain_u16')
                game['performance'].pop('terrain_lod1')
                game['level'] = 1
                game['performance'].update(tie_cap_200=True, kalebo_selective_prop_cap=True)
                with self.assertRaises(ValueError):
                    client.validate_game(game, root, arguments)
                game['level'] = 16
                client.validate_game(game, root, arguments)
                self.assertEqual(client.game_environment(game, root)['RC_KALEBO_SELECTIVE_PROP_CAP'], '1')
                game['performance'].pop('tie_cap_200')
                game['performance'].pop('kalebo_selective_prop_cap')
                (root/'performance.json').write_text('preserve existing measurement')
                with self.assertRaises(ValueError):client.validate_game(game,root,arguments)
            original=game['performance']
            client.validate_performance({**original, 'height':192})
            client.validate_performance({**original, 'height':160})
            game['performance'] = {**original, 'pipeline_trace': True}
            self.assertEqual(client.game_environment(game, root)['RC_PIPELINE_TRACE'], '1')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'pipeline_trace': 1})
            game['performance'] = {**original, 'async_pipelines': True}
            self.assertEqual(client.game_environment(game, root)['RC_PIPELINE_SYNC'], '0')
            game['performance'] = {**original, 'async_pipelines': False}
            self.assertEqual(client.game_environment(game, root)['RC_PIPELINE_SYNC'], '1')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'async_pipelines': 1})
            game['performance'] = {**original, 'gl_shader_trace': True}
            self.assertIn('wgpu_hal::gles::device=debug', client.game_environment(game, root)['RUST_LOG'])
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'gl_shader_trace': 1})
            game['performance'] = {**original, 'moby_prewarm': True}
            self.assertEqual(client.game_environment(game, root)['RC_MOBY_PREWARM'], '1')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'moby_prewarm': 1})
            game['performance'] = {**original, 'three_tick_budget': True}
            self.assertEqual(client.game_environment(game, root)['RC_THREE_TICK_BUDGET'], '1')
            game['performance'] = {**original, 'three_tick_budget': False}
            self.assertNotIn('RC_THREE_TICK_BUDGET', client.game_environment(game, root))
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'three_tick_budget': 1})
            game['performance'] = {**original, 'recover_frame_debt': True}
            self.assertEqual(client.game_environment(game, root)['RC_RECOVER_FRAME_DEBT'], '1')
            game['performance'] = {**original, 'recover_frame_debt': False}
            self.assertNotIn('RC_RECOVER_FRAME_DEBT', client.game_environment(game, root))
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'recover_frame_debt': 1})
            game['performance'] = {**original, 'audio': True, 'recover_gentle': True}
            self.assertEqual(client.game_environment(game, root)['RC_RECOVER_GENTLE'], '1')
            game['performance'] = {**original, 'recover_gentle': False}
            self.assertNotIn('RC_RECOVER_GENTLE', client.game_environment(game, root))
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'audio': True, 'recover_gentle': 1})
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'recover_gentle': True})
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'audio': True, 'recover_gentle': True, 'recover_frame_debt': True})
            game['performance'] = {**original, 'seed_umbris_bolt_parts': True}
            self.assertEqual(client.game_environment(game, root)['RC_SEED_UMBRIS_BOLT_PARTS'], '1')
            game['performance'] = {**original, 'seed_umbris_bolt_parts': False}
            self.assertNotIn('RC_SEED_UMBRIS_BOLT_PARTS', client.game_environment(game, root))
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'seed_umbris_bolt_parts': 1})
            game['performance'] = {**original, 'defer_late_pipeline_trims': True}
            self.assertEqual(client.game_environment(game, root)['RC_DEFER_LATE_PIPELINE_TRIMS'], '1')
            game['performance'] = {**original, 'defer_late_pipeline_trims': False}
            self.assertNotIn('RC_DEFER_LATE_PIPELINE_TRIMS', client.game_environment(game, root))
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'defer_late_pipeline_trims': 1})
            game['performance'] = {**original, 'trim_scene_plugins': True}
            self.assertEqual(client.game_environment(game, root)['RC_TRIM_UNUSED_SCENE_PLUGINS'], '1')
            game['performance'] = {**original, 'trim_scene_plugins': False}
            self.assertNotIn('RC_TRIM_UNUSED_SCENE_PLUGINS', client.game_environment(game, root))
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'trim_scene_plugins': 1})
            game['performance'] = {**original, 'trim_unused_text': True}
            self.assertEqual(client.game_environment(game, root)['RC_TRIM_UNUSED_TEXT'], '1')
            game['performance'] = {**original, 'trim_unused_text': False}
            self.assertNotIn('RC_TRIM_UNUSED_TEXT', client.game_environment(game, root))
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'trim_unused_text': 1})
            game['performance'] = {**original, 'tie_cap_200': True}
            self.assertEqual(client.game_environment(game, root)['RC_TIE_MAX_DISTANCE'], '200')
            game['performance'] = {**original, 'tie_cap_200': False}
            self.assertNotIn('RC_TIE_MAX_DISTANCE', client.game_environment(game, root))
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'tie_cap_200': 1})
            game['performance'] = {**original, 'tie_cap_120': True}
            self.assertEqual(client.game_environment(game, root)['RC_TIE_MAX_DISTANCE'], '120')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'tie_cap_120': True, 'tie_cap_200': True})
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'tie_cap_120': 1})
            game['performance'] = {**original, 'tie_cap_100': True}
            self.assertEqual(client.game_environment(game, root)['RC_TIE_MAX_DISTANCE'], '100')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'tie_cap_100': 1})
            for existing in ('tie_cap_120', 'tie_cap_200', 'tie_cap_planets'):
                with self.assertRaises(ValueError):
                    client.validate_performance({**original, 'tie_cap_100': True, existing: True})
            game['performance'] = {**original, 'tie_cap_160': True}
            self.assertEqual(client.game_environment(game, root)['RC_TIE_MAX_DISTANCE'], '160')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'tie_cap_160': 1})
            for existing in ('tie_cap_100', 'tie_cap_120', 'tie_cap_200', 'tie_cap_planets'):
                with self.assertRaises(ValueError):
                    client.validate_performance({**original, 'tie_cap_160': True, existing: True})
            game['performance'] = {**original, 'tie_cap_planets': True}
            self.assertEqual(client.game_environment(game, root)['RC_TIE_MAX_DISTANCE'], 'planet-performance')
            game['performance'] = {**original, 'tie_cap_planets': False}
            self.assertNotIn('RC_TIE_MAX_DISTANCE', client.game_environment(game, root))
            for existing in ('tie_cap_120', 'tie_cap_200'):
                with self.assertRaises(ValueError):
                    client.validate_performance({**original, existing: True, 'tie_cap_planets': True})
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'tie_cap_planets': 1})
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'kalebo_selective_prop_cap': True})
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'kalebo_selective_prop_cap': 1, 'tie_cap_200': True})
            game['performance'] = {**original, 'grid_height_uniform': True}
            self.assertEqual(client.game_environment(game, root)['RC_GRID_HEIGHT_UNIFORM'], '1')
            game['performance'] = {**original, 'grid_height_uniform': False}
            self.assertNotIn('RC_GRID_HEIGHT_UNIFORM', client.game_environment(game, root))
            game['performance'] = {**original, 'tie_cap_planets': True, 'grid_height_uniform': False}
            self.assertEqual(client.game_environment(game, root)['RC_GRID_HEIGHT_UNIFORM'], '0')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'grid_height_uniform': 1})
            game['performance'] = {**original, 'tie_cap_planets': True, 'terrain_lod1': False}
            self.assertEqual(client.game_environment(game, root)['RC_TFRAG_FIXED_LOD1'], '0')
            game['performance'] = {**original, 'tie_cap_planets': True}
            self.assertNotIn('RC_TFRAG_FIXED_LOD1', client.game_environment(game, root))
            game['performance'] = {**original, 'world_index_relevant_keys': True}
            self.assertEqual(client.game_environment(game, root)['RC_WORLD_INDEX_RELEVANT_KEYS'], '1')
            game['performance'] = {**original, 'world_index_relevant_keys': False}
            self.assertNotIn('RC_WORLD_INDEX_RELEVANT_KEYS', client.game_environment(game, root))
            game['performance'] = {**original, 'tie_cap_planets': True, 'world_index_relevant_keys': False}
            self.assertEqual(client.game_environment(game, root)['RC_WORLD_INDEX_RELEVANT_KEYS'], '0')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'world_index_relevant_keys': 1})
            game['performance'] = {**original, 'fresh_world_indices': True}
            self.assertEqual(client.game_environment(game, root)['RC_WORLD_INDEX_FRESH'], '1')
            game['performance'] = {**original, 'fresh_world_indices': False}
            self.assertNotIn('RC_WORLD_INDEX_FRESH', client.game_environment(game, root))
            game['performance'] = {**original, 'tie_cap_planets': True, 'fresh_world_indices': False}
            self.assertEqual(client.game_environment(game, root)['RC_WORLD_INDEX_FRESH'], '0')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'fresh_world_indices': 1})
            game['performance'] = {**original, 'fixed_prop_u16_indices': True}
            self.assertEqual(client.game_environment(game, root)['RC_FIXED_PROP_U16_INDICES'], '1')
            game['performance'] = {**original, 'fixed_prop_u16_indices': False}
            self.assertNotIn('RC_FIXED_PROP_U16_INDICES', client.game_environment(game, root))
            game['performance'] = {**original, 'tie_cap_planets': True, 'fixed_prop_u16_indices': False}
            self.assertEqual(client.game_environment(game, root)['RC_FIXED_PROP_U16_INDICES'], '0')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'fixed_prop_u16_indices': 1})
            game['performance'] = {**original, 'omit_ties': True}
            self.assertEqual(client.game_environment(game, root)['RC_NO_TIES'], '1')
            game['performance'] = {**original, 'omit_ties': False}
            self.assertNotIn('RC_NO_TIES', client.game_environment(game, root))
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'omit_ties': 1})
            game['performance'] = {**original, 'tie_guarded_hold': True}
            self.assertEqual(client.game_environment(game, root)['RC_TIE_GUARDED_HOLD'], '1')
            game['performance'] = {**original, 'tie_guarded_hold': False}
            self.assertNotIn('RC_TIE_GUARDED_HOLD', client.game_environment(game, root))
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'tie_guarded_hold': 1})
            game['performance'] = {**original, 'world_lod_motion_hold': True}
            self.assertEqual(client.game_environment(game, root)['RC_WORLD_LOD_MOTION_HOLD'], '1')
            game['performance'] = {**original, 'world_lod_motion_hold': False}
            self.assertNotIn('RC_WORLD_LOD_MOTION_HOLD', client.game_environment(game, root))
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'world_lod_motion_hold': 1})
            game['performance'] = {**original, 'moby_prewarm': True, 'moby_fade_prewarm': True}
            self.assertEqual(client.game_environment(game, root)['RC_MOBY_FADE_PREWARM'], '1')
            game['performance'] = {**original, 'tie_cap_planets': True, 'moby_fade_prewarm': False}
            env = client.game_environment(game, root)
            self.assertEqual(env['RC_MOBY_FADE_PREWARM'], '0')
            self.assertNotIn('RC_MOBY_PREWARM', env)
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'moby_fade_prewarm': True})
            game['performance'] = {**original, 'moby_prewarm': True, 'moby_fade_prewarm': True,
                                   'moby_translucent_prewarm': True}
            self.assertEqual(client.game_environment(game, root)['RC_MOBY_TRANSLUCENT_PREWARM'], '1')
            game['performance']['moby_ordinary_prewarm'] = True
            self.assertEqual(client.game_environment(game, root)['RC_MOBY_ORDINARY_PREWARM'], '1')
            game['performance']['moby_ordinary_prewarm'] = False
            self.assertEqual(client.game_environment(game, root)['RC_MOBY_ORDINARY_PREWARM'], '0')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'moby_ordinary_prewarm': True})
            with self.assertRaises(ValueError):
                client.validate_performance({**game['performance'], 'moby_ordinary_prewarm': 1})
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'moby_prewarm': True, 'moby_translucent_prewarm': True})
            game['performance'] = {**original, 'sparse_attach_palette': True}
            self.assertEqual(client.game_environment(game, root)['RC_SPARSE_ATTACH_PALETTE'], '1')
            game['performance'] = {**original, 'sparse_attach_palette': False}
            self.assertNotIn('RC_SPARSE_ATTACH_PALETTE', client.game_environment(game, root))
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'sparse_attach_palette': 1})
            for option, variable in [('sea_skip_pool_l2', 'RC_SEA_SKIP_POOL_L2'), ('ocean_hold', 'RC_OCEAN_HOLD'), ('pool_motion_bank', 'RC_POOL_MOTION_BANK')]:
                game['performance'] = {**original, option: True}
                self.assertEqual(client.game_environment(game, root)[variable], '1')
                game['performance'] = {**original, option: False}
                self.assertNotIn(variable, client.game_environment(game, root))
                with self.assertRaises(ValueError):
                    client.validate_performance({**original, option: 1})
            game['performance'] = {**original, 'play_script': '0-179:stick 0 -1'}
            self.assertEqual(client.game_environment(game, root)['RC_PLAY_SCRIPT'], '0-179:stick 0 -1')
            for script in ('', '0:stick 0 -1\n', 'a' * 1025, 1):
                with self.assertRaises(ValueError):
                    client.validate_performance({**original, 'play_script': script})
            game['performance'] = {**original, 'reduce_kalebo_traffic': True}
            self.assertEqual(client.game_environment(game, root)['RC_REDUCE_KALEBO_TRAFFIC'], '1')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'reduce_kalebo_traffic': 1})
            game['performance'] = {**original, 'fast_effects': True}
            self.assertEqual(client.game_environment(game, root)['RC_FAST_EFFECTS'], '1')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'fast_effects': 1})
            game['performance'] = {**original, 'spatial_moby_palette': True}
            self.assertEqual(client.game_environment(game, root)['RC_SPATIAL_MOBY_PALETTE'], '1')
            game['performance'] = {**original, 'spatial_moby_palette': False}
            self.assertEqual(client.game_environment(game, root)['RC_SPATIAL_MOBY_PALETTE'], '0')
            game['performance'] = {**original, 'tie_cap_planets': True}
            self.assertEqual(client.game_environment(game, root)['RC_SPATIAL_MOBY_PALETTE'], '1')
            previous_level = game['level']
            game['level'] = 0  # The flag also survives a later transition to Gaspar.
            self.assertEqual(client.game_environment(game, root)['RC_SPATIAL_MOBY_PALETTE'], '1')
            game['level'] = previous_level
            game['performance'] = {**original, 'tie_cap_planets': True, 'spatial_moby_palette': False}
            self.assertEqual(client.game_environment(game, root)['RC_SPATIAL_MOBY_PALETTE'], '0')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'spatial_moby_palette': 1})
            game['performance'] = {**original, 'dense_dynamic_palette': True}
            self.assertEqual(client.game_environment(game, root)['RC_DENSE_DYNAMIC_PALETTE_SCREEN'], '1')
            game['performance'] = {**original, 'dense_dynamic_palette': True, 'dense_dynamic_palette_variable': True}
            client.validate_performance(game['performance'])
            self.assertEqual(client.game_environment(game, root)['RC_DENSE_DYNAMIC_VARIABLE_SCREEN'], '1')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'dense_dynamic_palette_variable': True})
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'dense_dynamic_palette': True, 'dense_dynamic_palette_variable': 1})
            game['performance'] = {**original, 'tie_cap_planets': True, 'dense_dynamic_palette_variable': False}
            self.assertEqual(client.game_environment(game, root)['RC_DENSE_DYNAMIC_VARIABLE_SCREEN'], '0')
            game['performance'] = {**original, 'tie_cap_planets': True, 'dense_dynamic_palette_auto': True,
                                   'dense_dynamic_palette_variable_auto': True}
            client.validate_performance(game['performance'])
            self.assertNotIn('RC_DENSE_DYNAMIC_VARIABLE_SCREEN', client.game_environment(game, root))
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'dense_dynamic_palette_variable_auto': True})
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'tie_cap_planets': True, 'dense_dynamic_palette': False,
                                             'dense_dynamic_palette_variable_auto': True})
            game['performance'] = {**original, 'dense_dynamic_palette': False}
            self.assertEqual(client.game_environment(game, root)['RC_DENSE_DYNAMIC_PALETTE_SCREEN'], '0')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'dense_dynamic_palette': 1})
            game['performance'] = {**original, 'tie_cap_planets': True, 'dense_dynamic_palette_auto': True}
            self.assertNotIn('RC_DENSE_DYNAMIC_PALETTE_SCREEN', client.game_environment(game, root))
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'dense_dynamic_palette_auto': True})
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'tie_cap_planets': True, 'dense_dynamic_palette_auto': True, 'dense_dynamic_palette': False})
            game['performance'] = {**original, 'disable_gizmos': True}
            self.assertEqual(client.game_environment(game, root)['RC_DISABLE_GIZMOS'], '1')
            game['performance'] = {**original, 'disable_gizmos': False}
            self.assertEqual(client.game_environment(game, root)['RC_DISABLE_GIZMOS'], '0')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'disable_gizmos': 1})
            game['performance'] = {**original, 'trim_postprocess': True}
            self.assertEqual(client.game_environment(game, root)['RC_TRIM_UNUSED_POSTPROCESS'], '1')
            game['performance'] = {**original, 'trim_postprocess': False}
            self.assertEqual(client.game_environment(game, root)['RC_TRIM_UNUSED_POSTPROCESS'], '0')
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'trim_postprocess': 1})
            game['performance'] = {**original, 'disable_actor_arrays': True}
            self.assertEqual(client.game_environment(game, root)['RC_ACTOR_TEXTURE_ARRAYS'], '0')
            game['performance'] = {**original, 'disable_actor_arrays': False}
            self.assertNotIn('RC_ACTOR_TEXTURE_ARRAYS', client.game_environment(game, root))
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'disable_actor_arrays': 1})
            game['performance'] = {**original, 'cpu_diagnostics': True, 'disable_water': True, 'disable_moby_metal': True, 'direct_present': True, 'whole_system_timings': True, 'minimal_detail': True, 'terrain_lod1': True, 'omit_shrubs': True, 'omit_sea': True, 'simple_sea': True, 'no_light': True, 'reuse_mesh_vertices': True, 'reuse_mesh_indices': True, 'reduce_distant_sparks': True, 'skip_hidden_hero_palette': True, 'large_retained_fx': True, 'sky_batch': True, 'audio': True, 'audio_linear': True, 'audio_profile': True, 'audio_async': True, 'audio_async_profile': True, 'extract_profile': True, 'extract_single_thread': True, 'moby_prefetch': True}
            client.validate_performance(game['performance'])
            diagnostics = client.game_environment(game, root)
            self.assertEqual(diagnostics['RC_CPU_DIAGNOSTICS'], '1')
            self.assertEqual(diagnostics['WGPU_GLES_COMMAND_TIMINGS'], '1')
            self.assertEqual(diagnostics['RC_WATER'], '0')
            self.assertEqual(diagnostics['RC_MOBY_METAL'], '0')
            self.assertEqual(diagnostics['RC_DIRECT_PRESENT'], '1')
            self.assertEqual(diagnostics['RC_HANDHELD_MINIMAL_DETAIL'], '1')
            self.assertEqual(diagnostics['RC_TFRAG_FIXED_LOD1'], '1')
            self.assertEqual(diagnostics['RC_NO_SHRUBS'], '1')
            self.assertEqual(diagnostics['RC_SEA'], '0')
            self.assertEqual(diagnostics['RC_SIMPLE_SEA'], '1')
            self.assertEqual(diagnostics['RC_NO_LIGHT'], '1')
            self.assertEqual(diagnostics['RC_MESH_REUSE_VERTEX'], '1')
            self.assertEqual(diagnostics['RC_MESH_REUSE_INDEX'], '1')
            self.assertEqual(diagnostics['RC_REDUCE_DISTANT_SPARKS'], '1')
            self.assertEqual(diagnostics['RC_SKIP_HIDDEN_HERO_PALETTE'], '1')
            self.assertEqual(diagnostics['RC_LARGE_RETAINED_FX'], '1')
            self.assertEqual(diagnostics['RC_SKY_BATCH'], '1')
            self.assertEqual(diagnostics['RC_AUDIO'], '1')
            self.assertEqual(diagnostics['RC_AUDIO_LINEAR'], '1')
            self.assertEqual(diagnostics['RC_AUDIO_PROFILE'], '1')
            self.assertEqual(diagnostics['RC_AUDIO_ASYNC'], '1')
            self.assertEqual(diagnostics['RC_AUDIO_ASYNC_PROFILE'], '1')
            self.assertEqual(diagnostics['RC_EXTRACT_PROFILE'], '1')
            self.assertEqual(diagnostics['RC_EXTRACT_SINGLE_THREAD'], '1')
            self.assertEqual(diagnostics['RC_MOBY_PREFETCH'], '1')
            self.assertEqual(diagnostics['RC_WHOLE_SYSTEM_TIMINGS'], '1')
            for key,value in [('seconds',True),('seconds',9),('seconds',1801),('height',True),('height',1),('height',128),('aa','foreign'),('shadows',1),('threads',True),('threads',9),('cpu_diagnostics',1),('disable_water',1),('disable_moby_metal',1),('direct_present',1),('whole_system_timings',1),('minimal_detail',1),('terrain_lod1',1),('omit_shrubs',1),('omit_sea',1),('simple_sea',1),('no_light',1),('reuse_mesh_vertices',1),('reuse_mesh_indices',1),('reduce_distant_sparks',1),('skip_hidden_hero_palette',1),('large_retained_fx',1),('sky_batch',1),('audio',1),('audio_linear',1),('audio_profile',1),('extract_profile',1),('extract_single_thread',1),('RC_SAVE_DIR','/user-card')]:
                with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                    client.validate_performance({**original,key:value})
            for key in ('audio_linear', 'audio_profile', 'audio_async', 'audio_async_profile'):
                with self.subTest(key=key), self.assertRaises(ValueError):
                    client.validate_performance({**original, 'audio': False, key: True})
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'audio': True, 'audio_async_profile': True, 'audio_async': False})
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'moby_prefetch': 1})
            game['performance'] = {**original, 'parallel_poses': True}
            self.assertEqual(client.game_environment(game, root)['RC_PARALLEL_POSES'], '1')
            game['performance'] = {**original, 'parallel_poses': False}
            self.assertNotIn('RC_PARALLEL_POSES', client.game_environment(game, root))
            with self.assertRaises(ValueError):
                client.validate_performance({**original, 'parallel_poses': 1})

    def fixture(self, root):
        bundle = root / 'runtime'
        crusty = bundle / 'lib_aarch64/graphics/crusty_x11egl/libcrusty.so'
        crusty.parent.mkdir(parents=True)
        crusty.write_bytes(b'synthetic pinned client library')
        for name in ['share/X11/locale/compose.dir', 'share/X11/locale/en_US.UTF-8/Compose']:
            path = bundle / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'synthetic pinned Compose data')
        egl, sdl = root / 'libMali.so', root / 'libSDL2.so'
        egl.write_bytes(b'synthetic OS driver')
        sdl.write_bytes(b'synthetic OS SDL')
        return bundle, egl, sdl, crusty

    def test_only_client_gets_crusty_and_mesa_or_user_overrides_are_removed(self):
        with tempfile.TemporaryDirectory() as temp:
            bundle, egl, sdl, crusty = self.fixture(Path(temp))
            with patch.dict(os.environ, {'LD_PRELOAD': '/foreign.so', 'LD_LIBRARY_PATH': '/foreign', 'DISPLAY': ':user', 'WAYLAND_DISPLAY': 'user', 'WAYLAND_SOCKET': '42', 'WGPU_BACKEND': 'vulkan', 'MESA_GLES_VERSION_OVERRIDE': '9.9', 'SDL_VIDEODRIVER': 'x11', 'SDL_ASSERT': 'always_ignore', 'LIBGL_ALWAYS_SOFTWARE': '1', 'GALLIUM_DRIVER': 'llvmpipe', 'CRUSTY_EGLVER': 'fake', 'RC_SAVE_DIR': '/real-card'}, clear=True):
                env = client.environment(bundle, ':2', egl, sdl, sdl_settings={'SDL_ROTATION': '0', 'SDL_BLITTER_DISABLED': '1'})
            self.assertEqual(env['LD_PRELOAD'], str(crusty))
            self.assertEqual(env['DISPLAY'], ':2')
            self.assertNotIn('WAYLAND_DISPLAY', env)
            self.assertNotIn('WAYLAND_SOCKET', env)
            self.assertEqual(env['CRUSTY_WLDISP'], 'wayland-rerac')
            self.assertEqual(env['LC_ALL'], 'C.UTF-8')
            self.assertEqual(env['XLOCALEDIR'], '/tmp/share/X11/locale')
            self.assertEqual(env['CRUSTY_LIBEGL'], str(egl))
            self.assertEqual(env['CRUSTY_LIBSDL'], str(sdl))
            self.assertEqual(env['WGPU_BACKEND'], 'gl')
            self.assertEqual(env['TMPDIR'], '/tmp/rr-scratch')
            self.assertEqual(env['SDL_ROTATION'], '0')
            for key in ['RC_SETTINGS_FILE', 'RC_SAVE_DIR', 'RC_CACHE']:
                self.assertEqual(env[key], '0')
            for key in ['SDL_VIDEODRIVER', 'SDL_ASSERT', 'MESA_GLES_VERSION_OVERRIDE', 'LIBGL_ALWAYS_SOFTWARE', 'GALLIUM_DRIVER', 'CRUSTY_EGLVER']:
                self.assertNotIn(key, env)

    def test_missing_runtime_or_driver_display_and_arbitrary_sdl_overrides_fail(self):
        for mode in ['missing-client', 'missing-egl', 'missing-sdl', 'missing-compose', 'relative', 'display', 'sdl-driver', 'sdl-rotation']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                bundle, egl, sdl, crusty = self.fixture(Path(temp))
                display, settings = ':0', {}
                if mode == 'missing-client':
                    crusty.unlink()
                elif mode == 'missing-egl':
                    egl.unlink()
                elif mode == 'missing-sdl':
                    sdl.unlink()
                elif mode == 'missing-compose':
                    (bundle / 'share/X11/locale/en_US.UTF-8/Compose').unlink()
                elif mode == 'relative':
                    egl = Path('relative-library')
                elif mode == 'display':
                    display = ':0; injected-command'
                elif mode == 'sdl-driver':
                    settings = {'SDL_VIDEODRIVER': 'x11'}
                else:
                    settings = {'SDL_ROTATION': '999'}
                with self.assertRaises(ValueError):
                    client.environment(bundle, display, egl, sdl, sdl_settings=settings)

    def test_cleanup_adapter_and_global_egl_are_scoped_to_explicit_owned_library(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bundle, egl, sdl, crusty = self.fixture(root)
            library = root / 'libcleanup.so'
            library.write_bytes(b'synthetic owned cleanup adapter')
            with patch.dict(os.environ, {'WGPU_GLES_USE_GLOBAL_EGL': '1'}, clear=True):
                ordinary = client.environment(bundle, ':0', egl, sdl)
                adapted = client.environment(bundle, ':0', egl, sdl, cleanup_library=library)
            self.assertNotIn('WGPU_GLES_USE_GLOBAL_EGL', ordinary)
            self.assertEqual(adapted['WGPU_GLES_USE_GLOBAL_EGL'], '1')
            self.assertEqual(adapted['LD_PRELOAD'], str(library) + ':' + str(crusty))
            library.unlink()
            with self.assertRaises(ValueError):
                client.environment(bundle, ':0', egl, sdl, cleanup_library=library)
            library.symlink_to(crusty)
            with self.assertRaises(ValueError):
                client.environment(bundle, ':0', egl, sdl, cleanup_library=library)
