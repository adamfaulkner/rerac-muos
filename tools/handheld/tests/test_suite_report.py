"""Regression checks for complete routes, bounded evidence and matched comparisons."""

import base64
import gzip
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from PIL import Image

from native_suite import renderer_audit
from presentation import receive_artifacts
from suite_report import AUDIO_XRUN, audit, compare, make_script, parse_script, post_measurement_xrun


class SuiteReportTests(unittest.TestCase):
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
        log = ('handheld suite measurement begin planet=1 scene=0\n'
               'GLES completed presents: 8/s;\nGLES completed presents: 25/s;\n'
               'handheld suite measurement end planet=1 scene=0\n')
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp)
            (run / 'performance.json').write_text(json.dumps(data))
            Image.new('RGB', (128 * 4, 96)).save(run / 'suite-visuals.ppm')
            Image.new('RGB', (128 * 3, 96)).save(run / 'suite-flashes.ppm')
            result = audit(run, run, 'lab:glitches:light:2:1+7', log, capture_size=(640, 480))
            self.assertEqual(result['visual_review'], [[1, 1]])
            self.assertEqual(result['scenes'][0]['egl_presents_per_second'], [25.0])
            self.assertEqual(result['engine_pid'], 97)
            self.assertTrue((run / 'suite-flashes.png').is_file())
            with self.assertRaisesRegex(ValueError, 'invalid suite readback'):
                audit(run, run, 'lab:glitches:light:2:1+7', log, capture_size=(320, 240))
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
               'egl_presents_per_second': [32]}
        baseline = {'schema': 1, 'mode': 'render', 'instrumentation': 'light', 'seconds': 6,
                    'levels': [1], 'workload': {'audio': True}, 'scenes': [row]}
        changed = {**baseline, 'scenes': [{**row, 'p95_ms': 35}]}
        self.assertTrue(compare(baseline, changed)['scenes'][0]['review_slowdown'])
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
