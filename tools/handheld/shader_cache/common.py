"""Host configuration shared by the SD2 cache population tools."""
import os
from pathlib import Path
import re

repo = Path(__file__).resolve().parents[3]
scripts = Path(__file__).resolve().parent
work = Path(os.environ['RC_SHADER_CACHE_WORK']).resolve()
work.mkdir(parents=True, exist_ok=True)
host = os.environ['RC_HANDHELD_HOST']
known_hosts = Path(os.environ['RC_HANDHELD_KNOWN_HOSTS']).resolve(strict=True)
batch = os.environ['RC_SHADER_CACHE_BATCH']
if not re.fullmatch(r'[a-zA-Z0-9_-]{1,64}', batch):
    raise ValueError('Use a unique alphanumeric batch name')
if not re.fullmatch(r'[a-zA-Z0-9.:-]+', host):
    raise ValueError('Invalid device host')
ssh = ['sshpass', '-e', 'ssh', '-F', '/dev/null', '-T',
       '-o', 'PreferredAuthentications=password', '-o', 'PubkeyAuthentication=no',
       '-o', 'ConnectTimeout=5', '-o', 'StrictHostKeyChecking=yes',
       '-o', 'UserKnownHostsFile=' + str(known_hosts),
       '-o', 'GlobalKnownHostsFile=/dev/null', '-o', 'LogLevel=ERROR',
       'root@' + host, 'python3 -B -']


def ssh_env():
    return dict(os.environ, SSHPASS=os.environ.get('RC_HANDHELD_PASSWORD', 'root'))


def valid_name(name):
    if not re.fullmatch(r'shader-cache-' + re.escape(batch) + r'-level(?:0[0-9]|1[0-8])-(?:sweep|pull|pause|menu|firstuse)', name):
        raise ValueError('Unexpected owned run name')


def name_for(level, mode):
    name = f'shader-cache-{batch}-level{level:02d}-{mode}'
    valid_name(name)
    return name
