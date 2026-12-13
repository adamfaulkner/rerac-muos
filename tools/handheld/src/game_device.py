"""Physical full-game lane; CPU/VM probes cannot establish game acceptance."""

import hashlib
import json
import os
from pathlib import Path
import re

from common import REPO, sha256, write_json
from fixture_run import validate_fixture_files
import presentation


def dataset_reference(reference, profile):
    reference = Path(reference).resolve(strict=True)
    if not reference.is_relative_to(REPO / 'work/handheld') or json.loads((reference / 'profile.json').read_text()) != profile:
        raise ValueError('Game requires matching preserved data deployment evidence')
    result = json.loads((reference / 'device-result.json').read_text())
    request = json.loads((reference / 'deployment.json').read_text())
    if json.loads((reference / 'result.json').read_text()).get('passed') is not True or result.get('passed') is not True or result.get('stage_only') is True:
        raise ValueError('Game requires a published verified dataset, not a staging upload')
    validate_fixture_files(request['files'])
    table = REPO / 'crates/rc-extract/data/scus_971_99.tsv'
    rows = [line.split('\t') for line in table.read_text().splitlines() if line and not line.startswith('#')]
    if set(request['files']) != {'extract-info.json', *(row[0] for row in rows)} or any(request['files'][name]['size'] != int(size) or request['files'][name]['sha1'] != expected for name, size, expected in rows):
        raise ValueError('Game requires every committed Tier 0 file and its exact size/SHA-1')
    identifier = hashlib.sha256(json.dumps(request['files'], sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    path = '/mnt/sdcard/rerac/gamedata/datasets/sha256-' + identifier
    if request.get('dataset_id') != identifier or result.get('dataset_id') != identifier or result.get('device_path') != path or request.get('table_sha256') != sha256(table):
        raise ValueError('Published game dataset identity, path or committed table differs')
    return {'dataset_id': identifier, 'device_path': path, 'files': request['files'], 'table_sha256': request['table_sha256']}


def verified_session_seed(reference, profile, data):
    """Pin a completed strict run for a metadata-only exploratory session."""
    reference = Path(reference).resolve(strict=True)
    if (not reference.is_relative_to(REPO / 'work/handheld')
            or any(path.is_symlink() for path in [reference, *reference.parents])
            or not re.fullmatch(r'[0-9]{8}T[0-9]{6}Z-device-game-[a-f0-9]{12}', reference.name)
            or json.loads((reference / 'profile.json').read_text()) != profile):
        raise ValueError('Session seed requires a matching owned physical game run')
    remote = json.loads((reference / 'device-result.json').read_text())
    preflight = json.loads((reference / 'device/preflight.json').read_text())
    verified = json.loads((reference / 'device/dataset-verified.json').read_text())
    inventory = json.loads((reference / 'final-inventory/storage-retrieval-result.json').read_text())
    post = reference / 'postcheck'
    status = json.loads((post / 'status-summary.json').read_text())
    snapshots = json.loads((post / 'status.json').read_text())['snapshots']
    run_path = '/mnt/sdcard/rerac/lab/runs/' + reference.name
    entries = [entry for entry in inventory.get('entries', []) if entry.get('device_path') == run_path]
    receipt_hash = remote.get('artifacts', {}).get('dataset-verified.json', {}).get('sha256')
    if (remote.get('passed') is not True or remote.get('exit_code') != 0 or remote.get('device_path') != run_path
            or verified.get('all_bytes_verified') is not True or 'session' in verified
            or verified.get('dataset_id') != data['dataset_id']
            or verified.get('table_sha256') != data['table_sha256']
            or verified.get('dataset') != data['device_path']
            or verified.get('files') != len(data['files'])
            or inventory.get('passed') is not True or inventory.get('boot_id') != preflight.get('boot_id')
            or len(entries) != 1
            or entries[0].get('files', {}).get('dataset-verified.json') != remote.get('artifacts', {}).get('dataset-verified.json')
            or not isinstance(receipt_hash, str) or not re.fullmatch(r'[0-9a-f]{64}', receipt_hash)
            or status.get('native_menu_ready') is not True or len(snapshots) != 3
            or any(row.get('boot_id') != preflight.get('boot_id') or row.get('owned_processes') or row.get('owned_loops') for row in snapshots)):
        raise ValueError('Full-verification seed receipts, identity or cleanup differ')
    return {'run_id': reference.name, 'boot_id': preflight['boot_id'],
            'dataset_verified_sha256': receipt_hash}


def session(run, profile, data_reference, identifier, ssh_argv, *, seed_reference=None):
    """Verify/reuse exploratory input data without launching any graphics."""
    import os
    import subprocess
    if seed_reference is None:
        raise ValueError('A prior verified game run is required; full dataset rehashing is disabled')
    data = dataset_reference(data_reference, profile)
    pin = profile['pins']['device_inventory']
    if sha256(REPO / pin['path']) != pin['sha256']:
        return ['Device inventory pin changed']
    inventory = json.loads((REPO / pin['path']).read_text())
    host = os.environ.get('RC_HANDHELD_HOST', '192.0.2.11')
    known_hosts = REPO / 'work/handheld/access' / (hashlib.sha256(host.encode()).hexdigest()[:24] + '.known_hosts')
    if not known_hosts.is_file() or not known_hosts.stat().st_size:
        return ['Exploratory session requires the enrolled host key']
    request = {'run_id': run.name, 'identity': profile['identity'], 'runtime_files': inventory['files'], 'reuse_recorded_inputs': True,
               'data': data, 'session': identifier, 'host_evidence': str(run)}
    request['seed_reference'] = verified_session_seed(seed_reference, profile, data)
    write_json(run / 'session-request.json', request)
    folder = REPO / 'tools/handheld/src'
    source = 'import json,sys,types,time\nfrom pathlib import Path\n'
    for name in ['device_run', 'collect', 'deploy_run', 'fixture_run', 'benchmark_session']:
        source += f"{name}=types.ModuleType({name!r});sys.modules[{name!r}]={name}\n"
        source += f"exec(compile({(folder / (name + '.py')).read_text()!r},{name!r},'exec'),{name}.__dict__)\n"
    source += 'request=json.loads(' + repr(json.dumps(request)) + ')\n'
    source += """
mount,inventory=device_run.verify_device(request,collect.collect)
root=device_run.run_path(request['run_id'])
device_run.directories(root.parent)
root.mkdir(exist_ok=False)
device_run.json_file(root/'manifest.json',{'kind':'rerac-exploratory-input-check','request':request,'owned_paths':['manifest.json','result.json'],'cleanup':'Only this exact input-check run; session metadata and shared dataset are separate dependencies'})
started=time.monotonic()
data=request['data']
verification=benchmark_session.verify(request['session'],request,Path(data['device_path']),data,fixture_run.__dict__,device_run.__dict__,mount)
result={'passed':True,'device_path':str(root),'verification':verification,'elapsed_seconds':time.monotonic()-started,'scope':'Dataset input qualification only; no game/GPU/acceptance'}
device_run.json_file(root/'result.json',result)
print(json.dumps(result))
"""
    with (run / 'session-result.json').open('xb') as output, (run / 'ssh.log').open('xb') as log:
        command = ssh_argv(host, known_hosts, 'timeout 1200 python3 -B -', bulk=True)
        command = ['ServerAliveInterval=0' if value.startswith('ServerAliveInterval=') else value for value in command]
        result = subprocess.run(command, input=source.encode(), stdout=output, stderr=log, timeout=1215,
                                env=dict(os.environ, SSHPASS=os.environ.get('RC_HANDHELD_PASSWORD', 'root')))
    if result.returncode:
        return ['Exploratory input verification failed; inspect ssh.log and owned session run']
    proof = json.loads((run / 'session-result.json').read_text())
    return [] if proof.get('passed') is True else ['Incomplete exploratory input receipt']


def metal_performance_option(performance, exploratory_session, option):
    """Opt in to a recorded visual tradeoff without rebuilding the game."""
    if option in (None, '0'):
        return performance
    if option != '1' or performance is None or exploratory_session is None:
        raise ValueError('Metal-off requires a normal-clock exploratory game run and option 1')
    return {**performance, 'disable_moby_metal': True}


def direct_present_option(performance, exploratory_session, option):
    """Enable the direct window pass only for an explicit exploratory run."""
    if option in (None, '0'):
        return performance
    if option != '1' or performance is None or exploratory_session is None:
        raise ValueError('Direct present requires a normal-clock exploratory game run and option 1')
    return {**performance, 'direct_present': True}


def minimal_detail_option(performance, exploratory_session, option):
    """Allow an explicit low-detail comparison without copying the executable."""
    if option in (None, '0'):
        return performance
    if option != '1' or performance is None or exploratory_session is None:
        raise ValueError('Minimal detail requires a normal-clock exploratory game run and option 1')
    return {**performance, 'minimal_detail': True}


def terrain_lod1_option(performance, exploratory_session, option):
    """Preserve explicit off when the planet preset can choose medium terrain."""
    return preset_option(performance, exploratory_session, option, 'terrain_lod1')


def omit_shrubs_option(performance, exploratory_session, option):
    """Measure an explicit foliage tradeoff without copying the game binary."""
    if option in (None, '0'):
        return performance
    if option != '1' or performance is None or exploratory_session is None:
        raise ValueError('Shrub omission requires a normal-clock exploratory game run and option 1')
    return {**performance, 'omit_shrubs': True}


def audio_option(performance, exploratory_session, option):
    """Request actual game audio for a recorded exploratory benchmark."""
    if option in (None, '0'):
        return performance
    if option != '1' or performance is None or exploratory_session is None:
        raise ValueError('Audio requires a normal-clock exploratory game run and option 1')
    return {**performance, 'audio': True}


def sea_omission_option(performance, exploratory_session, option):
    """Measure a diagnostic-only upper bound, never a playable setting."""
    if option in (None, '0'):
        return performance
    if option != '1' or performance is None or exploratory_session is None:
        raise ValueError('Sea omission requires a normal-clock exploratory game run and option 1')
    return {**performance, 'omit_sea': True}


def experimental_option(performance, exploratory_session, option, field):
    """Enable an explicitly requested bounded experimental option."""
    if option in (None, '0'):
        return performance
    if option != '1' or performance is None or exploratory_session is None:
        raise ValueError(f'{field} requires a normal-clock exploratory game run and option 1')
    return {**performance, field: True}


def preset_option(performance, exploratory_session, option, field):
    """Preserve explicit off when the planet policy could enable the option."""
    if option in (None, 'auto'):
        return performance
    if option == '0':
        if performance is not None and performance.get('tie_cap_planets'):
            return {**performance, field: False}
        return performance
    return experimental_option(performance, exploratory_session, option, field)


def planet_simplifier_error(performance, runtime_info):
    """Require the qualified runtime when the full preset selects simplification."""
    if (performance is not None and performance.get('tie_cap_planets') is True
            and performance.get('prop_simplify') is None
            and (presentation.PROP_SIMPLIFY_CAPABILITY not in runtime_info.get('capabilities', [])
                 or runtime_info.get('prop_simplifier_variant') != 'quarter-error')):
        return 'Planet performance preset requires the qualified quarter-error prop simplifier runtime'
    return None


def planet_policy_includes(performance, name, level, default):
    policy = performance.get('planet_policy') if performance else None
    if policy is None:
        return level in default
    policy = presentation.validate_planet_policy(policy)
    return 0 <= level < 19 and bool(policy[name] & (1 << level))


def selected_planet_policy(performance, runtime_info, requested):
    if not performance or performance.get('tie_cap_planets') is not True:
        if requested not in (None, 'auto'):
            raise ValueError('Planet performance policy requires the planet preset')
        return None
    if requested == 'legacy':
        return None
    if requested in (None, 'auto'):
        policy = runtime_info.get('planet_policy')
        return presentation.validate_planet_policy(policy) if policy is not None else None
    else:
        try:
            policy = json.loads(requested)
        except (TypeError, json.JSONDecodeError) as error:
            raise ValueError('Invalid planet performance policy request') from error
    return presentation.validate_planet_policy(policy)


def planet_policy_game_error(policy, game_info):
    if policy is not None and presentation.PLANET_POLICY_CAPABILITY not in game_info.get('capabilities', []):
        return 'Planet policy requires a compatible game candidate; no device writes attempted'
    return None


def play_script_option(performance, exploratory_session, script):
    """Apply bounded scripted controls only to isolated exploratory runs."""
    if script in (None, ''):
        return performance
    if (performance is None or exploratory_session is None or not isinstance(script, str)
            or not re.fullmatch(r'[A-Za-z0-9+.,: -]{1,1024}', script)):
        raise ValueError('Scripted controls require a bounded exploratory performance run')
    return {**performance, 'play_script': script}


def whole_system_option(performance, exploratory_session, option):
    """Opt in to a diagnostic profile whose timings have measurement overhead."""
    if option in (None, '0'):
        return performance
    if option != '1' or performance is None or exploratory_session is None:
        raise ValueError('Whole-system timings require a normal-clock exploratory game run and option 1')
    return {**performance, 'whole_system_timings': True}


def diagnostic_options(performance, exploratory_session, level):
    performance = metal_performance_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_DISABLE_MOBY_METAL'))
    performance = direct_present_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_DIRECT_PRESENT'))
    performance = minimal_detail_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_MINIMAL_DETAIL'))
    performance = omit_shrubs_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_OMIT_SHRUBS'))
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_OMIT_TIES'), 'omit_ties')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_SUPPRESS_TIE_RASTER'), 'suppress_tie_raster')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_SUPPRESS_TIE_VERTICES'), 'suppress_tie_vertices')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_POSITION_ONLY_TIE'), 'position_only_tie')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_CLIP_TIE_DEPTH'), 'clip_tie_depth')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_FIXED_TIE_MIP'), 'fixed_tie_mip')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_APPROX_TIE_FOG'), 'approx_tie_fog')
    performance = audio_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_AUDIO'))
    performance = sea_omission_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_OMIT_SEA'))
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_SIMPLE_SEA'), 'simple_sea')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_NO_LIGHT'), 'no_light')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_REUSE_MESH_VERTICES'), 'reuse_mesh_vertices')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_REUSE_MESH_INDICES'), 'reuse_mesh_indices')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_REDUCE_DISTANT_SPARKS'), 'reduce_distant_sparks')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_REDUCE_KALEBO_TRAFFIC'), 'reduce_kalebo_traffic')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_FAST_EFFECTS'), 'fast_effects')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_DISABLE_GIZMOS'), 'disable_gizmos')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_TRIM_POSTPROCESS'), 'trim_postprocess')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_TRIM_SCENE_PLUGINS'), 'trim_scene_plugins')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_TRIM_UNUSED_TEXT'), 'trim_unused_text')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_TIE_CAP_200'), 'tie_cap_200')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_TIE_CAP_120'), 'tie_cap_120')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_TIE_CAP_100'), 'tie_cap_100')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_TIE_CAP_160'), 'tie_cap_160')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_TIE_CAP_PLANETS'), 'tie_cap_planets')
    performance = preset_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_SPATIAL_MOBY_PALETTE'), 'spatial_moby_palette')
    dense_option = os.environ.get('RERAC_HANDHELD_DENSE_DYNAMIC_PALETTE')
    if dense_option == 'auto' and performance is not None and performance.get('tie_cap_planets') is True:
        performance = {**performance, 'dense_dynamic_palette_auto': True}
    else:
        performance = preset_option(performance, exploratory_session, dense_option, 'dense_dynamic_palette')
    variable_option = os.environ.get('RERAC_HANDHELD_DENSE_DYNAMIC_VARIABLE')
    if variable_option == 'auto' and performance is not None and performance.get('tie_cap_planets') is True:
        performance = {**performance, 'dense_dynamic_palette_variable_auto': True}
    else:
        performance = preset_option(performance, exploratory_session, variable_option, 'dense_dynamic_palette_variable')
    if performance is not None and performance.get('dense_dynamic_palette_variable') and performance.get('dense_dynamic_palette') is not True:
        raise ValueError('Class-sized dynamic palette requires explicit dense palette ON')
    if performance is not None and performance.get('dense_dynamic_palette_variable_auto') and performance.get('dense_dynamic_palette') is False:
        raise ValueError('Automatic class-sized dynamic palette requires dense palette enabled or automatic')
    if performance is not None and performance.get('spatial_moby_palette') and level != 9:
        raise ValueError('Spatial placed-moby palette screen is limited to Gaspar')
    performance = terrain_lod1_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_TERRAIN_LOD1'))
    performance = preset_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_TERRAIN_U16'), 'terrain_u16')
    if performance is not None and performance.get('terrain_u16') and performance.get('terrain_lod1') is not True:
        raise ValueError('Terrain u16 index screen requires explicit terrain LOD1')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_KALEBO_SELECTIVE_PROP_CAP'), 'kalebo_selective_prop_cap')
    if performance is not None and sum(bool(performance.get(name)) for name in ('tie_cap_100', 'tie_cap_120', 'tie_cap_160', 'tie_cap_200', 'tie_cap_planets')) > 1:
        raise ValueError('Choose only one static-prop distance cap')
    if performance is not None and performance.get('kalebo_selective_prop_cap') and (level != 16 or not performance.get('tie_cap_200')):
        raise ValueError('Selective prop cap requires cap200 on Kalebo')
    performance = preset_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_GRID_HEIGHT_UNIFORM'), 'grid_height_uniform')
    performance = preset_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_WORLD_INDEX_RELEVANT_KEYS'), 'world_index_relevant_keys')
    performance = preset_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_FRESH_WORLD_INDICES'), 'fresh_world_indices')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_MESH_SLAB_SHARED'), 'mesh_slab_shared')
    if performance is not None and performance.get('mesh_slab_shared') and performance.get('fresh_world_indices') is not True:
        raise ValueError('Shared mesh slabs require explicit fresh world indices')
    performance = preset_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_FIXED_PROP_U16_INDICES'), 'fixed_prop_u16_indices')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_PACKED_TFRAG'), 'packed_tfrag')
    if performance is not None and performance.get('packed_tfrag') and level != 15:
        raise ValueError('Packed terrain screen is limited to Quartu')
    performance = preset_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_PROP_SIMPLIFY'), 'prop_simplify')
    if performance is not None and performance.get('prop_simplify') and (level not in (6, 9, 15, 16) or performance.get('omit_ties')):
        raise ValueError('Experimental prop simplification requires Nebula, Gaspar, Quartu or Kalebo with props enabled')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_PROP_SIMPLIFY_SPLIT_GROUPS'), 'prop_simplify_split_groups')
    if performance is not None and performance.get('prop_simplify_split_groups') and not performance.get('prop_simplify'):
        raise ValueError('Split prop groups require experimental prop simplification')
    performance = preset_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_TIE_GUARDED_HOLD'), 'tie_guarded_hold')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_WORLD_LOD_MOTION_HOLD'), 'world_lod_motion_hold')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_SEA_SKIP_POOL_L2'), 'sea_skip_pool_l2')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_OCEAN_HOLD'), 'ocean_hold')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_POOL_MOTION_BANK'), 'pool_motion_bank')
    performance = preset_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_MOBY_FADE_PREWARM'), 'moby_fade_prewarm')
    performance = preset_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_MOBY_TRANSLUCENT_PREWARM'), 'moby_translucent_prewarm')
    performance = preset_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_MOBY_ORDINARY_PREWARM'), 'moby_ordinary_prewarm')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_SPARSE_ATTACH_PALETTE'), 'sparse_attach_palette')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_DISABLE_ACTOR_ARRAYS'), 'disable_actor_arrays')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_SKIP_HIDDEN_HERO_PALETTE'), 'skip_hidden_hero_palette')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_LARGE_RETAINED_FX'), 'large_retained_fx')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_SKY_BATCH'), 'sky_batch')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_AUDIO_LINEAR'), 'audio_linear')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_AUDIO_PROFILE'), 'audio_profile')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_AUDIO_ASYNC'), 'audio_async')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_AUDIO_ASYNC_PROFILE'), 'audio_async_profile')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_EXTRACT_PROFILE'), 'extract_profile')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_EXTRACT_SINGLE_THREAD'), 'extract_single_thread')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_MOBY_PREFETCH'), 'moby_prefetch')
    performance = preset_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_PARALLEL_POSES'), 'parallel_poses')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_PGO_TRAINING'), 'pgo_training')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_PIPELINE_TRACE'), 'pipeline_trace')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_GL_SHADER_TRACE'), 'gl_shader_trace')
    performance = preset_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_MOBY_PREWARM'), 'moby_prewarm')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_THREE_TICK_BUDGET'), 'three_tick_budget')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_RECOVER_FRAME_DEBT'), 'recover_frame_debt')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_RECOVER_GENTLE'), 'recover_gentle')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_SEED_UMBRIS_BOLT_PARTS'), 'seed_umbris_bolt_parts')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_DEFER_LATE_PIPELINE_TRIMS'), 'defer_late_pipeline_trims')
    performance = experimental_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_ASYNC_PIPELINES'), 'async_pipelines')
    if performance is not None and any(performance.get(k) for k in ('audio_linear', 'audio_profile', 'audio_async', 'audio_async_profile')) and not performance.get('audio'):
        raise ValueError('Audio options require enabled game audio')
    if performance is not None and performance.get('recover_gentle') and not performance.get('audio'):
        raise ValueError('Gradual recovery requires enabled game audio')
    if performance is not None and performance.get('recover_gentle') and performance.get('recover_frame_debt'):
        raise ValueError('Choose only one frame-debt recovery policy')
    if performance is not None and performance.get('audio_async_profile') and not performance.get('audio_async'):
        raise ValueError('Audio worker profiling requires the audio worker')
    if performance is not None and any(performance.get(name) for name in ('suppress_tie_raster', 'suppress_tie_vertices', 'position_only_tie', 'clip_tie_depth', 'fixed_tie_mip', 'approx_tie_fog')) and (level != 16 or performance.get('omit_ties') or sum(bool(performance.get(name)) for name in ('suppress_tie_raster', 'suppress_tie_vertices', 'position_only_tie', 'clip_tie_depth', 'fixed_tie_mip', 'approx_tie_fog')) > 1):
        raise ValueError('Fixed-tie raster diagnostic requires Kalebo with ties enabled')
    if performance is not None and performance.get('moby_translucent_prewarm') and (
            level not in (8, 11, 15, 16) or not performance.get('moby_prewarm') or not performance.get('moby_fade_prewarm')):
        raise ValueError('Translucent moby prewarm requires Batalia, Pokitaru, Quartu or Kalebo and both existing prewarm options')
    if performance is not None and performance.get('moby_ordinary_prewarm') and (
            level != 15 or not performance.get('moby_translucent_prewarm')):
        raise ValueError('Ordinary moby prewarm requires Quartu and translucent prewarm')
    return whole_system_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_WHOLE_SYSTEM_TIMINGS'))


