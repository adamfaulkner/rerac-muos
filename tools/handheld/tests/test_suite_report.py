"""Regression checks for complete routes, bounded evidence and matched comparisons."""

import base64
from contextlib import redirect_stderr
import gzip
import hashlib
from io import StringIO
import json
from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

import native_suite
from common import REPO
from game_device import suite_request
from native_suite import renderer_audit
from presentation import receive_artifacts
from suite_report import AUDIO_XRUN, audit, compare, make_script, parse_script, post_measurement_xrun


class SuiteReportTests(unittest.TestCase):
    def test_runners_have_no_graphics_override_arguments(self):
        workflow = runpy.run_path(str(REPO / 'tools/handheld/workflow.py'))['main']
        for option in ('--height', '--threads', '--aa', '--shadows'):
            for entry, invocation in ((native_suite.main, ['render', option, '300']),
                                      (lambda _: workflow(), ['render', 'candidate', option, '300'])):
                with patch.object(sys, 'argv', ['runner', *invocation]), redirect_stderr(StringIO()) as error:
                    with self.assertRaises(SystemExit) as stopped:
                        entry(invocation)
                self.assertEqual(stopped.exception.code, 2)
                self.assertIn(f'unrecognized arguments: {option}', error.getvalue())

    def test_suite_request_uses_only_transport_fields_and_requested_instrumentation(self):
        request = suite_request({'seconds': 120, 'play_script': 'lab:render:full:6:5',
                                 'height': 300, 'threads': 4, 'shadows': True, 'audio': False,
                                 'terrain_lod1': False, 'async_pipelines': True}, 5)
        self.assertEqual(request, {'seconds': 120, 'play_script': 'lab:render:full:6:5',
                                  'height': 480, 'aa': 'off', 'threads': 1, 'shadows': False,
                                  'audio': True, 'tie_cap_planets': True,
                                  'cpu_diagnostics': True, 'whole_system_timings': True})

    def test_script_validates_workload(self):
        value = make_script('render', 'light', 6, [1, 7, 11])
        self.assertEqual(parse_script(value), ('render', 'light', 6, [1, 7, 11]))
        for invalid in ('lab:traverse:light:6:1+7', 'lab:train:full:6:1',
                        'lab:glitches:production:6:1', 'lab:render:light:1:1',
                        'lab:render:light:6:1+1', 'lab:render:light:6:19'):
            with self.subTest(script=invalid), self.assertRaises(ValueError):
                parse_script(invalid)

    def test_report_checks_every_level_and_preserves_flash_triplets(self):
        def scene(level, index, tile):
            return {
                'level': level, 'scene': index, 'scenes_on_level': 2, 'seconds': 2,
                'game_ticks': 114, 'game_hz': 57, 'updates': 60,
                'updates_per_second': 30, 'anchor': [level, index, 10],
                'p95_ms': 41, 'frame_intervals_ms': [2000 / 60] * 60,
                'visual': {'tile': tile, 'frames': 8, 'width': 640, 'height': 480,
                           'adjacent_rgb_delta': [0.01] * 7, 'review': tile == 1,
                           'triplet_tiles': [0, 1, 2] if tile == 1 else None},
            }

        data = {'schema': 1, 'kind': 'rerac-handheld-suite', 'pid': 97, 'levels': [1, 7],
                'scenes': [scene(level, index, group * 2 + index)
                           for group, level in enumerate([1, 7]) for index in range(2)]}
        log = ('Ports play preset: RC_WINDOW_SIZE=640x480, RC_GFX_ANTI_ALIASING=off, '
               'RC_SHADOWS=0, RC_AUDIO=1, RC_THREADS=1\n'
               'handheld suite measurement begin planet=1 scene=0\n'
               'GLES completed presents: 8/s;\nGLES completed presents: 25/s;\n'
               'handheld suite measurement end planet=1 scene=0\n')
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            (run / 'performance.json').write_text(json.dumps(data))
            Image.new('RGB', (128 * 4, 96)).save(run / 'suite-visuals.ppm')
            Image.new('RGB', (128 * 3, 96)).save(run / 'suite-flashes.ppm')
            result = audit(run, run, 'lab:glitches:light:2:1+7', log)
            self.assertEqual(result['visual_review'], [[1, 1]])
            self.assertEqual(result['scenes'][0]['egl_presents_per_second'], [25.0])
            self.assertEqual(result['engine_pid'], 97)
            self.assertEqual(result['workload']['aa'], 'off')
            self.assertTrue(result['workload']['audio'])
            self.assertTrue((run / 'suite-flashes.png').is_file())
            with self.assertRaisesRegex(ValueError, 'invalid suite readback'):
                audit(run, run, 'lab:glitches:light:2:1+7', log.replace('640x480', '320x240'))
            data['scenes'].pop()
            (run / 'performance.json').write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'every planned scene'):
                audit(run, run, 'lab:glitches:light:2:1+7', log)

    def test_native_gles_requires_hardware_and_rejects_errors_after_startup(self):
        probe = ("2026-11-23T20:14:13.304110Z \x1b[31mERROR\x1b[0m wgpu_hal::gles::egl: "
                 "EGL 'eglCreateContext' code 0x3009: dri2_create_context\n")
        device = ('INFO GL adapter: AMD Radeon RX 5700 XT; vendor 4098; device type Other\n'
                  'INFO GL renderer: OpenGL ES 3.2 Mesa 25.3.6; 0 storage buffers per shader stage\n')
        result = renderer_audit(probe + device)
        self.assertEqual(result['errors'], [])
        self.assertEqual(len(result['startup_probes']), 1)
        self.assertEqual(len(renderer_audit(probe + device + probe)['error_lines']), 1)
        self.assertTrue(renderer_audit(device + 'ERROR shader validation error')['errors'])
        self.assertTrue(renderer_audit(device.replace('AMD Radeon RX 5700 XT', 'llvmpipe'))['errors'])
        self.assertTrue(renderer_audit(device.replace('OpenGL ES 3.2', 'OpenGL 4.6'))['errors'])

    def test_comparison_rejects_mismatched_anchors_and_flags_slowdowns(self):
        row = {'level': 1, 'scene': 0, 'anchor': [1, 2, 3], 'p95_ms': 30, 'game_hz': 60,
               'egl_presents_per_second': [32], 'frame_intervals_ms': [20, 40, 25, 20]}
        baseline = {'schema': 1, 'mode': 'render', 'instrumentation': 'light', 'seconds': 6,
                    'levels': [1], 'workload': {'audio': True}, 'scenes': [row]}
        changed = {**baseline, 'scenes': [{**row, 'p95_ms': 35, 'frame_intervals_ms': [50, 20, 25, 20]}]}
        comparison = compare(baseline, changed)['scenes'][0]
        self.assertTrue(comparison['review_slowdown'])
        self.assertEqual(comparison['p25_fps_change'], -5)
        with self.assertRaisesRegex(ValueError, 'anchors differ'):
            compare(baseline, {**changed, 'scenes': [{**row, 'anchor': [2, 2, 3]}]})

    def test_training_xrun_matches_only_the_known_rodio_diagnostic(self):
        prefix = '2026-11-05T19:57:13.708945Z ERROR rodio::stream: audio stream error: '
        self.assertIsNotNone(AUDIO_XRUN.fullmatch(prefix + 'Buffer underrun/overrun occurred.'))
        self.assertIsNone(AUDIO_XRUN.fullmatch(prefix + 'Device is no longer available.'))

    def test_only_a_single_post_measurement_xrun_is_expected_after_clean_exit(self):
        begin = 'handheld suite measurement begin planet=7 scene=0'
        end = 'handheld suite measurement end planet=7 scene=0'
        xrun = '2026-11-24T06:02:34.867861Z ERROR rodio::stream: audio stream error: Buffer underrun/overrun occurred.'
        clean_exit = {'exit_code': 0, 'error': None, 'forced': False}
        complete = '\n'.join((begin, end, xrun))
        self.assertTrue(post_measurement_xrun(complete, [xrun], clean_exit))
        self.assertFalse(post_measurement_xrun('\n'.join((begin, xrun, end)), [xrun], clean_exit))
        self.assertFalse(post_measurement_xrun(complete + '\n' + begin, [xrun], clean_exit))
        self.assertFalse(post_measurement_xrun(complete, [xrun, 'ERROR shader'], clean_exit))
        self.assertFalse(post_measurement_xrun(complete, [xrun], {**clean_exit, 'exit_code': 1}))

    def test_large_diagnostic_log_transport_checks_original_bytes(self):
        data = b'diagnostic\n' * 500_000
        encoded = base64.b64encode(gzip.compress(data)).decode()
        result = {'returned': {'client.log': encoded}, 'encodings': {'client.log': 'gzip'},
                  'artifacts': {'client.log': {'sha256': hashlib.sha256(data).hexdigest(), 'size': len(data)}}}
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / 'device'
            receive_artifacts(output, result)
            self.assertEqual((output / 'client.log').read_bytes(), data)
            result['artifacts']['client.log']['size'] -= 1
            with self.assertRaisesRegex(ValueError, 'evidence bytes differ'):
                receive_artifacts(Path(tmp) / 'bad', result)
