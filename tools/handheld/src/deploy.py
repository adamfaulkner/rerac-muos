"""Freeze and stream a candidate to verified SD2; never starts the product."""

import hashlib
import base64
import json
import os
from pathlib import Path
import shlex
import subprocess
import tarfile
import zlib

from build import validate_candidate
from common import REPO, sha256, write_json
from deploy_run import validate_files
from device_run import stop_group


CANDIDATES = {
    "handheld-engine-candidate": "rerac.aarch64",
    "handheld-engine-squashfs-candidate": None,
    "handheld-gpu-probe-candidate": "vertex-data-probe.aarch64",
    "handheld-surface-probe-candidate": "surface-probe.aarch64",
    "handheld-egl-probe-candidate": "egl-probe.aarch64",
    "handheld-bridge-runtime-candidate": "seatd.aarch64",
}


def ssh_bootstrap(script):
    """Keep the exec request small while leaving stdin for the binary archive."""
    compile(script, '<candidate-bootstrap>', 'exec')
    encoded = base64.b64encode(zlib.compress(script.encode(), 9)).decode()
    launcher = 'import base64,zlib;exec(compile(zlib.decompress(base64.b64decode(' + repr(encoded) + ")), '<candidate-bootstrap>', 'exec'))"
    if len(shlex.quote(launcher).encode()) > 24 * 1024:
        raise ValueError('Compressed candidate bootstrap exceeds its SSH command bound')
    return launcher


def candidate_files(stage, profile):
    """Mark only the exact root executable declared by this candidate kind."""
    stage = Path(stage).resolve()
    info = validate_candidate(stage, profile, kinds=tuple(CANDIDATES))
    executable = CANDIDATES[info["kind"]]
    if executable is None:
        if (set(info['files']) != {'game.squashfs'} or info.get('image_entrypoint') != 'rerac.aarch64'
                or info.get('compression') != 'gzip'):
            raise ValueError('Invalid compressed game candidate descriptor')
    elif executable not in info["files"]:
        raise ValueError("Candidate kind is missing its exact root executable")
    files = {str(path.relative_to(stage)): {"sha256": sha256(path), "size": path.stat().st_size, "executable": path.relative_to(stage).as_posix() == executable} for path in sorted(stage.rglob("*")) if path.is_file()}
    validate_files(files)
    return files


