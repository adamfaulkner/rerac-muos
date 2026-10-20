"""Standalone device executor for one exact frozen wgpu test; no presentation."""

import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import subprocess


TEST = "vertex_data::gpu_tests::integer_vertex_words_and_dynamic_updates_are_exact"
ARGUMENTS = ["--ignored", "--exact", TEST, "--nocapture", "--test-threads=1"]
MARKER = "integer vertex readback: 8192 exact words across rows, float/matrix decoding, length/bounds and same-allocation update passed twice; requested storage limit 0"


def complete_output(text, status):
    return status == 0 and MARKER in text and "OpenGL ES 3.2" in text and "Mali-G31" in text and re.search(r"test result: ok\. 1 passed; 0 failed; 0 ignored", text) is not None


def execute(request, collect, helpers, releases):
    def interrupted(_signum, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, interrupted)
    mount, fresh = helpers["verify_device"](request, collect)
    files = request["files"]
    release_id = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if release_id != request["release_id"]:
        raise ValueError("GPU probe release digest changed")
    release = helpers["SD2"] / "rerac/lab/releases" / ("sha256-" + release_id)
    helpers["directories"](release.parent, create=False)
    releases["verify_release"](release, files, release_id, helpers["digest"])
    info = json.loads((release / "build-info.json").read_text())
    if info.get("kind") != "handheld-gpu-probe-candidate" or info.get("probe") != "vertex-data-words" or info.get("arguments") != ARGUMENTS or info.get("features") != ["rc-engine/vertex-data-textures"]:
        raise ValueError("Refusing to execute a different probe or a game candidate")
    binary = release / "vertex-data-probe.aarch64"
    if files.get(binary.name, {}).get("executable") is not True:
        raise ValueError("GPU probe is not the declared executable")
    available = os.statvfs(helpers["SD2"])
    if available.f_bavail * available.f_frsize < 64 * 1024 * 1024:
        raise ValueError("Insufficient SD2 space for probe evidence")
    output = helpers["run_path"](request["run_id"])
    helpers["directories"](output.parent)
    output.mkdir(exist_ok=False)
    helpers["json_file"](output / "manifest.json", {
        "schema": 1, "kind": "rerac-owned-device-run", "purpose": "Exact offscreen patched-wgpu/RenderAsset integer-word probe; no window, swaps, input or audio",
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "device_path": str(output), "host_evidence": request["host_evidence"],
        "mount": mount, "release": str(release), "release_id": release_id, "binary_sha256": files[binary.name]["sha256"], "arguments": ARGUMENTS,
        "owned_paths": ["manifest.json", "inventory.json", "probe.stdout", "probe.stderr", "result.json", "scratch/"],
        "cleanup": "After evidence retrieval, remove only this exact run. The immutable release may be shared and has a separate deployment receipt; preserve all game/user data.",
    })
    helpers["json_file"](output / "inventory.json", fresh)
    scratch = output / "scratch"
    scratch.mkdir()
    homes = {"HOME": scratch / "home", "XDG_CACHE_HOME": scratch / "cache", "XDG_CONFIG_HOME": scratch / "config", "XDG_DATA_HOME": scratch / "data"}
    for path in homes.values():
        path.mkdir()
    env = {key: value for key, value in os.environ.items() if not key.startswith(("RC_", "WGPU_", "MESA_")) and key not in ("LD_LIBRARY_PATH", "LD_PRELOAD", "DISPLAY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR", "EGL_PLATFORM")}
    env.update(RC_SETTINGS_FILE="0", RC_SAVE_DIR="0", RC_CACHE="0", RC_AUDIO="0", TMPDIR=str(scratch), WGPU_BACKEND="gl", **{key: str(value) for key, value in homes.items()})
    child, error, status = None, None, None
    try:
        with (output / "probe.stdout").open("xb") as stdout, (output / "probe.stderr").open("xb") as stderr:
            child = subprocess.Popen([str(binary), *ARGUMENTS], cwd=scratch, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, env=env, start_new_session=True)
            helpers["json_file"](scratch / "process.json", {"pid": child.pid, "pgid": child.pid, "argv": [str(binary), *ARGUMENTS], "scope": "Owned child session; deadline 120 seconds"})
            status = child.wait(timeout=120)
    except (OSError, subprocess.TimeoutExpired, KeyboardInterrupt) as failure:
        error = str(failure) or "Interrupted"
    finally:
        if child is not None:
            helpers["stop_group"](child)
            status = child.returncode
    logs = {}
    for name in ["probe.stdout", "probe.stderr"]:
        path = output / name
        if path.stat().st_size > 1024 * 1024:
            error = "Unexpectedly large probe log; retrieve from the exact device run"
            logs[name] = ""
        else:
            logs[name] = path.read_text(errors="replace")
    artifacts = {}
    for path in output.rglob("*"):
        if path.is_symlink():
            raise ValueError("Unexpected symlink in probe evidence")
        if path.is_file():
            artifacts[str(path.relative_to(output))] = {"size": path.stat().st_size, "sha256": helpers["digest"](path)}
    bad = re.search(r"\bERROR\b|panicked at|Validation Error|device lost", logs["probe.stdout"] + logs["probe.stderr"], re.I)
    result = {"schema": 1, "passed": error is None and bad is None and complete_output(logs["probe.stdout"], status), "device_path": str(output), "release": str(release), "exit_code": status, "error": error, "artifacts": artifacts, "inventory": fresh, **logs, "scope": "Offscreen exact GPU data probe only; no presentation or game acceptance"}
    helpers["json_file"](output / "result.json", result)
    return result
