"""Bounded streaming receiver. Also embedded in the device-side SSH bootstrap."""

import datetime
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import tarfile
import time


def validate_files(files):
    return validate_records(files, 1024, 1024**3)


def validate_records(files, maximum_files, maximum_bytes):
    """Shared path/integrity rules; ordinary candidate bounds stay fixed above."""
    if not isinstance(files, dict) or not 1 <= len(files) <= maximum_files:
        raise ValueError("Invalid deployment file count")
    total = 0
    spellings = {}
    for name, record in files.items():
        path = PurePosixPath(name)
        if name.casefold() == "deployment.json" or str(path) != name or path.is_absolute() or not path.parts or any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}", part) or part.endswith('.') for part in path.parts):
            raise ValueError(f"Unsafe deployment path: {name}")
        # SD2 is FAT: aliases in either files or directory components cannot
        # be represented by the exact manifest, even when Linux ext4 can.
        for length in range(1, len(path.parts) + 1):
            prefix = '/'.join(path.parts[:length])
            folded = prefix.casefold()
            if folded in spellings and spellings[folded] != prefix:
                raise ValueError('Case-aliased FAT deployment path: ' + prefix)
            spellings[folded] = prefix
        if not isinstance(record["size"], int) or not 0 <= record["size"] <= 512 * 1024 * 1024 or not re.fullmatch(r"[a-f0-9]{64}", record["sha256"]):
            raise ValueError(f"Invalid deployment file record: {name}")
        total += record["size"]
    if total > maximum_bytes:
        raise ValueError("Deployment exceeds its lab payload bound")
    # A file may not also be the parent of another file.
    for name in files:
        if any(str(parent) in files for parent in PurePosixPath(name).parents):
            raise ValueError("Deployment file/directory collision")
    return total


def unpack_payload(output, files, stream, *, validator=validate_files):
    validator(files)
    seen = set()
    with tarfile.open(fileobj=stream, mode="r|gz") as archive:
        for entry in archive:
            if not entry.isfile() or entry.name not in files or entry.name in seen:
                raise ValueError(f"Unexpected deployment archive entry: {entry.name}")
            record = files[entry.name]
            if entry.size != record["size"]:
                raise ValueError(f"Archive size mismatch: {entry.name}")
            destination = output / entry.name
            # output is exclusively created, with no links; never use extractall.
            destination.parent.mkdir(parents=True, exist_ok=True)
            digest = hashlib.sha256()
            count = 0
            with archive.extractfile(entry) as source, destination.open("xb") as target:
                for block in iter(lambda: source.read(1024 * 1024), b""):
                    count += len(block)
                    digest.update(block)
                    target.write(block)
            if count != record["size"] or digest.hexdigest() != record["sha256"]:
                raise ValueError(f"Archive content mismatch: {entry.name}")
            destination.chmod(0o755 if record.get("executable") else 0o644)
            seen.add(entry.name)
    if seen != set(files):
        raise ValueError("Deployment archive is incomplete")


def volatile_delta_root(wire_bytes):
    """Use bounded, unswapped RAM for disposable delta members when available."""
    # This is the validated sum of extracted delta-member sizes, not the
    # compressed archive size. Existing free-space and memory guards below
    # still decide whether the bounded staging area actually fits.
    if wire_bytes > 64 * 1024 * 1024:
        return None, 'delta exceeds RAM staging limit'
    root = Path('/dev/shm')
    try:
        mounts = Path('/proc/mounts').read_text().splitlines()
        if root.is_symlink() or not any(len(parts) >= 3 and parts[1:3] == ['/dev/shm', 'tmpfs']
                                        for line in mounts if (parts := line.split())):
            return None, 'RAM staging tmpfs is unavailable'
        mem = {}
        for line in Path('/proc/meminfo').read_text().splitlines():
            fields = line.split()
            if len(fields) >= 2 and fields[0] in ('MemAvailable:', 'SwapTotal:'):
                mem[fields[0][:-1]] = int(fields[1]) * 1024
        # Allow for the decoder's 256 MiB window, mapped base and other work.
        if mem.get('SwapTotal') != 0 or mem.get('MemAvailable', 0) < wire_bytes + 384 * 1024 * 1024:
            return None, 'RAM staging requires no swap and sufficient memory headroom'
        space = os.statvfs(root)
        if space.f_bavail * space.f_frsize < wire_bytes + 8 * 1024 * 1024:
            return None, 'RAM staging tmpfs has insufficient free space'
        return root, None
    except (OSError, ValueError):
        return None, 'RAM staging capacity is unavailable'


