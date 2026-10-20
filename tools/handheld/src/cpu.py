"""CPU/ABI bring-up probes. Portable-crate execution is a separate later gate."""

import json

from common import REPO, run_logged, sha256, write_json
from runner import a53_command, target_environment
from tree import index_tree
from elf import audit


def validate_lab(profile):
    for name, root, kind in [("runtime_rootfs", "/runtime", "runtime-rootfs"), ("development_sysroot", "/opt/handheld/sysroot", "development-sysroot")]:
        pin = profile["pins"].get(name)
        if not pin or sha256(REPO / pin["path"]) != pin["sha256"]:
            raise ValueError(f"Missing/changed lab pin: {name}")
        index = json.loads((REPO / pin["path"]).read_text())
        current = index_tree(root, kind, index["origin"], index["version"])
        if current["entries"] != index["entries"]:
            raise ValueError(f"Mounted lab input differs from pin: {name}")


def expected_sigill(status, text):
    # PRoot 5.1 returns 255 for a signalled tracee; retain its signal report as
    # evidence rather than treating every nonzero status as an instruction trap.
    signal = (status == 132 and "lse-sigill\n" in text) or status == -4 or status == 255 and "terminated with signal 4" in text
    return signal and "lse-probe-start" in text and "lse-wrongly-executed" not in text


def probe(run, profile):
    validate_lab(profile)
    binary = run / "abi-probe.aarch64"
    argv = ["/usr/local/bin/handheld-linker", "-O2", "-pthread", str(REPO / "tools/handheld/probes/cpu.c"), "-o", str(binary)]
    if run_logged(argv, run / "compile.log", timeout=60):
        return ["CPU probe cross-compilation failed"]
    if run_logged(["aarch64-linux-gnu-readelf", "-h", "-l", "-d", "--version-info", "--wide", str(binary)], run / "elf.log", timeout=15):
        return ["CPU probe ELF inspection failed"]
    elf = (run / "elf.log").read_text()
    if "AArch64" not in elf or "little endian" not in elf or "/lib/ld-linux-aarch64.so.1" not in elf:
        return ["CPU probe has an unexpected ELF architecture/interpreter"]
    runtime = json.loads((REPO / profile["pins"]["runtime_rootfs"]["path"]).read_text())
    errors = audit(binary, runtime, run / "abi-closure")
    if errors:
        return errors
    command = a53_command(binary, run / "scratch")
    write_json(run / "runner.json", {"argv": command, "binary_sha256": sha256(binary), "scope": "A53 user-mode/target userspace; not target kernel, GPU or performance"})
    status = run_logged(command, run / "probe.log", timeout=30, env=target_environment())
    output = (run / "probe.log").read_text(errors="replace")
    expected_libc = profile["identity"]["libc"].split()[-1]
    if status or f"abi-probe-pass machine=aarch64 libc={expected_libc}" not in output or "arm-child-exec-ok" not in output:
        return [f"A53/target-libc probe failed ({status}); inspect probe.log"]
    lse = run / "lse-probe.aarch64"
    argv = ["/usr/local/bin/handheld-linker", "-O2", "-march=armv8.1-a+lse", str(REPO / "tools/handheld/probes/lse.c"), "-o", str(lse)]
    if run_logged(argv, run / "lse-compile.log", timeout=60):
        return ["Deliberate LSE fault probe compilation failed"]
    status = run_logged(a53_command(lse, run / "scratch-lse"), run / "lse.log", timeout=15, env=target_environment())
    text = (run / "lse.log").read_text(errors="replace")
    if not expected_sigill(status, text):
        return [f"A53 runner did not reject LSE as expected ({status})"]
    return []
