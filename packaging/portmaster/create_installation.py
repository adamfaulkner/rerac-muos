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
    # The launcher attaches its fixed performance settings on every boot.
    request['game']['level'] = 0
    request['game'].pop('performance', None)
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
