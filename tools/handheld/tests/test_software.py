"""The software lab cannot silently select physical or incomplete evidence."""

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import main as entry
import software
import surface
import probe
from software_vm import MemorySampler, memory_snapshot, allocator_environment


class SoftwareGuards(unittest.TestCase):
    def test_allocator_diagnostic_is_child_only_and_clears_ambient_tuning(self):
        original = {'MALLOC_ARENA_MAX': '99', 'MALLOC_MMAP_THRESHOLD_': '1', 'GLIBC_TUNABLES': 'glibc.malloc.arena_max=99', 'RC_LEVEL': '1'}
        self.assertEqual(allocator_environment(original), {'RC_LEVEL': '1'})
        self.assertEqual(allocator_environment(original, 2), {'RC_LEVEL': '1', 'MALLOC_ARENA_MAX': '2'})
        self.assertEqual(original['MALLOC_ARENA_MAX'], '99')
        for invalid in [0, 1, 3, '2', 2.0, True]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                allocator_environment(original, invalid)

    def test_allocator_diagnostic_rejects_non_game_before_staging(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.object(software, 'validate_candidate', return_value={'kind': probe.KIND}), self.assertRaises(ValueError):
                software.prepare(root, {}, root, malloc_arena_max=2)
            self.assertFalse((root / 'software').exists())

    def test_blocked_memory_read_does_not_block_deadline_owner(self):
        entered, release = threading.Event(), threading.Event()

        def blocked_snapshot():
            entered.set()
            release.wait(5)
            return {'pss_kib': 123}

        sampler = MemorySampler(0.01, blocked_snapshot)
        try:
            self.assertTrue(entered.wait(1))
            started = time.monotonic()
            self.assertIsNone(sampler.poll())
            sampler.close()
            self.assertLess(time.monotonic() - started, 0.5)
        finally:
            release.set()
            sampler.thread.join(1)
        self.assertFalse(sampler.thread.is_alive())

    def test_xsettings_warning_is_exact_and_does_not_hide_render_errors(self):
        warning = "2026-10-17T14:20:33.359610Z  WARN winit::platform_impl::linux::x11::xdisplay: error setting XSETTINGS; Xft options won't reload automatically"
        self.assertEqual(software.audit_client_log(warning, 'game'), ([], [warning]))
        for text in [warning.replace('WARN', 'ERROR'), warning.replace('winit::platform_impl::linux::x11::xdisplay', 'renderer'), warning + '\nshader validation error: actual failure', warning + ' and device lost']:
            with self.subTest(text=text):
                self.assertTrue(software.audit_client_log(text, 'game')[0])
        self.assertTrue(software.audit_client_log(warning, 'surface')[0])

    def test_overlay_cannot_be_requested_in_a_device_or_production_runtime_lane(self):
        for argv in [
            ['bridge-vm', '--software-candidate', 'synthetic'],
            ['device-surface', '--software-candidate', 'synthetic'],
            ['bridge-vm', '--software-candidate', 'synthetic', '--runtime-candidate', 'runtime'],
            ['bridge-vm', '--software-candidate', 'synthetic', '--runtime-image'],
            ['bridge-vm', '--software-candidate', 'synthetic', '--foreground'],
            ['bridge-vm', '--software-candidate', 'synthetic', '--crusty-loader'],
            ['bridge-vm', '--software-diagnostic-memory-mib', '2048'],
            ['bridge-vm', '--software-malloc-arena-max', '2'],
            ['device-surface', '--software-malloc-arena-max', '2'],
            ['bridge-vm', '--software-candidate', 'synthetic', '--seatd-candidate', 'seatd', '--software-malloc-arena-max', '3'],
            ['device-surface', '--software-diagnostic-memory-mib', '2048'],
            ['bridge-vm', '--software-candidate', 'synthetic', '--seatd-candidate', 'seatd', '--software-diagnostic-memory-mib', '1536'],
        ]:
            with self.subTest(argv=argv), patch.object(entry, 'new_run') as create, contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                entry.main(argv)
            create.assert_not_called()

    def test_old_surface_probe_is_rejected_before_staging_or_sdk_access(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with patch.object(software, 'validate_candidate', return_value={'kind': surface.KIND}), self.assertRaises(ValueError):
                software.prepare(root, {}, root)
            self.assertFalse((root / 'software').exists())

    def test_positive_marker_without_pixels_and_driver_report_is_not_acceptance(self):
        for renderer in ['Mali-G31', 'llvmpipe synthetic']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(renderer=renderer):
                root = Path(temp)
                (root / 'owned').mkdir()
                (root / 'owned/software-client.log').write_text(surface.MARKER)
                (root / 'owned/surface-report.json').write_text(json.dumps({'adapter': renderer}))
                (root / 'owned/software-client-exit.json').write_text(json.dumps({'exit_code': 0, 'forced': False}))
                self.assertTrue(software.check(root, 'surface'))

    def test_exact_libtest_success_summary_does_not_hide_real_failures(self):
        summary = 'test result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 85 filtered out; finished in 8.22s'
        adapter = 'integer vertex readback adapter: AdapterInfo { name: "llvmpipe synthetic", driver_info: "OpenGL ES 3.2 synthetic", backend: Gl }'
        for mode in ['good', 'zero-tests', 'failed-test', 'gpu-error']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                root = Path(temp)
                owned = root / 'owned'
                owned.mkdir()
                line = summary.replace('1 passed', '0 passed') if mode == 'zero-tests' else summary.replace('0 failed', '1 failed') if mode == 'failed-test' else summary
                text = adapter + '\n' + probe.MARKER + '\n' + line + '\n'
                if mode == 'gpu-error':
                    text += 'GPU readback failed: real error\n'
                (owned / 'software-client.log').write_text(text)
                (owned / 'software-client-exit.json').write_text(json.dumps({'exit_code': 0, 'forced': False, 'timed_out': False, 'stdout_eof': True}))
                (owned / 'server-command.json').write_text(json.dumps({'argv': ['wp_weston', '--shell=kiosk-shell.so']}))
                self.assertEqual(bool(software.check(root, 'words')), mode != 'good')

    def test_incomplete_game_fixtures_and_wrong_engine_graph_fail_before_staging(self):
        for mode in ['wrong-graph', 'missing-levels', 'bad-bytes', 'writable']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                root = Path(temp)
                info = {'kind': 'handheld-engine-candidate', 'features': [] if mode == 'wrong-graph' else ['rc-engine/vertex-data-textures']}
                inventory = {'levels': [1] if mode == 'missing-levels' else list(range(19)), 'errors': ['fixture bytes differ'] if mode == 'bad-bytes' else []}
                with patch.object(software, 'validate_candidate', return_value=info), patch.object(software, 'readonly_mount', return_value=mode != 'writable'), patch.object(software, 'fixture_inventory', return_value=inventory), self.assertRaises(ValueError):
                    software.prepare(root, {}, root)
                self.assertFalse((root / 'software').exists())

    def test_namespace_memory_uses_pss_for_shared_pages_and_keeps_hwm_distinct(self):
        with tempfile.TemporaryDirectory() as temp:
            proc = Path(temp)
            for pid, rss, pss, hwm in [(1, 100, 60, 200), (2, 80, 40, 120)]:
                root = proc / str(pid)
                root.mkdir()
                (root / 'status').write_text(f'Name:\tsynthetic\nVmRSS:\t{rss} kB\nVmHWM:\t{hwm} kB\nVmSwap:\t0 kB\nThreads:\t4\n')
                (root / 'smaps_rollup').write_text(f'Pss:\t{pss} kB\nPss_Anon:\t{pss - 10} kB\nPss_File:\t10 kB\n')
            (proc / 'meminfo').write_text('MemTotal: 1024000 kB\nMemAvailable: 200000 kB\nSwapTotal: 0 kB\n')
            (proc / '3').mkdir()  # A process that disappeared while sampling.
            snapshot = memory_snapshot(proc)
            self.assertEqual(snapshot['guest_meminfo_kib']['SwapTotal'], 0)
            self.assertEqual(snapshot['processes'][0]['threads'], 4)
            self.assertEqual(sum(row['rollup_kib']['Pss_Anon'] for row in snapshot['processes']), 80)
            self.assertEqual(snapshot['pss_kib'], 100)
            self.assertEqual(snapshot['rss_kib'], 180)
            self.assertEqual([row['hwm_kib'] for row in sorted(snapshot['processes'], key=lambda row: row['pid'])], [200, 120])
