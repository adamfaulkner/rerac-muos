"""Freeze shared runtime helpers; device graphics probes are separate gates."""

import json
import base64
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import time

from common import ANDROMEDA_PORT_CAPABILITY, REPO, sha256, write_json, run_logged
from build import freeze_source, validate_candidate, PLANET_POLICY_CAPABILITY
from cpu import validate_lab
from elf import audit
from runner import a53_command, target_environment
import seatd
from device_run import stop_group
from bridge import audit_logs
from namespaces import valid_scope


KIND = 'handheld-bridge-runtime-candidate'
PLANET_POLICY_DEFAULT = {'schema': 1, 'lod1': 392188, 'terrain_u16': 392188, 'prop_u16': 392164}
PLANET_POLICY_VALIDATOR = (
    b"def validate_planet_policy(policy):\n"
    b"    if (not isinstance(policy, dict) or set(policy) != {'schema', 'lod1', 'terrain_u16', 'prop_u16'}\n"
    b"            or type(policy['schema']) is not int or policy['schema'] != 1\n"
    b"            or any(type(policy[name]) is not int or not 0 <= policy[name] <= 0x7ffff\n"
    b"                   for name in ('lod1', 'terrain_u16', 'prop_u16'))\n"
    b"            or policy['terrain_u16'] & ~policy['lod1']):\n"
    b"        raise ValueError('Invalid versioned planet performance policy')\n"
    b"    return dict(policy)\n\n\n"
)
PLANET_POLICY_PERFORMANCE = (
    b"    if isinstance(value, dict) and 'planet_policy' in value:\n"
    b"        validate_planet_policy(value['planet_policy'])\n"
    b"        if value.get('tie_cap_planets') is not True:\n"
    b"            raise ValueError('Planet policy requires the planet performance preset')\n"
)
PLANET_POLICY_FIELD = b"'tie_cap_planets', 'planet_policy', 'kalebo_selective_prop_cap'"
PLANET_POLICY_PREVIOUS_FIELD = b"'tie_cap_planets', 'kalebo_selective_prop_cap'"
PLANET_POLICY_ENV = (
    b"            if 'planet_policy' in performance:\n"
    b"                policy = performance['planet_policy']\n"
    b"                env['RC_PLANET_PERFORMANCE_POLICY'] = f\"1:{policy['lod1']}:{policy['terrain_u16']}:{policy['prop_u16']}\"\n"
)
DENSE_PALETTE_VARIABLE_AUTO_FIELD = b"'audio_async_profile', 'dense_dynamic_palette', 'dense_dynamic_palette_auto', 'dense_dynamic_palette_variable', 'dense_dynamic_palette_variable_auto', 'extract_profile'"
DENSE_PALETTE_VARIABLE_AUTO_VALIDATION = (
    b"            or (value.get('dense_dynamic_palette_variable_auto') and\n"
    b"                (value.get('tie_cap_planets') is not True or 'dense_dynamic_palette_variable' in value\n"
    b"                 or value.get('dense_dynamic_palette') is False))\n"
)
DENSE_PALETTE_VARIABLE_FIELD = b"'audio_async_profile', 'dense_dynamic_palette', 'dense_dynamic_palette_auto', 'dense_dynamic_palette_variable', 'extract_profile'"
DENSE_PALETTE_VARIABLE_VALIDATION = b"            or (value.get('dense_dynamic_palette_variable') and value.get('dense_dynamic_palette') is not True)\n"
DENSE_PALETTE_VARIABLE_ENV = (
    b"        if 'dense_dynamic_palette_variable' in performance:\n"
    b"            env['RC_DENSE_DYNAMIC_VARIABLE_SCREEN'] = '1' if performance['dense_dynamic_palette_variable'] else '0'\n"
)
DENSE_PALETTE_VARIABLE_EXPLICIT_ENV = (
    b"        if performance.get('dense_dynamic_palette_variable') is True:\n"
    b"            env['RC_DENSE_DYNAMIC_VARIABLE_SCREEN'] = '1'\n"
)
DENSE_PALETTE_AUTO_FIELD = b"'audio_async_profile', 'dense_dynamic_palette', 'dense_dynamic_palette_auto', 'extract_profile'"
DENSE_PALETTE_FIELD = b"'audio_async_profile', 'dense_dynamic_palette', 'extract_profile'"
DENSE_PALETTE_PREVIOUS_FIELD = b"'audio_async_profile', 'extract_profile'"
DENSE_PALETTE_AUTO_VALIDATION = (
    b"            or (value.get('dense_dynamic_palette_auto') and\n"
    b"                (value.get('tie_cap_planets') is not True or 'dense_dynamic_palette' in value))\n"
)
DENSE_PALETTE_ENV = (
    b"        if 'dense_dynamic_palette' in performance:\n"
    b"            env['RC_DENSE_DYNAMIC_PALETTE_SCREEN'] = '1' if performance['dense_dynamic_palette'] else '0'\n"
)
DENSE_PALETTE_EXPLICIT_ENV = (
    b"        if performance.get('dense_dynamic_palette') is True:\n"
    b"            env['RC_DENSE_DYNAMIC_PALETTE_SCREEN'] = '1'\n"
)
SPATIAL_PALETTE_FIELD = b"'fast_effects', 'spatial_moby_palette', 'disable_gizmos'"
SPATIAL_PALETTE_PREVIOUS_FIELD = b"'fast_effects', 'disable_gizmos'"
SPATIAL_PALETTE_VALIDATION = (
    b"    if game.get('performance', {}).get('spatial_moby_palette') and game['level'] != 9:\n"
    b"        raise ValueError('Spatial placed-moby palette screen is limited to Gaspar')\n"
)
SPATIAL_PALETTE_ENV = (
    b"        if 'spatial_moby_palette' in performance:\n"
    b"            env['RC_SPATIAL_MOBY_PALETTE'] = '1' if performance['spatial_moby_palette'] else '0'\n"
    b"        elif performance.get('tie_cap_planets') is True:\n"
    b"            # The game applies this only on Gaspar, including after a level\n"
    b"            # transition from a different starting planet.\n"
    b"            env['RC_SPATIAL_MOBY_PALETTE'] = '1'\n"
)
SPATIAL_PALETTE_EXPLICIT_ENV = (
    b"        if performance.get('spatial_moby_palette') is True:\n"
    b"            env['RC_SPATIAL_MOBY_PALETTE'] = '1'\n"
)


def validate_planet_policy(policy):
    if (not isinstance(policy, dict) or set(policy) != {'schema', 'lod1', 'terrain_u16', 'prop_u16'}
            or type(policy['schema']) is not int or policy['schema'] != 1
            or any(type(policy[name]) is not int or not 0 <= policy[name] <= 0x7ffff
                   for name in ('lod1', 'terrain_u16', 'prop_u16'))
            or policy['terrain_u16'] & ~policy['lod1']):
        raise ValueError('Invalid versioned planet performance policy')
    return dict(policy)


BASE_SOURCES = ['namespaces.py', 'weston.py', 'squashfs.py', 'foreground.py', 'client.py', 'launch.py']
SOURCES = [*BASE_SOURCES, 'memory.py', 'game_image.py', 'framebuffer.py']
X11_CAPABILITY = 'x11-client-environment-v1'
SURFACE_CAPABILITY = 'managed-surface-v1'
MOUNT_NET_CAPABILITY = 'mount-net-lifecycle-v1'
CLEANUP_CAPABILITY = 'crusty-native-cleanup-v1'
FB_PACING_CAPABILITY = 'native-window-pacing-v1'
MEMORY_CAPABILITY = 'owned-memory-limit-v1'
GAME_CAPABILITY = 'readonly-game-capture-v1'
GAME_STARTUP_CAPABILITY = 'bounded-game-startup-300s-v1'
CONTROLS_CAPABILITY = 'muos-gilrs-mapping-v1'
AUDIO_ROUTE_CAPABILITY = 'muos-pipewire-route-v1'
THREAD_BINDING_CAPABILITY = 'native-sdl-thread-binding-v1'
PERFORMANCE_CAPABILITY = 'normal-clock-performance-v1'
PERFORMANCE_DIAGNOSTICS_CAPABILITY = 'normal-clock-diagnostics-v1'
REUSE_RELEASE_PROVENANCE_CAPABILITY = 'recorded-release-reuse-v1'
PGO_TRAINING_CAPABILITY = 'tmpfs-pgo-training-v1'
COMPRESSED_GAME_CAPABILITY = 'compressed-game-image-v1'
FIXED_TIE_DIAGNOSTIC_CAPABILITY = 'private-fixed-tie-diagnostic-v1'
FIXED_TIE_VERTEX_DIAGNOSTIC_CAPABILITY = 'private-fixed-tie-vertex-diagnostic-v1'
FIXED_TIE_FOG_DIAGNOSTIC_CAPABILITY = 'private-fixed-tie-fog-diagnostic-v1'
FIXED_TIE_POSITION_DIAGNOSTIC_CAPABILITY = 'private-fixed-tie-position-diagnostic-v1'
FIXED_TIE_CLIP_DEPTH_CAPABILITY = 'private-fixed-tie-clip-depth-v1'
FIXED_TIE_MIP_CAPABILITY = 'private-fixed-tie-mip-v1'
PROP_SIMPLIFY_CAPABILITY = 'optional-prop-simplifier-v1'
PROP_SIMPLIFY_LIBRARY = 'runtime/compat/libmeshopt.so'
PROP_SIMPLIFY_LICENSE = 'licenses/meshoptimizer-MIT.txt'
CLEANUP_LIBRARY = 'runtime/compat/libcrusty-cleanup.so'
FB_PACING_LIBRARY = 'runtime/compat/libfb-pan.so'

# A previously published exploratory runtime accepts this now-removed actor
# option. It is request-equivalent only when the request does not name it.
ACTOR_U16_FIELD = b"'mesh_slab_shared', 'actor_u16', 'fixed_prop_u16_indices'"
ACTOR_U16_BASE_FIELDS = b"'mesh_slab_shared', 'fixed_prop_u16_indices'"
ACTOR_U16_VALIDATION = (
    b"    if game.get('performance', {}).get('actor_u16') and game['level'] not in (9, 15, 16):\n"
    b"        raise ValueError('Actor u16 index screen is limited to Gaspar, Quartu and Kalebo')\n"
)
ACTOR_U16_ENV = (
    b"        if performance.get('actor_u16') is True:\n"
    b"            env['RC_EXPERIMENTAL_ACTOR_U16'] = '1'\n"
)

# Runtime 160404 supported this removed experimental switch; it is equivalent
# for requests that do not name the option and can be reused without an SD write.
RETIRED_DYNAMIC_FAR_FIELD = b"'large_retained_fx', 'sky_batch', 'dynamic_far_ties', 'audio'"
RETIRED_DYNAMIC_FAR_BASE = b"'large_retained_fx', 'sky_batch', 'audio'"
RETIRED_DYNAMIC_FAR_VALIDATION = (
    b"    if game.get('performance', {}).get('dynamic_far_ties') and (game['level'] != 9 or game['performance'].get('tie_cap_planets') is not True or game['performance'].get('prop_simplify') is not None or game['performance'].get('fixed_prop_u16_indices') is False or game['performance'].get('omit_ties') or game['performance'].get('prop_simplify_split_groups')):\n"
    b"        raise ValueError('Dynamic far props require the Gaspar planet preset with simplified u16 props')\n"
)
RETIRED_DYNAMIC_FAR_ENV = (
    b"        if 'dynamic_far_ties' in performance:\n"
    b"            env['RC_DYNAMIC_FAR_TIES'] = '1' if performance['dynamic_far_ties'] else '0'\n"
)

