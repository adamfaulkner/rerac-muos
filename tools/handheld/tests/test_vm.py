"""VM provenance must fail before an altered boot or disk can be executed."""

import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import vm


class VMIntegrity(unittest.TestCase):
    def test_larger_memory_cannot_satisfy_default_capacity_or_feasibility(self):
        normal = {'meminfo': 'MemTotal: 970000 kB\nSwapTotal: 0 kB\n'}
        larger = {'meminfo': 'MemTotal: 2000000 kB\nSwapTotal: 0 kB\n'}
        self.assertFalse(vm.memory_contract(normal)['errors'])
        self.assertTrue(vm.memory_contract(larger)['errors'])
        diagnostic = vm.memory_contract(larger, 2048)
        self.assertFalse(diagnostic['errors'])
        self.assertTrue(diagnostic['diagnostic_only'])
        self.assertFalse(diagnostic['capacity_gate_eligible'])
        self.assertFalse(diagnostic['feasibility_passed'])
        self.assertTrue(vm.memory_contract(normal, 2048)['errors'])
        for swap in ['', 'SwapTotal: 1024 kB\n']:
            with self.subTest(swap=swap):
                self.assertTrue(vm.memory_contract({'meminfo': 'MemTotal: 970000 kB\n' + swap})['errors'])
        with self.assertRaises(ValueError):
            vm.memory_contract(normal, 1536)

    def fixture(self, temp):
        root = Path(temp) / 'work' / 'handheld' / 'synthetic-inputs'
        root.mkdir(parents=True)
        hashes = {}
        for name in ['linux', 'initrd.gz', 'package.deb', 'vm-modules.cpio.gz', 'muos-base.ext4']:
            data = ('synthetic: ' + name).encode()
            (root / name).write_bytes(data)
            hashes[name] = hashlib.sha256(data).hexdigest()
        profile = {'pins': {'runtime_rootfs': {'sha256': 'synthetic-userspace'}}}
        package = {'file': 'package.deb', 'sha256': hashes['package.deb'], 'url': 'synthetic'}
        record = {'kind': 'rerac-generic-arm-vm-inputs', 'runtime_pin': profile['pins']['runtime_rootfs'], 'modules': {'package': package, 'sha256': hashes['vm-modules.cpio.gz']}, 'base': {'file': 'muos-base.ext4', 'size': (root / 'muos-base.ext4').stat().st_size, 'sha256': hashes['muos-base.ext4']}}
        (root / 'vm-inputs.json').write_text(json.dumps(record))
        return root, profile, package, hashes

    def test_every_executed_input_and_disk_is_checked(self):
        for mutate in [None, 'linux', 'initrd.gz', 'package.deb', 'vm-modules.cpio.gz', 'muos-base.ext4', 'runtime-pin', 'base-name']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mutate=mutate):
                root, profile, package, hashes = self.fixture(temp)
                if mutate in hashes:
                    (root / mutate).write_bytes(b'changed')
                elif mutate == 'runtime-pin':
                    profile['pins']['runtime_rootfs'] = {'sha256': 'different-userspace'}
                elif mutate == 'base-name':
                    record = json.loads((root / 'vm-inputs.json').read_text())
                    record['base']['file'] = '../another-disk'
                    (root / 'vm-inputs.json').write_text(json.dumps(record))
                with patch.object(vm, 'REPO', Path(temp)), patch.object(vm, 'BOOT', {name: hashes[name] for name in ['linux', 'initrd.gz']}), patch.object(vm, 'MODULE_PACKAGE', package):
                    if mutate:
                        with self.assertRaises(ValueError):
                            vm.verify_inputs(root, profile)
                    else:
                        self.assertEqual(vm.verify_inputs(root, profile)[0], root)

    def test_matching_contents_cannot_be_redirected_through_a_link(self):
        for name in ['linux', 'initrd.gz', 'package.deb', 'vm-modules.cpio.gz', 'muos-base.ext4']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(name=name):
                root, profile, package, hashes = self.fixture(temp)
                original = root / name
                other = root / ('copy-' + name)
                original.rename(other)
                original.symlink_to(other)
                with patch.object(vm, 'REPO', Path(temp)), patch.object(vm, 'BOOT', {key: hashes[key] for key in ['linux', 'initrd.gz']}), patch.object(vm, 'MODULE_PACKAGE', package), self.assertRaises(ValueError):
                    vm.verify_inputs(root, profile)

    def test_formatter_package_pin_and_bytes_are_checked_when_present(self):
        for mutate in [None, 'metadata', 'bytes', 'symlink', 'missing']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mutate=mutate):
                root, profile, package, hashes = self.fixture(temp)
                data = b'synthetic formatter package'
                formatter = {'file': 'formatter.deb', 'sha256': hashlib.sha256(data).hexdigest(), 'size': len(data), 'url': 'synthetic'}
                record = json.loads((root / 'vm-inputs.json').read_text())
                record['fat_formatter'] = dict(formatter)
                path = root / formatter['file']
                path.write_bytes(data)
                if mutate == 'metadata':
                    record['fat_formatter']['url'] = 'another source'
                elif mutate == 'bytes':
                    path.write_bytes(b'changed')
                elif mutate == 'missing':
                    path.unlink()
                elif mutate == 'symlink':
                    path.rename(root / 'original-formatter')
                    path.symlink_to(root / 'original-formatter')
                (root / 'vm-inputs.json').write_text(json.dumps(record))
                with patch.object(vm, 'REPO', Path(temp)), patch.object(vm, 'BOOT', {key: hashes[key] for key in ['linux', 'initrd.gz']}), patch.object(vm, 'MODULE_PACKAGE', package), patch.object(vm, 'FAT_FORMATTER', formatter):
                    if mutate:
                        with self.assertRaises((ValueError, OSError)):
                            vm.verify_inputs(root, profile)
                    else:
                        self.assertEqual(vm.verify_inputs(root, profile)[0], root)
