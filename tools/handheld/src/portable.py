"""Build portable Rust tests natively, then execute their ARM ELFs through A53."""

import json
import os
from pathlib import Path
import re
import shutil

from common import REPO, run_logged, sha256, write_json
from cpu import probe
from runner import a53_command, target_environment
from elf import audit


TARGET = "aarch64-unknown-linux-gnu"
PACKAGES = ("rc-formats", "rc-game", "rc-data", "rc-video")
INTEGRATION = ("formats", "data", "movies", "ui", "world", "hero")


def compile_tests(run, only_bin=None):
    argv = [os.environ.get("CARGO", "cargo"), "test", "--locked", "--target", TARGET, "--no-run", "--message-format=json", "--lib"]
    for package in PACKAGES:
        argv.extend(["-p", package])
    for name in INTEGRATION:
        argv.extend(["--test", name])
    write_json(run / "compile-command.json", {"argv": argv, "cpu": "cortex-a53", "features": "portable package defaults; no rc-engine/dev"})
    if run_logged(argv, run / "rust-compile.log", timeout=1800):
        raise ValueError("Portable ARM test cross-compilation failed; inspect rust-compile.log")
    artifacts = {}
    (run / "binaries").mkdir()
    for line in (run / "rust-compile.log").read_text(errors="replace").splitlines():
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if record.get("reason") == "compiler-artifact" and record.get("profile", {}).get("test") and record.get("executable"):
            if only_bin and record["target"]["name"] != only_bin:
                continue
            source = Path(record["executable"])
            binary = run / "binaries" / source.name
            if str(binary) not in artifacts:
                shutil.copy2(source, binary)
            debug = []
            for filename in record["filenames"]:
                symbol = Path(filename)
                if symbol != source and symbol.is_file():
                    staged = run / "binaries" / symbol.name
                    if not staged.exists():
                        shutil.copy2(symbol, staged)
                    debug.append({"path": str(staged), "sha256": sha256(staged)})
            artifacts[str(binary)] = {"binary": str(binary), "source_binary": str(source), "sha256": sha256(binary), "debug": debug, "target": record["target"], "manifest_path": record["manifest_path"]}
    expected = 1 if only_bin else len(PACKAGES) + len(INTEGRATION)
    if len(artifacts) != expected:
        raise ValueError(f"Expected {expected} portable test executables, found {len(artifacts)}")
    write_json(run / "test-artifacts.json", list(artifacts.values()))
    return sorted(artifacts.values(), key=lambda item: item["target"]["name"])


def run_tests(run, profile, only_bin=None):
    errors = probe(run, profile)
    if errors:
        return errors
    artifacts = compile_tests(run, only_bin)
    runtime = json.loads((REPO / profile["pins"]["runtime_rootfs"]["path"]).read_text())
    results = []
    for number, artifact in enumerate(artifacts):
        binary = Path(artifact["binary"])
        name = artifact["target"]["name"]
        elf_log = run / f"{number:02}-{name}-elf.log"
        if run_logged(["aarch64-linux-gnu-readelf", "-h", "-l", "-d", "--version-info", "--wide", str(binary)], elf_log, timeout=15):
            errors.append(f"Cannot inspect ARM test ELF: {name}")
            continue
        header = elf_log.read_text()
        if "AArch64" not in header or "little endian" not in header or "/lib/ld-linux-aarch64.so.1" not in header:
            errors.append(f"Unexpected test ELF: {name}")
            continue
        closure_errors = audit(binary, runtime, run / f"{number:02}-{name}-closure")
        if closure_errors:
            errors.extend(closure_errors)
            continue
        arguments = ["--test-threads=2", "--nocapture"]
        scratch = run / f"scratch-{number:02}-{name}"
        env = target_environment()
        env["RC_SMOKE_TICKS"] = "600"
        if name == "hero":
            # A fresh output, never the user's existing digest reference.
            arguments += ["--exact", "hero_novalis::novalis_hero_digest"]
            env.update(RC_HERO_DIGEST="/tmp/hero-digest.txt", RC_HERO_DIGEST_NO_IDLE="1")
        command = a53_command(binary, scratch, arguments, cwd=Path(artifact["manifest_path"]).parent)
        log = run / f"{number:02}-{name}.log"
        status = run_logged(command, log, timeout=1800, env=env)
        text = log.read_text(errors="replace")
        counts = re.search(r"test result: ok\. (\d+) passed; (\d+) failed; (\d+) ignored", text)
        passed = int(counts[1]) if counts else 0
        if status or passed == 0 or "skipped: no extracted" in text:
            errors.append(f"ARM test {name} failed or skipped fixtures ({status}); inspect {log.name}")
        if name == "hero" and not (scratch / "hero-digest.txt").is_file():
            errors.append("ARM hero digest was not produced")
        results.append({"name": name, "argv": command, "exit_code": status, "passed": passed, "ignored": int(counts[3]) if counts else None, "log_sha256": sha256(log), "binary_sha256": artifact["sha256"]})
        # Record partial results after each executable without overwriting earlier evidence.
        write_json(run / f"{number:02}-{name}-result.json", results[-1])
    write_json(run / "portable-results.json", {"target": TARGET, "only_bin": only_bin, "results": results, "errors": errors, "scope": "Selected portable tests; full gate requires all four libraries and six fixture targets"})
    return errors