TERRAIN_U16_FIELDS = b"'minimal_detail', 'terrain_lod1', 'terrain_u16', 'omit_shrubs'"
TERRAIN_U16_PREVIOUS_FIELDS = b"'minimal_detail', 'terrain_lod1', 'omit_shrubs'"
TERRAIN_U16_PERFORMANCE_VALIDATION = (
    b"            or (value.get('terrain_u16') and value.get('terrain_lod1') is not True)\n"
)
TERRAIN_U16_LEVEL_VALIDATION = (
    b"    if game.get('performance', {}).get('terrain_u16') and game['level'] != 12:\n"
    b"        raise ValueError('Terrain u16 index screen is limited to Hoven')\n"
)
TERRAIN_U16_EXTENDED_LEVEL_VALIDATION = (
    b"    if game.get('performance', {}).get('terrain_u16') and game['level'] not in (12, 13, 18):\n"
    b"        raise ValueError('Terrain u16 index screen is limited to Hoven, Gemlik and Veldin finale')\n"
)
TERRAIN_U16_WIDE_LEVEL_VALIDATION = (
    b"    if game.get('performance', {}).get('terrain_u16') and game['level'] not in (2, 3, 12, 13, 18):\n"
    b"        raise ValueError('Terrain u16 index screen is limited to Aridia, Kerwan, Hoven, Gemlik and Veldin finale')\n"
)
TERRAIN_U16_ENV = (
    b"        if performance.get('terrain_u16') is True:\n"
    b"            env['RC_EXPERIMENTAL_TFRAG_U16'] = '1'\n"
)


# Reviewed explicit-off branches added to successive clients. For requests
# that cannot reach an absent branch, their output is identical. Compare
# complete source bytes so no unrelated or data-checking client passes.
GRID_PRESET_OFF_BRANCH = (
    b"        elif performance.get('tie_cap_planets') is True and performance.get('grid_height_uniform') is False:\n"
    b"            env['RC_GRID_HEIGHT_UNIFORM'] = '0'\n"
)
WORLD_INDEX_PRESET_OFF_BRANCH = (
    b"        elif performance.get('tie_cap_planets') is True and performance.get('world_index_relevant_keys') is False:\n"
    b"            env['RC_WORLD_INDEX_RELEVANT_KEYS'] = '0'\n"
)
FIXED_PROP_U16_PRESET_OFF_BRANCH = (
    b"        elif performance.get('tie_cap_planets') is True and performance.get('fixed_prop_u16_indices') is False:\n"
    b"            env['RC_FIXED_PROP_U16_INDICES'] = '0'\n"
)
TERRAIN_PRESET_OFF_BRANCH = (
    b"        elif performance.get('tie_cap_planets') is True and performance.get('terrain_lod1') is False:\n"
    b"            env['RC_TFRAG_FIXED_LOD1'] = '0'\n"
)
FRESH_INDEX_PRESET_OFF_BRANCH = (
    b"        elif performance.get('tie_cap_planets') is True and performance.get('fresh_world_indices') is False:\n"
    b"            env['RC_WORLD_INDEX_FRESH'] = '0'\n"
)
PRESET_OFF_BRANCHES = ((GRID_PRESET_OFF_BRANCH, 'grid_height_uniform'),
                       (WORLD_INDEX_PRESET_OFF_BRANCH, 'world_index_relevant_keys'),
                       (FIXED_PROP_U16_PRESET_OFF_BRANCH, 'fixed_prop_u16_indices'),
                       (TERRAIN_PRESET_OFF_BRANCH, 'terrain_lod1'),
                       (FRESH_INDEX_PRESET_OFF_BRANCH, 'fresh_world_indices'))
SPLIT_GROUPS_FIELD = b"'prop_simplify', 'prop_simplify_split_groups', 'tie_guarded_hold'"
SPLIT_GROUPS_PREVIOUS_FIELDS = b"'prop_simplify', 'tie_guarded_hold'"
SPLIT_GROUPS_VALIDATION = (
    b"            or (value.get('prop_simplify_split_groups') and value.get('prop_simplify') is not True)\n"
)
SPLIT_GROUPS_ENV = (
    b"        if performance.get('prop_simplify_split_groups') is True:\n"
    b"            env['RC_PROP_SIMPLIFY_SPLIT_GROUPS'] = '1'\n"
)
SHARED_SLAB_FIELD = b"'fresh_world_indices', 'mesh_slab_shared', 'fixed_prop_u16_indices'"
SHARED_SLAB_PREVIOUS_FIELDS = b"'fresh_world_indices', 'fixed_prop_u16_indices'"
SHARED_SLAB_VALIDATION = (
    b"            or (value.get('mesh_slab_shared') and value.get('fresh_world_indices') is not True)\n"
)
SHARED_SLAB_ENV = (
    b"        if performance.get('mesh_slab_shared') is True:\n"
    b"            env['RC_MESH_SLAB_SHARED'] = '1'\n"
)
PACKED_TFRAG_FIELD = b"'fixed_prop_u16_indices', 'packed_tfrag', 'prop_simplify'"
PACKED_TFRAG_PREVIOUS_FIELDS = b"'fixed_prop_u16_indices', 'prop_simplify'"
PACKED_TFRAG_VALIDATION = (
    b"    if game.get('performance', {}).get('packed_tfrag') and game['level'] != 15:\n"
    b"        raise ValueError('Packed terrain screen is limited to Quartu')\n"
)
PACKED_TFRAG_ENV = (
    b"        if performance.get('packed_tfrag') is True:\n"
    b"            env['RC_EXPERIMENTAL_PACKED_TFRAG'] = '1'\n"
)
NEBULA_SIMPLIFIER_VALIDATION = (
    b"    if game.get('performance', {}).get('prop_simplify') and (game['level'] not in (6, 9, 15, 16) or game['performance'].get('omit_ties')):\n"
    b"        raise ValueError('Experimental prop simplification requires Nebula, Gaspar, Quartu or Kalebo with props enabled')\n"
)
GASPAR_SIMPLIFIER_VALIDATION = (
    b"    if game.get('performance', {}).get('prop_simplify') and (game['level'] not in (9, 15, 16) or game['performance'].get('omit_ties')):\n"
    b"        raise ValueError('Experimental prop simplification requires Gaspar, Quartu or Kalebo with props enabled')\n"
)
PRIOR_SIMPLIFIER_VALIDATION = (
    b"    if game.get('performance', {}).get('prop_simplify') and (game['level'] not in (15, 16) or game['performance'].get('omit_ties')):\n"
    b"        raise ValueError('Experimental prop simplification requires Quartu or Kalebo with props enabled')\n"
)
POKITARU_U16_VALIDATION = (
    b"    if game.get('performance', {}).get('fixed_prop_u16_indices') and game['level'] not in (6, 9, 11, 15, 16):\n"
    b"        raise ValueError('Fixed prop u16 index screen is limited to Nebula G34, Gaspar, Pokitaru, Quartu and Kalebo')\n"
)
HOVEN_U16_VALIDATION = (
    b"    if game.get('performance', {}).get('fixed_prop_u16_indices') and game['level'] not in (6, 9, 11, 12, 15, 16):\n"
    b"        raise ValueError('Fixed prop u16 index screen is limited to Nebula G34, Gaspar, Pokitaru, Hoven, Quartu and Kalebo')\n"
)
GEMLIK_U16_VALIDATION = (
    b"    if game.get('performance', {}).get('fixed_prop_u16_indices') and game['level'] not in (6, 9, 11, 12, 13, 15, 16):\n"
    b"        raise ValueError('Fixed prop u16 index screen is limited to Nebula G34, Gaspar, Pokitaru, Hoven, Gemlik, Quartu and Kalebo')\n"
)
KERWAN_U16_VALIDATION = (
    b"    if game.get('performance', {}).get('fixed_prop_u16_indices') and game['level'] not in (3, 6, 9, 11, 12, 13, 15, 16):\n"
    b"        raise ValueError('Fixed prop u16 index screen is limited to Kerwan, Nebula G34, Gaspar, Pokitaru, Hoven, Gemlik, Quartu and Kalebo')\n"
)
VELDIN_U16_VALIDATION = (
    b"    if game.get('performance', {}).get('fixed_prop_u16_indices') and game['level'] not in (3, 6, 9, 11, 12, 13, 15, 16, 18):\n"
    b"        raise ValueError('Fixed prop u16 index screen is limited to Kerwan, Nebula G34, Gaspar, Pokitaru, Hoven, Gemlik, Quartu, Kalebo and Veldin finale')\n"
)
PRIOR_U16_VALIDATION = (
    b"    if game.get('performance', {}).get('fixed_prop_u16_indices') and game['level'] not in (6, 9, 15, 16):\n"
    b"        raise ValueError('Fixed prop u16 index screen is limited to Nebula G34, Gaspar, Quartu and Kalebo')\n"
)


