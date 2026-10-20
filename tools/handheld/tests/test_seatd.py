"""Private daemon provenance cannot silently drift from its tested source."""

import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import seatd
from common import sha256


class PrivateDaemonIntegrity(unittest.TestCase):
    def test_changed_payload_license_source_and_test_receipts_fail(self):
        for mutation in [None, 'payload', 'license', 'source', 'tests', 'duplicate-test', 'extra']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mutation=mutation):
                root = Path(temp)
                stage = root / 'work' / 'handheld' / 'synthetic' / 'candidate'
                (stage / 'licenses').mkdir(parents=True)
                (stage / 'seatd.aarch64').write_bytes(b'synthetic daemon')
                (stage / 'licenses/seatd-MIT.txt').write_text('synthetic license')
                profile = {'id': 'synthetic', 'target': 'aarch64-unknown-linux-gnu'}
                info = {'kind': seatd.KIND, 'profile_id': profile['id'], 'target': profile['target'], 'source_commit': seatd.COMMIT, 'source_archive_sha256': seatd.SOURCE_SHA256, 'files': {str(path.relative_to(stage)): {'sha256': sha256(path), 'size': path.stat().st_size} for path in stage.rglob('*') if path.is_file()}, 'upstream_tests': [{'name': name, 'exit_code': 0} for name in ['linked_list', 'connection', 'poller']]}
                if mutation == 'payload':
                    (stage / 'seatd.aarch64').write_bytes(b'changed daemon')
                elif mutation == 'license':
                    (stage / 'licenses/seatd-MIT.txt').unlink()
                elif mutation == 'source':
                    info['source_commit'] = 'another source'
                elif mutation == 'tests':
                    info['upstream_tests'][1]['exit_code'] = 1
                elif mutation == 'duplicate-test':
                    info['upstream_tests'][1] = copy.deepcopy(info['upstream_tests'][0])
                elif mutation == 'extra':
                    (stage / 'unexpected').write_text('extra')
                (stage / 'build-info.json').write_text(json.dumps(info))
                with patch.object(seatd, 'REPO', root):
                    if mutation:
                        with self.assertRaises(ValueError):
                            seatd.validate(stage, profile)
                    else:
                        self.assertEqual(seatd.validate(stage, profile), (stage, info))
