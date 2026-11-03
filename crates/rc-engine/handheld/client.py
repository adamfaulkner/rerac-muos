"""Pinned Westonpack X11/EGL client environment; no shell wrapper execution."""

import os
from pathlib import Path
import re

import namespaces
import weston

DATASETS = Path('/mnt/sdcard/rerac/gamedata/datasets')
MUOS_PROFILE = 'rg40xx-h/muos-2601.0'
# Distilled from the pinned muOS controller row and observed evdev capabilities.
# SDL lists keyboard keys before BTN_*; gilrs-core 0.6.8 lists BTN_* first.
# The firmware row also contains volume keys that gilrs 0.11.2 cannot parse.
# Use gilrs indices here, retaining all game controls and the firmware's GUID.
# Provenance and the independent Linux-code checks live in handheld.md/tests.
MUOS_GILRS_MAPPING = (
    '19000000010000000100000000010000,muOS-Keys,'
    'a:b0,b:b1,x:b3,y:b2,leftshoulder:b4,rightshoulder:b5,'
    'lefttrigger:b10,righttrigger:b11,guide:b8,start:b7,back:b6,'
    'dpup:h0.1,dpleft:h0.8,dpright:h0.2,dpdown:h0.4,'
    'leftx:a0,lefty:a1,leftstick:b9,rightx:a2,righty:a3,rightstick:b12,platform:Linux,'
)


def platform_environment(profile):
    """Explicit board inputs and stock audio route; no inherited overrides."""
    if profile is None:
        return {}
    if profile != MUOS_PROFILE:
        raise ValueError('Unsupported platform profile')
    # muOS already owns the sound device through PipeWire. Our private XDG
    # runtime is for the owned display, so discover its stock pathname socket
    # explicitly. /run preserves borrowed OS entries in the worker's mount view.
    return {'SDL_GAMECONTROLLERCONFIG': MUOS_GILRS_MAPPING,
            'PIPEWIRE_RUNTIME_DIR': '/run'}


def validate_performance(value):
    required = {'seconds', 'height', 'aa', 'shadows', 'threads'}
    if (not isinstance(value, dict) or not required <= set(value)
            or set(value) - required - {'cpu_diagnostics', 'disable_water', 'disable_moby_metal', 'direct_present', 'whole_system_timings', 'minimal_detail', 'terrain_lod1', 'omit_shrubs'}
            or type(value['seconds']) is not int or not 10 <= value['seconds'] <= 1800
            or type(value['height']) is not int or value['height'] not in (480, 416, 360, 300, 240, 192, 160)
            or value['aa'] not in ('original', 'off') or type(value['shadows']) is not bool
            or type(value['threads']) is not int or not 0 <= value['threads'] <= 4
            or any(type(value[name]) is not bool for name in ('cpu_diagnostics', 'disable_water', 'disable_moby_metal', 'direct_present', 'whole_system_timings', 'minimal_detail', 'terrain_lod1', 'omit_shrubs') if name in value)):
        raise ValueError('Invalid bounded normal-clock performance configuration')
    return value


def validate_game(game, root, arguments):
    """Only a typed capture workload may add game switches to the client."""
    if not isinstance(game, dict) or set(game) not in ({'dataset', 'dataset_id', 'receipt_sha256', 'level'}, {'dataset', 'dataset_id', 'receipt_sha256', 'level', 'performance'}):
        raise ValueError('Invalid typed game capture configuration')
    if 'performance' in game:
        validate_performance(game['performance'])
        report = Path(root) / 'performance.json'
        if report.exists() or report.is_symlink():
            raise ValueError('Performance report output is already occupied')
    if not isinstance(game['dataset'], str) or not re.fullmatch('[a-f0-9]{64}', str(game['dataset_id'])) or not re.fullmatch('[a-f0-9]{64}', str(game['receipt_sha256'])) or type(game['level']) is not int or not 0 <= game['level'] < 19:
        raise ValueError('Invalid game dataset identity or level')
    dataset = Path(game['dataset'])
    expected = DATASETS / ('sha256-' + game['dataset_id'])
    if dataset != expected or not dataset.is_dir() or any(path.is_symlink() for path in [dataset, *dataset.parents]):
        raise ValueError('Game capture requires the exact immutable SD2 dataset')
    capture = Path(root) / 'frame.png'
    if arguments != ['--data-dir', str(dataset)] or capture.exists() or capture.is_symlink():
        raise ValueError('Game arguments or exclusive capture output differ')
    return dataset


def mount_game(game, root, arguments, context):
    """Change only the new worker's mount view; the shared card stays writable."""
    namespaces.require_worker(context)
    dataset = validate_game(game, root, arguments)
    linux = namespaces.Linux()
    linux.mount(dataset, dataset, flags=namespaces.BIND | namespaces.REC)
    namespaces.readonly_tree(linux, dataset)
    if not os.statvfs(dataset).f_flag & os.ST_RDONLY:
        raise RuntimeError('Game dataset bind mount is not read-only')
    return {'path': str(dataset), 'dataset_id': game['dataset_id'], 'receipt_sha256': game['receipt_sha256'], 'read_only': True}