def compatible_game_client(path, performance=None, *, legacy_variable_off=False, level=None):
    """Accept the current client or a reviewed, request-equivalent predecessor."""
    path = Path(path)
    current = REPO / 'crates/rc-engine/handheld/client.py'
    if not path.is_file():
        return False
    if sha256(path) == sha256(current):
        return True
    if not isinstance(performance, dict):
        return False
    source = current.read_bytes()
    previous = path.read_bytes()
    if b"'dense_dynamic_palette_variable_auto'" not in previous:
        if ('dense_dynamic_palette_variable_auto' in performance or source.count(DENSE_PALETTE_VARIABLE_AUTO_FIELD) != 2
                or source.count(DENSE_PALETTE_VARIABLE_AUTO_VALIDATION) != 1):
            return False
        source = (source.replace(DENSE_PALETTE_VARIABLE_AUTO_FIELD, DENSE_PALETTE_VARIABLE_FIELD)
                  .replace(DENSE_PALETTE_VARIABLE_AUTO_VALIDATION, b'', 1))
    if b"'dense_dynamic_palette_variable'" not in previous:
        if ('dense_dynamic_palette_variable' in performance or source.count(DENSE_PALETTE_VARIABLE_FIELD) != 2
                or source.count(DENSE_PALETTE_VARIABLE_VALIDATION) != 1 or source.count(DENSE_PALETTE_VARIABLE_ENV) != 1):
            return False
        source = (source.replace(DENSE_PALETTE_VARIABLE_FIELD, DENSE_PALETTE_AUTO_FIELD)
                  .replace(DENSE_PALETTE_VARIABLE_VALIDATION, b'', 1)
                  .replace(DENSE_PALETTE_VARIABLE_ENV, b'', 1))
    elif DENSE_PALETTE_VARIABLE_EXPLICIT_ENV in previous and DENSE_PALETTE_VARIABLE_ENV not in previous:
        if ((performance.get('dense_dynamic_palette_variable') is False and not legacy_variable_off) or source.count(DENSE_PALETTE_VARIABLE_ENV) != 1
                or previous.count(DENSE_PALETTE_VARIABLE_EXPLICIT_ENV) != 1):
            return False
        source = source.replace(DENSE_PALETTE_VARIABLE_ENV, DENSE_PALETTE_VARIABLE_EXPLICIT_ENV, 1)
    if b"'dense_dynamic_palette_auto'" not in previous:
        if ('dense_dynamic_palette_auto' in performance or source.count(DENSE_PALETTE_AUTO_FIELD) != 2
                or source.count(DENSE_PALETTE_AUTO_VALIDATION) != 1):
            return False
        source = (source.replace(DENSE_PALETTE_AUTO_FIELD, DENSE_PALETTE_FIELD)
                  .replace(DENSE_PALETTE_AUTO_VALIDATION, b'', 1))
    if b"'dense_dynamic_palette'" not in previous:
        if ('dense_dynamic_palette' in performance or source.count(DENSE_PALETTE_FIELD) != 2
                or source.count(DENSE_PALETTE_ENV) != 1):
            return False
        source = (source.replace(DENSE_PALETTE_FIELD, DENSE_PALETTE_PREVIOUS_FIELD)
                  .replace(DENSE_PALETTE_ENV, b'', 1))
    elif DENSE_PALETTE_EXPLICIT_ENV in previous and DENSE_PALETTE_ENV not in previous:
        if (performance.get('dense_dynamic_palette') is False or source.count(DENSE_PALETTE_ENV) != 1
                or previous.count(DENSE_PALETTE_EXPLICIT_ENV) != 1):
            return False
        source = source.replace(DENSE_PALETTE_ENV, DENSE_PALETTE_EXPLICIT_ENV, 1)
    if RETIRED_DYNAMIC_FAR_FIELD in previous:
        if ('dynamic_far_ties' in performance or previous.count(RETIRED_DYNAMIC_FAR_FIELD) != 2
                or previous.count(RETIRED_DYNAMIC_FAR_VALIDATION) != 1
                or previous.count(RETIRED_DYNAMIC_FAR_ENV) != 1):
            return False
        previous = (previous.replace(RETIRED_DYNAMIC_FAR_FIELD, RETIRED_DYNAMIC_FAR_BASE)
                    .replace(RETIRED_DYNAMIC_FAR_VALIDATION, b'', 1)
                    .replace(RETIRED_DYNAMIC_FAR_ENV, b'', 1))
    if SPATIAL_PALETTE_ENV not in previous:
        if (source.count(SPATIAL_PALETTE_ENV) != 1
                or performance.get('spatial_moby_palette') is False
                or ('spatial_moby_palette' not in performance and performance.get('tie_cap_planets') is True)):
            return False
        if SPATIAL_PALETTE_FIELD in previous:
            if previous.count(SPATIAL_PALETTE_EXPLICIT_ENV) != 1:
                return False
            source = source.replace(SPATIAL_PALETTE_ENV, SPATIAL_PALETTE_EXPLICIT_ENV, 1)
        else:
            if ('spatial_moby_palette' in performance or source.count(SPATIAL_PALETTE_FIELD) != 2
                    or source.count(SPATIAL_PALETTE_VALIDATION) != 1):
                return False
            source = (source.replace(SPATIAL_PALETTE_FIELD, SPATIAL_PALETTE_PREVIOUS_FIELD)
                      .replace(SPATIAL_PALETTE_VALIDATION, b'', 1)
                      .replace(SPATIAL_PALETTE_ENV, b'', 1))
    if b'def validate_planet_policy(' not in previous:
        if ('planet_policy' in performance or source.count(PLANET_POLICY_VALIDATOR) != 1
                or source.count(PLANET_POLICY_PERFORMANCE) != 1
                or source.count(PLANET_POLICY_FIELD) != 1 or source.count(PLANET_POLICY_ENV) != 1):
            return False
        source = (source.replace(PLANET_POLICY_VALIDATOR, b'', 1)
                  .replace(PLANET_POLICY_PERFORMANCE, b'', 1)
                  .replace(PLANET_POLICY_FIELD, PLANET_POLICY_PREVIOUS_FIELD, 1)
                  .replace(PLANET_POLICY_ENV, b'', 1))
    if TERRAIN_U16_FIELDS in previous:
        old_validations = (TERRAIN_U16_WIDE_LEVEL_VALIDATION,
                           TERRAIN_U16_EXTENDED_LEVEL_VALIDATION, TERRAIN_U16_LEVEL_VALIDATION)
        present = [validation for validation in old_validations if validation in previous]
        if present:
            if (performance.get('terrain_u16') is True or len(present) != 1
                    or previous.count(present[0]) != 1):
                return False
            previous = previous.replace(present[0], b'', 1)
    if TERRAIN_U16_FIELDS not in previous:
        if ('terrain_u16' in performance or source.count(TERRAIN_U16_FIELDS) != 2
                or source.count(TERRAIN_U16_PERFORMANCE_VALIDATION) != 1
                or source.count(TERRAIN_U16_ENV) != 1):
            return False
        source = (source.replace(TERRAIN_U16_FIELDS, TERRAIN_U16_PREVIOUS_FIELDS)
                  .replace(TERRAIN_U16_PERFORMANCE_VALIDATION, b'', 1)
                  .replace(TERRAIN_U16_ENV, b'', 1))
    if ACTOR_U16_FIELD in previous:
        if ('actor_u16' in performance or previous.count(ACTOR_U16_FIELD) != 2
                or previous.count(ACTOR_U16_VALIDATION) != 1 or previous.count(ACTOR_U16_ENV) != 1):
            return False
        previous = (previous.replace(ACTOR_U16_FIELD, ACTOR_U16_BASE_FIELDS)
                    .replace(ACTOR_U16_VALIDATION, b'', 1).replace(ACTOR_U16_ENV, b'', 1))
    prior_u16_validations = (VELDIN_U16_VALIDATION, KERWAN_U16_VALIDATION,
                             GEMLIK_U16_VALIDATION, HOVEN_U16_VALIDATION,
                             POKITARU_U16_VALIDATION, PRIOR_U16_VALIDATION)
    present = [validation for validation in prior_u16_validations if validation in previous]
    if present:
        if (len(present) != 1 or previous.count(present[0]) != 1
                or performance.get('fixed_prop_u16_indices') is True):
            return False
        previous = previous.replace(present[0], b'', 1)
    if NEBULA_SIMPLIFIER_VALIDATION not in previous:
        if (performance.get('prop_simplify') is True and level not in (9, 15, 16)) or source.count(NEBULA_SIMPLIFIER_VALIDATION) != 1:
            return False
        source = source.replace(NEBULA_SIMPLIFIER_VALIDATION, GASPAR_SIMPLIFIER_VALIDATION, 1)
    if NEBULA_SIMPLIFIER_VALIDATION not in previous and GASPAR_SIMPLIFIER_VALIDATION not in previous:
        if performance.get('prop_simplify') is True or source.count(GASPAR_SIMPLIFIER_VALIDATION) != 1:
            return False
        source = source.replace(GASPAR_SIMPLIFIER_VALIDATION, PRIOR_SIMPLIFIER_VALIDATION, 1)
    if PACKED_TFRAG_FIELD not in previous:
        if ('packed_tfrag' in performance or source.count(PACKED_TFRAG_FIELD) != 2
                or source.count(PACKED_TFRAG_VALIDATION) != 1 or source.count(PACKED_TFRAG_ENV) != 1):
            return False
        source = (source.replace(PACKED_TFRAG_FIELD, PACKED_TFRAG_PREVIOUS_FIELDS)
                  .replace(PACKED_TFRAG_VALIDATION, b'', 1).replace(PACKED_TFRAG_ENV, b'', 1))
    if SHARED_SLAB_FIELD not in previous:
        if ('mesh_slab_shared' in performance or source.count(SHARED_SLAB_FIELD) != 2
                or source.count(SHARED_SLAB_VALIDATION) != 1 or source.count(SHARED_SLAB_ENV) != 1):
            return False
        source = (source.replace(SHARED_SLAB_FIELD, SHARED_SLAB_PREVIOUS_FIELDS)
                  .replace(SHARED_SLAB_VALIDATION, b'', 1).replace(SHARED_SLAB_ENV, b'', 1))
    # The prior client rejects even an explicit false value for this newer
    # field, so it is equivalent only when the request omits the field.
    if SPLIT_GROUPS_FIELD not in previous:
        if ('prop_simplify_split_groups' in performance
                or source.count(SPLIT_GROUPS_FIELD) != 2
                or source.count(SPLIT_GROUPS_VALIDATION) != 1
                or source.count(SPLIT_GROUPS_ENV) != 1):
            return False
        source = (source.replace(SPLIT_GROUPS_FIELD, SPLIT_GROUPS_PREVIOUS_FIELDS)
                  .replace(SPLIT_GROUPS_VALIDATION, b'', 1)
                  .replace(SPLIT_GROUPS_ENV, b'', 1))
    for branch, field in PRESET_OFF_BRANCHES:
        if source.count(branch) != 1:
            return False
        if branch not in previous:
            if performance.get('tie_cap_planets') is True and performance.get(field) is False:
                return False
            source = source.replace(branch, b'', 1)
    return previous == source


def controller_cases(evidence):
    alternate = evidence.get('mount_net') or {}
    return [*evidence.get('cases', []), *evidence.get('deadline_repeats', []), *alternate.get('cases', []), *alternate.get('deadline_repeats', [])]


def readonly_loop_flags(flags):
    # loop.h: READ_ONLY=1, AUTOCLEAR=4, optional PARTSCAN=8. The stock 4.9
    # kernel reports 13; the generic VM reports 5. Keep all required bits.
    return type(flags) is int and flags in (5, 13)


def check_memory_receipts(receipts, limit):
    if not isinstance(receipts, dict):
        return ['Owned memory receipts are missing']
    lease, joined, cleanup = (receipts.get(key, {}) for key in ['lease', 'joined', 'cleanup'])
    values = lease.get('controls', {})
    final = cleanup.get('final', {})
    if (lease.get('limit_bytes') != limit or cleanup.get('limit_bytes') != limit
            or values.get('limit_in_bytes') != limit or values.get('memsw.limit_in_bytes') != limit
            or values.get('swappiness') != 0 or values.get('move_charge_at_immigrate') != 0
            or values.get('oom_control', {}).get('oom_kill_disable') != '0'
            or any(cleanup.get(key) is not True for key in ['released', 'group_removed', 'controller_unmounted', 'ipc_unmounted'])
            or cleanup.get('error') is not None or final.get('processes') != []
            or not 0 < final.get('max_usage_in_bytes', 0) <= limit
            or not lease.get('parent_controls_before') or cleanup.get('parent_controls_after') != lease.get('parent_controls_before')
            or any(cleanup.get(key) != lease.get(key) for key in ['directory_identity', 'group_path', 'parent_path', 'watcher_pid'])
            or type(joined.get('pid')) is not int or joined['pid'] < 1
            or joined.get('before') != lease.get('parent_path') or joined.get('after') != lease.get('group_path')
            or joined.get('limit_bytes') != limit):
        return ['Owned memory ceiling/join/cleanup contract differs']
    return []


