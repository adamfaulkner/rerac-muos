"""Streamed template; app, payload and PORT_SOURCE are supplied by the host."""
from pathlib import Path
import json, os, shutil, signal, sys
PORT = Path('/mnt/sdcard/rerac/port')
TEST = Path('/mnt/sdcard/rerac/lab/runs') / payload['name']
FIELD = Path('/opt/muos/config/system/foreground_process')
config = json.loads((PORT / 'installation.json').read_text())
new_game = payload['candidate']
if not any(row[1] == '/mnt/sdcard' and 'rw' in row[3].split(',') for row in (line.split() for line in Path('/proc/mounts').read_text().splitlines())):
    raise RuntimeError('SD2 is not mounted read/write')
if TEST.exists() or TEST.is_symlink(): raise RuntimeError('Focused test directory already exists')
if any(p.exists() or p.is_symlink() for p in (Path('/tmp/app_go'), Path('/tmp/rom_go'), Path('/tmp/safe_quit'))): raise RuntimeError('Native application queue is busy')
frontends = app['frontends']()
if FIELD.read_text().strip() != 'muxfrontend' or len(frontends) != 1: raise RuntimeError('The muOS menu is not idle')
for item in Path('/proc').glob('[0-9]*'):
    try:
        row = app['process'](int(item.name))
        if any(s in (' '.join(row['argv']) + ' ' + row['exe']) for s in ('rerac.aarch64', 'rerac_port.py', 'rerac-launcher')):
            raise RuntimeError('A ReRAC game is already running')
    except (OSError, ValueError, IndexError): pass
old = frontends[0]
framework = app['process'](old['parent'])
if framework['argv'] != ['/bin/sh', '/opt/muos/script/mux/frontend.sh']: raise RuntimeError('Unexpected frontend framework')
TEST.mkdir()
runtime = Path(config['controller']).parent
shutil.copytree(runtime, TEST / 'runtime')
shutil.copy2(runtime.parent / 'build-info.json', TEST / 'build-info.json')
client = TEST / 'runtime/client.py'
text = client.read_text()
start = text.index('def play_environment(')
end = text.index('\ndef environment(', start)
section = text[start:end]
needle = '    return env\n'
if section.count(needle) != 1: raise RuntimeError('Unexpected play environment implementation')
section = section.replace(needle, "    env.update(" + repr(payload["env"]) + ")\n    env.update(RC_PERF_REPORT=str(Path(root) / 'performance.json'), RC_SCREENSHOT=str(Path(root) / 'frame.png'))\n" + needle)
client.write_text(text[:start] + section + text[end:])
launch = TEST / 'runtime/launch.py'
launch_text = launch.read_text()
needle = '                    process = subprocess.Popen(arguments, env=application_env,'
if launch_text.count(needle) != 1:
    raise RuntimeError('Unexpected owned supervisor spawn')
replacement = "                    application_env['RC_PLAY_SCRIPT'] = " + repr(payload['env']['RC_PLAY_SCRIPT']) + "\n"
replacement += "                    log.write(('shader cache input route: ' + application_env['RC_PLAY_SCRIPT'] + '\\n').encode()); log.flush()\n"
replacement += needle
launch.write_text(launch_text.replace(needle, replacement))

port_script = PORT_SOURCE
port_script = port_script.replace("PORT = Path('/mnt/sdcard/rerac/port')", "PORT = Path('/mnt/sdcard/rerac/port')\nTEST = Path(" + repr(str(TEST)) + ")")
port_script = port_script.replace("request = dict(config['request'])", "request = dict(config['request'])\n    request['executable'] = " + repr(new_game['executable']) + "\n    request['executable_sha256'] = " + repr(new_game['sha256']))
port_script = port_script.replace("controller = Path(config['controller'])", "controller = TEST / 'runtime/launch.py'")
port_script = port_script.replace("(root / 'controller.log', PORT / 'last-controller.log')", "(root / 'controller.log', TEST / 'last-controller.log')")
port_script = port_script.replace("(root / 'client.log', PORT / 'last-game.log')", "(root / 'client.log', TEST / 'last-game.log')")
port_script = port_script.replace("            shutil.rmtree(root)", "            for artifact in ('performance.json', 'frame.png', 'controller-result.json', 'namespace.json'):\n                if (root / artifact).is_file(): shutil.copy2(root / artifact, TEST / artifact)\n            shutil.rmtree(root)")
(TEST / 'rerac_port_test.py').write_text(port_script)
(TEST / 'mux_launch.sh').write_text('#!/bin/sh\n. /opt/muos/script/var/func.sh\nSETUP_APP rerac-launcher ""\ncd /mnt/sdcard/rerac/port || exit 1\n' + f'exec python3 -B {TEST}/rerac_port_test.py >>{TEST}/ports.log 2>&1\n')
(TEST / 'mux_launch.sh').chmod(0o755)
(TEST / 'manifest.json').write_text(json.dumps({'kind':'rerac-native-resolution-comparison', 'candidate':new_game, 'level':int(payload['env']['RC_LEVEL']), 'env':payload['env'], 'save_dir':'0', 'settings_file':'0', 'runtime':str(runtime)}, indent=2))
state = app['queue'](TEST)
(TEST / 'queue.json').write_text(json.dumps(state, indent=2))
for before in [old,framework]:
    if any(app['process'](before['pid']).get(k) != before[k] for k in ['pid','parent','start','exe','argv']):
        app['rollback'](state)
        raise RuntimeError('Frontend identity changed')
app['acknowledge']()
os.kill(old['pid'], signal.SIGTERM)
print(json.dumps({'queued': True, 'test_directory': str(TEST), 'save_dir': '0', 'audio': True}), flush=True)
