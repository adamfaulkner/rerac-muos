"""Reject incomplete routing evidence; a logical stream is not speaker output."""

import copy
import unittest

import audio_route


class AudioRouteReport(unittest.TestCase):
    def report(self):
        private = {'XDG_RUNTIME_DIR': '/mnt/sdcard/rerac/lab/runs/example/scratch/runtime'}
        pcm = {'open_result': 0, 'close_result': 0, 'error': None,
               'loaded_libraries': ['/usr/lib/libasound.so.2.0.0',
                                    '/usr/lib/alsa-lib/libasound_module_pcm_pipewire.so',
                                    '/usr/lib/libpipewire-0.3.so.0']}
        owner = {'pid': 17, 'start': '1000', 'argv': ['/usr/bin/pipewire']}
        return {'schema': 1, 'kind': 'rerac-stock-audio-routing', 'cases': [
            {'case': 'private-xdg', 'environment': private, 'exit_code': 0,
             'pcm': {'open_result': -112, 'close_result': None, 'error': 'No route to service'}},
            {'case': 'pipewire-runtime', 'environment': {**private, 'PIPEWIRE_RUNTIME_DIR': '/run'},
             'exit_code': 0, 'pcm': pcm}], 'owner_before': owner,
            'owner_after': copy.deepcopy(owner), 'hw_params_before': 'original hardware format',
            'hw_params_after': 'original hardware format', 'config_before': 'unchanged config hash',
            'config_after': 'unchanged config hash', 'samples_written': 0}

    def test_negative_discovery_control_does_not_hide_successful_adapted_connection(self):
        report = self.report()
        self.assertEqual(audio_route.check_report(report), [])
        # A platform where private discovery already works is also accepted;
        # the caller must inspect this result before deciding an override is needed.
        report['cases'][0]['pcm'] = copy.deepcopy(report['cases'][1]['pcm'])
        self.assertEqual(audio_route.check_report(report), [])

    def test_missing_stream_close_libraries_or_preservation_cannot_pass(self):
        for mode in ['case', 'open', 'close', 'bool-success', 'library', 'directory',
                     'foreign-env', 'owner', 'params', 'config', 'samples']:
            with self.subTest(mode=mode):
                report = self.report()
                adapted = report['cases'][1]
                if mode == 'case':
                    report['cases'].pop()
                elif mode == 'open':
                    adapted['pcm']['open_result'] = -16
                elif mode == 'close':
                    adapted['pcm']['close_result'] = None
                elif mode == 'bool-success':
                    adapted['pcm']['open_result'] = False
                elif mode == 'library':
                    adapted['pcm']['loaded_libraries'] = ['/usr/lib/libasound.so.2.0.0']
                elif mode == 'directory':
                    adapted['environment']['PIPEWIRE_RUNTIME_DIR'] = '/foreign-service'
                elif mode == 'foreign-env':
                    adapted['environment']['ALSA_CONFIG_PATH'] = '/different-config'
                elif mode == 'owner':
                    report['owner_after']['start'] = '2000'
                elif mode == 'params':
                    report['hw_params_after'] = 'different hardware format'
                elif mode == 'config':
                    report['config_after'] = 'changed'
                else:
                    report['samples_written'] = 800
                self.assertTrue(audio_route.check_report(report))
