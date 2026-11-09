#!/usr/bin/env python3
"""Prepare a device benchmark from a previous run's actual settings.

Prints JSON for the caller; optionally launches in the device lab container.
It does not inspect game data.
The caller explicitly selects the game and runtime candidates, while the old
run supplies the command and its resolved, environment-controlled options.
"""

import argparse
import json
import os
import re
import subprocess
from pathlib import Path


ENV_OPTIONS = {
    'audio': 'RERAC_HANDHELD_AUDIO',
    'audio_linear': 'RERAC_HANDHELD_AUDIO_LINEAR',
    'audio_profile': 'RERAC_HANDHELD_AUDIO_PROFILE',
    'audio_async': 'RERAC_HANDHELD_AUDIO_ASYNC',
    'audio_async_profile': 'RERAC_HANDHELD_AUDIO_ASYNC_PROFILE',
    'extract_profile': 'RERAC_HANDHELD_EXTRACT_PROFILE',
    'extract_single_thread': 'RERAC_HANDHELD_EXTRACT_SINGLE_THREAD',
    'moby_prefetch': 'RERAC_HANDHELD_MOBY_PREFETCH',
    'parallel_poses': 'RERAC_HANDHELD_PARALLEL_POSES',
    'pipeline_trace': 'RERAC_HANDHELD_PIPELINE_TRACE',
    'gl_shader_trace': 'RERAC_HANDHELD_GL_SHADER_TRACE',
    'moby_prewarm': 'RERAC_HANDHELD_MOBY_PREWARM',
    'moby_fade_prewarm': 'RERAC_HANDHELD_MOBY_FADE_PREWARM',
    'moby_translucent_prewarm': 'RERAC_HANDHELD_MOBY_TRANSLUCENT_PREWARM',
    'moby_ordinary_prewarm': 'RERAC_HANDHELD_MOBY_ORDINARY_PREWARM',
    'sparse_attach_palette': 'RERAC_HANDHELD_SPARSE_ATTACH_PALETTE',
    'three_tick_budget': 'RERAC_HANDHELD_THREE_TICK_BUDGET',
    'recover_frame_debt': 'RERAC_HANDHELD_RECOVER_FRAME_DEBT',
    'recover_gentle': 'RERAC_HANDHELD_RECOVER_GENTLE',
    'seed_umbris_bolt_parts': 'RERAC_HANDHELD_SEED_UMBRIS_BOLT_PARTS',
    'defer_late_pipeline_trims': 'RERAC_HANDHELD_DEFER_LATE_PIPELINE_TRIMS',
    'async_pipelines': 'RERAC_HANDHELD_ASYNC_PIPELINES',
    'pgo_training': 'RERAC_HANDHELD_PGO_TRAINING',
    'direct_present': 'RERAC_HANDHELD_DIRECT_PRESENT',
    'disable_moby_metal': 'RERAC_HANDHELD_DISABLE_MOBY_METAL',
    'disable_actor_arrays': 'RERAC_HANDHELD_DISABLE_ACTOR_ARRAYS',
    'minimal_detail': 'RERAC_HANDHELD_MINIMAL_DETAIL',
    'terrain_lod1': 'RERAC_HANDHELD_TERRAIN_LOD1',
    'omit_shrubs': 'RERAC_HANDHELD_OMIT_SHRUBS',
    'omit_ties': 'RERAC_HANDHELD_OMIT_TIES',
    'suppress_tie_raster': 'RERAC_HANDHELD_SUPPRESS_TIE_RASTER',
    'suppress_tie_vertices': 'RERAC_HANDHELD_SUPPRESS_TIE_VERTICES',
    'position_only_tie': 'RERAC_HANDHELD_POSITION_ONLY_TIE',
    'clip_tie_depth': 'RERAC_HANDHELD_CLIP_TIE_DEPTH',
    'fixed_tie_mip': 'RERAC_HANDHELD_FIXED_TIE_MIP',
    'approx_tie_fog': 'RERAC_HANDHELD_APPROX_TIE_FOG',
    'omit_sea': 'RERAC_HANDHELD_OMIT_SEA',
    'simple_sea': 'RERAC_HANDHELD_SIMPLE_SEA',
    'no_light': 'RERAC_HANDHELD_NO_LIGHT',
    'reuse_mesh_vertices': 'RERAC_HANDHELD_REUSE_MESH_VERTICES',
    'reuse_mesh_indices': 'RERAC_HANDHELD_REUSE_MESH_INDICES',
    'reduce_distant_sparks': 'RERAC_HANDHELD_REDUCE_DISTANT_SPARKS',
    'reduce_kalebo_traffic': 'RERAC_HANDHELD_REDUCE_KALEBO_TRAFFIC',
    'fast_effects': 'RERAC_HANDHELD_FAST_EFFECTS',
    'spatial_moby_palette': 'RERAC_HANDHELD_SPATIAL_MOBY_PALETTE',
    'dense_dynamic_palette': 'RERAC_HANDHELD_DENSE_DYNAMIC_PALETTE',
    'dense_dynamic_palette_variable': 'RERAC_HANDHELD_DENSE_DYNAMIC_VARIABLE',
    'disable_gizmos': 'RERAC_HANDHELD_DISABLE_GIZMOS',
    'trim_postprocess': 'RERAC_HANDHELD_TRIM_POSTPROCESS',
    'trim_scene_plugins': 'RERAC_HANDHELD_TRIM_SCENE_PLUGINS',
    'trim_unused_text': 'RERAC_HANDHELD_TRIM_UNUSED_TEXT',
    'tie_cap_200': 'RERAC_HANDHELD_TIE_CAP_200',
    'tie_cap_120': 'RERAC_HANDHELD_TIE_CAP_120',
    'tie_cap_100': 'RERAC_HANDHELD_TIE_CAP_100',
    'tie_cap_160': 'RERAC_HANDHELD_TIE_CAP_160',
    'tie_cap_planets': 'RERAC_HANDHELD_TIE_CAP_PLANETS',
    'kalebo_selective_prop_cap': 'RERAC_HANDHELD_KALEBO_SELECTIVE_PROP_CAP',
    'grid_height_uniform': 'RERAC_HANDHELD_GRID_HEIGHT_UNIFORM',
    'world_index_relevant_keys': 'RERAC_HANDHELD_WORLD_INDEX_RELEVANT_KEYS',
    'fresh_world_indices': 'RERAC_HANDHELD_FRESH_WORLD_INDICES',
    'mesh_slab_shared': 'RERAC_HANDHELD_MESH_SLAB_SHARED',
    'fixed_prop_u16_indices': 'RERAC_HANDHELD_FIXED_PROP_U16_INDICES',
    'terrain_u16': 'RERAC_HANDHELD_TERRAIN_U16',
    'packed_tfrag': 'RERAC_HANDHELD_PACKED_TFRAG',
    'prop_simplify': 'RERAC_HANDHELD_PROP_SIMPLIFY',
    'prop_simplify_split_groups': 'RERAC_HANDHELD_PROP_SIMPLIFY_SPLIT_GROUPS',
    'tie_guarded_hold': 'RERAC_HANDHELD_TIE_GUARDED_HOLD',
    'world_lod_motion_hold': 'RERAC_HANDHELD_WORLD_LOD_MOTION_HOLD',
    'sea_skip_pool_l2': 'RERAC_HANDHELD_SEA_SKIP_POOL_L2',
    'ocean_hold': 'RERAC_HANDHELD_OCEAN_HOLD',
    'pool_motion_bank': 'RERAC_HANDHELD_POOL_MOTION_BANK',
    'skip_hidden_hero_palette': 'RERAC_HANDHELD_SKIP_HIDDEN_HERO_PALETTE',
    'large_retained_fx': 'RERAC_HANDHELD_LARGE_RETAINED_FX',
    'sky_batch': 'RERAC_HANDHELD_SKY_BATCH',
    'whole_system_timings': 'RERAC_HANDHELD_WHOLE_SYSTEM_TIMINGS',
}
ARGV_OPTIONS = {'aa', 'shadows', 'threads', 'height', 'seconds', 'disable_water', 'cpu_diagnostics', 'play_script', 'planet_policy'}


