"""A replay must run the intact frozen binary/assets, not current source files."""

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from common import sha256
import render
import main as entry


class NativeReplayIntegrity(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.evidence = self.root / "work" / "handheld"
        self.stage = self.evidence / "original" / "candidate"
        self.stage.mkdir(parents=True)
        (self.stage / "rerac").write_bytes(b"synthetic executable")
        (self.stage / "assets").mkdir()
        (self.stage / "assets/shader.wgsl").write_text("synthetic shader")
        (self.stage.parent / "source.json").write_text(json.dumps({"source_sha256": {"crates/rc-engine/assets/shader.wgsl": sha256(self.stage / "assets/shader.wgsl")}}))
        (self.stage.parent / "profile.json").write_text("{}")
        self.info = {"kind": "native-storage-candidate", "source_sha256": sha256(self.stage.parent / "source.json"), "profile_sha256": sha256(self.stage.parent / "profile.json"), "files": {"rerac": sha256(self.stage / "rerac"), "assets/shader.wgsl": sha256(self.stage / "assets/shader.wgsl")}}
        self.save()
        self.context = patch.object(render, "REPO", self.root)
        self.context.start()
        self.addCleanup(self.context.stop)

    def save(self):
        (self.stage / "build-info.json").write_text(json.dumps(self.info))

    def test_fixture_reference_reuses_receipt_without_reading_data(self):
        reference = self.evidence / '20261020T185111Z-vertex-data-render-9a062a4543c8'
        reference.mkdir()
        (reference / 'result.json').write_text(json.dumps({'passed': True}))
        prior = {'kind': 'fixture-metadata-reuse', 'table_sha256': 'a' * 64, 'errors': [],
                 'full_verification_run': 'original-full-run',
                 'files': [{'path': 'levels/03/example', 'bytes': 10}], 'levels': list(range(19))}
        (reference / 'fixtures.json').write_text(json.dumps(prior))
        run = self.evidence / 'new-run'
        run.mkdir()
        args = SimpleNamespace(data_dir=str(self.root / 'missing-data'), fixture_reference=reference)
        with patch.object(entry, 'REPO', self.root):
            errors, _ = entry.fixtures(args, run)
        self.assertEqual(errors, [])
        new = json.loads((run / 'fixtures.json').read_text())
        self.assertFalse(new['data_rechecked'])
        self.assertFalse(new['all_bytes_verified'])
        self.assertEqual(new['full_verification_run'], 'original-full-run')
        self.assertEqual(render.fixture_provenance(reference / 'fixtures.json'), render.fixture_provenance(run / 'fixtures.json'))

    def test_automatic_success_cannot_override_rejected_visual_review(self):
        folder = self.stage.parent
        (folder / 'result.json').write_text(json.dumps({'passed': True}))
        (folder / 'visual-review.json').write_text(json.dumps({'accepted': False}))
        with self.assertRaisesRegex(ValueError, 'visually rejected'):
            render.compare(self.evidence / 'comparison', folder, folder)

    def test_missing_profiler_fails_before_source_freeze_or_build(self):
        (self.evidence / 'profile').mkdir()
        with patch.object(render.shutil, 'which', return_value=None), patch.object(render, 'freeze_source') as freeze, self.assertRaisesRegex(ValueError, 'container-local heaptrack'):
            render.native(self.evidence / 'profile', self.root, 1, profile_allocations=True)
        freeze.assert_not_called()

    def test_replay_resolves_the_original_source_and_exact_stage(self):
        replay = self.evidence / "replay"
        replay.mkdir()
        (replay / "source.json").write_text("current orchestration is not the product's original source")
        receipt = {"stage": str(self.stage), "manifest_sha256": sha256(self.stage / "build-info.json")}
        (replay / "candidate-origin.json").write_text(json.dumps(receipt))
        stage, _, source, _ = render.capture_stage(replay)
        self.assertEqual(stage, self.stage)
        self.assertEqual(source, self.stage.parent / "source.json")
        self.info["kind"] = "native-integer-vertex-data-candidate"
        self.save()
        with self.assertRaisesRegex(ValueError, "origin receipt"):
            render.capture_stage(replay)

    def test_changed_shader_cannot_be_relabelled_as_original_source(self):
        (self.stage / "assets/shader.wgsl").write_text("changed shader")
        with self.assertRaisesRegex(ValueError, "content changed"):
            render.native_stage(self.stage)
        self.info["files"]["assets/shader.wgsl"] = sha256(self.stage / "assets/shader.wgsl")
        self.save()
        with self.assertRaisesRegex(ValueError, "frozen source"):
            render.native_stage(self.stage)

    def test_missing_extra_and_symlink_files_fail(self):
        (self.stage / "extra").write_text("extra")
        with self.assertRaises(ValueError):
            render.native_stage(self.stage)
        (self.stage / "extra").unlink()
        (self.stage / "rerac").unlink()
        with self.assertRaises(ValueError):
            render.native_stage(self.stage)
        (self.stage / "rerac").symlink_to(self.stage / "assets/shader.wgsl")
        with self.assertRaises(ValueError):
            render.native_stage(self.stage)


class NativeRenderDispatch(unittest.TestCase):
    def test_capture_never_inherits_render_profiler_and_forwards_trim_policy(self):
        for enabled in (False, True):
            with self.subTest(enabled=enabled), tempfile.TemporaryDirectory() as temp:
                run = Path(temp)
                candidate = run / 'candidate'
                candidate.mkdir()
                environment = {'RC_RENDER_DIAG': '1', 'RC_DEFER_LATE_PIPELINE_TRIMS': '1',
                               'RERAC_NATIVE_SPATIAL_MOBY_PALETTE': '0'}
                if enabled:
                    environment['RERAC_NATIVE_DEFER_LATE_PIPELINE_TRIMS'] = '1'
                info = {'kind': 'native-integer-vertex-data-candidate', 'profile_sha256': 'fake'}
                with patch.dict('os.environ', environment, clear=True), \
                     patch.object(render, 'freeze_source'), \
                     patch.object(render, 'native_stage', return_value=(candidate, info, None, None)), \
                     patch.object(render, 'sha256', return_value='fake'), \
                     patch.object(render, 'run_logged', side_effect=RuntimeError('capture command built')) as launch:
                    with self.assertRaisesRegex(RuntimeError, 'capture command built'):
                        render.native(run, run, 15, candidate=candidate)
                child = launch.call_args.kwargs['env']
                self.assertEqual(child['RC_RENDER_DIAG'], '0')
                self.assertEqual(child['RC_SPATIAL_MOBY_PALETTE'], '0')
                self.assertEqual(child.get('RC_DEFER_LATE_PIPELINE_TRIMS'), '1' if enabled else None)
                receipt = json.loads((run / 'render-command.json').read_text())
                self.assertEqual(receipt['environment']['RC_RENDER_DIAG'], '0')

    def test_native_planet_policy_requires_valid_preset_masks(self):
        self.assertIsNone(render.native_planet_policy({}))
        self.assertEqual(render.native_planet_policy({'RERAC_NATIVE_TIE_PLANET_CAPS': '1',
            'RERAC_NATIVE_PLANET_POLICY': '1:260:256:128'}), '1:260:256:128')
        for value in ('2:0:0:0', '1:-1:0:0', '1:524288:0:0', '1:0:1:0', 'bad'):
            with self.assertRaises(ValueError):
                render.native_planet_policy({'RERAC_NATIVE_TIE_PLANET_CAPS': '1', 'RERAC_NATIVE_PLANET_POLICY': value})
        with self.assertRaises(ValueError):
            render.native_planet_policy({'RERAC_NATIVE_PLANET_POLICY': '1:0:0:0'})
        self.assertIsNone(render.native_planet_policy_error(None, ''))
        self.assertIsNone(render.native_planet_policy_error('1:0:0:0', 'planet performance policy: 1:0:0:0\n'))
        self.assertIsNotNone(render.native_planet_policy_error('1:0:0:0', 'planet performance policy: 1:0:0:00\n'))
        self.assertIsNotNone(render.native_planet_policy_error('1:0:0:0', ''))

    def test_old_frozen_binary_cannot_silently_ignore_lower_resolution(self):
        options = {'height':192, 'aa':'off', 'shadows':False, 'threads':1}
        log = 'display: initial window 640x480, game frame 640x480\ngraphics: GraphicsSettings { aa: Off, hud: Original }\nshadows: off (RC_SHADOWS)\n'
        self.assertTrue(render.check_quality(log, options))
        self.assertFalse(render.check_quality(log.replace('frame 640x480', 'frame 256x192'), options))

    def test_low_resolution_hud_capture_keeps_deterministic_clock(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(entry, 'require_container'), patch.object(entry, 'new_run', return_value=Path(temp)), patch.object(entry, 'load_profile', return_value={}), patch.object(entry, 'source_state', return_value={}), patch.object(entry, 'fixtures', return_value=([], Path(temp))), patch.object(entry.render, 'native', return_value=[]) as handler, contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(entry.main(['vertex-data-render', '--fixture-reference', '/synthetic', '--hud-demo', '--hud-text-demo', '--render-height', '192', '--disable-aa', '--disable-shadows', '--threads', '1']), 0)
            self.assertIsNone(handler.call_args.kwargs['performance'])
            self.assertTrue(handler.call_args.kwargs['hud_demo'])
            self.assertTrue(handler.call_args.kwargs['hud_text_demo'])
            self.assertEqual(handler.call_args.kwargs['quality'], {'height':192, 'aa':'off', 'shadows':False, 'threads':1})
        with patch.object(entry, 'new_run') as create, contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit):
                entry.main(['device-game', '--render-height', '192'])
            create.assert_not_called()

    def test_normal_clock_screening_rejects_conflicting_capture_or_profiler_before_work(self):
        for extra in [('--hud-demo',), ('--capture-frame', '240'), ('--profile-allocations',)]:
            with self.subTest(extra=extra), patch.object(entry, 'new_run') as create, contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit):
                    entry.main(['vertex-data-render', '--performance-seconds', '15', *extra])
                create.assert_not_called()

    def test_canonical_order_is_default_and_opt_out_is_explicit(self):
        for extra, stable, trace in [((), True, False), (("--stable-mask",), True, False), (("--no-stable-mask",), False, False), (("--trace-mask",), True, True), (("--sync-pipelines",), True, False), (("--profile-allocations",), True, False), (("--default-slab-nodes",), True, False), (("--software",), True, False), (("--software", "--software-runtime", "/synthetic"), True, False)]:
            with tempfile.TemporaryDirectory() as temp, self.subTest(extra=extra):
                with patch.object(entry, "require_container"), patch.object(entry, "new_run", return_value=Path(temp)), patch.object(entry, "load_profile", return_value={}), patch.object(entry, "source_state", return_value={}), patch.object(entry, "fixtures", return_value=([], Path(temp))), patch.object(entry.render, "native", return_value=[]) as handler, contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(entry.main(["storage-render", "--fixture-reference", "/synthetic", *extra]), 0)
                self.assertEqual(handler.call_args.kwargs['stable_mask'], stable)
                self.assertEqual(handler.call_args.kwargs['trace_mask'], trace)
                self.assertEqual(handler.call_args.kwargs['sync_pipelines'], '--sync-pipelines' in extra)
                self.assertEqual(handler.call_args.kwargs['profile_allocations'], '--profile-allocations' in extra)
                self.assertEqual(handler.call_args.kwargs['default_slab_nodes'], '--default-slab-nodes' in extra)
                self.assertEqual(handler.call_args.kwargs['software'], '--software' in extra)
                self.assertEqual(handler.call_args.kwargs['software_runtime'], Path('/synthetic') if '--software-runtime' in extra else None)

    def test_renderer_diagnostics_reject_other_lanes_before_work(self):
        for flag in ["--stable-mask", "--no-stable-mask", "--trace-mask", "--sync-pipelines", "--profile-allocations", "--default-slab-nodes", "--software"]:
            with self.subTest(flag=flag), patch.object(entry, "new_run") as create, contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as failure:
                    entry.main(["device-platform", flag])
                self.assertEqual(failure.exception.code, 2)
                create.assert_not_called()
