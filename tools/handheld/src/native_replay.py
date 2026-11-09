"""Replay explicit native renderer inputs without guessing ambient switches.

Run inside rerac-dev. Use --candidate to reuse a frozen build or --build to
build a fresh candidate from the same saved inputs. The baseline must have a
native input receipt; older runs require an explicit ordinary test ticket.
"""

import argparse
import json
import os
from pathlib import Path
import subprocess

REPO = Path(__file__).resolve().parents[3]

# Deliberately limited to options consumed by the native renderer. Do not
# record arbitrary environment variables or infer options from resolved paths.
NATIVE_OPTIONS = frozenset(('''
APPROX_TIE_FOG ASYNC_PIPELINES AUDIO_ASYNC AUDIO_ASYNC_PROFILE AUDIO_LINEAR
AUDIO_PROFILE AUDIO_TRACE AUDIO_WAV CLIP_TIE_DEPTH DEFER_LATE_PIPELINE_TRIMS DENSE_DYNAMIC_PALETTE DENSE_DYNAMIC_VARIABLE DIRECT_PRESENT DISABLE_GIZMOS
EXTRACT_PROFILE EXTRACT_SINGLE_THREAD FAST_EFFECTS FIXED_PROP_U16_INDICES
FIXED_TIE_MIP GRID_HEIGHT_UNIFORM KALEBO_SELECTIVE_PROP_CAP LARGE_RETAINED_FX
MESHOPT_QUARTER MESHOPT_QUARTER_ERROR MESHOPT_UPDATE MESH_REUSE_INDEX MESH_REUSE_VERTEX MESH_SLAB_SHARED MINIMAL_DETAIL MOBY_BUILD_TRACE MOBY_FADE_PREWARM
MOBY_ORDINARY_PREWARM MOBY_PREFETCH MOBY_PREWARM MOBY_TRANSLUCENT_PREWARM MSAA_SWITCH NO_LIGHT
OCEAN_HOLD OMIT_SEA OMIT_SHRUBS PACKED_TFRAG PART_STATS PIPELINE_TRACE PLAY_SCRIPT PLAY_TRACE
PLANET_POLICY POOL_MOTION_BANK POSITION_ONLY_TIE PROP_SIMPLIFY_SPLIT_GROUPS PROP_SPLIT_U16 QA_CAM QA_HERO RECOVER_FRAME_DEBT
RECOVER_GENTLE REDUCE_DISTANT_SPARKS REDUCE_KALEBO_TRAFFIC REVERB_OFF
SEA_SKIP_POOL_L2 SEED_UMBRIS_BOLT_PARTS SIMPLE_SEA SIMULATED_REFRESH SPATIAL_MOBY_PALETTE
SKIP_HIDDEN_HERO_PALETTE SKY_BATCH SPARSE_ATTACH_PALETTE SUPPRESS_TIE_RASTER TERRAIN_LOD1 TERRAIN_U16
SUPPRESS_TIE_VERTICES THREE_TICK_BUDGET TIE_CAP_120 TIE_CAP_200 TIE_GUARDED_HOLD
TIE_MAX_DISTANCE TIE_PLANET_CAPS TRIM_UNUSED_POSTPROCESS TRIM_UNUSED_SCENE_PLUGINS
TRIM_UNUSED_TEXT WORLD_INDEX_FRESH WORLD_INDEX_RELEVANT_KEYS WORLD_LOD_MOTION_HOLD
''').split())
NATIVE_OPTIONS = frozenset('RERAC_NATIVE_' + name for name in NATIVE_OPTIONS)
NATIVE_AUDIO_FLAGS = frozenset('RERAC_NATIVE_' + name for name in (
    'AUDIO_WAV', 'AUDIO_ASYNC', 'AUDIO_LINEAR', 'AUDIO_PROFILE', 'AUDIO_ASYNC_PROFILE', 'AUDIO_TRACE', 'REVERB_OFF'))


def validate_options(options):
    if not isinstance(options, dict) or set(options) - NATIVE_OPTIONS:
        raise ValueError('Native replay has unsupported option names')
    if any(not isinstance(value, str) or len(value) > 1024 or '\0' in value or '\n' in value or '\r' in value
           for value in options.values()):
        raise ValueError('Invalid bounded native option value')
    if any(value not in ('0', '1') for name, value in options.items() if name in NATIVE_AUDIO_FLAGS):
        raise ValueError('Native audio switches must be 0 or 1; the runner chooses the WAV output path')
    return dict(options)


def capture_options(environment):
    return validate_options({name: environment[name] for name in NATIVE_OPTIONS if name in environment})


