"""Host orchestration for the stock muOS application handoff probe."""

import hashlib
import json
import os
from pathlib import Path
import subprocess

from common import REPO, sha256, write_json
from tree import lookup_guest
from device_run import stop_group


def check_handoff(root):
    def read(name):
        path = root / (name + '.json')
        return json.loads(path.read_text()) if path.is_file() else {}
    report, entered, exit, controller = (read(name) for name in ['native-handoff', 'native-app-entered', 'native-app-exit', 'controller-result'])
    framework = report.get('framework', {})
    parent = entered.get('parent', {})
    after = report.get('frontend_after', [])
    if (report.get('passed') is not True or report.get('error') is not None
            or not framework or any(parent.get(k) != framework.get(k) for k in ['pid', 'start', 'argv'])
            or parent.get('argv') != ['/bin/sh', '/opt/muos/script/mux/frontend.sh']
            or entered.get('frontend_processes') != [] or entered.get('foreground') != 'rerac-launcher'
            or len(after) != 1 or after[0].get('pid') == report.get('frontend_before', {}).get('pid')
            or after[0].get('parent') != parent.get('pid') or after[0].get('state') not in ['S', 'R']
            or type(exit.get('exit_code')) is not int or exit['exit_code'] != controller.get('exit_code')
            or exit.get('error') is not None or exit.get('forced') is not False
            or report.get('screensaver_before_hex') != report.get('screensaver_after_hex')):
        return ['Native muOS launcher/UI ownership or menu-return evidence is incomplete']
    return []


def firmware_files(profile):
    pins = profile['pins']
    for name in ['device_inventory', 'runtime_rootfs']:
        if sha256(REPO / pins[name]['path']) != pins[name]['sha256']:
            raise ValueError('Native app probe pin changed: ' + name)
    inventory = json.loads((REPO / pins['device_inventory']['path']).read_text())
    index = json.loads((REPO / pins['runtime_rootfs']['path']).read_text())
    paths = ['/opt/muos/script/var/func.sh', '/opt/muos/script/mux/frontend.sh', '/opt/muos/frontend/muxfrontend', '/opt/muos/frontend/lib/libmuxcom.so', '/opt/muos/share/application/PortMaster/mux_launch.sh']
    files = {}
    for path in paths:
        row = lookup_guest(index['entries'], path)
        if not row or row.get('kind') != 'file':
            raise ValueError('Pinned firmware lacks a native application input: ' + path)
        files[path] = row['sha256']
    return files


def device(run, profile, ssh_argv):
    files = firmware_files(profile)
    inventory = json.loads((REPO / profile['pins']['device_inventory']['path']).read_text())
    host = os.environ.get('RC_HANDHELD_HOST', '192.0.2.11')
    known = REPO / 'work/handheld/access' / (hashlib.sha256(host.encode()).hexdigest()[:24] + '.known_hosts')
    if not known.is_file() or not known.stat().st_size:
        raise ValueError('Enroll and verify the device key before app handoff')
    request = {'run_id': run.name, 'identity': profile['identity'], 'runtime_files': inventory['files'], 'handoff_files': files, 'host_evidence': str(run)}
    write_json(run / 'deployment.json', {**request, 'known_hosts_sha256': sha256(known), 'device_path': '/mnt/sdcard/rerac/lab/runs/' + run.name})
    folder = Path(__file__).parent
    script = "import json\nhelpers={'__name__':'app_helpers'}\ncollector={'__name__':'app_collector'}\n"
    for name, path in [('helpers', folder / 'device_run.py'), ('collector', folder / 'collect.py')]:
        script += f"exec(compile({path.read_text()!r},{path.name!r},'exec'),{name})\n"
    script += (folder / 'muos_app_run.py').read_text()
    script += f"\nprint(json.dumps(execute(json.loads({json.dumps(request)!r}),collector['collect'],helpers)))\n"
    with (run / 'device-script.py').open('x') as output:
        output.write(script)
    env = dict(os.environ)
    env['SSHPASS'] = env.pop('RC_HANDHELD_PASSWORD', 'root')
    with (run / 'device-script.py').open('rb') as stdin, (run / 'ssh.log').open('xb') as log, (run / 'device-result.json').open('xb') as output:
        child = subprocess.Popen(ssh_argv(host, known, 'timeout 120 python3 -B -'), stdin=stdin, stdout=output, stderr=log, env=env, start_new_session=True)
        try:
            status = child.wait(timeout=135)
        except BaseException:
            stop_group(child)
            raise
    if status:
        return ['Native application handoff transport failed; inspect owned evidence']
    result = json.loads((run / 'device-result.json').read_text())
    retrieved = run / 'device'
    retrieved.mkdir()
    for name, text in result['returned'].items():
        if name not in ['manifest.json', 'handoff.json', 'queue.json', 'quit-ack.json', 'app-entered.json', 'app-exit.json', 'app.log'] or len(text.encode()) > 2 * 1024**2:
            raise ValueError('Unexpected native app evidence')
        with (retrieved / name).open('x') as output:
            output.write(text)
    return [] if result.get('passed') is True and result.get('error') is None else ['Native muOS app handoff failed: ' + str(result.get('error'))]
