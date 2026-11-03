"""Standalone SD2 probe executor, streamed over SSH; no product imports."""

import base64
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess


SD2 = Path("/mnt/sdcard")


def check_mount(text):
    for line in text.splitlines():
        fields = line.split()
        if len(fields) >= 4 and fields[1] == str(SD2):
            if fields[0] != "/dev/mmcblk1p1" or "rw" not in fields[3].split(",") or "noexec" in fields[3].split(","):
                raise ValueError("SD2 must be the writable, executable mmcblk1p1 mount")
            return {"source": fields[0], "mount": fields[1], "filesystem": fields[2], "options": fields[3]}
    raise ValueError("SD2 is not mounted; refusing fallback device writes")


def run_path(run_id):
    if not re.fullmatch(r"[0-9]{8}T[0-9]{6}Z-[a-z][a-z0-9-]*-[a-f0-9]{12}", run_id):
        raise ValueError("Unsafe device run ID")
    return SD2 / "rerac/lab/runs" / run_id


def directories(path, create=True):
    """Refuse existing links/non-directories at every path component."""
    path = Path(path)
    for item in [*reversed(path.parents), path]:
        if item.is_symlink():
            raise ValueError(f"Refusing symlink in device output path: {item}")
        if item.exists():
            if not item.is_dir():
                raise ValueError(f"Not a directory: {item}")
        elif create:
            item.mkdir()


def digest(path):
    value = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    return value.hexdigest()


def json_file(path, value):
    with path.open("x") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")


def stop_group(child):
    if child.poll() is not None:
        return
    try:
        os.killpg(child.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        child.wait(timeout=2)
    except subprocess.TimeoutExpired:
        os.killpg(child.pid, signal.SIGKILL)
        child.wait()


def verify_device(request, collect):
    mount = check_mount(Path("/proc/mounts").read_text())
    if request.get('reuse_recorded_inputs') is True:
        identity_fn = collect.__globals__.get('collect_identity')
        if identity_fn is None:
            raise ValueError('Recorded-input mode requires the live identity reader')
        identity = identity_fn()
        if identity != request['identity']:
            raise ValueError('Device identity changed; recorded inputs cannot be reused')
        return mount, {'identity': identity, 'files': [], 'input_policy': 'recorded-provenance',
                       'scope': 'Live SD2 mount and device identity; system files not rehashed'}
    fresh = collect()
    if fresh["identity"] != request["identity"]:
        raise ValueError("Device identity changed; re-inventory before deployment")
    observed = {record["path"]: record for record in fresh["files"]}
    for record in request["runtime_files"]:
        actual = observed.get(record["path"], {})
        if actual.get("sha256") != record["sha256"] or actual.get("symlink") != record.get("symlink"):
            raise ValueError(f"Device input changed: {record['path']}")
    return mount, fresh


def execute(request, collect):
    def interrupted(_signum, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupted)
    mount, fresh = verify_device(request, collect)
    payload = base64.b64decode(request["binary_base64"], validate=True)
    if len(payload) != request["binary_size"] or hashlib.sha256(payload).hexdigest() != request["binary_sha256"]:
        raise ValueError("Probe payload hash/size mismatch")
    if len(payload) > 4 * 1024 * 1024:
        raise ValueError("Unexpectedly large capability probe")
    available = os.statvfs(SD2)
    if available.f_bavail * available.f_frsize < 16 * 1024 * 1024 + 2 * len(payload):
        raise ValueError("Insufficient free space on SD2")
    output = run_path(request["run_id"])
    directories(output.parent)
    output.mkdir(exist_ok=False)
    scratch = output / "scratch"
    scratch.mkdir()
    binary = output / "gles-probe.aarch64"
    with binary.open("xb") as stream:
        stream.write(payload)
    binary.chmod(0o755)
    manifest = {
        "schema": 1, "kind": "rerac-owned-device-run", "purpose": "Offscreen GLES capability/readback probe; no presentation or input",
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source_revision": request["source_revision"], "host_evidence": request["host_evidence"],
        "device_path": str(output), "mount": mount, "binary_sha256": digest(binary),
        "diagnostic_readonly": request.get("diagnostic_readonly", False),
        "vertex_data_textures": request.get("vertex_data_textures", False),
        "owned_paths": ["manifest.json", "gles-probe.aarch64", "inventory.json", "probe.stdout", "probe.stderr", "result.json", "scratch/"],
        "cleanup": "After evidence retrieval, remove only this exact owned run directory; preserve all user data and other runs",
    }
    json_file(output / "manifest.json", manifest)
    json_file(output / "inventory.json", fresh)
    homes = {"HOME": scratch / "home", "XDG_CACHE_HOME": scratch / "cache", "XDG_CONFIG_HOME": scratch / "config", "XDG_DATA_HOME": scratch / "data"}
    for path in homes.values():
        path.mkdir()
    env = dict(os.environ, RC_SETTINGS_FILE="0", RC_SAVE_DIR="0", RC_CACHE="0", RC_AUDIO="0", TMPDIR=str(scratch), **{name: str(path) for name, path in homes.items()})
    env.pop("LD_PRELOAD", None)
    env.pop("LD_LIBRARY_PATH", None)
    env["RERAC_PROBE_READONLY_DIAGNOSTIC"] = "1" if request.get("diagnostic_readonly") else "0"
    env["RERAC_PROBE_VERTEX_TEXTURES"] = "1" if request.get("vertex_data_textures") else "0"
    child = None
    status, error = None, None
    try:
        with (output / "probe.stdout").open("xb") as stdout, (output / "probe.stderr").open("xb") as stderr:
            child = subprocess.Popen([str(binary)], cwd=scratch, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, env=env, start_new_session=True)
            status = child.wait(timeout=20)
    except (OSError, subprocess.TimeoutExpired, KeyboardInterrupt) as failure:
        error = str(failure) or "Interrupted"
    finally:
        if child is not None:
            stop_group(child)
            status = child.returncode
    artifacts = {}
    for path in sorted(output.rglob("*")):
        if path.is_symlink():
            raise ValueError("Unexpected symlink created by capability probe")
        if path.is_file():
            artifacts[str(path.relative_to(output))] = {"size": path.stat().st_size, "sha256": digest(path)}
    result = {"schema": 1, "device_path": str(output), "exit_code": status, "error": error, "artifacts": artifacts, "inventory": fresh}
    for name in ["probe.stdout", "probe.stderr"]:
        path = output / name
        if path.exists():
            if path.stat().st_size > 1024 * 1024:
                raise ValueError("Unexpectedly large probe log")
            result[name] = path.read_text(errors="replace")
    json_file(output / "result.json", result)
    return result
