"""Per-frame timing statistics for Quest performance evidence.

An FPS average hides the hitches a player feels. These helpers read per-frame
times and summarise them as percentiles and dropped frames, so a capture can be
judged against a frame budget (72 Hz baseline: 13.9 ms a frame).

Dropped frames are counted as missed display refreshes: a frame that took
2.4 refresh intervals missed 2 of them. A frame within 1.5 intervals counts as
on time, which absorbs normal timer jitter.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Any, Iterable

FRAME_TIME_COLUMNS = ("frame_time_ms", "frametimems", "frame_ms", "dt_ms", "delta_ms", "frame_time")
TIMESTAMP_COLUMNS = ("timestamp_ms", "time_ms", "t_ms", "timestamp")
FPS_ONLY_COLUMNS = ("fps", "average_fps", "avg_fps", "framerate", "frame_rate", "average_frame_rate")
STATS_VERSION = 1


class FrameTimingError(ValueError):
    """The file has no per-frame timing (for example, only FPS averages)."""


def percentile(sorted_values: list[float], fraction: float) -> float:
    """Nearest-rank percentile of an ascending list."""
    if not sorted_values:
        raise FrameTimingError("no frames")
    rank = max(1, math.ceil(fraction * len(sorted_values)))
    return sorted_values[min(rank, len(sorted_values)) - 1]


def frame_stats(frame_times_ms: Iterable[float], refresh_hz: float) -> dict[str, Any]:
    times = [float(t) for t in frame_times_ms]
    if not times:
        raise FrameTimingError("no frames")
    if any(t <= 0 or math.isnan(t) for t in times):
        raise FrameTimingError("frame times must be positive milliseconds")
    if refresh_hz <= 0:
        raise FrameTimingError("refreshHz must be positive")
    interval = 1000.0 / refresh_hz
    missed = [max(0, int(t / interval + 0.5) - 1) for t in times]
    longest_run = run = 0
    for count in missed:
        run = run + 1 if count else 0
        longest_run = max(longest_run, run)
    ordered = sorted(times)
    dropped = sum(missed)
    duration = sum(times) / 1000.0
    return {
        "statsVersion": STATS_VERSION,
        "frames": len(times),
        "durationSeconds": round(duration, 3),
        "refreshHz": refresh_hz,
        "frameTimeMs": {
            "p50": round(percentile(ordered, 0.50), 3),
            "p95": round(percentile(ordered, 0.95), 3),
            "p99": round(percentile(ordered, 0.99), 3),
            "max": round(ordered[-1], 3),
            "mean": round(sum(times) / len(times), 3),
        },
        "droppedFrames": dropped,
        "droppedFramePercent": round(100.0 * dropped / (len(times) + dropped), 3),
        "longestDropRunFrames": longest_run,
    }


def read_frame_times(path: Path) -> list[float]:
    """Per-frame milliseconds from a CSV with a frame-time column, or with a
    per-frame timestamp column (differenced). A CSV with only FPS columns is
    refused: averages are not frame timing."""
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        header = {(name or "").strip().lower(): name for name in reader.fieldnames or []}
        rows = list(reader)
    for column in FRAME_TIME_COLUMNS:
        if column in header:
            return [float(row[header[column]]) for row in rows if (row.get(header[column]) or "").strip()]
    for column in TIMESTAMP_COLUMNS:
        if column in header:
            stamps = [float(row[header[column]]) for row in rows if (row.get(header[column]) or "").strip()]
            return [b - a for a, b in zip(stamps, stamps[1:])]
    if any(column in header for column in FPS_ONLY_COLUMNS):
        raise FrameTimingError(
            f"{path.name} has only frame-rate averages; record per-frame times "
            f"(a column named one of {', '.join(FRAME_TIME_COLUMNS)})"
        )
    raise FrameTimingError(f"{path.name} has no per-frame timing column")
