#!/usr/bin/env python3
"""Run a gated native ON/OFF comparison without an interactive handoff.

Run inside rerac-dev, with the normal shared benchmark environment already set:
  python3 tools/handheld/native_pair.py --switch RERAC_NATIVE_EXAMPLE \
    --marker 'experimental: example' --gate early --frame-summary 'visible world indices:' \
    -- vertex-data-render --fixture-reference work/handheld/... --level 11 ...

The normal handheld harness owns both runs and their audits. This supervisor
uses only its reported ON path and retains the same frozen candidate for OFF.
"""

import argparse
import json
import os
from pathlib import Path
import re
import select
import signal
import subprocess
import sys
import time


RUN_LINE = re.compile(r'^handheld (vertex-data-render|storage-render|device-game): (.+)$')
WINDOW = 'performance window: '


def active_in_gate(log, marker, gate, summary, intervals):
    """Use a conservative upper bound from existing 60-frame summaries."""
    lines = log.splitlines()
    start = next((i for i, line in enumerate(lines) if WINDOW in line), None)
    hits = [i for i, line in enumerate(lines) if marker in line]
    if not hits:
        return False
    if gate == 'any':
        return True
    if start is None:
        return False
    if hits[0] < start:
        return True
    if not summary or not any(summary in line for line in lines[start:]):
        return False
    # The last summary may straddle the window boundary. Include a full
    # additional block, so a hit near the boundary fails closed if uncertain.
    blocks = sum(summary in line for line in lines[start:hits[0]]) + 1
    count = blocks * 60
    return len(intervals) >= count and sum(intervals[:count]) <= 5000.0


def run_harness(args, env):
    proc = subprocess.Popen(['cargo', 'xtask', 'test-handheld', *args], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, bufsize=1, start_new_session=True)
    run_path = None
    duplicate = False
    assert proc.stdout is not None
    try:
        for line in proc.stdout:
            print(line, end='', flush=True)
            match = RUN_LINE.fullmatch(line.rstrip('\n'))
            if match:
                if run_path is not None or match.group(1) != args[0]:
                    duplicate = True
                else:
                    run_path = Path(match.group(2))
        code = proc.wait()
    except BaseException:
        # main.py handles SIGTERM by interrupting run_logged, which terminates
        # its separate game process group. Keep the group leader unreaped
        # while waiting for its inherited output pipe to close.
        handled = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)
        prior = {sig: signal.signal(sig, signal.SIG_IGN) for sig in handled}
        try:
            # If wait() already reaped the leader, its process-group ID may
            # have been reused; never signal it by stale numeric ID.
            if proc.returncode is None:
                try:
                    os.killpg(proc.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass
                deadline = time.monotonic() + 8.0
                closed = False
                while (remaining := deadline - time.monotonic()) > 0:
                    ready, _, _ = select.select([proc.stdout], [], [], remaining)
                    if not ready:
                        break
                    if not os.read(proc.stdout.fileno(), 8192):
                        closed = True
                        break
                if not closed:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
            proc.wait()
        finally:
            for sig, handler in prior.items():
                signal.signal(sig, handler)
        raise
    if code != 0 or run_path is None or duplicate:
        raise RuntimeError(f'harness failed or did not report a run (exit {code})')
    root = (Path.cwd() / 'work/handheld').resolve()
    run_path = run_path.resolve()
    if not run_path.is_relative_to(root) or run_path.parent != root:
        raise RuntimeError('harness reported a run outside work/handheld')
    result = json.loads((run_path / 'result.json').read_text())
    if result.get('passed') is not True or result.get('lane') != args[0]:
        raise RuntimeError('harness run did not pass its existing audit')
    return run_path


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--switch', required=True, help='RERAC_NATIVE_* environment switch (ON=1, OFF unset)')
    parser.add_argument('--marker', required=True, help='ordinary ON log activation marker')
    parser.add_argument('--gate', choices=('any', 'early'), required=True,
                        help='marker anywhere, or during warmup/first five measured seconds')
    parser.add_argument('--frame-summary', help='existing 60-frame log summary for conservative early timing')
    parser.add_argument('--candidate', type=Path, help='reuse an existing frozen native candidate for both runs')
    parser.add_argument('harness', nargs=argparse.REMAINDER, help='native test-handheld arguments after --')
    opt = parser.parse_args(argv)
    args = opt.harness[1:] if opt.harness[:1] == ['--'] else opt.harness
    if not re.fullmatch(r'RERAC_NATIVE_[A-Z0-9_]+', opt.switch):
        parser.error('--switch must name a RERAC_NATIVE_* switch')
    if not opt.marker.strip():
        parser.error('--marker must not be empty')
    if not args or args[0] not in ('vertex-data-render', 'storage-render'):
        parser.error('provide a native renderer lane after --')
    if any(arg.startswith('--') and len(arg.split('=', 1)[0]) > 2
           and any(managed.startswith(arg.split('=', 1)[0]) for managed in ('--candidate', '--repeat'))
           for arg in args):
        parser.error('candidate and repeat are managed by this pair')
    if opt.gate == 'early' and (not opt.frame_summary or not opt.frame_summary.strip()):
        parser.error('--gate early requires a 60-frame --frame-summary')
    candidate = opt.candidate.resolve() if opt.candidate else None
    if candidate is not None:
        root = (Path.cwd() / 'work/handheld').resolve()
        if candidate.name != 'candidate' or not candidate.is_relative_to(root) or not candidate.is_dir():
            parser.error('--candidate must be a frozen candidate under work/handheld')
    on_env = os.environ.copy()
    on_env[opt.switch] = '1'
    on_args = [*args, '--candidate', str(candidate)] if candidate else args
    on = run_harness(on_args, on_env)
    # Capture-only runs have no performance report. Only the timed early gate
    # needs frame intervals; the any gate checks the activation marker alone.
    intervals = []
    if opt.gate == 'early':
        perf = json.loads((on / 'performance-result.json').read_text())
        intervals = perf['report']['frame_intervals_ms']
    if not active_in_gate((on / 'render.log').read_text(), opt.marker, opt.gate, opt.frame_summary, intervals):
        print(f'ON gate did not pass; OFF not started: {on}', flush=True)
        return 1
    candidate = candidate or on / 'candidate'
    if not candidate.is_dir():
        raise RuntimeError('passing ON run has no frozen candidate')
    off_env = os.environ.copy()
    off_env.pop(opt.switch, None)
    print(f'ON gate passed; starting OFF using {candidate}', flush=True)
    off = run_harness([*args, '--candidate', str(candidate)], off_env)
    print(f'Native pair complete: ON={on} OFF={off}', flush=True)
    return 0


if __name__ == '__main__':
    def interrupted(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGHUP, interrupted)
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print('native pair: interrupted', file=sys.stderr)
        sys.exit(130)
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
        print(f'native pair: {error}', file=sys.stderr)
        sys.exit(1)