class HashedReader:
    def __init__(self, source, maximum):
        self.source, self.maximum = source, maximum
        self.count, self.hash = 0, hashlib.sha256()

    def read(self, size=-1):
        size = self.maximum - self.count + 1 if size < 0 else min(size, self.maximum - self.count + 1)
        data = self.source.read(size)
        self.count += len(data)
        if self.count > self.maximum:
            raise ValueError("Compressed deployment exceeds its declared size")
        self.hash.update(data)
        return data


def verify_release(release, files, release_id, digest):
    """Read-only verification shared by reuse and execution of a staged probe."""
    validate_files(files)
    if release.is_symlink() or not release.is_dir():
        raise ValueError("Immutable release is missing or a symlink")
    paths = list(release.rglob("*"))
    actual = {str(p.relative_to(release)) for p in paths if p.is_file()}
    if any(p.is_symlink() for p in paths) or actual != set(files) | {"deployment.json"}:
        raise ValueError("Existing release file set differs; refusing reuse/execution")
    for name, record in files.items():
        path = release / name
        if path.stat().st_size != record["size"] or digest(path) != record["sha256"]:
            raise ValueError("Existing release content differs; refusing reuse/execution")
    receipt = json.loads((release / "deployment.json").read_text())
    if receipt.get("kind") != "rerac-immutable-device-release" or receipt.get("release_id") != release_id or receipt.get("files") != files or receipt.get("device_path") != str(release):
        raise ValueError("Existing release receipt differs; refusing reuse/execution")


def reuse_release_receipt(release, files, release_id):
    """Reuse a published release's recorded manifest without rereading payloads."""
    validate_files(files)
    if release.is_symlink() or not release.is_dir():
        raise ValueError('Recorded release is missing or a symlink')
    path = release / 'deployment.json'
    if path.is_symlink() or not path.is_file():
        raise ValueError('Recorded release receipt is missing or a symlink')
    receipt = json.loads(path.read_text())
    if (receipt.get('kind') != 'rerac-immutable-device-release' or receipt.get('release_id') != release_id
            or receipt.get('files') != files or receipt.get('device_path') != str(release)):
        raise ValueError('Recorded release receipt differs')