def check_controller_report(evidence, *, require_surface=False, require_mount_net=False, require_memory=False, require_game=False, require_game_startup=False, require_performance=False, namespace_mode=None):
    errors = []
    expected = {'protocol': 0, 'loader': 0, 'status7': 7, 'exec-error': 1, 'kill': -9, 'deadline': 124}
    if require_game:
        expected['game-data'] = 0
    cases = evidence.get('cases', [])
    repeats = evidence.get('deadline_repeats', [])
    original = {path: b'muxplore'.hex() for path in ['/run/muos/system/foreground_process', '/opt/muos/config/system/foreground_process']}
    if evidence.get('passed') is not True or evidence.get('errors') != [] or len(cases) != len(expected) or {row.get('mode') for row in cases} != set(expected):
        errors.append('Frozen controller coverage is incomplete')
    if require_mount_net:
        namespace_mode = 'pid'
    prefix = 'mount-net-' if namespace_mode == 'mount-net' else ''
    if len(repeats) != 2 or {row.get('directory') for row in repeats} != {prefix + 'deadline-repeat-1', prefix + 'deadline-repeat-2'} or any(row.get('mode') != 'deadline' for row in repeats):
        errors.append('Controller deadline regression repetitions are incomplete')
    for row in [*cases, *repeats]:
        mode = row.get('mode')
        if require_memory:
            errors.extend(str(mode) + ': ' + error for error in check_memory_receipts(row.get('memory'), 256 * 1024**2))
        if namespace_mode and (not valid_scope(row.get('namespace', {})) or row['namespace'].get('mode') != namespace_mode):
            errors.append('Frozen controller isolation coverage is incomplete: ' + str(mode))
        if require_surface and row.get('shell') != ('desktop' if mode in ['protocol', 'game-data'] else 'kiosk'):
            errors.append('Frozen controller shell coverage is incomplete: ' + str(mode))
        if row.get('passed') is not True or row.get('exit_code') != expected.get(mode) or row.get('before') != original or row.get('after') != original:
            errors.append('Frozen controller status/foreground evidence is inconsistent: ' + str(mode))
        loop, foreground = row.get('loop', {}), row.get('foreground', {})
        if loop.get('released') is not True or loop.get('error') is not None or loop.get('owned_when_closing') is not True or not readonly_loop_flags(loop.get('observed_flags')):
            errors.append('Frozen controller loop cleanup is incomplete: ' + str(mode))
        states = foreground.get('states', [])
        if foreground.get('registered') is not True or foreground.get('helper_exit_code') != 0 or foreground.get('cleanup_complete') is not True or foreground.get('error') is not None or len(states) != 2 or {state.get('path') for state in states} != set(original) or any(state.get('action') != 'restored' for state in states):
            errors.append('Frozen controller foreground cleanup is incomplete: ' + str(mode))
        controller = row.get('controller')
        if mode == 'kill':
            if controller is not None or not row.get('reaped'):
                errors.append('Killed controller lacks independent orphan recovery evidence')
            continue
        controller = controller or {}
        if require_memory and (controller.get('memory_limited') is not True or controller.get('memory_clean') is not True):
            errors.append('Frozen controller memory cleanup was not verified: ' + str(mode))
        app_status = {'protocol': 0, 'loader': 0, 'game-data': 0, 'status7': 7, 'exec-error': None, 'deadline': -15}.get(mode)
        if controller.get('exit_code') != expected.get(mode) or controller.get('passed') is not (mode in ['protocol', 'loader', 'game-data']) or controller.get('forced') is not False or controller.get('runtime_clean') is not True or controller.get('application_exit_code') != app_status or controller.get('timed_out') is not (mode == 'deadline'):
            errors.append('Frozen controller result/cleanup contract is inconsistent: ' + str(mode))
        if (mode in ['protocol', 'loader', 'game-data', 'status7'] and controller.get('error') is not None) or (mode in ['exec-error', 'deadline'] and not controller.get('error')):
            errors.append('Frozen controller failure diagnosis is inconsistent: ' + str(mode))
        if mode == 'game-data':
            game = row.get('game_data', {})
            dataset = row.get('namespace', {}).get('dataset', {}) or {}
            if game.get('read_only') is not True or game.get('write_errno') != 30 or game.get('caller_writable') is not True or dataset.get('read_only') is not True or dataset.get('dataset_id') != game.get('dataset_id') or not re.fullmatch('[a-f0-9]{64}', game.get('dataset_id', '')):
                errors.append('Actual game-data mount/write protection evidence is incomplete')
            if require_game_startup and game.get('deadline') != (345 if require_performance else 300):
                errors.append('Actual bounded game-startup request was not exercised')
    if require_mount_net:
        alternate = evidence.get('mount_net')
        if not isinstance(alternate, dict):
            errors.append('Mount/network controller lifecycle coverage is missing')
        else:
            errors.extend('mount-net: ' + error for error in check_controller_report(alternate, require_surface=require_surface, require_memory=require_memory, require_game=require_game, require_game_startup=require_game_startup, require_performance=require_performance, namespace_mode='mount-net'))
    return errors


def validate(stage, profile):
    stage = Path(stage).resolve()
    info = validate_candidate(stage, profile, kinds=(KIND,))
    if 'planet_policy' in info:
        validate_planet_policy(info['planet_policy'])
    expected = {'seatd.aarch64', 'licenses/seatd-MIT.txt', 'licenses/rerac-ISC.txt', *('runtime/' + name for name in BASE_SOURCES)}
    if MEMORY_CAPABILITY in info.get('capabilities', []):
        expected.add('runtime/memory.py')
    if COMPRESSED_GAME_CAPABILITY in info.get('capabilities', []):
        expected.add('runtime/game_image.py')
    if CLEANUP_CAPABILITY in info.get('capabilities', []):
        expected.add(CLEANUP_LIBRARY)
    if FB_PACING_CAPABILITY in info.get('capabilities', []):
        expected.update(('runtime/framebuffer.py', FB_PACING_LIBRARY))
    if PROP_SIMPLIFY_CAPABILITY in info.get('capabilities', []):
        expected.update((PROP_SIMPLIFY_LIBRARY, PROP_SIMPLIFY_LICENSE))
    if set(info['files']) != expected or info.get('features') != [] or info.get('seatd_source_commit') != seatd.COMMIT or info.get('seatd_source_archive_sha256') != seatd.SOURCE_SHA256 or info['files']['seatd.aarch64']['sha256'] != info.get('seatd_origin', {}).get('files', {}).get('seatd.aarch64', {}).get('sha256'):
        raise ValueError('Runtime candidate source/entrypoint contract differs')
    return stage, info


def build(run, profile, private_seatd):
    validate_lab(profile)
    original, origin = seatd.validate(private_seatd, profile)
    freeze_source(run)
    frozen = json.loads((run / 'source.json').read_text())['source_sha256']
    stage = run / 'candidate'
    (stage / 'runtime').mkdir(parents=True)
    (stage / 'licenses').mkdir()
    shutil.copy2(original / 'seatd.aarch64', stage / 'seatd.aarch64')
    shutil.copy2(original / 'licenses/seatd-MIT.txt', stage / 'licenses/seatd-MIT.txt')
    shutil.copy2(REPO / 'LICENSE', stage / 'licenses/rerac-ISC.txt')
    for name in SOURCES:
        relative = Path('crates/rc-engine/handheld') / name
        source = REPO / relative
        if sha256(source) != frozen[relative.as_posix()]:
            raise ValueError('Runtime source changed after freeze: ' + name)
        compile(source.read_text(), str(relative), 'exec')
        shutil.copy2(source, stage / 'runtime' / name)
    cleanup_source = REPO / 'crates/rc-engine/handheld/crusty_cleanup.c'
    if sha256(cleanup_source) != frozen['crates/rc-engine/handheld/crusty_cleanup.c']:
        raise ValueError('Cleanup adapter changed after source freeze')
    cleanup = stage / CLEANUP_LIBRARY
    cleanup.parent.mkdir()
    argv = ['/usr/local/bin/handheld-linker', '-std=c11', '-O2', '-g', '-fPIC', '-shared', '-pthread', '-Wall', '-Wextra', '-Werror', str(cleanup_source), '-o', str(cleanup)]
    write_json(run / 'cleanup-build-command.json', {'argv': argv, 'source_sha256': sha256(cleanup_source), 'scope': 'Native context-binding and cleanup interposer; unresolved private dispatch symbols require the exact pinned Crusty at load time'})
    if run_logged(argv, run / 'cleanup-build.log', timeout=60):
        return ['EGL cleanup adapter cross-build failed']
    pacing_source = REPO / 'crates/rc-engine/handheld/fb_pan.c'
    if sha256(pacing_source) != frozen['crates/rc-engine/handheld/fb_pan.c']:
        raise ValueError('Framebuffer pacing adapter changed after source freeze')
    pacing = stage / FB_PACING_LIBRARY
    argv = ['/usr/local/bin/handheld-linker', '-std=c11', '-O2', '-fPIC', '-shared', '-pthread',
            '-Wall', '-Wextra', '-Werror', str(pacing_source), '-o', str(pacing)]
    write_json(run / 'pacing-build-command.json', {'argv': argv, 'source_sha256': sha256(pacing_source)})
    if run_logged(argv, run / 'pacing-build.log', timeout=60):
        return ['Framebuffer pacing adapter cross-build failed']
    meshopt_root = REPO / 'vendor/meshoptimizer'
    for name in ('meshoptimizer.h', 'simplifier.cpp', 'allocator.cpp', 'LICENSE.md'):
        relative = (Path('vendor/meshoptimizer') / name).as_posix()
        if sha256(meshopt_root / name) != frozen[relative]:
            raise ValueError('Prop simplifier source changed after freeze: ' + name)
    shutil.copy2(meshopt_root / 'LICENSE.md', stage / PROP_SIMPLIFY_LICENSE)
    meshopt = stage / PROP_SIMPLIFY_LIBRARY
    quarter = os.environ.get('RERAC_HANDHELD_MESHOPT_QUARTER', '0')
    quarter_error = os.environ.get('RERAC_HANDHELD_MESHOPT_QUARTER_ERROR', '0')
    if quarter not in ('0', '1') or quarter_error not in ('0', '1') or (quarter == '1' and quarter_error == '1'):
        raise ValueError('Choose at most one quarter-target simplifier option')
    meshopt_argv = ['/usr/local/bin/handheld-cxx', '-std=c++11', '-O2', '-fPIC', '-shared',
                    '-fno-fast-math', '-ffp-contract=off']
    if quarter == '1' or quarter_error == '1':
        relative = 'tools/handheld/meshopt_quarter_error.cpp' if quarter_error == '1' else 'tools/handheld/meshopt_quarter.cpp'
        wrapper = REPO / relative
        if sha256(wrapper) != frozen[relative]:
            raise ValueError('Quarter-target wrapper changed after source freeze')
        meshopt_argv += ['-Dmeshopt_simplifyWithUpdate=rerac_meshopt_simplifyWithUpdate',
                         '-I', str(meshopt_root), str(wrapper)]
    meshopt_argv += [str(meshopt_root / 'simplifier.cpp'), str(meshopt_root / 'allocator.cpp'), '-o', str(meshopt)]
    variant = 'quarter-error' if quarter_error == '1' else 'quarter' if quarter == '1' else 'standard'
    write_json(run / 'meshopt-build-command.json', {'argv': meshopt_argv,
               'variant': variant, 'scope': 'Optional runtime prop simplifier'})
    if run_logged(meshopt_argv, run / 'meshopt-build.log', timeout=120):
        return ['Optional prop simplifier cross-build failed']
    files = {str(path.relative_to(stage)): {'sha256': sha256(path), 'size': path.stat().st_size} for path in stage.rglob('*') if path.is_file()}
    write_json(stage / 'build-info.json', {'schema': 1, 'kind': KIND, 'target': profile['target'], 'cpu': 'cortex-a53', 'profile_id': profile['id'], 'features': [], 'capabilities': [X11_CAPABILITY, SURFACE_CAPABILITY, MOUNT_NET_CAPABILITY, CLEANUP_CAPABILITY, FB_PACING_CAPABILITY, MEMORY_CAPABILITY, GAME_CAPABILITY, GAME_STARTUP_CAPABILITY, CONTROLS_CAPABILITY, AUDIO_ROUTE_CAPABILITY, THREAD_BINDING_CAPABILITY, PERFORMANCE_CAPABILITY, PERFORMANCE_DIAGNOSTICS_CAPABILITY, REUSE_RELEASE_PROVENANCE_CAPABILITY, PGO_TRAINING_CAPABILITY, COMPRESSED_GAME_CAPABILITY, FIXED_TIE_DIAGNOSTIC_CAPABILITY, FIXED_TIE_VERTEX_DIAGNOSTIC_CAPABILITY, FIXED_TIE_FOG_DIAGNOSTIC_CAPABILITY, FIXED_TIE_POSITION_DIAGNOSTIC_CAPABILITY, FIXED_TIE_CLIP_DEPTH_CAPABILITY, FIXED_TIE_MIP_CAPABILITY, PROP_SIMPLIFY_CAPABILITY, ANDROMEDA_PORT_CAPABILITY], 'source_sha256': sha256(run / 'source.json'), 'profile_sha256': sha256(run / 'profile.json'), 'files': files, 'seatd_source_commit': seatd.COMMIT, 'seatd_source_archive_sha256': seatd.SOURCE_SHA256, 'seatd_origin': origin, 'seatd_origin_manifest_sha256': sha256(original / 'build-info.json'), 'prop_simplifier_variant': variant, 'planet_policy': validate_planet_policy(PLANET_POLICY_DEFAULT), 'scope': 'Shared scoped runtime and private seatd, separate from a game/graphics probe; no device/GPU acceptance'})
    runtime = json.loads((REPO / profile['pins']['runtime_rootfs']['path']).read_text())
    errors = audit(stage / 'seatd.aarch64', runtime, run / 'seatd-elf-closure', dynamic=(cleanup, pacing, meshopt))
    status = run_logged(a53_command(stage / 'seatd.aarch64', run / 'scratch-version', ['-v']), run / 'seatd-version.log', timeout=15, env=target_environment())
    if status or (run / 'seatd-version.log').read_text().strip() != 'seatd version 0.8.0':
        errors.append('Runtime candidate seatd target startup failed')
    validate(stage, profile)
    return errors


