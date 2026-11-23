#!/usr/bin/env python3
"""One-command H700 test, profiling, release and installation workflows."""

import argparse
import fcntl
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / 'src'))

from common import PROFILE, REPO, new_run, require_container, run_logged, sha256, source_state, write_json
from contract import load_profile
from main import ssh_argv
from suite_report import PROFILES, compare, make_script

LAB = REPO / 'work/handheld'
CONFIG = LAB / 'workflow.json'
SUITE_CAPABILITY = 'handheld-suite-v1'
PRODUCTION_FLAGS = ['--vertex-data-textures', '--thin-lto']
# Train on different geometry, actors, water and effects without using a single
# potentially memory-heavy level as the only profile input.
TRAINING_PASSES = ((1, 7), (5, 11))


def read(path):
    return json.loads(Path(path).read_text())


def workspace_path(path, *, root=LAB):
    path = Path(path).resolve(strict=True)
    if not path.is_relative_to(root):
        raise ValueError(f'Expected a frozen artifact under {root}: {path}')
    return path


def candidate_path(value):
    path = workspace_path(value, root=REPO / 'work')
    if (path / 'production.json').is_file():
        path = workspace_path(REPO / read(path / 'production.json')['candidate'])
    elif (path / 'candidate/build-info.json').is_file():
        path /= 'candidate'
    if not (path / 'build-info.json').is_file():
        raise ValueError(f'Expected a frozen candidate or production run: {path}')
    return path


def lane(run, name, arguments=(), *, environment=None, timeout=7600):
    label = str(name)
    arg0 = name.split('-pass', 1)[0]
    argv = ['cargo', 'xtask', 'test-handheld', arg0, *map(str, arguments)]
    log = run / (label + '.log')
    print(f'{label} · {log.relative_to(REPO)}', flush=True)
    status = run_logged(argv, log, timeout=timeout, env=environment)
    marker = re.search(r'^handheld ' + re.escape(arg0) + r': (.+)$', log.read_text(errors='replace'), re.M)
    if status or not marker:
        tail = '\n'.join(log.read_text(errors='replace').splitlines()[-7:])
        raise ValueError(f'{label} failed. See {log}\n{tail}')
    path = workspace_path(marker[1])
    if read(path / 'result.json').get('passed') is not True:
        raise ValueError(f'{label} did not produce a passing receipt: {path}')
    return path


