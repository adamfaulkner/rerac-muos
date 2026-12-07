"""Exercise the actual Ports shell wrapper against a disposable muOS facade."""
from pathlib import Path
import os
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]


class PortExit(unittest.TestCase):
    def test_content_and_application_return_to_menu_after_success_or_panic(self):
        for board in ('rg40xx-h', 'rg35xx-h'):
            with self.subTest(board=board):
                self.exercise_return_actions(board)

    def exercise_return_actions(self, board):
        original = (ROOT / 'packaging/portmaster/ReRAC.sh').read_text()
        for entry, wanted in [('explore', 'explore'), ('app', 'appmenu'), ('history', 'history'), ('', 'explore')]:
            for status in (0, 101):
                with self.subTest(entry=entry, status=status), tempfile.TemporaryDirectory() as temp:
                    root = Path(temp)
                    action = root / 'act_go'
                    action.write_text(entry)
                    funcs = root / 'func.sh'
                    funcs.write_text('SETUP_APP() { echo app >"$ACTION"; }\n'
                                     'GET_VAR() { if [ "$1" = device ]; then echo "$BOARD"; else echo 180; fi; }\n'
                                     'DISPLAY_WRITE() { echo restored >>"$RESTORED"; }\n')
                    game = root / 'game.sh'
                    game.write_text('#!/bin/sh\ncat "$ACTION" >"$DURING"\nexit "$GAME_STATUS"\n')
                    source = original.replace('/opt/muos/script/var/func.sh', str(funcs))
                    source = source.replace('/tmp/act_go', str(root / 'legacy-action') if board == 'rg35xx-h' else str(action))
                    path = '/mnt/mmc/ports/rerac' if board == 'rg35xx-h' else '/mnt/sdcard/rerac/port'
                    source = source.replace(f'/usr/bin/python3 -B {path}/rerac_port.py', '/bin/sh ' + str(game))
                    source = source.replace(f'{path}/launch.log', str(root / 'launch.log'))
                    script = root / 'ReRAC.sh'; script.write_text(source)
                    env = {**os.environ, 'ACTION': str(action), 'BOARD': board, 'RESTORED': str(root / 'restored'),
                           'DURING': str(root / 'during'), 'GAME_STATUS': str(status)}
                    env.pop('ACT_GO', None)
                    if board == 'rg35xx-h':
                        env['ACT_GO'] = str(action)
                    result = subprocess.run(['/bin/sh', str(script)], env=env, capture_output=True, timeout=3)
                    self.assertEqual(result.returncode, status, result.stderr.decode())
                    # Action is safe before engine start, not only in an EXIT trap.
                    self.assertEqual((root / 'during').read_text().strip(), wanted)
                    self.assertEqual(action.read_text().strip(), wanted)
                    self.assertEqual((root / 'restored').read_text().strip(), 'restored')
