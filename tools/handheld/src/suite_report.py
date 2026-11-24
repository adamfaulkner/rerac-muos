"""Validate and compare one-process handheld suite evidence."""

import json
import math
import re

from common import write_json

MODES = ('render', 'traverse', 'glitches', 'train')
PROFILES = ('production', 'light', 'full')
PRESENT = re.compile(r'GLES completed presents: ([0-9.]+)/s;')
AUDIO_XRUN = re.compile(
    r'^\S+ +ERROR rodio::stream: audio stream error: Buffer underrun/overrun occurred\.$')
BOUNDARY = re.compile(r'handheld suite measurement (begin|end) planet=(\d+) scene=(\d+)')


def post_measurement_xrun(log, errors, exit_report):
    """Recognize a single audio underrun after a suite's final timing window."""
    if (len(errors) != 1 or not AUDIO_XRUN.fullmatch(errors[0])
            or exit_report != {'exit_code': 0, 'error': None, 'forced': False}):
        return False
    last_boundary = None
    for boundary in BOUNDARY.finditer(log):
        last_boundary = boundary
    return (last_boundary is not None and last_boundary[1] == 'end'
            and last_boundary.end() < log.rfind(errors[0]))


def make_script(mode, instrumentation, seconds, levels):
    if (mode not in MODES or instrumentation not in PROFILES or type(seconds) is not int
            or not 2 <= seconds <= 60 or not levels or len(set(levels)) != len(levels)
            or any(type(level) is not int or not 0 <= level <= 18 for level in levels)
            or (mode == 'traverse' and len(levels) != 1)
            or (mode == 'train' and instrumentation != 'production')
            or (mode == 'glitches' and instrumentation == 'production')):
        raise ValueError('Invalid suite mode, instrumentation, duration or level list')
    return f"lab:{mode}:{instrumentation}:{seconds}:" + '+'.join(map(str, levels))


def parse_script(script):
    prefix, mode, instrumentation, seconds, levels = script.split(':')
    levels = [int(level) for level in levels.split('+')]
    seconds = int(seconds)
    if prefix != 'lab' or make_script(mode, instrumentation, seconds, levels) != script:
        raise ValueError('Invalid handheld suite program')
    return mode, instrumentation, seconds, levels


def present_windows(log):
    """The first EGL reporting window can include warm-up. Keep later windows."""
    windows = {}
    current = None
    for line in log.splitlines():
        if boundary := BOUNDARY.search(line):
            action, level, scene = boundary.groups()
            current = (int(level), int(scene)) if action == 'begin' else None
            if current is not None:
                windows[current] = []
        elif current is not None and (present := PRESENT.search(line)):
            windows[current].append(float(present[1]))
    return {scene: values[1:] for scene, values in windows.items()}


