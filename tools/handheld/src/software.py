"""Lab-only ARM software GLES overlay, never a device/production candidate."""

import json
from pathlib import Path
import shutil
import subprocess
import re

from common import REPO, sha256, write_json
from build import validate_candidate
from elf import audit, find_library, parse, search_paths_allowed
from tree import guest_path
import egl
import surface
import probe
from contract import fixture_inventory
from runner import readonly_mount


CORE = {'libc.so.6', 'libm.so.6', 'libdl.so.2', 'libpthread.so.0', 'librt.so.1', 'ld-linux-aarch64.so.1'}
ROOTS = ['libEGL.so.1', 'libEGL_mesa.so.0', 'libGLESv2.so.2']
X11_ROOTS = ['libX11.so.6', 'libXcursor.so.1', 'libX11-xcb.so.1', 'libXi.so.6', 'libxkbcommon.so.0', 'libxkbcommon-x11.so.0']
LIBTEST_OK = re.compile(r'^test result: ok\. 1 passed; 0 failed; 0 ignored; 0 measured; \d+ filtered out; finished in \d+(?:\.\d+)?s$', re.M)
XSETTINGS_WARNING = re.compile(r"^\S+ +WARN winit::platform_impl::linux::x11::xdisplay: error setting XSETTINGS; Xft options won't reload automatically$")


def audit_client_log(text, mode):
    bad, expected = [], []
    for line in text.splitlines():
        if not re.search(r'\bERROR\b|\bfailed\b|Segmentation fault|panicked|device lost|Traceback', line, re.I):
            continue
        if (mode == 'words' and LIBTEST_OK.fullmatch(line)) or (mode == 'game' and XSETTINGS_WARNING.fullmatch(line)):
            expected.append(line)
        else:
            bad.append(line)
    return bad, expected


