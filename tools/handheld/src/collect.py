"""Read-only device collector. Stream this file to `timeout 90 python3 -` over SSH.

Do not import sibling modules: the collector also runs without a checkout.
No settings, saves, mounts, input events or graphics state are modified.
"""

import datetime
import glob
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess


def read(path):
    try:
        return Path(path).read_text(errors="replace").strip()
    except OSError as error:
        return {"error": str(error)}


def command(argv):
    try:
        result = subprocess.run(argv, capture_output=True, timeout=8, env={**os.environ, "LC_ALL": "C"})
        return {
            "argv": argv, "exit_code": result.returncode,
            "stdout": result.stdout.decode(errors="replace"),
            "stderr": result.stderr.decode(errors="replace"),
        }
    except (OSError, subprocess.TimeoutExpired) as error:
        return {"argv": argv, "error": str(error)}


def file_record(path):
    path = Path(path)
    record = {"path": str(path)}
    try:
        record["symlink"] = os.readlink(path) if path.is_symlink() else None
        record["resolved"] = str(path.resolve(strict=True))
        record["size"] = path.stat().st_size
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        record["sha256"] = digest.hexdigest()
    except OSError as error:
        record["error"] = str(error)
    return record


def collect_identity():
    pm = "/mnt/mmc/MUOS/PortMaster"
    return {
        "board": read("/opt/muos/device/config/board/name"),
        "firmware": read("/opt/muos/config/system/version"),
        "build": read("/opt/muos/config/system/build"),
        "machine": platform.machine(),
        "kernel": platform.release(),
        "libc": command(["getconf", "GNU_LIBC_VERSION"]).get("stdout", "").strip(),
        "portmaster": read(pm + "/version"),
    }


def collect():
    pm = "/mnt/mmc/MUOS/PortMaster"
    identity = collect_identity()
    patterns = [
        "/etc/os-release", "/opt/muos/device/config/board/name",
        "/opt/muos/config/system/version", "/opt/muos/config/system/build",
        "/lib/ld-linux-aarch64.so.1", "/lib/*/ld-linux-aarch64.so.1",
        "/proc/config.gz", "/boot/config-*",
        pm + "/version", pm + "/control.txt", pm + "/mod_muOS.txt", pm + "/libgl_muOS.txt",
        pm + "/libs/weston*.squashfs",
    ]
    for directory in ["/lib", "/usr/lib", "/lib/aarch64-linux-gnu", "/usr/lib/aarch64-linux-gnu"]:
        for name in ["libc.so*", "libstdc++.so*", "libgcc_s.so*", "libEGL.so*", "libGLESv2.so*",
                     "libMali.so*", "libudev.so*", "libasound.so*", "libSDL2*.so*", "libX11.so*",
                     "libwayland*.so*", "libxkbcommon*.so*"]:
            patterns.append(directory + "/" + name)
    paths = sorted({path for pattern in patterns for path in glob.glob(pattern) if Path(path).is_file()})
    files = [file_record(path) for path in paths]
    # Inspect each underlying ELF only once; symlink aliases are recorded above.
    elfs = {}
    for record in files:
        path = record.get("resolved")
        if not path or path in elfs:
            continue
        try:
            with open(path, "rb") as stream:
                if stream.read(4) != b"\x7fELF":
                    continue
        except OSError:
            continue
        elfs[path] = command(["readelf", "-h", "-l", "-d", "--version-info", "--wide", path])
    info = {}
    for path in ["/etc/os-release", "/proc/meminfo", "/proc/mounts", "/proc/bus/input/devices",
                 "/proc/asound/cards", "/proc/asound/pcm"]:
        info[path] = read(path)
    for path in glob.glob("/sys/class/graphics/fb0/*"):
        if Path(path).name in ["virtual_size", "bits_per_pixel", "stride", "name"]:
            info[path] = read(path)
    cpu = read("/proc/cpuinfo")
    info["cpu"] = [line for line in cpu.splitlines() if line.startswith(("Features", "CPU part", "CPU architecture"))] if isinstance(cpu, str) else cpu
    return {
        "schema": 1,
        "kind": "device-inventory",
        "collected_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "identity": identity,
        "files": files,
        "elfs": elfs,
        "system": info,
        "commands": [command(argv) for argv in [["fbset", "-i"], ["df", "-Pk", "/mnt/mmc", "/mnt/sdcard"], ["ps", "-eo", "pid,comm"]]],
        "nodes": {path: Path(path).exists() for path in ["/dev/fb0", "/dev/disp", "/dev/mali0", "/dev/dri", "/dev/uinput"]},
        "unverified": ["GLES capabilities/presentation", "game controls", "audio output", "memory budget", "sustained performance"],
    }


if __name__ == "__main__":
    print(json.dumps(collect(), indent=2, sort_keys=True))