class Device:
    def __init__(self, path):
        self.config = read(path)
        self.host = os.environ.get('RC_HANDHELD_HOST') or self.config['host']
        self.key = LAB / 'access' / (hashlib.sha256(self.host.encode()).hexdigest()[:24] + '.known_hosts')
        if not self.key.is_file() or not self.key.stat().st_size:
            raise ValueError('Device must already have an enrolled SSH key')
        self.profile = load_profile(PROFILE)
        self.runtime = workspace_path(REPO / self.config['runtime_candidate'])
        self.runtime_reference = workspace_path(REPO / self.config['runtime_reference'])
        self.data_reference = workspace_path(REPO / self.config['data_reference'])
        from game_device import dataset_reference
        self.dataset = dataset_reference(self.data_reference, self.profile)
        # Inherited experimental flags would change the workload or PGO graph.
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith('RERAC_HANDHELD_') or key == 'RERAC_HANDHELD_IMAGE_ID'}
        self.env.update(RC_HANDHELD_HOST=self.host, LLVM_PROFILE_FILE='/dev/null',
                        SSHPASS=os.environ.get('RC_HANDHELD_PASSWORD', 'root'))

    def remote(self, source, output, *, timeout=30):
        argv = ssh_argv(self.host, self.key, f'timeout {timeout} python3 -B -')
        compile(source, '<handheld-workflow>', 'exec')
        with output.open('xb') as stdout, output.with_suffix(output.suffix + '.ssh.log').open('xb') as stderr:
            result = subprocess.run(argv, input=source.encode(), stdout=stdout, stderr=stderr,
                                    timeout=timeout + 15, env=self.env)
        if result.returncode:
            raise ValueError(f'Device command failed. See {stderr.name}')

    def workflow_device(self, expression, output, *, timeout=30):
        folder = Path(__file__).resolve().parent / 'src'
        source = (folder / 'device_run.py').read_text() + '\n'
        source = "globals()['__name__'] = 'workflow_device'\n" + source
        source += (folder / 'workflow_device.py').read_text() + '\n' + expression + '\n'
        self.remote(source, output, timeout=timeout)

    def state(self, path):
        self.workflow_device(f'print(json.dumps(state({self.config["session"]!r}, {self.dataset["dataset_id"]!r})))', path)
        return read(path)

    def published(self, stage):
        from deploy import candidate_files
        files = candidate_files(stage, self.profile)
        encoded = json.dumps(files, sort_keys=True, separators=(',', ':')).encode()
        return hashlib.sha256(encoded).hexdigest(), files

    def publish(self, run, stage, *, named='candidate'):
        state = self.state(run / f'{named}-device-before.json')
        release, files = self.published(stage)
        available = {row['release_id']: row for row in state['games']}
        if release not in available:
            baselines = [candidate_path(REPO / value) for value in self.config.get('delta_bases', [])]
            # The workflow's prior frozen builds are also possible bases.
            baselines += sorted(LAB.glob('*-build-*/candidate'), reverse=True)
            retained = {}
            for baseline in dict.fromkeys(baselines):
                if baseline == stage:
                    continue
                try:
                    digest, _ = self.published(baseline)
                except (OSError, ValueError, KeyError):
                    continue
                if digest in available:
                    retained[digest] = baseline
            active = Path(state['installed']).parent.name.removeprefix('sha256-')
            if len(available) >= 3:
                eligible = sorted((row for row in state['games'] if row['release_id'] != active
                                   and row['release_id'] in retained), key=lambda row: row['mtime'])
                required = len(available) - 2
                if len(eligible) < required:
                    raise ValueError('Insufficient verified host copies of SD2 backups to apply the release retention limit')
                for index, row in enumerate(eligible[:required], 1):
                    old = row['release_id']
                    target = f'/mnt/sdcard/rerac/lab/releases/sha256-{old}'
                    self.retire(run, f'{named}-retire-{index}', state['installed'], target)
                    del retained[old]
            base = retained.get(active) or next(iter(retained.values()), None)
            options = ['--candidate', stage]
            if base:
                options += ['--delta-from', base]
            deployment = lane(run, 'deploy-pass-' + named, options, environment=self.env, timeout=1300)
            result = read(deployment / 'device-result.json')
            if result.get('release_id') != release or result.get('passed') is not True:
                raise ValueError('Device published a different artifact')
            wire_bytes = read(deployment / 'deployment.json')['archive_size']
            print(f'Published {release[:12]} · {wire_bytes:,} transport bytes · {deployment.relative_to(REPO)}', flush=True)
        else:
            print(f'Reused published release {release[:12]}', flush=True)
        executable = f'/mnt/sdcard/rerac/lab/releases/sha256-{release}/rerac.aarch64'
        return {'executable': executable, 'sha256': files['rerac.aarch64']['sha256'],
                'previous': state['installed']}

    def retire(self, run, label, installed, target):
        source = (Path(__file__).resolve().parent / 'guarded_retention.py').read_text()
        source = "globals()['__name__'] = 'retention'\n" + source
        source += f"""
selection = json.loads(Path('/mnt/sdcard/rerac/port/installation.json').read_text())['request']['executable']
if selection != {installed!r} or Path(selection).parent == Path({target!r}):
    raise RuntimeError('The installed selection changed')
sys.argv = ['python3', {target!r}]
main()
"""
        self.remote(source, run / f'{label}.json', timeout=180)

    def run_suite(self, run, stage, mode, levels, *, seconds, instrumentation,
                  height=480, threads=0, label='suite'):
        script = make_script(mode, instrumentation, seconds, levels)
        # Bound the owned native application independently of measured windows.
        limit = suite_deadline(mode, levels, seconds)
        env = {**self.env, 'RERAC_HANDHELD_PLAY_SCRIPT': script, 'RERAC_HANDHELD_AUDIO': '1'}
        if mode == 'train':
            env['RERAC_HANDHELD_PGO_TRAINING'] = '1'
        if instrumentation == 'full':
            env['RERAC_HANDHELD_WHOLE_SYSTEM_TIMINGS'] = '1'
        args = ['--candidate', stage, '--runtime-candidate', self.runtime, '--reference', self.runtime_reference,
                '--data-reference', self.data_reference, '--exploratory-session', self.config['session'],
                '--level', levels[0], '--performance-seconds', limit,
                '--render-height', height, '--threads', threads, '--disable-aa']
        if instrumentation == 'full':
            args.append('--cpu-diagnostics')
        result = lane(run, 'device-game-pass-' + label, args, environment=env, timeout=940 + limit)
        receipt = read(result / 'suite.json')
        print(f'{len(receipt["scenes"])} scenes across {len(receipt["levels"])} planets · '
              f'{len(receipt["visual_review"])} visual flags · {len(receipt["slow_scenes"])} slow scenes · '
              f'{result.relative_to(REPO)}/suite.json', flush=True)
        return result

    def profile_raw(self, training, destination):
        result = read(training / 'device-result.json')
        receipt = read(training / 'device/pgo-ready.json')
        expected = '/run/rerac-pgo-' + training.name + '/game.profraw'
        size = receipt['size']
        if (result.get('passed') is not True or result.get('device_path') != '/mnt/sdcard/rerac/lab/runs/' + training.name
                or receipt['profile'] != expected or receipt['exit_code'] != 0 or not 0 < size <= 160 * 1024**2):
            raise ValueError('Training did not produce an owned PGO profile')
        compressed = destination.with_suffix('.profraw.gz')
        self.workflow_device(f'stream_profile({training.name!r}, {size})', compressed, timeout=180)
        with gzip.open(compressed, 'rb') as source, destination.open('xb') as output:
            remaining = size
            while remaining:
                block = source.read(min(1024**2, remaining))
                if not block:
                    raise ValueError('Short PGO profile transfer')
                output.write(block)
                remaining -= len(block)
            if source.read(1):
                raise ValueError('PGO transfer exceeded its declared size')
        self.workflow_device(f'remove_profile({training.name!r}, {size}, {sha256(destination)!r})',
                             destination.with_suffix('.cleanup.json'), timeout=60)


