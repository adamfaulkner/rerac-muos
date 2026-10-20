"""Audit actual AArch64 dynamic dependencies and per-provider symbol versions."""

import os
from pathlib import Path
import re
import subprocess

from common import sha256, write_json
from tree import guest_path


def parse(text):
    machine = re.search(r"Machine:\s+([^\n]+)", text)
    interpreter = re.search(r"Requesting program interpreter:\s*([^\]]+)", text)
    result = {
        "machine": machine[1].strip() if machine else None,
        "little_endian": "little endian" in text,
        "interpreter": interpreter[1] if interpreter else None,
        "needed": re.findall(r"Shared library: \[([^\]]+)\]", text),
        "search_paths": re.findall(r"Library (?:rpath|runpath): \[([^\]]*)\]", text),
        "required": {}, "provided": [],
    }
    section, provider = None, None
    for line in text.splitlines():
        if line.startswith("Version definition section"):
            section = "provided"
        elif line.startswith("Version needs section"):
            section = "required"
        elif line.startswith("Version symbols section"):
            section = None
        match = re.search(r"\bFile:\s+(\S+)", line)
        if match and section == "required":
            provider = match[1]
            result["required"].setdefault(provider, [])
        match = re.search(r"\bName:\s+(\S+)", line)
        if match and section == "provided":
            result["provided"].append(match[1])
        elif match and section == "required" and provider:
            result["required"][provider].append(match[1])
    return result


def missing_versions(consumer, providers):
    errors = []
    for name, required in consumer["required"].items():
        provided = set(providers.get(name, {}).get("provided", []))
        for version in required:
            if version not in provided:
                errors.append(f"{name} does not provide required {version}")
    return errors


def find_library(index, name, root):
    if "/" in name or name in ("", ".", ".."):
        raise ValueError(f"Unsupported library name: {name!r}")
    for directory in ["lib", "usr/lib", "lib/aarch64-linux-gnu", "usr/lib/aarch64-linux-gnu"]:
        relative = guest_path(index["entries"], f"/{directory}/{name}")
        if index["entries"].get(relative, {}).get("kind") == "file":
            return Path(root) / relative
    raise ValueError(f"Missing target library: {name}")


def search_paths_allowed(paths, binary, owned_library_dir=None):
    """Default: no embedded paths. Lab exception: only this owned directory."""
    if not paths:
        return True
    if owned_library_dir is None or Path(binary).parent != Path(owned_library_dir):
        return False
    for group in paths:
        for value in group.split(':'):
            if value not in ('$ORIGIN', '$ORIGIN/', '$ORIGIN/../lib'):
                return False
            expanded = os.path.normpath(str(Path(binary).parent) + value.removeprefix('$ORIGIN'))
            if expanded != str(owned_library_dir):
                return False
    return True


def audit(binary, index, run, root="/runtime", *, overrides=None, dynamic=(), owned_library_dir=None):
    folder = Path(run)
    folder.mkdir(exist_ok=False)
    dynamic = tuple(dynamic)
    inspected = {}

    def inspect(path):
        path = Path(path)
        if str(path) in inspected:
            return inspected[str(path)]
        argv = ["aarch64-linux-gnu-readelf", "-h", "-l", "-d", "--version-info", "--wide", str(path)]
        child = subprocess.run(argv, capture_output=True, text=True, check=True, timeout=15, env={**os.environ, "LC_ALL": "C"})
        with (folder / f"{len(inspected):02}-readelf.log").open("x") as stream:
            stream.write(child.stdout + child.stderr)
        record = parse(child.stdout)
        record.update(path=str(path), sha256=sha256(path), argv=argv)
        if record["machine"] != "AArch64" or not record["little_endian"]:
            raise ValueError(f"Non-AArch64/little-endian ELF: {path}")
        if not search_paths_allowed(record['search_paths'], path, owned_library_dir):
            raise ValueError(f"Unexpected embedded runtime search paths in {path}: {record['search_paths']}")
        inspected[str(path)] = record
        return record

    first = inspect(binary)
    if first["interpreter"] != "/lib/ld-linux-aarch64.so.1":
        raise ValueError("Unexpected AArch64 GNU program interpreter")
    loader = guest_path(index["entries"], first["interpreter"])
    if index["entries"].get(loader, {}).get("kind") != "file":
        raise ValueError("Target rootfs has no requested dynamic loader")
    overrides = overrides or {}
    queue = [first, inspect(Path(root) / loader), *(inspect(path) for path in dynamic)]
    errors, visited = [], set()
    while queue:
        consumer = queue.pop()
        if consumer["path"] in visited:
            continue
        visited.add(consumer["path"])
        providers = {}
        for name in set(consumer["needed"]) | set(consumer["required"]):
            if "/" in name or name in ("", ".", ".."):
                raise ValueError(f"Unsupported library name: {name!r}")
            path = overrides[name] if name in overrides else find_library(index, name, root)
            provider = inspect(path)
            providers[name] = provider
            queue.append(provider)
        errors.extend(f"{consumer['path']}: {error}" for error in missing_versions(consumer, providers))
    write_json(folder / "closure.json", {"schema": 1, "binary": str(binary), "files": list(inspected.values()), "errors": errors, "overrides": {name: str(path) for name, path in overrides.items()}, "dynamic_roots": [str(path) for path in dynamic], "scope": "DT_NEEDED and symbol-version closure including explicitly supplied dynamic roots; actual dlopen/product execution requires separate probes"})
    return errors
