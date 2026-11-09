#!/usr/bin/env python3
"""Chain a predecided physical ON/OFF pair using the existing run gates.

Run inside rerac-handheld-device with the enrolled RC_HANDHELD_HOST and normal
device environment already set. Both runs use the same frozen candidates and
baseline settings. OFF starts only after ON passes its existing audit and the
specified ordinary client-log activation marker appears.
"""

import argparse
import os
from pathlib import Path
import signal
import sys

import benchmark_command
from native_pair import run_harness


def run_pair(baseline, candidate, runtime, switch, marker, *, level=None, seconds=None,
             enable=(), disable=(), play_script=None, opposite=None):
    if switch not in benchmark_command.ENV_OPTIONS or switch in enable or switch in disable:
        raise ValueError('The switch must be a known option, separate from common options')
    if not marker.strip():
        raise ValueError('A nonempty ON activation marker is required')
    if opposite is not None and (opposite not in benchmark_command.ENV_OPTIONS
            or opposite == switch or opposite in enable or opposite in disable):
        raise ValueError('The opposite option must be known and separate from other options')
    common = dict(level=level, seconds=seconds, play_script=play_script)
    on = benchmark_command.prepare(baseline, candidate, runtime,
        enable=[*enable, switch], disable=[*disable, *([opposite] if opposite else [])], **common)
    off = benchmark_command.prepare(baseline, candidate, runtime,
        enable=[*enable, *([opposite] if opposite else [])], disable=[*disable, switch], **common)
    on_env = {**os.environ, **on['environment']}
    off_env = {**os.environ, **off['environment']}
    on_path = run_harness(on['argv'], on_env)
    log = (on_path / 'device/client.log').read_text()
    if marker not in log:
        raise RuntimeError(f'ON activation marker absent; OFF not started: {on_path}')
    print(f'ON gate passed; starting OFF with the same candidates: {on_path}', flush=True)
    off_path = run_harness(off['argv'], off_env)
    print(f'Device pair complete: ON={on_path} OFF={off_path}', flush=True)
    return on_path, off_path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--runtime-candidate', type=Path, required=True)
    parser.add_argument('--switch', required=True, choices=benchmark_command.ENV_OPTIONS)
    parser.add_argument('--opposite', choices=benchmark_command.ENV_OPTIONS,
                        help='mutually exclusive option enabled only for OFF')
    parser.add_argument('--marker', required=True)
    parser.add_argument('--level', type=int)
    parser.add_argument('--seconds', type=int)
    parser.add_argument('--play-script')
    parser.add_argument('--enable', action='append', default=[], choices=benchmark_command.ENV_OPTIONS)
    parser.add_argument('--disable', action='append', default=[], choices=benchmark_command.ENV_OPTIONS)
    opt = parser.parse_args(argv)
    try:
        run_pair(opt.baseline, opt.candidate, opt.runtime_candidate, opt.switch, opt.marker,
                 level=opt.level, seconds=opt.seconds, enable=opt.enable,
                 disable=opt.disable, play_script=opt.play_script, opposite=opt.opposite)
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        print(f'device pair: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    def interrupted(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGHUP, interrupted)
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print('device pair: interrupted', file=sys.stderr)
        sys.exit(130)
