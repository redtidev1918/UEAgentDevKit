"""Measure a named event and its frame from Unreal Insights timing CSV exports."""
import csv
from math import isfinite
from pathlib import Path
from typing import NamedTuple


class _Span(NamedTuple):
    start: float
    end: float
    name: str


def _track(path, thread, timers=None):
    """Read one track. Retain only requested timers, even in a large thread export."""
    required = ("ThreadName", "ThreadId", "TimerName", "StartTime", "EndTime")
    track_id = None
    try:
        with Path(path).open(encoding="utf-8-sig", newline="") as source:
            rows = csv.reader(source, strict=True)
            header = next(rows, [])
            for column in required:
                if header.count(column) != 1:
                    raise ValueError(f"{path}: expected one {column} column")
            track, tid, timer, begin, finish = map(header.index, required)
            for row in rows:
                if not row:
                    continue
                if len(row) != len(header):
                    raise ValueError(f"{path}:{rows.line_num}: inconsistent column count")
                if row[track] != thread:
                    continue
                if not row[tid].strip() or not row[timer].strip():
                    raise ValueError(f"{path}:{rows.line_num}: empty ThreadId or TimerName")
                if track_id is not None and row[tid] != track_id:
                    raise ValueError(f"{path}: ambiguous {thread!r} with multiple ThreadIds")
                track_id = row[tid]
                try:
                    start, end = float(row[begin]), float(row[finish])
                except ValueError as exc:
                    raise ValueError(f"{path}:{rows.line_num}: invalid timestamp") from exc
                if not isfinite(start * 1000) or not isfinite(end * 1000) or end < start:
                    raise ValueError(f"{path}:{rows.line_num}: invalid time range")
                if timers is None or row[timer] in timers:
                    yield _Span(start, end, row[timer])
    except (OSError, UnicodeError, csv.Error) as exc:
        raise ValueError(f"{path}: cannot read Insights CSV: {exc}") from exc
    if track_id is None:
        raise ValueError(f"{path}: missing track {thread!r}")


def _ms(seconds):
    return round(seconds * 1000, 4)


def _wait_ms(waits, start, end):
    """Clip sorted spans to [start, end) and count nested or overlapping waits once."""
    cursor = start
    total = 0.0
    for span in waits:
        if span.start >= end:
            break
        total += max(0.0, min(end, span.end) - max(cursor, span.start))
        cursor = max(cursor, span.end)
    return _ms(total)


def analyze(frames: Path, events: Path, *, event: str, thread: str = "GameThread",
            frame_track: str = "Game Frames", occurrence: int = 1,
            wait: str | None = "MainThreadWaitingOnAsyncLoadingThread",
            start_event: str | None = None) -> dict:
    """Select a 1-based occurrence by start time, then locate its enclosing frame.

    Both exports must use the same trace clock. A missing timer is not evidence
    of zero wait. Pass wait=None to omit those measurements explicitly.
    """
    if type(occurrence) is not int or occurrence < 1:
        raise ValueError("occurrence must be a positive integer")
    selectors = [event, thread, frame_track] + [s for s in (wait, start_event) if s is not None]
    if any(not isinstance(s, str) or not s.strip() for s in selectors):
        raise ValueError("track and timer names must be nonempty strings")
    spans = sorted(_track(events, thread, {event, wait, start_event}), key=lambda s: s.start)
    targets = [s for s in spans if s.name == event]
    if len(targets) < occurrence:
        raise ValueError(f"{thread}: requested occurrence {occurrence} of {event!r}, found {len(targets)}")
    target = targets[occurrence - 1]
    enclosing = [f for f in _track(frames, frame_track)
                 if f.start <= target.start and target.end <= f.end and f.start < f.end]
    if len(enclosing) != 1:
        raise ValueError(f"{event!r}: expected one enclosing frame, found {len(enclosing)}")
    frame = enclosing[0]
    result = dict(frame=frame.name, frame_ms=_ms(frame.end - frame.start),
                  event_ms=_ms(target.end - target.start))

    if start_event is not None:
        start = next((s.start for s in reversed(spans)
                      if s.name == start_event and s.start <= target.start), None)
        if start is None:
            raise ValueError(f"{thread}: missing start event {start_event!r} at or before {event!r}")
        result["start_to_event_end_ms"] = _ms(target.end - start)

    if wait is not None:
        waits = [s for s in spans if s.name == wait]
        if not waits:
            raise ValueError(f"{thread}: missing wait timer {wait!r}")
        result.update(wait_frame_ms=_wait_ms(waits, frame.start, frame.end),
                      wait_before_ms=_wait_ms(waits, frame.start, target.start),
                      wait_during_ms=_wait_ms(waits, target.start, target.end),
                      wait_after_ms=_wait_ms(waits, target.end, frame.end))
        if start_event is not None:
            result["wait_start_to_event_end_ms"] = _wait_ms(waits, start, target.end)
    return result
