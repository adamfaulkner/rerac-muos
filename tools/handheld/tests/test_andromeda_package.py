"""Regression checks for the offline Andromeda port package."""

import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'packaging/portmaster'))
import package_andromeda as port


class AndromedaPackage(unittest.TestCase):
    def test_packages_current_candidates_and_rejects_old_ones(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            engine, runtime, weston = root / 'engine', root / 'runtime', root / 'weston.squashfs'
            engine.mkdir()
            runtime.mkdir()
            files = {'rerac.aarch64': b'synthetic engine', 'build-info.json': b'{}'}
            for name, data in files.items():
                (engine / name).write_bytes(data)
                os.utime(engine / name, (0, 0))
            (engine / 'rerac.aarch64').chmod(0o755)
            (runtime / 'seatd.aarch64').write_bytes(b'synthetic seatd')
            (runtime / 'seatd.aarch64').chmod(0o755)
            (runtime / 'build-info.json').write_bytes(b'{}')
            (engine / 'gamedata').mkdir()
            (engine / 'gamedata/asset').write_bytes(b'local fixture that must stay out of the archive')
            weston.write_bytes(b'synthetic weston')
            engine_info = {'capabilities': [], 'features': list(port.ENGINE_FEATURES),
                           'optimization': {'pgo': {'mode': 'use'}}, 'files': {
                               'rerac.aarch64': {'sha256': port.sha256(engine / 'rerac.aarch64')},
                               'gamedata/asset': {},
                           }}
            runtime_info = {'capabilities': [port.FB_PACING_CAPABILITY, port.PROP_SIMPLIFY_CAPABILITY],
                            'prop_simplifier_variant': 'standard', 'files': {
                                'seatd.aarch64': {'sha256': port.sha256(runtime / 'seatd.aarch64')},
                            }}
            output = root / 'rerac.zip'
            abi = root / 'abi'
            abi.mkdir()
            receipt = {'candidate_manifest_sha256': 'wrong build', 'results': {}}
            (abi / 'ports-preset.json').write_text(json.dumps(receipt))
            expected = port.sha256(engine / 'build-info.json')
            (abi / 'abi-results.json').write_text(json.dumps({'candidate_manifest_sha256': expected, 'errors': []}))
            with patch.object(port, 'validate_candidate', return_value=engine_info), \
                    patch.object(port, 'validate_runtime', return_value=(runtime, runtime_info)), \
                    patch.object(port, 'WESTON_SHA256', port.sha256(weston)):
                with self.assertRaisesRegex(ValueError, 'Andromeda engine'):
                    port.write_package(engine, runtime, weston, output, abi)
                engine_info['capabilities'].append(port.ANDROMEDA_PORT_CAPABILITY)
                with self.assertRaisesRegex(ValueError, 'Andromeda runtime'):
                    port.write_package(engine, runtime, weston, output, abi)
                runtime_info['capabilities'].append(port.ANDROMEDA_PORT_CAPABILITY)
                with self.assertRaisesRegex(ValueError, 'exact engine'):
                    port.write_package(engine, runtime, weston, output, abi)
                self.assertFalse(output.exists())
                receipt['candidate_manifest_sha256'] = expected
                for card in ('sd1', 'sd2'):
                    log = abi / f'ports-{card}.log'
                    log.write_text('synthetic startup log')
                    receipt['results'][card] = {'passed': True, 'log_sha256': port.sha256(log)}
                (abi / 'ports-preset.json').write_text(json.dumps(receipt))
                port.write_package(engine, runtime, weston, output, abi)
                with self.assertRaises(FileExistsError):
                    port.write_package(engine, runtime, weston, output, abi)

            with ZipFile(output) as archive:
                self.assertEqual({name for name in archive.namelist() if '/gamedata/' in name},
                                 {'rerac/gamedata/README.txt'})
                self.assertTrue(archive.getinfo('ReRAC.sh').external_attr >> 16 & stat.S_IXUSR)
                install = json.loads(archive.read('rerac/installation.json'))
                self.assertEqual(install['controller'], '/mnt/mmc/ports/rerac/bridge/runtime/launch.py')
                request = install['request']
                self.assertEqual(request['platform_profile'], port.MUOS_ANDROMEDA_PROFILE)
                self.assertEqual(request['arguments'], ['--data-dir', '/mnt/mmc/ports/rerac/gamedata'])
                self.assertEqual(request['game'], {'dataset': request['arguments'][1], 'level': 0})
