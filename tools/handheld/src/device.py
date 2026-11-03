"""Compile and run the small native graphics probe on the pinned handheld."""

import base64
import hashlib
import json
import os
from pathlib import Path
import subprocess
import shutil

from common import REPO, run_logged, sha256, write_json
from cpu import validate_lab
from elf import audit


def status(run, profile, ssh_argv, *, settle_seconds=0):
    host = os.environ.get('RC_HANDHELD_HOST', '192.0.2.11')
    known_hosts = REPO / 'work/handheld/access' / (hashlib.sha256(host.encode()).hexdigest()[:24] + '.known_hosts')
    if not known_hosts.is_file() or not known_hosts.stat().st_size:
        return ['Device status requires the enrolled host key']
    if settle_seconds not in (0, 5):
        raise ValueError('Status settle interval must be zero or five seconds')
    source = (REPO / 'tools/handheld/probes/status.py').read_text() + f'\nprint(json.dumps(report(settle_seconds={settle_seconds},interval_seconds=2)))\n'
    compile(source, '<device-status>', 'exec')
    with (run / 'status.json').open('xb') as output, (run / 'ssh.log').open('xb') as log:
        child = subprocess.run(ssh_argv(host, known_hosts, 'timeout 20 python3 -B -'), input=source.encode(), stdout=output,
                               stderr=log, timeout=40, env=dict(os.environ, SSHPASS=os.environ.get('RC_HANDHELD_PASSWORD', 'root')))
    if child.returncode:
        return ['Read-only status failed; inspect ssh.log']
    value = json.loads((run / 'status.json').read_text())
    if value.get('device_writes') is not False or len(value.get('snapshots', [])) != 3:
        return ['Incomplete read-only status']
    for row in value['snapshots']:
        if len(row['mounts']) != 1 or row['mounts'][0][0] != '/dev/mmcblk1p1' or 'rw' not in row['mounts'][0][3].split(','):
            return ['Device status requires real writable SD2']
    stable = len({(row['boot_id'], tuple((p['pid'], p['start']) for p in row['frontends'])) for row in value['snapshots']}) == 1
    ready = stable and all(len(row['frontends']) == 1 and row['frontends'][0]['state'] in ('R', 'S')
                          and len(row['frameworks']) == 1 and row['frontends'][0]['parent'] == row['frameworks'][0]['pid']
                          and row['frontends'][0]['argv'][0] == '/opt/muos/frontend/muxfrontend'
                          and row['ipc']['/opt/muos/config/system/foreground_process']['text'].strip() == 'muxfrontend'
                          and not row['owned_processes'] and not row['owned_loops'] for row in value['snapshots'])
    write_json(run / 'status-summary.json', {'native_menu_ready': ready, 'snapshots': 3,
               'available_sd2_bytes': value['snapshots'][-1]['available_sd2_bytes'], 'device_writes': False})
    print('Device native menu ready: ' + str(ready))
    return []


def recover_menu(run, profile, reference, ssh_argv, *, action):
    """Bounded recovery only after an independently recorded idle/absent menu."""
    reference = Path(reference).resolve(strict=True)
    if not reference.is_relative_to(REPO / 'work/handheld'):
        raise ValueError('Menu recovery needs an owned device-status reference')
    before = json.loads((reference / 'status.json').read_text())
    if before.get('device_writes') is not False or not before.get('snapshots'):
        raise ValueError('Incomplete recovery precondition')
    expected = before['snapshots'][-1]
    if expected['frontends'] or expected['owned_processes'] or expected['owned_loops'] or len(expected['frameworks']) != 1:
        raise ValueError('Menu recovery requires an absent frontend and idle device')
    if action not in ('quit-ack', 'reboot'):
        raise ValueError('Unknown native menu recovery action')
    request = {'run_id': run.name, 'boot_id': expected['boot_id'], 'framework': expected['frameworks'][0],
               'scripts': {name: row['sha256'] for name, row in before['firmware_scripts'].items()}, 'action': action}
    write_json(run / 'recovery-request.json', request)
    source = (REPO / 'tools/handheld/probes/status.py').read_text()
    source += '\nimport subprocess\nrequest=json.loads(' + repr(json.dumps(request)) + ')\n'
    source += """
state=inspect_status()
assert state['boot_id']==request['boot_id']
assert not state['frontends'] and not state['owned_processes'] and not state['owned_loops']
assert len(state['frameworks'])==1
for key in ['pid','start','argv']:
 assert state['frameworks'][0][key]==request['framework'][key]
assert len(state['mounts'])==1 and state['mounts'][0][0]=='/dev/mmcblk1p1' and 'rw' in state['mounts'][0][3].split(',')
for name in ['/tmp/app_go','/tmp/rom_go']:
 path=Path(name)
 assert not path.exists() or path.is_file() and not path.is_symlink() and not path.read_bytes()
assert state['ipc']['/opt/muos/config/system/foreground_process']['text'].strip()=='muxfrontend'
for name,expected in request['scripts'].items():
 assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==expected
root=Path('/mnt/sdcard/rerac/lab/runs')/request['run_id']
assert all(not p.is_symlink() for p in [root,*root.parents])
root.mkdir(exist_ok=False)
result={'kind':'rerac-guarded-menu-recovery','action':request['action'],'before':state,'device_path':str(root),'menu_restored':False,'requires_independent_status':True}
(root/'recovery.json').write_text(json.dumps(result,indent=2)+'\\n')
print(json.dumps(result),flush=True)
if request['action']=='quit-ack':
 with Path('/tmp/safe_quit').open('xb'):pass
else:
 subprocess.Popen(['/bin/sh','-c','sleep 2; exec /sbin/reboot'],stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
"""
    host = os.environ.get('RC_HANDHELD_HOST', '192.0.2.11')
    known_hosts = REPO / 'work/handheld/access' / (hashlib.sha256(host.encode()).hexdigest()[:24] + '.known_hosts')
    with (run / 'recovery-result.json').open('xb') as output, (run / 'ssh.log').open('xb') as log:
        child = subprocess.run(ssh_argv(host, known_hosts, 'timeout 20 python3 -B -'), input=source.encode(), stdout=output,
                               stderr=log, timeout=40, env=dict(os.environ, SSHPASS=os.environ.get('RC_HANDHELD_PASSWORD', 'root')))
    return [] if child.returncode == 0 else ['Guarded recovery failed; inspect recovery-result.json and ssh.log']