def prepare(baseline, candidate, *, set_options=None, unset_options=(), capture_frame=None, seconds=None, height=None, level=None, profile_world_lods=False, inherited=None):
    baseline = Path(baseline).resolve(strict=True)
    if not baseline.is_relative_to(REPO / 'work/handheld'):
        raise ValueError('Native replay baseline must be an owned handheld run')
    receipt = baseline / 'native-input-options.json'
    if receipt.is_symlink() or not receipt.is_file():
        raise ValueError('Baseline has no native input receipt; use an explicit native ticket')
    saved = json.loads(receipt.read_text())
    if not isinstance(saved, dict) or saved.get('schema') != 1 or set(saved) != {'schema', 'options'}:
        raise ValueError('Invalid native input receipt')
    options = validate_options(saved['options'])
    replacements = validate_options(set_options or {})
    unset = set(unset_options)
    if unset - NATIVE_OPTIONS or unset & set(replacements):
        raise ValueError('Invalid or conflicting native overrides')
    for name in unset:
        options.pop(name, None)
    options.update(replacements)
    request = json.loads((baseline / 'request.json').read_text())
    if not isinstance(request, dict):
        raise ValueError('Invalid native replay request')
    argv = request.get('argv')
    if not isinstance(argv, list) or not argv or argv[0] != 'vertex-data-render' or any(not isinstance(x, str) for x in argv):
        raise ValueError('Native replay requires a vertex-data-render request')
    argv = list(argv)
    if level is not None:
        if type(level) is not int or not 0 <= level < 19:
            raise ValueError('Invalid native game level')
        positions = [i for i, item in enumerate(argv) if item == '--level']
        if len(positions) != 1 or positions[0] + 1 >= len(argv):
            raise ValueError('Malformed baseline level argument')
        argv[positions[0] + 1] = str(level)
    if profile_world_lods:
        positions = [i for i, item in enumerate(argv) if item == '--world-lods']
        if len(positions) > 1 or positions and positions[0] + 1 >= len(argv):
            raise ValueError('Malformed baseline world-lods argument')
        if positions:
            del argv[positions[0]:positions[0] + 2]
    positions = [i for i, item in enumerate(argv) if item == '--candidate']
    if len(positions) > 1 or positions and positions[0] + 1 >= len(argv):
        raise ValueError('Malformed baseline candidate argument')
    if positions:
        del argv[positions[0]:positions[0] + 2]
    if capture_frame is not None and seconds is not None:
        raise ValueError('Choose either a native capture frame or timed run')
    if capture_frame is not None or seconds is not None:
        if capture_frame is not None and (type(capture_frame) is not int or not 1 <= capture_frame <= 3000):
            raise ValueError('Invalid native capture frame')
        if seconds is not None and (type(seconds) is not int or not 10 <= seconds <= 1800):
            raise ValueError('Invalid native performance duration')
        for flag in ('--performance-seconds', '--capture-frame'):
            positions = [i for i, item in enumerate(argv) if item == flag]
            if len(positions) > 1 or positions and positions[0] + 1 >= len(argv):
                raise ValueError('Malformed native capture argument')
            if positions:
                del argv[positions[0]:positions[0] + 2]
        argv += (['--capture-frame', str(capture_frame)] if capture_frame is not None
                 else ['--performance-seconds', str(seconds)])
    if height is not None:
        if type(height) is not int or height not in (160, 192, 240, 300, 360, 416, 480):
            raise ValueError('Invalid native render height')
        positions = [i for i, item in enumerate(argv) if item == '--render-height']
        if len(positions) > 1 or positions and positions[0] + 1 >= len(argv):
            raise ValueError('Malformed baseline render-height argument')
        if positions:
            del argv[positions[0]:positions[0] + 2]
        argv += ['--render-height', str(height)]
    if candidate is not None:
        argv += ['--candidate', str(candidate)]
    environment = {key: value for key, value in (inherited if inherited is not None else os.environ).items()
                   if not key.startswith('RERAC_NATIVE_')}
    environment.update(options)
    return argv, options, environment


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline')
    candidate = parser.add_mutually_exclusive_group(required=True)
    candidate.add_argument('--candidate', help='Replay against an existing frozen candidate')
    candidate.add_argument('--build', action='store_true', help='Build a fresh candidate with the saved inputs')
    parser.add_argument('--set', action='append', default=[], metavar='NAME=VALUE')
    parser.add_argument('--unset', action='append', default=[], metavar='NAME')
    timing = parser.add_mutually_exclusive_group()
    timing.add_argument('--capture-frame', type=int, help='Replace performance timing with a deterministic visual frame')
    timing.add_argument('--seconds', type=int, help='Replace capture or saved timing with a normal-clock timed run')
    parser.add_argument('--height', type=int, help='Override the saved render height')
    parser.add_argument('--level', type=int, help='Override the saved game level')
    parser.add_argument('--profile-world-lods', action='store_true', help='Use the frozen profile rather than a saved cache-control diagnostic')
    parser.add_argument('--run', action='store_true')
    args = parser.parse_args()
    replacements = {}
    for item in args.set:
        if '=' not in item:
            parser.error('Expected --set NAME=VALUE')
        name, value = item.split('=', 1)
        if name in replacements:
            parser.error('Duplicate native override')
        replacements[name] = value
    try:
        argv, options, environment = prepare(args.baseline, args.candidate,
            set_options=replacements, unset_options=args.unset, capture_frame=args.capture_frame, seconds=args.seconds, height=args.height, level=args.level,
            profile_world_lods=args.profile_world_lods)
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as error:
        parser.error(str(error))
    print(json.dumps({'argv': argv, 'native_options': options}, indent=2), flush=True)
    if args.run:
        raise SystemExit(subprocess.run(['cargo', 'xtask', 'test-handheld', *argv], env=environment, check=False).returncode)


if __name__ == '__main__':
    main()
