"""Fail-closed target and fixture validation; no external dependencies."""

import hashlib
import json
from pathlib import Path, PurePosixPath
import re

from common import sha256


SHA256 = re.compile(r"[0-9a-f]{64}")
M0_PINS = ("firmware_image", "runtime_rootfs", "development_sysroot", "device_inventory", "native_baseline")


def is_pal_copy(name):
    # Same archive contract as rc-extract/src/archive.rs::is_pal_copy.
    if name.startswith("levels/"):
        return name.endswith("/gameplay_pal.bin") or "/scene/" in name and name.endswith("_pal.bin")
    if name.startswith("global/credits_images_pal/") or name == "global/credits_images_pal.bin":
        return True
    match = re.fullmatch(r"global/mpegs/(\d+)\.bin", name)
    return bool(match and any(a <= int(match[1]) <= b for a, b in [(21, 39), (52, 62), (75, 79), (84, 87)]))


def load_profile(path):
    profile = json.loads(Path(path).read_text())
    if profile.get("schema") != 1:
        raise ValueError("Unsupported target profile schema")
    if profile.get("target") != "aarch64-unknown-linux-gnu" or profile.get("cpu") != "cortex-a53":
        raise ValueError("This lab implements only AArch64 GNU / Cortex-A53")
    identity = profile.get("identity", {})
    for key in ("board", "firmware", "build", "machine", "kernel", "libc", "portmaster"):
        if not isinstance(identity.get(key), str) or not identity[key]:
            raise ValueError(f"Missing target identity: {key}")
    return profile


def check_inventory(profile, inventory):
    errors = []
    if inventory.get("schema") != 1 or inventory.get("kind") != "device-inventory":
        return ["Not a supported device inventory"]
    actual = inventory.get("identity", {})
    for key, expected in profile["identity"].items():
        if actual.get(key) != expected:
            errors.append(f"identity.{key}: expected {expected!r}, found {actual.get(key)!r}")
    files = inventory.get("files", [])
    for record in files:
        if record.get("error") or not SHA256.fullmatch(record.get("sha256", "")):
            errors.append(f"Unhashed runtime input: {record.get('path')}")
    required = {
        "loader": "ld-linux-aarch64.so.1", "libc": "libc.so", "C++": "libstdc++.so",
        "compiler runtime": "libgcc_s.so", "EGL": "libEGL.so", "GLES": "libGLESv2.so",
        "Mali": "libMali.so", "udev": "libudev.so", "ALSA": "libasound.so",
        "SDL2": "libSDL2", "PortMaster controls": "control.txt", "muOS module": "mod_muOS.txt",
        "muOS GL module": "libgl_muOS.txt", "Westonpack": "weston_pkg_0.2.squashfs",
    }
    for name, prefix in required.items():
        if not any(PurePosixPath(record.get("path", "")).name.startswith(prefix) and record.get("sha256") for record in files):
            errors.append(f"Missing runtime input: {name}")
    if not inventory.get("elfs"):
        errors.append("No ELF/symbol-version inventory")
    for path, result in inventory.get("elfs", {}).items():
        if result.get("exit_code") != 0 or "AArch64" not in result.get("stdout", ""):
            errors.append(f"Incomplete/non-AArch64 ELF inspection: {path}")
    return errors


def check_pins(profile, base):
    """Pins refer to files, or to deterministic indexes of directory contents."""
    errors = []
    for name in M0_PINS:
        pin = profile.get("pins", {}).get(name)
        if not isinstance(pin, dict):
            errors.append(f"Unpinned M0 input: {name}")
            continue
        if not pin.get("origin") or not pin.get("version") or not pin.get("path") or not SHA256.fullmatch(pin.get("sha256", "")):
            errors.append(f"Incomplete provenance/hash: {name}")
            continue
        path = Path(pin.get("path", ""))
        if not path.is_absolute():
            path = Path(base) / path
        if not path.is_file() or path.is_symlink() or sha256(path) != pin["sha256"]:
            errors.append(f"Missing or changed pinned input: {name}")
    return errors


