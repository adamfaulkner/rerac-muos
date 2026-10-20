"""Physical full-game lane; CPU/VM probes cannot establish game acceptance."""

import hashlib
import json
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


def session(run, profile, data_reference, identifier, ssh_argv):
    """Verify/reuse exploratory input data without launching any graphics."""
    import os
    import subprocess
    data = dataset_reference(data_reference, profile)
    pin = profile['pins']['device_inventory']
    if sha256(REPO / pin['path']) != pin['sha256']:
        return ['Device inventory pin changed']
    inventory = json.loads((REPO / pin['path']).read_text())
    host = os.environ.get('RC_HANDHELD_HOST', '192.0.2.11')
    known_hosts = REPO / 'work/handheld/access' / (hashlib.sha256(host.encode()).hexdigest()[:24] + '.known_hosts')
    if not known_hosts.is_file() or not known_hosts.stat().st_size:
        return ['Exploratory session requires the enrolled host key']
    request = {'run_id': run.name, 'identity': profile['identity'], 'runtime_files': inventory['files'],
               'data': data, 'session': identifier, 'host_evidence': str(run)}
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


def device(run, profile, candidate, runtime_candidate, reference, data_reference, ssh_argv, *, level=1, performance=None, exploratory_session=None):
    # Revalidate raw receipts from the exact frozen runtime, rather than trusting
    # a success bit or substituting a previously tested runtime's sources.
    runtime_candidate, info = presentation.validate(runtime_candidate, profile)
    if presentation.GAME_CAPABILITY not in info.get('capabilities', []):
        return ['Full game requires the rebuilt read-only capture runtime; no device writes attempted']
    validation = run / 'runtime-validation'
    validation.mkdir()
    errors = presentation.verify_runtime(validation, profile, reference)
    origin = json.loads((Path(reference) / 'runtime-candidate.json').read_text())
    if errors or origin.get('manifest_sha256') != sha256(runtime_candidate / 'build-info.json'):
        return [*errors, 'Full game requires passing ARM lifecycle evidence for this exact runtime']
    dataset = dataset_reference(data_reference, profile)
    write_json(run / 'game-inputs.json', {'runtime_reference': str(reference), 'data_reference': str(data_reference), 'dataset_id': dataset['dataset_id'], 'level': level, 'worker_memory_limit_bytes': 600 * 1024**2, 'scope': 'First game capture containment; full-stack PSS/GPU budget remains a separate gate'})
    return presentation.device_workload(run, profile, candidate, runtime_candidate, ssh_argv, workload='game', dataset=dataset, level=level, performance=performance, exploratory_session=exploratory_session)