def stage_archive(request, collect, helpers):
    """Prepare one owned archive for an external USB transfer; do not publish."""
    total = validate_files(request['files'])
    if 'delta' in request:
        from delta_run import validate_delta
        validate_delta(request['delta'], request['files'], validate_files)
    identifier = hashlib.sha256(json.dumps(request['files'], sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    if request.get('release_id') != identifier or type(request.get('archive_size')) is not int or not 0 < request['archive_size'] <= 1024**3 or not re.fullmatch('[a-f0-9]{64}', request.get('archive_sha256', '')):
        raise ValueError('Candidate staging manifest/archive bounds differ')
    mount, inventory = helpers['verify_device'](request, collect)
    available = os.statvfs(helpers['SD2'])
    wire_bytes = sum(row['size'] for row in request.get('delta', {}).get('transport_files', {}).values())
    if available.f_bavail * available.f_frsize < total + request['archive_size'] + wire_bytes + 64 * 1024**2:
        raise ValueError('Insufficient SD2 space for staged archive and immutable release')
    root = helpers['run_path'](request['run_id'])
    helpers['directories'](root.parent)
    root.mkdir(exist_ok=False)
    manifest = {'schema': 1, 'kind': 'rerac-owned-candidate-archive-stage', 'created_utc': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'purpose': 'Immutable candidate archive transfer only; no unpacking, publication or execution', 'device_path': str(root), 'host_evidence': request['host_evidence'], 'mount': mount, 'release_id': identifier, 'archive_size': request['archive_size'], 'archive_sha256': request['archive_sha256'], 'owned_paths': ['manifest.json', 'inventory.json', 'payload.tar.gz'], 'cleanup': 'Only this exact staging run is disposable after the verified release is published. Preserve shared releases, gamedata, userdata and all unrelated runs.'}
    if 'delta' in request:
        manifest['delta'] = request['delta']
    helpers['json_file'](root / 'manifest.json', manifest)
    helpers['json_file'](root / 'inventory.json', inventory)
    return {'schema': 1, 'passed': True, 'stage_only': True, 'device_path': str(root), 'archive': str(root / 'payload.tar.gz'), 'manifest': manifest, 'release_id': identifier}


def deploy_staged(request, stage_id, collect, helpers):
    """Decode an owned local SD2 archive through the normal bounded receiver."""
    validate_files(request['files'])
    helpers['verify_device'](request, collect)
    stage = helpers['run_path'](stage_id)
    helpers['directories'](stage, create=False)
    if (stage / 'manifest.json').is_symlink():
        raise ValueError('Linked candidate staging manifest')
    manifest = json.loads((stage / 'manifest.json').read_text())
    if manifest.get('kind') != 'rerac-owned-candidate-archive-stage' or manifest.get('device_path') != str(stage) or any(manifest.get(key) != request.get(key) for key in ['release_id', 'archive_size', 'archive_sha256']):
        raise ValueError('Candidate archive staging ownership differs')
    if manifest.get('delta') != request.get('delta'):
        raise ValueError('Candidate delta staging recipe differs')
    archive = stage / 'payload.tar.gz'
    if archive.is_symlink() or not archive.is_file() or archive.stat().st_size != request['archive_size']:
        raise ValueError('Candidate staged archive is missing, linked or incomplete')
    with archive.open('rb') as source:
        result = deploy(request, collect, source, helpers)
    return {**result, 'staged_archive': str(archive)}


def deploy(request, collect, source, helpers):
    files = request["files"]
    total = validate_files(files)
    encoded = json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
    release_id = hashlib.sha256(encoded).hexdigest()
    if request["release_id"] != release_id:
        raise ValueError("Deployment file-manifest digest changed")
    if not 0 < request["archive_size"] <= 1024 * 1024 * 1024:
        raise ValueError("Invalid compressed deployment size")
    delta = request.get('delta')
    verify_only = request.get('verify_only', False)
    if type(verify_only) is not bool or verify_only and delta is None:
        raise ValueError('Invalid delta-only verification request')
    if delta is not None:
        from delta_run import validate_delta, reconstruct_delta
        validate_delta(delta, files, validate_files)
    mount, fresh = helpers["verify_device"](request, collect)
    base = helpers["SD2"] / "rerac/lab"
    release = base / "releases" / ("sha256-" + release_id)
    helpers["directories"](release.parent, create=False)
    if release.is_symlink():
        raise ValueError("Deployment release is a symlink")
    if release.exists() and not verify_only:
        if request.get('reuse_recorded_inputs') is True:
            reuse_release_receipt(release, files, release_id)
        else:
            verify_release(release, files, release_id, helpers["digest"])
        return {"schema": 1, "passed": True, "reused": True, "device_path": str(release), "release_id": release_id,
                "content_reverified": request.get('reuse_recorded_inputs') is not True}
    delta_base = None
    timings = {}
    if delta is not None:
        started = time.monotonic()
        delta_base = release.parent / ('sha256-' + delta['base_release_id'])
        if request.get('reuse_recorded_inputs') is True:
            reuse_release_receipt(delta_base, delta['base_files'], delta['base_release_id'])
        else:
            verify_release(delta_base, delta['base_files'], delta['base_release_id'], helpers['digest'])
        timings['verify_base_seconds'] = time.monotonic() - started
    available = os.statvfs(helpers["SD2"])
    wire_bytes = sum(row['size'] for row in delta['transport_files'].values()) if delta is not None else 0
    if available.f_bavail * available.f_frsize < (0 if verify_only else total) + wire_bytes + 64 * 1024 * 1024:
        raise ValueError("Insufficient SD2 space for immutable deployment")
    helpers["directories"](release.parent)
    run = helpers["run_path"](request["run_id"])
    helpers["directories"](run.parent)
    run.mkdir(exist_ok=False)
    incoming = run / "incoming"
    incoming.mkdir()
    ram_payload = None
    staging = None
    if delta is not None:
        ram_root, reason = volatile_delta_root(wire_bytes)
        if ram_root is not None:
            planned = ram_root / ('rerac-delta-' + run.name)
            if planned.exists() or planned.is_symlink():
                reason = 'RAM staging path is already occupied'
            else:
                ram_payload = planned
        staging = {'medium': 'tmpfs' if ram_payload else 'sd2', 'bytes': wire_bytes,
                   'path': str(ram_payload) if ram_payload else str(run / 'delta-payload'),
                   'fallback_reason': reason}
    helpers["json_file"](run / "manifest.json", {
        "schema": 1, "kind": "rerac-owned-device-run", "purpose": "Delta decoder qualification; no publication or game execution" if verify_only else "Immutable candidate upload; no execution or presentation",
        "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "device_path": str(run),
        "host_evidence": request["host_evidence"], "mount": mount, "release_id": release_id,
        "owned_paths": ["manifest.json", "inventory.json", "result.json", "incoming/", *(['delta-payload/', 'delta-staging-fallback.json', *(hashlib.sha256(name.encode()).hexdigest()[:16] + '.decode.log' for name, op in delta['operations'].items() if op['mode'] in ('patch', 'zstd'))] if delta is not None else [])],
        "delta_staging": staging,
        "intended_release": str(release), "files": files,
        "cleanup": "Only this run and its incomplete incoming payload are disposable; a successfully published release has its own deployment receipt and may be referenced by other runs",
    })
    helpers["json_file"](run / "inventory.json", fresh)
    ram_created = False
    cleanup_error = None
    try:
        started = time.monotonic()
        reader = HashedReader(source, request["archive_size"])
        if delta is not None:
            payload = ram_payload if ram_payload else run / 'delta-payload'
            if ram_payload is not None:
                try:
                    payload.mkdir(mode=0o700, exist_ok=False)
                    ram_created = True
                except OSError:
                    payload = run / 'delta-payload'
                    staging.update(medium='sd2', path=str(payload), fallback_reason='RAM staging directory could not be created')
                    helpers['json_file'](run / 'delta-staging-fallback.json', staging)
                    payload.mkdir()
            else:
                payload.mkdir()
            unpack_payload(payload, delta['transport_files'], reader, validator=lambda rows: validate_files(rows) if rows else 0)
        else:
            unpack_payload(incoming, files, reader)
        while reader.read(1024 * 1024):
            pass
        if reader.count != request["archive_size"] or reader.hash.hexdigest() != request["archive_sha256"]:
            raise ValueError("Compressed deployment hash/size mismatch")
        timings['receive_verify_seconds'] = time.monotonic() - started
        if delta is not None:
            started = time.monotonic()
            reconstruct_delta(incoming, delta_base, payload, delta, files, run, verify_only=verify_only)
            timings['reconstruct_verify_seconds'] = time.monotonic() - started
        if not verify_only:
            helpers["json_file"](incoming / "deployment.json", {
            "schema": 1, "kind": "rerac-immutable-device-release", "release_id": release_id,
            "created_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "device_path": str(release),
            "host_evidence": request["host_evidence"], "upload_run": str(run), "files": files,
            "cleanup": "Remove this exact release only after all referencing runs are finished; preserve gamedata, userdata and other releases",
            })
            incoming.rename(release)
        result = {"schema": 1, "passed": True, "reused": False, 'verification_only': verify_only, "device_path": str(run if verify_only else release), "release_id": release_id, "upload_run": str(run), "bytes": total, 'transport_bytes': request['archive_size'], 'delta_base': delta['base_release_id'] if delta is not None else None, 'timings': timings}
    except Exception as error:
        result = {"schema": 1, "passed": False, "device_path": str(run), "error": f"{type(error).__name__}: {error}"}
    finally:
        if ram_created:
            try:
                shutil.rmtree(ram_payload)
                staging['cleaned'] = True
            except OSError as error:
                staging['cleaned'] = False
                cleanup_error = str(error)
                staging['cleanup_error'] = cleanup_error
    if cleanup_error is not None:
        result['published'] = result.get('passed', False) and not verify_only
        result['passed'] = False
        result['error'] = 'RAM staging cleanup failed: ' + cleanup_error
    if staging is not None:
        result['delta_staging'] = staging
    helpers["json_file"](run / "result.json", result)
    return result