def check_compressed_game_evidence(request, controller, image):
    if request.get('game_image') is None:
        return []
    game_loop, game_cleanup = image.get('lease', {}), image.get('loop_cleanup', {})
    if (controller.get('game_image_clean') is not True or image.get('passed') is not True
            or image.get('error') is not None or game_loop.get('image') != request['game_image']
            or game_loop.get('sha256') != request.get('game_image_sha256')
            or game_cleanup.get('released') is not True or game_cleanup.get('owned_when_closing') is not True
            or game_cleanup.get('error') is not None or not readonly_loop_flags(game_cleanup.get('observed_flags'))
            or game_cleanup.get('observed_flags') != game_loop.get('flags')
            or (game_cleanup.get('owned_image_device'), game_cleanup.get('owned_image_inode')) != (game_loop.get('device_id'), game_loop.get('inode'))):
        return ['Compressed game image ownership or cleanup is incomplete']
    return []


def check_runtime_result(root):
    errors, reports = [], {}
    request_path = root / 'launch-request.json'
    request = json.loads(request_path.read_text()) if request_path.is_file() else {}
    for name in ['controller-result', 'namespace', 'client-exit', 'server-exit', 'seatd-exit', 'foreground-lease', 'foreground-cleanup', 'loop-lease']:
        path = root / (name + '.json')
        reports[name] = json.loads(path.read_text()) if path.is_file() else {}
    controller = reports['controller-result']
    if controller.get('passed') is not True or controller.get('exit_code') != 0 or controller.get('application_exit_code') != 0 or controller.get('worker_exit_code') != 0 or controller.get('error') is not None or controller.get('runtime_clean') is not True or controller.get('timed_out') is not False or controller.get('forced') is not False:
        errors.append('Presentation controller/application did not finish cleanly')
    for name in ['client-exit', 'server-exit', 'seatd-exit']:
        if reports[name].get('exit_code') != 0 or reports[name].get('forced') is not False or reports[name].get('error') is not None:
            errors.append('Incomplete owned process teardown: ' + name)
    scope = reports['namespace']
    if scope.get('runtime_read_only') is not True or not valid_scope(scope):
        errors.append('Presentation namespace/read-only runtime contract is incomplete')
    lease = reports['foreground-lease']
    cleanup = reports['foreground-cleanup']
    original = lease.get('states', [])
    states = cleanup.get('states', [])
    if not original or cleanup.get('registered') is not True or cleanup.get('cleanup_complete') is not True or cleanup.get('error') is not None or cleanup.get('helper_exit_code') not in [0, 1] or len(original) != len(states) or any(state.get('action') != 'restored' for state in states) or {(row.get('path'), row.get('inode'), row.get('device')) for row in states} != {(row.get('path'), row.get('inode'), row.get('device')) for row in original}:
        errors.append('Presentation foreground ownership/restoration is incomplete')
    loop = reports['loop-lease']
    name = loop.get('cleanup', '')
    path = root / name
    cleanup = json.loads(path.read_text()) if re.fullmatch(r'loop-cleanup-[0-7]\.json', name) and path.is_file() else {}
    if cleanup.get('released') is not True or cleanup.get('owned_when_closing') is not True or cleanup.get('error') is not None or not readonly_loop_flags(cleanup.get('observed_flags')) or cleanup.get('observed_flags') != loop.get('flags') or (cleanup.get('owned_image_device'), cleanup.get('owned_image_inode')) != (loop.get('device_id'), loop.get('inode')):
        errors.append('Presentation owned loop cleanup is incomplete')
    if request.get('game_image') is not None:
        path = root / 'game-image-result.json'
        image = json.loads(path.read_text()) if path.is_file() else {}
        errors.extend(check_compressed_game_evidence(request, controller, image))
    if controller.get('memory_limited') is True:
        receipts = {}
        for key, filename in [('lease', 'memory-lease.json'), ('joined', 'memory-joined.json'), ('cleanup', 'memory-cleanup.json')]:
            path = root / filename
            receipts[key] = json.loads(path.read_text()) if path.is_file() else {}
        errors.extend(check_memory_receipts(receipts, request.get('memory_limit_bytes')))
        if controller.get('memory_clean') is not True:
            errors.append('Presentation controller did not verify memory cleanup')
    return errors


def completed_reference(verdict, capabilities, raw_errors):
    if verdict.get('passed') is True:
        return True
    # The first performance-capable VM runner exercised 345s requests but
    # omitted require_performance in its final host check, expecting 300s.
    # A complete independent raw revalidation can correct only that known
    # bookkeeping error; preserve every other failed/partial reference.
    return (PERFORMANCE_CAPABILITY in capabilities and not raw_errors
            and verdict.get('errors') == ['Actual bounded game-startup request was not exercised',
                                         'mount-net: Actual bounded game-startup request was not exercised'])


def verify_runtime(run, profile, reference):
    """Recheck frozen ARM evidence without booting or executing it again."""
    from bridge import audit_logs

    reference = Path(reference).resolve(strict=True)
    if not reference.is_relative_to(REPO / 'work/handheld') or json.loads((reference / 'profile.json').read_text()) != profile:
        raise ValueError('Use matching preserved handheld evidence')
    _, info = validate(reference / 'launch-runtime', profile)
    origin = json.loads((reference / 'runtime-candidate.json').read_text())
    if origin.get('manifest') != info or origin.get('manifest_sha256') != sha256(reference / 'launch-runtime/build-info.json'):
        raise ValueError('Frozen runtime provenance differs')
    archive = json.loads((reference / 'source-archive.json').read_text())
    if archive.get('sha256') != sha256(reference / 'source.tar.gz') or archive.get('source_manifest_sha256') != sha256(reference / 'source.json'):
        raise ValueError('Frozen VM source archive differs')
    report = json.loads((reference / 'owned/controller-scope.json').read_text())
    managed = SURFACE_CAPABILITY in info.get('capabilities', [])
    mount_net = MOUNT_NET_CAPABILITY in info.get('capabilities', [])
    errors = check_controller_report(report, require_surface=managed, require_mount_net=mount_net, require_memory=MEMORY_CAPABILITY in info.get('capabilities', []), require_game=GAME_CAPABILITY in info.get('capabilities', []), require_game_startup=GAME_STARTUP_CAPABILITY in info.get('capabilities', []), require_performance=PERFORMANCE_CAPABILITY in info.get('capabilities', []))
    for row in controller_cases(report):
        mode, directory = row.get('mode'), row.get('directory', row.get('mode'))
        prefix = 'mount-net-' if row.get('namespace', {}).get('mode') == 'mount-net' else ''
        if mode not in ['protocol', 'loader', 'game-data', 'status7', 'exec-error', 'kill', 'deadline'] or directory not in ([prefix + mode] if mode != 'deadline' else [prefix + 'deadline', prefix + 'deadline-repeat-1', prefix + 'deadline-repeat-2']):
            raise ValueError('Unexpected controller case directory')
        root = reference / 'owned/controller-cases' / directory
        if json.loads((root / 'case-result.json').read_text()) != row:
            errors.append('Controller aggregate differs from its actual case receipt: ' + directory)
        request = json.loads((root / 'launch-request.json').read_text())
        if mode == 'game-data' and PERFORMANCE_CAPABILITY in info.get('capabilities', []):
            from client import game_environment
            wanted = {'seconds':45,'height':300,'aa':'off','shadows':False,'threads':3}
            environment = json.loads((root / 'client-command.json').read_text()).get('environment', {})
            expected = game_environment(request['game'], Path(request['root']))
            if request['game'].get('performance') != wanted or 'RC_SCREENSHOT_FRAME' in environment or any(environment.get(k) != v for k,v in expected.items()):
                errors.append('Actual ARM normal-clock performance environment differs: '+directory)
        if CONTROLS_CAPABILITY in info.get('capabilities', []):
            from client import MUOS_PROFILE, platform_environment
            environment = json.loads((root / 'client-command.json').read_text()).get('environment', {})
            wanted = platform_environment(MUOS_PROFILE)
            actual = {key: environment.get(key) for key in wanted}
            if request.get('platform_profile') != MUOS_PROFILE or actual != wanted or row.get('platform') != {'profile': MUOS_PROFILE, 'environment': wanted}:
                errors.append('Actual ARM client platform environment differs: ' + directory)
        if MEMORY_CAPABILITY in info.get('capabilities', []):
            if request.get('memory_limit_bytes') != 256 * 1024**2:
                errors.append('Actual controller memory request differs: ' + directory)
            for key, filename in [('lease', 'memory-lease.json'), ('joined', 'memory-joined.json'), ('cleanup', 'memory-cleanup.json')]:
                if json.loads((root / filename).read_text()) != row.get('memory', {}).get(key):
                    errors.append('Actual controller memory receipt differs: ' + directory + '/' + key)
        if mount_net:
            expected_deadline = (30 if prefix else 15) if mode == 'deadline' else 45
            if mode == 'game-data' and GAME_STARTUP_CAPABILITY in info.get('capabilities', []):
                expected_deadline = 345 if PERFORMANCE_CAPABILITY in info.get('capabilities', []) else 300
            if request.get('deadline') != expected_deadline:
                errors.append('Actual controller fixture deadline differs: ' + directory)
        if row.get('namespace') and json.loads((root / 'namespace.json').read_text()) != row['namespace']:
            errors.append('Actual controller namespace differs: ' + directory)
        if prefix and request.get('namespace_mode') != 'mount-net':
            errors.append('Actual mount/network request differs: ' + directory)
        if managed:
            shell = row['shell']
            command = json.loads((root / 'server-command.json').read_text())
            if request.get('shell') != shell or command.get('shell') != shell or '--shell=' + shell + '-shell.so' not in command.get('argv', []):
                errors.append('Actual controller shell differs: ' + directory)
        for label, filename in [('foreground', 'foreground-cleanup.json'), ('loop', json.loads((root / 'loop-lease.json').read_text())['cleanup'])]:
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.+-]{0,127}', filename) or json.loads((root / filename).read_text()) != row.get(label):
                errors.append('Actual lease cleanup receipt differs: ' + directory)
        if mode != 'kill' and json.loads((root / 'controller-result.json').read_text()) != row.get('controller'):
            errors.append('Actual controller result differs: ' + directory)
        if mode == 'game-data':
            text = (root / 'client.log').read_text(errors='replace')
            matches = [json.loads(line.removeprefix('RERAC_GAME_DATA ')) for line in text.splitlines() if line.startswith('RERAC_GAME_DATA ')]
            wanted = {key: row.get('game_data', {}).get(key) for key in ['read_only', 'write_errno', 'dataset_id']}
            if matches != [wanted] or request.get('game') != row.get('game_data', {}).get('request'):
                errors.append('Actual ARM game-data client/request differs: ' + directory)
        if mode in ['protocol', 'loader', 'game-data']:
            errors.extend(directory + ': ' + error for error in check_runtime_result(root))
            text = (root / 'client.log').read_text(errors='replace')
            expected = {'protocol': 'X11 contract passed:', 'loader': 'RERAC_CRUSTY_LOADER ', 'game-data': 'RERAC_GAME_DATA '}[mode]
            if expected not in text or re.search(r'\bERROR\b|\bfailed\b|Segmentation fault|panicked|Traceback', text, re.I):
                errors.append('Actual successful ARM client output differs: ' + directory)
            if mode == 'loader' and CLEANUP_CAPABILITY in info.get('capabilities', []):
                receipts = [json.loads(line.removeprefix(expected)) for line in text.splitlines() if line.startswith(expected)]
                if len(receipts) != 1 or receipts[0].get('cleanup_interposition') is not True:
                    errors.append('Actual ARM cleanup interposition differs: ' + directory)
        if mode != 'kill' and audit_logs(root, owned_root=request['root'])['fatal_lines']:
            errors.append('Controller runtime logs contain unexpected errors: ' + directory)
    serial = (reference / 'serial.log').read_text(errors='replace')
    verdict = json.loads((reference / 'result.json').read_text())
    if any(marker not in serial for marker in ['RERAC_VM_USERSPACE_EXIT=0', 'RERAC_VM_SD2_CLEAN_UNMOUNT', 'RERAC_VM_CLEAN_UNMOUNT']) or not completed_reference(verdict, info.get('capabilities', []), errors):
        errors.append('Reference ARM VM did not finish its complete contract')
    write_json(run / 'verification.json', {'passed': not errors, 'errors': errors, 'reference': str(reference), 'reference_host_verdict':verdict, 'source_archive_sha256': archive['sha256'], 'runtime_manifest_sha256': origin['manifest_sha256'], 'scope': 'Read-only revalidation of actual frozen ARM runtime receipts/logs; not target GPU/physical acceptance'})
    return errors