def suite_request(performance, level):
    from suite_report import parse_script
    script = performance['play_script']
    mode, instrumentation, _, levels = parse_script(script)
    if level != levels[0]:
        raise ValueError('The suite must start on its first requested planet')
    # Older frozen controllers require these envelope fields and use the
    # planet flag to supply their meshoptimizer library. The engine supplies
    # the play settings and reports them in the suite log.
    request = {'seconds': performance['seconds'], 'play_script': script,
               'height': 480, 'aa': 'off', 'shadows': False, 'threads': 1,
               'audio': True, 'tie_cap_planets': True}
    if mode == 'train':
        request['pgo_training'] = True
    if instrumentation == 'full':
        request.update(cpu_diagnostics=True, whole_system_timings=True)
    return request


def device(run, profile, candidate, runtime_candidate, reference, data_reference, ssh_argv, *, level=1, performance=None, exploratory_session=None):
    from suite_report import FIXED_SUITE_CAPABILITY
    performance = play_script_option(performance, exploratory_session,
        os.environ.get('RERAC_HANDHELD_PLAY_SCRIPT'))
    suite = (performance or {}).get('play_script', '').startswith('lab:')
    performance = suite_request(performance, level) if suite else diagnostic_options(performance, exploratory_session, level)
    # Revalidate raw receipts from the exact frozen runtime, rather than trusting
    # a success bit or substituting a previously tested runtime's sources.
    runtime_candidate, info = presentation.validate(runtime_candidate, profile)
    game_info = json.loads((Path(candidate) / 'build-info.json').read_text())
    game_caps = game_info.get('capabilities', [])
    if suite and FIXED_SUITE_CAPABILITY not in game_caps:
        return ['The suite requires a candidate with the fixed Ports preset']
    legacy_variable_off = ('dense-dynamic-palette-variable-v1' in game_caps and
                           'dense-dynamic-palette-variable-auto-v1' not in game_caps)
    policy = None if suite else selected_planet_policy(performance, info, os.environ.get('RERAC_HANDHELD_PLANET_POLICY'))
    if policy is not None:
        if error := planet_policy_game_error(policy, game_info):
            return [error]
        performance = {**performance, 'planet_policy': policy}
    if error := planet_simplifier_error(performance, info):
        return [error]
    if performance is not None and performance.get('suppress_tie_raster') and presentation.FIXED_TIE_DIAGNOSTIC_CAPABILITY not in info.get('capabilities', []):
        return ['Fixed-tie raster suppression requires its private shader-overlay runtime']
    if performance is not None and performance.get('suppress_tie_vertices') and presentation.FIXED_TIE_VERTEX_DIAGNOSTIC_CAPABILITY not in info.get('capabilities', []):
        return ['Fixed-tie vertex suppression requires its private shader-overlay runtime']
    if performance is not None and performance.get('approx_tie_fog') and presentation.FIXED_TIE_FOG_DIAGNOSTIC_CAPABILITY not in info.get('capabilities', []):
        return ['Fixed-tie fog diagnostic requires its private shader-overlay runtime']
    if performance is not None and performance.get('position_only_tie') and presentation.FIXED_TIE_POSITION_DIAGNOSTIC_CAPABILITY not in info.get('capabilities', []):
        return ['Fixed-tie position diagnostic requires its private shader-overlay runtime']
    if performance is not None and performance.get('clip_tie_depth') and presentation.FIXED_TIE_CLIP_DEPTH_CAPABILITY not in info.get('capabilities', []):
        return ['Fixed-tie clip-depth diagnostic requires its private shader-overlay runtime']
    if performance is not None and performance.get('fixed_tie_mip') and presentation.FIXED_TIE_MIP_CAPABILITY not in info.get('capabilities', []):
        return ['Fixed-tie mip diagnostic requires its private shader-overlay runtime']
    if performance is not None and performance.get('prop_simplify') and presentation.PROP_SIMPLIFY_CAPABILITY not in info.get('capabilities', []):
        return ['Prop simplification requires a runtime with the optional library']
    if presentation.GAME_CAPABILITY not in info.get('capabilities', []):
        return ['Full game requires the rebuilt read-only capture runtime; no device writes attempted']
    client = runtime_candidate / 'runtime/client.py'
    if not presentation.compatible_game_client(client, performance if exploratory_session is not None else None,
                                                legacy_variable_off=legacy_variable_off, level=level):
        return ['Game runtime must contain the current no-dataset-recheck client; no device writes attempted']
    validation = run / 'runtime-validation'
    validation.mkdir()
    errors = presentation.verify_runtime(validation, profile, reference)
    origin = json.loads((Path(reference) / 'runtime-candidate.json').read_text())
    exact_runtime = origin.get('manifest_sha256') == sha256(runtime_candidate / 'build-info.json')
    if not exact_runtime and not errors and performance is not None and exploratory_session is not None:
        errors += presentation.verify_client_diagnostics_delta(validation, profile, runtime_candidate, reference,
                                                                 performance=performance, legacy_variable_off=legacy_variable_off, level=level)
    if errors or not exact_runtime and not (performance is not None and exploratory_session is not None):
        return [*errors, 'Full game requires passing ARM lifecycle evidence or a scoped exploratory client delta']
    if performance is not None and (performance.get('three_tick_budget') or performance.get('recover_frame_debt') or performance.get('recover_gentle') or performance.get('sparse_attach_palette') or performance.get('moby_translucent_prewarm')) and presentation.PERFORMANCE_DIAGNOSTICS_CAPABILITY not in info.get('capabilities', []):
        return ['Requested experimental option requires the client-capable runtime candidate']
    if performance is not None and (performance.get('cpu_diagnostics') or performance.get('disable_water') or performance.get('disable_moby_metal') or performance.get('direct_present') or performance.get('whole_system_timings') or performance.get('minimal_detail') or performance.get('terrain_lod1') or performance.get('omit_shrubs') or performance.get('omit_ties') or performance.get('omit_sea') or performance.get('simple_sea') or performance.get('no_light') or performance.get('reuse_mesh_vertices') or performance.get('reuse_mesh_indices') or performance.get('reduce_distant_sparks') or performance.get('reduce_kalebo_traffic') or performance.get('fast_effects') or performance.get('dense_dynamic_palette') or performance.get('dense_dynamic_palette_auto') or performance.get('disable_gizmos') or performance.get('trim_postprocess') or performance.get('skip_hidden_hero_palette') or performance.get('large_retained_fx') or performance.get('sky_batch') or performance.get('audio') or performance.get('audio_linear') or performance.get('audio_profile') or performance.get('extract_profile') or performance.get('extract_single_thread') or performance.get('moby_prefetch') or performance.get('parallel_poses')):
        if presentation.PERFORMANCE_DIAGNOSTICS_CAPABILITY not in info.get('capabilities', []):
            return ['Typed CPU/water/metal diagnostics require the client-capable runtime candidate']
    dataset = dataset_reference(data_reference, profile)
    write_json(run / 'game-inputs.json', {'runtime_reference': str(reference), 'data_reference': str(data_reference), 'dataset_id': dataset['dataset_id'], 'level': level, 'worker_memory_limit_bytes': 600 * 1024**2, 'scope': 'First game capture containment; full-stack PSS/GPU budget remains a separate gate'})
    return presentation.device_workload(run, profile, candidate, runtime_candidate, ssh_argv, workload='game', dataset=dataset, level=level, performance=performance, exploratory_session=exploratory_session)


