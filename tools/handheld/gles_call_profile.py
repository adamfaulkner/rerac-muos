"""Summarize a call-profile-enabled normal-clock replay's game log."""

import argparse
from collections import defaultdict
from dataclasses import dataclass
import json
import math
from pathlib import Path
import re
from statistics import mean


FRAME = re.compile(r"GLES call profile v1 frame=(\d+) interval_ns=(\d+) (.+)")
CALL = re.compile(r"([\w]+)@([\w.]+):(\d+)=(\d+),(\d+),(\d+)")
NS_PER_MS = 1_000_000


@dataclass
class Call:
    count: int
    total_ns: int
    max_ns: int


@dataclass
class Frame:
    number: int
    duration_ns: int
    calls: dict[str, Call]


def load_frames(path):
    frames = []
    in_window = False
    finished = False
    for line in path.read_text().splitlines():
        if line.startswith("performance window: ") and " seconds begin" in line:
            if in_window or finished:
                raise ValueError(f"{path}: expected a single performance window")
            in_window = True
        elif line.startswith("performance complete: "):
            finished = in_window
            in_window = False
        # stdout may append the stderr profile record before its newline.
        elif in_window and (match := FRAME.search(line)):
            number, duration, calls = match.groups()
            rows = {}
            for value in calls.split():
                name, file, source, count, total, longest = CALL.fullmatch(value).groups()
                rows[f"{name}@{file}:{source}"] = Call(int(count), int(total), int(longest))
            frames.append(Frame(int(number), int(duration), rows))
    if not finished or len(frames) < 2:
        raise ValueError(f"{path}: incomplete performance window or call profiling disabled")
    # The first interval may begin before the window marker.
    frames = frames[1:]
    if any(b.number != a.number + 1 for a, b in zip(frames, frames[1:])):
        raise ValueError(f"{path}: missing completed-present rows")
    return frames


def percentile(sorted_values, rank):
    return sorted_values[math.ceil(len(sorted_values) * rank) - 1]


def summarize(frames, by_site=False):
    totals = defaultdict(lambda: Call(0, 0, 0))
    for frame in frames:
        for site, call in frame.calls.items():
            key = site if by_site else site.split("@", 1)[0]
            total = totals[key]
            total.count += call.count
            total.total_ns += call.total_ns
            total.max_ns = max(total.max_ns, call.max_ns)
    return {
        key: {
            "mean_calls_per_frame": total.count / len(frames),
            "mean_ms_per_frame": total.total_ns / len(frames) / NS_PER_MS,
            "mean_us_per_call": total.total_ns / total.count / 1000,
            "max_call_ms": total.max_ns / NS_PER_MS,
        }
        for key, total in sorted(totals.items(), key=lambda pair: pair[1].total_ns, reverse=True)
    }


def compare(frames):
    ordered = sorted(frames, key=lambda frame: frame.duration_ns)
    middle = len(ordered) // 2
    tail_count = max(1, math.ceil(len(ordered) * 0.05))
    groups = {
        "all": ordered,
        "typical": ordered[max(0, middle - tail_count):middle + tail_count],
        "slowest_10_percent": ordered[-math.ceil(len(ordered) * 0.10):],
        "slowest_5_percent": ordered[-tail_count:],
    }
    reports = {}
    for name, rows in groups.items():
        elapsed = [row.duration_ns for row in rows]
        reports[name] = {
            "frames": len(rows),
            "mean_frame_ms": mean(elapsed) / NS_PER_MS,
            "p50_frame_ms": percentile(elapsed, 0.5) / NS_PER_MS,
            "p95_frame_ms": percentile(elapsed, 0.95) / NS_PER_MS,
            "p99_frame_ms": percentile(elapsed, 0.99) / NS_PER_MS,
            "mean_call_ms": mean(sum(row.total_ns for row in frame.calls.values()) for frame in rows)
                            / NS_PER_MS,
            "calls": summarize(rows),
            "call_sites": summarize(rows, by_site=True),
        }
    return reports


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", type=Path, nargs="+", help="Game logs from profiled replays")
    args = parser.parse_args()
    reports = {str(path): compare(load_frames(path)) for path in args.logs}
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
