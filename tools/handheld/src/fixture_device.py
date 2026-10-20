"""Validate complete read-only local data and stage it privately on SD2."""

import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tarfile

from common import REPO, sha256, write_json, run_logged
from contract import fixture_inventory
from runner import readonly_mount
from fixture_run import validate_fixture_files
from device_run import stop_group


def bootstrap_script(*, stage_only=False, staged_archive_run=None):
    folder = Path(__file__).parent
    script = 'import sys,json,types\n'
    for module_name, filename in [('device_helpers', 'device_run.py'), ('device_collector', 'collect.py'), ('deploy_run', 'deploy_run.py'), ('fixture_run', 'fixture_run.py')]:
        script += f'module=types.ModuleType({module_name!r});sys.modules[{module_name!r}]=module\nexec(compile({(folder / filename).read_text()!r},{filename!r},"exec"),module.__dict__)\n'
    script += 'line=sys.stdin.buffer.readline(2*1024**2+1)\nassert len(line)<=2*1024**2 and line.endswith(b"\\n"),"Oversized or incomplete fixture manifest"\n'
    if stage_only:
        expression = 'sys.modules["fixture_run"].stage_archive(json.loads(line),sys.modules["device_collector"].collect,sys.modules["device_helpers"].__dict__)'
    elif staged_archive_run:
        expression = f'sys.modules["fixture_run"].deploy_staged(json.loads(line),{staged_archive_run!r},sys.modules["device_collector"].collect,sys.modules["device_helpers"].__dict__)'
    else:
        expression = 'sys.modules["fixture_run"].deploy(json.loads(line),sys.modules["device_collector"].collect,sys.stdin.buffer,sys.modules["device_helpers"].__dict__)'
    script += 'print(json.dumps(' + expression + ',sort_keys=True))\n'
    return script