def suite_deadline(mode, levels, seconds):
    max_scenes = 64 if mode == 'traverse' else len(levels) * (1 if mode == 'render' else 4)
    limit = 90 + len(levels) * 30 + max_scenes * (seconds + 4)
    if limit > 1800:
        raise ValueError('Reduce scene duration or the level selection for a single bounded run')
    return limit


def check_suite_candidate(stage):
    if SUITE_CAPABILITY not in read(stage / 'build-info.json').get('capabilities', []):
        raise ValueError('Build a candidate containing the handheld suite first')


def production(device, run):
    environment = device.env
    target = subprocess.check_output(['rustc', '--print', 'host-tuple'], text=True, timeout=10).strip()
    sysroot = subprocess.check_output(['rustc', '--print', 'sysroot'], text=True, timeout=10).strip()
    profdata = Path(sysroot) / 'lib/rustlib' / target / 'bin/llvm-profdata'
    if not profdata.is_file():
        raise ValueError('Builder requires its pinned Rust llvm-tools component')
    device.state(run / 'preflight.json')
    generate = lane(run, 'build-pass-instrumented', PRODUCTION_FLAGS,
                    environment={**environment, 'RERAC_HANDHELD_PGO_GENERATE': '1'})
    stage = generate / 'candidate'
    check_suite_candidate(stage)
    lane(run, 'abi-pass-instrumented', ['--candidate', stage], environment=environment, timeout=900)
    device.publish(run, stage, named='trainer')
    profiles, evidence = [], []
    for index, levels in enumerate(TRAINING_PASSES, 1):
        training = device.run_suite(run, stage, mode='train', levels=list(levels),
                                    seconds=8, instrumentation='production', label=f'train-{index}')
        destination = run / f'training-{index}.profraw'
        device.profile_raw(training, destination)
        profiles.append(destination)
        evidence.append(str(training.relative_to(REPO)))
    merged = run / 'combined.profdata'
    subprocess.run([profdata, 'merge', '--failure-mode=any', '-o', merged, *profiles], check=True, timeout=180)
    subprocess.run([profdata, 'show', merged], check=True, timeout=60)
    previous_source = read(generate / 'source.json')['source_sha256']
    if source_state()['source_sha256'] != previous_source:
        raise ValueError('The source changed while collecting training profiles')
    final = lane(run, 'build-pass-production', [*PRODUCTION_FLAGS, '--pgo-profile', merged],
                 environment=environment)
    if read(final / 'source.json')['source_sha256'] != previous_source:
        raise ValueError('The source changed between instrumented and optimized builds')
    stage = final / 'candidate'
    info = read(stage / 'build-info.json')
    if info['optimization']['pgo']['mode'] != 'use':
        raise ValueError('Final candidate does not use the merged profile')
    abi = lane(run, 'abi-pass-production', ['--candidate', stage], environment=environment, timeout=900)
    write_json(run / 'production.json', {'schema': 1, 'candidate': str(stage.relative_to(REPO)),
               'candidate_manifest_sha256': sha256(stage / 'build-info.json'),
               'profile_sha256': sha256(merged), 'training': evidence, 'abi': str(abi.relative_to(REPO))})
    print(f'Production candidate · {run.relative_to(REPO)}/production.json')


