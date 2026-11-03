"""Client environment guards; actual ARM loader execution is the VM lane."""

import os
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / 'crates/rc-engine/handheld'))
import client


class ClientEnvironment(unittest.TestCase):
    def test_muos_mapping_resolves_to_firmware_linux_codes_in_gilrs_order(self):
        # Distilled hardware contract: the firmware's first three SDL buttons
        # are ESC/volume keys; gilrs puts them after the actual BTN_* codes.
        # Comparing Linux codes catches an incorrectly copied SDL index row.
        buttons = [*range(304, 317), 354, 1, 114, 115]
        axes = [2, 3, 4, 5, 16, 17]
        row = client.platform_environment(client.MUOS_PROFILE)['SDL_GAMECONTROLLERCONFIG']
        guid, name, *fields = row.rstrip(',').split(',')
        self.assertEqual(guid, '19000000010000000100000000010000')
        self.assertEqual(name, 'muOS-Keys')
        mapping = dict(field.split(':', 1) for field in fields)
        expected_buttons = {'a': 304, 'b': 305, 'x': 307, 'y': 306,
                            'leftshoulder': 308, 'rightshoulder': 309,
                            'lefttrigger': 314, 'righttrigger': 315,
                            'guide': 312, 'start': 311, 'back': 310,
                            'leftstick': 313, 'rightstick': 316}
        for key, code in expected_buttons.items():
            self.assertEqual(buttons[int(mapping[key][1:])], code, key)
        for key, code in {'leftx': 2, 'lefty': 3, 'rightx': 4, 'righty': 5}.items():
            self.assertEqual(axes[int(mapping[key][1:])], code, key)
        self.assertEqual({key: mapping[key] for key in ['dpup', 'dpleft', 'dpright', 'dpdown']},
                         {'dpup': 'h0.1', 'dpleft': 'h0.8', 'dpright': 'h0.2', 'dpdown': 'h0.4'})
        self.assertNotIn('volumeup', mapping)
        self.assertNotIn('volumedown', mapping)
        self.assertEqual(mapping['platform'], 'Linux')

    def test_board_mapping_is_explicit_and_does_not_import_user_overrides(self):
        with tempfile.TemporaryDirectory() as temp:
            bundle, egl, sdl, _ = self.fixture(Path(temp))
            with patch.dict(os.environ, {'SDL_GAMECONTROLLERCONFIG': 'foreign mapping', 'PIPEWIRE_RUNTIME_DIR': '/foreign-audio', 'PIPEWIRE_REMOTE': 'foreign', 'ALSA_CONFIG_PATH': '/foreign.conf', 'PULSE_SERVER': 'foreign'}, clear=True):
                ordinary = client.environment(bundle, ':0', egl, sdl)
                adapted = client.environment(bundle, ':0', egl, sdl, platform_profile=client.MUOS_PROFILE)
            self.assertNotIn('SDL_GAMECONTROLLERCONFIG', ordinary)
            self.assertNotIn('PIPEWIRE_RUNTIME_DIR', ordinary)
            self.assertEqual(adapted['SDL_GAMECONTROLLERCONFIG'], client.MUOS_GILRS_MAPPING)
            self.assertEqual(adapted['PIPEWIRE_RUNTIME_DIR'], '/run')
            for key in ['PIPEWIRE_REMOTE', 'ALSA_CONFIG_PATH', 'PULSE_SERVER']:
                self.assertNotIn(key, ordinary)
                self.assertNotIn(key, adapted)
            with self.assertRaises(ValueError):
                client.environment(bundle, ':0', egl, sdl, platform_profile='unverified-board')

    def game_fixture(self, root):
        identifier = 'a' * 64
        dataset = root / 'datasets' / ('sha256-' + identifier)
        dataset.mkdir(parents=True)
        receipt = dataset / 'dataset.json'
        receipt.write_text(json.dumps({'kind': 'rerac-immutable-device-dataset', 'dataset_id': identifier, 'device_path': str(dataset)}))
        game = {'dataset': str(dataset), 'dataset_id': identifier, 'receipt_sha256': hashlib.sha256(receipt.read_bytes()).hexdigest(), 'level': 1}
        return game, dataset, ['--data-dir', str(dataset)]

    def test_game_capture_rejects_arbitrary_environment_paths_and_output_reuse(self):
        for mode in ['extra-env', 'foreign-dataset', 'level-bool', 'level-range', 'arguments', 'receipt-format', 'capture-exists', 'capture-link']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                root = Path(temp)
                game, dataset, arguments = self.game_fixture(root)
                with patch.object(client, 'DATASETS', dataset.parent):
                    self.assertEqual(client.validate_game(game, root, arguments), dataset)
                    if mode == 'extra-env':
                        game['RC_SAVE_DIR'] = '/user-card'
                    elif mode == 'foreign-dataset':
                        game['dataset'] = str(root)
                    elif mode == 'level-bool':
                        game['level'] = True
                    elif mode == 'level-range':
                        game['level'] = 19
                    elif mode == 'arguments':
                        arguments += ['--foreign']
                    elif mode == 'receipt-format':
                        game['receipt_sha256'] = 'invalid'
                    elif mode == 'capture-exists':
                        (root / 'frame.png').write_bytes(b'preserve capture')
                    else:
                        (root / 'frame.png').symlink_to(root / 'nonexistent')
                    with self.assertRaises(ValueError):
                        client.validate_game(game, root, arguments)

    def test_game_capture_does_not_reread_dataset_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            game, dataset, arguments = self.game_fixture(root)
            (dataset / 'dataset.json').unlink()
            with patch.object(client, 'DATASETS', dataset.parent):
                self.assertEqual(client.validate_game(game, root, arguments), dataset)

    def test_game_mount_requires_the_actual_owned_worker_before_any_mount(self):
        with patch.object(client.namespaces, 'require_worker', side_effect=RuntimeError('foreign scope')), patch.object(client.namespaces, 'Linux') as linux, self.assertRaises(RuntimeError):
            client.mount_game({}, Path('/unused'), [], {})
        linux.assert_not_called()

    def test_performance_uses_normal_clock_and_keeps_storage_isolated(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            game,dataset,arguments = self.game_fixture(root)
            game['performance'] = {'seconds':45,'height':300,'aa':'off','shadows':False,'threads':3}
            with patch.object(client, 'DATASETS', dataset.parent):
                client.validate_game(game,root,arguments)
                env=client.game_environment(game,root)
                self.assertNotIn('RC_SCREENSHOT_FRAME',env)
                self.assertNotIn('RC_DETERMINISTIC',env)
                self.assertEqual(env['RC_PERF_SECONDS'],'45')
                self.assertEqual(env['RC_RESOLUTION'],'300')
                self.assertEqual(env['WGPU_GLES_TIMINGS'],'1')
                self.assertNotIn('RC_MOBY_METAL', env)
                self.assertTrue(all(env[k]=='0' for k in ['RC_AUDIO','RC_SETTINGS_FILE','RC_SAVE_DIR','RC_CACHE']))
                (root/'performance.json').write_text('preserve existing measurement')
                with self.assertRaises(ValueError):client.validate_game(game,root,arguments)
            original=game['performance']
            client.validate_performance({**original, 'height':192})
            client.validate_performance({**original, 'height':160})
            game['performance'] = {**original, 'cpu_diagnostics': True, 'disable_water': True, 'disable_moby_metal': True, 'direct_present': True, 'whole_system_timings': True, 'minimal_detail': True, 'terrain_lod1': True, 'omit_shrubs': True}
            client.validate_performance(game['performance'])
            diagnostics = client.game_environment(game, root)
            self.assertEqual(diagnostics['RC_CPU_DIAGNOSTICS'], '1')
            self.assertEqual(diagnostics['WGPU_GLES_COMMAND_TIMINGS'], '1')
            self.assertEqual(diagnostics['RC_WATER'], '0')
            self.assertEqual(diagnostics['RC_MOBY_METAL'], '0')
            self.assertEqual(diagnostics['RC_DIRECT_PRESENT'], '1')
            self.assertEqual(diagnostics['RC_HANDHELD_MINIMAL_DETAIL'], '1')
            self.assertEqual(diagnostics['RC_TFRAG_FIXED_LOD1'], '1')
            self.assertEqual(diagnostics['RC_NO_SHRUBS'], '1')
            self.assertEqual(diagnostics['RC_WHOLE_SYSTEM_TIMINGS'], '1')
            for key,value in [('seconds',True),('seconds',9),('seconds',1801),('height',True),('height',1),('height',128),('aa','foreign'),('shadows',1),('threads',True),('threads',9),('cpu_diagnostics',1),('disable_water',1),('disable_moby_metal',1),('direct_present',1),('whole_system_timings',1),('minimal_detail',1),('terrain_lod1',1),('omit_shrubs',1),('RC_SAVE_DIR','/user-card')]:
                with self.subTest(key=key,value=value),self.assertRaises(ValueError):
                    client.validate_performance({**original,key:value})

    def fixture(self, root):
        bundle = root / 'runtime'
        crusty = bundle / 'lib_aarch64/graphics/crusty_x11egl/libcrusty.so'
        crusty.parent.mkdir(parents=True)
        crusty.write_bytes(b'synthetic pinned client library')
        for name in ['share/X11/locale/compose.dir', 'share/X11/locale/en_US.UTF-8/Compose']:
            path = bundle / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'synthetic pinned Compose data')
        egl, sdl = root / 'libMali.so', root / 'libSDL2.so'
        egl.write_bytes(b'synthetic OS driver')
        sdl.write_bytes(b'synthetic OS SDL')
        return bundle, egl, sdl, crusty

    def test_only_client_gets_crusty_and_mesa_or_user_overrides_are_removed(self):
        with tempfile.TemporaryDirectory() as temp:
            bundle, egl, sdl, crusty = self.fixture(Path(temp))
            with patch.dict(os.environ, {'LD_PRELOAD': '/foreign.so', 'LD_LIBRARY_PATH': '/foreign', 'DISPLAY': ':user', 'WAYLAND_DISPLAY': 'user', 'WAYLAND_SOCKET': '42', 'WGPU_BACKEND': 'vulkan', 'MESA_GLES_VERSION_OVERRIDE': '9.9', 'SDL_VIDEODRIVER': 'x11', 'SDL_ASSERT': 'always_ignore', 'LIBGL_ALWAYS_SOFTWARE': '1', 'GALLIUM_DRIVER': 'llvmpipe', 'CRUSTY_EGLVER': 'fake', 'RC_SAVE_DIR': '/real-card'}, clear=True):
                env = client.environment(bundle, ':2', egl, sdl, sdl_settings={'SDL_ROTATION': '0', 'SDL_BLITTER_DISABLED': '1'})
            self.assertEqual(env['LD_PRELOAD'], str(crusty))
            self.assertEqual(env['DISPLAY'], ':2')
            self.assertNotIn('WAYLAND_DISPLAY', env)
            self.assertNotIn('WAYLAND_SOCKET', env)
            self.assertEqual(env['CRUSTY_WLDISP'], 'wayland-rerac')
            self.assertEqual(env['LC_ALL'], 'C.UTF-8')
            self.assertEqual(env['XLOCALEDIR'], '/tmp/share/X11/locale')
            self.assertEqual(env['CRUSTY_LIBEGL'], str(egl))
            self.assertEqual(env['CRUSTY_LIBSDL'], str(sdl))
            self.assertEqual(env['WGPU_BACKEND'], 'gl')
            self.assertEqual(env['TMPDIR'], '/tmp/rr-scratch')
            self.assertEqual(env['SDL_ROTATION'], '0')
            for key in ['RC_SETTINGS_FILE', 'RC_SAVE_DIR', 'RC_CACHE']:
                self.assertEqual(env[key], '0')
            for key in ['SDL_VIDEODRIVER', 'SDL_ASSERT', 'MESA_GLES_VERSION_OVERRIDE', 'LIBGL_ALWAYS_SOFTWARE', 'GALLIUM_DRIVER', 'CRUSTY_EGLVER']:
                self.assertNotIn(key, env)

    def test_missing_runtime_or_driver_display_and_arbitrary_sdl_overrides_fail(self):
        for mode in ['missing-client', 'missing-egl', 'missing-sdl', 'missing-compose', 'relative', 'display', 'sdl-driver', 'sdl-rotation']:
            with tempfile.TemporaryDirectory() as temp, self.subTest(mode=mode):
                bundle, egl, sdl, crusty = self.fixture(Path(temp))
                display, settings = ':0', {}
                if mode == 'missing-client':
                    crusty.unlink()
                elif mode == 'missing-egl':
                    egl.unlink()
                elif mode == 'missing-sdl':
                    sdl.unlink()
                elif mode == 'missing-compose':
                    (bundle / 'share/X11/locale/en_US.UTF-8/Compose').unlink()
                elif mode == 'relative':
                    egl = Path('relative-library')
                elif mode == 'display':
                    display = ':0; injected-command'
                elif mode == 'sdl-driver':
                    settings = {'SDL_VIDEODRIVER': 'x11'}
                else:
                    settings = {'SDL_ROTATION': '999'}
                with self.assertRaises(ValueError):
                    client.environment(bundle, display, egl, sdl, sdl_settings=settings)

    def test_cleanup_adapter_and_global_egl_are_scoped_to_explicit_owned_library(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            bundle, egl, sdl, crusty = self.fixture(root)
            library = root / 'libcleanup.so'
            library.write_bytes(b'synthetic owned cleanup adapter')
            with patch.dict(os.environ, {'WGPU_GLES_USE_GLOBAL_EGL': '1'}, clear=True):
                ordinary = client.environment(bundle, ':0', egl, sdl)
                adapted = client.environment(bundle, ':0', egl, sdl, cleanup_library=library)
            self.assertNotIn('WGPU_GLES_USE_GLOBAL_EGL', ordinary)
            self.assertEqual(adapted['WGPU_GLES_USE_GLOBAL_EGL'], '1')
            self.assertEqual(adapted['LD_PRELOAD'], str(library) + ':' + str(crusty))
            library.unlink()
            with self.assertRaises(ValueError):
                client.environment(bundle, ':0', egl, sdl, cleanup_library=library)
            library.symlink_to(crusty)
            with self.assertRaises(ValueError):
                client.environment(bundle, ':0', egl, sdl, cleanup_library=library)
