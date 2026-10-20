"""Derive a device-matching runtime while preserving the original image tree."""

import hashlib
from pathlib import Path

from common import run_logged, sha256, write_json
from tree import check_runtime_match, index_tree, verify_tree


def assemble_runtime(base, device, run):
    errors = verify_tree(base)
    mismatches = check_runtime_match(base, device)
    # muOS generates this identity file on boot. Never silently repair a binary,
    # driver or other runtime mismatch using the metadata adaptation below.
    permitted = "Runtime rootfs differs from device: /etc/os-release"
    errors.extend(error for error in mismatches if error != permitted)
    if errors:
        raise ValueError("; ".join(errors))
    observed = next(record for record in device["files"] if record["path"] == "/etc/os-release")
    text = device["system"]["/etc/os-release"]
    candidates = [text.encode(), (text + "\n").encode()]
    content = next((value for value in candidates if hashlib.sha256(value).hexdigest() == observed["sha256"]), None)
    if content is None:
        raise ValueError("Cannot reconstruct the exact observed os-release bytes; fetch the original")
    root = Path(run) / "runtime-rootfs"
    status = run_logged(["cp", "-a", "--reflink=auto", "--no-preserve=ownership", "--", base["root"], str(root)], Path(run) / "copy.log", timeout=300)
    if status:
        raise ValueError("Runtime copy failed; inspect copy.log")
    if (root / "etc").is_symlink():
        raise ValueError("Unsupported symlink at the runtime metadata parent")
    target = root / "etc/os-release"
    target.unlink(missing_ok=True)
    with target.open("xb") as stream:
        stream.write(content)
    target.chmod(0o644)
    if sha256(target) != observed["sha256"]:
        raise ValueError("Runtime metadata hash mismatch")
    derived = index_tree(root, "runtime-rootfs", base["origin"] + "; observed device os-release", base["version"])
    errors = check_runtime_match(derived, device)
    if errors:
        raise ValueError("; ".join(errors))
    write_json(Path(run) / "runtime-index.json", derived)
    write_json(Path(run) / "runtime-assembly.json", {
        "schema": 1,
        "kind": "device-runtime-assembly",
        "base_root": base["root"],
        "runtime_root": str(root),
        "adaptations": [{"path": "/etc/os-release", "sha256": observed["sha256"], "origin": "exact bytes reconstructed from hash-verified SSH inventory"}],
        "scope": "Collected runtime inputs match; original image tree preserved; no device changes",
    })