def install(device, run, source):
    source = workspace_path(source)
    manifest = read(source / 'production.json')
    stage = candidate_path(source)
    abi = workspace_path(REPO / manifest['abi'])
    if (manifest.get('schema') != 1 or sha256(stage / 'build-info.json') != manifest['candidate_manifest_sha256']
            or sha256(source / 'combined.profdata') != manifest['profile_sha256']
            or (read(stage / 'build-info.json')['optimization']['pgo']['mode'] != 'use')
            or read(abi / 'result.json').get('passed') is not True
            or read(abi / 'abi-results.json')['candidate_manifest_sha256'] != manifest['candidate_manifest_sha256']):
        raise ValueError('Installation requires a verified production run')
    selection = device.publish(run, stage)
    smoke = device.run_suite(run, stage, 'render', [1], seconds=5, instrumentation='light', label='install-smoke')
    if read(smoke / 'suite.json')['visual_review']:
        raise ValueError(f'Production smoke flagged a capture for review. See {smoke / "suite.json"}')
    payload = {'expected_executable': selection['previous'], 'executable': selection['executable'],
               'sha256': selection['sha256'], 'preserve_settings': True}
    source_code = (REPO / 'packaging/portmaster/update_native_install.py').read_text()
    source_code = "globals()['__name__'] = 'selection_update'\n" + source_code
    receipt = run / 'install-receipt.json'
    device.remote(source_code + f'\nmain({payload!r})\n', receipt, timeout=120)
    if read(receipt).get('updated') is not True:
        raise ValueError('No updated installation receipt')
    write_json(run / 'installation.json', {**selection, 'smoke': str(smoke.relative_to(REPO))})
    print(f'Ports selects {selection["executable"]} · {receipt.relative_to(REPO)}')