def verify_client_diagnostics_delta(run, profile, candidate, reference, *, performance=None, legacy_variable_off=False, level=None):
    """Qualify reviewed, narrowly scoped runtime changes against a proven ARM runtime."""
    candidate, new = validate(candidate, profile)
    reference = Path(reference).resolve(strict=True)
    base, old = validate(reference / 'launch-runtime', profile)
    compressed = COMPRESSED_GAME_CAPABILITY in new.get('capabilities', [])
    added = {'runtime/game_image.py'} if compressed else set()
    if PROP_SIMPLIFY_CAPABILITY in new.get('capabilities', []):
        added.update((PROP_SIMPLIFY_LIBRARY, PROP_SIMPLIFY_LICENSE))
    allowed = {'runtime/client.py', 'runtime/launch.py', 'runtime/squashfs.py'} | (added - {PROP_SIMPLIFY_LIBRARY, PROP_SIMPLIFY_LICENSE})
    unchanged = set(old['files']) - allowed - {PROP_SIMPLIFY_LIBRARY, PROP_SIMPLIFY_LICENSE}
    errors = []
    if set(new['files']) != set(old['files']) | added or any(new['files'][name] != old['files'][name] for name in unchanged):
        errors.append('Diagnostic runtime changed a file outside the reviewed runtime delta')
    added_caps = {COMPRESSED_GAME_CAPABILITY} if compressed else set()
    if PROP_SIMPLIFY_CAPABILITY in new.get('capabilities', []):
        added_caps.add(PROP_SIMPLIFY_CAPABILITY)
        if sha256(candidate / PROP_SIMPLIFY_LICENSE) != sha256(REPO / 'vendor/meshoptimizer/LICENSE.md'):
            errors.append('Prop simplifier license differs from the vendored source')
    if FIXED_TIE_DIAGNOSTIC_CAPABILITY in new.get('capabilities', []):
        added_caps.add(FIXED_TIE_DIAGNOSTIC_CAPABILITY)
    if FIXED_TIE_VERTEX_DIAGNOSTIC_CAPABILITY in new.get('capabilities', []):
        added_caps.add(FIXED_TIE_VERTEX_DIAGNOSTIC_CAPABILITY)
    if FIXED_TIE_FOG_DIAGNOSTIC_CAPABILITY in new.get('capabilities', []):
        added_caps.add(FIXED_TIE_FOG_DIAGNOSTIC_CAPABILITY)
    if FIXED_TIE_POSITION_DIAGNOSTIC_CAPABILITY in new.get('capabilities', []):
        added_caps.add(FIXED_TIE_POSITION_DIAGNOSTIC_CAPABILITY)
    if FIXED_TIE_CLIP_DEPTH_CAPABILITY in new.get('capabilities', []):
        added_caps.add(FIXED_TIE_CLIP_DEPTH_CAPABILITY)
    if FIXED_TIE_MIP_CAPABILITY in new.get('capabilities', []):
        added_caps.add(FIXED_TIE_MIP_CAPABILITY)
    if (set(new['capabilities']) != set(old['capabilities']) | {PERFORMANCE_DIAGNOSTICS_CAPABILITY, REUSE_RELEASE_PROVENANCE_CAPABILITY, PGO_TRAINING_CAPABILITY} | added_caps
            or any(new.get(key) != old.get(key) for key in
                   ['target', 'cpu', 'profile_id', 'features', 'seatd_source_commit',
                    'seatd_source_archive_sha256', 'seatd_origin', 'seatd_origin_manifest_sha256'])):
        errors.append('Diagnostic runtime metadata differs beyond the client capability')
    for name in sorted(allowed):
        path = candidate / name
        compatible = (compatible_game_client(path, performance, legacy_variable_off=legacy_variable_off, level=level) if name == 'runtime/client.py'
                      else sha256(path) == sha256(REPO / 'crates/rc-engine/handheld' / Path(name).name))
        if not compatible:
            errors.append('Frozen runtime differs from the reviewed source: ' + name)
        try:
            compile(path.read_text(), str(path), 'exec')
        except SyntaxError:
            errors.append('Frozen runtime has invalid Python syntax: ' + name)
    write_json(run / 'client-delta.json', {'passed': not errors, 'errors': errors,
               'baseline_runtime': str(base), 'candidate_runtime': str(candidate),
               'baseline_manifest_sha256': sha256(base / 'build-info.json'),
               'candidate_manifest_sha256': sha256(candidate / 'build-info.json'),
               'changed_files': sorted(name for name in allowed | added if new['files'].get(name) != old['files'].get(name)),
               'scope': 'Reviewed client and recorded-release reuse changes; prior ARM lifecycle evidence applies to unchanged runtime files'})
    return errors


def receive_artifacts(root, result):
    returned = result.get('returned', {})
    encodings = result.get('encodings', {})
    if (not isinstance(returned, dict) or len(returned) > 128 or not isinstance(encodings, dict)
            or encodings not in ({}, {'client.log': 'gzip'}) or not set(encodings) <= set(returned)):
        raise ValueError('Unexpected presentation evidence count or encoding')
    root.mkdir()
    total = 0
    for name, encoded in returned.items():
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.+-]{0,127}', name) or not isinstance(encoded, str) or len(encoded) > 6 * 1024**2:
            raise ValueError('Unsafe presentation evidence path/size')
        data = base64.b64decode(encoded, validate=True)
        total += len(data)
        if len(data) > 4 * 1024**2 or total > 16 * 1024**2:
            raise ValueError('Presentation evidence exceeds its transport bound')
        expected = result.get('artifacts', {}).get(name, {})
        if name in encodings:
            import gzip
            import io
            size = expected.get('size')
            if type(size) is not int or not 0 < size <= 64 * 1024**2:
                raise ValueError('Invalid compressed client log size')
            with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:
                data = stream.read(size + 1)
        if expected.get('size') != len(data) or expected.get('sha256') != hashlib.sha256(data).hexdigest():
            raise ValueError('Presentation evidence bytes differ: ' + name)
        with (root / name).open('xb') as output:
            output.write(data)


def device_egl(run, profile, candidate, runtime_candidate, ssh_argv):
    return device_window(run, profile, candidate, runtime_candidate, ssh_argv, probe_kind='egl')


def device_surface(run, profile, candidate, runtime_candidate, ssh_argv):
    return device_window(run, profile, candidate, runtime_candidate, ssh_argv, probe_kind='surface')


def read_report(path):
    # A failed surface initialization leaves its exclusively reserved file empty.
    # Preserve that evidence and continue the independent lifecycle/log checks.
    try:
        report = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    return report if isinstance(report, dict) else {}


def reuse_engine_abi(run, profile, candidate):
    """Reuse a completed ABI gate for this frozen engine and its build SDK."""
    candidate = Path(candidate).resolve()
    build_source = read_report(candidate.parent / 'source.json')
    dependencies = [f'tools/handheld/src/{name}.py' for name in
                    ('build', 'elf', 'runner', 'cpu', 'common', 'main')]
    if not build_source.get('cross_image_id') or not isinstance(build_source.get('source_sha256'), dict):
        return False
    manifest_hash = sha256(candidate / 'build-info.json')
    cases = {'version': 0, 'usage': 2, 'missing': 3, 'format': 4}
    for previous in sorted((REPO / 'work/handheld').glob('*-abi-*'), reverse=True):
        if not previous.is_dir() or previous.is_symlink():
            continue
        request = read_report(previous / 'request.json')
        result = read_report(previous / 'result.json')
        report = read_report(previous / 'abi-results.json')
        source = read_report(previous / 'source.json')
        try:
            requested = request['argv'] == ['abi', '--candidate', str(candidate.relative_to(REPO))]
            same_profile = json.loads((previous / 'profile.json').read_text()) == profile
            same_source = (source['cross_image_id'] == build_source['cross_image_id'] and
                           all(source['source_sha256'][name] == build_source['source_sha256'][name] ==
                               sha256(REPO / name) for name in dependencies))
            results = report['results']
            good_cases = (len(results) == len(cases) and
                          {row['name'] for row in results} == set(cases) and
                          all(row['passed'] is True and row['exit_code'] == row['expected'] ==
                              cases[row['name']] for row in results))
            complete = (requested and same_profile and same_source and good_cases and
                        result['lane'] == 'abi' and result['passed'] is True and
                        result['errors'] == [] and report['errors'] == [] and
                        report['candidate_manifest_sha256'] == manifest_hash)
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if complete:
            write_json(run / 'abi-reuse.json', {
                'schema': 1, 'source_run': str(previous.relative_to(REPO)),
                'source_result_sha256': sha256(previous / 'result.json'),
                'source_abi_results_sha256': sha256(previous / 'abi-results.json'),
                'candidate_manifest_sha256': manifest_hash,
                'scope': 'Same frozen engine, profile, SDK, ABI implementation, and passing four-case target startup gate',
            })
            return True
    return False


