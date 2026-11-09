"""Native muOS application handoff probe; streamed from the lab, no game code."""

import ctypes
import hashlib
import json
import os
from pathlib import Path
import signal
import stat
import time


FRONTEND = Path('/opt/muos/frontend/muxfrontend')
FRAMEWORK = '/opt/muos/script/mux/frontend.sh'
ACT = Path('/tmp/act_go')
APP = Path('/tmp/app_go')
ROM = Path('/tmp/rom_go')
ACK = Path('/tmp/safe_quit')


def acknowledge(path=ACK):
    with path.open('xb') as output:
        output.flush()
        os.fsync(output.fileno())
        info = os.fstat(output.fileno())
    return {'path': str(path), 'device': info.st_dev, 'inode': info.st_ino}


def process(pid):
    root = Path('/proc') / str(pid)
    fields = (root / 'stat').read_text().split(') ', 1)[1].split()
    return {'pid': pid, 'parent': int(fields[1]), 'start': fields[19], 'state': fields[0],
            'exe': str((root / 'exe').resolve(strict=True)),
            'argv': [part.decode() for part in (root / 'cmdline').read_bytes().split(b'\0') if part]}


def frontends():
    result = []
    for item in Path('/proc').glob('[0-9]*'):
        try:
            row = process(int(item.name))
            if row['exe'] == str(FRONTEND) and row['state'] not in ('Z', 'X'):
                result.append(row)
        except OSError:
            pass
    return result