def validate_planet_policy(policy):
    if (not isinstance(policy, dict) or set(policy) != {'schema', 'lod1', 'terrain_u16', 'prop_u16'}
            or type(policy['schema']) is not int or policy['schema'] != 1
            or any(type(policy[name]) is not int or not 0 <= policy[name] <= 0x7ffff
                   for name in ('lod1', 'terrain_u16', 'prop_u16'))
            or policy['terrain_u16'] & ~policy['lod1']):
        raise ValueError('Invalid versioned planet performance policy')
    return dict(policy)


def replace_value(argv, option, value):
    positions = [i for i, arg in enumerate(argv) if arg == option]
    if len(positions) != 1 or positions[0] + 1 >= len(argv):
        raise ValueError(f'Expected exactly one {option} value in baseline command')
    argv[positions[0] + 1] = str(value)


def prepare(baseline, candidate, runtime_candidate, *, level=None, seconds=None, height=None, enable=(), disable=(), unset=(), play_script=None, use_runtime_policy=False):
    baseline = Path(baseline)
    request = json.loads((baseline / 'request.json').read_text())
    result = json.loads((baseline / 'performance-result.json').read_text())
    argv = list(request['argv'])
    if not argv or argv[0] != 'device-game':
        raise ValueError('Baseline is not a device-game benchmark')
    settings = dict(result['requested'])
    recorded_variable_auto = settings.pop('dense_dynamic_palette_variable_auto', False)
    if type(recorded_variable_auto) is not bool or (recorded_variable_auto and 'dense_dynamic_palette_variable' in settings):
        raise ValueError('Invalid recorded class-sized dense palette policy')
    recorded_dense_auto = settings.pop('dense_dynamic_palette_auto', False)
    if type(recorded_dense_auto) is not bool or (recorded_dense_auto and 'dense_dynamic_palette' in settings):
        raise ValueError('Invalid recorded dense palette policy')
    # Older receipts predate the dense-palette preset. Preserve their actual
    # OFF behavior, while retaining per-level auto for newer auto receipts.
    if 'dense_dynamic_palette' not in settings:
        command_path = baseline / 'device/client-command.json'
        environment = {}
        if command_path.is_file():
            environment = json.loads(command_path.read_text()).get('environment')
            if not isinstance(environment, dict):
                raise ValueError('Baseline dense palette environment is malformed')
        value = environment.get('RC_DENSE_DYNAMIC_PALETTE_SCREEN')
        if value not in (None, '0', '1'):
            raise ValueError('Baseline dense palette switch is invalid')
        log_path = baseline / 'device/client.log'
        automatic = recorded_dense_auto or (value is None and log_path.is_file() and
                     'dense dynamic palette automatic policy: level ' in log_path.read_text(errors='replace'))
        if not automatic:
            settings['dense_dynamic_palette'] = value == '1'
    # Preserve old fixed-block requests, while allowing a recorded automatic
    # policy to follow later level transitions rather than pinning one level.
    if 'dense_dynamic_palette_variable' not in settings:
        command_path = baseline / 'device/client-command.json'
        environment = {}
        if command_path.is_file():
            environment = json.loads(command_path.read_text()).get('environment')
            if not isinstance(environment, dict):
                raise ValueError('Baseline class-sized palette environment is malformed')
        value = environment.get('RC_DENSE_DYNAMIC_VARIABLE_SCREEN')
        if value not in (None, '0', '1'):
            raise ValueError('Baseline class-sized palette switch is invalid')
        log_path = baseline / 'device/client.log'
        automatic = recorded_variable_auto or (value is None and log_path.is_file() and
                    'class-sized dynamic palette automatic policy: level ' in log_path.read_text(errors='replace'))
        if not automatic:
            settings['dense_dynamic_palette_variable'] = value == '1'
    # Older receipts predate the spatial-palette option. Preserve the actual
    # launched setting when replaying them; callers can explicitly unset it
    # to adopt the current preset. This reads only recorded launch evidence.
    if 'spatial_moby_palette' not in settings:
        command_path = baseline / 'device/client-command.json'
        if command_path.is_file():
            command = json.loads(command_path.read_text())
            environment = command.get('environment')
            if not isinstance(environment, dict):
                raise ValueError('Baseline client environment is malformed')
            value = environment.get('RC_SPATIAL_MOBY_PALETTE')
            if value not in (None, '0', '1'):
                raise ValueError('Baseline spatial palette switch is invalid')
            log_path = baseline / 'device/client.log'
            activated = (log_path.is_file() and
                         'experimental: spatial placed-moby palette layout active' in log_path.read_text(errors='replace'))
            enabled = value == '1' or activated
            level_positions = [i for i, arg in enumerate(argv) if arg == '--level']
            if len(level_positions) != 1 or level_positions[0] + 1 >= len(argv):
                raise ValueError('Baseline needs exactly one level for spatial palette replay')
            initial_level = argv[level_positions[0] + 1]
            # A preset launched on another planet uses a global enable flag
            # so a later transition to Gaspar works. Preserve that as auto:
            # an explicit ON is intentionally restricted to Gaspar starts.
            if not (enabled and str(initial_level) != '9' and settings.get('tie_cap_planets') is True):
                settings['spatial_moby_palette'] = enabled
    unknown = set(settings) - set(ENV_OPTIONS) - ARGV_OPTIONS
    if unknown:
        raise ValueError(f'Unsupported baseline settings: {sorted(unknown)}')
    for name in ENV_OPTIONS:
        if name in settings and type(settings[name]) is not bool:
            raise ValueError(f'Expected boolean setting: {name}')
    if (set(enable) & set(disable) or set(enable) & set(unset) or set(disable) & set(unset)
            or (set(enable) | set(disable) | set(unset)) - set(ENV_OPTIONS)):
        raise ValueError('Options must be known and cannot have conflicting overrides')
    for name in unset:
        settings.pop(name, None)
    for name in enable:
        settings[name] = True
    for name in disable:
        settings[name] = False
    if use_runtime_policy and not settings.get('tie_cap_planets'):
        raise ValueError('Runtime planet policy requires the planet performance preset')
    if not settings.get('tie_cap_planets') or use_runtime_policy:
        settings.pop('planet_policy', None)
    if settings.get('tie_cap_planets') and use_runtime_policy:
        runtime_info = Path(runtime_candidate) / 'build-info.json'
        if not runtime_info.is_file():
            raise ValueError('Selected runtime has no planet policy metadata')
        policy = json.loads(runtime_info.read_text()).get('planet_policy')
        if policy is None:
            raise ValueError('Selected runtime has no planet policy metadata')
        settings['planet_policy'] = validate_planet_policy(policy)
    if 'planet_policy' in settings:
        settings['planet_policy'] = validate_planet_policy(settings['planet_policy'])
    if any(settings.get(k) for k in ('audio_linear', 'audio_profile', 'audio_async', 'audio_async_profile')) and settings.get('audio') is not True:
        raise ValueError('Audio options require enabled game audio')
    if settings.get('mesh_slab_shared') and settings.get('fresh_world_indices') is not True:
        raise ValueError('Shared mesh slabs require explicit fresh world indices')
    if settings.get('recover_gentle') and settings.get('audio') is not True:
        raise ValueError('Gradual recovery requires enabled game audio')
    if settings.get('recover_gentle') and settings.get('recover_frame_debt'):
        raise ValueError('Choose only one frame-debt recovery policy')
    if settings.get('dense_dynamic_palette_variable') and settings.get('dense_dynamic_palette') is not True:
        raise ValueError('Class-sized dynamic palette requires explicit dense palette ON')
    if sum(bool(settings.get(name)) for name in ('tie_cap_100', 'tie_cap_120', 'tie_cap_160', 'tie_cap_200', 'tie_cap_planets')) > 1:
        raise ValueError('Choose only one static-prop distance cap')
    if sum(bool(settings.get(name)) for name in ('suppress_tie_raster', 'suppress_tie_vertices', 'position_only_tie', 'clip_tie_depth', 'fixed_tie_mip', 'approx_tie_fog')) > 1:
        raise ValueError('Choose only one fixed-tie diagnostic')
    if settings.get('kalebo_selective_prop_cap'):
        positions = [i for i, arg in enumerate(argv) if arg == '--level']
        if not settings.get('tie_cap_200') or len(positions) != 1 or positions[0] + 1 >= len(argv):
            raise ValueError('Selective prop cap requires cap200 and an explicit Kalebo level')
        target_level = level if level is not None else argv[positions[0] + 1]
        if str(target_level) != '16':
            raise ValueError('Selective prop cap is available only on Kalebo')
    if settings.get('fixed_prop_u16_indices'):
        positions = [i for i, arg in enumerate(argv) if arg == '--level']
        if len(positions) != 1 or positions[0] + 1 >= len(argv):
            raise ValueError('Fixed prop u16 indices require an explicit level')
        target_level = level if level is not None else argv[positions[0] + 1]
        if str(target_level) not in tuple(map(str, range(19))):
            raise ValueError('Fixed prop u16 index screen requires a valid game level')
    if settings.get('terrain_u16'):
        positions = [i for i, arg in enumerate(argv) if arg == '--level']
        if (settings.get('terrain_lod1') is not True or len(positions) != 1
                or positions[0] + 1 >= len(argv)):
            raise ValueError('Terrain u16 requires a valid level and explicit terrain LOD1')
        target_level = level if level is not None else argv[positions[0] + 1]
        if str(target_level) not in tuple(map(str, range(19))):
            raise ValueError('Terrain u16 index screen requires a valid game level')
    if settings.get('prop_simplify'):
        positions = [i for i, arg in enumerate(argv) if arg == '--level']
        if len(positions) != 1 or positions[0] + 1 >= len(argv) or settings.get('omit_ties'):
            raise ValueError('Prop simplification requires an explicit Nebula, Gaspar, Quartu or Kalebo level with props enabled')
        target_level = level if level is not None else argv[positions[0] + 1]
        if str(target_level) not in ('6', '9', '15', '16'):
            raise ValueError('Experimental prop simplification is limited to Nebula, Gaspar, Quartu and Kalebo')
    if settings.get('packed_tfrag'):
        positions = [i for i, arg in enumerate(argv) if arg == '--level']
        if len(positions) != 1 or positions[0] + 1 >= len(argv):
            raise ValueError('Packed terrain requires an explicit Quartu level')
        target_level = level if level is not None else argv[positions[0] + 1]
        if str(target_level) != '15':
            raise ValueError('Packed terrain screen is limited to Quartu')
    if settings.get('spatial_moby_palette'):
        positions = [i for i, arg in enumerate(argv) if arg == '--level']
        if (len(positions) != 1 or positions[0] + 1 >= len(argv)
                or str(level if level is not None else argv[positions[0] + 1]) != '9'):
            raise ValueError('Spatial placed-moby palette screen is limited to Gaspar')
    if settings.get('prop_simplify_split_groups') and not settings.get('prop_simplify'):
        raise ValueError('Split prop groups require experimental prop simplification')
    if settings.get('audio_async_profile') and not settings.get('audio_async'):
        raise ValueError('Audio worker profiling requires the audio worker')
    if settings.get('moby_fade_prewarm') and not settings.get('moby_prewarm'):
        raise ValueError('Moby fade prewarm requires the existing moby prewarm')
    if settings.get('moby_translucent_prewarm') and not (settings.get('moby_prewarm') and settings.get('moby_fade_prewarm')):
        raise ValueError('Moby translucent prewarm requires both existing moby prewarm options')
    if settings.get('moby_translucent_prewarm'):
        positions = [i for i, arg in enumerate(argv) if arg == '--level']
        if len(positions) != 1 or positions[0] + 1 >= len(argv):
            raise ValueError('Moby translucent prewarm requires an explicit Batalia, Pokitaru, Quartu or Kalebo level')
        target_level = level if level is not None else argv[positions[0] + 1]
        if str(target_level) not in ('8', '11', '15', '16'):
            raise ValueError('Moby translucent prewarm is available only on Batalia, Pokitaru, Quartu or Kalebo')
    if settings.get('moby_ordinary_prewarm'):
        positions = [i for i, arg in enumerate(argv) if arg == '--level']
        if (len(positions) != 1 or positions[0] + 1 >= len(argv)
                or str(level if level is not None else argv[positions[0] + 1]) != '15'
                or not settings.get('moby_translucent_prewarm')):
            raise ValueError('Ordinary moby prewarm requires Quartu and translucent prewarm')
    for path, name in ((candidate, 'game'), (runtime_candidate, 'runtime')):
        if not Path(path).is_dir():
            raise ValueError(f'Selected {name} candidate directory does not exist: {path}')
    replace_value(argv, '--candidate', candidate)
    replace_value(argv, '--runtime-candidate', runtime_candidate)
    if level is not None:
        replace_value(argv, '--level', level)
    if seconds is not None:
        replace_value(argv, '--performance-seconds', seconds)
        settings['seconds'] = seconds
    if height is not None:
        if type(height) is not int or height not in (480, 416, 360, 300, 240, 192, 160):
            raise ValueError('Unsupported render height')
        replace_value(argv, '--render-height', height)
        settings['height'] = height
    if play_script is not None:
        if play_script:
            settings['play_script'] = play_script
        else:
            settings.pop('play_script', None)
    script = settings.get('play_script', '')
    if not isinstance(script, str) or script and not re.fullmatch(r'[A-Za-z0-9+.,: -]{1,1024}', script):
        raise ValueError('Invalid bounded play script')
    # Set absent options to zero too, so an inherited shell environment cannot
    # silently add a different workload to the comparison.
    env = {var: '1' if settings.get(name, False) else '0' for name, var in ENV_OPTIONS.items()}
    if settings.get('tie_cap_planets'):
        for name in ('moby_prewarm', 'moby_fade_prewarm', 'moby_translucent_prewarm', 'moby_ordinary_prewarm', 'spatial_moby_palette', 'dense_dynamic_palette', 'grid_height_uniform', 'world_index_relevant_keys', 'fresh_world_indices', 'fixed_prop_u16_indices', 'terrain_lod1', 'terrain_u16', 'prop_simplify', 'tie_guarded_hold', 'parallel_poses'):
            if name not in settings:
                env[ENV_OPTIONS[name]] = 'auto'
        if env[ENV_OPTIONS['dense_dynamic_palette']] == 'auto':
            settings['dense_dynamic_palette_auto'] = True
        if 'dense_dynamic_palette_variable' not in settings and settings.get('dense_dynamic_palette') is not False:
            env[ENV_OPTIONS['dense_dynamic_palette_variable']] = 'auto'
            settings['dense_dynamic_palette_variable_auto'] = True
    env['RERAC_HANDHELD_PLAY_SCRIPT'] = script
    env['RERAC_HANDHELD_PLANET_POLICY'] = (json.dumps(settings['planet_policy'], separators=(',', ':'))
        if 'planet_policy' in settings else 'legacy' if settings.get('tie_cap_planets') else 'auto')
    return {'argv': argv, 'environment': env, 'expected_requested': settings}


