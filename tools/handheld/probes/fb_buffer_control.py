"""Supervise an isolated three/four-buffer test; restore fb0 before releasing play lock.

Linux ARM64 fbdev ABI only. Child uses inherited lock fd in its isolated launcher.
Never change an installed launcher or allocate/assume extra framebuffer memory.
"""
import fcntl
import json
import os
from pathlib import Path
import signal
import struct
import subprocess
import sys

GET_VAR, PUT_VAR, GET_FIX = 0x4600, 0x4601, 0x4602

def query(fd, op, size):
    value = bytearray(size)
    fcntl.ioctl(fd, op, value, True)
    return value

def u32(value, offset):
    return struct.unpack_from('=I', value, offset)[0]

def geometry(value):
    return dict(zip(('width','height','virtual_width','virtual_height','xoffset','yoffset','bpp'), struct.unpack_from('=7I', value)))

def main():
    script, receipt_path = map(Path, sys.argv[1:3])
    slots = int(sys.argv[3]) if len(sys.argv)>3 else 3
    if slots not in (3,4): raise ValueError('Only three or four slots supported')
    if script.parent != receipt_path.parent or not str(script).startswith('/mnt/sdcard/rerac/lab/runs/'):
        raise RuntimeError('Expected isolated SD2 test')
    if not any(v[1] == '/mnt/sdcard' and 'rw' in v[3].split(',') for v in map(str.split, Path('/proc/mounts').read_text().splitlines())):
        raise RuntimeError('SD2 unavailable')
    report = {'kind':'rerac-buffer-control', 'slots':slots, 'restored':False}
    with open('/mnt/sdcard/rerac/port/play.lock', 'r+') as lease:
        fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fd = os.open('/dev/fb0', os.O_RDWR | os.O_CLOEXEC)
        changed = False
        child = None
        def forward(signum, _frame):
            if child is None:
                raise SystemExit(128 + signum)
            if child.poll() is None:
                child.send_signal(signum)
        signal.signal(signal.SIGTERM, forward)
        signal.signal(signal.SIGINT, forward)
        try:
            original = query(fd, GET_VAR, 160)
            fixed = query(fd, GET_FIX, 80)
            report.update(original_hex=original.hex(), fixed_hex=fixed.hex(), before=geometry(original))
            if (u32(original,0),u32(original,4),u32(original,24)) != (640,480,32):
                raise RuntimeError('Unexpected display mode')
            if u32(fixed,24) < u32(fixed,48)*u32(original,4)*slots:
                raise RuntimeError('Insufficient framebuffer backing for requested slots')
            desired = bytearray(original)
            struct.pack_into('=I', desired,12,u32(original,4)*slots)
            struct.pack_into('=II', desired,16,0,0)
            struct.pack_into('=I', desired,84,0)  # FB_ACTIVATE_NOW
            requested = bytes(desired)
            changed = True
            fcntl.ioctl(fd, PUT_VAR, desired, True)
            actual = query(fd, GET_VAR,160)
            fixed_after = query(fd, GET_FIX,80)
            report['configured'] = geometry(actual)
            if geometry(actual) != geometry(requested) or actual[24:84] != original[24:84] or fixed_after != fixed:
                raise RuntimeError('Framebuffer did not retain expected geometry/allocation')
            child = subprocess.Popen([sys.executable,'-B',str(script)], pass_fds=(lease.fileno(),),
                env=dict(os.environ, RC_FB_TEST_LOCK_FD=str(lease.fileno())))
            report['child_exit'] = child.wait()
            return report['child_exit']
        finally:
            try:
                if changed:
                    signal.signal(signal.SIGTERM, signal.SIG_IGN)
                    signal.signal(signal.SIGINT, signal.SIG_IGN)
                    # The child owns the controller/game lifecycle. Never restore
                    # a live producer's display after an incomplete child exit.
                    for proc in Path('/proc').glob('[0-9]*'):
                        if int(proc.name) == os.getpid(): continue
                        try:
                            argv = (proc / 'cmdline').read_bytes().split(b'\0')
                            if any(a.endswith(b'/rerac.aarch64') or str(script.parent).encode() in a for a in argv if a):
                                raise RuntimeError('Owned game/controller still active; refusing mode restore')
                        except (FileNotFoundError, ProcessLookupError, PermissionError):
                            pass
                    current = query(fd, GET_VAR,160)
                    current_fixed = query(fd, GET_FIX,80)
                    if current[0:16] not in (requested[0:16], original[0:16]) or current[24:84] != original[24:84] or current_fixed != fixed:
                        raise RuntimeError('Framebuffer ownership changed; refusing unrelated mode restore')
                    fcntl.ioctl(fd, PUT_VAR, original, True)
                    restored = query(fd, GET_VAR,160)
                    report['after'] = geometry(restored)
                    report['restored'] = geometry(restored) == report['before']
                    if not report['restored']: raise RuntimeError('Original framebuffer geometry not restored')
            finally:
                os.close(fd)
                receipt_path.write_text(json.dumps(report,indent=2))

if __name__ == '__main__':
    raise SystemExit(main())