def platform(run, profile, ssh_argv, *, reuse_recorded_inputs=False):
    """Inspect bridge prerequisites without creating any device files."""
    pin = profile["pins"]["device_inventory"]
    if sha256(REPO / pin["path"]) != pin["sha256"]:
        return ["Device inventory pin changed"]
    inventory = json.loads((REPO / pin["path"]).read_text())
    host = os.environ.get("RC_HANDHELD_HOST", "192.0.2.11")
    known_hosts = REPO / "work/handheld/access" / (hashlib.sha256(host.encode()).hexdigest()[:24] + ".known_hosts")
    if not known_hosts.is_file() or known_hosts.stat().st_size == 0:
        return ["Enroll and verify the device key with inventory before inspection"]
    folder = Path(__file__).parent
    script = "import json\ncollector={'__name__':'handheld_collector'}\n"
    script += f"exec(compile({(folder / 'collect.py').read_text()!r}, '<collector>', 'exec'), collector)\n"
    if reuse_recorded_inputs:
        script += "fresh={'identity':collector['collect_identity'](),'files':[],'input_policy':'recorded-provenance','scope':'Live identity; system files not rehashed'}\n"
    else:
        script += "fresh=collector['collect']()\n"
    script += f"expected=json.loads({json.dumps({'identity': profile['identity'], 'files': inventory['files']})!r})\n"
    script += "assert fresh['identity']==expected['identity'], 'Device identity changed'\n"
    if not reuse_recorded_inputs:
        script += "observed={r['path']:r for r in fresh['files']}\n"
        script += "assert all(observed.get(r['path'],{}).get('sha256')==r['sha256'] and observed[r['path']].get('symlink')==r.get('symlink') for r in expected['files']), 'Runtime inputs changed'\n"
    script += (REPO / "tools/handheld/probes/platform.py").read_text()
    namespace_source = (REPO / 'crates/rc-engine/handheld/namespaces.py').read_text()
    script += f"\nprint(json.dumps({{'inventory':fresh, 'platform':inspect_platform({namespace_source!r})}},sort_keys=True))\n"
    write_json(run / "inspection.json", {"host": host, "known_hosts_sha256": sha256(known_hosts), "scope": "Read-only process/mount inspection and production child-only namespace/fork/private-proc prerequisite; no device files or presentation"})
    path = run / "device-script.py"
    with path.open("x") as output:
        output.write(script)
    env = dict(os.environ)
    env["SSHPASS"] = env.pop("RC_HANDHELD_PASSWORD", "root")
    with path.open("rb") as stdin, (run / "ssh.log").open("xb") as stderr, (run / "platform.json").open("xb") as stdout:
        child = subprocess.Popen(ssh_argv(host, known_hosts), stdin=stdin, stdout=stdout, stderr=stderr, env=env, start_new_session=True)
        try:
            status = child.wait(timeout=105)
        except BaseException:
            from device_run import stop_group
            stop_group(child)
            raise
    if status:
        return [f"Device platform inspection failed ({status}); inspect ssh.log"]
    result = json.loads((run / "platform.json").read_text())
    if result["platform"]["device_writes"] is not False:
        return ["Incomplete platform inspection"]
    if result['platform']['namespace_probe'].get('passed') is not True:
        return ['The production namespace/owned-process prerequisite failed; inspect platform.json']
    if result['platform']['tools'].get('/dev/shm') is not True:
        return ['The bridge requires an existing /dev/shm mountpoint']
    return []