def check_capture(run, root, dataset, level, *, performance=None, exploratory_session=None):
    from PIL import Image
    from bridge import audit_logs
    from software import audit_client_log

    errors = []
    log_path = root / 'client.log'
    text = log_path.read_text(errors='replace') if log_path.is_file() else ''
    bad, expected = audit_client_log(text, 'game')
    bad += [line for line in text.splitlines() if re.search(r'shader validation error|wgpu error|Validation Error|GL_INVALID_', line, re.I) and line not in bad]
    server = audit_logs(root, owned_root=presentation.read_report(root / 'launch-request.json').get('root', ''))
    write_json(run / 'log-audit.json', {'client_errors': bad, 'expected_lines': expected, 'server': server})
    if bad or server['fatal_lines']:
        errors.append('Full-game graphics/runtime logs contain unexpected errors')
    if not re.search(r'level ' + f'{level:02}' + ' from ' + re.escape(dataset['device_path']) + r': [1-9][0-9]* tfrags, [1-9][0-9]* textures;', text):
        errors.append('Game did not load the requested real level from SD2')
    if not re.search(r'GL adapter: Mali-G31', text) or not re.search(r'GL renderer:.*OpenGL ES 3.2.*; 0 storage buffers per shader stage', text):
        errors.append('Game lacks actual Mali-G31 ES 3.2/zero-storage renderer evidence')
    height = performance['height'] if performance else 480
    width = round(height * 4 / 3)
    markers = [f'display: initial window 640x480, game frame {width}x{height}', 'render pipelines: synchronous compilation enabled']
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
        verification_valid = (verified.get('session') == exploratory_session and verified.get('verification_mode') in ('session-full', 'session-metadata')
                              and isinstance(verified.get('full_verification_run'), str))
    if any(verified.get(key) != dataset[key] for key in ['dataset_id', 'table_sha256']) or verified.get('dataset') != dataset['device_path'] or not verification_valid or verified.get('files') != len(dataset['files']):
        errors.append('Game dataset full-byte verification receipt differs')
    mounted = namespace.get('dataset') or {}
    if mounted.get('read_only') is not True or mounted.get('path') != dataset['device_path'] or mounted.get('dataset_id') != dataset['dataset_id'] or mounted.get('receipt_sha256') != verified.get('receipt_sha256'):
        errors.append('Game dataset was not mounted read-only in the owned worker')
    if configuration.get('memory_limit_bytes') != 600 * 1024**2 or controller.get('memory_limited') is not True or controller.get('memory_clean') is not True:
        errors.append('Game memory containment/cleanup evidence is incomplete')
    command = presentation.read_report(root / 'client-command.json')
    env = command.get('environment', {})
    if any(env.get(key) != '0' for key in ['RC_SETTINGS_FILE', 'RC_SAVE_DIR', 'RC_CACHE', 'RC_AUDIO']) or env.get('RC_CAPTURE_WINDOW') != '1' or (env.get('RC_SCREENSHOT_FRAME') != '180' if performance is None else 'RC_SCREENSHOT_FRAME' in env or env.get('RC_PERF_SECONDS') != str(performance['seconds'])) or env.get('RC_DATA_DIR') != dataset['device_path']:
        errors.append('Full-game client storage isolation or capture configuration differs')
    server_command = presentation.read_report(root / 'server-command.json')
    if server_command.get('shell') != 'desktop' or '--shell=desktop-shell.so' not in server_command.get('argv', []):
        errors.append('Full game did not use the tested managed desktop shell')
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


def check_performance(run, root, requested, *, exploratory=False, log_name='client.log'):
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
        if len(simulation) != 1:
            raise ValueError('Expected exactly one actual game-counter timing record')
        actual_ticks, actual_seconds, logged_hz, fixed_ticks = simulation[0]
        actual_hz = int(actual_ticks) / report['seconds']
        if (abs(float(actual_seconds) - report['seconds']) > .000001
                or abs(float(logged_hz) - actual_hz) > .000501
                or int(fixed_ticks) != report['game_ticks']):
            raise ValueError('Actual game counter does not match the timing window')
        presents = [float(x) for x in re.findall(r'GLES completed presents: ([0-9.]+)/s;', normal_log)]
        met = report['fps'] > 30 and 57 <= report['game_hz'] <= 63 and 57 <= actual_hz <= 63 and len(presents) >= 3 and all(x > 30 for x in presents[-3:])
        write_json(run/'performance-result.json', {'requested':requested,'report':report,'actual_game_ticks':int(actual_ticks),'actual_game_hz':actual_hz,'present_windows_fps':presents,'target_met':met and not exploratory,'exploratory':exploratory,'measured_target_conditions':met,'scope':'Exploratory only; cannot establish the milestone' if exploratory else 'Normal-clock audio-off scene with actual Game::counter speed and independent successful HAL-call windows; not physical scanout timing or all-level/audio/performance acceptance'})
        return [] if exploratory or met else ['Normal-clock device performance has not met >30 FPS with correct game speed and three corroborating present windows']
    except (KeyError,TypeError,ValueError,ZeroDivisionError) as error:
        return ['Malformed normal-clock performance report: '+str(error)]
