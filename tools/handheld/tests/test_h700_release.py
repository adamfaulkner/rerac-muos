"""Regression checks for first-run extraction and the public artifact layout."""

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'packaging/portmaster'))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'crates/rc-engine/handheld'))
import client
import disc_install
import package_h700
import update_feed


class Screen:
    def show(self, message, percent):
        pass

    def cancelled(self):
        return False


class H700InstallTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.inbox = Path(scratch.name)
        self.iso = self.inbox / 'Owned game.ISO'
        self.iso.write_text('test image')
        self.destination = self.inbox / 'player/data/v1-scus-97199'
        self.log = tempfile.TemporaryFile()
        self.addCleanup(self.log.close)

    def fake_extractor(self, *, failure=False, game='rac1'):
        binary = self.inbox / 'fake-extractor'
        disc = {**disc_install.SUPPORTED_DISC, 'serial': 'SCUS_971.99', 'game': game, 'type': 'disc'}
        script = f"""#!{sys.executable}
import pathlib
import sys
print({json.dumps(disc)!r}, flush=True)
if '--out' in sys.argv:
    root = pathlib.Path(sys.argv[sys.argv.index('--out') + 1])
    root.mkdir()
    (root / 'toc.bin').write_text('synthetic')
    (root / 'extract-info.json').write_text({json.dumps({'data_format': 1, 'disc': 'SCUS_971.99', 'game': game})!r})
    if {failure!r}:
        sys.exit(40)
print('{{"type":"done"}}', flush=True)
"""
        binary.write_text(script)
        binary.chmod(0o755)
        return binary

    def install(self, binary, *, free=disc_install.MINIMUM_FREE):
        with patch.object(disc_install.shutil, 'disk_usage', return_value=SimpleNamespace(free=free)):
            return disc_install.install(binary, self.inbox, self.destination, Screen(), self.log)

    def test_install_then_relaunch_without_iso(self):
        binary = self.fake_extractor()
        self.assertEqual(self.install(binary), self.destination)
        self.assertTrue(disc_install.installed(self.destination))
        self.iso.unlink()
        self.assertEqual(self.install(binary), self.destination)
        self.assertEqual(list(self.destination.parent.glob('.extracting-*')), [])

    def test_missing_extra_and_linked_iso(self):
        extra = self.inbox / 'another.iso'
        extra.write_text('test')
        with self.assertRaisesRegex(disc_install.InstallError, 'one PS2 ISO'):
            disc_install.select_iso(self.inbox)
        extra.unlink()
        self.iso.unlink()
        with self.assertRaises(disc_install.InstallError):
            disc_install.select_iso(self.inbox)
        self.iso.symlink_to(self.inbox / 'elsewhere')
        with self.assertRaisesRegex(disc_install.InstallError, 'regular file'):
            disc_install.select_iso(self.inbox)

    def test_low_space_and_failed_extract_preserve_player_files(self):
        saves = self.inbox / 'player/memcard'
        saves.mkdir(parents=True)
        save = saves / 'save0.bin'
        save.write_text('keep')
        binary = self.fake_extractor(failure=True)
        with self.assertRaisesRegex(disc_install.InstallError, '5 GiB'):
            self.install(binary, free=1)
        with self.assertRaisesRegex(disc_install.InstallError, 'verification failed'):
            self.install(binary)
        self.assertFalse(self.destination.exists())
        self.assertEqual(save.read_text(), 'keep')
        self.assertTrue(self.iso.exists())

    def test_other_game_is_rejected(self):
        binary = self.fake_extractor(game='rac2')
        with self.assertRaisesRegex(disc_install.InstallError, 'Use the North American'):
            self.install(binary)
        self.assertFalse(self.destination.exists())

    def test_remove_only_owned_interrupted_stage(self):
        parent = self.destination.parent
        interrupted = parent / '.extracting-interrupted'
        unrelated = parent / '.extracting-other'
        interrupted.mkdir(parents=True)
        unrelated.mkdir()
        (interrupted / disc_install.STAGING_MARKER).write_bytes(disc_install.STAGING_CONTENT)
        self.install(self.fake_extractor())
        self.assertFalse(interrupted.exists())
        self.assertTrue(unrelated.is_dir())