def check_capture(run, root, dataset, level, *, performance=None, exploratory_session=None, legacy_variable_off=False):
    from PIL import Image
    from bridge import audit_logs
    from software import audit_client_log
    from suite_report import AUDIO_XRUN, post_measurement_xrun

    errors = []
    script = (performance or {}).get('play_script', '')
    suite = script.startswith('lab:')
    log_path = root / 'client.log'
    text = log_path.read_text(errors='replace') if log_path.is_file() else ''
    bad, expected = audit_client_log(text, 'game')
    if script.startswith('lab:train:production:') and performance.get('pgo_training') is True:
        # The instrumented trainer can miss the audio buffer deadline. Keep
        # this known xrun in its receipt and keep all other log errors fatal.
        expected.extend(line for line in bad if AUDIO_XRUN.fullmatch(line))
        bad = [line for line in bad if not AUDIO_XRUN.fullmatch(line)]
    elif suite and post_measurement_xrun(text, bad, presentation.read_report(root / 'native-app-exit.json')):
        expected.extend(bad)
        bad = []
    bad += [line for line in text.splitlines() if re.search(r'shader validation error|wgpu error|Validation Error|GL_INVALID_', line, re.I) and line not in bad]
    server = audit_logs(root, owned_root=presentation.read_report(root / 'launch-request.json').get('root', ''))
    write_json(run / 'log-audit.json', {'client_errors': bad, 'expected_lines': expected, 'server': server})
    if bad or server['fatal_lines']:
        errors.append('Full-game graphics/runtime logs contain unexpected errors')
    if not re.search(r'level ' + f'{level:02}' + ' from ' + re.escape(dataset['device_path']) + r': [1-9][0-9]* tfrags, [1-9][0-9]* textures;', text):
        errors.append('Game did not load the requested real level from SD2')
    if not re.search(r'GL adapter: Mali-G31', text) or not re.search(r'GL renderer:.*OpenGL ES 3\.[12].*; 0 storage buffers per shader stage', text):
        errors.append('Game lacks actual Mali-G31 ES 3.2/zero-storage renderer evidence')
    height = performance['height'] if performance else 480
    width = round(height * 4 / 3)
    markers = [f'display: initial window 640x480, game frame {width}x{height}']
    synchronous_marker = 'render pipelines: synchronous compilation enabled'
    if performance is not None and performance.get('async_pipelines') is True:
        if synchronous_marker in text:
            errors.append('Game unexpectedly enabled synchronous pipeline compilation')
    else:
        markers.append(synchronous_marker)
    if suite:
        markers += ['handheld suite measurement begin', 'handheld suite measurement end']
    else:
        markers += ['performance window:', 'normal game time', 'performance complete:', 'performance screenshot saved to '] if performance else ['screenshot of frame 180 saved to ', 'pipelines ready']
    for marker in markers:
        if marker not in text:
            errors.append('Missing full-game capture evidence: ' + marker)
    verified = presentation.read_report(root / 'dataset-verified.json')
    namespace = presentation.read_report(root / 'namespace.json')
    configuration = presentation.read_report(root / 'launch-request.json')
    controller = presentation.read_report(root / 'controller-result.json')
    verification_valid = verified.get('all_bytes_verified') is True and 'session' not in verified
    if exploratory_session is not None:
        verification_valid = (verified.get('session') == exploratory_session and verified.get('verification_mode') in ('session-full', 'session-metadata', 'session-seeded', 'session-reused')
                              and isinstance(verified.get('full_verification_run'), str))
    if any(verified.get(key) != dataset[key] for key in ['dataset_id', 'table_sha256']) or verified.get('dataset') != dataset['device_path'] or not verification_valid or verified.get('files') != len(dataset['files']):
        errors.append('Game dataset provenance receipt differs')
    mounted = namespace.get('dataset') or {}
    if mounted.get('read_only') is not True or mounted.get('path') != dataset['device_path'] or mounted.get('dataset_id') != dataset['dataset_id'] or mounted.get('receipt_sha256') != verified.get('receipt_sha256'):
        errors.append('Game dataset was not mounted read-only in the owned worker')
    if performance is not None and any(performance.get(name) for name in ('suppress_tie_raster', 'suppress_tie_vertices', 'position_only_tie', 'clip_tie_depth', 'fixed_tie_mip', 'approx_tie_fog')):
        early = performance.get('suppress_tie_vertices') is True
        bank_free = performance.get('approx_tie_fog') is True
        position_only = performance.get('position_only_tie') is True
        clip_depth = performance.get('clip_tie_depth') is True
        fixed_mip = performance.get('fixed_tie_mip') is True
        override = namespace.get('shader_override') or {}
        game_release = presentation.read_report(run / 'game-release/deployment.json')
        shader = game_release.get('files', {}).get('assets/shaders/tie.wgsl', {})
        expected_target = str(Path(configuration.get('executable', '/')).parent / 'assets/shaders/tie.wgsl')
        expected_override = None
        try:
            import sys
            sys.path.insert(0, str(REPO / 'crates/rc-engine/handheld'))
            from client import suppress_fixed_tie_raster
            argv = presentation.read_report(run / 'request.json')['argv']
            candidate = (REPO / argv[argv.index('--candidate') + 1]).resolve(strict=True)
            if not candidate.is_relative_to(REPO / 'work/handheld'):
                raise ValueError('Candidate is outside owned evidence')
            shader_source = (candidate / 'assets/shaders/tie.wgsl').read_bytes()
            expected_override = hashlib.sha256(suppress_fixed_tie_raster(shader_source, early=early, bank_free=bank_free, position_only=position_only, clip_depth=clip_depth, fixed_mip=fixed_mip)).hexdigest()
        except (OSError, ValueError, KeyError, IndexError):
            pass
        expected_kind = 'fixed-tie-fixed-mip' if fixed_mip else 'fixed-tie-clip-depth' if clip_depth else 'fixed-tie-position-only' if position_only else 'fixed-tie-bank-free-fog' if bank_free else 'fixed-tie-vertex-suppression' if early else 'fixed-tie-raster-suppression'
        if (override.get('kind') != expected_kind or override.get('target') != expected_target
                or override.get('original_sha256') != shader.get('sha256') or override.get('read_only') is not True
                or override.get('storage') != 'private-ipc-tmpfs'
                or expected_override is None or override.get('override_sha256') != expected_override
                or 'fixed morph/color true' not in text):
            errors.append('Fixed-tie shader diagnostic was not mounted on the active baked-prop path')
    if configuration.get('memory_limit_bytes') != 600 * 1024**2 or controller.get('memory_limited') is not True or controller.get('memory_clean') is not True:
        errors.append('Game memory containment/cleanup evidence is incomplete')
    command = presentation.read_report(root / 'client-command.json')
    env = command.get('environment', {})
    policy = performance.get('planet_policy') if performance else None
    if policy is not None:
        policy = presentation.validate_planet_policy(policy)
        encoded = f"1:{policy['lod1']}:{policy['terrain_u16']}:{policy['prop_u16']}"
        if (env.get('RC_PLANET_PERFORMANCE_POLICY') != encoded
                or f'planet performance policy: {encoded}' not in text.splitlines()):
            errors.append('Requested planet performance policy was not accepted by the game')
    audio_requested = performance is not None and performance.get('audio') is True
    if any(env.get(key) != '0' for key in ['RC_SETTINGS_FILE', 'RC_SAVE_DIR', 'RC_CACHE']) or env.get('RC_AUDIO') != ('1' if audio_requested else '0') or env.get('RC_CAPTURE_WINDOW') != '1' or (env.get('RC_SCREENSHOT_FRAME') != '180' if performance is None else 'RC_SCREENSHOT_FRAME' in env or env.get('RC_PERF_SECONDS') != str(performance['seconds'])) or env.get('RC_DATA_DIR') != dataset['device_path']:
        errors.append('Full-game client storage isolation or capture configuration differs')
    if audio_requested and (env.get('PIPEWIRE_RUNTIME_DIR') != '/run' or not re.search(r'audio: \d+ sounds, \d+ samples,', text)):
        errors.append('Requested audio route or loaded game sound data is missing')
    if performance is not None and performance.get('play_script'):
        if env.get('RC_PLAY_SCRIPT') != performance['play_script'] or (not suite and 'gameplay: RC_PLAY_SCRIPT drives the pad' not in text):
            errors.append('Requested scripted controls did not reach gameplay')
    server_command = presentation.read_report(root / 'server-command.json')
    if server_command.get('shell') != 'desktop' or '--shell=desktop-shell.so' not in server_command.get('argv', []):
        errors.append('Full game did not use the tested managed desktop shell')
    if suite:
        from suite_report import audit
        try:
            audit(run, root, script, text, workload={
                'dataset': dataset['dataset_id'],
                'device': 'RG40XX H', 'runtime': presentation.read_report(run / 'runtime-release/deployment.json').get('release_id'),
            })
        except (OSError, ValueError, KeyError, TypeError) as error:
            errors.append(f'Incomplete handheld suite evidence: {error}')
        return errors
    if performance is not None and performance.get('disable_moby_metal') is True and env.get('RC_MOBY_METAL') != '0':
        errors.append('Requested metal-off option did not reach the game client')
    if performance is not None and performance.get('direct_present') is True and env.get('RC_DIRECT_PRESENT') != '1':
        errors.append('Requested direct-present option did not reach the game client')
    if performance is not None and performance.get('minimal_detail') is True and env.get('RC_HANDHELD_MINIMAL_DETAIL') != '1':
        errors.append('Requested minimal-detail option did not reach the game client')
    if performance is not None and performance.get('terrain_lod1') is True and env.get('RC_TFRAG_FIXED_LOD1') != '1':
        errors.append('Requested terrain LOD1 option did not reach the game client')
    if (performance is not None and performance.get('tie_cap_planets') is True
            and performance.get('terrain_lod1') is False and env.get('RC_TFRAG_FIXED_LOD1') != '0'):
        errors.append('Explicitly disabled terrain_lod1 did not reach the game client')
    if performance is not None and performance.get('omit_shrubs') is True and env.get('RC_NO_SHRUBS') != '1':
        errors.append('Requested shrub omission did not reach the game client')
    if performance is not None and performance.get('omit_ties') is True and env.get('RC_NO_TIES') != '1':
        errors.append('Requested prop-omission diagnostic did not reach the game client')
    if performance is not None and performance.get('omit_sea') is True and env.get('RC_SEA') != '0':
        errors.append('Requested sea-omission diagnostic did not reach the game client')
    if performance is not None and performance.get('simple_sea') is True and env.get('RC_SIMPLE_SEA') != '1':
        errors.append('Requested simplified sea did not reach the game client')
    if performance is not None and performance.get('no_light') is True and env.get('RC_NO_LIGHT') != '1':
        errors.append('Requested unlit diagnostic did not reach the game client')
    if performance is not None and performance.get('reuse_mesh_vertices') is True and env.get('RC_MESH_REUSE_VERTEX') != '1':
        errors.append('Requested mesh vertex reuse did not reach the game client')
    if performance is not None and performance.get('reuse_mesh_indices') is True and env.get('RC_MESH_REUSE_INDEX') != '1':
        errors.append('Requested mesh index reuse did not reach the game client')
    if performance is not None and performance.get('reduce_distant_sparks') is True and env.get('RC_REDUCE_DISTANT_SPARKS') != '1':
        errors.append('Requested distant-spark reduction did not reach the game client')
    if performance is not None and performance.get('reduce_kalebo_traffic') is True and env.get('RC_REDUCE_KALEBO_TRAFFIC') != '1':
        errors.append('Requested Kalebo traffic reduction did not reach the game client')
    if performance is not None and performance.get('reduce_kalebo_traffic') is True and 'moby render: reduced Kalebo traffic meshes; logical visibility unchanged' not in text:
        errors.append('Requested Kalebo traffic reduction did not become active')
    if performance is not None and performance.get('fast_effects') is True and env.get('RC_FAST_EFFECTS') != '1':
        errors.append('Requested fast effect blending did not reach the game client')
    spatial_requested = (performance is not None and
                         (performance.get('spatial_moby_palette') is True or
                          ('spatial_moby_palette' not in performance and performance.get('tie_cap_planets') is True)))
    spatial_disabled = performance is not None and performance.get('spatial_moby_palette') is False
    if spatial_requested and env.get('RC_SPATIAL_MOBY_PALETTE') != '1':
        errors.append('Requested spatial placed-moby palette layout did not reach the game client')
    if spatial_disabled and env.get('RC_SPATIAL_MOBY_PALETTE') != '0':
        errors.append('Explicit spatial placed-moby palette override did not reach the game client')
    if spatial_requested and level == 9 and 'experimental: spatial placed-moby palette layout active' not in text:
        errors.append('Requested spatial placed-moby palette layout did not become active')
    if spatial_disabled and 'experimental: spatial placed-moby palette layout active' in text:
        errors.append('Explicitly disabled spatial placed-moby palette layout became active')
    if performance is not None and performance.get('dense_dynamic_palette') is True:
        if env.get('RC_DENSE_DYNAMIC_PALETTE_SCREEN') != '1':
            errors.append('Requested dense dynamic palette did not reach the game client')
        if 'experimental: dense dynamic palette remapping active' not in text:
            errors.append('Requested dense dynamic palette did not remap a visible slot')
        if performance.get('dense_dynamic_palette_variable') is True:
            if env.get('RC_DENSE_DYNAMIC_VARIABLE_SCREEN') != '1':
                errors.append('Requested class-sized dynamic palette did not reach the game client')
            if 'experimental: class-sized dense dynamic palette packed a visible slot' not in text:
                errors.append('Requested class-sized dynamic palette did not pack a visible slot')
    elif performance is not None and performance.get('dense_dynamic_palette_auto') is True:
        state = 'on' if level in (5, 7, 8, 9, 15) else 'off'
        if env.get('RC_DENSE_DYNAMIC_PALETTE_SCREEN') is not None:
            errors.append('Automatic dense dynamic palette was overridden in the game client')
        if f'dense dynamic palette automatic policy: level {level:02} {state}' not in text:
            errors.append('Requested automatic dense dynamic palette policy was not selected')
    elif performance is not None:
        explicit_off = performance.get('dense_dynamic_palette') is False
        # The preset is re-evaluated on level transitions; a run that starts
        # outside the dense scope may legitimately activate it later.
        automatic_scope = 'dense_dynamic_palette' not in performance and performance.get('tie_cap_planets') is True
        if explicit_off and performance.get('tie_cap_planets') and env.get('RC_DENSE_DYNAMIC_PALETTE_SCREEN') != '0':
            errors.append('Explicit dense dynamic palette override did not reach the game client')
        if not automatic_scope and (env.get('RC_DENSE_DYNAMIC_PALETTE_SCREEN') == '1'
                                    or 'experimental: dense dynamic palette remapping active' in text):
            errors.append('Dense dynamic palette was active in the control run')
    if performance is not None and performance.get('dense_dynamic_palette_variable') is False and performance.get('tie_cap_planets'):
        allowed_off = (None, '0') if legacy_variable_off else ('0',)
        if env.get('RC_DENSE_DYNAMIC_VARIABLE_SCREEN') not in allowed_off:
            errors.append('Explicit class-sized dynamic palette override did not reach the game client')
    if performance is not None and performance.get('dense_dynamic_palette_variable') is False:
        if 'experimental: class-sized dense dynamic palette packed a visible slot' in text:
            errors.append('Class-sized dynamic palette was active in the control run')
    if performance is not None and performance.get('dense_dynamic_palette_variable_auto') is True:
        if env.get('RC_DENSE_DYNAMIC_VARIABLE_SCREEN') is not None:
            errors.append('Automatic class-sized dynamic palette was overridden in the game client')
        dense_enabled = (performance.get('dense_dynamic_palette') is True or
                         (performance.get('dense_dynamic_palette') is not False and performance.get('tie_cap_planets') is True
                          and level in (5, 7, 8, 9, 15)))
        state = 'on' if dense_enabled and level in (7, 8, 9) else 'off'
        if f'class-sized dynamic palette automatic policy: level {level:02} {state}' not in text:
            errors.append('Requested automatic class-sized dynamic palette policy was not selected')
    if performance is not None and performance.get('fast_effects') is True and 'effects: experimental linear-light blending enabled' not in text:
        errors.append('Requested fast effect blending did not become active')
    if performance is not None and performance.get('disable_gizmos') is True and env.get('RC_DISABLE_GIZMOS') != '1':
        errors.append('Requested gizmo disable did not reach the game client')
    if performance is not None and performance.get('disable_gizmos') is True and 'experimental: Bevy debug gizmo plugins disabled' not in text:
        errors.append('Requested gizmo disable did not become active')
    if performance is not None and performance.get('trim_postprocess') is True and env.get('RC_TRIM_UNUSED_POSTPROCESS') != '1':
        errors.append('Requested postprocess trim did not reach the game client')
    if performance is not None and performance.get('trim_postprocess') is True and 'experimental: unused Bevy postprocess disabled; MSAA writeback retained' not in text:
        errors.append('Requested postprocess trim did not become active')
    if performance is not None and performance.get('disable_actor_arrays') is True and env.get('RC_ACTOR_TEXTURE_ARRAYS') != '0':
        errors.append('Requested actor texture-array override did not reach the game client')
    if performance is not None and performance.get('skip_hidden_hero_palette') is True and env.get('RC_SKIP_HIDDEN_HERO_PALETTE') != '1':
        errors.append('Requested hidden-hero palette skip did not reach the game client')
    if performance is not None and performance.get('large_retained_fx') is True and env.get('RC_LARGE_RETAINED_FX') != '1':
        errors.append('Requested retained effects did not reach the game client')
    if performance is not None and performance.get('sky_batch') is True and env.get('RC_SKY_BATCH') != '1':
        errors.append('Requested sky batching did not reach the game client')
    if performance is not None and performance.get('audio_linear') is True and env.get('RC_AUDIO_LINEAR') != '1':
        errors.append('Requested linear audio did not reach the game client')
    if performance is not None and performance.get('audio_profile') is True and env.get('RC_AUDIO_PROFILE') != '1':
        errors.append('Requested audio profiling did not reach the game client')
    if performance is not None and performance.get('audio_async') is True and env.get('RC_AUDIO_ASYNC') != '1':
        errors.append('Requested audio worker did not reach the game client')
    if performance is not None and performance.get('audio_async_profile') is True and env.get('RC_AUDIO_ASYNC_PROFILE') != '1':
        errors.append('Requested audio worker profiling did not reach the game client')
    if performance is not None and performance.get('extract_profile') is True and env.get('RC_EXTRACT_PROFILE') != '1':
        errors.append('Requested extraction profiling did not reach the game client')
    if performance is not None and performance.get('extract_single_thread') is True and env.get('RC_EXTRACT_SINGLE_THREAD') != '1':
        errors.append('Requested serial extraction did not reach the game client')
    if performance is not None and performance.get('moby_prefetch') is True and env.get('RC_MOBY_PREFETCH') != '1':
        errors.append('Requested scheduler prefetch did not reach the game client')
    if performance is not None and performance.get('parallel_poses') is True and env.get('RC_PARALLEL_POSES') != '1':
        errors.append('Requested parallel poses did not reach the game client')
    if performance is not None and performance.get('pipeline_trace') is True and env.get('RC_PIPELINE_TRACE') != '1':
        errors.append('Requested pipeline trace did not reach the game client')
    if performance is not None and performance.get('async_pipelines') is True and env.get('RC_PIPELINE_SYNC') != '0':
        errors.append('Requested asynchronous pipeline compilation did not reach the game client')
    if performance is not None and performance.get('gl_shader_trace') is True and 'wgpu_hal::gles::device=debug' not in env.get('RUST_LOG', ''):
        errors.append('Requested GL shader trace did not reach the game client')
    if performance is not None and performance.get('moby_prewarm') is True and env.get('RC_MOBY_PREWARM') != '1':
        errors.append('Requested moby prewarm did not reach the game client')
    if performance is not None and performance.get('moby_prewarm') is True and not re.search(r'moby prewarm: exact main-view additive pipeline .* ready', text):
        errors.append('Requested moby prewarm did not reach its exact ready pipeline')
    if performance is not None and performance.get('three_tick_budget') is True and (
            env.get('RC_THREE_TICK_BUDGET') != '1' or 'experimental: at most three gameplay ticks per slow render frame' not in text):
        errors.append('Requested three-tick gameplay budget did not reach the game client')
    if performance is not None and performance.get('recover_frame_debt') is True and (
            env.get('RC_RECOVER_FRAME_DEBT') != '1' or 'experimental: bounded gameplay frame-debt recovery enabled' not in text
            or 'experimental: at most three gameplay ticks per slow render frame' not in text):
        errors.append('Requested frame-debt recovery did not reach the game client')
    if performance is not None and performance.get('recover_gentle') is True and (
            env.get('RC_RECOVER_GENTLE') != '1' or 'experimental: gradual frame-debt recovery enabled' not in text
            or 'experimental: at most three gameplay ticks per slow render frame' not in text
            or 'audio: experimental gradual recovery may raise pitch by up to 10%' not in text):
        errors.append('Requested gradual clock/audio recovery did not reach the game client')
    if performance is not None and performance.get('seed_umbris_bolt_parts') is True and env.get('RC_SEED_UMBRIS_BOLT_PARTS') != '1':
        errors.append('Requested Umbris bolt sharing did not reach the game client')
    if performance is not None and performance.get('defer_late_pipeline_trims') is True and env.get('RC_DEFER_LATE_PIPELINE_TRIMS') != '1':
        errors.append('Requested late pipeline trim deferral did not reach the game client')
    if performance is not None and performance.get('trim_scene_plugins') is True and env.get('RC_TRIM_UNUSED_SCENE_PLUGINS') != '1':
        errors.append('Requested unused scene-plugin trim did not reach the game client')
    if performance is not None and performance.get('trim_unused_text') is True and env.get('RC_TRIM_UNUSED_TEXT') != '1':
        errors.append('Requested unused text-system trim did not reach the game client')
    if performance is not None and performance.get('tie_cap_200') is True and env.get('RC_TIE_MAX_DISTANCE') != '200':
        errors.append('Requested static-prop distance cap did not reach the game client')
    if performance is not None and performance.get('tie_cap_120') is True and env.get('RC_TIE_MAX_DISTANCE') != '120':
        errors.append('Requested static-prop distance cap did not reach the game client')
    if performance is not None and performance.get('tie_cap_100') is True and env.get('RC_TIE_MAX_DISTANCE') != '100':
        errors.append('Requested static-prop distance cap did not reach the game client')
    if performance is not None and performance.get('tie_cap_160') is True and env.get('RC_TIE_MAX_DISTANCE') != '160':
        errors.append('Requested static-prop distance cap did not reach the game client')
    if performance is not None and performance.get('tie_cap_planets') is True:
        for field, variable in (('moby_prewarm', 'RC_MOBY_PREWARM'),
                                ('moby_fade_prewarm', 'RC_MOBY_FADE_PREWARM'),
                                ('moby_translucent_prewarm', 'RC_MOBY_TRANSLUCENT_PREWARM'),
                                ('moby_ordinary_prewarm', 'RC_MOBY_ORDINARY_PREWARM'),
                                ('grid_height_uniform', 'RC_GRID_HEIGHT_UNIFORM'),
                                ('world_index_relevant_keys', 'RC_WORLD_INDEX_RELEVANT_KEYS'),
                                ('terrain_u16', 'RC_EXPERIMENTAL_TFRAG_U16'),
                                ('prop_simplify', 'RC_EXPERIMENTAL_PROP_SIMPLIFY'),
                                ('tie_guarded_hold', 'RC_TIE_GUARDED_HOLD'),
                                ('parallel_poses', 'RC_PARALLEL_POSES')):
            if performance.get(field) is False and env.get(variable) != '0':
                errors.append(f'Explicitly disabled {field} did not reach the game client')
        cap = {4: 120, 7: 120, 11: 120, 12: 200, 13: 200, 16: 200, 18: 120}.get(level)
        marker = (f'experimental: distant static props capped at {cap} units (level {level}, policy PlanetPerformance)'
                  if cap is not None else f'experimental: distant static props uncapped (level {level}, policy PlanetPerformance)')
        if env.get('RC_TIE_MAX_DISTANCE') != 'planet-performance' or marker not in text:
            errors.append('Requested planet-specific prop distance policy did not activate for this level')
        if (level in (4, 5, 7, 11, 12, 13, 16, 18) and performance.get('world_index_relevant_keys') is not False
                and 'experimental: static-world index selections use relevant dependencies' not in text):
            errors.append('Requested planet-specific static-world selection cache did not activate')
        if performance.get('moby_prewarm') is not False:
            additive = performance.get('moby_prewarm', level in (2, 5, 7, 8, 11, 15, 16))
            fade = additive and performance.get('moby_fade_prewarm', level in (2, 5, 7, 8, 11, 15, 16))
            translucent = (level in (8, 11, 15, 16) and fade
                           and performance.get('moby_translucent_prewarm', level in (11, 15)))
            marker = (f'moby prewarm: planet-performance level {level} '
                      f'additive={str(additive).lower()} fade={str(fade).lower()} '
                      f'translucent={str(translucent).lower()}')
            if marker not in text:
                errors.append('Requested planet-specific prewarm policy did not activate for this level')
    if performance is not None and performance.get('kalebo_selective_prop_cap') is True and (
            env.get('RC_KALEBO_SELECTIVE_PROP_CAP') != '1'
            or 'experimental: selectively shortened Kalebo prop distances' not in text):
        errors.append('Requested Kalebo selective prop cap did not activate in the game client')
    if performance is not None and performance.get('grid_height_uniform') is True and env.get('RC_GRID_HEIGHT_UNIFORM') != '1':
        errors.append('Requested Rilgar grid uniform height did not reach the game client')
    if (performance is not None and performance.get('tie_cap_planets') is True and level == 5
            and not performance.get('omit_sea')
            and performance.get('grid_height_uniform') is not False
            and 'experimental: Rilgar liquid grid uses live uniform height' not in text):
        errors.append('Requested planet-specific Rilgar grid policy did not activate')
    if performance is not None and performance.get('world_index_relevant_keys') is True and env.get('RC_WORLD_INDEX_RELEVANT_KEYS') != '1':
        errors.append('Requested static-world selection cache did not reach the game client')
    if performance is not None and performance.get('fresh_world_indices') is True and (
            env.get('RC_WORLD_INDEX_FRESH') != '1' or 'fresh_world_indices=1' not in text):
        errors.append('Requested fresh world-index allocations did not reach the game client profile')
    if (performance is not None and performance.get('tie_cap_planets') is True
            and performance.get('fresh_world_indices') is False and env.get('RC_WORLD_INDEX_FRESH') != '0'):
        errors.append('Explicitly disabled fresh_world_indices did not reach the game client')
    if (performance is not None and performance.get('tie_cap_planets') is True and level in (2, 3, 6, 12, 13, 15, 16, 18)
            and performance.get('fresh_world_indices') is None
            and f'experimental: planet world-index allocation level {level} fresh=true' not in text):
        errors.append('Requested planet preset did not select fresh world-index allocations')
    if performance is not None and performance.get('fixed_prop_u16_indices') is True and (
            env.get('RC_FIXED_PROP_U16_INDICES') != '1'
            or 'experimental: fixed baked prop u16 indices enabled' not in text):
        errors.append('Requested fixed prop u16 indices did not activate')
    if (performance is not None and performance.get('tie_cap_planets') is True
            and planet_policy_includes(performance, 'prop_u16', level, (2, 5, 6, 7, 8, 9, 11, 12, 13, 15, 16, 18))
            and performance.get('fixed_prop_u16_indices') is not False
            and 'experimental: fixed baked prop u16 indices enabled' not in text):
        errors.append('Requested planet preset did not select fixed prop u16 indices')
    if performance is not None and performance.get('prop_simplify') is True and (
            env.get('RC_EXPERIMENTAL_PROP_SIMPLIFY') != '1'
            or 'experimental: simplified baked prop geometry' not in text):
        errors.append('Requested experimental prop simplification did not activate')
    if (performance is not None and performance.get('tie_cap_planets') is True and level in (9, 15, 16)
            and performance.get('prop_simplify') is None
            and (env.get('RC_EXPERIMENTAL_PROP_SIMPLIFY') != 'auto'
                 or 'experimental: simplified baked prop geometry' not in text)):
        errors.append('Qualified planet prop simplification did not activate')
    if performance is not None and performance.get('mesh_slab_shared') is True and (
            env.get('RC_MESH_SLAB_SHARED') != '1'
            or not re.search(r'GL mesh buffers: dedicated allocation threshold [1-9][0-9]* bytes', text)):
        errors.append('Requested shared mesh slab allocation did not activate')
    if performance is not None and performance.get('packed_tfrag') is True and (
            env.get('RC_EXPERIMENTAL_PACKED_TFRAG') != '1'
            or 'experimental: packed baked terrain vertex layout (28 bytes)' not in text):
        errors.append('Requested packed terrain layout did not activate')
    if performance is not None and performance.get('terrain_u16') is True and (
            env.get('RC_EXPERIMENTAL_TFRAG_U16') != '1'
            or 'experimental: fixed LOD1 terrain U16 compacted ' not in text):
        errors.append('Requested terrain u16 compaction did not activate')
    if (performance is not None and performance.get('tie_cap_planets') is True
            and planet_policy_includes(performance, 'terrain_u16', level, (2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 16, 18))
            and (performance.get('terrain_lod1') is True or
                 planet_policy_includes(performance, 'lod1', level, (2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 16, 18)))
            and performance.get('terrain_lod1') is not False
            and performance.get('terrain_u16') is not False
            and 'experimental: fixed LOD1 terrain U16 compacted ' not in text):
        errors.append('Requested planet preset did not select LOD1 terrain u16 compaction')
    if performance is not None and performance.get('prop_simplify_split_groups') is True and env.get('RC_PROP_SIMPLIFY_SPLIT_GROUPS') != '1':
        errors.append('Requested split prop groups did not reach the game client')
    if performance is not None and performance.get('tie_guarded_hold') is True and env.get('RC_TIE_GUARDED_HOLD') != '1':
        errors.append('Requested guarded prop hold did not reach the game client')
    if performance is not None and performance.get('world_lod_motion_hold') is True and (
            env.get('RC_WORLD_LOD_MOTION_HOLD') != '1'
            or 'experimental: tie world LODs held for one small-motion frame' not in text
            or 'experimental: terrain world LODs held for one small-motion frame' not in text):
        errors.append('Requested world LOD motion hold did not activate for tie and terrain')
    if performance is not None and performance.get('sea_skip_pool_l2') is True and env.get('RC_SEA_SKIP_POOL_L2') != '1':
        errors.append('Requested pool sea layer omission did not reach the game client')
    if performance is not None and performance.get('ocean_hold') is True and env.get('RC_OCEAN_HOLD') != '1':
        errors.append('Requested ocean mesh reuse did not reach the game client')
    if performance is not None and performance.get('pool_motion_bank') is True and env.get('RC_POOL_MOTION_BANK') != '1':
        errors.append('Requested pool motion bank did not reach the game client')
    if performance is not None and performance.get('moby_fade_prewarm') is True and env.get('RC_MOBY_FADE_PREWARM') != '1':
        errors.append('Requested moby fade prewarm did not reach the game client')
    if performance is not None and performance.get('moby_translucent_prewarm') is True and (
            env.get('RC_MOBY_TRANSLUCENT_PREWARM') != '1'
            or 'moby fade prewarm: exact main-view EffectTested { aref: 96 } pipeline ready' not in text
            or 'moby fade prewarm: exact main-view EffectLowAlpha { aref: 96 } pipeline ready' not in text):
        errors.append('Requested translucent moby pipelines did not both become ready')
    ordinary_required = (performance is not None and (performance.get('moby_ordinary_prewarm') is True
        or (level == 15 and performance.get('tie_cap_planets') is True
            and all(performance.get(name) is not False for name in
                    ('moby_prewarm', 'moby_fade_prewarm', 'moby_translucent_prewarm', 'moby_ordinary_prewarm')))))
    if ordinary_required and (
            (performance.get('moby_ordinary_prewarm') is True and env.get('RC_MOBY_ORDINARY_PREWARM') != '1')
            or any(f'moby fade prewarm: exact main-view {name} {{ aref: 96 }} pipeline ready' not in text
                   for name in ('OpaqueTested', 'LateTested', 'ColorOnlyLowAlpha'))):
        errors.append('Requested ordinary moby pipelines did not all become ready')
    if performance is not None and performance.get('sparse_attach_palette') is True and (
            env.get('RC_SPARSE_ATTACH_PALETTE') != '1'
            or 'experimental: attachment palette sparse uploads enabled' not in text):
        errors.append('Requested sparse attachment palette was not enabled')
    if performance is not None and performance.get('terrain_lod1') is True and 'handheld baked terrain: fixed retail LOD1 geometry' not in text:
        errors.append('Requested terrain LOD1 geometry was not selected')
    if (performance is not None and performance.get('tie_cap_planets') is True
            and planet_policy_includes(performance, 'lod1', level, (2, 3, 4, 5, 6, 7, 8, 9, 11, 12, 13, 16, 18))
            and performance.get('terrain_lod1') is not False
            and 'handheld baked terrain: fixed retail LOD1 geometry' not in text):
        errors.append('Requested planet preset did not select terrain LOD1')
    if performance is not None and performance.get('whole_system_timings') is True and env.get('RC_WHOLE_SYSTEM_TIMINGS') != '1':
        errors.append('Requested whole-system timings did not reach the game client')
    image = root / 'frame.png'
    if image.is_file() and not image.is_symlink():
        with Image.open(image) as picture:
            dimensions = picture.size
            colors = picture.convert('RGB').getcolors(640 * 480 + 1) if dimensions == (640, 480) else None
        write_json(run / 'game-image.json', {'sha256': sha256(image), 'size': list(dimensions), 'unique_colors': len(colors) if colors else None, 'visual_review': 'Required separately; dimensions/color counts do not establish scene correctness'})
        if dimensions != (640, 480) or not colors or len(colors) < 128:
            errors.append('Game capture has unexpected dimensions or is nearly blank')
    else:
        errors.append('No completed full-game capture')
    if performance is not None:
        errors += check_performance(run, root, performance, exploratory=exploratory_session is not None)
    return errors


