"""Queue one isolated population run; --dry-run writes its source without SSH."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from common import repo, scripts, work, ssh, ssh_env, name_for

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('candidate', type=Path, help='Deployed executable/sha256 JSON')
parser.add_argument('level', type=int, choices=range(19))
parser.add_argument('--mode', choices=('sweep', 'pull', 'pause', 'menu', 'firstuse'), default='sweep')
parser.add_argument('--dry-run', action='store_true')
args = parser.parse_args()
candidate = json.loads(args.candidate.read_text())
if (set(candidate) != {'executable', 'sha256'}
    or not re.fullmatch(r'/mnt/sdcard/rerac/lab/releases/sha256-[0-9a-f]{64}/rerac.aarch64', candidate['executable'])
    or not re.fullmatch(r'[0-9a-f]{64}', candidate['sha256'])):
    raise ValueError('Expected a deployed SD2 candidate selector')
mode, level = args.mode, args.level
if mode != 'sweep' and level != {'pull': 2, 'pause': 5, 'menu': 0, 'firstuse': 6}[mode]:
    raise ValueError('Wrong level for supplemental fixture')
name = name_for(level, mode)
env = dict(RC_SETTINGS_FILE='0', RC_SAVE_DIR='0', RC_CACHE='0', RC_LEVEL=str(level),
           RC_FRONTEND=str(int(mode == 'menu')), RC_SCENE='0', RC_RESOLUTION='window',
           RC_ASPECT='4:3', RC_GFX_ANTI_ALIASING='off', RC_GFX_DETAIL='reduced',
           RC_TFRAG_FIXED_LOD1='auto', RC_NATIVE_FRAME_ALIAS='1', RC_TFRAG_OPAQUE_SPLIT='1',
           RC_AUDIO='1', RC_INPUT_TRACE='0', RC_CAPTURE_WINDOW='1',
           RUST_LOG='info,wgpu_hal::gles::program_binary=info', RC_HANDHELD_BRIGHTNESS='2',
           RC_SHADER_CACHE_SWEEP=str(int(mode == 'sweep')), RERAC_TEST_BLARG_ESCAPE=str(int(mode == 'firstuse')),
           WGPU_GLES_PROGRAM_CACHE_DIR='/mnt/sdcard/rerac/cache/gl-programs-v1',
           RC_PLAY_SCRIPT='0-3599:rstick 0 0', RC_PERF_SECONDS='10', WGPU_GLES_TIMINGS='1',
           WGPU_GLES_COMMAND_TIMINGS='0', RC_CPU_DIAGNOSTICS='0', RC_WHOLE_SYSTEM_TIMINGS='0')
if mode == 'pull':
    env.update(RC_HERO_AT='136.17,263.00,31.00,-1.571', RC_GIVE_ITEMS='12', RC_PIPELINE_TRACE='1',
               RC_PLAY_SCRIPT=','.join(f'{tick}-{tick+1}:press CIRCLE' for tick in range(120,721,60)))
if mode == 'pause':
    env.update(RC_PLAY_SCRIPT='600-601:press START', RC_MENU_TRACE='1')
if mode == 'menu':
    env['RC_PLAY_SCRIPT'] = '600-601:press CROSS'
if mode == 'firstuse':
    env.update(RC_MOBY_EXPLOSION_PREWARM='0', RC_PIPELINE_TRACE='1')
payload = {'name': name, 'candidate': candidate, 'env': env}
app = (repo / 'tools/handheld/src/muos_app_run.py').read_text()
port = (repo / 'packaging/portmaster/rerac_port.py').read_text()
source = ('app={}\nexec(compile(' + repr(app) + ", 'muos_app_run.py', 'exec'), app)\n"
          + 'payload=' + repr(payload) + '\nPORT_SOURCE=' + repr(port) + '\n'
          + (scripts / 'device_queue.py').read_text())
compile(source, name + '.py', 'exec')
if args.dry_run:
    out = work / ('dry-run-' + name)
else:
    out = work / name
out.mkdir(exist_ok=False)
(out / 'device-queue.py').write_text(source)
if not args.dry_run:
    result = subprocess.run(ssh, input=source.encode(), env=ssh_env(), timeout=30, capture_output=True)
    (out / 'queue-stdout.log').write_bytes(result.stdout)
    (out / 'queue-stderr.log').write_bytes(result.stderr)
    print(result.stdout.decode(), end='')
    if result.returncode:
        raise RuntimeError(result.stderr.decode())
print(name)