def audit(run, output, script, log, *, workload=None, capture_size=None):
    mode, instrumentation, duration, levels = parse_script(script)
    data = json.loads((output / 'performance.json').read_text())
    if ((data.get('schema'), data.get('kind'), data.get('levels')) != (1, 'rerac-handheld-suite', levels)
            or type(data.get('pid')) is not int or data['pid'] <= 0):
        raise ValueError('Suite output identifies a different workload')
    scenes = data['scenes']
    grouped = {level: [] for level in levels}
    flash_tiles = []
    windows = present_windows(log)
    for index, scene in enumerate(scenes):
        level = scene['level']
        expected_count = scene['scenes_on_level']
        previous = grouped[level]
        if (scene['scene'] != len(previous) or not 1 <= expected_count <= 64
                or (mode == 'render' and expected_count != 1)
                or (mode == 'traverse' and expected_count < 2)
                or (mode in ('train', 'glitches') and not 2 <= expected_count <= 4)
                or scene['seconds'] < duration or scene['game_ticks'] <= 0 or scene['updates'] < 2
                or not math.isclose(scene['game_hz'], scene['game_ticks'] / scene['seconds'])
                or not math.isclose(scene['updates_per_second'], scene['updates'] / scene['seconds'])):
            raise ValueError(f'Incomplete suite scene {level}/{scene["scene"]}')
        intervals = scene['frame_intervals_ms']
        if instrumentation == 'production':
            if intervals or scene['p95_ms'] is not None:
                raise ValueError('Production suite recorded diagnostic frame intervals')
        elif (len(intervals) != scene['updates']
                or any(not math.isfinite(value) or value <= 0 for value in intervals)
                or not math.isclose(sum(intervals), scene['seconds'] * 1000, abs_tol=0.01)):
            raise ValueError('Inconsistent normal-clock timing intervals')
        if mode != 'train':
            visual = scene['visual']
            if (visual['tile'] != index or visual['frames'] != (8 if mode == 'glitches' else 1)
                    or visual['width'] <= 0 or visual['height'] <= 0
                    or (capture_size and (visual['width'], visual['height']) != capture_size)
                    or len(visual['adjacent_rgb_delta']) != visual['frames'] - 1):
                raise ValueError('Missing or invalid suite readback')
            triplet = visual.get('triplet_tiles')
            if triplet is not None:
                expected = list(range(len(flash_tiles), len(flash_tiles) + 3))
                if not visual['review'] or triplet != expected:
                    raise ValueError('Invalid flash triplet index')
                flash_tiles.extend(triplet)
        scene['egl_presents_per_second'] = windows.get((level, scene['scene']), [])
        scene['review_slow'] = scene['p95_ms'] is not None and scene['p95_ms'] > 1000 / 30
        previous.append(scene)
    if (not scenes or any(not group for group in grouped.values())
            or scenes != [scene for group in grouped.values() for scene in group]):
        raise ValueError('Suite did not complete the requested planet order')
    for group in grouped.values():
        if any(scene['scenes_on_level'] != len(group) for scene in group):
            raise ValueError('Suite did not complete every planned scene')
    if mode == 'traverse' and sum(scene['displacement'] for scene in scenes) < 5:
        raise ValueError('Traversal did not move Ratchet through its route')
    if mode != 'train':
        convert_sheet(run, output, 'suite-visuals', len(scenes))
    if flash_tiles:
        convert_sheet(run, output, 'suite-flashes', len(flash_tiles))
    result = {
        'schema': 1, 'mode': mode, 'instrumentation': instrumentation, 'seconds': duration,
        'levels': levels, 'engine_pid': data['pid'], 'workload': workload or {}, 'scenes': scenes,
        'visual_review': [[s['level'], s['scene']] for s in scenes if s.get('visual', {}).get('review')],
        'slow_scenes': [[s['level'], s['scene']] for s in scenes if s['review_slow']],
    }
    write_json(run / 'suite.json', result)
    return result


def convert_sheet(run, output, name, tiles):
    from PIL import Image
    columns = min(8, tiles)
    expected_size = (columns * 128, math.ceil(tiles / columns) * 96)
    with Image.open(output / (name + '.ppm')) as picture:
        if picture.size != expected_size:
            raise ValueError('Suite contact sheet has incorrect dimensions')
        picture.load()
        picture.save(run / (name + '.png'))


def compare(baseline, candidate):
    keys = ('schema', 'mode', 'instrumentation', 'seconds', 'levels', 'workload')
    if any(baseline[k] != candidate[k] for k in keys) or candidate['instrumentation'] != 'light':
        raise ValueError('Compare matching lightweight suite workloads')
    before, after = baseline['scenes'], candidate['scenes']
    if len(before) != len(after):
        raise ValueError('Route lengths differ')
    rows = []
    for a, b in zip(before, after):
        if any(a[k] != b[k] for k in ('level', 'scene', 'anchor')):
            raise ValueError('Route anchors differ')
        change = b['p95_ms'] - a['p95_ms']
        rows.append({'level': a['level'], 'scene': a['scene'], 'p95_ms_before': a['p95_ms'],
                     'p95_ms_after': b['p95_ms'], 'p95_ms_change': change,
                     'game_hz_before': a['game_hz'], 'game_hz_after': b['game_hz'],
                     'present_windows_before': a['egl_presents_per_second'],
                     'present_windows_after': b['egl_presents_per_second'],
                     'review_slowdown': change >= max(1, a['p95_ms'] * 0.10)})
    return {'schema': 1, 'scenes': rows}