def prepare(run, profile, candidate, *, level=1, data_dir=Path('/game-data'), malloc_arena_max=None):
    """Use pinned SDK Mesa and bridge X11 inputs; retain target loader/libc."""
    candidate = Path(candidate).resolve()
    info = validate_candidate(candidate, profile, kinds=(egl.KIND, surface.KIND, probe.KIND, 'handheld-engine-candidate'))
    mode = {egl.KIND: 'egl', surface.KIND: 'surface', probe.KIND: 'words', 'handheld-engine-candidate': 'game'}[info['kind']]
    if malloc_arena_max not in (None, 2) or (malloc_arena_max and mode != 'game'):
        raise ValueError('Allocator arena diagnosis is only for the software game lane')
    if mode == 'words':
        probe.validate(candidate, profile)
    if mode == 'surface' and 'x11-selection-v1' not in info.get('capabilities', []):
        raise ValueError('The ARM software surface lane needs an X11-capable probe')
    if mode == 'game':
        if info.get('features') != ['rc-engine/vertex-data-textures'] or type(level) is not int or level not in range(19):
            raise ValueError('Game software lane requires the exact zero-storage engine graph and a valid level')
        data_dir = Path(data_dir).resolve()
        if not readonly_mount(data_dir) or any(char in str(data_dir) for char in ',\n\r'):
            raise ValueError('Game software lane requires a read-only fixture mount without QEMU option delimiters')
        fixtures = fixture_inventory(data_dir, REPO / 'crates/rc-extract/data/scus_971_99.tsv')
        write_json(run / 'fixtures.json', fixtures)
        if fixtures['errors'] or fixtures['levels'] != list(range(19)):
            raise ValueError('Game software lane requires complete validated fixtures for all 19 levels')
        write_json(run / 'game-fixture.json', {'root': str(data_dir), 'mount': '/game-data', 'level': level, 'frame': 180, 'width': 640, 'height': 480, 'upload_policy': 'unlimited', 'synchronous_pipelines': True, 'malloc_arena_max': malloc_arena_max, 'fixtures_sha256': sha256(run / 'fixtures.json'), 'read_only': True, 'scope': 'Private local fixtures shared read-only to the guest; never package or upload fixture contents'})
    stage = run / 'software'
    libs = stage / 'lib'
    libs.mkdir(parents=True)
    shutil.copytree(candidate, stage / 'probe')
    sdk_pin = profile['pins']['development_sysroot']
    sdk = json.loads((REPO / sdk_pin['path']).read_text())
    runtime = json.loads((REPO / profile['pins']['runtime_rootfs']['path']).read_text())
    bundle = json.loads((run / 'runtime-index.json').read_text())

    def source_library(name):
        try:
            return find_library(sdk, name, '/opt/handheld/sysroot'), sdk, 'sdk'
        except ValueError:
            relative = guest_path(bundle['entries'], '/lib_aarch64/' + name)
            if bundle['entries'].get(relative, {}).get('kind') != 'file':
                raise ValueError('Missing pinned software/X11 dependency: ' + name)
            return Path(bundle['root']) / relative, bundle, 'westonpack'

    roots = ROOTS + (X11_ROOTS if mode in ('surface', 'game') else [])
    sources = {name: source_library(name) for name in roots}
    driver = Path('/opt/handheld/sysroot') / guest_path(sdk['entries'], '/usr/lib/aarch64-linux-gnu/dri/swrast_dri.so')
    sources['swrast_dri.so'] = driver, sdk, 'sdk'
    copied, inspected = {}, set()
    diagnostics = run / 'software-sdk-elf'
    diagnostics.mkdir()
    pending = list(sources)
    while pending:
        name = pending.pop()
        if name in inspected:
            continue
        if name in CORE:
            raise ValueError('Software overlay must not replace firmware libc/loader: ' + name)
        source, index, origin = sources[name]
        relative = str(source.relative_to(index['root']))
        expected = index['entries'].get(relative, {})
        if expected.get('kind') != 'file' or sha256(source) != expected.get('sha256'):
            raise ValueError('Software input differs from pinned ' + origin + ': ' + relative)
        output = subprocess.check_output(['aarch64-linux-gnu-readelf', '-h', '-l', '-d', '--version-info', '--wide', str(source)], text=True, timeout=15)
        with (diagnostics / (name + '.log')).open('x') as log:
            log.write(output)
        record = parse(output)
        if record['machine'] != 'AArch64' or not record['little_endian'] or not search_paths_allowed(record['search_paths'], libs / name, libs):
            raise ValueError('Unexpected software ELF architecture/search paths: ' + name)
        shutil.copy2(source, libs / name)
        copied[name] = {'origin': origin, 'input_path': relative, 'sha256': sha256(libs / name), 'size': (libs / name).stat().st_size}
        if copied[name]['sha256'] != expected['sha256']:
            raise ValueError('Software copy differs: ' + name)
        inspected.add(name)
        for dependency in set(record['needed']) | set(record['required']):
            if dependency not in CORE and dependency not in sources:
                sources[dependency] = source_library(dependency)
                pending.append(dependency)
    licenses = stage / 'licenses'
    licenses.mkdir()
    for relative, record in sdk['entries'].items():
        if relative.startswith('usr/share/doc/') and relative.endswith('/copyright') and record['kind'] == 'file':
            source = Path('/opt/handheld/sysroot') / relative
            shutil.copy2(source, licenses / (Path(relative).parent.name + '.txt'))
    write_json(stage / 'egl-mesa.json', {'file_format_version': '1.0.0', 'ICD': {'library_path': '/lab/software/lib/libEGL_mesa.so.0'}})
    overrides = {name: libs / name for name in copied if name != 'swrast_dri.so'}
    binary = {'words': 'vertex-data-probe.aarch64', 'game': 'rerac.aarch64'}.get(mode, mode + '-probe.aarch64')
    errors = audit(stage / 'probe' / binary, runtime, run / 'software-elf-closure', overrides=overrides, dynamic=[*(libs / name for name in roots), libs / 'swrast_dri.so'], owned_library_dir=libs)
    if errors:
        raise ValueError('ARM software ABI closure failed: ' + '; '.join(errors))
    write_json(stage / 'overlay-info.json', {'schema': 1, 'kind': 'rerac-arm-software-gles-lab', 'mode': mode, 'sdk_pin': sdk_pin, 'runtime_pin': profile['pins']['runtime_rootfs'], 'bridge_input': json.loads((run / 'runtime-input.json').read_text()), 'probe_manifest_sha256': sha256(candidate / 'build-info.json'), 'libraries': copied, 'files': {str(path.relative_to(stage)): {'sha256': sha256(path), 'size': path.stat().st_size} for path in stage.rglob('*') if path.is_file()}, 'scope': 'Lab-only SDK Mesa/LLVM and pinned bridge X11 overlay in a disposable ARM VM; original firmware/SDK intact, firmware loader/libc retained; not deployable, Mali or physical-performance evidence'})
    return mode


