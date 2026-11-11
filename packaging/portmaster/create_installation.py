"""Make the small install record from already-published release receipts.

The baseline is a prior device launch request with the recorded dataset and
firmware paths. No game-data scan or runtime-image copy is performed.
"""

import argparse
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('baseline', type=Path)
    parser.add_argument('game_deployment', type=Path)
    parser.add_argument('runtime_deployment', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    request = json.loads(args.baseline.read_text())
    game = json.loads(args.game_deployment.read_text())
    runtime = json.loads(args.runtime_deployment.read_text())
    for release in (game, runtime):
        if 'device_path' not in release:
            release['device_path'] = '/mnt/sdcard/rerac/lab/releases/sha256-' + release['release_id']
        if not release['device_path'].startswith('/mnt/sdcard/rerac/lab/releases/sha256-'):
            raise ValueError('Release is not in the SD2 ReRAC release directory')
    request['executable'] = game['device_path'] + '/rerac.aarch64'
    request['executable_sha256'] = game['files']['rerac.aarch64']['sha256']
    request['seatd'] = runtime['device_path'] + '/seatd.aarch64'
    request['seatd_sha256'] = runtime['files']['seatd.aarch64']['sha256']
    # These are global play defaults. Do not carry scene-specific forced
    # LODs, scripts, diagnostics or captures across planet transitions.
    request['game']['level'] = 0
    request['game']['performance'] = {
        'seconds': 10, 'height': 480, 'aa': 'off', 'shadows': False,
        'threads': 1, 'audio': True, 'audio_async': True,
        'direct_present': True, 'minimal_detail': False, 'omit_shrubs': True,
        'disable_moby_metal': True, 'fast_effects': True, 'simple_sea': True,
        'disable_gizmos': True, 'trim_postprocess': True,
        'skip_hidden_hero_palette': True, 'sky_batch': True,
        'moby_prefetch': True, 'three_tick_budget': True,
        'tie_cap_planets': True,
        'planet_policy': {'schema': 1, 'lod1': 392188,
                          'terrain_u16': 392188, 'prop_u16': 392164},
    }
    request['allowed_frontends'] = ['rerac-launcher']
    request.pop('root', None)
    request.pop('image', None)
    request.pop('deadline', None)
    request.pop('pgo_directory', None)
    output = {'schema': 1, 'controller': runtime['device_path'] + '/runtime/launch.py',
              'request': request}
    with args.output.open('x') as file:
        json.dump(output, file, indent=2)
        file.write('\n')


if __name__ == '__main__':
    main()
