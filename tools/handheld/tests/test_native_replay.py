"""Native replay keeps captured workload inputs and rejects unsafe guesses."""

import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
import native_replay
import render


class NativeReplay(unittest.TestCase):
    def test_native_fresh_index_override_preserves_explicit_off(self):
        self.assertIsNone(render.native_fresh_index_override({}))
        self.assertEqual(render.native_fresh_index_override({'RERAC_NATIVE_WORLD_INDEX_FRESH': '0'}), '0')
        self.assertEqual(render.native_fresh_index_override({'RERAC_NATIVE_WORLD_INDEX_FRESH': '1'}), '1')
        with self.assertRaises(ValueError):
            render.native_fresh_index_override({'RERAC_NATIVE_WORLD_INDEX_FRESH': 'auto'})

    def test_native_run_records_explicit_inputs_before_build(self):
        with tempfile.TemporaryDirectory() as temp:
            run = Path(temp)
            with patch.dict('os.environ', {'RERAC_NATIVE_AUDIO_WAV': '1', 'RERAC_NATIVE_NO_LIGHT': '0'}, clear=True), \
                 patch.object(render, 'freeze_source'), \
                 patch.object(render, 'build_native', return_value=['intentional stop']):
                self.assertEqual(render.native(run, run, 16), ['intentional stop'])
            receipt = json.loads((run / 'native-input-options.json').read_text())
            self.assertEqual(receipt, {'schema': 1, 'options': {
                'RERAC_NATIVE_AUDIO_WAV': '1', 'RERAC_NATIVE_NO_LIGHT': '0'}})

    def test_capture_covers_known_options_without_recording_unknown_environment(self):
        source = (Path(__file__).resolve().parents[1] / 'src/render.py').read_text()
        referenced = set(re.findall(r'RERAC_NATIVE_[A-Z0-9_]+', source))
        self.assertLessEqual(referenced, native_replay.NATIVE_OPTIONS)
        captured = native_replay.capture_options({'RERAC_NATIVE_AUDIO_WAV': '1',
            'RERAC_NATIVE_WORLD_INDEX_RELEVANT_KEYS': '0', 'RERAC_NATIVE_SECRET': 'private', 'OTHER': 'private'})
        self.assertEqual(captured, {'RERAC_NATIVE_AUDIO_WAV': '1', 'RERAC_NATIVE_WORLD_INDEX_RELEVANT_KEYS': '0'})

    def test_replay_preserves_inputs_and_replaces_only_named_overrides(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            run = root / 'work/handheld/run'
            run.mkdir(parents=True)
            (run / 'request.json').write_text(json.dumps({'argv': ['vertex-data-render', '--level', '16', '--candidate', 'old']}))
            options = {'RERAC_NATIVE_AUDIO_WAV': '1', 'RERAC_NATIVE_WORLD_INDEX_RELEVANT_KEYS': '0',
                       'RERAC_NATIVE_PLAY_SCRIPT': '300-374:rstick 0.35 0'}
            (run / 'native-input-options.json').write_text(json.dumps({'schema': 1, 'options': options}))
            with patch.object(native_replay, 'REPO', root):
                argv, actual, env = native_replay.prepare(run, 'new',
                    set_options={'RERAC_NATIVE_FIXED_PROP_U16_INDICES': '1'},
                    unset_options=['RERAC_NATIVE_AUDIO_WAV'],
                    inherited={'RERAC_NATIVE_NO_LIGHT': '1', 'OTHER': 'kept'})
                self.assertEqual(argv, ['vertex-data-render', '--level', '16', '--candidate', 'new'])
                self.assertEqual(actual, {'RERAC_NATIVE_WORLD_INDEX_RELEVANT_KEYS': '0',
                    'RERAC_NATIVE_PLAY_SCRIPT': options['RERAC_NATIVE_PLAY_SCRIPT'], 'RERAC_NATIVE_FIXED_PROP_U16_INDICES': '1'})
                self.assertEqual(env, {**actual, 'OTHER': 'kept'})
                (run / 'request.json').write_text(json.dumps({'argv': [
                    'vertex-data-render', '--level', '16', '--performance-seconds', '15', '--candidate', 'old']}))
                visual, _, _ = native_replay.prepare(run, 'new', capture_frame=1020)
                self.assertEqual(visual, ['vertex-data-render', '--level', '16', '--capture-frame', '1020', '--candidate', 'new'])
                (run / 'request.json').write_text(json.dumps({'argv': [
                    'vertex-data-render', '--level', '16', '--capture-frame', '900', '--candidate', 'old']}))
                timed, timed_options, _ = native_replay.prepare(run, 'new', seconds=45)
                self.assertEqual(timed, ['vertex-data-render', '--level', '16', '--performance-seconds', '45', '--candidate', 'new'])
                self.assertEqual(timed_options, options)
                (run / 'request.json').write_text(json.dumps({'argv': timed}))
                retimed, _, _ = native_replay.prepare(run, 'new', seconds=10)
                self.assertEqual(retimed[-4:], ['--performance-seconds', '10', '--candidate', 'new'])
                with self.assertRaises(ValueError):
                    native_replay.prepare(run, 'new', capture_frame=900, seconds=45)
                for seconds in (9, 1801, True):
                    with self.assertRaises(ValueError):
                        native_replay.prepare(run, 'new', seconds=seconds)
                fresh, actual, _ = native_replay.prepare(run, None, capture_frame=1020,
                    set_options={'RERAC_NATIVE_FIXED_PROP_U16_INDICES': '1'})
                self.assertEqual(fresh, ['vertex-data-render', '--level', '16', '--capture-frame', '1020'])
                self.assertEqual(actual, {**options, 'RERAC_NATIVE_FIXED_PROP_U16_INDICES': '1'})
                resized, _, _ = native_replay.prepare(run, 'new', capture_frame=1020, height=160)
                self.assertEqual(resized, ['vertex-data-render', '--level', '16', '--capture-frame', '1020', '--render-height', '160', '--candidate', 'new'])
                (run / 'request.json').write_text(json.dumps({'argv': [
                    'vertex-data-render', '--level', '16', '--render-height', '192', '--candidate', 'old']}))
                resized, _, _ = native_replay.prepare(run, 'new', height=160)
                self.assertEqual(resized, ['vertex-data-render', '--level', '16', '--render-height', '160', '--candidate', 'new'])
                changed_level, _, _ = native_replay.prepare(run, 'new', level=10)
                self.assertEqual(changed_level, ['vertex-data-render', '--level', '10', '--render-height', '192', '--candidate', 'new'])
                (run / 'request.json').write_text(json.dumps({'argv': [
                    'vertex-data-render', '--level', '17', '--world-lods', 'cached', '--candidate', 'old']}))
                profile, _, _ = native_replay.prepare(run, 'new', profile_world_lods=True)
                self.assertEqual(profile, ['vertex-data-render', '--level', '17', '--candidate', 'new'])
                with self.assertRaises(ValueError):
                    native_replay.prepare(run, 'new', level=19)
                with self.assertRaises(ValueError):
                    native_replay.prepare(run, 'new', height=161)
                with self.assertRaises(ValueError):
                    native_replay.prepare(run, 'new', capture_frame=3001)
                with self.assertRaises(ValueError):
                    native_replay.prepare(run, 'new', set_options={'RERAC_NATIVE_UNKNOWN': '1'})
                with self.assertRaises(ValueError):
                    native_replay.prepare(run, 'new', set_options={'RERAC_NATIVE_AUDIO_WAV': '1'}, unset_options=['RERAC_NATIVE_AUDIO_WAV'])
                with self.assertRaises(ValueError):
                    native_replay.prepare(run, 'new', set_options={'RERAC_NATIVE_PLAY_SCRIPT': 'bad\nscript'})
                with self.assertRaises(ValueError):
                    native_replay.prepare(run, 'new', set_options={'RERAC_NATIVE_AUDIO_WAV': '/tmp/audio.wav'})
                (run / 'native-input-options.json').unlink()
                with self.assertRaisesRegex(ValueError, 'no native input receipt'):
                    native_replay.prepare(run, 'new')


if __name__ == '__main__':
    unittest.main()