def check_baseline(reference, directory):
    errors = []
    if reference.get("schema") != 1 or reference.get("kind") != "native-baseline" or reference.get("errors") != [] or reference.get("exit_code") != 0 or not sum(reference.get("passed_counts", [])):
        errors.append("Pinned native baseline is not a passing fixture run")
    artifacts = reference.get("artifacts", {})
    for name in ("source.json", "profile.json", "fixtures.json", "native-tests.log"):
        path = Path(directory) / name
        if not path.is_file() or path.is_symlink() or artifacts.get(name) != sha256(path):
            errors.append(f"Changed/missing baseline artifact: {name}")
    if not errors:
        fixtures = json.loads((Path(directory) / "fixtures.json").read_text())
        if fixtures.get("errors") != [] or fixtures.get("levels") != list(range(19)):
            errors.append("Baseline did not verify all 19 levels")
    return errors


def fixture_inventory(root, table):
    """Check every committed Tier 0 size/hash; missing data is a failure, not a skip."""
    root, table = Path(root), Path(table)
    info = json.loads((root / "extract-info.json").read_text())
    if info.get("disc") != "SCUS_971.99" or info.get("data_format") != 1:
        raise ValueError("Baseline requires supported SCUS_971.99 data_format 1")
    ntsc_only = info.get("ntsc_only")
    if not isinstance(ntsc_only, bool):
        raise ValueError("extract-info.json has no boolean ntsc_only")
    errors, records, seen = [], [], set()
    for line in table.read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        name, size, expected = line.split("\t")
        rel = PurePosixPath(name)
        if rel.is_absolute() or ".." in rel.parts or name in seen:
            raise ValueError(f"Unsafe/duplicate fixture path: {name}")
        seen.add(name)
        if ntsc_only and is_pal_copy(name):
            continue
        path = root / name
        if not path.resolve().is_relative_to(root.resolve()):
            errors.append(f"Fixture escapes data root: {name}")
            continue
        if not path.is_file() or path.stat().st_size != int(size):
            errors.append(f"Missing/wrong-sized fixture: {name}")
            continue
        digest = hashlib.sha1()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        actual = digest.hexdigest()
        if actual != expected:
            errors.append(f"Fixture hash mismatch: {name}")
        records.append({"path": name, "bytes": int(size), "sha1": actual})
    if not seen:
        raise ValueError("Empty fixture table")
    levels = sorted({int(PurePosixPath(record["path"]).parts[1]) for record in records if record["path"].startswith("levels/")})
    return {"schema": 1, "kind": "fixture-inventory", "table_sha256": sha256(table), "files": records, "levels": levels, "errors": errors}


def fixture_metadata_inventory(root, table, verified, verified_at_ns):
    """Check metadata against a prior full inventory without reading fixture bytes."""
    root, table = Path(root), Path(table)
    info_path = root / 'extract-info.json'
    if info_path.is_symlink() or not info_path.is_file():
        raise ValueError('Missing regular extract-info.json')
    info = json.loads(info_path.read_text())
    if info.get('disc') != 'SCUS_971.99' or info.get('data_format') != 1 or type(info.get('ntsc_only')) is not bool:
        raise ValueError('Metadata reuse requires the pinned SCUS_971.99 extraction format')
    if verified.get('kind') != 'fixture-inventory' or verified.get('errors') != [] or verified.get('table_sha256') != sha256(table):
        raise ValueError('Prior full fixture inventory differs from the committed table')
    expected = []
    for line in table.read_text().splitlines():
        if not line or line.startswith('#'):
            continue
        name, size, digest = line.split('\t')
        path = PurePosixPath(name)
        if path.is_absolute() or '..' in path.parts:
            raise ValueError('Unsafe fixture table path')
        if info['ntsc_only'] and is_pal_copy(name):
            continue
        expected.append({'path': name, 'bytes': int(size), 'sha1': digest})
    if verified.get('files') != expected or verified.get('levels') != list(range(19)):
        raise ValueError('Prior full fixture inventory lacks the exact committed dataset')
    errors = []
    for record in expected:
        path = root / record['path']
        if (path.is_symlink() or not path.resolve().is_relative_to(root.resolve())
                or not path.is_file() or path.stat().st_size != record['bytes']):
            errors.append('Missing/wrong-sized fixture: ' + record['path'])
        elif path.stat().st_mtime_ns > verified_at_ns + 2_000_000_000:
            errors.append('Fixture metadata newer than verified inventory: ' + record['path'])
    return {'schema': 1, 'kind': 'fixture-metadata-reuse', 'table_sha256': verified['table_sha256'],
            'files': expected, 'levels': list(range(19)), 'all_bytes_verified': False,
            'errors': errors}