def configure(args):
    from game_device import dataset_reference
    from presentation import compatible_game_client, validate, verify_client_diagnostics_delta, verify_runtime

    if args.config.exists():
        raise ValueError(f'Configuration already exists: {args.config}')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,63}', args.session):
        raise ValueError('Use the name of an already qualified handheld session')
    key = LAB / 'access' / (hashlib.sha256(args.host.encode()).hexdigest()[:24] + '.known_hosts')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.:-]{0,252}', args.host) or not key.is_file() or not key.stat().st_size:
        raise ValueError('Use the already enrolled handheld hostname or address')
    profile = load_profile(PROFILE)
    runtime = workspace_path(args.runtime_candidate)
    data = workspace_path(args.data_reference)
    dataset_reference(data, profile)
    validate(runtime, profile)
    if not compatible_game_client(runtime / 'runtime/client.py', {'play_script': 'lab:render:light:6:1'}, level=1):
        raise ValueError('Frozen runtime does not support the suite client request')
    run = new_run('workflow-configure')
    if args.fetched_runtime is not None:
        fetched = workspace_path(args.fetched_runtime)
        inputs = (workspace_path(args.vm_inputs) if args.vm_inputs is not None
                  else lane(run, 'vm-prepare', timeout=770))
        reference = lane(run, 'bridge-vm', ['--runtime-image', '--foreground', '--crusty-loader', '--vfat',
                         '--root', fetched, '--vm-inputs', inputs, '--runtime-candidate', runtime],
                         timeout=1100)
    else:
        reference = workspace_path(args.runtime_reference)
    errors = verify_runtime(run, profile, reference)
    if not errors and read(reference / 'runtime-candidate.json')['manifest_sha256'] != sha256(runtime / 'build-info.json'):
        errors = verify_client_diagnostics_delta(run, profile, runtime, reference,
                                                 performance={'play_script': 'lab:render:light:6:1'}, level=1)
    if errors:
        raise ValueError('Runtime qualification failed. ' + ' '.join(errors))
    config = {'host': args.host, 'session': args.session,
              'runtime_candidate': str(runtime.relative_to(REPO)),
              'runtime_reference': str(reference.relative_to(REPO)),
              'data_reference': str(data.relative_to(REPO)),
              'delta_bases': [str(candidate_path(p).relative_to(REPO)) for p in args.delta_base]}
    args.config.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.config, config)
    print(f'Handheld workflow configured · {args.config}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, default=CONFIG)
    sub = parser.add_subparsers(dest='action', required=True)
    setup = sub.add_parser('configure', help='Record existing enrolled-device and verified-input receipts once')
    for name in ('host', 'session'):
        setup.add_argument('--' + name, required=True)
    for name in ('runtime-candidate', 'data-reference'):
        setup.add_argument('--' + name, type=Path, required=True)
    runtime = setup.add_mutually_exclusive_group(required=True)
    runtime.add_argument('--runtime-reference', type=Path, help='Passing frozen ARM lifecycle evidence')
    runtime.add_argument('--fetched-runtime', type=Path, help='Qualify the candidate once using pinned VM inputs and a fetch-runtime receipt')
    setup.add_argument('--vm-inputs', type=Path, help='Reuse a passing vm-prepare run with --fetched-runtime')
    setup.add_argument('--delta-base', action='append', type=Path, default=[])
    for name in ('render', 'traverse', 'glitches'):
        test = sub.add_parser(name)
        test.add_argument('candidate', type=Path)
        if name == 'traverse':
            test.add_argument('level', type=int, choices=range(19))
        else:
            test.add_argument('--levels', type=int, nargs='+', default=list(range(19)))
        test.add_argument('--instrumentation', choices=PROFILES, default='light')
        test.add_argument('--seconds', type=int, default=6 if name == 'render' else 4)
        test.add_argument('--height', type=int, choices=(480, 416, 360, 300, 240, 192, 160), default=480)
        test.add_argument('--threads', type=int, choices=range(5), default=0)
    pair = sub.add_parser('compare', help='Compare two matched lightweight suite.json reports')
    pair.add_argument('baseline', type=Path)
    pair.add_argument('candidate', type=Path)
    sub.add_parser('production', help='Build, train twice on the handheld, merge and build with PGO')
    installer = sub.add_parser('install', help='Publish, run an isolated smoke, then switch the existing Ports entry')
    installer.add_argument('production_run', type=Path)
    args = parser.parse_args()
    if args.action == 'compare':
        print(json.dumps(compare(read(args.baseline), read(args.candidate)), indent=2))
        return
    require_container()
    if args.action == 'configure':
        if args.vm_inputs is not None and args.fetched_runtime is None:
            parser.error('--vm-inputs requires --fetched-runtime')
        configure(args)
        return
    from runner import readonly_mount
    if not all(readonly_mount(str(path)) for path in (REPO, Path('/game-data'), Path('/runtime'))):
        raise ValueError('Use the read-only source, game-data and runtime mounts from the handheld release skill')
    device = Device(args.config)
    with (LAB / 'workflow.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        run = new_run('workflow-' + args.action)
        print(f'Workflow evidence · {run.relative_to(REPO)}', flush=True)
        if args.action == 'production':
            production(device, run)
        elif args.action == 'install':
            install(device, run, args.production_run)
        else:
            stage = candidate_path(args.candidate)
            check_suite_candidate(stage)
            levels = [args.level] if args.action == 'traverse' else args.levels
            make_script(args.action, args.instrumentation, args.seconds, levels)
            suite_deadline(args.action, levels, args.seconds)
            device.publish(run, stage)
            device.run_suite(run, stage, args.action, levels, seconds=args.seconds,
                             instrumentation=args.instrumentation, height=args.height, threads=args.threads)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        raise SystemExit(f'Handheld workflow failed · {error}') from error