def gles(run, profile, ssh_argv, diagnostic=False, vertex_textures=False):
    validate_lab(profile)
    binary = run / "gles-probe.aarch64"
    source_file = run / "gles.c"
    shutil.copy2(REPO / "tools/handheld/probes/gles.c", source_file)
    argv = ["/usr/local/bin/handheld-linker", "-O2", "-Wall", "-Wextra", str(source_file), "-o", str(binary), "-lEGL", "-lGLESv2"]
    write_json(run / "compile-command.json", {"argv": argv, "cpu": "cortex-a53", "scope": "Offscreen native EGL/GLES only; no display presentation"})
    if run_logged(argv, run / "compile.log", timeout=60):
        return ["GLES capability probe cross-build failed"]
    runtime = json.loads((REPO / profile["pins"]["runtime_rootfs"]["path"]).read_text())
    errors = audit(binary, runtime, run / "elf-closure")
    if errors:
        return errors
    pin = profile["pins"]["device_inventory"]
    if sha256(REPO / pin["path"]) != pin["sha256"]:
        return ["Device inventory pin changed"]
    inventory = json.loads((REPO / pin["path"]).read_text())
    host = os.environ.get("RC_HANDHELD_HOST", "192.0.2.11")
    known_hosts = REPO / "work/handheld/access" / (hashlib.sha256(host.encode()).hexdigest()[:24] + ".known_hosts")
    if not known_hosts.is_file() or known_hosts.stat().st_size == 0:
        return ["Enroll and verify the device key with inventory before deployment"]
    source = json.loads((run / "source.json").read_text())
    request = {
        "diagnostic_readonly": diagnostic,
        "vertex_data_textures": vertex_textures,
        "run_id": run.name, "identity": profile["identity"], "runtime_files": inventory["files"],
        "source_revision": source["revision"], "host_evidence": str(run),
        "binary_base64": base64.b64encode(binary.read_bytes()).decode(), "binary_size": binary.stat().st_size, "binary_sha256": sha256(binary),
    }
    # Only stdlib Python is sent; no device-side checkout or package install.
    folder = Path(__file__).parent
    script = (folder / "device_run.py").read_text()
    script += "\ncollector = {'__name__': 'handheld_collector'}\n"
    script += f"exec(compile({(folder / 'collect.py').read_text()!r}, '<collector>', 'exec'), collector)\n"
    script += f"print(json.dumps(execute(json.loads({json.dumps(request)!r}), collector['collect']), sort_keys=True))\n"
    env = dict(os.environ)
    env["SSHPASS"] = env.pop("RC_HANDHELD_PASSWORD", "root")
    command = ssh_argv(host, known_hosts)
    write_json(run / "deployment.json", {"host": host, "device_path": "/mnt/sdcard/rerac/lab/runs/" + run.name, "binary_sha256": sha256(binary), "known_hosts_sha256": sha256(known_hosts), "scope": "SD2-only owned run; preserves existing content"})
    with (run / "device-script.py").open("xb") as stream:
        stream.write(script.encode())
    with (run / "device-script.py").open("rb") as stdin, (run / "ssh.log").open("xb") as stderr, (run / "device-result.json").open("xb") as stdout:
        child = subprocess.Popen(command, stdin=stdin, stdout=stdout, stderr=stderr, env=env, start_new_session=True)
        try:
            status = child.wait(timeout=105)
        except BaseException:
            from device_run import stop_group
            stop_group(child)
            raise
    if status:
        return [f"Device probe transport failed ({status}); inspect ssh.log and the declared SD2 run path"]
    result = json.loads((run / "device-result.json").read_text())
    for name in ["probe.stdout", "probe.stderr"]:
        with (run / name).open("x") as stream:
            stream.write(result.get(name, ""))
    try:
        evidence = json.loads(result.get("probe.stdout", ""))
    except ValueError:
        evidence = None
    if evidence is not None:
        write_json(run / "capabilities.json", evidence)
    if result.get("exit_code") or result.get("error"):
        return [f"Device GLES probe failed ({result.get('exit_code')}): {result.get('error')}; inspect probe logs"]
    if evidence is None:
        return ["Device probe returned no complete capability JSON"]
    if evidence.get("passed") is not True or evidence.get("presented") is not False or "OpenGL ES 3.2" not in evidence.get("version", ""):
        return ["Device capability/readback evidence is incomplete"]
    scope = "Integer vertex data-texture prototype; not product materials or wgpu/Bevy acceptance" if vertex_textures else "Read-only SSBO shader/draw diagnosis; does not change reported limits or establish wgpu/Bevy compatibility" if diagnostic else "Actual advertised limits and offscreen eight-SSBO/readback probe"
    write_json(run / "probe-scope.json", {"diagnostic_readonly": diagnostic, "vertex_data_textures": vertex_textures, "presented": False, "scope": scope})
    return []
