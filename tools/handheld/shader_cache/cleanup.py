"""Remove only the collected, completed run named on the command line."""
import json
import subprocess
import sys
from common import scripts, work, ssh, ssh_env, valid_name
name = sys.argv[1]
valid_name(name)
out = work / name
for filename in ('performance.json', 'last-game.log', 'frame.png', 'controller-result.json', 'namespace.json', 'manifest.json'):
    if not (out / filename).is_file():
        raise ValueError('Collect evidence before cleanup: ' + filename)
source = (scripts / 'device_cleanup.py').read_text()
source = source.replace('names = json.load(sys.stdin)', 'names = ' + repr([name]))
result = subprocess.run(ssh, input=source.encode(), capture_output=True, timeout=30, env=ssh_env())
(out / 'cleanup-stdout.log').write_bytes(result.stdout)
(out / 'cleanup-stderr.log').write_bytes(result.stderr)
(out / 'cleanup-status.json').write_text(json.dumps({'exit_code': result.returncode}))
print(result.stdout.decode(), end='')
if result.returncode:
    raise RuntimeError(result.stderr.decode())
