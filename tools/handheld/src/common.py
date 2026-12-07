"""Shared, dependency-free handheld orchestration; no product imports."""

import datetime
import hashlib
import json
import os
from pathlib import Path
import signal
import shutil
import subprocess
import sys
import time
import uuid


REPO = Path(__file__).resolve().parents[3]
PROFILE = REPO / ".devcontainer/handheld/target.json"
ANDROMEDA_PORT_CAPABILITY = 'rg35xxh-andromeda-ports-v1'


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def write_json(path, value):
    # Evidence is append-only: never overwrite an earlier result.
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, sort_keys=True)
        stream.write("\n")


def new_run(lane):
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = REPO / "work/handheld" / f"{stamp}-{lane}-{uuid.uuid4().hex[:12]}"
    path.mkdir(parents=True, exist_ok=False)
    return path


def require_container():
    if not (Path("/run/.containerenv").is_file() or Path("/.dockerenv").is_file()):
        raise ValueError("Run this operation inside the dedicated development container (AGENTS.md).")


def run_logged(argv, output, *, timeout, env=None, stdin=None, cwd=REPO):
    """Bound a child process group, including descendants, and preserve full logs."""
    output = Path(output)
    with output.open("xb") as log:
        started = time.monotonic()
        started_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()
        child = subprocess.Popen(
            argv, cwd=cwd, env=env, stdin=stdin if stdin is not None else subprocess.DEVNULL,
            stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
        )
        try:
            return child.wait(timeout=timeout)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            os.killpg(child.pid, signal.SIGTERM)
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait()
            raise
        finally:
            write_json(output.with_name(output.name + '.timing.json'), {
                'schema': 1, 'started_utc': started_utc,
                'elapsed_seconds': time.monotonic() - started,
                'exit_code': child.returncode, 'log': str(output),
                'scope': 'Child process elapsed time, including any compilation; not CPU time',
            })


def source_state():
    def git(*args):
        result = subprocess.run(
            ["git", *args], cwd=REPO, capture_output=True, check=True, timeout=15,
        )
        return result.stdout

    # Hash current tracked/untracked source inputs, not just HEAD or a dirty bit.
    paths = git("ls-files", "--cached", "--others", "--exclude-standard", "-z").split(b"\0")
    sources = {}
    for item in paths:
        if item:
            path = Path(os.fsdecode(item))
            full = REPO / path
            if full.is_file() and not full.is_symlink():
                sources[path.as_posix()] = sha256(full)
    tools = {"python": sys.version}
    if Path("/run/.containerenv").is_file() or Path("/.dockerenv").is_file():
        for argv in [("rustc", "-vV"), ("cargo", "-V"), ("qemu-aarch64", "--version"), ("proot", "--version"), ("aarch64-linux-gnu-gcc", "--version")]:
            if shutil.which(argv[0]):
                result = subprocess.run(argv, capture_output=True, text=True, timeout=10)
                tools[argv[0]] = {"argv": argv, "exit_code": result.returncode, "stdout": result.stdout, "stderr": result.stderr}
    return {
        "revision": git("rev-parse", "HEAD").decode().strip(),
        "status": git("status", "--short").decode(),
        "source_sha256": sources,
        "tool_versions": tools,
        "cross_image_id": os.environ.get("RERAC_HANDHELD_IMAGE_ID"),
        "toolchain_files": {name: sha256(name) for name in [
            "/opt/handheld/build-packages.tsv", "/opt/handheld/sysroot-packages.sha256",
            "/opt/handheld/device-tool-packages.tsv", "/usr/local/bin/handheld-linker",
            "/usr/local/bin/handheld-cxx", "/usr/local/bin/handheld-pkg-config", "/usr/local/bin/proot",
        ] if Path(name).is_file()},
    }