def device_container_command(plan, inherited):
    """Execute a prepared device run in the container with the target runtime.

    Benchmark options are explicit. SSH context is forwarded only by variable
    name, so credentials are not embedded in argv or the printed plan.
    """
    if not inherited.get('RC_HANDHELD_HOST'):
        raise ValueError('Set RC_HANDHELD_HOST to the enrolled handheld address')
    command = ['podman', 'exec', '--workdir', '/workspace/rerac']
    for name, value in plan['environment'].items():
        command.extend(['--env', f'{name}={value}'])
    for name in ('RC_HANDHELD_HOST', 'RC_HANDHELD_PASSWORD', 'RERAC_HANDHELD_IMAGE_ID'):
        if name in inherited:
            command.extend(['--env', name])
    return [*command, 'rerac-handheld-device', 'cargo', 'xtask', 'test-handheld', *plan['argv']]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', help='Prior device-game run directory')
    parser.add_argument('--candidate', required=True, help='Explicit game candidate directory')
    parser.add_argument('--runtime-candidate', required=True, help='Explicit runtime candidate directory')
    parser.add_argument('--level', type=int)
    parser.add_argument('--seconds', type=int)
    parser.add_argument('--height', type=int, help='Override the saved render height')
    parser.add_argument('--play-script', help='Bounded scripted controls for a moving-scene benchmark; empty clears a prior script')
    parser.add_argument('--use-runtime-policy', action='store_true', help='Use the selected runtime policy instead of the baseline snapshot')
    parser.add_argument('--enable', action='append', default=[], choices=ENV_OPTIONS)
    parser.add_argument('--disable', action='append', default=[], choices=ENV_OPTIONS)
    parser.add_argument('--unset', action='append', default=[], choices=ENV_OPTIONS,
                        help='Remove an inherited setting so the preset can choose it')
    parser.add_argument('--run', action='store_true', help='Launch the prepared benchmark in rerac-handheld-device')
    args = parser.parse_args()
    try:
        result = prepare(args.baseline, args.candidate, args.runtime_candidate, level=args.level,
                         seconds=args.seconds, height=args.height, enable=args.enable, disable=args.disable, unset=args.unset, play_script=args.play_script,
                         use_runtime_policy=args.use_runtime_policy)
        command = device_container_command(result, os.environ) if args.run else None
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2), flush=True)
    if command is not None:
        raise SystemExit(subprocess.run(command, check=False).returncode)


if __name__ == '__main__':
    main()
