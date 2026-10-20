"""Explicit A53 user-mode execution in a read-only target runtime."""

import os
from pathlib import Path

from common import REPO


def readonly_mount(path):
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        fields = line.split()
        if fields[4] == str(path) and "ro" in fields[5].split(","):
            return True
    return False


def a53_command(binary, scratch, arguments=(), cwd="/tmp"):
    if not readonly_mount("/runtime") or not readonly_mount("/game-data"):
        raise ValueError("CPU lane requires read-only /runtime and /game-data mounts")
    if not readonly_mount(str(REPO)):
        raise ValueError("CPU lane requires a read-only checkout, with a separate writable evidence mount")
    scratch = Path(scratch)
    scratch.mkdir(exist_ok=True)
    # Bind only product sources (fixture test working directories), not the lab's
    # evidence tree or its writable aliases of the runtime. Native orchestration
    # stays outside PRoot; ARM child processes are translated by -q as well.
    return [
        "proot", "-r", "/runtime", "-q", "/usr/bin/qemu-aarch64 -cpu cortex-a53",
        "-b", "/proc", "-b", "/dev/null", "-b", "/dev/zero", "-b", "/dev/urandom",
        "-b", f"{REPO / 'crates'}:{REPO / 'crates'}", "-b", "/game-data",
        "-b", f"{scratch}:/tmp", "-b", f"{Path(binary).resolve()}:/probe",
        "-w", str(cwd), "/probe", *arguments,
    ]


def target_environment():
    env = dict(os.environ)
    env.update(RC_EXTRACTED="/game-data", RC_DATA_DIR="/game-data", RC_SETTINGS_FILE="0", RC_SAVE_DIR="0", RC_CACHE="0", RC_AUDIO="0", TMPDIR="/tmp")
    env.pop("LD_LIBRARY_PATH", None)
    env.pop("LD_PRELOAD", None)
    env["PROOT_NO_SECCOMP"] = "1"
    return env
