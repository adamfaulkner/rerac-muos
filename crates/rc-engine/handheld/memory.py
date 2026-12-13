"""Owned cgroup-v1 memory lease; supervisors stay outside the limited subtree.

Only a watcher mounts the memory controller, in its private mount namespace.
It creates a new child of its existing memory cgroup, never changes ancestor
limits, and passes that new directory descriptor to the worker. Workers move
only themselves, close the descriptor, then launch their children. A pipe EOF
survives controller death; the watcher waits for the namespace guardian to
finish, removes the empty group and unmounts its private views. Ordinary receipts
and the empty underlying IPC mountpoint stay in the owned run (SD2 on hardware).

Accounting excludes some driver allocations and uses first-touch shared-page
charging. This ceiling is containment, not a measurement of full stack PSS/GPU
memory. See Linux v4.9 Documentation/cgroup-v1/memory.txt.
Mounting a previously unbound controller registers its unlimited root globally;
that kernel metadata can outlive the private mount. Existing tasks are never
migrated and only the newly created child receives limits.
"""

import array
import ctypes
import errno
import json
import os
from pathlib import Path, PurePosixPath
import re
import signal
import socket
import stat
import struct
import time

from namespaces import Linux, NEWNS, PRIVATE, REC, NOSUID, NODEV, NOEXEC


MIB = 1024 * 1024
CGROUP_MAGIC = 0x27E0EB
MAXIMUM_BYTES = 650 * MIB


def valid_limit(value):
    return type(value) is int and 16 * MIB <= value <= MAXIMUM_BYTES and value % 4096 == 0


def membership(text):
    for line in text.splitlines():
        _, controllers, path = line.split(':', 2)
        if 'memory' in controllers.split(','):
            parsed = PurePosixPath(path)
            if not path.startswith('/') or str(parsed) != path or '..' in parsed.parts:
                raise ValueError('Unsafe current memory cgroup path')
            return path
    return None


def read_control(directory, name):
    fd = os.open(name, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW, dir_fd=directory)
    try:
        data = os.read(fd, 65537)
        if len(data) > 65536:
            raise ValueError('Oversized memory control value')
        return data.decode('ascii').strip()
    finally:
        os.close(fd)


def write_control(directory, name, value):
    fd = os.open(name, os.O_WRONLY | os.O_CLOEXEC | os.O_NOFOLLOW, dir_fd=directory)
    try:
        data = (str(value) + '\n').encode('ascii')
        if os.write(fd, data) != len(data):
            raise RuntimeError('Incomplete memory control write: ' + name)
    finally:
        os.close(fd)


def controls(directory):
    result = {name: int(read_control(directory, 'memory.' + name)) for name in
              ['limit_in_bytes', 'memsw.limit_in_bytes', 'swappiness', 'move_charge_at_immigrate']}
    result['oom_control'] = dict(line.split() for line in read_control(directory, 'memory.oom_control').splitlines())
    return result


def check_controls(values, limit):
    if (values.get('limit_in_bytes') != limit or values.get('memsw.limit_in_bytes') != limit
            or values.get('swappiness') != 0 or values.get('move_charge_at_immigrate') != 0
            or values.get('oom_control', {}).get('oom_kill_disable') != '0'):
        raise RuntimeError('Kernel did not accept the exact owned memory/combined-swap limits')


def snapshot(directory):
    names = ['usage_in_bytes', 'max_usage_in_bytes', 'failcnt', 'memsw.usage_in_bytes', 'memsw.max_usage_in_bytes', 'memsw.failcnt']
    return {**{name: int(read_control(directory, 'memory.' + name)) for name in names},
            'stat': dict((key, int(value)) for key, value in (line.split() for line in read_control(directory, 'memory.stat').splitlines())),
            'processes': [int(value) for value in read_control(directory, 'cgroup.procs').split()]}


def descriptor_identity(fd):
    info = os.fstat(fd)
    buffer = ctypes.create_string_buffer(256)
    linux = Linux()
    linux.libc.fstatfs.argtypes = [ctypes.c_int, ctypes.c_void_p]
    linux.checked(linux.libc.fstatfs(fd, buffer), 'fstatfs memory directory')
    if not stat.S_ISDIR(info.st_mode) or struct.unpack_from('l', buffer.raw)[0] != CGROUP_MAGIC:
        raise ValueError('Memory descriptor is not a cgroup-v1 directory')
    return {'device': info.st_dev, 'inode': info.st_ino}


