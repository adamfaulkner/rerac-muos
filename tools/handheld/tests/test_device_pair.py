"""Predecided device comparisons chain only after their existing ON gate."""

import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import device_pair


class DevicePair(unittest.TestCase):
    def test_pair_reuses_candidates_and_stops_without_activation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            game, runtime = root / 'game', root / 'runtime'
            game.mkdir()
            runtime.mkdir()
            (root / 'request.json').write_text(json.dumps({'argv': [
                'device-game', '--candidate', 'old-game', '--runtime-candidate', 'old-runtime',
                '--level', '16', '--performance-seconds', '30',
            ]}))
            (root / 'performance-result.json').write_text(json.dumps({'requested': {
                'seconds': 30, 'height': 192, 'aa': 'off', 'shadows': False,
                'threads': 1, 'audio': True, 'audio_async': True, 'tie_cap_200': True,
            }}))
            on = root / 'on'
            (on / 'device').mkdir(parents=True)
            log = on / 'device/client.log'
            log.write_text('ready\n')
            off = root / 'off'
            with patch.object(device_pair, 'run_harness', return_value=on) as run:
                with self.assertRaisesRegex(RuntimeError, 'OFF not started'):
                    device_pair.run_pair(root, game, runtime, 'kalebo_selective_prop_cap', 'active')
                self.assertEqual(run.call_count, 1)
            log.write_text('active\n')
            with patch.object(device_pair, 'run_harness', side_effect=[on, off]) as run:
                self.assertEqual(device_pair.run_pair(root, game, runtime,
                    'kalebo_selective_prop_cap', 'active'), (on, off))
                on_args, on_env = run.call_args_list[0].args
                off_args, off_env = run.call_args_list[1].args
                self.assertEqual(on_args, off_args)
                self.assertEqual(on_args[on_args.index('--candidate') + 1], str(game))
                self.assertEqual(on_args[on_args.index('--runtime-candidate') + 1], str(runtime))
                changed = {key for key in on_env.keys() | off_env.keys() if on_env.get(key) != off_env.get(key)}
                self.assertEqual(changed, {'RERAC_HANDHELD_KALEBO_SELECTIVE_PROP_CAP'})
                self.assertEqual(on_env['RERAC_HANDHELD_KALEBO_SELECTIVE_PROP_CAP'], '1')
                self.assertEqual(off_env['RERAC_HANDHELD_KALEBO_SELECTIVE_PROP_CAP'], '0')
                self.assertEqual(on_env['RERAC_HANDHELD_AUDIO'], '1')
                self.assertEqual(off_env['RERAC_HANDHELD_AUDIO_ASYNC'], '1')
                self.assertEqual(on_env['RERAC_HANDHELD_TIE_CAP_200'], '1')
                self.assertEqual(off_env['RERAC_HANDHELD_TIE_CAP_200'], '1')
            with patch.object(device_pair, 'run_harness', side_effect=[on, off]) as run:
                device_pair.run_pair(root, game, runtime, 'tie_cap_120', 'active',
                                     level=11, opposite='tie_cap_200')
                on_args, on_env = run.call_args_list[0].args
                off_args, off_env = run.call_args_list[1].args
                self.assertEqual(on_args, off_args)
                self.assertEqual((on_env['RERAC_HANDHELD_TIE_CAP_120'], on_env['RERAC_HANDHELD_TIE_CAP_200']), ('1', '0'))
                self.assertEqual((off_env['RERAC_HANDHELD_TIE_CAP_120'], off_env['RERAC_HANDHELD_TIE_CAP_200']), ('0', '1'))
            with self.assertRaises(ValueError):
                device_pair.run_pair(root, game, runtime, 'kalebo_selective_prop_cap', ' ', enable=[])
            with self.assertRaises(ValueError):
                device_pair.run_pair(root, game, runtime, 'kalebo_selective_prop_cap', 'active',
                                     enable=['kalebo_selective_prop_cap'])
