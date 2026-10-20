"""Index an extracted runtime/SDK without following absolute guest symlinks."""

import os
from pathlib import Path, PurePosixPath
import posixpath
import stat

from common import sha256


def walk_error(error):
    raise error


def index_tree(root, kind, origin, version):
    root = Path(root).resolve(strict=True)
    if not root.is_dir() or not origin or not version:
        raise ValueError("A root directory, provenance URL and exact version are required")
    entries = {}
    for directory, dirs, files in os.walk(root, followlinks=False, onerror=walk_error):
        for name in sorted(dirs + files):
            path = Path(directory) / name
            relative = path.relative_to(root).as_posix()
            status = path.lstat()
            record = {"mode": stat.S_IMODE(status.st_mode)}
            if stat.S_ISLNK(status.st_mode):
                record.update(kind="symlink", target=os.readlink(path))
            elif stat.S_ISREG(status.st_mode):
                record.update(kind="file", bytes=status.st_size, sha256=sha256(path))
            elif stat.S_ISDIR(status.st_mode):
                record.update(kind="directory")
            else:
                # Device nodes are metadata. Never open them while indexing.
                record.update(kind="special", type=stat.S_IFMT(status.st_mode), device=status.st_rdev)
            entries[relative] = record
    if not entries:
        raise ValueError("Refusing an empty runtime/SDK index")
    return {"schema": 1, "kind": kind, "origin": origin, "version": version, "root": str(root), "entries": entries}


def guest_path(entries, path):
    """Resolve guest links inside the index, never against the host filesystem."""
    pending = posixpath.normpath("/" + path.lstrip("/"))
    for _ in range(40):
        parts = PurePosixPath(pending).parts[1:]
        for offset in range(len(parts)):
            prefix = "/".join(parts[:offset + 1])
            entry = entries.get(prefix, {})
            if entry.get("kind") == "symlink":
                target = posixpath.join("/" + "/".join(parts[:offset]), entry["target"])
                pending = posixpath.normpath(posixpath.join(target, *parts[offset + 1:]))
                break
        else:
            return "/".join(parts)
    raise ValueError(f"Guest symlink loop: {path}")


def lookup_guest(entries, path):
    return entries.get(guest_path(entries, path))


def verify_tree(index):
    if index.get("schema") != 1 or index.get("kind") not in ("runtime-rootfs", "development-sysroot"):
        return ["Not a supported rootfs/sysroot index"]
    current = index_tree(index["root"], index["kind"], index["origin"], index["version"])
    return [] if current["entries"] == index.get("entries") else ["Indexed runtime/sysroot contents changed"]


def check_runtime_match(index, inventory):
    errors, checked = [], 0
    for record in inventory["files"]:
        path = record["path"]
        if not path.startswith(("/lib/", "/usr/lib/", "/opt/muos/device/config/board/", "/opt/muos/config/system/")) and path != "/etc/os-release":
            continue
        checked += 1
        entry = lookup_guest(index["entries"], path)
        if not entry or entry.get("kind") != "file" or entry.get("sha256") != record.get("sha256"):
            errors.append(f"Runtime rootfs differs from device: {path}")
    if checked == 0:
        errors.append("Inventory has no rootfs inputs to compare")
    return errors