def join_current_process(fd, lease):
    """Use only an inherited verified descriptor; never migrate a named PID."""
    try:
        if descriptor_identity(fd) != lease.get('directory_identity') or not valid_limit(lease.get('limit_bytes')):
            raise ValueError('Memory lease descriptor/limit differs')
        check_controls(controls(fd), lease['limit_bytes'])
        before = membership(Path('/proc/self/cgroup').read_text())
        if before != lease['parent_path']:
            raise RuntimeError('Worker already belongs to a different memory group')
        write_control(fd, 'cgroup.procs', os.getpid())
        after = membership(Path('/proc/self/cgroup').read_text())
        if after != lease['group_path']:
            raise RuntimeError('Worker did not enter its owned memory group')
        return {'pid': os.getpid(), 'before': before, 'after': after, 'limit_bytes': lease['limit_bytes']}
    finally:
        os.close(fd)


def close_other_descriptors(keep):
    for path in Path('/proc/self/fd').iterdir():
        fd = int(path.name)
        if fd not in keep:
            try:
                os.close(fd)
            except OSError as error:
                if error.errno != errno.EBADF:
                    raise


def unmount_when_idle(linux, target, deadline):
    # A namespace guardian can briefly retain an inherited directory FD after
    # the last charged process exits. Use normal unmount, never detach mounts.
    while True:
        try:
            linux.unmount(target)
            return
        except OSError as error:
            if error.errno != errno.EBUSY or time.monotonic() >= deadline:
                raise
            time.sleep(0.02)


def watch(reader, channel, output_fd, ipc, token, limit):
    result = {'schema': 1, 'watcher_pid': os.getpid(), 'limit_bytes': limit, 'token': token, 'released': False, 'error': None,
              'group_removed': False, 'controller_unmounted': False, 'ipc_unmounted': False}
    linux, directory, leaf = Linux(), None, None
    ipc_mounted = controller_mounted = False
    ready = False
    try:
        os.setsid()
        for signum in [signal.SIGTERM, signal.SIGINT, signal.SIGHUP]:
            signal.signal(signum, signal.SIG_DFL)
        if int(Path('/proc/sys/vm/panic_on_oom').read_text()) == 2:
            raise RuntimeError('Refusing memory containment when panic_on_oom=2')
        result['original_membership'] = membership(Path('/proc/self/cgroup').read_text())
        linux.checked(linux.libc.unshare(NEWNS), 'unshare memory lease mounts')
        linux.mount(None, '/', flags=PRIVATE | REC)
        linux.mount('tmpfs', ipc, 'tmpfs', NOSUID | NODEV | NOEXEC, 'size=64k,mode=0700')
        ipc_mounted = True
        mount = ipc / 'controller'
        mount.mkdir(mode=0o700)
        linux.mount('none', mount, 'cgroup', NOSUID | NODEV | NOEXEC, 'memory')
        controller_mounted = True
        parent_path = membership(Path('/proc/self/cgroup').read_text())
        if parent_path is None:
            raise RuntimeError('Private mount did not expose the current v1 memory controller')
        parent = mount / parent_path.lstrip('/')
        candidate = parent / token
        candidate.mkdir(mode=0o700, exist_ok=False)
        leaf = candidate  # Only a successfully created group is ours to remove.
        parent_fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW)
        try:
            parent_controls = controls(parent_fd)
        finally:
            os.close(parent_fd)
        directory = os.open(leaf, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW)
        directory_identity = descriptor_identity(directory)
        if read_control(directory, 'cgroup.procs'):
            raise RuntimeError('New owned memory group is already occupied')
        for name, value in [('limit_in_bytes', limit), ('memsw.limit_in_bytes', limit), ('swappiness', 0)]:
            write_control(directory, 'memory.' + name, value)
        values = controls(directory)
        check_controls(values, limit)
        group_path = str(PurePosixPath(parent_path) / token)
        payload = {'schema': 1, 'watcher_pid': os.getpid(), 'parent_path': parent_path,
                   'group_path': group_path, 'directory_identity': directory_identity,
                   'limit_bytes': limit, 'controls': values, 'parent_controls_before': parent_controls}
        result.update(payload)
        channel.sendmsg([json.dumps(payload).encode()], [(socket.SOL_SOCKET, socket.SCM_RIGHTS, array.array('i', [directory]))])
        ready = True
        channel.close()
        while os.read(reader, 1):
            pass
        deadline = time.monotonic() + 20
        while read_control(directory, 'cgroup.procs'):
            if time.monotonic() >= deadline:
                raise RuntimeError('Owned memory group still contains processes after controller exit')
            time.sleep(0.02)
        result['final'] = snapshot(directory)
        os.close(directory)
        directory = None
        leaf.rmdir()
        result['group_removed'] = True
        leaf = None
        parent_fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC | os.O_NOFOLLOW)
        try:
            result['parent_controls_after'] = controls(parent_fd)
        finally:
            os.close(parent_fd)
        if result['parent_controls_after'] != parent_controls:
            raise RuntimeError('Parent memory controls changed during the owned lease')
        unmount_when_idle(linux, mount, deadline)
        controller_mounted = False
        result['controller_unmounted'] = True
        unmount_when_idle(linux, ipc, deadline)
        ipc_mounted = False
        result['ipc_unmounted'] = True
        result['released'] = True
    except BaseException as error:
        result['error'] = type(error).__name__ + ': ' + str(error)
        if not ready:
            try:
                channel.send(json.dumps({'error': result['error']}).encode())
            except OSError:
                pass
    finally:
        if directory is not None:
            os.close(directory)
        # Never remove a pre-existing/occupied group or signal listed PIDs.
        if leaf is not None:
            try:
                leaf.rmdir()
                result['group_removed'] = True
            except OSError:
                pass
        if controller_mounted:
            try:
                linux.unmount(ipc / 'controller')
                result['controller_unmounted'] = True
            except OSError:
                pass
        if ipc_mounted:
            try:
                linux.unmount(ipc)
                result['ipc_unmounted'] = True
            except OSError:
                pass
        channel.close()
        os.close(reader)
        os.write(output_fd, (json.dumps(result) + '\n').encode())
        os.close(output_fd)
    os._exit(0 if result['released'] else 1)


