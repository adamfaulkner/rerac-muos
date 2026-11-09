"""Runtime candidate and controller failure-report guards without device access."""

import copy
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'crates/rc-engine/handheld'))
import launch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import presentation


class RuntimeDeltaCompatibility(unittest.TestCase):
    def test_default_planet_policy_enables_compact_quartu_lod1(self):
        policy = presentation.PLANET_POLICY_DEFAULT
        self.assertTrue(policy['lod1'] & (1 << 15))
        self.assertTrue(policy['terrain_u16'] & (1 << 15))
        self.assertEqual(policy['terrain_u16'] & ~policy['lod1'], 0)

    def test_previous_client_reused_only_when_dense_palette_is_absent(self):
        current = (presentation.REPO / 'crates/rc-engine/handheld/client.py').read_bytes()
        pre_variable_auto = (current.replace(presentation.DENSE_PALETTE_VARIABLE_AUTO_FIELD, presentation.DENSE_PALETTE_VARIABLE_FIELD)
                             .replace(presentation.DENSE_PALETTE_VARIABLE_AUTO_VALIDATION, b'', 1))
        pre_variable = (pre_variable_auto.replace(presentation.DENSE_PALETTE_VARIABLE_FIELD, presentation.DENSE_PALETTE_AUTO_FIELD)
                        .replace(presentation.DENSE_PALETTE_VARIABLE_VALIDATION, b'', 1)
                        .replace(presentation.DENSE_PALETTE_VARIABLE_ENV, b'', 1))
        pre_auto = (pre_variable.replace(presentation.DENSE_PALETTE_AUTO_FIELD, presentation.DENSE_PALETTE_FIELD)
                    .replace(presentation.DENSE_PALETTE_AUTO_VALIDATION, b'', 1))
        old = (pre_auto.replace(presentation.DENSE_PALETTE_FIELD, presentation.DENSE_PALETTE_PREVIOUS_FIELD)
               .replace(presentation.DENSE_PALETTE_ENV, b'', 1))
        with tempfile.TemporaryDirectory() as temp:
            client = Path(temp) / 'client.py'
            explicit_variable = pre_variable_auto.replace(presentation.DENSE_PALETTE_VARIABLE_ENV, presentation.DENSE_PALETTE_VARIABLE_EXPLICIT_ENV, 1)
            client.write_bytes(explicit_variable)
            self.assertTrue(presentation.compatible_game_client(client, {'dense_dynamic_palette': True, 'dense_dynamic_palette_variable': True}))
            self.assertFalse(presentation.compatible_game_client(client, {'dense_dynamic_palette': True, 'dense_dynamic_palette_variable': False}))
            self.assertTrue(presentation.compatible_game_client(client, {'dense_dynamic_palette': True, 'dense_dynamic_palette_variable': False}, legacy_variable_off=True))
            self.assertFalse(presentation.compatible_game_client(client, {'dense_dynamic_palette_variable_auto': True, 'tie_cap_planets': True}))
            self.assertFalse(presentation.compatible_game_client(client, {'dense_dynamic_palette_variable_auto': True, 'tie_cap_planets': True}, legacy_variable_off=True))
            client.write_bytes(pre_variable)
            self.assertTrue(presentation.compatible_game_client(client, {'dense_dynamic_palette': True}))
            self.assertFalse(presentation.compatible_game_client(client, {'dense_dynamic_palette': True, 'dense_dynamic_palette_variable': True}))
            client.write_bytes(old)
            self.assertTrue(presentation.compatible_game_client(client, {'tie_cap_planets': True}))
            for value in (True, False):
                self.assertFalse(presentation.compatible_game_client(client, {'dense_dynamic_palette': value}))
            retired = (old.replace(presentation.RETIRED_DYNAMIC_FAR_BASE, presentation.RETIRED_DYNAMIC_FAR_FIELD)
                       .replace(b"    if game.get('performance', {}).get('spatial_moby_palette') and game['level'] != 9:\n",
                                presentation.RETIRED_DYNAMIC_FAR_VALIDATION + b"    if game.get('performance', {}).get('spatial_moby_palette') and game['level'] != 9:\n", 1)
                       .replace(b"        if 'disable_gizmos' in performance:\n",
                                presentation.RETIRED_DYNAMIC_FAR_ENV + b"        if 'disable_gizmos' in performance:\n", 1))
            client.write_bytes(retired)
            self.assertTrue(presentation.compatible_game_client(client, {'tie_cap_planets': True}))
            self.assertFalse(presentation.compatible_game_client(client, {'dense_dynamic_palette': True}))
            explicit = pre_auto.replace(presentation.DENSE_PALETTE_ENV, presentation.DENSE_PALETTE_EXPLICIT_ENV, 1)
            client.write_bytes(explicit)
            self.assertTrue(presentation.compatible_game_client(client, {'dense_dynamic_palette': True}))
            self.assertTrue(presentation.compatible_game_client(client, {}))
            self.assertFalse(presentation.compatible_game_client(client, {'dense_dynamic_palette': False}))
            self.assertFalse(presentation.compatible_game_client(client, {'dense_dynamic_palette_auto': True, 'tie_cap_planets': True}))
            client.write_bytes(old + b'\n# unrelated change\n')
            self.assertFalse(presentation.compatible_game_client(client, {}))

    def test_retired_dynamic_far_client_is_compatible_when_option_absent(self):
        # Exercise the exact source transformation without requiring a local artifact.
        current = (presentation.REPO / 'crates/rc-engine/handheld/client.py').read_bytes()
        old = (current.replace(presentation.RETIRED_DYNAMIC_FAR_BASE, presentation.RETIRED_DYNAMIC_FAR_FIELD)
               .replace(b"    if game.get('performance', {}).get('spatial_moby_palette') and game['level'] != 9:\n",
                        presentation.RETIRED_DYNAMIC_FAR_VALIDATION + b"    if game.get('performance', {}).get('spatial_moby_palette') and game['level'] != 9:\n", 1)
               .replace(b"        if 'disable_gizmos' in performance:\n",
                        presentation.RETIRED_DYNAMIC_FAR_ENV + b"        if 'disable_gizmos' in performance:\n", 1))
        with tempfile.TemporaryDirectory() as temp:
            client = Path(temp) / 'client.py'
            client.write_bytes(old)
            self.assertTrue(presentation.compatible_game_client(client, {'tie_cap_planets': True}))
            for value in (True, False):
                self.assertFalse(presentation.compatible_game_client(client, {'dynamic_far_ties': value}))
            client.write_bytes(old + b'\n# unrelated change\n')
            self.assertFalse(presentation.compatible_game_client(client, {}))

    def test_previous_spatial_palette_clients_require_equivalent_requests(self):
        current = (presentation.REPO / 'crates/rc-engine/handheld/client.py').read_bytes()
        explicit = current.replace(presentation.SPATIAL_PALETTE_ENV, presentation.SPATIAL_PALETTE_EXPLICIT_ENV, 1)
        older = (current.replace(presentation.SPATIAL_PALETTE_FIELD, presentation.SPATIAL_PALETTE_PREVIOUS_FIELD)
                 .replace(presentation.SPATIAL_PALETTE_VALIDATION, b'', 1)
                 .replace(presentation.SPATIAL_PALETTE_ENV, b'', 1))
        with tempfile.TemporaryDirectory() as temp:
            client = Path(temp) / 'client.py'
            client.write_bytes(explicit)
            self.assertTrue(presentation.compatible_game_client(client, {'spatial_moby_palette': True, 'tie_cap_planets': True}))
            self.assertTrue(presentation.compatible_game_client(client, {}))
            self.assertFalse(presentation.compatible_game_client(client, {'spatial_moby_palette': False, 'tie_cap_planets': True}))
            self.assertFalse(presentation.compatible_game_client(client, {'tie_cap_planets': True}))
            client.write_bytes(older)
            self.assertTrue(presentation.compatible_game_client(client, {}))
            self.assertFalse(presentation.compatible_game_client(client, {'spatial_moby_palette': True}))
            self.assertFalse(presentation.compatible_game_client(client, {'tie_cap_planets': True}))

    def test_previous_client_is_compatible_only_without_planet_policy(self):
        current = (presentation.REPO / 'crates/rc-engine/handheld/client.py').read_bytes()
        for part in (presentation.PLANET_POLICY_VALIDATOR, presentation.PLANET_POLICY_PERFORMANCE,
                     presentation.PLANET_POLICY_FIELD, presentation.PLANET_POLICY_ENV):
            self.assertEqual(current.count(part), 1)
        previous = (current.replace(presentation.PLANET_POLICY_VALIDATOR, b'', 1)
                    .replace(presentation.PLANET_POLICY_PERFORMANCE, b'', 1)
                    .replace(presentation.PLANET_POLICY_FIELD, presentation.PLANET_POLICY_PREVIOUS_FIELD, 1)
                    .replace(presentation.PLANET_POLICY_ENV, b'', 1))
        with tempfile.TemporaryDirectory() as temp:
            candidate = Path(temp) / 'client.py'
            candidate.write_bytes(previous)
            self.assertTrue(presentation.compatible_game_client(candidate, {}))
            self.assertTrue(presentation.compatible_game_client(candidate, {'tie_cap_planets': True}))
            self.assertFalse(presentation.compatible_game_client(candidate, {'planet_policy': presentation.PLANET_POLICY_DEFAULT}))
            candidate.write_bytes(previous + b'\n# unrelated change\n')
            self.assertFalse(presentation.compatible_game_client(candidate, {}))

    def test_restricted_terrain_u16_clients_require_option_disabled(self):
        current = (presentation.REPO / 'crates/rc-engine/handheld/client.py').read_bytes()
        anchor = presentation.PACKED_TFRAG_VALIDATION
        self.assertEqual(current.count(anchor), 1)
        validations = (presentation.TERRAIN_U16_WIDE_LEVEL_VALIDATION,
                       presentation.TERRAIN_U16_EXTENDED_LEVEL_VALIDATION,
                       presentation.TERRAIN_U16_LEVEL_VALIDATION)
        with tempfile.TemporaryDirectory() as temp:
            client = Path(temp) / 'client.py'
            for validation in validations:
                with self.subTest(validation=validation):
                    previous = current.replace(anchor, validation + anchor, 1)
                    client.write_bytes(previous)
                    self.assertTrue(presentation.compatible_game_client(client, {'terrain_lod1': True}))
                    self.assertTrue(presentation.compatible_game_client(client, {'terrain_u16': False}))
                    self.assertFalse(presentation.compatible_game_client(client, {'terrain_u16': True}))
                    client.write_bytes(previous + b'\n# unrelated change\n')
                    self.assertFalse(presentation.compatible_game_client(client, {}))
            client.write_bytes(current.replace(anchor, validations[0] + validations[1] + anchor, 1))
            self.assertFalse(presentation.compatible_game_client(client, {}))

    def test_restricted_prop_u16_clients_require_option_disabled(self):
        current = (presentation.REPO / 'crates/rc-engine/handheld/client.py').read_bytes()
        anchor = presentation.PACKED_TFRAG_VALIDATION
        self.assertEqual(current.count(anchor), 1)
        validations = (presentation.VELDIN_U16_VALIDATION, presentation.KERWAN_U16_VALIDATION,
                       presentation.GEMLIK_U16_VALIDATION, presentation.HOVEN_U16_VALIDATION,
                       presentation.POKITARU_U16_VALIDATION, presentation.PRIOR_U16_VALIDATION)
        with tempfile.TemporaryDirectory() as temp:
            client = Path(temp) / 'client.py'
            for validation in validations:
                with self.subTest(validation=validation):
                    previous = current.replace(anchor, validation + anchor, 1)
                    client.write_bytes(previous)
                    self.assertTrue(presentation.compatible_game_client(client, {}))
                    self.assertTrue(presentation.compatible_game_client(client, {'fixed_prop_u16_indices': False}))
                    self.assertFalse(presentation.compatible_game_client(client, {'fixed_prop_u16_indices': True}))
                    client.write_bytes(previous + b'\n# unrelated change\n')
                    self.assertFalse(presentation.compatible_game_client(client, {}))
            client.write_bytes(current.replace(anchor, validations[0] + validations[1] + anchor, 1))
            self.assertFalse(presentation.compatible_game_client(client, {}))

    def test_pre_terrain_u16_client_requires_field_absent(self):
        current = (presentation.REPO / 'crates/rc-engine/handheld/client.py').read_bytes()
        previous = (current.replace(presentation.TERRAIN_U16_FIELDS, presentation.TERRAIN_U16_PREVIOUS_FIELDS)
                    .replace(presentation.TERRAIN_U16_PERFORMANCE_VALIDATION, b'', 1)
                    .replace(presentation.TERRAIN_U16_ENV, b'', 1))
        with tempfile.TemporaryDirectory() as temp:
            client = Path(temp) / 'client.py'
            client.write_bytes(previous)
            self.assertTrue(presentation.compatible_game_client(client, {'terrain_lod1': True}))
            for value in (True, False):
                self.assertFalse(presentation.compatible_game_client(client, {'terrain_u16': value}))
            client.write_bytes(previous + b'\n# unrelated change\n')
            self.assertFalse(presentation.compatible_game_client(client, {}))

    def test_actor_u16_runtime_is_compatible_only_when_option_is_absent(self):
        current = (presentation.REPO / 'crates/rc-engine/handheld/client.py').read_bytes()
        validation_anchor = presentation.PACKED_TFRAG_VALIDATION
        env_anchor = b"        if performance.get('packed_tfrag') is True:\n"
        self.assertEqual(current.count(presentation.ACTOR_U16_BASE_FIELDS), 2)
        older = (current.replace(presentation.ACTOR_U16_BASE_FIELDS, presentation.ACTOR_U16_FIELD)
                 .replace(validation_anchor, presentation.ACTOR_U16_VALIDATION + validation_anchor, 1)
                 .replace(env_anchor, presentation.ACTOR_U16_ENV + env_anchor, 1))
        with tempfile.TemporaryDirectory() as temp:
            client = Path(temp) / 'client.py'
            client.write_bytes(older)
            self.assertTrue(presentation.compatible_game_client(client, {'prop_simplify': True}))
            for value in (True, False):
                self.assertFalse(presentation.compatible_game_client(client, {'actor_u16': value}))
            client.write_bytes(older + b'\n# unrelated change\n')
            self.assertFalse(presentation.compatible_game_client(client, {}))

    def test_diagnostics_delta_accepts_optional_simplifier_library(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidate, reference, run = root / 'candidate', root / 'reference', root / 'run'
            (candidate / 'runtime/compat').mkdir(parents=True)
            (candidate / 'licenses').mkdir()
            (reference / 'launch-runtime').mkdir(parents=True)
            run.mkdir()
            names = ['client.py', 'launch.py', 'squashfs.py']
            for name in names:
                (candidate / 'runtime' / name).write_text('pass\n')
            (candidate / presentation.PROP_SIMPLIFY_LIBRARY).write_bytes(b'library')
            (candidate / presentation.PROP_SIMPLIFY_LICENSE).write_bytes(
                (presentation.REPO / 'vendor/meshoptimizer/LICENSE.md').read_bytes())
            (candidate / 'build-info.json').write_text('{}')
            (reference / 'launch-runtime' / 'build-info.json').write_text('{}')
            old_files = {'runtime/' + name: {} for name in names}
            new_files = {**old_files, presentation.PROP_SIMPLIFY_LIBRARY: {}, presentation.PROP_SIMPLIFY_LICENSE: {}}
            old = {'files': old_files, 'capabilities': []}
            new = {'files': new_files, 'capabilities': [presentation.PERFORMANCE_DIAGNOSTICS_CAPABILITY,
                   presentation.REUSE_RELEASE_PROVENANCE_CAPABILITY, presentation.PGO_TRAINING_CAPABILITY,
                   presentation.PROP_SIMPLIFY_CAPABILITY]}
            with patch.object(presentation, 'validate', side_effect=[(candidate, new), (reference / 'launch-runtime', old)]), \
                    patch.object(presentation, 'sha256', return_value='a' * 64):
                self.assertEqual(presentation.verify_client_diagnostics_delta(run, {}, candidate, reference), [])

    def test_reviewed_previous_client_only_accepts_equivalent_requests(self):
        current = (presentation.REPO / 'crates/rc-engine/handheld/client.py').read_bytes()
        branch = presentation.GRID_PRESET_OFF_BRANCH
        self.assertEqual(current.count(branch), 1)
        with tempfile.TemporaryDirectory() as temp:
            client = Path(temp) / 'client.py'
            client.write_bytes(current.replace(branch, b'', 1))
            self.assertFalse(presentation.compatible_game_client(client))
            for performance in ({}, {'tie_cap_planets': True},
                                {'tie_cap_planets': False, 'grid_height_uniform': False},
                                {'tie_cap_planets': True, 'grid_height_uniform': True}):
                self.assertTrue(presentation.compatible_game_client(client, performance))
            self.assertFalse(presentation.compatible_game_client(client,
                {'tie_cap_planets': True, 'grid_height_uniform': False}))
            prior = current.replace(branch, b'', 1).replace(presentation.WORLD_INDEX_PRESET_OFF_BRANCH, b'', 1)
            client.write_bytes(prior)
            self.assertTrue(presentation.compatible_game_client(client, {'tie_cap_planets': True}))
            self.assertFalse(presentation.compatible_game_client(client,
                {'tie_cap_planets': True, 'grid_height_uniform': False}))
            self.assertFalse(presentation.compatible_game_client(client,
                {'tie_cap_planets': True, 'world_index_relevant_keys': False}))
            prior = current.replace(presentation.FIXED_PROP_U16_PRESET_OFF_BRANCH, b'', 1)
            client.write_bytes(prior)
            self.assertTrue(presentation.compatible_game_client(client, {'tie_cap_planets': True}))
            self.assertFalse(presentation.compatible_game_client(client,
                {'tie_cap_planets': True, 'fixed_prop_u16_indices': False}))
            prior = current.replace(presentation.TERRAIN_PRESET_OFF_BRANCH, b'', 1)
            client.write_bytes(prior)
            self.assertTrue(presentation.compatible_game_client(client, {'tie_cap_planets': True}))
            self.assertFalse(presentation.compatible_game_client(client,
                {'tie_cap_planets': True, 'terrain_lod1': False}))
            prior = current.replace(presentation.FRESH_INDEX_PRESET_OFF_BRANCH, b'', 1)
            client.write_bytes(prior)
            self.assertTrue(presentation.compatible_game_client(client, {'tie_cap_planets': True}))
            self.assertFalse(presentation.compatible_game_client(client,
                {'tie_cap_planets': True, 'fresh_world_indices': False}))
            client.write_bytes(current.replace(branch, b'', 1) + b'\n# unrelated change\n')
            self.assertFalse(presentation.compatible_game_client(client, {}))
            client.write_bytes(current)
            self.assertTrue(presentation.compatible_game_client(client,
                {'tie_cap_planets': True, 'grid_height_uniform': False}))

    def test_previous_client_requires_simplifier_to_be_disabled(self):
        current = (presentation.REPO / 'crates/rc-engine/handheld/client.py').read_bytes()
        pre_nebula = current.replace(presentation.NEBULA_SIMPLIFIER_VALIDATION, presentation.GASPAR_SIMPLIFIER_VALIDATION, 1)
        previous = pre_nebula.replace(presentation.GASPAR_SIMPLIFIER_VALIDATION, presentation.PRIOR_SIMPLIFIER_VALIDATION, 1)
        with tempfile.TemporaryDirectory() as temp:
            client = Path(temp) / 'client.py'
            client.write_bytes(pre_nebula)
            self.assertTrue(presentation.compatible_game_client(client, {'prop_simplify': True}, level=15))
            self.assertFalse(presentation.compatible_game_client(client, {'prop_simplify': True}, level=6))
            client.write_bytes(previous)
            self.assertTrue(presentation.compatible_game_client(client, {}))
            self.assertFalse(presentation.compatible_game_client(client, {'prop_simplify': True}))
            client.write_bytes(previous + b'\n# unrelated change\n')
            self.assertFalse(presentation.compatible_game_client(client, {}))

    def test_previous_client_requires_packed_terrain_field_to_be_absent(self):
        current = (presentation.REPO / 'crates/rc-engine/handheld/client.py').read_bytes()
        previous = (current.replace(presentation.PACKED_TFRAG_FIELD, presentation.PACKED_TFRAG_PREVIOUS_FIELDS)
                    .replace(presentation.PACKED_TFRAG_VALIDATION, b'', 1)
                    .replace(presentation.PACKED_TFRAG_ENV, b'', 1))
        with tempfile.TemporaryDirectory() as temp:
            client = Path(temp) / 'client.py'
            client.write_bytes(previous)
            self.assertTrue(presentation.compatible_game_client(client, {'fresh_world_indices': True}))
            for value in (True, False):
                self.assertFalse(presentation.compatible_game_client(client, {'packed_tfrag': value}))
            client.write_bytes(previous + b'\n# unrelated change\n')
            self.assertFalse(presentation.compatible_game_client(client, {}))

    def test_previous_client_requires_shared_slab_field_to_be_absent(self):
        current = (presentation.REPO / 'crates/rc-engine/handheld/client.py').read_bytes()
        previous = (current.replace(presentation.SHARED_SLAB_FIELD, presentation.SHARED_SLAB_PREVIOUS_FIELDS)
                    .replace(presentation.SHARED_SLAB_VALIDATION, b'', 1)
                    .replace(presentation.SHARED_SLAB_ENV, b'', 1))
        with tempfile.TemporaryDirectory() as temp:
            client = Path(temp) / 'client.py'
            client.write_bytes(previous)
            self.assertTrue(presentation.compatible_game_client(client, {'fresh_world_indices': True}))
            for value in (True, False):
                self.assertFalse(presentation.compatible_game_client(client, {'mesh_slab_shared': value}))
            client.write_bytes(previous + b'\n# unrelated change\n')
            self.assertFalse(presentation.compatible_game_client(client, {}))

    def test_previous_client_requires_split_groups_field_to_be_absent(self):
        current = (presentation.REPO / 'crates/rc-engine/handheld/client.py').read_bytes()
        self.assertEqual(current.count(presentation.SPLIT_GROUPS_FIELD), 2)
        self.assertEqual(current.count(presentation.SPLIT_GROUPS_VALIDATION), 1)
        self.assertEqual(current.count(presentation.SPLIT_GROUPS_ENV), 1)
        previous = (current.replace(presentation.SPLIT_GROUPS_FIELD, presentation.SPLIT_GROUPS_PREVIOUS_FIELDS)
                    .replace(presentation.SPLIT_GROUPS_VALIDATION, b'', 1)
                    .replace(presentation.SPLIT_GROUPS_ENV, b'', 1))
        with tempfile.TemporaryDirectory() as temp:
            client = Path(temp) / 'client.py'
            client.write_bytes(previous)
            self.assertTrue(presentation.compatible_game_client(client, {}))
            self.assertTrue(presentation.compatible_game_client(client, {'prop_simplify': True}))
            for value in (True, False):
                self.assertFalse(presentation.compatible_game_client(client,
                    {'prop_simplify': True, 'prop_simplify_split_groups': value}))
            client.write_bytes(previous + b'\n# unrelated change\n')
            self.assertFalse(presentation.compatible_game_client(client, {}))

    def test_reviewed_predecessor_passes_both_delta_checks_only_for_equivalent_request(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            candidate, reference = root / 'candidate', root / 'reference'
            (candidate / 'runtime').mkdir(parents=True)
            (reference / 'launch-runtime').mkdir(parents=True)
            names = ['client.py', 'launch.py', 'squashfs.py']
            for name in names:
                source = (presentation.REPO / 'crates/rc-engine/handheld' / name).read_bytes()
                if name == 'client.py':
                    source = source.replace(presentation.GRID_PRESET_OFF_BRANCH, b'', 1)
                    source = source.replace(presentation.WORLD_INDEX_PRESET_OFF_BRANCH, b'', 1)
                (candidate / 'runtime' / name).write_bytes(source)
            (candidate / 'build-info.json').write_text('{}')
            (reference / 'launch-runtime' / 'build-info.json').write_text('{}')
            files = {'runtime/' + name: {} for name in names}
            old = {'files': files, 'capabilities': []}
            new = {'files': files, 'capabilities': [presentation.PERFORMANCE_DIAGNOSTICS_CAPABILITY,
                   presentation.REUSE_RELEASE_PROVENANCE_CAPABILITY, presentation.PGO_TRAINING_CAPABILITY]}
            for label, performance, expect_error in [
                ('numeric', {'tie_cap_120': True}, False),
                ('incompatible', {'tie_cap_planets': True, 'grid_height_uniform': False}, True),
                ('cache-off', {'tie_cap_planets': True, 'world_index_relevant_keys': False}, True),
            ]:
                run = root / label
                run.mkdir()
                with patch.object(presentation, 'validate', side_effect=[(candidate, new), (reference / 'launch-runtime', old)]):
                    errors = presentation.verify_client_diagnostics_delta(run, {}, candidate, reference, performance=performance)
                self.assertEqual(bool(errors), expect_error)

    def test_diagnostics_delta_supports_runtimes_with_and_without_compressed_game(self):
        for compressed in (False, True):
            with tempfile.TemporaryDirectory() as temp, self.subTest(compressed=compressed):
                root = Path(temp)
                candidate, reference, run = root / 'candidate', root / 'reference', root / 'run'
                (candidate / 'runtime').mkdir(parents=True)
                (reference / 'launch-runtime').mkdir(parents=True)
                run.mkdir()
                names = ['client.py', 'launch.py', 'squashfs.py']
                if compressed:
                    names.append('game_image.py')
                for name in names:
                    (candidate / 'runtime' / name).write_text('pass\n')
                (candidate / 'build-info.json').write_text('{}')
                (reference / 'launch-runtime' / 'build-info.json').write_text('{}')
                old_files = {'runtime/' + name: {} for name in names if name != 'game_image.py'}
                new_files = {'runtime/' + name: {} for name in names}
                caps = [presentation.PERFORMANCE_DIAGNOSTICS_CAPABILITY,
                        presentation.REUSE_RELEASE_PROVENANCE_CAPABILITY, presentation.PGO_TRAINING_CAPABILITY]
                if compressed:
                    caps.append(presentation.COMPRESSED_GAME_CAPABILITY)
                old = {'files': old_files, 'capabilities': []}
                new = {'files': new_files, 'capabilities': caps}
                with patch.object(presentation, 'validate', side_effect=[(candidate, new), (reference / 'launch-runtime', old)]), \
                        patch.object(presentation, 'sha256', return_value='a' * 64):
                    self.assertEqual(presentation.verify_client_diagnostics_delta(run, {}, candidate, reference), [])


class ControllerInputs(unittest.TestCase):
    def test_fixed_tie_diagnostic_never_mounts_without_owned_scope(self):
        self.assertIsNone(launch.mount_fixed_tie_diagnostic({'game': None}, '/unused', {}))
        request = {'game': {'performance': {'suppress_tie_raster': True}}, 'executable': '/foreign/rerac.aarch64'}
        with patch.object(launch.namespaces, 'require_worker', side_effect=RuntimeError('foreign scope')), \
                patch.object(launch.namespaces, 'Linux') as linux, self.assertRaises(RuntimeError):
            launch.mount_fixed_tie_diagnostic(request, '/unused', {})
        linux.assert_not_called()
        with patch.object(launch.namespaces, 'require_worker'), self.assertRaises(ValueError):
            launch.mount_fixed_tie_diagnostic(request, '/unused', {})

    def test_fixed_tie_diagnostic_uses_private_copy_and_preserves_release(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'ipc').mkdir()
            shader = root / 'release/assets/shaders/tie.wgsl'
            shader.parent.mkdir(parents=True)
            original = (presentation.REPO / 'crates/rc-engine/assets/shaders/tie.wgsl').read_bytes()
            shader.write_bytes(original)
            request = {'game': {'performance': {'suppress_tie_raster': True}},
                       'executable': str(root / 'release/rerac.aarch64')}
            flags = type('Flags', (), {'f_flag': launch.os.ST_RDONLY})()
            with patch.object(launch.namespaces, 'require_worker'), patch.object(launch.re, 'fullmatch', return_value=True), \
                    patch.object(launch.os, 'statvfs', return_value=flags), patch.object(launch.namespaces, 'Linux') as linux:
                receipt = launch.mount_fixed_tie_diagnostic(request, root, {})
            staged = root / 'ipc/fixed-tie-diagnostic.wgsl'
            self.assertEqual(shader.read_bytes(), original)
            self.assertEqual(staged.read_bytes(), launch.client.suppress_fixed_tie_raster(original))
            self.assertEqual(receipt['original_sha256'], hashlib.sha256(original).hexdigest())
            self.assertEqual(receipt['override_sha256'], hashlib.sha256(staged.read_bytes()).hexdigest())
            self.assertEqual(receipt['storage'], 'private-ipc-tmpfs')
            self.assertEqual(linux.return_value.mount.call_count, 2)

    def test_pgo_training_requires_typed_request_and_its_owned_directory(self):
        performance = {'seconds': 10, 'height': 192, 'aa': 'off', 'shadows': False, 'threads': 1, 'pgo_training': True}
        self.assertEqual(launch.client.validate_performance(performance), performance)
        with self.assertRaises(ValueError):
            launch.client.validate_performance({**performance, 'pgo_training': 'yes'})
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            request = self.request(root)
            request['pgo_directory'] = '/run/unrelated'
            with self.assertRaises(ValueError):
                launch.validate(request)
            request.update(game={'performance': {'pgo_training': True}}, graphics=True,
                           shell='desktop', memory_limit_bytes=600 * 1024**2,
                           egl=request['module'], sdl=request['module'])
            with patch.object(launch.client, 'validate_game'), patch.object(launch.client, 'validate_performance', return_value={'seconds': 10}), self.assertRaises(ValueError):
                launch.validate(request)

    def test_recorded_game_inputs_reuse_digests_without_reading_large_files(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            request = self.request(root)
            request.update(game={}, graphics=True, shell='desktop', memory_limit_bytes=600 * 1024**2,
                           egl=request['module'], sdl=request['module'], reuse_recorded_inputs=True)
            original = launch.digest
            seen = []
            def small_digest(path):
                seen.append(path.name)
                if path.name in ('image', 'executable'):
                    self.fail('Reused large input was hashed')
                return original(path)
            with patch.object(launch.client, 'validate_game'), patch.object(launch, 'digest', side_effect=small_digest):
                self.assertEqual(launch.validate(request), root)
            self.assertEqual(seen, ['seatd', 'module'])
            request['image_sha256'] = ''
            with patch.object(launch.client, 'validate_game'), self.assertRaises(ValueError):
                launch.validate(request)
            request['game'] = None
            with self.assertRaises(ValueError):
                launch.validate(request)

    def test_only_known_performance_deadline_bookkeeping_can_be_revalidated(self):
        verdict={'passed':False,'errors':['Actual bounded game-startup request was not exercised','mount-net: Actual bounded game-startup request was not exercised']}
        caps=[presentation.PERFORMANCE_CAPABILITY]
        self.assertTrue(presentation.completed_reference(verdict,caps,[]))
        self.assertFalse(presentation.completed_reference(verdict,[],[]))
        self.assertFalse(presentation.completed_reference(verdict,caps,['actual client failed']))
        self.assertFalse(presentation.completed_reference({'passed':False,'errors':[]},caps,[]))
        self.assertFalse(presentation.completed_reference({**verdict,'errors':verdict['errors']+['guest failed']},caps,[]))

    def test_extended_deadline_is_limited_to_a_typed_memory_bounded_game(self):
        for game, deadline, accepted in [(None, 120, True), (None, 121, False), ({}, 300, True), ({}, 301, False)]:
            with tempfile.TemporaryDirectory() as temp, self.subTest(game=game, deadline=deadline):
                root = Path(temp)
                request = self.request(root)
                request['deadline'] = deadline
                if game is not None:
                    request.update(game=game, graphics=True, shell='desktop', memory_limit_bytes=600 * 1024**2, egl=request['module'], sdl=request['module'])
                # Dataset/path validation has separate negative and real ARM
                # coverage; isolate the new deadline boundary here.
                with patch.object(launch.client, 'validate_game', return_value=root):
                    if accepted:
                        self.assertEqual(launch.validate(request), root)
                    else:
                        with self.assertRaises(ValueError):launch.validate(request)

    def request(self, root):
        for name in ['runtime', 'tmp/.X11-unix', 'ipc']:
            (root / name).mkdir(parents=True)
        request = {'schema': 1, 'kind': launch.KIND, 'root': str(root), 'graphics': False, 'arguments': [], 'allowed_frontends': ['muxplore'], 'deadline': 30}
        for name in ['image', 'executable', 'seatd', 'module']:
            path = root / name
            path.write_bytes(b'synthetic ' + name.encode())
            path.chmod(0o755)
            request[name] = str(path)
            request[name + '_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
        return request

    def test_bad_paths_bytes_and_unbounded_controls_fail_before_leases(self):
        for mode in ['hash', 'executable-link', 'directory-link', 'occupied-ipc', 'deadline', 'arguments', 'frontend', 'not-executable', 'graphics-type', 'shell', 'namespace', 'memory-limit']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                root = Path(temp)
                request = self.request(root)
                self.assertEqual(launch.validate(request), root)
                if mode == 'hash':
                    request['image_sha256'] = '0' * 64
                elif mode == 'executable-link':
                    path = Path(request['executable'])
                    path.rename(root / 'actual-executable')
                    path.symlink_to(root / 'actual-executable')
                elif mode == 'directory-link':
                    (root / 'ipc').rmdir()
                    (root / 'ipc').symlink_to(root / 'runtime')
                elif mode == 'occupied-ipc':
                    (root / 'ipc/unrelated').write_bytes(b'preserve')
                elif mode == 'deadline':
                    request['deadline'] = 9999
                elif mode == 'arguments':
                    request['arguments'] = ['bad\0argument']
                elif mode == 'frontend':
                    request['allowed_frontends'] = []
                elif mode == 'graphics-type':
                    request['graphics'] = 1
                elif mode == 'shell':
                    request['shell'] = '../foreign-shell'
                elif mode == 'namespace':
                    request['namespace_mode'] = 'shared-host'
                elif mode == 'memory-limit':
                    request['memory_limit_bytes'] = 900 * 1024**2
                else:
                    Path(request['executable']).chmod(0o644)
                with patch.object(launch.squashfs, 'LoopLease') as loop, patch.object(launch.foreground, 'ForegroundLease') as foreground, self.assertRaises(ValueError):
                    launch.supervise(request, root / 'request.json')
                loop.assert_not_called()
                foreground.assert_not_called()

    def test_pid1_cannot_be_the_outer_controller(self):
        with patch.object(launch.os, 'getpid', return_value=1), patch.object(launch, 'validate') as validate, self.assertRaises(RuntimeError):
            launch.supervise({}, Path('/unused'))
        validate.assert_not_called()

    def test_requested_memory_cannot_be_omitted_or_smuggled_into_worker(self):
        for request, descriptor in [({'root': '/owned', 'memory_limit_bytes': 32 * 1024**2}, None), ({'root': '/owned'}, 1234)]:
            with patch.object(launch.namespaces, 'run') as entry, self.assertRaises(ValueError):
                launch.worker(request, '/dev/loop-owned', descriptor)
            entry.assert_not_called()


class ControllerEvidence(unittest.TestCase):
    def test_compressed_game_requires_its_own_completed_loop_cleanup(self):
        request = {'game_image': '/mnt/sdcard/rerac/lab/releases/sha256-abc/game.squashfs',
                   'game_image_sha256': 'a' * 64}
        controller = {'game_image_clean': True}
        image = {'passed': True, 'error': None,
                 'lease': {'image': request['game_image'], 'sha256': 'a' * 64,
                           'device_id': 7, 'inode': 9, 'flags': 5},
                 'loop_cleanup': {'released': True, 'owned_when_closing': True, 'error': None,
                                  'owned_image_device': 7, 'owned_image_inode': 9, 'observed_flags': 5}}
        self.assertEqual(presentation.check_compressed_game_evidence(request, controller, image), [])
        self.assertTrue(presentation.check_compressed_game_evidence(request, {}, image))
        self.assertTrue(presentation.check_compressed_game_evidence(request, controller, {}))
        image['loop_cleanup']['owned_image_inode'] = 10
        self.assertTrue(presentation.check_compressed_game_evidence(request, controller, image))

    def test_game_capability_cannot_pass_without_real_game_data_cases(self):
        self.assertTrue(presentation.check_controller_report(self.valid(), require_game=True))

    def test_memory_capability_requires_actual_receipts_in_every_case(self):
        report = self.valid()
        self.assertTrue(presentation.check_controller_report(report, require_memory=True))
        self.assertEqual(presentation.check_controller_report(report), [])

    def test_old_surface_cannot_reach_transport_with_cleanup_runtime(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            surface = {'capabilities': ['x11-selection-v1']}
            runtime = {'capabilities': [presentation.X11_CAPABILITY, presentation.SURFACE_CAPABILITY, presentation.CLEANUP_CAPABILITY]}
            with patch('build.validate_candidate', return_value=surface), patch.object(presentation, 'validate', return_value=(root / 'runtime', runtime)), patch.object(presentation, 'run_logged') as transport:
                errors = presentation.device_window(root / 'run', {}, root / 'surface', root / 'runtime', lambda *args: [], probe_kind='surface')
            self.assertEqual(errors, ['Cleanup runtime requires a rebuilt surface probe with the global EGL loader; no device writes attempted'])
            transport.assert_not_called()

    def test_partition_scan_flag_preserves_readonly_autoclear_requirements(self):
        for flags in [5, 13]:
            self.assertTrue(presentation.readonly_loop_flags(flags))
        for flags in [None, True, 0, 1, 4, 8, 9, 12, 21, -1]:
            with self.subTest(flags=flags):
                self.assertFalse(presentation.readonly_loop_flags(flags))

    def valid(self):
        original = {path: b'muxplore'.hex() for path in ['/run/muos/system/foreground_process', '/opt/muos/config/system/foreground_process']}
        cases = []
        for mode, code in [('protocol', 0), ('loader', 0), ('status7', 7), ('exec-error', 1), ('kill', -9), ('deadline', 124)]:
            controller = {'passed': mode in ['protocol', 'loader'], 'exit_code': code, 'forced': False, 'runtime_clean': True, 'application_exit_code': {'protocol': 0, 'loader': 0, 'status7': 7, 'exec-error': None, 'deadline': -15}.get(mode), 'error': 'expected failure' if mode in ['exec-error', 'deadline'] else None, 'timed_out': mode == 'deadline'}
            cases.append({'mode': mode, 'passed': True, 'exit_code': code, 'before': original, 'after': original, 'controller': None if mode == 'kill' else controller, 'reaped': {'123': 0}, 'loop': {'released': True, 'error': None, 'owned_when_closing': True, 'observed_flags': 5}, 'foreground': {'registered': True, 'helper_exit_code': 0, 'cleanup_complete': True, 'error': None, 'states': [{'path': path, 'action': 'restored'} for path in original]}})
        repeats = [dict(copy.deepcopy(cases[-1]), directory='deadline-repeat-' + str(index)) for index in [1, 2]]
        return {'passed': True, 'errors': [], 'cases': cases, 'deadline_repeats': repeats}

    def test_incomplete_coverage_wrong_status_and_missing_cleanup_cannot_pass(self):
        self.assertEqual(presentation.check_controller_report(self.valid()), [])
        for mode in ['missing', 'duplicate', 'status', 'foreground', 'loop', 'orphan', 'false-success', 'timeout', 'app-status', 'runtime-clean', 'repeat-omitted', 'repeat-forced']:
            report = copy.deepcopy(self.valid())
            cases = {row['mode']: row for row in report['cases']}
            if mode == 'missing':
                report = {}
            elif mode == 'duplicate':
                report['cases'][-1] = copy.deepcopy(report['cases'][0])
            elif mode == 'status':
                cases['status7']['exit_code'] = 0
            elif mode == 'foreground':
                cases['protocol']['foreground']['states'][0]['action'] = 'preserved-foreign-value'
            elif mode == 'loop':
                cases['loader']['loop']['released'] = False
            elif mode == 'orphan':
                cases['kill']['reaped'] = {}
            elif mode == 'false-success':
                cases['exec-error']['controller']['passed'] = True
            elif mode == 'timeout':
                cases['deadline']['controller']['timed_out'] = False
            elif mode == 'app-status':
                cases['status7']['controller']['application_exit_code'] = 0
            elif mode == 'repeat-omitted':
                report['deadline_repeats'].pop()
            elif mode == 'repeat-forced':
                report['deadline_repeats'][0]['controller']['forced'] = True
            else:
                cases['protocol']['controller']['runtime_clean'] = False
            with self.subTest(mode=mode):
                self.assertTrue(presentation.check_controller_report(report))

    def test_new_runtime_must_prove_both_shell_modes_without_invalidating_old_evidence(self):
        report = self.valid()
        self.assertTrue(presentation.check_controller_report(report, require_surface=True))
        for row in [*report['cases'], *report['deadline_repeats']]:
            row['shell'] = 'desktop' if row['mode'] == 'protocol' else 'kiosk'
        self.assertEqual(presentation.check_controller_report(report, require_surface=True), [])
        report['cases'][0]['shell'] = 'kiosk'
        self.assertTrue(presentation.check_controller_report(report, require_surface=True))

    def test_mount_network_capability_requires_both_complete_lifecycle_routes(self):
        report = self.valid()
        report['mount_net'] = copy.deepcopy(report)
        before = {name: name + ':[1]' for name in ['mnt', 'net', 'pid', 'ipc']}
        for group, mode in [(report, 'pid'), (report['mount_net'], 'mount-net')]:
            for row in [*group['cases'], *group['deadline_repeats']]:
                changed = ['mnt', 'net', 'pid', 'ipc'] if mode == 'pid' else ['mnt', 'net']
                row['namespace'] = {'mode': mode, 'pid': 1 if mode == 'pid' else 20, 'guardian_pid': 19, 'subreaper': mode == 'mount-net', 'before': before, 'after': {name: name + (':[2]' if name in changed else ':[1]') for name in before}}
                row['shell'] = 'desktop' if row['mode'] == 'protocol' else 'kiosk'
                if mode == 'mount-net' and 'directory' in row:
                    row['directory'] = 'mount-net-' + row['directory']
        self.assertEqual(presentation.check_controller_report(report, require_surface=True, require_mount_net=True), [])
        for change in ['missing-route', 'missing-case', 'not-subreaper', 'wrong-namespace', 'leaked-loop', 'no-orphan-reaping']:
            bad = copy.deepcopy(report)
            alternate = bad['mount_net']
            if change == 'missing-route':
                del bad['mount_net']
            elif change == 'missing-case':
                alternate['cases'].pop()
            elif change == 'not-subreaper':
                alternate['cases'][0]['namespace']['subreaper'] = False
            elif change == 'wrong-namespace':
                alternate['cases'][0]['namespace']['after']['mnt'] = before['mnt']
            elif change == 'leaked-loop':
                alternate['cases'][0]['loop']['released'] = False
            else:
                next(row for row in alternate['cases'] if row['mode'] == 'kill')['reaped'] = {}
            with self.subTest(change=change):
                self.assertTrue(presentation.check_controller_report(bad, require_surface=True, require_mount_net=True))