def candidate(run, profile, stage, ssh_argv, *, run_id=None, stage_only=False, resume_from=None, staged_archive_run=None, delta_from=None, verify_only=False):
    host = os.environ.get("RC_HANDHELD_HOST", "").strip()
    if not host:
        return ["Set RC_HANDHELD_HOST to the enrolled handheld address before deployment"]
    if verify_only and (not delta_from or stage_only or staged_archive_run):
        raise ValueError('Delta verification requires a base and streamed transport')
    if stage_only and staged_archive_run:
        raise ValueError('Candidate archive preparation and publication are separate operations')
    if staged_archive_run and not resume_from:
        raise ValueError('Candidate local decoding requires the matching preserved host archive')
    stage = Path(stage).resolve()
    files = candidate_files(stage, profile)
    base_stage = Path(delta_from).resolve() if delta_from else None
    base_files = candidate_files(base_stage, profile) if base_stage else None
    delta = None
    if resume_from:
        reference = Path(resume_from).resolve(strict=True)
        if not reference.is_relative_to(REPO / 'work/handheld') or any(path.is_symlink() for path in [reference, *reference.parents]) or json.loads((reference / 'profile.json').read_text()) != profile:
            raise ValueError('Candidate archive reuse requires matching owned profile evidence')
        previous = json.loads((reference / 'deployment.json').read_text())
        delta = previous.get('delta')
        if bool(base_stage) != (delta is not None) or delta is not None and delta.get('base_files') != base_files:
            raise ValueError('Preserved delta archive needs its exact base candidate')
        archive = reference / 'payload.tar.gz'
        if previous.get('files') != files or archive.is_symlink() or not archive.is_file() or archive.stat().st_size != previous['archive_size'] or sha256(archive) != previous['archive_sha256']:
            raise ValueError('Preserved candidate archive or exact file manifest changed')
        write_json(run / 'archive-origin.json', {'reference': str(reference), 'archive': str(archive), 'sha256': previous['archive_sha256'], 'scope': 'Reuse identical preserved candidate archive; original run retained'})
    else:
        archive = run / "payload.tar.gz"
        paths = {name: stage / name for name in files}
        if base_stage:
            from delta import prepare
            delta, paths = prepare(run, stage, files, base_stage, base_files)
        with archive.open("xb") as output, tarfile.open(fileobj=output, mode="w:gz", compresslevel=1) as stream:
            for name, path in paths.items():
                stream.add(path, arcname=name, recursive=False)
    pin = profile["pins"]["device_inventory"]
    if sha256(REPO / pin["path"]) != pin["sha256"]:
        return ["Device inventory pin changed"]
    inventory = json.loads((REPO / pin["path"]).read_text())
    known_hosts = REPO / "work/handheld/access" / (hashlib.sha256(host.encode()).hexdigest()[:24] + ".known_hosts")
    if not known_hosts.is_file() or known_hosts.stat().st_size == 0:
        return ["Enroll and verify the device key with inventory before deployment"]
    request = {"run_id": run_id or run.name, "identity": profile["identity"], "runtime_files": inventory["files"], "host_evidence": str(run), "files": files, "release_id": hashlib.sha256(json.dumps(files, sort_keys=True, separators=(",", ":")).encode()).hexdigest(), "archive_size": archive.stat().st_size, "archive_sha256": sha256(archive)}
    request['reuse_recorded_inputs'] = True
    if delta is not None:
        request['delta'] = delta
    if verify_only:
        request['verify_only'] = True
    write_json(run / "deployment.json", {**request, "host": host, "known_hosts_sha256": sha256(known_hosts), "scope": "ARM delta reconstruction/hash qualification; no publication or game execution" if verify_only else "Verified SD2 immutable deployment only; no game or bridge execution"})
    folder = Path(__file__).parent
    script = "import sys,json\nhelpers={'__name__':'handheld_device_helpers'}\ncollector={'__name__':'handheld_collector'}\n"
    script += f"exec(compile({(folder / 'device_run.py').read_text()!r}, '<device-helpers>', 'exec'), helpers)\n"
    script += f"exec(compile({(folder / 'collect.py').read_text()!r}, '<collector>', 'exec'), collector)\n"
    if delta is not None:
        script += "import types\ndelta_module=types.ModuleType('delta_run');sys.modules['delta_run']=delta_module\n"
        script += f"exec(compile({(folder / 'delta_run.py').read_text()!r},'delta_run.py','exec'),delta_module.__dict__)\n"
    script += (folder / "deploy_run.py").read_text()
    data = 'json.loads(' + repr(json.dumps(request)) + ')'
    if stage_only:
        expression = 'stage_archive(' + data + ",collector['collect'],helpers)"
    elif staged_archive_run:
        expression = 'deploy_staged(' + data + ',' + repr(staged_archive_run) + ",collector['collect'],helpers)"
    else:
        expression = 'deploy(' + data + ",collector['collect'],sys.stdin.buffer,helpers)"
    script += '\nprint(json.dumps(' + expression + ',sort_keys=True))\n'
    with (run / "device-script.py").open("x") as stream:
        stream.write(script)
    launcher = ssh_bootstrap(script)
    marker = '/mnt/sdcard/rerac/lab/runs/' + request['run_id']
    write_json(run / 'ssh-bootstrap.json', {'encoding':'zlib+base64', 'source_sha256':sha256(run/'device-script.py'),
               'source_bytes':len(script.encode()), 'quoted_command_bytes':len(shlex.quote(launcher).encode()),
               'process_identity':marker,
               'scope':'Same receiver source; smaller SSH exec request; stdin remains the candidate archive'})
    command = ssh_argv(host, known_hosts, "timeout 1200 python3 -B -c " + shlex.quote(launcher) + ' ' + shlex.quote(marker))
    liveness = {'ServerAliveInterval=3': 'ServerAliveInterval=10', 'ServerAliveCountMax=2': 'ServerAliveCountMax=6'}
    command = [liveness.get(value, value) for value in command]
    env = dict(os.environ)
    env["SSHPASS"] = env.pop("RC_HANDHELD_PASSWORD", "root")
    with (Path(os.devnull) if stage_only or staged_archive_run else archive).open("rb") as stdin, (run / "ssh.log").open("xb") as stderr, (run / "device-result.json").open("xb") as stdout:
        child = subprocess.Popen(command, stdin=stdin, stdout=stdout, stderr=stderr, env=env, start_new_session=True)
        try:
            status = child.wait(timeout=1215)
        except BaseException:
            stop_group(child)
            raise
    if status:
        return [f"Candidate transport failed ({status}); inspect SSH log and declared SD2 upload run"]
    result = json.loads((run / "device-result.json").read_text())
    if stage_only:
        return [] if result.get('passed') is True and result.get('stage_only') is True and result.get('device_path') == '/mnt/sdcard/rerac/lab/runs/' + request['run_id'] else ['Candidate archive staging initialization failed']
    return [] if result.get("passed") is True and result.get("release_id") == request["release_id"] else [f"Candidate deployment failed: {result}"]