def post_start_present_windows(log):
    """Existing present windows ending after the measurement-start marker.

    The first window can straddle the marker; this does not add instrumentation.
    """
    _, marker, after = log.partition('performance window:')
    if not marker:
        return None
    return [float(x) for x in re.findall(r'GLES completed presents: ([0-9.]+)/s;', after)]


def check_performance(run, root, requested, *, exploratory=False, physical=True, log_name='client.log'):
    import math
    path = root / 'performance.json'
    if not path.is_file() or path.is_symlink():
        return ['No normal-clock performance report']
    try:
        report = json.loads(path.read_text())
        intervals = report['frame_intervals_ms']
        if (report.get('schema') != 1 or report.get('kind') != 'rerac-normal-clock-performance'
                or any(type(report.get(key)) not in (int,float) or not math.isfinite(report[key]) for key in ['seconds','fps','game_hz'])
                or not isinstance(intervals, list) or not intervals
                or not all(type(x) in (float,int) and math.isfinite(x) and x > 0 for x in intervals)
                or report['frames'] != len(intervals) or report['seconds'] < requested['seconds']
                or abs(sum(intervals) / 1000 - report['seconds']) > .001
                or abs(report['fps'] - len(intervals) / report['seconds']) > .001
                or abs(report['game_hz'] - report['game_ticks'] / report['seconds']) > .001):
            raise ValueError('Inconsistent raw timing window')
        # Synchronized GPU diagnostics may run after the immutable timing report.
        # Only independent present windows before measurement completion count.
        normal_log = (root/log_name).read_text().partition('performance complete:')[0]
        simulation = re.findall(r'performance simulation: (\d+) Game::counter ticks / ([0-9.]+)s = ([0-9.]+) Hz; fixed-schedule ticks (\d+);', normal_log)
        unavailable = re.findall(r'performance simulation: unavailable Game::counter discontinuity / ([0-9.]+)s; fixed-schedule ticks (\d+);', normal_log)
        if len(simulation) + len(unavailable) != 1:
            raise ValueError('Expected exactly one actual game-counter timing record')
        reason = None
        actual_ticks = None
        actual_hz = None
        if simulation:
            ticks, actual_seconds, logged_hz, fixed_ticks = simulation[0]
            numeric_hz = int(ticks) / report['seconds']
            if abs(float(logged_hz) - numeric_hz) > .000501:
                raise ValueError('Actual game counter does not match the timing window')
            actual_ticks, actual_hz = int(ticks), numeric_hz
            # Older binaries only report endpoint subtraction. A logged
            # in-window death reload makes that value unreliable too.
            _, marker, measured_log = normal_log.rpartition('performance window:')
            if marker and 'gameplay: death reload' in measured_log:
                reason = 'Game::counter reset during a death reload'
                actual_ticks = actual_hz = None
        else:
            actual_seconds, fixed_ticks = unavailable[0]
            reason = 'Game::counter discontinuity observed during measurement'
        if abs(float(actual_seconds) - report['seconds']) > .000001 or int(fixed_ticks) != report['game_ticks']:
            raise ValueError('Actual game counter does not match the timing window')
        presents = [float(x) for x in re.findall(r'GLES completed presents: ([0-9.]+)/s;', normal_log)]
        met = report['fps'] > 30 and 57 <= report['game_hz'] <= 63 and actual_hz is not None and 57 <= actual_hz <= 63 and len(presents) >= 3 and all(x > 30 for x in presents[-3:])
        audio_enabled = requested.get('audio') is True
        write_json(run/'performance-result.json', {'requested':requested,'report':report,'actual_game_ticks':actual_ticks,'actual_game_hz':actual_hz,'actual_game_unavailable_reason':reason,'present_windows_fps':presents,'post_start_present_windows_fps':post_start_present_windows(normal_log),'target_met':met and physical and audio_enabled and not requested.get('omit_sea', False) and not requested.get('omit_ties', False) and not requested.get('suppress_tie_raster', False) and not requested.get('suppress_tie_vertices', False) and not requested.get('position_only_tie', False) and not requested.get('clip_tie_depth', False) and not requested.get('fixed_tie_mip', False) and not requested.get('approx_tie_fog', False) and not requested.get('fixed_prop_u16_indices', False) and not requested.get('terrain_u16', False) and not requested.get('prop_simplify', False) and not requested.get('mesh_slab_shared', False) and not requested.get('packed_tfrag', False) and not requested.get('tie_guarded_hold', False) and not requested.get('no_light', False) and not requested.get('recover_frame_debt', False) and not requested.get('recover_gentle', False),'exploratory':exploratory,'physical':physical,'measured_target_conditions':met,'audio_enabled':audio_enabled,'scope':'Normal-clock scene with actual Game::counter speed when continuous and independent successful HAL-call windows; game data not rechecked; physical speaker playback, scanout and all-level acceptance remain unverified; sea or prop omission, unreviewed u16 prop indices, guarded prop holding, unlit rendering and unreviewed frame-debt recovery are diagnostic only'})
        if exploratory or met: return []
        if reason: return ['Actual game speed unavailable: ' + reason]
        return ['Normal-clock device performance has not met >30 FPS with correct game speed and three corroborating present windows']
    except (KeyError,TypeError,ValueError,ZeroDivisionError) as error:
        return ['Malformed normal-clock performance report: '+str(error)]
