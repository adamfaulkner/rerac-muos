"""A benchmark replay carries resolved options and explicit candidates."""

import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import benchmark_command


class BenchmarkCommand(unittest.TestCase):
    def test_replay_pins_old_dense_off_but_preserves_automatic_policy(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'game').mkdir()
            (root / 'runtime').mkdir()
            (root / 'request.json').write_text(json.dumps({'argv': [
                'device-game', '--candidate', 'old-game', '--runtime-candidate', 'old-runtime',
                '--level', '9', '--performance-seconds', '30', '--render-height', '192',
            ]}))
            (root / 'performance-result.json').write_text(json.dumps({'requested': {
                'aa': 'off', 'height': 192, 'seconds': 30, 'shadows': False, 'threads': 1, 'tie_cap_planets': True,
            }}))
            plan = benchmark_command.prepare(root, root / 'game', root / 'runtime')
            self.assertEqual(plan['environment']['RERAC_HANDHELD_DENSE_DYNAMIC_PALETTE'], '0')
            self.assertEqual(plan['environment']['RERAC_HANDHELD_DENSE_DYNAMIC_VARIABLE'], '0')
            auto = benchmark_command.prepare(root, root / 'game', root / 'runtime', unset=['dense_dynamic_palette'])
            self.assertEqual(auto['environment']['RERAC_HANDHELD_DENSE_DYNAMIC_PALETTE'], 'auto')
            self.assertIs(auto['expected_requested']['dense_dynamic_palette_auto'], True)
            device = root / 'device'
            device.mkdir()
            (device / 'client-command.json').write_text(json.dumps({'environment': {}}))
            (device / 'client.log').write_text('dense dynamic palette automatic policy: level 02 off\n')
            recorded_auto = benchmark_command.prepare(root, root / 'game', root / 'runtime')
            self.assertEqual(recorded_auto['environment']['RERAC_HANDHELD_DENSE_DYNAMIC_PALETTE'], 'auto')
            self.assertIs(recorded_auto['expected_requested']['dense_dynamic_palette_auto'], True)
            (root / 'performance-result.json').write_text(json.dumps({'requested': recorded_auto['expected_requested']}))
            recorded_off = benchmark_command.prepare(root, root / 'game', root / 'runtime', disable=['dense_dynamic_palette'])
            self.assertEqual(recorded_off['environment']['RERAC_HANDHELD_DENSE_DYNAMIC_PALETTE'], '0')
            self.assertNotIn('dense_dynamic_palette_auto', recorded_off['expected_requested'])

    def test_replay_pins_old_class_sized_off_but_preserves_auto(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'game').mkdir()
            (root / 'runtime').mkdir()
            (root / 'device').mkdir()
            (root / 'request.json').write_text(json.dumps({'argv': ['device-game', '--candidate', 'old-game',
                '--runtime-candidate', 'old-runtime', '--level', '7', '--performance-seconds', '30']}))
            (root / 'performance-result.json').write_text(json.dumps({'requested': {'aa': 'off', 'height': 192,
                'seconds': 30, 'shadows': False, 'threads': 1, 'tie_cap_planets': True, 'dense_dynamic_palette': True}}))
            (root / 'device/client-command.json').write_text(json.dumps({'environment': {'RC_DENSE_DYNAMIC_PALETTE_SCREEN': '1'}}))
            old = benchmark_command.prepare(root, root / 'game', root / 'runtime')
            self.assertEqual(old['environment']['RERAC_HANDHELD_DENSE_DYNAMIC_VARIABLE'], '0')
            auto = benchmark_command.prepare(root, root / 'game', root / 'runtime', unset=['dense_dynamic_palette_variable'])
            self.assertEqual(auto['environment']['RERAC_HANDHELD_DENSE_DYNAMIC_VARIABLE'], 'auto')
            self.assertIs(auto['expected_requested']['dense_dynamic_palette_variable_auto'], True)
            (root / 'performance-result.json').write_text(json.dumps({'requested': auto['expected_requested']}))
            replay = benchmark_command.prepare(root, root / 'game', root / 'runtime')
            self.assertEqual(replay['environment']['RERAC_HANDHELD_DENSE_DYNAMIC_VARIABLE'], 'auto')
            disabled = benchmark_command.prepare(root, root / 'game', root / 'runtime', disable=['dense_dynamic_palette_variable'])
            self.assertEqual(disabled['environment']['RERAC_HANDHELD_DENSE_DYNAMIC_VARIABLE'], '0')
            self.assertNotIn('dense_dynamic_palette_variable_auto', disabled['expected_requested'])
            # An untagged run can start on an excluded level and travel later;
            # the recorded auto marker must retain that per-level behavior.
            (root / 'performance-result.json').write_text(json.dumps({'requested': {'aa': 'off', 'height': 192,
                'seconds': 30, 'shadows': False, 'threads': 1, 'tie_cap_planets': True}}))
            (root / 'device/client-command.json').write_text(json.dumps({'environment': {}}))
            (root / 'device/client.log').write_text('dense dynamic palette automatic policy: level 02 off\n'
                                                   'class-sized dynamic palette automatic policy: level 02 off\n')
            excluded = benchmark_command.prepare(root, root / 'game', root / 'runtime')
            self.assertEqual(excluded['environment']['RERAC_HANDHELD_DENSE_DYNAMIC_VARIABLE'], 'auto')

    def test_replay_pins_prior_spatial_setting_until_explicitly_unset(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'game').mkdir()
            (root / 'runtime').mkdir()
            (root / 'device').mkdir()
            (root / 'request.json').write_text(json.dumps({'argv': ['device-game', '--candidate', 'old-game',
                '--runtime-candidate', 'old-runtime', '--level', '9', '--performance-seconds', '30']}))
            (root / 'performance-result.json').write_text(json.dumps({'requested': {'aa': 'off', 'height': 192,
                'seconds': 30, 'shadows': False, 'threads': 1, 'tie_cap_planets': True}}))
            command = root / 'device/client-command.json'
            command.write_text(json.dumps({'environment': {}}))
            replay = benchmark_command.prepare(root, root / 'game', root / 'runtime')
            self.assertEqual(replay['environment']['RERAC_HANDHELD_SPATIAL_MOBY_PALETTE'], '0')
            updated = benchmark_command.prepare(root, root / 'game', root / 'runtime', unset=['spatial_moby_palette'])
            self.assertEqual(updated['environment']['RERAC_HANDHELD_SPATIAL_MOBY_PALETTE'], 'auto')
            command.write_text(json.dumps({'environment': {'RC_SPATIAL_MOBY_PALETTE': '1'}}))
            replay = benchmark_command.prepare(root, root / 'game', root / 'runtime')
            self.assertEqual(replay['environment']['RERAC_HANDHELD_SPATIAL_MOBY_PALETTE'], '1')
            command.write_text(json.dumps({'environment': {}}))
            (root / 'device/client.log').write_text('experimental: spatial placed-moby palette layout active\n')
            replay = benchmark_command.prepare(root, root / 'game', root / 'runtime')
            self.assertEqual(replay['environment']['RERAC_HANDHELD_SPATIAL_MOBY_PALETTE'], '1')
            (root / 'request.json').write_text(json.dumps({'argv': ['device-game', '--candidate', 'old-game',
                '--runtime-candidate', 'old-runtime', '--level', '7', '--performance-seconds', '30']}))
            command.write_text(json.dumps({'environment': {'RC_SPATIAL_MOBY_PALETTE': '1'}}))
            replay = benchmark_command.prepare(root, root / 'game', root / 'runtime')
            self.assertEqual(replay['environment']['RERAC_HANDHELD_SPATIAL_MOBY_PALETTE'], 'auto')
            self.assertNotIn('spatial_moby_palette', replay['expected_requested'])

    def test_replay_preserves_planet_policy_snapshot_or_explicitly_uses_runtime(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'game').mkdir()
            (root / 'runtime').mkdir()
            saved = {'schema': 1, 'lod1': 4, 'terrain_u16': 4, 'prop_u16': 0}
            current = {'schema': 1, 'lod1': 260, 'terrain_u16': 256, 'prop_u16': 128}
            (root / 'runtime/build-info.json').write_text(json.dumps({'planet_policy': current}))
            (root / 'request.json').write_text(json.dumps({'argv': ['device-game', '--candidate', 'old-game',
                '--runtime-candidate', 'old-runtime', '--level', '8', '--performance-seconds', '30', '--render-height', '192']}))
            (root / 'performance-result.json').write_text(json.dumps({'requested': {'aa': 'off', 'height': 192,
                'seconds': 30, 'shadows': False, 'threads': 1, 'tie_cap_planets': True, 'planet_policy': saved}}))
            replay = benchmark_command.prepare(root, root / 'game', root / 'runtime')
            self.assertEqual(json.loads(replay['environment']['RERAC_HANDHELD_PLANET_POLICY']), saved)
            (root / 'performance-result.json').write_text(json.dumps({'requested': {'aa': 'off', 'height': 192,
                'seconds': 30, 'shadows': False, 'threads': 1, 'tie_cap_planets': True}}))
            legacy = benchmark_command.prepare(root, root / 'game', root / 'runtime')
            self.assertNotIn('planet_policy', legacy['expected_requested'])
            self.assertEqual(legacy['environment']['RERAC_HANDHELD_PLANET_POLICY'], 'legacy')
            (root / 'performance-result.json').write_text(json.dumps({'requested': {'aa': 'off', 'height': 192,
                'seconds': 30, 'shadows': False, 'threads': 1, 'tie_cap_planets': True, 'planet_policy': saved}}))
            updated = benchmark_command.prepare(root, root / 'game', root / 'runtime', use_runtime_policy=True)
            self.assertEqual(updated['expected_requested']['planet_policy'], current)
            numeric = benchmark_command.prepare(root, root / 'game', root / 'runtime',
                disable=['tie_cap_planets'], enable=['tie_cap_120'])
            self.assertNotIn('planet_policy', numeric['expected_requested'])
            self.assertEqual(numeric['environment']['RERAC_HANDHELD_PLANET_POLICY'], 'auto')
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, root / 'game', root / 'runtime',
                    disable=['tie_cap_planets'], use_runtime_policy=True)

    def test_unset_releases_prewarms_to_planet_preset(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'game').mkdir()
            (root / 'runtime').mkdir()
            (root / 'request.json').write_text(json.dumps({'argv': [
                'device-game', '--candidate', 'old-game', '--runtime-candidate', 'old-runtime',
                '--level', '2', '--performance-seconds', '30', '--render-height', '192',
            ]}))
            (root / 'performance-result.json').write_text(json.dumps({'requested': {
                'aa': 'off', 'height': 192, 'seconds': 30, 'shadows': False, 'threads': 1,
                'moby_prewarm': True, 'moby_fade_prewarm': True,
            }}))
            plan = benchmark_command.prepare(root, root / 'game', root / 'runtime',
                enable=['tie_cap_planets'], unset=['moby_prewarm', 'moby_fade_prewarm'])
            for name in ('MOBY_PREWARM', 'MOBY_FADE_PREWARM'):
                self.assertEqual(plan['environment']['RERAC_HANDHELD_' + name], 'auto')
                self.assertNotIn(name.lower(), plan['expected_requested'])
            self.assertEqual(plan['environment']['RERAC_HANDHELD_MOBY_ORDINARY_PREWARM'], 'auto')
            self.assertEqual(plan['environment']['RERAC_HANDHELD_SPATIAL_MOBY_PALETTE'], 'auto')
            self.assertNotIn('spatial_moby_palette', plan['expected_requested'])
            for name in ('TERRAIN_U16', 'PROP_SIMPLIFY', 'TIE_GUARDED_HOLD', 'PARALLEL_POSES'):
                self.assertEqual(plan['environment']['RERAC_HANDHELD_' + name], 'auto')
            overridden = benchmark_command.prepare(root, root / 'game', root / 'runtime',
                enable=['tie_cap_planets'], disable=['terrain_u16', 'prop_simplify', 'tie_guarded_hold', 'parallel_poses'])
            for name in ('TERRAIN_U16', 'PROP_SIMPLIFY', 'TIE_GUARDED_HOLD', 'PARALLEL_POSES'):
                self.assertEqual(overridden['environment']['RERAC_HANDHELD_' + name], '0')
            palette_off = benchmark_command.prepare(root, root / 'game', root / 'runtime',
                enable=['tie_cap_planets'], disable=['spatial_moby_palette'])
            self.assertEqual(palette_off['environment']['RERAC_HANDHELD_SPATIAL_MOBY_PALETTE'], '0')
            ordinary_off = benchmark_command.prepare(root, root / 'game', root / 'runtime',
                level=15, enable=['tie_cap_planets'], disable=['moby_ordinary_prewarm'])
            self.assertEqual(ordinary_off['environment']['RERAC_HANDHELD_MOBY_ORDINARY_PREWARM'], '0')
            low_res = benchmark_command.prepare(root, root / 'game', root / 'runtime', height=160)
            self.assertEqual(low_res['argv'][low_res['argv'].index('--render-height') + 1], '160')
            self.assertEqual(low_res['expected_requested']['height'], 160)
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, root / 'game', root / 'runtime', height=161)
            simplifier = benchmark_command.prepare(root, root / 'game', root / 'runtime', level=16, enable=['prop_simplify'])
            self.assertEqual(simplifier['environment']['RERAC_HANDHELD_PROP_SIMPLIFY'], '1')
            quartu_simplifier = benchmark_command.prepare(root, root / 'game', root / 'runtime', level=15, enable=['prop_simplify'])
            self.assertEqual(quartu_simplifier['environment']['RERAC_HANDHELD_PROP_SIMPLIFY'], '1')
            gaspar_simplifier = benchmark_command.prepare(root, root / 'game', root / 'runtime', level=9, enable=['prop_simplify'])
            self.assertEqual(gaspar_simplifier['environment']['RERAC_HANDHELD_PROP_SIMPLIFY'], '1')
            nebula_simplifier = benchmark_command.prepare(root, root / 'game', root / 'runtime', level=6, enable=['prop_simplify'])
            self.assertEqual(nebula_simplifier['environment']['RERAC_HANDHELD_PROP_SIMPLIFY'], '1')
            packed = benchmark_command.prepare(root, root / 'game', root / 'runtime', level=15, enable=['packed_tfrag'])
            self.assertEqual(packed['environment']['RERAC_HANDHELD_PACKED_TFRAG'], '1')
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, root / 'game', root / 'runtime', level=16, enable=['packed_tfrag'])
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, root / 'game', root / 'runtime', level=16, enable=['mesh_slab_shared'])
            slabs = benchmark_command.prepare(root, root / 'game', root / 'runtime', level=16,
                enable=['mesh_slab_shared', 'fresh_world_indices'])
            self.assertEqual(slabs['environment']['RERAC_HANDHELD_MESH_SLAB_SHARED'], '1')
            split = benchmark_command.prepare(root, root / 'game', root / 'runtime', level=16,
                enable=['prop_simplify', 'prop_simplify_split_groups'])
            self.assertEqual(split['environment']['RERAC_HANDHELD_PROP_SIMPLIFY_SPLIT_GROUPS'], '1')
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, root / 'game', root / 'runtime', level=16, enable=['prop_simplify_split_groups'])
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, root / 'game', root / 'runtime', level=2, enable=['prop_simplify'])
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, root / 'game', root / 'runtime',
                    enable=['moby_prewarm'], unset=['moby_prewarm'])

    def test_replay_preserves_environment_and_replaces_candidates(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            game, runtime = root / 'game', root / 'runtime'
            game.mkdir()
            runtime.mkdir()
            (root / 'request.json').write_text(json.dumps({'argv': [
                'device-game', '--candidate', 'old-game', '--runtime-candidate', 'old-runtime',
                '--level', '7', '--performance-seconds', '75', '--disable-water',
            ]}))
            (root / 'performance-result.json').write_text(json.dumps({'requested': {
                'aa': 'off', 'height': 192, 'seconds': 75, 'shadows': False, 'threads': 1,
                'audio': True, 'direct_present': True, 'disable_moby_metal': True,
                'omit_shrubs': True, 'simple_sea': True, 'disable_water': True,
            }}))
            plan = benchmark_command.prepare(root, game, runtime, level=16, seconds=15,
                                             enable=['sky_batch'], disable=['simple_sea'])
            argv, env = plan['argv'], plan['environment']
            self.assertEqual(argv[argv.index('--candidate') + 1], str(game))
            self.assertEqual(argv[argv.index('--runtime-candidate') + 1], str(runtime))
            self.assertEqual(argv[argv.index('--level') + 1], '16')
            self.assertEqual(argv[argv.index('--performance-seconds') + 1], '15')
            for name in ('AUDIO', 'DIRECT_PRESENT', 'DISABLE_MOBY_METAL', 'OMIT_SHRUBS', 'SKY_BATCH'):
                self.assertEqual(env['RERAC_HANDHELD_' + name], '1')
            self.assertEqual(env['RERAC_HANDHELD_SIMPLE_SEA'], '0')
            self.assertEqual(env['RERAC_HANDHELD_REDUCE_DISTANT_SPARKS'], '0')
            omit_ties = benchmark_command.prepare(root, game, runtime, enable=['omit_ties'])
            self.assertEqual(omit_ties['environment']['RERAC_HANDHELD_OMIT_TIES'], '1')
            suppressed = benchmark_command.prepare(root, game, runtime, enable=['suppress_tie_raster'])
            self.assertEqual(suppressed['environment']['RERAC_HANDHELD_SUPPRESS_TIE_RASTER'], '1')
            early = benchmark_command.prepare(root, game, runtime, enable=['suppress_tie_vertices'])
            self.assertEqual(early['environment']['RERAC_HANDHELD_SUPPRESS_TIE_VERTICES'], '1')
            position = benchmark_command.prepare(root, game, runtime, enable=['position_only_tie'])
            self.assertEqual(position['environment']['RERAC_HANDHELD_POSITION_ONLY_TIE'], '1')
            clip = benchmark_command.prepare(root, game, runtime, enable=['clip_tie_depth'])
            self.assertEqual(clip['environment']['RERAC_HANDHELD_CLIP_TIE_DEPTH'], '1')
            mip = benchmark_command.prepare(root, game, runtime, enable=['fixed_tie_mip'])
            self.assertEqual(mip['environment']['RERAC_HANDHELD_FIXED_TIE_MIP'], '1')
            fog = benchmark_command.prepare(root, game, runtime, enable=['approx_tie_fog'])
            self.assertEqual(fog['environment']['RERAC_HANDHELD_APPROX_TIE_FOG'], '1')
            guarded = benchmark_command.prepare(root, game, runtime, enable=['tie_guarded_hold'])
            self.assertEqual(guarded['environment']['RERAC_HANDHELD_TIE_GUARDED_HOLD'], '1')
            terrain = benchmark_command.prepare(root, game, runtime, level=12, enable=['terrain_lod1', 'terrain_u16'])
            self.assertEqual(terrain['environment']['RERAC_HANDHELD_TERRAIN_U16'], '1')
            for terrain_level in (2, 3, 13, 18):
                terrain = benchmark_command.prepare(root, game, runtime, level=terrain_level, enable=['terrain_lod1', 'terrain_u16'])
                self.assertEqual(terrain['environment']['RERAC_HANDHELD_TERRAIN_U16'], '1')
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, level=12, enable=['terrain_u16'])
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, level=19, enable=['terrain_lod1', 'terrain_u16'])
            traffic = benchmark_command.prepare(root, game, runtime, enable=['reduce_kalebo_traffic'])
            self.assertEqual(traffic['environment']['RERAC_HANDHELD_REDUCE_KALEBO_TRAFFIC'], '1')
            fast_effects = benchmark_command.prepare(root, game, runtime, enable=['fast_effects'])
            self.assertEqual(fast_effects['environment']['RERAC_HANDHELD_FAST_EFFECTS'], '1')
            palette = benchmark_command.prepare(root, game, runtime, level=9, enable=['spatial_moby_palette'])
            self.assertEqual(palette['environment']['RERAC_HANDHELD_SPATIAL_MOBY_PALETTE'], '1')
            self.assertIs(palette['expected_requested']['spatial_moby_palette'], True)
            dense = benchmark_command.prepare(root, game, runtime, level=9, enable=['dense_dynamic_palette'])
            self.assertEqual(dense['environment']['RERAC_HANDHELD_DENSE_DYNAMIC_PALETTE'], '1')
            self.assertIs(dense['expected_requested']['dense_dynamic_palette'], True)
            dense_off = benchmark_command.prepare(root, game, runtime, level=9, disable=['dense_dynamic_palette'])
            self.assertEqual(dense_off['environment']['RERAC_HANDHELD_DENSE_DYNAMIC_PALETTE'], '0')
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, level=7, enable=['spatial_moby_palette'])
            no_gizmos = benchmark_command.prepare(root, game, runtime, enable=['disable_gizmos'])
            self.assertEqual(no_gizmos['environment']['RERAC_HANDHELD_DISABLE_GIZMOS'], '1')
            trim = benchmark_command.prepare(root, game, runtime, enable=['trim_postprocess'])
            self.assertEqual(trim['environment']['RERAC_HANDHELD_TRIM_POSTPROCESS'], '1')
            seed = benchmark_command.prepare(root, game, runtime, enable=['seed_umbris_bolt_parts'])
            self.assertEqual(seed['environment']['RERAC_HANDHELD_SEED_UMBRIS_BOLT_PARTS'], '1')
            defer = benchmark_command.prepare(root, game, runtime, enable=['defer_late_pipeline_trims'])
            self.assertEqual(defer['environment']['RERAC_HANDHELD_DEFER_LATE_PIPELINE_TRIMS'], '1')
            budget = benchmark_command.prepare(root, game, runtime, enable=['three_tick_budget'])
            self.assertEqual(budget['environment']['RERAC_HANDHELD_THREE_TICK_BUDGET'], '1')
            debt = benchmark_command.prepare(root, game, runtime, enable=['recover_frame_debt'])
            self.assertEqual(debt['environment']['RERAC_HANDHELD_RECOVER_FRAME_DEBT'], '1')
            self.assertIs(debt['expected_requested']['recover_frame_debt'], True)
            gentle = benchmark_command.prepare(root, game, runtime, enable=['recover_gentle'])
            self.assertEqual(gentle['environment']['RERAC_HANDHELD_RECOVER_GENTLE'], '1')
            self.assertIs(gentle['expected_requested']['recover_gentle'], True)
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, enable=['recover_gentle', 'recover_frame_debt'])
            scene = benchmark_command.prepare(root, game, runtime, enable=['trim_scene_plugins'])
            self.assertEqual(scene['environment']['RERAC_HANDHELD_TRIM_SCENE_PLUGINS'], '1')
            text = benchmark_command.prepare(root, game, runtime, enable=['trim_unused_text'])
            self.assertEqual(text['environment']['RERAC_HANDHELD_TRIM_UNUSED_TEXT'], '1')
            cap = benchmark_command.prepare(root, game, runtime, enable=['tie_cap_200'])
            self.assertEqual(cap['environment']['RERAC_HANDHELD_TIE_CAP_200'], '1')
            cap = benchmark_command.prepare(root, game, runtime, enable=['tie_cap_120'])
            self.assertEqual(cap['environment']['RERAC_HANDHELD_TIE_CAP_120'], '1')
            cap = benchmark_command.prepare(root, game, runtime, enable=['tie_cap_100'])
            self.assertEqual(cap['environment']['RERAC_HANDHELD_TIE_CAP_100'], '1')
            cap = benchmark_command.prepare(root, game, runtime, enable=['tie_cap_160'])
            self.assertEqual(cap['environment']['RERAC_HANDHELD_TIE_CAP_160'], '1')
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, enable=['tie_cap_160', 'tie_cap_planets'])
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, enable=['tie_cap_100', 'tie_cap_120'])
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, enable=['tie_cap_120', 'tie_cap_200'])
            result_path = root / 'performance-result.json'
            result = json.loads(result_path.read_text())
            result['requested']['tie_cap_200'] = True
            result_path.write_text(json.dumps(result))
            replay = benchmark_command.prepare(root, game, runtime, enable=['tie_cap_120'], disable=['tie_cap_200'])
            self.assertEqual(replay['environment']['RERAC_HANDHELD_TIE_CAP_120'], '1')
            self.assertEqual(replay['environment']['RERAC_HANDHELD_TIE_CAP_200'], '0')
            replay = benchmark_command.prepare(root, game, runtime, enable=['tie_cap_planets'], disable=['tie_cap_200'])
            self.assertEqual(replay['environment']['RERAC_HANDHELD_TIE_CAP_PLANETS'], '1')
            self.assertEqual(replay['environment']['RERAC_HANDHELD_TIE_CAP_200'], '0')
            result['requested'].pop('tie_cap_200')
            result_path.write_text(json.dumps(result))
            planets = benchmark_command.prepare(root, game, runtime, enable=['tie_cap_planets'])
            self.assertEqual(planets['environment']['RERAC_HANDHELD_TIE_CAP_PLANETS'], '1')
            self.assertEqual(planets['environment']['RERAC_HANDHELD_MOBY_PREWARM'], 'auto')
            self.assertEqual(planets['environment']['RERAC_HANDHELD_MOBY_FADE_PREWARM'], 'auto')
            self.assertEqual(planets['environment']['RERAC_HANDHELD_GRID_HEIGHT_UNIFORM'], 'auto')
            self.assertEqual(planets['environment']['RERAC_HANDHELD_WORLD_INDEX_RELEVANT_KEYS'], 'auto')
            self.assertEqual(planets['environment']['RERAC_HANDHELD_FIXED_PROP_U16_INDICES'], 'auto')
            self.assertEqual(planets['environment']['RERAC_HANDHELD_TERRAIN_LOD1'], 'auto')
            self.assertEqual(planets['environment']['RERAC_HANDHELD_FRESH_WORLD_INDICES'], 'auto')
            disabled_fresh = benchmark_command.prepare(root, game, runtime, enable=['tie_cap_planets'], disable=['fresh_world_indices'])
            self.assertEqual(disabled_fresh['environment']['RERAC_HANDHELD_FRESH_WORLD_INDICES'], '0')
            disabled_terrain = benchmark_command.prepare(root, game, runtime, enable=['tie_cap_planets'], disable=['terrain_lod1'])
            self.assertEqual(disabled_terrain['environment']['RERAC_HANDHELD_TERRAIN_LOD1'], '0')
            disabled_grid = benchmark_command.prepare(root, game, runtime, enable=['tie_cap_planets'], disable=['grid_height_uniform'])
            self.assertEqual(disabled_grid['environment']['RERAC_HANDHELD_GRID_HEIGHT_UNIFORM'], '0')
            disabled_world = benchmark_command.prepare(root, game, runtime, enable=['tie_cap_planets'], disable=['world_index_relevant_keys'])
            self.assertEqual(disabled_world['environment']['RERAC_HANDHELD_WORLD_INDEX_RELEVANT_KEYS'], '0')
            disabled_u16 = benchmark_command.prepare(root, game, runtime, level=16,
                enable=['tie_cap_planets'], disable=['fixed_prop_u16_indices'])
            self.assertEqual(disabled_u16['environment']['RERAC_HANDHELD_FIXED_PROP_U16_INDICES'], '0')
            disabled = benchmark_command.prepare(root, game, runtime, enable=['tie_cap_planets'], disable=['moby_fade_prewarm'])
            self.assertEqual(disabled['environment']['RERAC_HANDHELD_MOBY_FADE_PREWARM'], '0')
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, enable=['tie_cap_planets', 'tie_cap_120'])
            selective = benchmark_command.prepare(root, game, runtime, level=16,
                enable=['tie_cap_200', 'kalebo_selective_prop_cap'])
            self.assertEqual(selective['environment']['RERAC_HANDHELD_KALEBO_SELECTIVE_PROP_CAP'], '1')
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, level=5,
                    enable=['tie_cap_200', 'kalebo_selective_prop_cap'])
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, level=16, enable=['kalebo_selective_prop_cap'])
            grid = benchmark_command.prepare(root, game, runtime, enable=['grid_height_uniform'])
            self.assertEqual(grid['environment']['RERAC_HANDHELD_GRID_HEIGHT_UNIFORM'], '1')
            world = benchmark_command.prepare(root, game, runtime, enable=['world_index_relevant_keys'])
            self.assertEqual(world['environment']['RERAC_HANDHELD_WORLD_INDEX_RELEVANT_KEYS'], '1')
            fresh = benchmark_command.prepare(root, game, runtime, enable=['fresh_world_indices'])
            self.assertEqual(fresh['environment']['RERAC_HANDHELD_FRESH_WORLD_INDICES'], '1')
            narrow = benchmark_command.prepare(root, game, runtime, level=16, enable=['fixed_prop_u16_indices'])
            self.assertEqual(narrow['environment']['RERAC_HANDHELD_FIXED_PROP_U16_INDICES'], '1')
            narrow_gaspar = benchmark_command.prepare(root, game, runtime, level=9, enable=['fixed_prop_u16_indices'])
            self.assertEqual(narrow_gaspar['environment']['RERAC_HANDHELD_FIXED_PROP_U16_INDICES'], '1')
            narrow_quartu = benchmark_command.prepare(root, game, runtime, level=15, enable=['fixed_prop_u16_indices'])
            self.assertEqual(narrow_quartu['environment']['RERAC_HANDHELD_FIXED_PROP_U16_INDICES'], '1')
            narrow_nebula = benchmark_command.prepare(root, game, runtime, level=6, enable=['fixed_prop_u16_indices'])
            self.assertEqual(narrow_nebula['environment']['RERAC_HANDHELD_FIXED_PROP_U16_INDICES'], '1')
            narrow_pokitaru = benchmark_command.prepare(root, game, runtime, level=11, enable=['fixed_prop_u16_indices'])
            self.assertEqual(narrow_pokitaru['environment']['RERAC_HANDHELD_FIXED_PROP_U16_INDICES'], '1')
            narrow_hoven = benchmark_command.prepare(root, game, runtime, level=12, enable=['fixed_prop_u16_indices'])
            self.assertEqual(narrow_hoven['environment']['RERAC_HANDHELD_FIXED_PROP_U16_INDICES'], '1')
            narrow_gemlik = benchmark_command.prepare(root, game, runtime, level=13, enable=['fixed_prop_u16_indices'])
            self.assertEqual(narrow_gemlik['environment']['RERAC_HANDHELD_FIXED_PROP_U16_INDICES'], '1')
            narrow_kerwan = benchmark_command.prepare(root, game, runtime, level=3, enable=['fixed_prop_u16_indices'])
            self.assertEqual(narrow_kerwan['environment']['RERAC_HANDHELD_FIXED_PROP_U16_INDICES'], '1')
            narrow_veldin = benchmark_command.prepare(root, game, runtime, level=18, enable=['fixed_prop_u16_indices'])
            self.assertEqual(narrow_veldin['environment']['RERAC_HANDHELD_FIXED_PROP_U16_INDICES'], '1')
            narrow_aridia = benchmark_command.prepare(root, game, runtime, level=2, enable=['fixed_prop_u16_indices'])
            self.assertEqual(narrow_aridia['environment']['RERAC_HANDHELD_FIXED_PROP_U16_INDICES'], '1')
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, level=19, enable=['fixed_prop_u16_indices'])
            hold = benchmark_command.prepare(root, game, runtime, enable=['world_lod_motion_hold'])
            self.assertEqual(hold['environment']['RERAC_HANDHELD_WORLD_LOD_MOTION_HOLD'], '1')
            fade = benchmark_command.prepare(root, game, runtime, enable=['moby_prewarm', 'moby_fade_prewarm'])
            self.assertEqual(fade['environment']['RERAC_HANDHELD_MOBY_FADE_PREWARM'], '1')
            translucent = benchmark_command.prepare(root, game, runtime,
                level=11, enable=['moby_prewarm', 'moby_fade_prewarm', 'moby_translucent_prewarm'])
            self.assertEqual(translucent['environment']['RERAC_HANDHELD_MOBY_TRANSLUCENT_PREWARM'], '1')
            batalia = benchmark_command.prepare(root, game, runtime,
                level=8, enable=['moby_prewarm', 'moby_fade_prewarm', 'moby_translucent_prewarm'])
            self.assertEqual(batalia['environment']['RERAC_HANDHELD_MOBY_TRANSLUCENT_PREWARM'], '1')
            kalebo = benchmark_command.prepare(root, game, runtime,
                level=16, enable=['moby_prewarm', 'moby_fade_prewarm', 'moby_translucent_prewarm'])
            self.assertEqual(kalebo['environment']['RERAC_HANDHELD_MOBY_TRANSLUCENT_PREWARM'], '1')
            quartu = benchmark_command.prepare(root, game, runtime,
                level=15, enable=['moby_prewarm', 'moby_fade_prewarm', 'moby_translucent_prewarm'])
            self.assertEqual(quartu['environment']['RERAC_HANDHELD_MOBY_TRANSLUCENT_PREWARM'], '1')
            ordinary = ['moby_prewarm', 'moby_fade_prewarm', 'moby_translucent_prewarm', 'moby_ordinary_prewarm']
            self.assertEqual(benchmark_command.prepare(root, game, runtime, level=15, enable=ordinary)
                ['environment']['RERAC_HANDHELD_MOBY_ORDINARY_PREWARM'], '1')
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, level=11, enable=ordinary)
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, level=15, enable=['moby_ordinary_prewarm'])
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, level=7,
                    enable=['moby_prewarm', 'moby_fade_prewarm', 'moby_translucent_prewarm'])
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, enable=['moby_prewarm', 'moby_translucent_prewarm'])
            attachment = benchmark_command.prepare(root, game, runtime, enable=['sparse_attach_palette'])
            self.assertEqual(attachment['environment']['RERAC_HANDHELD_SPARSE_ATTACH_PALETTE'], '1')
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, enable=['moby_fade_prewarm'], disable=['moby_prewarm'])
            for option, variable in [('sea_skip_pool_l2', 'RERAC_HANDHELD_SEA_SKIP_POOL_L2'), ('ocean_hold', 'RERAC_HANDHELD_OCEAN_HOLD'), ('pool_motion_bank', 'RERAC_HANDHELD_POOL_MOTION_BANK')]:
                candidate = benchmark_command.prepare(root, game, runtime, enable=[option])
                self.assertEqual(candidate['environment'][variable], '1')
            scripted = benchmark_command.prepare(root, game, runtime, play_script='0-179:stick 0 -1')
            self.assertEqual(scripted['environment']['RERAC_HANDHELD_PLAY_SCRIPT'], '0-179:stick 0 -1')
            self.assertEqual(scripted['expected_requested']['play_script'], '0-179:stick 0 -1')
            self.assertEqual(plan['environment']['RERAC_HANDHELD_PLAY_SCRIPT'], '')
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, play_script='invalid\nscript')
            arrays_off = benchmark_command.prepare(root, game, runtime, enable=['disable_actor_arrays'])
            self.assertEqual(arrays_off['environment']['RERAC_HANDHELD_DISABLE_ACTOR_ARRAYS'], '1')
            async_pipelines = benchmark_command.prepare(root, game, runtime, enable=['async_pipelines'])
            self.assertEqual(async_pipelines['environment']['RERAC_HANDHELD_ASYNC_PIPELINES'], '1')
            self.assertTrue(plan['expected_requested']['disable_water'])
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, enable=['not_an_option'])
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, enable=['audio_linear'], disable=['audio'])
            with self.assertRaises(ValueError):
                benchmark_command.prepare(root, game, runtime, enable=['audio_async_profile'])
            worker = benchmark_command.prepare(root, game, runtime, enable=['audio_async', 'audio_async_profile'])
            self.assertEqual(worker['environment']['RERAC_HANDHELD_AUDIO_ASYNC'], '1')
            self.assertEqual(worker['environment']['RERAC_HANDHELD_AUDIO_ASYNC_PROFILE'], '1')
            prefetched = benchmark_command.prepare(root, game, runtime, enable=['moby_prefetch'])
            self.assertEqual(prefetched['environment']['RERAC_HANDHELD_MOBY_PREFETCH'], '1')
            parallel = benchmark_command.prepare(root, game, runtime, enable=['parallel_poses'])
            self.assertEqual(parallel['environment']['RERAC_HANDHELD_PARALLEL_POSES'], '1')

    def test_device_launch_uses_mounted_container_and_never_embeds_password(self):
        plan = {'argv': ['device-game', '--level', '16'],
                'environment': {'RERAC_HANDHELD_AUDIO': '1'}}
        inherited = {'RC_HANDHELD_HOST': '192.0.2.6', 'RC_HANDHELD_PASSWORD': 'private-example',
                     'RERAC_HANDHELD_IMAGE_ID': 'image-example', 'UNRELATED_SECRET': 'do-not-pass'}
        command = benchmark_command.device_container_command(plan, inherited)
        self.assertEqual(command[:4], ['podman', 'exec', '--workdir', '/workspace/rerac'])
        self.assertIn('rerac-handheld-device', command)
        self.assertEqual(command[-6:], ['cargo', 'xtask', 'test-handheld', 'device-game', '--level', '16'])
        self.assertIn('RERAC_HANDHELD_AUDIO=1', command)
        self.assertIn('RC_HANDHELD_HOST', command)
        self.assertIn('RC_HANDHELD_PASSWORD', command)
        self.assertNotIn('private-example', ' '.join(command))
        self.assertNotIn('UNRELATED_SECRET', command)
        with self.assertRaises(ValueError):
            benchmark_command.device_container_command(plan, {})
