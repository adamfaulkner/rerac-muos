"""Guest-only software GLES client; never uses the Crusty/physical driver path."""

import json
import errno
import os
from pathlib import Path
import signal
import subprocess
import select
import resource
import re
import sys
import time
import queue
import threading


def allocator_environment(base_env, arena_max=None):
    """Keep ambient allocator policy out of controls; tune only this child."""
    if arena_max is not None and (type(arena_max) is not int or arena_max != 2):
        raise ValueError('Only the explicit two-arena diagnostic is supported')
    env = {key: value for key, value in base_env.items() if not key.startswith('MALLOC_') and key != 'GLIBC_TUNABLES'}
    if arena_max is not None:
        env['MALLOC_ARENA_MAX'] = str(arena_max)
    return env


def memory_snapshot(proc=Path('/proc')):
    """Called inside the owned PID namespace; never samples host user games."""
    started = time.monotonic()
    rows = []
    for folder in proc.glob('[0-9]*'):
        try:
            status = (folder / 'status').read_text()
            rollup = (folder / 'smaps_rollup').read_text()
            fields = {key: int(value) for key, value in re.findall(r'^(VmRSS|VmHWM|VmSwap):\s+(\d+) kB$', status, re.M)}
            mapped = {key: int(value) for key, value in re.findall(r'^(Pss|Pss_Anon|Pss_File|Pss_Shmem|Private_Dirty|Anonymous|Swap):\s+(\d+) kB$', rollup, re.M)}
            threads = re.search(r'^Threads:\s+(\d+)$', status, re.M)
            if 'Pss' not in mapped or not fields:
                continue
            rows.append({'pid': int(folder.name), 'name': status.splitlines()[0].partition(':')[2].strip(), 'rss_kib': fields.get('VmRSS', 0), 'hwm_kib': fields.get('VmHWM', 0), 'pss_kib': mapped['Pss'], 'swap_kib': fields.get('VmSwap', 0), 'threads': int(threads[1]) if threads else None, 'rollup_kib': mapped})
        except (OSError, ValueError):
            # Processes can exit between directory enumeration and smaps reads.
            continue
    meminfo = proc / 'meminfo'
    system = {key: int(value) for key, value in re.findall(r'^(MemTotal|MemAvailable|MemFree|SwapTotal|SwapFree|Dirty|Writeback|Shmem):\s+(\d+) kB$', meminfo.read_text(), re.M)} if meminfo.is_file() else {}
    return {'time': time.monotonic(), 'collection_seconds': time.monotonic() - started, 'processes': rows, 'pss_kib': sum(row['pss_kib'] for row in rows), 'rss_kib': sum(row['rss_kib'] for row in rows), 'guest_meminfo_kib': system}


class MemorySampler:
    """A slow /proc read must never stop client log draining or its deadline.

    Linux can wait for the process mmap lock during smaps_rollup reads under
    heavy reclaim. The single daemon only publishes observations; the owner
    remains responsible for all files, processes and timeouts. No joining a
    potentially blocked kernel read at teardown.
    """
    def __init__(self, interval, snapshot=memory_snapshot):
        self.stopped = threading.Event()
        self.samples = queue.Queue(maxsize=1)
        self.thread = threading.Thread(target=self.collect, args=(interval, snapshot), daemon=True)
        self.thread.start()

    def collect(self, interval, snapshot):
        while not self.stopped.is_set():
            try:
                result = snapshot()
            except Exception as error:
                result = error
            while not self.stopped.is_set():
                try:
                    self.samples.put(result, timeout=0.1)
                    break
                except queue.Full:
                    pass
            if isinstance(result, Exception) or self.stopped.wait(interval):
                return

    def poll(self):
        try:
            result = self.samples.get_nowait()
        except queue.Empty:
            return None
        if isinstance(result, Exception):
            raise RuntimeError('Guest memory sampling failed') from result
        return result

    def close(self):
        self.stopped.set()