def queue(root, *, act=ACT, app=APP, rom=ROM):
    """Publish the standard app request only when no launch is already pending."""
    for path in (app, rom):
        if path.exists() or path.is_symlink():
            raise ValueError('A native application/content launch is already pending')
    fd = os.open(act, os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    state = None
    try:
        info = os.fstat(fd)
        before = os.pread(fd, 4097, 0)
        if not stat.S_ISREG(info.st_mode) or not 0 < len(before) <= 128 or before.strip() in (b'app', b'reboot', b'shutdown'):
            raise ValueError('Unsafe or busy native frontend action')
        with app.open('xb') as output:
            app_info = os.fstat(output.fileno())
            state = {'action_before_hex': before.hex(), 'action_device': info.st_dev, 'action_inode': info.st_ino,
                     'app_device': app_info.st_dev, 'app_inode': app_info.st_ino, 'app_value': str(root) + '\n'}
            output.write((str(root) + '\n').encode())
            output.flush()
            os.fsync(output.fileno())
        if os.pwrite(fd, b'app\n', 0) != 4:
            raise RuntimeError('Incomplete native app action write')
        os.ftruncate(fd, 4)
        os.fsync(fd)
        return state
    except BaseException:
        if state is not None:
            rollback(state, act=act, app=app)
        raise
    finally:
        os.close(fd)


def rollback(state, *, act=ACT, app=APP):
    """Only undo our unconsumed request; preserve firmware/user replacements."""
    try:
        info = app.lstat()
    except FileNotFoundError:
        return False
    if not stat.S_ISREG(info.st_mode) or (info.st_dev, info.st_ino) != (state['app_device'], state['app_inode']):
        return False
    value = app.read_text()
    if not state['app_value'].startswith(value):
        return False
    app.unlink()
    fd = os.open(act, os.O_RDWR | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        info = os.fstat(fd)
        before = bytes.fromhex(state['action_before_hex'])
        ours = [b'app\n', before, *(b'app\n'[:n] + before[n:] for n in range(1, 5))]
        if (info.st_dev, info.st_ino) == (state['action_device'], state['action_inode']) and os.pread(fd, 4097, 0) in ours:
            os.ftruncate(fd, 0)
            os.pwrite(fd, before, 0)
            os.fsync(fd)
    finally:
        os.close(fd)
    return True


def wait_for_complete_json(path, deadline, *, partial_grace=2.0):
    """Wait for the writer's exclusive-create JSON file to become readable."""
    partial_since = None
    partial_error = None
    while True:
        now = time.monotonic()
        if partial_error is not None and (now >= deadline or now - partial_since >= partial_grace):
            raise partial_error
        if now >= deadline:
            raise TimeoutError('Native graphics application did not finish')
        try:
            return json.loads(path.read_text())
        except FileNotFoundError:
            pass
        except json.JSONDecodeError as error:
            if partial_since is None:
                partial_since = now
            partial_error = error
            if partial_grace <= 0:
                raise
        time.sleep(.1)


APP_SOURCE = r'''import ctypes,json,os,time
from pathlib import Path
root=Path(__import__('sys').argv[1])
request=json.loads((root/'handoff.json').read_text())
assert ctypes.CDLL(None).prctl(15,b'rerac-app-probe',0,0,0)==0
def proc(pid):
 p=Path('/proc')/str(pid)
 fields=(p/'stat').read_text().split(') ',1)[1].split()
 return {'pid':pid,'parent':int(fields[1]),'start':fields[19],'exe':str((p/'exe').resolve()),'argv':[x.decode() for x in (p/'cmdline').read_bytes().split(b'\0') if x]}
parent=proc(os.getppid())
assert parent['pid']==request['framework']['pid'] and parent['start']==request['framework']['start']
assert parent['argv']==request['framework']['argv']
active=[]
for p in Path('/proc').glob('[0-9]*'):
 try:
  if (p/'exe').resolve(strict=True)==Path('/opt/muos/frontend/muxfrontend'):active.append(int(p.name))
 except OSError:pass
assert not active,'Firmware frontend still owns the screen during application execution'
foreground=Path('/opt/muos/config/system/foreground_process').read_text()
assert foreground=='rerac-app-probe'
environment={k:os.environ.get(k) for k in ['HOME','TMPDIR','XDG_RUNTIME_DIR','SDL_BLITTER_DISABLED','SDL_ROTATION','SDL_HQ_SCALER','SDL_GAMECONTROLLERCONFIG_FILE','RC_SETTINGS_FILE','RC_SAVE_DIR','RC_CACHE']}
assert environment['HOME']==str(root) and environment['TMPDIR']==str(root/'tmp')
with (root/'app-entered.json').open('x') as f:json.dump({'parent':parent,'pid':os.getpid(),'frontend_processes':active,'foreground':foreground,'environment':environment},f)
time.sleep(.25)
with (root/'app-exit.json').open('x') as f:json.dump({'passed':True,'exit_code':0},f)
'''


CONTROLLER_SOURCE = r'''
def control(root, controller, timeout):
 import ctypes,json,os,signal,subprocess,sys
 from pathlib import Path
 child=None;status=1;error=None;forced=False
 def interrupted(*unused):raise KeyboardInterrupt
 previous={s:signal.signal(s,interrupted) for s in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP]}
 try:
  env={k:v for k,v in os.environ.items() if not k.startswith(('LD_','PYTHON','RC_','WGPU_','MESA_','CRUSTY_','SDL_'))}
  env.update(RC_SETTINGS_FILE='0',RC_SAVE_DIR='0',RC_CACHE='0',RC_AUDIO='0',NO_COLOR='1',HOME=str(root),TMPDIR=str(root))
  argv=[sys.executable,'-B',controller,str(root/'launch-request.json')]
  parent=os.getpid()
  def parent_death():
   if ctypes.CDLL(None).prctl(1,signal.SIGTERM,0,0,0)!=0 or os.getppid()!=parent:os._exit(125)
  with (root/'controller.log').open('xb') as log:
   child=subprocess.Popen(argv,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,preexec_fn=parent_death)
   start=(Path('/proc')/str(child.pid)/'stat').read_text().split(') ',1)[1].split()[19]
   with (root/'controller-process.json').open('x') as f:json.dump({'pid':child.pid,'start_ticks':start,'argv':argv,'deadline':timeout},f)
   status=child.wait(timeout=timeout)
 except subprocess.TimeoutExpired:
  status=124;error='Native application controller deadline exceeded'
 except KeyboardInterrupt:
  status=130;error='Native application interrupted'
 except BaseException as failure:
  status=1;error=type(failure).__name__+': '+str(failure)
 finally:
  if child is not None and child.poll() is None:
   os.killpg(child.pid,signal.SIGTERM)
   try:child.wait(timeout=15)
   except subprocess.TimeoutExpired:
    forced=True;os.killpg(child.pid,signal.SIGKILL);child.wait()
  for signum,handler in previous.items():signal.signal(signum,handler)
  with (root/'native-app-exit.json').open('x') as f:json.dump({'exit_code':status,'error':error,'forced':forced},f)
 return status
'''
exec(CONTROLLER_SOURCE)


def graphics(request, root, configuration, runtime, observed, helpers):
    """Run the same frozen controller as a real child of the firmware launcher."""
    for path, expected in request['native_handoff'].items():
        if Path(path).is_symlink() or helpers['digest'](path) != expected:
            raise ValueError('Native application input changed: ' + path)
    current = frontends()
    if len(current) != 1 or current[0]['pid'] != observed['frontend']['pid'] or current[0]['start'] != observed['frontend']['start']:
        raise ValueError('Native frontend changed while preparing graphics')
    old = current[0]
    framework = process(old['parent'])
    if framework['argv'] != ['/bin/sh', FRAMEWORK] or any(p.exists() or p.is_symlink() for p in [APP, ROM, ACK]):
        raise ValueError('Native application launcher is busy or unrecognized')
    screensaver = Path('/opt/muos/config/settings/power/screensaver').read_bytes()
    entrypoint = 'game_image.py' if configuration.get('game_image') else 'launch.py'
    helpers['json_file'](root / 'handoff.json', {'frontend': old, 'framework': framework, 'controller_entry': str(runtime / 'runtime' / entrypoint)})
    prefix = APP_SOURCE.split('time.sleep(.25)')[0].replace('rerac-app-probe', 'rerac-launcher').replace('app-entered.json', 'native-app-entered.json')
    entry = prefix + CONTROLLER_SOURCE + "\nconfiguration=json.loads((root/'launch-request.json').read_text())\nraise SystemExit(control(root,request['controller_entry'],configuration['deadline']+50))\n"
    with (root / 'native-entry.py').open('x') as output:
        output.write(entry)
    wrapper = '''#!/bin/sh
. /opt/muos/script/var/func.sh
SETUP_APP rerac-launcher ""
export HOME="$1" TMPDIR="$1/tmp" RC_SETTINGS_FILE=0 RC_SAVE_DIR=0 RC_CACHE=0 RC_AUDIO=0
cd "$1" || exit 1
exec /usr/bin/python3 -B "$1/native-entry.py" "$1" >"$1/native-app.log" 2>&1
'''
    with (root / 'mux_launch.sh').open('x') as output:
        output.write(wrapper)
    (root / 'mux_launch.sh').chmod(0o755)
    state, error, status = None, None, 1
    after = []
    try:
        fresh = process(old['pid'])
        if fresh['start'] != old['start'] or fresh['exe'] != str(FRONTEND) or fresh['state'] in ('T', 't'):
            raise ValueError('Native frontend changed before graphics handoff')
        state = queue(root)
        helpers['json_file'](root / 'queue.json', state)
        helpers['json_file'](root / 'quit-ack.json', acknowledge())
        try:
            os.kill(old['pid'], signal.SIGTERM)
        except ProcessLookupError:
            pass
        deadline = time.monotonic() + configuration['deadline'] + 75
        app_exit = wait_for_complete_json(root / 'native-app-exit.json', deadline)
        status = app_exit['exit_code']
        if app_exit.get('error') is not None or app_exit.get('forced') is not False:
            error = 'Native application controller failed: ' + str(app_exit)
        deadline = time.monotonic() + 15
        while True:
            after = frontends()
            if len(after) == 1 and after[0]['pid'] != old['pid'] and after[0]['parent'] == framework['pid'] and after[0]['state'] in ('R', 'S') and Path('/opt/muos/config/system/foreground_process').read_text() == 'muxfrontend':
                break
            if time.monotonic() >= deadline:
                raise TimeoutError('Native graphics application did not return to menu')
            time.sleep(.1)
        if Path('/opt/muos/config/settings/power/screensaver').read_bytes() != screensaver:
            raise ValueError('User screensaver preference changed during graphics')
    except (OSError, ValueError, RuntimeError, TimeoutError, KeyboardInterrupt) as failure:
        error = type(failure).__name__ + ': ' + str(failure)
    finally:
        if state is not None:
            rollback(state)
    # Preserve the exact observation that satisfied the readiness contract. A
    # fresh process snapshot can catch ordinary menu I/O in state D immediately
    # afterwards; keep it separately without replacing the verified observation.
    helpers['json_file'](root / 'native-handoff.json', {'passed': error is None, 'error': error, 'frontend_before': old, 'frontend_after': after, 'frontend_final_observation': frontends(), 'framework': framework, 'screensaver_before_hex': screensaver.hex(), 'screensaver_after_hex': Path('/opt/muos/config/settings/power/screensaver').read_bytes().hex()})
    return status, error


def execute(request, collect, helpers):
    mount, inventory = helpers['verify_device'](request, collect)
    for path, expected in request['handoff_files'].items():
        if Path(path).is_symlink() or helpers['digest'](path) != expected:
            raise ValueError('Native muOS application input changed: ' + path)
    fields = Path('/opt/muos/config/system/foreground_process')
    if fields.read_text() != 'muxfrontend' or any(p.exists() or p.is_symlink() for p in [APP, ROM, ACK]):
        raise ValueError('Native frontend is busy; no application handoff attempted')
    current = frontends()
    if len(current) != 1 or current[0]['state'] in ('T', 't'):
        raise ValueError('Expected exactly one live native frontend')
    old = current[0]
    framework = process(old['parent'])
    if framework['argv'] != ['/bin/sh', FRAMEWORK]:
        raise ValueError('Frontend is not owned by the pinned native launcher loop')
    root = helpers['run_path'](request['run_id'])
    helpers['directories'](root.parent)
    root.mkdir(exist_ok=False)
    (root / 'tmp').mkdir()
    owned = ['manifest.json', 'inventory.json', 'handoff.json', 'queue.json', 'quit-ack.json', 'mux_launch.sh', 'app-probe.py', 'app.log', 'app-entered.json', 'app-exit.json', 'result.json', 'tmp/']
    helpers['json_file'](root / 'manifest.json', {'schema': 1, 'kind': 'rerac-owned-native-app-probe', 'device_path': str(root), 'mount': mount, 'host_evidence': request['host_evidence'], 'owned_paths': owned,
        'purpose': 'Probe actual muOS frontend exit -> app mux_launch.sh -> menu return; no graphics/game',
        'os_ipc': ['/tmp/app_go', '/tmp/act_go', '/tmp/safe_quit'],
        'cleanup': 'Only this exact SD2 run is disposable after evidence retrieval. Native launcher consumes its transient IPC. Preserve user settings, content and all shared releases.'})
    helpers['json_file'](root / 'inventory.json', inventory)
    helpers['json_file'](root / 'handoff.json', {'frontend': old, 'framework': framework, 'handoff_files': request['handoff_files']})
    (root / 'app-probe.py').write_text(APP_SOURCE)
    wrapper = '''#!/bin/sh
. /opt/muos/script/var/func.sh
SETUP_APP rerac-app-probe ""
export HOME="$1" TMPDIR="$1/tmp" RC_SETTINGS_FILE=0 RC_SAVE_DIR=0 RC_CACHE=0 RC_AUDIO=0
cd "$1" || exit 1
exec /usr/bin/python3 -B "$1/app-probe.py" "$1" >"$1/app.log" 2>&1
'''
    with (root / 'mux_launch.sh').open('x') as output:
        output.write(wrapper)
    (root / 'mux_launch.sh').chmod(0o755)
    screensaver = Path('/opt/muos/config/settings/power/screensaver').read_bytes()
    state, error = None, None
    try:
        keys = ['pid', 'parent', 'start', 'exe', 'argv']
        if any(process(before['pid'])[key] != before[key] for before in [old, framework] for key in keys):
            raise ValueError('Native frontend identity changed before handoff')
        state = queue(root)
        helpers['json_file'](root / 'queue.json', state)
        fresh = process(old['pid'])
        if any(fresh[key] != old[key] for key in keys) or fresh['state'] in ('T', 't'):
            raise ValueError('Native frontend changed while publishing the app request')
        # The pinned shell waits for this acknowledgement after its UI exits.
        # A signal alone exits the UI but leaves EXEC_MUX waiting forever.
        helpers['json_file'](root / 'quit-ack.json', acknowledge())
        try:
            os.kill(old['pid'], signal.SIGTERM)
        except ProcessLookupError:
            pass  # The UI can observe the acknowledgement and exit first.
        deadline = time.monotonic() + 25
        while not (root / 'app-exit.json').is_file():
            if time.monotonic() >= deadline:
                raise TimeoutError('Native launcher did not complete the probe application')
            time.sleep(.1)
        deadline = time.monotonic() + 15
        while True:
            after = frontends()
            if len(after) == 1 and after[0]['pid'] != old['pid'] and after[0]['parent'] == framework['pid'] and fields.read_text() == 'muxfrontend':
                break
            if time.monotonic() >= deadline:
                raise TimeoutError('Native application did not return to its frontend')
            time.sleep(.1)
        if Path('/opt/muos/config/settings/power/screensaver').read_bytes() != screensaver:
            raise ValueError('User screensaver preference changed during the probe')
    except (OSError, ValueError, RuntimeError, TimeoutError) as failure:
        error = type(failure).__name__ + ': ' + str(failure)
    finally:
        if state is not None:
            rollback(state)
    returned = {name: (root / name).read_text() for name in ['manifest.json', 'handoff.json', 'queue.json', 'quit-ack.json', 'app-entered.json', 'app-exit.json', 'app.log'] if (root / name).is_file()}
    result = {'schema': 1, 'passed': error is None, 'error': error, 'device_path': str(root), 'frontend_before': old, 'frontend_after': frontends(), 'screensaver_before_hex': screensaver.hex(), 'screensaver_after_hex': Path('/opt/muos/config/settings/power/screensaver').read_bytes().hex(), 'returned': returned, 'scope': 'Actual stock frontend application handoff and menu return only; no graphics, controls, audio or game acceptance'}
    helpers['json_file'](root / 'result.json', result)
    return result