def check(run, mode):
    from presentation import read_report
    root = run / 'owned'
    report = read_report(root / (mode + '-report.json'))
    log = root / 'software-client.log'
    text = log.read_text(errors='replace') if log.is_file() else ''
    if mode == 'words':
        match = re.search(r'integer vertex readback adapter: AdapterInfo \{ name: "([^"]+)".*driver_info: "OpenGL ES 3.2[^\"]*".*backend: Gl', text)
        renderer = match[1] if match else ''
        errors = [] if LIBTEST_OK.search(text) else ['Exact ARM vertex-data libtest did not report one passing test']
    elif mode == 'egl':
        errors = egl.check_report(report) + egl.readback(root)
        renderer = report.get('renderer', '')
    elif mode == 'surface':
        errors = surface.check_report(report, window_system='X11') + surface.readbacks(root)
        renderer = report.get('adapter', '')
    else:
        errors = check_game(run, text)
        match = re.search(r'GL adapter: ([^;\n]+); vendor ', text)
        renderer = match[1] if match else ''
    marker = {'egl': egl.MARKER, 'surface': surface.MARKER, 'words': probe.MARKER, 'game': 'screenshot of frame 180 saved to '}[mode]
    if marker not in text or 'llvmpipe' not in renderer.lower():
        errors.append('Missing actual ARM llvmpipe driver or post-teardown success marker')
    status = read_report(root / 'software-client-exit.json')
    if status.get('exit_code') != 0 or status.get('forced') is not False or status.get('timed_out') is not False or status.get('stdout_eof') is not True:
        errors.append('ARM software client did not finish cleanly')
    shell = 'desktop' if mode in ('surface', 'game') else 'kiosk'
    server = read_report(root / 'server-command.json')
    if '--shell=' + shell + '-shell.so' not in server.get('argv', []):
        errors.append('ARM software probe used an unexpected managed shell')
    audit = egl.audit_logs(root)
    # The software client's complete log has its own name; reuse the same
    # strict diagnostic rules rather than excluding graphics errors as noop.
    bad, expected = audit_client_log(text, mode)
    if bad or audit['error_lines']:
        errors.append('ARM software/display logs contain unexpected errors')
    write_json(run / 'software-result.json', {'passed': not errors, 'mode': mode, 'shell': shell, 'renderer': renderer, 'errors': errors, 'error_lines': bad, 'expected_lines': expected, 'scope': 'Actual Cortex-A53 guest code and SDK llvmpipe GLES; requested probe or real-game graphics contract only, not Mali, Crusty graphics, physical scanout, controls/audio, H700 performance or memory feasibility'})
    return errors


def check_game(run, text):
    from PIL import Image
    root = run / 'owned'
    errors = []
    fixture = json.loads((run / 'game-fixture.json').read_text())
    if fixture.get('malloc_arena_max') is not None:
        command = json.loads((root / 'software-client-command.json').read_text()) if (root / 'software-client-command.json').is_file() else {}
        tunables = root / 'software-malloc-tunables.txt'
        if fixture['malloc_arena_max'] != 2 or command.get('environment', {}).get('MALLOC_ARENA_MAX') != '2' or not tunables.is_file() or not re.search(r'^glibc\.malloc\.arena_max: 0x2 \(', tunables.read_text(), re.M):
            errors.append('Missing actual target loader/client evidence for the requested arena policy')
    if not re.search(r'level ' + f"{fixture['level']:02}" + r' from /game-data: [1-9][0-9]* tfrags, [1-9][0-9]* textures;', text):
        errors.append('Game did not load the requested real fixture level')
    if not re.search(r'GL renderer:.*OpenGL ES 3.2.*; 0 storage buffers per shader stage', text):
        errors.append('Game lacks actual ES 3.2/zero-storage renderer evidence')
    if 'display: initial window 640x480, game frame 640x480' not in text:
        errors.append('Game allocated an unexpected initial window/frame size')
    if 'render pipelines: synchronous compilation enabled' not in text:
        errors.append('Game did not apply the controlled compilation configuration')
    if 'screenshot of frame 180 saved to ' not in text or 'pipelines ready' not in text:
        errors.append('Game did not complete its exact pipeline-ready frame-180 capture')
    image = root / 'frame.png'
    if image.is_file() and not image.is_symlink():
        with Image.open(image) as picture:
            picture.load()
            colors = picture.convert('RGB').getcolors(640 * 480 + 1)
            size = picture.size
        write_json(run / 'game-image.json', {'sha256': sha256(image), 'size': list(size), 'unique_colors': len(colors) if colors else None, 'visual_review': 'Required separately; dimensions/color counts alone are insufficient'})
        if size != (640, 480) or not colors or len(colors) < 128:
            errors.append('Game capture is missing its expected dimensions or is nearly blank')
    else:
        errors.append('No completed real-game capture')
    storage = root / 'game-fixture-readonly.json'
    receipt = json.loads(storage.read_text()) if storage.is_file() else {}
    if receipt.get('read_only') is not True or receipt.get('write_errno') != 30:
        errors.append('Guest did not prove fixture write rejection')
    memory = root / 'software-memory.json'
    receipt = json.loads(memory.read_text()) if memory.is_file() else {}
    if not receipt.get('samples') or not receipt.get('peak_sampled_pss_kib') or not receipt.get('client_hwm_kib'):
        errors.append('Missing sampled guest memory evidence')
    return errors