class MemoryLease:
    def __init__(self, output, limit_bytes):
        self.output, self.limit = Path(output), limit_bytes
        self.writer = self.watcher = self.directory = None
        self.receipt = None

    def __enter__(self):
        if os.getpid() == 1 or len(list(Path('/proc/self/task').iterdir())) != 1:
            raise RuntimeError('Memory lease requires an outer single-threaded controller')
        if not valid_limit(self.limit):
            raise ValueError('Memory limit must be page aligned and between 16 and 650 MiB')
        if not self.output.is_absolute() or not self.output.is_dir() or any(path.is_symlink() for path in [self.output, *self.output.parents]):
            raise ValueError('Memory output must be an existing owned absolute directory')
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.+-]{0,127}', self.output.name):
            raise ValueError('Unsafe owned memory group name')
        ipc = self.output / 'memory-ipc'
        ipc.mkdir(mode=0o700, exist_ok=False)
        held, parent, child = set(), None, None
        try:
            reader, self.writer = os.pipe2(os.O_CLOEXEC)
            held.add(reader)
            parent, child = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
            output_fd = os.open(self.output / 'memory-cleanup.json', os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
            held.add(output_fd)
            self.watcher = os.fork()
            if self.watcher == 0:
                try:
                    close_other_descriptors({0, 1, 2, reader, child.fileno(), output_fd})
                    watch(reader, child, output_fd, ipc, 'rerac-' + self.output.name, self.limit)
                finally:
                    os._exit(1)
            for fd in held:
                os.close(fd)
            held.clear()
            child.close()
            child = None
            parent.settimeout(8)
            data, ancillary, flags, _ = parent.recvmsg(4096, socket.CMSG_SPACE(array.array('i').itemsize), socket.MSG_CMSG_CLOEXEC)
            descriptors = []
            for level, kind, content in ancillary:
                if level == socket.SOL_SOCKET and kind == socket.SCM_RIGHTS:
                    numbers = array.array('i')
                    numbers.frombytes(content[:len(content) - len(content) % numbers.itemsize])
                    descriptors.extend(numbers)
            if descriptors:
                self.directory = descriptors[0]
            for fd in descriptors[1:]:
                os.close(fd)
            if flags & (socket.MSG_CTRUNC | socket.MSG_TRUNC) or len(descriptors) != 1:
                raise RuntimeError('Memory watcher did not return exactly one verified directory descriptor: ' + data.decode(errors='replace'))
            self.receipt = json.loads(data)
            if self.receipt.get('limit_bytes') != self.limit or self.receipt.get('watcher_pid') != self.watcher or descriptor_identity(self.directory) != self.receipt.get('directory_identity'):
                raise RuntimeError('Memory watcher readiness identity differs')
            check_controls(controls(self.directory), self.limit)
            with (self.output / 'memory-lease.json').open('x') as output:
                json.dump(self.receipt, output)
            return self
        except BaseException:
            self.close()
            raise
        finally:
            if parent is not None:
                parent.close()
            if child is not None:
                child.close()
            for fd in held:
                os.close(fd)

    def close(self):
        if self.directory is not None:
            os.close(self.directory)
            self.directory = None
        if self.writer is not None:
            os.close(self.writer)
            self.writer = None
        if self.watcher is not None:
            deadline = time.monotonic() + 22
            while time.monotonic() < deadline:
                pid, status = os.waitpid(self.watcher, os.WNOHANG)
                if pid:
                    self.watcher = None
                    if os.waitstatus_to_exitcode(status) != 0:
                        raise RuntimeError('Memory lease cleanup failed; inspect its owned receipt')
                    return
                time.sleep(0.02)
            raise RuntimeError('Memory lease watcher deadline exceeded')

    def __exit__(self, *_):
        self.close()
