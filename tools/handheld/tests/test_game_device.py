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
    def test_dense_palette_capture_checks_requested_and_control_activation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / 'device'
            output.mkdir()
            dataset = {'dataset_id': 'a' * 64, 'table_sha256': 'b' * 64,
                       'device_path': '/mnt/sdcard/rerac/gamedata/datasets/sha256-' + 'a' * 64, 'files': {}}
            (output / 'client-command.json').write_text(json.dumps({'environment': {'RC_DENSE_DYNAMIC_PALETTE_SCREEN': '1'}}))
            (output / 'client.log').write_text('experimental: dense dynamic palette remapping active\n')
            on, off = root / 'on', root / 'off'
            on.mkdir()
            off.mkdir()
            with patch('bridge.audit_logs', return_value={'fatal_lines': []}):
                active = game_device.check_capture(on, output, dataset, 9, performance={'height': 192, 'dense_dynamic_palette': True})
                control = game_device.check_capture(off, output, dataset, 9, performance={'height': 192})
            self.assertNotIn('Requested dense dynamic palette did not reach the game client', active)
            self.assertNotIn('Requested dense dynamic palette did not remap a visible slot', active)
            self.assertIn('Dense dynamic palette was active in the control run', control)

    def test_class_sized_palette_capture_requires_real_activation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / 'device'
            output.mkdir()
            dataset = {'dataset_id': 'a' * 64, 'table_sha256': 'b' * 64,
                       'device_path': '/mnt/sdcard/rerac/gamedata/datasets/sha256-' + 'a' * 64, 'files': {}}
            (output / 'client-command.json').write_text(json.dumps({'environment': {
                'RC_DENSE_DYNAMIC_PALETTE_SCREEN': '1', 'RC_DENSE_DYNAMIC_VARIABLE_SCREEN': '1'}}))
            log = output / 'client.log'
            log.write_text('experimental: dense dynamic palette remapping active\n')
            performance = {'height': 192, 'dense_dynamic_palette': True, 'dense_dynamic_palette_variable': True}
            (root / 'missing').mkdir()
            (root / 'present').mkdir()
            with patch('bridge.audit_logs', return_value={'fatal_lines': []}):
                missing = game_device.check_capture(root / 'missing', output, dataset, 7, performance=performance)
                log.write_text(log.read_text() + 'experimental: class-sized dense dynamic palette packed a visible slot\n')
                present = game_device.check_capture(root / 'present', output, dataset, 7, performance=performance)
            self.assertIn('Requested class-sized dynamic palette did not pack a visible slot', missing)
            self.assertNotIn('Requested class-sized dynamic palette did not pack a visible slot', present)

    def test_dense_palette_automatic_capture_requires_level_policy_marker(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / 'device'
            output.mkdir()
            dataset = {'dataset_id': 'a' * 64, 'table_sha256': 'b' * 64,
                       'device_path': '/mnt/sdcard/rerac/gamedata/datasets/sha256-' + 'a' * 64, 'files': {}}
            (output / 'client-command.json').write_text(json.dumps({'environment': {}}))
            log = output / 'client.log'
            log.write_text('')
            missing, present, rilgar, umbris = root / 'missing', root / 'present', root / 'rilgar', root / 'umbris'
            missing.mkdir()
            present.mkdir()
            rilgar.mkdir()
            umbris.mkdir()
            performance = {'height': 192, 'tie_cap_planets': True, 'dense_dynamic_palette_auto': True}
            with patch('bridge.audit_logs', return_value={'fatal_lines': []}):
                absent_errors = game_device.check_capture(missing, output, dataset, 9, performance=performance)
                log.write_text('dense dynamic palette automatic policy: level 09 on\n')
                present_errors = game_device.check_capture(present, output, dataset, 9, performance=performance)
                log.write_text('dense dynamic palette automatic policy: level 05 on\n')
                rilgar_errors = game_device.check_capture(rilgar, output, dataset, 5, performance=performance)
                log.write_text('dense dynamic palette automatic policy: level 07 on\n')
                umbris_errors = game_device.check_capture(umbris, output, dataset, 7, performance=performance)
            message = 'Requested automatic dense dynamic palette policy was not selected'
            self.assertIn(message, absent_errors)
            self.assertNotIn(message, present_errors)
            self.assertNotIn(message, rilgar_errors)
            self.assertNotIn(message, umbris_errors)

    def test_class_sized_automatic_capture_requires_level_policy_marker(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / 'device'
            output.mkdir()
            dataset = {'dataset_id': 'a' * 64, 'table_sha256': 'b' * 64,
                       'device_path': '/mnt/sdcard/rerac/gamedata/datasets/sha256-' + 'a' * 64, 'files': {}}
            (output / 'client-command.json').write_text(json.dumps({'environment': {'RC_DENSE_DYNAMIC_PALETTE_SCREEN': '1'}}))
            log = output / 'client.log'
            log.write_text('experimental: dense dynamic palette remapping active\n')
            performance = {'height': 192, 'tie_cap_planets': True, 'dense_dynamic_palette': True,
                           'dense_dynamic_palette_variable_auto': True}
            for label in ('missing', 'umbris', 'batalia', 'gaspar', 'rilgar', 'implicit', 'excluded', 'untagged', 'auto_control'):
                (root / label).mkdir()
            with patch('bridge.audit_logs', return_value={'fatal_lines': []}):
                missing = game_device.check_capture(root / 'missing', output, dataset, 7, performance=performance)
                log.write_text(log.read_text() + 'class-sized dynamic palette automatic policy: level 07 on\n')
                umbris = game_device.check_capture(root / 'umbris', output, dataset, 7, performance=performance)
                log.write_text('experimental: dense dynamic palette remapping active\nclass-sized dynamic palette automatic policy: level 08 on\n')
                batalia = game_device.check_capture(root / 'batalia', output, dataset, 8, performance=performance)
                log.write_text('experimental: dense dynamic palette remapping active\nclass-sized dynamic palette automatic policy: level 09 on\n')
                gaspar = game_device.check_capture(root / 'gaspar', output, dataset, 9, performance=performance)
                log.write_text('experimental: dense dynamic palette remapping active\nclass-sized dynamic palette automatic policy: level 05 off\n')
                rilgar = game_device.check_capture(root / 'rilgar', output, dataset, 5, performance=performance)
                (output / 'client-command.json').write_text(json.dumps({'environment': {}}))
                implicit = game_device.check_capture(root / 'implicit', output, dataset, 7, performance={
                    'height': 192, 'tie_cap_planets': True, 'dense_dynamic_palette_variable_auto': True})
                log.write_text('class-sized dynamic palette automatic policy: level 02 off\n'
                               'dense dynamic palette automatic policy: level 07 on\n'
                               'experimental: dense dynamic palette remapping active\n')
                excluded = game_device.check_capture(root / 'excluded', output, dataset, 2, performance={
                    'height': 192, 'tie_cap_planets': True, 'dense_dynamic_palette_variable_auto': True})
                (output / 'client-command.json').write_text(json.dumps({'environment': {'RC_DENSE_DYNAMIC_PALETTE_SCREEN': '1'}}))
                log.write_text('experimental: dense dynamic palette remapping active\nexperimental: class-sized dense dynamic palette packed a visible slot\n')
                untagged = game_device.check_capture(root / 'untagged', output, dataset, 7, performance={
                    'height': 192, 'tie_cap_planets': True, 'dense_dynamic_palette': True})
                (output / 'client-command.json').write_text(json.dumps({'environment': {'RC_DENSE_DYNAMIC_VARIABLE_SCREEN': '0'}}))
                log.write_text('dense dynamic palette automatic policy: level 07 on\n'
                               'experimental: class-sized dense dynamic palette packed a visible slot\n')
                auto_control = game_device.check_capture(root / 'auto_control', output, dataset, 7, performance={
                    'height': 192, 'tie_cap_planets': True, 'dense_dynamic_palette_auto': True,
                    'dense_dynamic_palette_variable': False})
            message = 'Requested automatic class-sized dynamic palette policy was not selected'
            self.assertIn(message, missing)
            self.assertNotIn(message, umbris)
            self.assertNotIn(message, batalia)
            self.assertNotIn(message, gaspar)
            self.assertNotIn(message, rilgar)
            self.assertIn(message, implicit)
            self.assertNotIn(message, excluded)
            self.assertNotIn('Dense dynamic palette was active in the control run', excluded)
            self.assertNotIn('Class-sized dynamic palette was active in the control run', untagged)
            self.assertIn('Class-sized dynamic palette was active in the control run', auto_control)

    def test_legacy_class_sized_off_control_requires_old_game_capability(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / 'device'
            output.mkdir()
            dataset = {'dataset_id': 'a' * 64, 'table_sha256': 'b' * 64,
                       'device_path': '/mnt/sdcard/rerac/gamedata/datasets/sha256-' + 'a' * 64, 'files': {}}
            (output / 'client-command.json').write_text(json.dumps({'environment': {'RC_DENSE_DYNAMIC_PALETTE_SCREEN': '1'}}))
            (output / 'client.log').write_text('experimental: dense dynamic palette remapping active\n')
            performance = {'height': 192, 'tie_cap_planets': True, 'dense_dynamic_palette': True,
                           'dense_dynamic_palette_variable': False}
            (root / 'new').mkdir()
            (root / 'legacy').mkdir()
            with patch('bridge.audit_logs', return_value={'fatal_lines': []}):
                new = game_device.check_capture(root / 'new', output, dataset, 7, performance=performance)
                legacy = game_device.check_capture(root / 'legacy', output, dataset, 7, performance=performance,
                                                   legacy_variable_off=True)
            message = 'Explicit class-sized dynamic palette override did not reach the game client'
            self.assertIn(message, new)
            self.assertNotIn(message, legacy)

    def test_planet_policy_snapshot_requires_compatible_game(self):
        preset = {'tie_cap_planets': True}
        current = {'schema': 1, 'lod1': 260, 'terrain_u16': 256, 'prop_u16': 128}
        saved = {'schema': 1, 'lod1': 4, 'terrain_u16': 4, 'prop_u16': 0}
        self.assertEqual(game_device.selected_planet_policy(preset, {'planet_policy': current}, 'auto'), current)
        self.assertEqual(game_device.selected_planet_policy(preset, {'planet_policy': current}, json.dumps(saved)), saved)
        self.assertIsNone(game_device.selected_planet_policy(preset, {'planet_policy': current}, 'legacy'))
        self.assertIsNone(game_device.selected_planet_policy(preset, {}, 'auto'))
        with self.assertRaises(ValueError):
            game_device.selected_planet_policy({}, {}, json.dumps(saved))
        with self.assertRaises(ValueError):
            game_device.selected_planet_policy(preset, {}, '{invalid')
        with self.assertRaises(ValueError):
            game_device.selected_planet_policy(preset, {}, 'null')
        self.assertIn('compatible game', game_device.planet_policy_game_error(saved, {}))
        self.assertIsNone(game_device.planet_policy_game_error(saved, {'capabilities': [presentation.PLANET_POLICY_CAPABILITY]}))
        self.assertTrue(game_device.planet_policy_includes({'planet_policy': saved}, 'lod1', 2, ()))
        self.assertFalse(game_device.planet_policy_includes({'planet_policy': saved}, 'lod1', 8, (8,)))

    def test_planet_policy_audit_uses_snapshot_and_requires_game_marker(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / 'device'
            output.mkdir()
            dataset = {'dataset_id': 'a' * 64, 'table_sha256': 'b' * 64,
                       'device_path': '/mnt/sdcard/rerac/gamedata/datasets/sha256-' + 'a' * 64, 'files': {}}
            policy = {'schema': 1, 'lod1': 1 << 8, 'terrain_u16': 1 << 8, 'prop_u16': 1 << 8}
            performance = {'height': 192, 'seconds': 30, 'tie_cap_planets': True, 'planet_policy': policy}
            encoded = '1:256:256:256'
            (output / 'client-command.json').write_text(json.dumps({'environment': {
                'RC_TIE_MAX_DISTANCE': 'planet-performance', 'RC_PLANET_PERFORMANCE_POLICY': encoded}}))
            required = ('planet performance policy: ' + encoded + '\n'
                        'handheld baked terrain: fixed retail LOD1 geometry\n'
                        'experimental: fixed LOD1 terrain U16 compacted 10 -> 5\n'
                        'experimental: fixed baked prop u16 indices enabled\n')
            tracked = ('Requested planet performance policy was not accepted by the game',
                       'Requested planet preset did not select fixed prop u16 indices',
                       'Requested planet preset did not select LOD1 terrain u16 compaction',
                       'Requested planet preset did not select terrain LOD1')
            with patch('bridge.audit_logs', return_value={'fatal_lines': []}):
                for label, text, expected in [('active', required, False), ('missing', '', True)]:
                    (output / 'client.log').write_text(text)
                    run = root / label
                    run.mkdir()
                    errors = game_device.check_capture(run, output, dataset, 8, performance=performance)
                    self.assertEqual(all(error in errors for error in tracked), expected)

    def test_prop_u16_planet_preset_activation_and_override(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / 'device'
            output.mkdir()
            dataset = {'dataset_id': 'a' * 64, 'table_sha256': 'b' * 64,
                       'device_path': '/mnt/sdcard/rerac/gamedata/datasets/sha256-' + 'a' * 64, 'files': {}}
            error = 'Requested planet preset did not select fixed prop u16 indices'
            for level in (7, 8):
                for label, text, override, expect_error in (
                        ('missing', '', {}, True),
                        ('active', 'experimental: fixed baked prop u16 indices enabled', {}, False),
                        ('off', '', {'fixed_prop_u16_indices': False}, False)):
                    (output / 'client.log').write_text(text + '\n')
                    (output / 'client-command.json').write_text(json.dumps({'environment': {
                        'RC_TIE_MAX_DISTANCE': 'planet-performance',
                        'RC_FIXED_PROP_U16_INDICES': '0' if override else '1'}}))
                    run = root / f'{level}-{label}'
                    run.mkdir()
                    with patch('bridge.audit_logs', return_value={'fatal_lines': []}):
                        errors = game_device.check_capture(run, output, dataset, level,
                            performance={'height': 192, 'seconds': 30, 'tie_cap_planets': True, **override})
                    self.assertEqual(error in errors, expect_error)

    def test_terrain_u16_planet_preset_checks_activation_and_explicit_off(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / 'device'
            output.mkdir()
            dataset = {'dataset_id': 'a' * 64, 'table_sha256': 'b' * 64,
                       'device_path': '/mnt/sdcard/rerac/gamedata/datasets/sha256-' + 'a' * 64, 'files': {}}
            error = 'Requested planet preset did not select LOD1 terrain u16 compaction'
            for level in (4, 7, 8, 11):
                performance = {'height': 192, 'seconds': 30, 'tie_cap_planets': True}
                with patch('bridge.audit_logs', return_value={'fatal_lines': []}):
                    for label, text, override, expect_error in (
                            ('missing', '', {}, True),
                            ('active', 'experimental: fixed LOD1 terrain U16 compacted 10 -> 5', {}, False),
                            ('off', '', {'terrain_u16': False}, False)):
                        (output / 'client.log').write_text(text + '\n')
                        (output / 'client-command.json').write_text(json.dumps({'environment': {
                            'RC_TIE_MAX_DISTANCE': 'planet-performance',
                            'RC_EXPERIMENTAL_TFRAG_U16': '0' if override else '1'}}))
                        run = root / f'{level}-{label}'
                        run.mkdir()
                        errors = game_device.check_capture(run, output, dataset, level,
                            performance={**performance, **override})
                        self.assertEqual(error in errors, expect_error)

    def test_planet_preset_requires_qualified_simplifier_or_explicit_override(self):
        preset = {'tie_cap_planets': True}
        qualified = {'capabilities': [presentation.PROP_SIMPLIFY_CAPABILITY],
                     'prop_simplifier_variant': 'quarter-error'}
        self.assertIsNone(game_device.planet_simplifier_error(preset, qualified))
        for runtime in ({}, {'capabilities': [presentation.PROP_SIMPLIFY_CAPABILITY]},
                        {'capabilities': [presentation.PROP_SIMPLIFY_CAPABILITY], 'prop_simplifier_variant': 'quarter'}):
            self.assertIn('qualified quarter-error', game_device.planet_simplifier_error(preset, runtime))
            self.assertIsNone(game_device.planet_simplifier_error({**preset, 'prop_simplify': False}, runtime))
        self.assertIsNone(game_device.planet_simplifier_error({}, {}))

    def test_planet_policy_requires_explicit_off_to_reach_client(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / 'device'
            output.mkdir()
            (output / 'client.log').write_text('display: initial window 640x480, game frame 256x192\n')
            dataset = {'dataset_id': 'a' * 64, 'table_sha256': 'b' * 64,
                       'device_path': '/mnt/sdcard/rerac/gamedata/datasets/sha256-' + 'a' * 64, 'files': {}}
            with patch('bridge.audit_logs', return_value={'fatal_lines': []}):
                for field, variable in [('grid_height_uniform', 'RC_GRID_HEIGHT_UNIFORM'),
                                        ('world_index_relevant_keys', 'RC_WORLD_INDEX_RELEVANT_KEYS'),
                                        ('terrain_lod1', 'RC_TFRAG_FIXED_LOD1'),
                                        ('terrain_u16', 'RC_EXPERIMENTAL_TFRAG_U16'),
                                        ('prop_simplify', 'RC_EXPERIMENTAL_PROP_SIMPLIFY'),
                                        ('tie_guarded_hold', 'RC_TIE_GUARDED_HOLD'),
                                        ('parallel_poses', 'RC_PARALLEL_POSES'),
                                        ('fresh_world_indices', 'RC_WORLD_INDEX_FRESH'),
                                        ('moby_prewarm', 'RC_MOBY_PREWARM')]:
                    performance = {'height': 192, 'seconds': 30, 'tie_cap_planets': True, field: False}
                    error = f'Explicitly disabled {field} did not reach the game client'
                    for value, expect_error in [(None, True), ('1', True), ('0', False)]:
                        env = {'RC_TIE_MAX_DISTANCE': 'planet-performance'}
                        if value is not None:
                            env[variable] = value
                        (output / 'client-command.json').write_text(json.dumps({'environment': env}))
                        run = root / f'{field}-{value}'
                        run.mkdir()
                        errors = game_device.check_capture(run, output, dataset, 5, performance=performance)
                        self.assertEqual(error in errors, expect_error)

    def test_preset_option_preserves_explicit_overrides(self):
        original = {'tie_cap_planets': True}
        self.assertEqual(game_device.preset_option(original, 'session', 'auto', 'moby_prewarm'), original)
        self.assertIs(game_device.preset_option(original, 'session', '0', 'moby_prewarm')['moby_prewarm'], False)
        self.assertIs(game_device.preset_option(original, 'session', '1', 'moby_prewarm')['moby_prewarm'], True)
        self.assertIs(game_device.preset_option(original, 'session', '0', 'grid_height_uniform')['grid_height_uniform'], False)
        self.assertIs(game_device.preset_option(original, 'session', '0', 'world_index_relevant_keys')['world_index_relevant_keys'], False)
        self.assertEqual(game_device.preset_option({}, 'session', '0', 'moby_prewarm'), {})

    def test_scripted_controls_require_a_bounded_exploratory_run(self):
        original = {'seconds': 30, 'height': 192}
        script = '0-179:stick 0 -1,180-200:press X'
        self.assertEqual(game_device.play_script_option(original, 'session', script)['play_script'], script)
        self.assertEqual(game_device.play_script_option(original, 'session', ''), original)
        for perf, session, invalid in [(None, 'session', script), (original, None, script),
                                       (original, 'session', '0:stick 0 -1\n'),
                                       (original, 'session', 'a' * 1025)]:
            with self.assertRaises(ValueError):
                game_device.play_script_option(perf, session, invalid)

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
            info = {'capabilities': [presentation.GAME_CAPABILITY, presentation.PERFORMANCE_DIAGNOSTICS_CAPABILITY,
                                     presentation.PROP_SIMPLIFY_CAPABILITY],
                    'prop_simplifier_variant': 'quarter-error'}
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
                ('RERAC_HANDHELD_TERRAIN_U16', 'terrain_u16', '0', False),
                ('RERAC_HANDHELD_TERRAIN_U16', 'terrain_u16', '1', True),
                ('RERAC_HANDHELD_OMIT_SHRUBS', 'omit_shrubs', '0', False),
                ('RERAC_HANDHELD_OMIT_SHRUBS', 'omit_shrubs', '1', True),
                ('RERAC_HANDHELD_OMIT_TIES', 'omit_ties', '0', False),
                ('RERAC_HANDHELD_OMIT_TIES', 'omit_ties', '1', True),
                ('RERAC_HANDHELD_TIE_GUARDED_HOLD', 'tie_guarded_hold', '0', False),
                ('RERAC_HANDHELD_TIE_GUARDED_HOLD', 'tie_guarded_hold', '1', True),
                ('RERAC_HANDHELD_FIXED_PROP_U16_INDICES', 'fixed_prop_u16_indices', '0', False),
                ('RERAC_HANDHELD_FIXED_PROP_U16_INDICES', 'fixed_prop_u16_indices', '1', True),
                ('RERAC_HANDHELD_AUDIO', 'audio', '0', False),
                ('RERAC_HANDHELD_AUDIO', 'audio', '1', True),
                ('RERAC_HANDHELD_OMIT_SEA', 'omit_sea', '0', False),
                ('RERAC_HANDHELD_OMIT_SEA', 'omit_sea', '1', True),
                ('RERAC_HANDHELD_SIMPLE_SEA', 'simple_sea', '0', False),
                ('RERAC_HANDHELD_SIMPLE_SEA', 'simple_sea', '1', True),
                ('RERAC_HANDHELD_NO_LIGHT', 'no_light', '0', False),
                ('RERAC_HANDHELD_NO_LIGHT', 'no_light', '1', True),
                ('RERAC_HANDHELD_REUSE_MESH_VERTICES', 'reuse_mesh_vertices', '0', False),
                ('RERAC_HANDHELD_REUSE_MESH_VERTICES', 'reuse_mesh_vertices', '1', True),
                ('RERAC_HANDHELD_REUSE_MESH_INDICES', 'reuse_mesh_indices', '0', False),
                ('RERAC_HANDHELD_REUSE_MESH_INDICES', 'reuse_mesh_indices', '1', True),
                ('RERAC_HANDHELD_REDUCE_DISTANT_SPARKS', 'reduce_distant_sparks', '0', False),
                ('RERAC_HANDHELD_REDUCE_DISTANT_SPARKS', 'reduce_distant_sparks', '1', True),
                ('RERAC_HANDHELD_REDUCE_KALEBO_TRAFFIC', 'reduce_kalebo_traffic', '0', False),
                ('RERAC_HANDHELD_REDUCE_KALEBO_TRAFFIC', 'reduce_kalebo_traffic', '1', True),
                ('RERAC_HANDHELD_FAST_EFFECTS', 'fast_effects', '0', False),
                ('RERAC_HANDHELD_FAST_EFFECTS', 'fast_effects', '1', True),
                ('RERAC_HANDHELD_SPATIAL_MOBY_PALETTE', 'spatial_moby_palette', '0', False),
                ('RERAC_HANDHELD_SPATIAL_MOBY_PALETTE', 'spatial_moby_palette', '1', True),
                ('RERAC_HANDHELD_DENSE_DYNAMIC_PALETTE', 'dense_dynamic_palette', '0', False),
                ('RERAC_HANDHELD_DENSE_DYNAMIC_PALETTE', 'dense_dynamic_palette', '1', True),
                ('RERAC_HANDHELD_DISABLE_GIZMOS', 'disable_gizmos', '0', False),
                ('RERAC_HANDHELD_DISABLE_GIZMOS', 'disable_gizmos', '1', True),
                ('RERAC_HANDHELD_TRIM_POSTPROCESS', 'trim_postprocess', '0', False),
                ('RERAC_HANDHELD_TRIM_POSTPROCESS', 'trim_postprocess', '1', True),
                ('RERAC_HANDHELD_TRIM_SCENE_PLUGINS', 'trim_scene_plugins', '0', False),
                ('RERAC_HANDHELD_TRIM_SCENE_PLUGINS', 'trim_scene_plugins', '1', True),
                ('RERAC_HANDHELD_TRIM_UNUSED_TEXT', 'trim_unused_text', '0', False),
                ('RERAC_HANDHELD_TRIM_UNUSED_TEXT', 'trim_unused_text', '1', True),
                ('RERAC_HANDHELD_TIE_CAP_200', 'tie_cap_200', '0', False),
                ('RERAC_HANDHELD_TIE_CAP_200', 'tie_cap_200', '1', True),
                ('RERAC_HANDHELD_TIE_CAP_120', 'tie_cap_120', '0', False),
                ('RERAC_HANDHELD_TIE_CAP_120', 'tie_cap_120', '1', True),
                ('RERAC_HANDHELD_TIE_CAP_100', 'tie_cap_100', '0', False),
                ('RERAC_HANDHELD_TIE_CAP_100', 'tie_cap_100', '1', True),
                ('RERAC_HANDHELD_TIE_CAP_160', 'tie_cap_160', '0', False),
                ('RERAC_HANDHELD_TIE_CAP_160', 'tie_cap_160', '1', True),
                ('RERAC_HANDHELD_KALEBO_SELECTIVE_PROP_CAP', 'kalebo_selective_prop_cap', '0', False),
                ('RERAC_HANDHELD_KALEBO_SELECTIVE_PROP_CAP', 'kalebo_selective_prop_cap', '1', True),
                ('RERAC_HANDHELD_GRID_HEIGHT_UNIFORM', 'grid_height_uniform', '0', False),
                ('RERAC_HANDHELD_GRID_HEIGHT_UNIFORM', 'grid_height_uniform', '1', True),
                ('RERAC_HANDHELD_WORLD_INDEX_RELEVANT_KEYS', 'world_index_relevant_keys', '0', False),
                ('RERAC_HANDHELD_WORLD_INDEX_RELEVANT_KEYS', 'world_index_relevant_keys', '1', True),
                ('RERAC_HANDHELD_TIE_CAP_PLANETS', 'tie_cap_planets', '0', False),
                ('RERAC_HANDHELD_TIE_CAP_PLANETS', 'tie_cap_planets', '1', True),
                ('RERAC_HANDHELD_SEA_SKIP_POOL_L2', 'sea_skip_pool_l2', '0', False),
                ('RERAC_HANDHELD_SEA_SKIP_POOL_L2', 'sea_skip_pool_l2', '1', True),
                ('RERAC_HANDHELD_OCEAN_HOLD', 'ocean_hold', '0', False),
                ('RERAC_HANDHELD_OCEAN_HOLD', 'ocean_hold', '1', True),
                ('RERAC_HANDHELD_POOL_MOTION_BANK', 'pool_motion_bank', '0', False),
                ('RERAC_HANDHELD_POOL_MOTION_BANK', 'pool_motion_bank', '1', True),
                ('RERAC_HANDHELD_MOBY_FADE_PREWARM', 'moby_fade_prewarm', '0', False),
                ('RERAC_HANDHELD_MOBY_FADE_PREWARM', 'moby_fade_prewarm', '1', True),
                ('RERAC_HANDHELD_MOBY_TRANSLUCENT_PREWARM', 'moby_translucent_prewarm', '0', False),
                ('RERAC_HANDHELD_SPARSE_ATTACH_PALETTE', 'sparse_attach_palette', '0', False),
                ('RERAC_HANDHELD_SPARSE_ATTACH_PALETTE', 'sparse_attach_palette', '1', True),
                ('RERAC_HANDHELD_THREE_TICK_BUDGET', 'three_tick_budget', '0', False),
                ('RERAC_HANDHELD_THREE_TICK_BUDGET', 'three_tick_budget', '1', True),
                ('RERAC_HANDHELD_RECOVER_FRAME_DEBT', 'recover_frame_debt', '0', False),
                ('RERAC_HANDHELD_RECOVER_FRAME_DEBT', 'recover_frame_debt', '1', True),
                ('RERAC_HANDHELD_RECOVER_GENTLE', 'recover_gentle', '0', False),
                ('RERAC_HANDHELD_RECOVER_GENTLE', 'recover_gentle', '1', True),
                ('RERAC_HANDHELD_SEED_UMBRIS_BOLT_PARTS', 'seed_umbris_bolt_parts', '0', False),
                ('RERAC_HANDHELD_SEED_UMBRIS_BOLT_PARTS', 'seed_umbris_bolt_parts', '1', True),
                ('RERAC_HANDHELD_DEFER_LATE_PIPELINE_TRIMS', 'defer_late_pipeline_trims', '0', False),
                ('RERAC_HANDHELD_DEFER_LATE_PIPELINE_TRIMS', 'defer_late_pipeline_trims', '1', True),
                ('RERAC_HANDHELD_DISABLE_ACTOR_ARRAYS', 'disable_actor_arrays', '0', False),
                ('RERAC_HANDHELD_DISABLE_ACTOR_ARRAYS', 'disable_actor_arrays', '1', True),
                ('RERAC_HANDHELD_ASYNC_PIPELINES', 'async_pipelines', '0', False),
                ('RERAC_HANDHELD_ASYNC_PIPELINES', 'async_pipelines', '1', True),
                ('RERAC_HANDHELD_SKIP_HIDDEN_HERO_PALETTE', 'skip_hidden_hero_palette', '0', False),
                ('RERAC_HANDHELD_SKIP_HIDDEN_HERO_PALETTE', 'skip_hidden_hero_palette', '1', True),
                ('RERAC_HANDHELD_LARGE_RETAINED_FX', 'large_retained_fx', '0', False),
                ('RERAC_HANDHELD_LARGE_RETAINED_FX', 'large_retained_fx', '1', True),
                ('RERAC_HANDHELD_SKY_BATCH', 'sky_batch', '0', False),
                ('RERAC_HANDHELD_SKY_BATCH', 'sky_batch', '1', True),
                ('RERAC_HANDHELD_AUDIO_LINEAR', 'audio_linear', '0', False),
                ('RERAC_HANDHELD_AUDIO_LINEAR', 'audio_linear', '1', True),
                ('RERAC_HANDHELD_AUDIO_PROFILE', 'audio_profile', '0', False),
                ('RERAC_HANDHELD_AUDIO_PROFILE', 'audio_profile', '1', True),
                ('RERAC_HANDHELD_AUDIO_ASYNC', 'audio_async', '0', False),
                ('RERAC_HANDHELD_AUDIO_ASYNC', 'audio_async', '1', True),
                ('RERAC_HANDHELD_AUDIO_ASYNC_PROFILE', 'audio_async_profile', '0', False),
                ('RERAC_HANDHELD_AUDIO_ASYNC_PROFILE', 'audio_async_profile', '1', True),
                ('RERAC_HANDHELD_EXTRACT_PROFILE', 'extract_profile', '0', False),
                ('RERAC_HANDHELD_EXTRACT_PROFILE', 'extract_profile', '1', True),
                ('RERAC_HANDHELD_EXTRACT_SINGLE_THREAD', 'extract_single_thread', '0', False),
                ('RERAC_HANDHELD_EXTRACT_SINGLE_THREAD', 'extract_single_thread', '1', True),
                ('RERAC_HANDHELD_MOBY_PREFETCH', 'moby_prefetch', '0', False),
                ('RERAC_HANDHELD_MOBY_PREFETCH', 'moby_prefetch', '1', True),
                ('RERAC_HANDHELD_PARALLEL_POSES', 'parallel_poses', '0', False),
                ('RERAC_HANDHELD_PARALLEL_POSES', 'parallel_poses', '1', True),
                ('RERAC_HANDHELD_WHOLE_SYSTEM_TIMINGS', 'whole_system_timings', '0', False),
                ('RERAC_HANDHELD_WHOLE_SYSTEM_TIMINGS', 'whole_system_timings', '1', True),
            ]:
                run = root / ('run-' + field + '-' + option)
                run.mkdir()
                with self.subTest(field=field, option=option), patch.dict('os.environ', {
                        'RERAC_HANDHELD_DISABLE_MOBY_METAL': '0', 'RERAC_HANDHELD_DIRECT_PRESENT': '0', 'RERAC_HANDHELD_WHOLE_SYSTEM_TIMINGS': '0',
                        'RERAC_HANDHELD_TIE_CAP_200': '1' if field == 'kalebo_selective_prop_cap' else '0',
                        'RERAC_HANDHELD_TERRAIN_LOD1': '1' if field == 'terrain_u16' else '0',
                        'RERAC_HANDHELD_AUDIO': '1' if field in ('audio_linear', 'audio_profile', 'audio_async', 'audio_async_profile', 'recover_gentle') else '0',
                        'RERAC_HANDHELD_AUDIO_ASYNC': '1' if field == 'audio_async_profile' else '0', variable: option}), \
                     patch.object(presentation, 'validate', return_value=(runtime, info)), \
                     patch.object(presentation, 'verify_runtime', return_value=[]), \
                     patch.object(game_device, 'dataset_reference', return_value={'dataset_id': 'fixture'}), \
                     patch.object(presentation, 'device_workload', return_value=[]) as workload:
                    errors = game_device.device(run, {}, root, runtime, reference, root, None,
                        level=16 if field == 'kalebo_selective_prop_cap' else (9 if field == 'spatial_moby_palette' else (2 if field == 'fixed_prop_u16_indices' else (5 if field == 'terrain_u16' else 1))),
                        performance=original, exploratory_session='session')
                self.assertEqual(errors, [])
                forwarded = workload.call_args.kwargs['performance']
                self.assertEqual(forwarded.get(field, False), enabled)
                if field in ('recover_frame_debt', 'recover_gentle'):
                    if enabled:
                        self.assertIs(forwarded[field], True)
                    else:
                        self.assertNotIn(field, forwarded)
                self.assertNotIn(field, original)

            opts = {'RERAC_HANDHELD_MOBY_PREWARM': '1', 'RERAC_HANDHELD_MOBY_FADE_PREWARM': '1',
                    'RERAC_HANDHELD_MOBY_TRANSLUCENT_PREWARM': '1'}
            run = root / 'run-translucent'
            run.mkdir()
            with patch.dict('os.environ', opts, clear=True), \
                 patch.object(presentation, 'validate', return_value=(runtime, info)), \
                 patch.object(presentation, 'verify_runtime', return_value=[]), \
                 patch.object(game_device, 'dataset_reference', return_value={'dataset_id': 'fixture'}), \
                 patch.object(presentation, 'device_workload', return_value=[]) as workload:
                self.assertEqual(game_device.device(run, {}, root, runtime, reference, root, None,
                    level=11, performance=original, exploratory_session='session'), [])
                self.assertTrue(workload.call_args.kwargs['performance']['moby_translucent_prewarm'])
                kalebo_run = root / 'run-kalebo-translucent'
                kalebo_run.mkdir()
                self.assertEqual(game_device.device(kalebo_run, {}, root, runtime, reference, root, None,
                    level=16, performance=original, exploratory_session='session'), [])
                batalia_run = root / 'run-batalia-translucent'
                batalia_run.mkdir()
                self.assertEqual(game_device.device(batalia_run, {}, root, runtime, reference, root, None,
                    level=8, performance=original, exploratory_session='session'), [])
                quartu_run = root / 'run-quartu-translucent'
                quartu_run.mkdir()
                self.assertEqual(game_device.device(quartu_run, {}, root, runtime, reference, root, None,
                    level=15, performance=original, exploratory_session='session'), [])
                with self.assertRaises(ValueError):
                    game_device.device(run, {}, root, runtime, reference, root, None,
                        level=7, performance=original, exploratory_session='session')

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

    def test_reviewed_previous_runtime_is_request_scoped(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            runtime, reference = root / 'runtime', root / 'reference'
            (runtime / 'runtime').mkdir(parents=True)
            reference.mkdir()
            source = (game_device.REPO / 'crates/rc-engine/handheld/client.py').read_bytes()
            source = source.replace(presentation.GRID_PRESET_OFF_BRANCH, b'', 1)
            source = source.replace(presentation.WORLD_INDEX_PRESET_OFF_BRANCH, b'', 1)
            (runtime / 'runtime/client.py').write_bytes(source)
            (runtime / 'build-info.json').write_text('{}')
            (reference / 'runtime-candidate.json').write_text(json.dumps({'manifest_sha256': '0' * 64}))
            info = {'capabilities': [presentation.GAME_CAPABILITY, presentation.PERFORMANCE_DIAGNOSTICS_CAPABILITY]}
            for label, overrides, accepted in [
                ('numeric', {'RERAC_HANDHELD_TIE_CAP_120': '1'}, True),
                ('explicit-off', {'RERAC_HANDHELD_TIE_CAP_PLANETS': '1', 'RERAC_HANDHELD_GRID_HEIGHT_UNIFORM': '0'}, False),
                ('cache-off', {'RERAC_HANDHELD_TIE_CAP_PLANETS': '1', 'RERAC_HANDHELD_WORLD_INDEX_RELEVANT_KEYS': '0'}, False),
            ]:
                run = root / label
                run.mkdir()
                with patch.dict('os.environ', overrides, clear=True), \
                     patch.object(presentation, 'validate', return_value=(runtime, info)), \
                     patch.object(presentation, 'verify_runtime', return_value=[]) as verify, \
                     patch.object(presentation, 'verify_client_diagnostics_delta', return_value=[]) as delta, \
                     patch.object(game_device, 'dataset_reference', return_value={'dataset_id': 'fixture'}), \
                     patch.object(presentation, 'device_workload', return_value=[]):
                    errors = game_device.device(run, {}, root, runtime, reference, root, None,
                        level=5, performance={'seconds': 15, 'height': 192}, exploratory_session='session')
                self.assertEqual(errors == [], accepted)
                self.assertEqual(verify.called, accepted)
                self.assertEqual(delta.called, accepted)
                if accepted:
                    self.assertTrue(delta.call_args.kwargs['performance']['tie_cap_120'])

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
        preset = {**original, 'tie_cap_planets': True}
        self.assertIs(game_device.terrain_lod1_option(preset, 'session', '0')['terrain_lod1'], False)
        self.assertIs(game_device.terrain_lod1_option(preset, 'session', 'auto'), preset)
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

    def test_post_start_present_windows_excludes_warmup(self):
        log = ('GLES completed presents: 2.3/s;\n'
               'GLES completed presents: 26.4/s;\n'
               'performance window: 30 seconds begin\n'
               'GLES completed presents: 20.0/s;\n'
               'GLES completed presents: 20.4/s;\n')
        self.assertEqual(game_device.post_start_present_windows(log), [20.0, 20.4])
        self.assertIsNone(game_device.post_start_present_windows('GLES completed presents: 30.0/s;'))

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
                        for policy in ('normal', 'recover_frame_debt', 'recover_gentle', 'suppress_tie_raster', 'suppress_tie_vertices', 'position_only_tie', 'clip_tie_depth', 'fixed_tie_mip', 'approx_tie_fog', 'fixed_prop_u16_indices', 'prop_simplify'):
                            result = root / policy
                            result.mkdir()
                            requested = {'seconds': 10, 'audio': True}
                            if policy != 'normal': requested[policy] = True
                            self.assertEqual(game_device.check_performance(result, root,
                                requested), [])
                            recorded = json.loads((result / 'performance-result.json').read_text())
                            self.assertIs(recorded['target_met'], policy == 'normal')
                        report['fps']=100
                        (root/'performance.json').write_text(json.dumps(report))
                        second=root/'forged';second.mkdir()
                        self.assertIn('Malformed',game_device.check_performance(second,root,{'seconds':10})[0])

    def test_counter_reset_marks_actual_game_speed_unavailable(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            report = {'schema': 1, 'kind': 'rerac-normal-clock-performance', 'seconds': 10,
                      'frames': 400, 'fps': 40, 'game_ticks': 600, 'game_hz': 60,
                      'frame_intervals_ms': [25] * 400}
            (root / 'performance.json').write_text(json.dumps(report))
            present = 'GLES completed presents: 40.0/s;\n' * 3
            numeric = 'performance simulation: 600 Game::counter ticks / 10.000000s = 60.000 Hz; fixed-schedule ticks 600;\n'
            unavailable = 'performance simulation: unavailable Game::counter discontinuity / 10.000000s; fixed-schedule ticks 600;\n'
            for name, text in [
                ('new', 'performance window: begin\n' + present + unavailable),
                ('old-death', 'performance window: begin\ngameplay: death reload: happened\n' + present + numeric),
            ]:
                out = root / name
                out.mkdir()
                (root / 'client.log').write_text(text + 'performance complete: done\n')
                self.assertEqual(game_device.check_performance(out, root, {'seconds': 10, 'audio': True}, exploratory=True), [])
                result = json.loads((out / 'performance-result.json').read_text())
                self.assertIsNone(result['actual_game_ticks'])
                self.assertIsNone(result['actual_game_hz'])
                self.assertTrue(result['actual_game_unavailable_reason'])
                self.assertFalse(result['measured_target_conditions'])
                self.assertFalse(result['target_met'])
                strict = root / (name + '-strict')
                strict.mkdir()
                self.assertIn('Actual game speed unavailable', game_device.check_performance(strict, root, {'seconds': 10})[0])
            before = root / 'before-window'
            before.mkdir()
            (root / 'client.log').write_text('gameplay: death reload: earlier\nperformance window: begin\n' + present + numeric + 'performance complete: done\n')
            self.assertEqual(game_device.check_performance(before, root, {'seconds': 10}), [])
            conflicting = root / 'conflicting'
            conflicting.mkdir()
            (root / 'client.log').write_text(present + numeric + unavailable + 'performance complete: done\n')
            self.assertIn('Malformed', game_device.check_performance(conflicting, root, {'seconds': 10})[0])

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

    def test_capture_requires_the_requested_pipeline_mode(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / 'device'
            output.mkdir()
            log = output / 'client.log'
            log.write_text('display: initial window 640x480, game frame 256x192\n')
            (output / 'client-command.json').write_text(json.dumps({'environment': {'RC_PIPELINE_SYNC': '0'}}))
            dataset = {'dataset_id': 'a' * 64, 'table_sha256': 'b' * 64,
                       'device_path': '/mnt/sdcard/rerac/gamedata/datasets/sha256-' + 'a' * 64, 'files': {}}
            performance = {'height': 192, 'seconds': 30}
            sync_run, async_run, conflicting_run = (root / name for name in ('sync', 'async', 'conflicting'))
            for run in (sync_run, async_run, conflicting_run):
                run.mkdir()
            with patch('bridge.audit_logs', return_value={'fatal_lines': []}):
                sync_errors = game_device.check_capture(sync_run, output, dataset, 1, performance=performance)
                async_errors = game_device.check_capture(async_run, output, dataset, 1,
                    performance={**performance, 'async_pipelines': True})
                log.write_text(log.read_text() + 'render pipelines: synchronous compilation enabled\n')
                contradictory = game_device.check_capture(conflicting_run, output, dataset, 1,
                    performance={**performance, 'async_pipelines': True})
            self.assertIn('Missing full-game capture evidence: render pipelines: synchronous compilation enabled', sync_errors)
            self.assertNotIn('Missing full-game capture evidence: render pipelines: synchronous compilation enabled', async_errors)
            self.assertNotIn('Requested asynchronous pipeline compilation did not reach the game client', async_errors)
            self.assertIn('Game unexpectedly enabled synchronous pipeline compilation', contradictory)

    def test_explicit_translucent_policy_marker_and_readiness_for_quartu_and_batalia(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / 'device'
            output.mkdir()
            env = {'RC_TIE_MAX_DISTANCE': 'planet-performance', 'RC_MOBY_PREWARM': '1',
                   'RC_MOBY_FADE_PREWARM': '1', 'RC_MOBY_TRANSLUCENT_PREWARM': '1'}
            (output / 'client-command.json').write_text(json.dumps({'environment': env}))
            dataset = {'dataset_id': 'a' * 64, 'table_sha256': 'b' * 64,
                       'device_path': '/mnt/sdcard/rerac/gamedata/datasets/sha256-' + 'a' * 64, 'files': {}}
            performance = {'height': 192, 'seconds': 30, 'tie_cap_planets': True,
                           'moby_prewarm': True, 'moby_fade_prewarm': True, 'moby_translucent_prewarm': True}
            policy_error = 'Requested planet-specific prewarm policy did not activate for this level'
            ready_error = 'Requested translucent moby pipelines did not both become ready'
            with patch('bridge.audit_logs', return_value={'fatal_lines': []}):
                for level in (8, 15):
                    log = output / 'client.log'
                    log.write_text(f'moby prewarm: planet-performance level {level} additive=true fade=true translucent=true\n')
                    run = root / f'run-{level}'
                    run.mkdir()
                    errors = game_device.check_capture(run, output, dataset, level, performance=performance)
                    self.assertNotIn(policy_error, errors)
                    self.assertIn(ready_error, errors)
                    log.write_text(log.read_text() + 'moby fade prewarm: exact main-view EffectTested { aref: 96 } pipeline ready\n'
                                   'moby fade prewarm: exact main-view EffectLowAlpha { aref: 96 } pipeline ready\n')
                    ready_run = root / f'run-{level}-ready'
                    ready_run.mkdir()
                    errors = game_device.check_capture(ready_run, output, dataset, level, performance=performance)
                    self.assertNotIn(ready_error, errors)

                ordinary_error = 'Requested ordinary moby pipelines did not all become ready'
                env['RC_MOBY_ORDINARY_PREWARM'] = '1'
                (output / 'client-command.json').write_text(json.dumps({'environment': env}))
                ordinary = {**performance, 'moby_ordinary_prewarm': True}
                run = root / 'ordinary-missing'
                run.mkdir()
                self.assertIn(ordinary_error, game_device.check_capture(run, output, dataset, 15, performance=ordinary))
                with log.open('a') as f:
                    for name in ('OpaqueTested', 'LateTested', 'ColorOnlyLowAlpha'):
                        f.write(f'moby fade prewarm: exact main-view {name} {{ aref: 96 }} pipeline ready\n')
                run = root / 'ordinary-ready'
                run.mkdir()
                self.assertNotIn(ordinary_error, game_device.check_capture(run, output, dataset, 15, performance=ordinary))
                # The planet preset also enables this on Quartu without any
                # explicit switches; an explicit off remains a valid control.
                auto = {'height': 192, 'seconds': 30, 'tie_cap_planets': True}
                (output / 'client-command.json').write_text(json.dumps({'environment': {'RC_TIE_MAX_DISTANCE': 'planet-performance'}}))
                run = root / 'ordinary-auto'
                run.mkdir()
                errors = game_device.check_capture(run, output, dataset, 15, performance=auto)
                self.assertNotIn(policy_error, errors)
                self.assertNotIn(ordinary_error, errors)
                log.write_text('moby prewarm: planet-performance level 15 additive=true fade=true translucent=true\n')
                run = root / 'ordinary-auto-missing'
                run.mkdir()
                self.assertIn(ordinary_error, game_device.check_capture(run, output, dataset, 15, performance=auto))
                run = root / 'ordinary-auto-off'
                run.mkdir()
                errors = game_device.check_capture(run, output, dataset, 15,
                    performance={**auto, 'moby_ordinary_prewarm': False})
                self.assertNotIn(ordinary_error, errors)

    def test_capture_requires_selective_prop_activation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / 'device'
            output.mkdir()
            log = output / 'client.log'
            log.write_text('display: initial window 640x480, game frame 256x192\n')
            (output / 'client-command.json').write_text(json.dumps({'environment': {
                'RC_KALEBO_SELECTIVE_PROP_CAP': '1', 'RC_TIE_MAX_DISTANCE': '200'}}))
            dataset = {'dataset_id': 'a' * 64, 'table_sha256': 'b' * 64,
                       'device_path': '/mnt/sdcard/rerac/gamedata/datasets/sha256-' + 'a' * 64, 'files': {}}
            performance = {'height': 192, 'seconds': 30, 'tie_cap_200': True, 'kalebo_selective_prop_cap': True}
            absent, active = (root / name for name in ('absent', 'active'))
            absent.mkdir()
            active.mkdir()
            with patch('bridge.audit_logs', return_value={'fatal_lines': []}):
                errors = game_device.check_capture(absent, output, dataset, 16, performance=performance)
                log.write_text(log.read_text() + 'experimental: selectively shortened Kalebo prop distances\n')
                ok = game_device.check_capture(active, output, dataset, 16, performance=performance)
            marker_error = 'Requested Kalebo selective prop cap did not activate in the game client'
            self.assertIn(marker_error, errors)
            self.assertNotIn(marker_error, ok)

    def test_capture_requires_current_planet_cap_policy_marker(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / 'device'
            output.mkdir()
            log = output / 'client.log'
            (output / 'client-command.json').write_text(json.dumps({'environment': {
                'RC_TIE_MAX_DISTANCE': 'planet-performance'}}))
            dataset = {'dataset_id': 'a' * 64, 'table_sha256': 'b' * 64,
                       'device_path': '/mnt/sdcard/rerac/gamedata/datasets/sha256-' + 'a' * 64, 'files': {}}
            performance = {'height': 192, 'seconds': 30, 'tie_cap_planets': True}
            error = 'Requested planet-specific prop distance policy did not activate for this level'
            with patch('bridge.audit_logs', return_value={'fatal_lines': []}):
                for level, marker in [
                    (2, 'experimental: distant static props uncapped (level 2, policy PlanetPerformance)'),
                    (4, 'experimental: distant static props capped at 120 units (level 4, policy PlanetPerformance)'),
                    (5, 'experimental: distant static props uncapped (level 5, policy PlanetPerformance)'),
                    (6, 'experimental: distant static props uncapped (level 6, policy PlanetPerformance)'),
                    (8, 'experimental: distant static props uncapped (level 8, policy PlanetPerformance)'),
                    (9, 'experimental: distant static props uncapped (level 9, policy PlanetPerformance)'),
                    (11, 'experimental: distant static props capped at 120 units (level 11, policy PlanetPerformance)'),
                    (15, 'experimental: distant static props uncapped (level 15, policy PlanetPerformance)'),
                    (16, 'experimental: distant static props capped at 200 units (level 16, policy PlanetPerformance)'),
                    (18, 'experimental: distant static props capped at 120 units (level 18, policy PlanetPerformance)'),
                    (17, 'experimental: distant static props uncapped (level 17, policy PlanetPerformance)'),
                ]:
                    display = 'display: initial window 640x480, game frame 256x192\n'
                    old_rilgar_cap = 'experimental: distant static props capped at 100 units (level 5, policy PlanetPerformance)\n'
                    log.write_text(display + (old_rilgar_cap if level == 5 else ''))
                    missing = root / f'missing-{level}'
                    active = root / f'active-{level}'
                    missing.mkdir()
                    active.mkdir()
                    self.assertIn(error, game_device.check_capture(missing, output, dataset, level, performance=performance))
                    log.write_text(display + marker + '\n')
                    prewarm_error = 'Requested planet-specific prewarm policy did not activate for this level'
                    errors = game_device.check_capture(active, output, dataset, level, performance=performance)
                    self.assertNotIn(error, errors)
                    self.assertIn(prewarm_error, errors)
                    grid_error = 'Requested planet-specific Rilgar grid policy did not activate'
                    self.assertEqual(grid_error in errors, level == 5)
                    cache_error = 'Requested planet-specific static-world selection cache did not activate'
                    self.assertEqual(cache_error in errors, level in (4, 5, 11, 16, 18))
                    terrain_error = 'Requested planet preset did not select terrain LOD1'
                    terrain_lod1 = level in (2, 4, 5, 6, 8, 9, 11, 16, 18)
                    self.assertEqual(terrain_error in errors, terrain_lod1)
                    fresh_error = 'Requested planet preset did not select fresh world-index allocations'
                    fresh = level in (2, 6, 15, 16, 18)
                    self.assertEqual(fresh_error in errors, fresh)
                    u16_error = 'Requested planet preset did not select fixed prop u16 indices'
                    prop_u16 = level in (2, 5, 6, 8, 9, 11, 15, 16, 18)
                    self.assertEqual(u16_error in errors, prop_u16)
                    enabled = str(level in (2, 5, 8, 11, 15, 16)).lower()
                    translucent = str(level in (11, 15)).lower()
                    log.write_text(log.read_text() + f'moby prewarm: planet-performance level {level} additive={enabled} fade={enabled} translucent={translucent}\n')
                    if level == 5:
                        log.write_text(log.read_text() + 'experimental: Rilgar liquid grid uses live uniform height\n')
                    if level in (4, 5, 11, 16, 18):
                        log.write_text(log.read_text() + 'experimental: static-world index selections use relevant dependencies\n')
                    if terrain_lod1:
                        log.write_text(log.read_text() + 'handheld baked terrain: fixed retail LOD1 geometry\n')
                    if fresh:
                        log.write_text(log.read_text() + f'experimental: planet world-index allocation level {level} fresh=true\n')
                    if prop_u16:
                        log.write_text(log.read_text() + 'experimental: fixed baked prop u16 indices enabled\n')
                    ready = root / f'ready-{level}'
                    ready.mkdir()
                    errors = game_device.check_capture(ready, output, dataset, level, performance=performance)
                    self.assertNotIn(prewarm_error, errors)
                    self.assertNotIn(grid_error, errors)
                    self.assertNotIn(cache_error, errors)
                    self.assertNotIn(terrain_error, errors)
                    self.assertNotIn(fresh_error, errors)
                    self.assertNotIn(u16_error, errors)
