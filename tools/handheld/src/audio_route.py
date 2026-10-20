"""HH-03 connection prerequisite using stock ALSA; no samples or OS changes."""

import base64
import hashlib
import json
import os
from pathlib import Path
import re

from common import REPO, run_logged, sha256, write_json


def check_report(report):
    if report.get('schema') != 1 or report.get('kind') != 'rerac-stock-audio-routing':
        return ['Missing stock audio routing report']
    cases = report.get('cases', [])
    if len(cases) != 2 or [case.get('case') for case in cases] != ['private-xdg', 'pipewire-runtime']:
        return ['Missing independent audio routing cases']
    adapted = cases[1]
    pcm = adapted.get('pcm', {})
    errors = []
    if (type(adapted.get('exit_code')) is not int or adapted['exit_code'] != 0
            or any(type(pcm.get(key)) is not int or pcm[key] != 0 for key in ['open_result', 'close_result'])
            or pcm.get('error') is not None):
        errors.append('Stock ALSA default did not open/close through explicit PipeWire discovery')
    if adapted.get('environment', {}).get('PIPEWIRE_RUNTIME_DIR') != '/run':
        errors.append('Audio route did not use the existing muOS socket directory')
    environments = [dict(case.get('environment', {})) for case in cases]
    environments[1].pop('PIPEWIRE_RUNTIME_DIR', None)
    if environments[0] != environments[1] or 'PIPEWIRE_RUNTIME_DIR' in environments[0]:
        errors.append('Routing cases differ beyond explicit socket discovery')
    for before, after in [('owner_before', 'owner_after'), ('hw_params_before', 'hw_params_after'), ('config_before', 'config_after')]:
        if not report.get(before) or report.get(before) != report.get(after):
            errors.append('Audio probe changed or lost the existing hardware/configuration: ' + before)
    if type(report.get('samples_written')) is not int or report['samples_written'] != 0:
        errors.append('Connection-only probe must not write audio samples')
    libraries = pcm.get('loaded_libraries', [])
    if not isinstance(libraries, list) or not all(isinstance(path, str) for path in libraries) or not all(any(name in path for path in libraries) for name in ['libasound.so', 'libasound_module_pcm_pipewire.so', 'libpipewire']):
        errors.append('Missing actual runtime-loaded audio library evidence')
    return errors


def device(run, profile, ssh_argv):
    pin = profile['pins']['device_inventory']
    if sha256(REPO / pin['path']) != pin['sha256']:
        return ['Device inventory pin changed']
    inventory = json.loads((REPO / pin['path']).read_text())
    host = os.environ.get('RC_HANDHELD_HOST', '192.0.2.11')
    known_hosts = REPO / 'work/handheld/access' / (hashlib.sha256(host.encode()).hexdigest()[:24] + '.known_hosts')
    if not known_hosts.is_file():
        return ['Enroll the device host key first']
    request = {'run_id': run.name, 'identity': profile['identity'], 'runtime_files': inventory['files'],
               'host_evidence': str(run), 'source_revision': json.loads((run / 'source.json').read_text())['revision']}
    folder = Path(__file__).parent
    script = "helpers={'__name__':'audio_helpers'};collector={'__name__':'audio_collector'}\n"
    for namespace, name in [('helpers', 'device_run.py'), ('collector', 'collect.py')]:
        script += f"exec(compile({(folder/name).read_text()!r},{name!r},'exec'),{namespace})\n"
    script += (folder / 'audio_route_run.py').read_text()
    script += f"\nprint(json.dumps(execute(json.loads({json.dumps(request)!r}),collector['collect'],helpers)))\n"
    path = run / 'device-script.py'
    with path.open('x') as target:
        target.write(script)
    env = dict(os.environ, SSHPASS=os.environ.get('RC_HANDHELD_PASSWORD', 'root'))
    with path.open('rb') as source:
        status = run_logged(ssh_argv(host, known_hosts, 'timeout 90 python3 -B -'), run / 'ssh.log',
                            timeout=105, env=env, stdin=source)
    if status:
        return [f'Audio route transport/execution failed ({status}); preserve the declared SD2 run']
    text = (run / 'ssh.log').read_text()
    if len(text) > 16 * 1024**2:
        return ['Audio route response exceeds its bound']
    response = json.loads(text)
    report = response['report']
    expected = '/mnt/sdcard/rerac/lab/runs/' + run.name
    if report.get('device_path') != expected or not 1 <= len(response.get('files', {})) <= 16:
        return ['Audio route response names unexpected files/path']
    target = run / 'device'
    target.mkdir()
    files = {}
    for name, record in response['files'].items():
        if not re.fullmatch(r'[a-z][a-z0-9.-]{0,80}', name):
            return ['Unsafe audio route evidence name']
        data = base64.b64decode(record['base64'], validate=True)
        if len(data) > 1024**2 or len(data) != record['size'] or hashlib.sha256(data).hexdigest() != record['sha256']:
            return ['Audio route evidence bytes differ']
        with (target / name).open('xb') as output:
            output.write(data)
        files[name] = {'size': len(data), 'sha256': record['sha256']}
    write_json(run / 'device-storage-inventory.json', {'device_path': expected, 'files': files,
               'file_count': len(files), 'total_bytes': sum(record['size'] for record in files.values())})
    errors = check_report(report)
    write_json(run / 'audio-routing.json', {'report': report, 'errors': errors,
               'scope': 'Stock ALSA connection prerequisite only; physical playback/game audio remains unverified'})
    return errors