def device_window(run, profile, candidate, runtime_candidate, ssh_argv, *, probe_kind):
    if probe_kind not in ('egl', 'surface'):
        raise ValueError('Unknown device presentation probe')
    return device_workload(run, profile, candidate, runtime_candidate, ssh_argv, workload=probe_kind)


def device_workload(run, profile, candidate, runtime_candidate, ssh_argv, *, workload, dataset=None, level=1, performance=None, exploratory_session=None):
    import deploy
    import device
    import egl
    import surface
    import build as engine
    from build import validate_candidate

    if workload not in ('egl', 'surface', 'game') or (workload == 'game') != (dataset is not None):
        raise ValueError('Unknown or incomplete device presentation workload')
    probe_kind = workload
    probe = engine if workload == 'game' else egl if workload == 'egl' else surface
    candidate = Path(candidate).resolve()
    kinds = ('handheld-engine-candidate', 'handheld-engine-squashfs-candidate') if workload == 'game' else (probe.KIND,)
    info = validate_candidate(candidate, profile, kinds=kinds)
    runtime_candidate, runtime_info = validate(runtime_candidate, profile)
    if workload == 'game' and performance is not None and 'planet_policy' in performance:
        validate_planet_policy(performance['planet_policy'])
        if PLANET_POLICY_CAPABILITY not in info.get('capabilities', []):
            return ['Planet policy requires a compatible game candidate; no device writes attempted']
    compressed = workload == 'game' and info.get('kind') == 'handheld-engine-squashfs-candidate'
    if compressed and performance is not None and any(performance.get(name) for name in ('suppress_tie_raster', 'suppress_tie_vertices', 'position_only_tie', 'clip_tie_depth', 'fixed_tie_mip', 'approx_tie_fog')):
        return ['Fixed-tie raster suppression currently requires an uncompressed game release; no device writes attempted']
    abi_candidate = candidate
    if compressed:
        if COMPRESSED_GAME_CAPABILITY not in runtime_info.get('capabilities', []):
            return ['Compressed game requires a runtime with owned image lifecycle support']
        origin = info.get('original_candidate')
        if not isinstance(origin, str):
            raise ValueError('Compressed game has no original candidate provenance')
        abi_candidate = (REPO / origin).resolve(strict=True)
        if not abi_candidate.is_relative_to(REPO / 'work/handheld'):
            raise ValueError('Compressed game origin must be an owned handheld candidate')
        original = json.loads((abi_candidate / 'build-info.json').read_text())
        if (original.get('kind') != 'handheld-engine-candidate' or original.get('profile_id') != profile['id']
                or original.get('files', {}).get('rerac.aarch64') != info.get('original_executable')
                or sha256(abi_candidate / 'build-info.json') != info.get('original_manifest_sha256')
                or info.get('image_entrypoint') != 'rerac.aarch64' or info.get('compression') != 'gzip'):
            raise ValueError('Compressed game origin or entrypoint differs from its frozen candidate')
    if workload == 'game' and REUSE_RELEASE_PROVENANCE_CAPABILITY not in runtime_info.get('capabilities', []):
        return ['Game input reuse requires a runtime with recorded-release reuse support; no device writes attempted']
    if performance is not None and performance.get('suppress_tie_raster') and FIXED_TIE_DIAGNOSTIC_CAPABILITY not in runtime_info.get('capabilities', []):
        return ['Fixed-tie raster suppression requires its private shader-overlay runtime; no device writes attempted']
    if performance is not None and performance.get('suppress_tie_vertices') and FIXED_TIE_VERTEX_DIAGNOSTIC_CAPABILITY not in runtime_info.get('capabilities', []):
        return ['Fixed-tie vertex suppression requires its private shader-overlay runtime; no device writes attempted']
    if performance is not None and performance.get('approx_tie_fog') and FIXED_TIE_FOG_DIAGNOSTIC_CAPABILITY not in runtime_info.get('capabilities', []):
        return ['Fixed-tie fog diagnostic requires its private shader-overlay runtime; no device writes attempted']
    if performance is not None and performance.get('position_only_tie') and FIXED_TIE_POSITION_DIAGNOSTIC_CAPABILITY not in runtime_info.get('capabilities', []):
        return ['Fixed-tie position diagnostic requires its private shader-overlay runtime; no device writes attempted']
    if performance is not None and performance.get('clip_tie_depth') and FIXED_TIE_CLIP_DEPTH_CAPABILITY not in runtime_info.get('capabilities', []):
        return ['Fixed-tie clip-depth diagnostic requires its private shader-overlay runtime; no device writes attempted']
    if performance is not None and performance.get('fixed_tie_mip') and FIXED_TIE_MIP_CAPABILITY not in runtime_info.get('capabilities', []):
        return ['Fixed-tie mip diagnostic requires its private shader-overlay runtime; no device writes attempted']
    if performance is not None and performance.get('prop_simplify') and PROP_SIMPLIFY_CAPABILITY not in runtime_info.get('capabilities', []):
        return ['Prop simplification requires a runtime with the optional library; no device writes attempted']
    if workload == 'game' and level == 6 and performance is not None and performance.get('prop_simplify') and 'nebula-prop-simplify-v1' not in info.get('capabilities', []):
        return ['Nebula prop simplification requires a supporting game candidate; no device writes attempted']
    if performance is not None and (performance.get('three_tick_budget') or performance.get('recover_frame_debt') or performance.get('recover_gentle') or performance.get('sparse_attach_palette') or performance.get('moby_translucent_prewarm')) and PERFORMANCE_DIAGNOSTICS_CAPABILITY not in runtime_info.get('capabilities', []):
        return ['Requested experimental option requires the client-capable runtime; no device writes attempted']
    if performance is not None and (performance.get('pipeline_trace') or performance.get('gl_shader_trace') or performance.get('moby_prewarm') or performance.get('async_pipelines')) and PERFORMANCE_DIAGNOSTICS_CAPABILITY not in runtime_info.get('capabilities', []):
        return ['Pipeline tracing/prewarm requires the diagnostic-capable runtime; no device writes attempted']
    if performance is not None and performance.get('pgo_training'):
        if PGO_TRAINING_CAPABILITY not in runtime_info.get('capabilities', []) or info.get('optimization', {}).get('pgo', {}).get('mode') != 'generate':
            return ['PGO training requires the instrumented game and tmpfs capture runtime; no device writes attempted']
    if performance is not None and (workload != 'game' or PERFORMANCE_CAPABILITY not in info.get('capabilities', []) or PERFORMANCE_CAPABILITY not in runtime_info.get('capabilities', [])):
        return ['Normal-clock performance requires rebuilt engine and runtime candidates; no writes attempted']
    if performance is not None and (performance.get('cpu_diagnostics') or performance.get('disable_water') or performance.get('disable_moby_metal') or performance.get('disable_actor_arrays') or performance.get('direct_present') or performance.get('whole_system_timings') or performance.get('minimal_detail') or performance.get('terrain_lod1') or performance.get('omit_shrubs') or performance.get('omit_sea') or performance.get('simple_sea') or performance.get('no_light') or performance.get('reuse_mesh_vertices') or performance.get('reuse_mesh_indices') or performance.get('reduce_distant_sparks') or performance.get('reduce_kalebo_traffic') or performance.get('fast_effects') or performance.get('dense_dynamic_palette') or performance.get('dense_dynamic_palette_auto') or performance.get('disable_gizmos') or performance.get('trim_postprocess') or performance.get('skip_hidden_hero_palette') or performance.get('large_retained_fx') or performance.get('sky_batch') or performance.get('audio') or performance.get('audio_linear') or performance.get('audio_profile') or performance.get('extract_profile') or performance.get('extract_single_thread') or performance.get('moby_prefetch') or performance.get('parallel_poses')) and PERFORMANCE_DIAGNOSTICS_CAPABILITY not in runtime_info.get('capabilities', []):
        return ['Typed CPU/water/metal diagnostics require a client-capable runtime; no writes attempted']
    if performance is not None and performance.get('disable_water') and engine.WATER_DISABLE_CAPABILITY not in info.get('capabilities', []):
        return ['Water-off performance requires the engine with conditional draw diagnostics; no writes attempted']
    if performance is not None and performance.get('dense_dynamic_palette') and 'dense-dynamic-palette-v1' not in info.get('capabilities', []):
        return ['Dense dynamic palette requires a supporting game candidate; no device writes attempted']
    if performance is not None and performance.get('dense_dynamic_palette_auto') and 'dense-dynamic-palette-auto-v1' not in info.get('capabilities', []):
        return ['Automatic dense dynamic palette requires a supporting game candidate; no device writes attempted']
    if performance is not None and performance.get('dense_dynamic_palette_variable') and 'dense-dynamic-palette-variable-v1' not in info.get('capabilities', []):
        return ['Class-sized dense dynamic palette requires a supporting game candidate; no device writes attempted']
    if performance is not None and performance.get('dense_dynamic_palette_variable_auto') and 'dense-dynamic-palette-variable-auto-v1' not in info.get('capabilities', []):
        return ['Automatic class-sized dynamic palette requires a supporting game candidate; no device writes attempted']
    game_features = (['rc-engine/vertex-data-textures'], ['rc-engine/vertex-data-textures', 'rc-engine/native-math'])
    if workload == 'game' and (info.get('features') not in game_features or 'global-egl-loader-v1' not in info.get('capabilities', []) or not {GAME_CAPABILITY, MEMORY_CAPABILITY, CLEANUP_CAPABILITY, MOUNT_NET_CAPABILITY}.issubset(runtime_info.get('capabilities', []))):
        return ['Game requires the texture renderer, global EGL, read-only capture and memory-capable runtime; no device writes attempted']
    if probe_kind == 'surface' and ('x11-selection-v1' not in info.get('capabilities', []) or not {X11_CAPABILITY, SURFACE_CAPABILITY}.issubset(runtime_info.get('capabilities', []))):
        return ['Device surface requires rebuilt X11-capable probe and runtime candidates']
    if SURFACE_CAPABILITY not in runtime_info.get('capabilities', []):
        return ['Device window requires a runtime with managed desktop shell support']
    if probe_kind == 'surface' and CLEANUP_CAPABILITY in runtime_info.get('capabilities', []) and 'global-egl-loader-v1' not in info.get('capabilities', []):
        return ['Cleanup runtime requires a rebuilt surface probe with the global EGL loader; no device writes attempted']
    host = os.environ.get('RC_HANDHELD_HOST', '192.0.2.11')
    known_hosts = REPO / 'work/handheld/access' / (hashlib.sha256(host.encode()).hexdigest()[:24] + '.known_hosts')
    if not known_hosts.is_file() or not known_hosts.stat().st_size:
        return ['Enroll and verify the device key before presentation execution']
    env = dict(os.environ)
    env['SSHPASS'] = env.pop('RC_HANDHELD_PASSWORD', 'root')
    if run_logged(ssh_argv(host, known_hosts, 'timeout 15 true'), run / 'connection.log', timeout=25, env=env):
        return ['Device SSH preflight failed; no upload or execution attempted']
    inspection = run / 'inspection'
    inspection.mkdir()
    errors = (device.platform(inspection, profile, ssh_argv, reuse_recorded_inputs=True)
              if workload == 'game' else device.platform(inspection, profile, ssh_argv))
    if errors:
        return errors
    observed = json.loads((inspection / 'platform.json').read_text())['platform']
    if observed.get('namespace_probe', {}).get('receipt', {}).get('mode') == 'mount-net' and MOUNT_NET_CAPABILITY not in runtime_info.get('capabilities', []):
        return ['Device kernel requires a rebuilt mount/network lifecycle runtime; no upload or execution attempted']
    foreground = [value for value in observed.get('foreground', {}).values() if value.get('exists')]
    if not foreground or any(value.get('error') or value.get('value', '').strip() != 'muxfrontend' for value in foreground) or observed.get('device_mode', {}).get('value', '').strip() != '0':
        return ['Device must have the idle stock frontend on its built-in display; no upload or execution attempted']
    abi = run / 'abi'
    abi.mkdir()
    errors = [] if workload == 'game' and reuse_engine_abi(abi, profile, abi_candidate) else probe.abi(abi, profile, abi_candidate)
    if errors:
        return errors
    deployed = {}
    stem, nonce = run.name.rsplit('-', 1)
    application = 'game' if workload == 'game' else 'probe'
    for label, stage in [(application, candidate), ('runtime', runtime_candidate)]:
        upload = run / (label + ('-release' if workload == 'game' else '-upload'))
        upload.mkdir()
        if workload == 'game':
            # Publication already installed these immutable candidates. Reuse
            # their recorded receipts without rehashing their payloads.
            files = deploy.candidate_files(stage, profile)
            identifier = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
            write_json(upload / 'deployment.json', {'schema': 1, 'files': files, 'release_id': identifier, 'device_path': '/mnt/sdcard/rerac/lab/releases/sha256-' + identifier, 'scope': 'Previously published SD2 release; recorded manifest reused without payload rehash. No archive transfer in this lane.'})
        else:
            errors = deploy.candidate(upload, profile, stage, ssh_argv, run_id=stem + '-' + label + '-upload-' + nonce)
            if errors:
                return errors
        deployed[label] = json.loads((upload / 'deployment.json').read_text())
    pin = profile['pins']['device_inventory']
    if sha256(REPO / pin['path']) != pin['sha256']:
        raise ValueError('Device inventory pin changed')
    inventory = json.loads((REPO / pin['path']).read_text())
    files = {row['path']: row for row in inventory['files']}
    inputs = {'image': '/mnt/mmc/MUOS/PortMaster/libs/weston_pkg_0.2.squashfs', 'module': '/mnt/mmc/MUOS/PortMaster/mod_muOS.txt', 'egl': '/usr/lib/libEGL.so.1', 'sdl': '/usr/lib/libSDL2-2.0.so.0'}
    if any(path not in files for path in inputs.values()):
        raise ValueError('Pinned inventory lacks an exact presentation OS input')
    from tree import lookup_guest
    runtime_index = json.loads((REPO / profile['pins']['runtime_rootfs']['path']).read_text())
    frontend = lookup_guest(runtime_index['entries'], '/opt/muos/frontend/muxfrontend')
    if not frontend or frontend.get('kind') != 'file':
        raise ValueError('Pinned firmware has no expected frontend executable')
    request = {'run_id': run.name, 'host_evidence': str(run), 'identity': profile['identity'], 'runtime_files': inventory['files'], application + '_files': deployed[application]['files'], application + '_release_id': deployed[application]['release_id'], 'runtime_files_manifest': deployed['runtime']['files'], 'runtime_release_id': deployed['runtime']['release_id'], 'frontend_sha256': frontend['sha256'], 'source_revision': json.loads((run / 'source.json').read_text())['revision'], **inputs}
    if workload == 'game':
        request['reuse_recorded_inputs'] = True
    request.update({'workload_kind': 'game', 'dataset': dataset, 'level': level} if workload == 'game' else {'probe_kind': probe_kind})
    if performance is not None:
        request['performance'] = performance
    if exploratory_session is not None:
        if workload != 'game':
            raise ValueError('Dataset metadata reuse requires a game workload')
        request['exploratory_session'] = exploratory_session
    import muos_app
    request['native_handoff'] = muos_app.firmware_files(profile)
    device_path = '/mnt/sdcard/rerac/lab/runs/' + run.name
    write_json(run / 'device-request.json', {**request, 'host': host, 'device_path': device_path, 'known_hosts_sha256': sha256(known_hosts)})
    folder = Path(__file__).parent
    script = "import json\nhelpers={'__name__':'presentation_helpers'}\ncollector={'__name__':'presentation_collector'}\nreleases={'__name__':'presentation_releases'}\ninspector={'__name__':'presentation_inspector'}\n"
    for namespace, path in [('helpers', folder / 'device_run.py'), ('collector', folder / 'collect.py'), ('releases', folder / 'deploy_run.py'), ('inspector', REPO / 'tools/handheld/probes/platform.py')]:
        script += f"exec(compile({path.read_text()!r},{path.name!r},'exec'),{namespace})\n"
    if workload == 'game':
        script += 'import sys,types\nmodule=types.ModuleType("deploy_run");sys.modules["deploy_run"]=module\nmodule.__dict__.update(releases)\ndatasets={}\n'
        script += f"exec(compile({(folder / 'fixture_run.py').read_text()!r},'fixture_run.py','exec'),datasets)\n"
        if exploratory_session is not None:
            script += "session_module=types.ModuleType('benchmark_session');sys.modules['benchmark_session']=session_module\n"
            script += f"exec(compile({(folder / 'benchmark_session.py').read_text()!r},'benchmark_session.py','exec'),session_module.__dict__)\n"
    script += "native_app={'__name__':'native_app_helpers'}\n"
    script += f"exec(compile({(folder / 'muos_app_run.py').read_text()!r},'muos_app_run.py','exec'),native_app)\n"
    script += (folder / 'presentation_run.py').read_text()
    script += f"\nprint(json.dumps(execute(json.loads({json.dumps(request)!r}),collector['collect'],helpers,releases,inspector['foreground_state']{',datasets' if workload == 'game' else ''}),sort_keys=True))\n"
    path = run / 'device-script.py'
    with path.open('x') as output:
        output.write(script)
    transport_start = time.monotonic()
    with path.open('rb') as stdin, (run / 'ssh.log').open('xb') as stderr, (run / 'device-result.json').open('xb') as stdout:
        deadline = 900 + (performance['seconds'] if performance is not None else 0) if workload == 'game' else 180
        argv = ssh_argv(host, known_hosts, 'timeout ' + str(deadline) + ' python3 -B -', bulk=workload == 'game')
        if workload == 'game':
            # Keep the established target timeout and host deadline. An early
            # SSH liveness cutoff has aborted healthy long prelaunch checks on
            # the handheld's intermittent Wi-Fi before any game could start.
            argv = ['ServerAliveInterval=0' if value.startswith('ServerAliveInterval=') else value for value in argv]
        child = subprocess.Popen(argv, stdin=stdin, stdout=stdout, stderr=stderr, env=env, start_new_session=True)
        try:
            status = child.wait(timeout=deadline + 15)
        except BaseException:
            stop_group(child)
            raise
    transport_seconds = time.monotonic() - transport_start
    transport_report = {'ssh_wall_seconds': transport_seconds, 'status': status}
    if status:
        write_json(run / 'transport-timings.json', transport_report)
        return [f'Device presentation transport failed ({status}); inspect the declared SD2 run and SSH log']
    if (run / 'device-result.json').stat().st_size > 32 * 1024**2:
        write_json(run / 'transport-timings.json', transport_report)
        return ['Device presentation response exceeds its bound']
    result = json.loads((run / 'device-result.json').read_text())
    if isinstance(result.get('timings'), dict) and isinstance(result['timings'].get('execute_seconds'), (int, float)):
        transport_report.update({
            'remote_execute_seconds': result['timings']['execute_seconds'],
            'remote_post_launch_evidence_seconds': result['timings'].get('post_launch_evidence_seconds'),
            'ssh_setup_transfer_and_result_seconds': transport_seconds - result['timings']['execute_seconds'],
        })
    write_json(run / 'transport-timings.json', transport_report)
    if result.get('device_path') != device_path:
        return ['Presentation evidence names a different device run']
    output = run / 'device'
    receive_artifacts(output, result)
    errors = check_runtime_result(output)
    errors += muos_app.check_handoff(output)
    if workload == 'game':
        import game_device
        game_caps = info.get('capabilities', [])
        legacy_variable_off = ('dense-dynamic-palette-variable-v1' in game_caps and
                               'dense-dynamic-palette-variable-auto-v1' not in game_caps)
        errors += game_device.check_capture(run, output, dataset, level, performance=performance,
                                            exploratory_session=exploratory_session, legacy_variable_off=legacy_variable_off)
        if result.get('passed') is not True or result.get('exit_code') != 0 or result.get('error') is not None:
            errors.append('Device full-game runtime did not pass')
        write_json(run / 'game-scope.json', {'passed': not errors, 'errors': errors, 'exploratory': exploratory_session is not None,
            'post_run_inventory': 'not repeated; controller cleanup receipts retained',
            'scope': 'Physical scene benchmark using prior dataset provenance without rechecking game data; not whole-game, audio or package acceptance' if exploratory_session is not None else 'Actual ARM/Mali Rust game and frame-180 window capture under a 600-MiB worker cgroup; visual review required separately; not full-stack 650-MiB PSS/GPU, controls/audio, performance or package acceptance'})
        return errors
    report = read_report(output / (probe_kind + '-report.json'))
    if probe_kind == 'egl':
        errors += egl.check_report(report) + egl.readback(output)
        hardware = 'Mali-G31' in report.get('renderer', '') and 'ARM' in report.get('gl_vendor', '')
    else:
        errors += surface.check_report(report, window_system='X11') + surface.readbacks(output)
        hardware = 'Mali-G31' in report.get('adapter', '')
    command = read_report(output / 'server-command.json')
    if command.get('shell') != 'desktop' or '--shell=desktop-shell.so' not in command.get('argv', []):
        errors.append('Device window did not use the tested managed desktop shell')
    if not hardware:
        errors.append('Window probe did not use the pinned physical Mali-G31 driver')
    client_log = output / 'client.log'
    if not client_log.is_file() or probe.MARKER not in client_log.read_text(errors='replace'):
        errors.append('Missing window probe success marker after graphics teardown')
    from bridge import audit_logs
    server_logs = audit_logs(output, owned_root=device_path)
    client_logs = egl.audit_logs(output)
    write_json(run / 'log-audit.json', {'server': server_logs, 'client': client_logs})
    if server_logs['fatal_lines'] or client_logs['error_lines']:
        errors.append('Device presentation logs contain unexpected errors')
    if result.get('passed') is not True or result.get('exit_code') != 0 or result.get('error') is not None:
        errors.append('Device window runtime/probe did not pass')
    scope = ('Actual requested EGL window, swaps and back-buffer pixels through the hardware driver' if probe_kind == 'egl' else 'Actual X11 winit/wgpu GLES surface, 48 FIFO presents, two resizes and three exact offscreen upload/readbacks through the hardware driver')
    write_json(run / 'presentation-scope.json', {'passed': not errors, 'errors': errors, 'probe_kind': probe_kind, 'scope': scope + '; physical scanout/capture, input/audio, Bevy/game remain separate gates'})
    return errors
