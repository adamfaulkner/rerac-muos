"""ABI audits use symbol versions from the actual named dependency provider."""

from pathlib import Path
import json
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from elf import audit, find_library, missing_versions, parse, search_paths_allowed


class ElfContract(unittest.TestCase):
    def test_headers_dependencies_and_version_sections(self):
        info = parse("""  Machine: AArch64
  Data: 2's complement, little endian
      [Requesting program interpreter: /lib/ld-linux-aarch64.so.1]
 0x00000001 (NEEDED) Shared library: [libc.so.6]
Version definition section '.gnu.version_d' contains 1 entry:
  Name: GLIBC_2.38
Version needs section '.gnu.version_r' contains 1 entry:
  File: libc.so.6 Cnt: 2
  Name: GLIBC_2.17 Flags: none Version: 2
  Name: GLIBC_2.34 Flags: none Version: 3
""")
        self.assertEqual(info["machine"], "AArch64")
        self.assertEqual(info["needed"], ["libc.so.6"])
        self.assertEqual(info["required"], {"libc.so.6": ["GLIBC_2.17", "GLIBC_2.34"]})
        self.assertEqual(info["provided"], ["GLIBC_2.38"])

    def test_versions_from_another_provider_do_not_satisfy_dependency(self):
        consumer = {"required": {"libc.so.6": ["GLIBC_2.38"]}}
        providers = {"libc.so.6": {"provided": ["GLIBC_2.17"]}, "unrelated.so": {"provided": ["GLIBC_2.38"]}}
        self.assertTrue(missing_versions(consumer, providers))
        providers["libc.so.6"]["provided"].append("GLIBC_2.38")
        self.assertEqual(missing_versions(consumer, providers), [])

    def test_needed_versions_are_not_counted_as_provided_versions(self):
        info = parse("Version needs section '.gnu.version_r':\n File: libc.so.6\n Name: GLIBC_2.38\n")
        self.assertEqual(info["provided"], [])

    def test_library_name_cannot_escape_guest_library_directories(self):
        for name in ["../libc.so.6", "/absolute", "", ".."]:
            with self.assertRaises(ValueError):
                find_library({"entries": {}}, name, "/synthetic")

    def test_missing_library_is_failure(self):
        with self.assertRaises(ValueError):
            find_library({"entries": {}}, "missing.so", "/synthetic")

    def test_lab_runpath_exception_cannot_escape_its_private_library_directory(self):
        library = Path('/lab/software/lib/libLLVM.so')
        owned = library.parent
        self.assertFalse(search_paths_allowed(['$ORIGIN/../lib'], library))
        self.assertTrue(search_paths_allowed(['$ORIGIN/../lib'], library, owned))
        self.assertTrue(search_paths_allowed(['$ORIGIN/'], library, owned))
        for value in ['/usr/lib', '$ORIGIN/../../lib', '$ORIGIN/other', '$ORIGIN:', '${LIB}/lib', '']:
            with self.subTest(value=value):
                self.assertFalse(search_paths_allowed([value], library, owned))
        self.assertFalse(search_paths_allowed(['$ORIGIN'], Path('/outside/library.so'), owned))

    def test_private_provider_versions_and_explicit_dlopen_roots_are_both_audited(self):
        def elf(needed=(), required=None, provided=(), interpreter=False):
            text = "Machine: AArch64\nData: little endian\n"
            if interpreter:
                text += "[Requesting program interpreter: /lib/ld-linux-aarch64.so.1]\n"
            text += ''.join('Shared library: [' + name + ']\n' for name in needed)
            text += "Version definition section '.gnu.version_d':\n"
            text += ''.join('Name: ' + version + '\n' for version in provided)
            text += "Version needs section '.gnu.version_r':\n"
            for name, versions in (required or {}).items():
                text += 'File: ' + name + '\n' + ''.join('Name: ' + version + '\n' for version in versions)
            return text

        for private, bad_dynamic in [(False, False), (True, False), (True, True)]:
            with tempfile.TemporaryDirectory() as temp, self.subTest(private=private, bad_dynamic=bad_dynamic):
                root = Path(temp)
                runtime = root / 'runtime'
                (runtime / 'lib').mkdir(parents=True)
                files = {
                    root / 'app': elf(['libprovider.so'], {'libprovider.so': ['PROVIDER_2']}, interpreter=True),
                    runtime / 'lib/ld-linux-aarch64.so.1': elf(),
                    runtime / 'lib/libprovider.so': elf(provided=['PROVIDER_1']),
                    runtime / 'lib/libc.so.6': elf(provided=['GLIBC_2.17']),
                    root / 'private-provider.so': elf(provided=['PROVIDER_2']),
                    root / 'driver.so': elf(['libc.so.6'], {'libc.so.6': ['GLIBC_99.0' if bad_dynamic else 'GLIBC_2.17']}),
                }
                for path in files:
                    path.write_bytes(b'synthetic ELF fixture')
                index = {'entries': {str(path.relative_to(runtime)): {'kind': 'file'} for path in files if path.is_relative_to(runtime)}}
                overrides = {'libprovider.so': root / 'private-provider.so'} if private else {}
                with patch('elf.subprocess.run', side_effect=lambda argv, **_: SimpleNamespace(stdout=files[Path(argv[-1])], stderr='')):
                    errors = audit(root / 'app', index, root / 'closure', str(runtime), overrides=overrides, dynamic=[root / 'driver.so'])
                self.assertEqual(bool(errors), not private or bad_dynamic)
                closure = json.loads((root / 'closure/closure.json').read_text())
                self.assertIn(str(root / 'driver.so'), [row['path'] for row in closure['files']])