def game_environment(game, root):
    """Fixed first-scene capture, with no settings, saves, cache or audio."""
    env = dict(RC_DATA_DIR=game['dataset'], RC_EXTRACTED=game['dataset'],
                RC_LEVEL=str(game['level']), RC_FRONTEND='0', RC_SCENE='0',
                RC_AUDIO='0', RC_SETTINGS_FILE='0', RC_SAVE_DIR='0', RC_CACHE='0',
                RC_WINDOW_SIZE='640x480', RC_ASPECT='4:3', RC_RESOLUTION='window', RC_FULLSCREEN='1',
                RC_PIPELINE_SYNC='1', RC_CAPTURE_WINDOW='1', RC_SCREENSHOT_FRAME='180',
                RC_SCREENSHOT=str(Path(root) / 'frame.png'), RC_RENDER_DIAG='1',
                RC_VERTEX_DATA_KEEP_STORAGE='0', RC_MESH_SLAB_DEFAULT_NODES='0',
                RC_STABLE_MASK='1', RC_SWAY='1', RC_INPUT_TRACE='1')
    if 'performance' in game:
        performance = validate_performance(game['performance'])
        env.pop('RC_SCREENSHOT_FRAME')
        env.update(RC_PERF_SECONDS=str(performance['seconds']), RC_PERF_REPORT=str(Path(root) / 'performance.json'),
                   RC_RESOLUTION='window' if performance['height'] == 480 else str(performance['height']),
                   RC_GFX_ANTI_ALIASING=performance['aa'], RC_SHADOWS='1' if performance['shadows'] else '0',
                   RC_THREADS=str(performance['threads']), RC_NOVSYNC='1', RC_FRAME_CAP='0',
                   WGPU_GLES_TIMINGS='1', RUST_LOG='info,wgpu=warn,wgpu_hal::gles::egl=info,naga=warn',
                   RC_RENDER_DIAG='0', RC_INPUT_TRACE='0')
        if performance.get('cpu_diagnostics') is True:
            env.update(RC_CPU_DIAGNOSTICS='1', WGPU_GLES_COMMAND_TIMINGS='1')
        if performance.get('disable_water') is True:
            env['RC_WATER'] = '0'
        if performance.get('disable_moby_metal') is True:
            env['RC_MOBY_METAL'] = '0'
        if performance.get('direct_present') is True:
            env['RC_DIRECT_PRESENT'] = '1'
        if performance.get('minimal_detail') is True:
            env['RC_HANDHELD_MINIMAL_DETAIL'] = '1'
        if performance.get('terrain_lod1') is True:
            env['RC_TFRAG_FIXED_LOD1'] = '1'
        if performance.get('omit_shrubs') is True:
            env['RC_NO_SHRUBS'] = '1'
        if performance.get('whole_system_timings') is True:
            env.update(RC_WHOLE_SYSTEM_TIMINGS='1', RC_CPU_DIAGNOSTICS='1')
    return env


def environment(bundle, display, egl, sdl, *, sdl_settings=None, cleanup_library=None, platform_profile=None):
    bundle, egl, sdl = Path(bundle), Path(egl), Path(sdl)
    if not re.fullmatch(r':[0-9]{1,3}', display):
        raise ValueError('Expected the owned private X11 display')
    for path in [bundle, egl, sdl]:
        if not path.is_absolute() or not path.exists():
            raise ValueError('Client libraries/runtime need existing absolute paths')
    crusty = bundle / 'lib_aarch64/graphics/crusty_x11egl/libcrusty.so'
    if not crusty.is_file() or not egl.is_file() or not sdl.is_file():
        raise ValueError('Missing pinned client/OS graphics libraries')
    for name in ['share/X11/locale/compose.dir', 'share/X11/locale/en_US.UTF-8/Compose']:
        if not (bundle / name).is_file():
            raise ValueError('Missing pinned X11 Compose data')
    settings = sdl_settings or {}
    allowed = {'SDL_ROTATION': {'0', '1', '2', '3'}, 'SDL_HQ_SCALER': {'0', '1', '2', '3', '4'}, 'SDL_BLITTER_DISABLED': {'0', '1'}}
    if any(key not in allowed or value not in allowed[key] for key, value in settings.items()):
        raise ValueError('Unexpected SDL board setting')
    env = {key: value for key, value in weston.environment(bundle, temporary='/tmp/rr-scratch').items() if not key.startswith(('SDL_', 'LIBGL_', 'GALLIUM_', 'EGL_'))}
    # winit prefers an advertised Wayland display. This mode implements X11
    # EGL, while Crusty's own backend has a separate private Wayland name.
    env.pop('WAYLAND_DISPLAY', None)
    env.pop('WAYLAND_SOCKET', None)
    env.update(DISPLAY=display,
               LC_ALL='C.UTF-8', XLOCALEDIR='/tmp/share/X11/locale',
               LD_PRELOAD=str(crusty), LD_LIBRARY_PATH=str(crusty.parent) + ':' + str(bundle / 'lib_aarch64/extra_wayland') + ':' + str(bundle / 'lib_aarch64'),
               CRUSTY_LIBEGL=str(egl), CRUSTY_LIBSDL=str(sdl), CRUSTY_GLES='32', CRUSTY_RESOLUTION='640x480',
               CRUSTY_SHOW_CURSOR='0', CRUSTY_FPS='0', CRUSTY_WLMODE='0', CRUSTY_WLDISP='wayland-rerac',
               WGPU_BACKEND='gl', **settings)
    env.update(platform_environment(platform_profile))
    if cleanup_library is not None:
        cleanup_library = Path(cleanup_library)
        if not cleanup_library.is_absolute() or cleanup_library.is_symlink() or not cleanup_library.is_file():
            raise ValueError('Missing owned EGL cleanup adapter')
        env['LD_PRELOAD'] = str(cleanup_library) + ':' + str(crusty)
        env['WGPU_GLES_USE_GLOBAL_EGL'] = '1'
    return env