def deploy(run, profile, root, ssh_argv, *, resume_from=None, stage_only=False, staged_archive_run=None):
    if stage_only and staged_archive_run:
        raise ValueError('Archive staging and dataset publication are distinct operations')
    host = os.environ.get('RC_HANDHELD_HOST', '192.0.2.11')
    known_hosts = REPO / 'work/handheld/access' / (hashlib.sha256(host.encode()).hexdigest()[:24] + '.known_hosts')
    if not known_hosts.is_file() or not known_hosts.stat().st_size:
        raise ValueError('Enroll and verify the device key before data deployment')
    env = dict(os.environ)
    env['SSHPASS'] = env.pop('RC_HANDHELD_PASSWORD', 'root')
    if run_logged(ssh_argv(host, known_hosts, 'timeout 15 true'), run / 'connection.log', timeout=25, env=env):
        return ['Device SSH preflight failed; no data archive or device writes attempted']
    root = Path(root).resolve(strict=True)
    if not readonly_mount(root):
        raise ValueError('Physical data deployment requires a read-only source fixture mount')
    table = REPO / 'crates/rc-extract/data/scus_971_99.tsv'
    inventory = fixture_inventory(root, table)
    write_json(run / 'fixtures.json', inventory)
    if inventory['errors'] or inventory['levels'] != list(range(19)):
        raise ValueError('Physical game data requires every validated Tier 0 file and all 19 levels')
    if resume_from:
        reference = Path(resume_from).resolve(strict=True)
        if not reference.is_relative_to(REPO / 'work/handheld') or any(path.is_symlink() for path in [reference, *reference.parents]) or json.loads((reference / 'profile.json').read_text()) != profile:
            raise ValueError('Archive reuse requires matching owned handheld/profile evidence')
        previous = json.loads((reference / 'deployment.json').read_text())
        files = previous['files']
        archive = reference / 'fixtures.tar.gz'
        if archive.is_symlink() or not archive.is_file() or archive.stat().st_size != previous['archive_size'] or sha256(archive) != previous['archive_sha256'] or previous['table_sha256'] != inventory['table_sha256']:
            raise ValueError('Preserved fixture archive/table differs; refusing reuse')
        if set(files) != {*(row['path'] for row in inventory['files']), 'extract-info.json'} or files['extract-info.json'] != {'size': (root / 'extract-info.json').stat().st_size, 'sha1': hashlib.sha1((root / 'extract-info.json').read_bytes()).hexdigest(), 'sha256': sha256(root / 'extract-info.json'), 'executable': False}:
            raise ValueError('Preserved fixture file set/format metadata differs')
        write_json(run / 'archive-origin.json', {'reference': str(reference), 'archive': str(archive), 'sha256': previous['archive_sha256'], 'scope': 'Verified immutable host archive reuse; original failed run retained'})
    else:
        files = {}
        for name in [*(row['path'] for row in inventory['files']), 'extract-info.json']:
            path = root / name
            if any(part.is_symlink() for part in [path, *path.parents]) or not path.is_file():
                raise ValueError('Source fixture must be a regular file without symlink components: ' + name)
            sha1 = hashlib.sha1()
            sha256_digest = hashlib.sha256()
            with path.open('rb') as stream:
                for block in iter(lambda: stream.read(1024**2), b''):
                    sha1.update(block)
                    sha256_digest.update(block)
            files[name] = {'size': path.stat().st_size, 'sha1': sha1.hexdigest(), 'sha256': sha256_digest.hexdigest(), 'executable': False}
        archive = run / 'fixtures.tar.gz'
    total = validate_fixture_files(files)
    if not resume_from and shutil.disk_usage(run).free < total + 64 * 1024**2:
        raise ValueError('Insufficient host evidence space for the separate fixture archive')
    # Hashes used for transfer must match the same committed SHA-1 inventory.
    if any(files[row['path']]['sha1'] != row['sha1'] for row in inventory['files']):
        raise ValueError('Source fixture changed between validation and transfer inventory')
    if not resume_from:
        with archive.open('xb') as output, tarfile.open(fileobj=output, mode='w:gz', compresslevel=1) as stream:
            for name in files:
                stream.add(root / name, arcname=name, recursive=False)
    pin = profile['pins']['device_inventory']
    if sha256(REPO / pin['path']) != pin['sha256']:
        raise ValueError('Device inventory pin changed')
    device_inventory = json.loads((REPO / pin['path']).read_text())
    dataset_id = hashlib.sha256(json.dumps(files, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
    request = {'run_id': run.name, 'identity': profile['identity'], 'runtime_files': device_inventory['files'], 'host_evidence': str(run), 'files': files, 'dataset_id': dataset_id, 'table_sha256': inventory['table_sha256'], 'archive_size': archive.stat().st_size, 'archive_sha256': sha256(archive)}
    write_json(run / 'deployment.json', {**request, 'host': host, 'known_hosts_sha256': sha256(known_hosts), 'scope': 'Private immutable complete data deployment on SD2; no executable or game launch'})
    header = run / 'wire-header.json'
    with header.open('x') as output:
        output.write(json.dumps(request, separators=(',', ':')) + '\n')
    if header.stat().st_size > 2 * 1024**2:
        raise ValueError('Fixture wire manifest exceeds its separate two-MiB metadata bound')
    script = bootstrap_script(stage_only=stage_only, staged_archive_run=staged_archive_run)
    if len(shlex.quote(script).encode()) > 96 * 1024:
        raise ValueError('Fixture bootstrap exceeds its command-line bound')
    with (run / 'device-script.py').open('x') as output:
        output.write(script)
    feeder = child = None
    with (run / 'feeder.log').open('xb') as feed_log, (run / 'ssh.log').open('xb') as ssh_log, (run / 'device-result.json').open('xb') as result:
        try:
            feeder = subprocess.Popen(['cat', '--', str(header), *([] if stage_only or staged_archive_run else [str(archive)])], stdout=subprocess.PIPE, stderr=feed_log, start_new_session=True)
            command = ssh_argv(host, known_hosts, 'timeout 2400 python3 -B -c ' + shlex.quote(script))
            # Bulk transfer and local SD2 decoding may briefly starve SSH on
            # this connection. Retain strict host-key checks and overall bounds.
            liveness = {'ServerAliveInterval=3': 'ServerAliveInterval=10', 'ServerAliveCountMax=2': 'ServerAliveCountMax=6'}
            command = [liveness.get(value, value) for value in command]
            child = subprocess.Popen(command, stdin=feeder.stdout, stdout=result, stderr=ssh_log, env=env, start_new_session=True)
            feeder.stdout.close()
            status = child.wait(timeout=2415)
            feeder_status = feeder.wait(timeout=10)
        finally:
            for process in [child, feeder]:
                if process is not None:
                    stop_group(process)
    if status:
        return ['Game-data transport failed (' + str(status) + '); retain the exact owned incoming SD2 run']
    deployed = json.loads((run / 'device-result.json').read_text())
    if stage_only:
        return [] if deployed.get('passed') is True and deployed.get('stage_only') is True and deployed.get('device_path') == '/mnt/sdcard/rerac/lab/runs/' + run.name else ['Private archive staging initialization failed']
    if deployed.get('passed') is not True or deployed.get('dataset_id') != dataset_id or (feeder_status and deployed.get('reused') is not True):
        return ['Game-data deployment failed; inspect the device receipt and declared incoming run']
    return []