def run(root, display, base_env):
    info = json.loads(Path('/lab/software/overlay-info.json').read_text())
    mode = info['mode']
    if mode not in ['egl', 'surface', 'words', 'game']:
        raise ValueError('Unknown software probe')
    env = {key: value for key, value in base_env.items() if not key.startswith(('LD_', 'MESA_', 'CRUSTY_', 'WGPU_', 'SDL_', 'EGL_', 'LIBGL_', 'GALLIUM_', '__EGL_'))}
    env = allocator_environment(env)
    env.pop('WAYLAND_DISPLAY', None)
    env.pop('WAYLAND_SOCKET', None)
    env.update(DISPLAY=display, LD_LIBRARY_PATH='/lab/software/lib',
               LC_ALL='C.UTF-8', XLOCALEDIR='/tmp/share/X11/locale',
               __EGL_VENDOR_LIBRARY_FILENAMES='/lab/software/egl-mesa.json',
               LIBGL_DRIVERS_PATH='/lab/software/lib', LIBGL_ALWAYS_SOFTWARE='1',
               GALLIUM_DRIVER='llvmpipe', LP_NUM_THREADS='4',
               WGPU_BACKEND='gl', MESA_GL_VERSION_OVERRIDE='3.2',
               MESA_SHADER_CACHE_DIR=str(root / 'tmp/cache'),
               RC_SETTINGS_FILE='0', RC_SAVE_DIR='0', RC_CACHE='0', RC_AUDIO='0')
    env['NO_COLOR'] = '1'
    argv = ['/lab/software/probe/' + mode + '-probe.aarch64', '--report', str(root / (mode + '-report.json'))]
    argv += ['--readback', str(root / 'egl-readback.rgba')] if mode == 'egl' else ['--x11']
    if mode == 'words':
        candidate = json.loads(Path('/lab/software/probe/build-info.json').read_text())
        argv = ['/lab/software/probe/vertex-data-probe.aarch64', *candidate['arguments']]
    if mode == 'game':
        request = json.loads(Path('/lab/game-fixture.json').read_text())
        env = allocator_environment(env, request.get('malloc_arena_max'))
        if request.get('malloc_arena_max') is not None:
            probe = subprocess.run(['/lib/ld-linux-aarch64.so.1', '--list-tunables'], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True, timeout=10)
            (root / 'software-malloc-tunables.txt').write_bytes(probe.stdout)
            if not re.search(rb'^glibc\.malloc\.arena_max: 0x2 \(', probe.stdout, re.M):
                raise RuntimeError('Pinned target loader did not confirm the requested two-arena policy')
        fixture = Path('/game-data')
        if not os.statvfs(fixture).f_flag & os.ST_RDONLY:
            raise RuntimeError('Guest fixture share must be read-only before the write-rejection probe')
        try:
            with (fixture / '.rerac-readonly-probe').open('xb'):
                pass
        except OSError as error:
            if error.errno != errno.EROFS:
                raise
            rejected = error.errno
        else:
            raise RuntimeError('Guest fixture write unexpectedly succeeded')
        with (root / 'game-fixture-readonly.json').open('x') as output:
            json.dump({'read_only': True, 'write_errno': rejected, 'mount': str(fixture)}, output)
        env.update(RC_DATA_DIR=str(fixture), RC_EXTRACTED=str(fixture), RC_LEVEL=str(request['level']),
                   RC_WINDOW_SIZE='640x480',
                   RC_PIPELINE_SYNC='1',
                   RC_FRONTEND='0', RC_SCENE='0', RC_ASPECT='4:3', RC_RESOLUTION='window', RC_FULLSCREEN='1',
                   RC_CAPTURE_WINDOW='1', RC_SCREENSHOT_FRAME='180', RC_SCREENSHOT=str(root / 'frame.png'),
                   RC_RENDER_DIAG='1', RC_VERTEX_DATA_KEEP_STORAGE='0', RC_MESH_SLAB_DEFAULT_NODES='0', RC_STABLE_MASK='1', RC_SWAY='1')
        argv = ['/lab/software/probe/rerac.aarch64', '--data-dir', str(fixture)]
    with (root / 'software-client-command.json').open('x') as output:
        json.dump({'argv': argv, 'environment': env, 'scope': 'Lab-only ARM Mesa overlay, no client Crusty or physical driver'}, output)
    with (root / 'software-client.log').open('xb') as log:
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        child = subprocess.Popen(argv, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True, cwd=root / 'tmp')
        forced, timed_out = False, False
        deadline = time.monotonic() + (1200 if mode == 'game' else 90)
        interval = 5 if mode == 'game' else 0.5
        summary = {'sample_interval_seconds': interval, 'samples': 0, 'peak_sampled_pss_kib': 0, 'peak_sampled_rss_kib': 0, 'client_hwm_kib': 0, 'scope': 'Owned worker PID namespace including software-driver mappings; sampled peaks can miss transients; excludes guest kernel/outside supervisors and cannot predict Mali memory or H700 performance'}
        sampler = None
        try:
            sampler = MemorySampler(interval)
            with (root / 'software-memory.jsonl').open('x') as samples:
                while child.poll() is None:
                    now = time.monotonic()
                    if now >= deadline:
                        timed_out = True
                        raise subprocess.TimeoutExpired(argv, 1200 if mode == 'game' else 90)
                    snapshot = sampler.poll()
                    if snapshot is not None:
                        samples.write(json.dumps(snapshot) + '\n')
                        samples.flush()
                        summary['samples'] += 1
                        summary['peak_sampled_pss_kib'] = max(summary['peak_sampled_pss_kib'], snapshot['pss_kib'])
                        summary['peak_sampled_rss_kib'] = max(summary['peak_sampled_rss_kib'], snapshot['rss_kib'])
                        summary['client_hwm_kib'] = max(summary['client_hwm_kib'], *(row['hwm_kib'] for row in snapshot['processes'] if row['pid'] == child.pid), 0)
                        if mode == 'game' or summary['samples'] % 20 == 1:
                            print('RERAC_SOFTWARE_MEMORY ' + json.dumps({'pss_kib': snapshot['pss_kib'], 'client_hwm_kib': summary['client_hwm_kib'], 'samples': summary['samples']}), flush=True)
                    if select.select([child.stdout], [], [], 0.1)[0]:
                        data = os.read(child.stdout.fileno(), 16384)
                        if data:
                            log.write(data)
                            log.flush()
                            sys.stdout.buffer.write(data)
                            sys.stdout.buffer.flush()
                code = child.returncode
        finally:
            if sampler is not None:
                sampler.close()
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait()
                forced = True
            drain_deadline, eof = time.monotonic() + 1, False
            while time.monotonic() < drain_deadline and select.select([child.stdout], [], [], 0.05)[0]:
                tail = os.read(child.stdout.fileno(), 16384)
                if not tail:
                    eof = True
                    break
                log.write(tail)
                sys.stdout.buffer.write(tail)
                sys.stdout.buffer.flush()
            child.stdout.close()
            with (root / 'software-memory.json').open('x') as output:
                json.dump(summary, output)
            with (root / 'software-client-exit.json').open('x') as output:
                json.dump({'exit_code': child.returncode, 'forced': forced, 'timed_out': timed_out, 'stdout_eof': eof}, output)
    return code