class H700ProfileTest(unittest.TestCase):
    def test_public_profiles_use_separate_game_data_and_save_paths(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            profiles = {client.MUOS_PROFILE: root / 'sd2',
                        client.MUOS_RG40_ANDROMEDA_PROFILE: root / 'sd2-andromeda',
                        client.MUOS_ANDROMEDA_PROFILE: root / 'sd1'}
            with patch.object(client, 'PUBLIC_CARDS', profiles):
                for profile, card in profiles.items():
                    player = card / 'rerac/player'
                    data = player / client.PUBLIC_DATA
                    data.mkdir(parents=True)
                    game = {'dataset': str(data), 'level': 0}
                    args = ['--data-dir', str(data)]
                    self.assertEqual(client.validate_game(game, root, args, port_profile=profile, public=True), data)
                    self.assertEqual(client.play_environment(game, root, '2', profile, public=True)['RC_SAVE_DIR'],
                                     str(player / 'memcard'))
                with self.assertRaisesRegex(ValueError, 'approved directory'):
                    client.validate_game(game, root, args, port_profile=client.MUOS_PROFILE, public=True)

    def test_andromeda_uses_each_devices_virtual_controller_id(self):
        for profile, product in client.MUOS_ANDROMEDA_PRODUCTS.items():
            guid = f'060000006d750000{bytes.fromhex(product)[::-1].hex()}00006f730000'
            self.assertTrue(client.platform_environment(profile)['SDL_GAMECONTROLLERCONFIG'].startswith(guid + ','))


class H700PackageTest(unittest.TestCase):
    def test_refuses_unaccounted_inputs_and_excludes_the_install_tree(self):
        with tempfile.TemporaryDirectory() as directory:
            scratch = Path(directory)
            stage = scratch / 'stage'
            (stage / 'bin').mkdir(parents=True)
            (stage / 'licenses').mkdir()
            data = bytearray(64)
            data[:7] = b'\x7fELF\x02\x01\x01'
            data[16:20] = b'\x03\0\xb7\0'
            binaries = {}
            for name in package_h700.BINARY_DESTINATIONS:
                (stage / 'bin' / name).write_bytes(data)
                binaries[name] = package_h700.hexdigest(data)
            notices = {}
            for name in ('seatd-MIT.txt', 'meshoptimizer-MIT.txt', 'cargo-dependencies.json'):
                (stage / 'licenses' / name).write_bytes(b'{}')
                notices[name] = package_h700.hexdigest(b'{}')
            (stage / 'build.json').write_bytes(package_h700.json_bytes({
                'target': package_h700.TARGET, 'commit': '0' * 40, 'upstream_base': '1' * 40,
                'binaries': binaries, 'notices': notices,
            }))
            output = scratch / package_h700.NAME
            stray = stage / 'test.iso'
            stray.write_bytes(b'synthetic forbidden data')
            with self.assertRaisesRegex(ValueError, 'unexpected files'):
                package_h700.assemble(stage, output, '0.1.0-rc.1')
            self.assertFalse(output.exists())
            stray.unlink()
            package_h700.assemble(stage, output, '0.1.0-rc.1')
            with ZipFile(output) as archive:
                self.assertIn('ReRAC.sh', archive.namelist())
                metadata = json.loads(archive.read('rerac/port.json'))
                self.assertEqual((output.name, metadata['name']), ('rerac.zip', 'rerac.zip'))
                self.assertEqual(metadata['items'], ['ReRAC.sh', 'rerac'])
                self.assertEqual(metadata['attr']['title'], 'ReRAC')
                self.assertFalse(metadata['attr']['rtr'])
                self.assertEqual(metadata['attr']['runtime'], [package_h700.RUNTIME])
                self.assertFalse(any(name.endswith(('.iso', '.squashfs')) or '/memcard/' in name
                                     for name in archive.namelist()))


class H700FeedTest(unittest.TestCase):
    def test_catalog_uses_verified_release_bytes_and_preserves_listing_date(self):
        with tempfile.TemporaryDirectory() as directory:
            archive = Path(directory) / 'rerac.zip'
            metadata = {'name': archive.name, 'attr': {'reqs': [], 'runtime': [package_h700.RUNTIME]}}
            with ZipFile(archive, 'w') as package:
                package.writestr('rerac/port.json', json.dumps(metadata))
                package.writestr('rerac/package-info.json', '{"version": "0.1.1"}')

            data = archive.read_bytes()
            checksum = f'{hashlib.sha256(data).hexdigest()}  rerac.zip\n'
            catalog = update_feed.catalog_entry(archive, checksum, 'muos-0.1.1', '2026-12-20', '2026-12-13')
            entry = catalog['ports']['rerac.zip']
            self.assertEqual(entry['source']['md5'], hashlib.md5(data, usedforsecurity=False).hexdigest())
            self.assertEqual(entry['source']['size'], len(data))
            self.assertTrue(entry['source']['url'].endswith('/muos-0.1.1/rerac.zip'))
            self.assertEqual(entry['source']['date_added'], '2026-12-13')
            self.assertEqual(entry['source']['date_updated'], '2026-12-20')
            self.assertEqual(entry['attr']['runtime'], [package_h700.RUNTIME])
            self.assertEqual(entry['attr']['reqs'], ['muos', 'rg35xx-h|rg40xx-h'])

            with self.assertRaisesRegex(ValueError, 'does not match the published SHA256SUMS'):
                update_feed.catalog_entry(archive, '0' * 64 + '  rerac.zip\n', 'muos-0.1.1', '2026-12-20', None)
            with self.assertRaisesRegex(ValueError, 'package version matching the release tag'):
                update_feed.catalog_entry(archive, checksum, 'muos-0.2.0', '2026-12-20', None)
