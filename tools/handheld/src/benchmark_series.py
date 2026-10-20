"""Sequential same-candidate repetitions with a compact variability report."""

import json
from pathlib import Path
import statistics
import time

from common import write_json


def arguments_without_repeat(arguments):
    result = []
    iterator = iter(arguments)
    for item in iterator:
        if item == '--repeat':
            next(iterator)
        elif not item.startswith('--repeat='):
            result.append(item)
    return result


def execute(run, arguments, count, invoke):
    arguments = arguments_without_repeat(arguments)
    write_json(run / 'series-request.json', {'arguments': arguments, 'repeat': count,
               'scope': 'Sequential immutable-candidate runs; all samples retained'})
    rows = []
    for index in range(count):
        outputs = []
        started = time.monotonic()
        status = invoke(arguments, outputs)
        if len(outputs) != 1:
            break
        child = outputs[0]
        proof = json.loads((child / 'result.json').read_text())
        path = child / 'performance-result.json'
        if not path.is_file():
            rows.append({'run': str(child), 'exit_code': status, 'errors': proof['errors']})
            break
        result = json.loads(path.read_text())
        report = result['report']
        rows.append({'run': str(child), 'exit_code': status, 'fps': report['fps'],
                     'frames': report['frames'], 'seconds': report['seconds'],
                     'actual_game_hz': result['actual_game_hz'], 'target_met': result['target_met'],
                     'exploratory': result.get('exploratory', False),
                     'turnaround_seconds': time.monotonic() - started})
        write_json(run / f'replicate-{index + 1:02d}.json', rows[-1])
        # A slow baseline is useful data; runtime/transport failures are not a
        # reason to launch another workload on an uncertain device state.
        if status and proof['errors'] != ['Normal-clock device performance has not met >30 FPS with correct game speed and three corroborating present windows']:
            break
    values = [row['fps'] for row in rows if 'fps' in row]
    mean = statistics.mean(values) if values else None
    stdev = statistics.stdev(values) if len(values) > 1 else 0
    summary = {'requested_repetitions': count, 'completed_measurements': len(values), 'runs': rows,
               'mean_run_fps': mean, 'minimum_run_fps': min(values) if values else None,
               'maximum_run_fps': max(values) if values else None, 'sample_stdev_fps': stdev,
               'coefficient_of_variation_percent': 100 * stdev / mean if mean else None,
               'target_met': len(values) == count and all(row.get('target_met') for row in rows),
               'scope': 'Repeatability of this exact candidate/configuration; native/exploratory results cannot prove device acceptance'}
    write_json(run / 'series-summary.json', summary)
    passed = len(values) == count and all(row['exit_code'] == 0 for row in rows)
    write_json(run / 'result.json', {'schema': 1, 'lane': 'benchmark-series', 'passed': passed,
               'errors': [] if passed else ['Incomplete repetitions or candidate did not pass its requested checks']})
    print(json.dumps({key: value for key, value in summary.items() if key != 'runs'}))
    print(('PASS: ' if passed else 'FAIL: ') + str(run / 'result.json'))
    return int(not passed)
