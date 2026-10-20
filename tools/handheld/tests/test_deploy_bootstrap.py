"""Large receiver source must not consume or corrupt the binary stdin stream."""
import subprocess
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import deploy


class BootstrapTransport(unittest.TestCase):
    def test_compressed_exec_preserves_large_source_and_arbitrary_archive_bytes(self):
        script = '# frozen receiver source\n' * 4000 + 'import sys\nsys.stdout.buffer.write(sys.stdin.buffer.read())\n'
        archive = bytes(range(256)) * 600
        launcher = deploy.ssh_bootstrap(script)
        self.assertLess(len(launcher), 24 * 1024)
        result = subprocess.run([sys.executable, '-c', launcher], input=archive, capture_output=True, timeout=10, check=True)
        self.assertEqual(result.stdout, archive)
        self.assertEqual(result.stderr, b'')
