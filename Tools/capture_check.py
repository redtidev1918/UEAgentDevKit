"""Check engine-frame evidence before using a clip for animation review."""

import csv
import json
import math
from statistics import median


def read_frames(path):
    with path.open(encoding="utf-8-sig") as stream:
        if path.suffix.lower() == ".csv":
            for row in csv.DictReader(stream):
                yield {"frame": int(row["engine_frame"]), "engine_frame": int(row["engine_frame"]),
                       "time": float(row["time"])}
        elif path.suffix.lower() == ".jsonl":
            for line in stream:
                if line.strip():
                    row = json.loads(line)
                    if not isinstance(row, dict):
                        raise ValueError("Each replay JSONL row must be an object")
                    if row.get("type") == "sample":
                        if any(type(row.get(key)) is not int for key in ("frame", "engine_frame")):
                            raise ValueError("Sample frame and engine_frame must be integers")
                        yield row
        else:
            raise ValueError("Expected a capture CSV or per-frame replay JSONL")


def check_frames(path, first=None, last=None, fixed_fps=None):
    if first is not None and last is not None and first > last:
        raise ValueError("--first must be at or before --last")
    if fixed_fps is not None and (not math.isfinite(fixed_fps) or fixed_fps <= 0):
        raise ValueError("--fixed-fps must be finite and positive")
    rows = [row for row in read_frames(path)
            if (first is None or row["frame"] >= first) and (last is None or row["frame"] <= last)]
    if len(rows) < 2:
        raise ValueError("Expected at least two samples in the requested range")
    if (first is not None and rows[0]["frame"] != first) or (
        last is not None and rows[-1]["frame"] != last
    ):
        raise ValueError("Requested range endpoints are missing")
    gaps = [b["frame"] - a["frame"] for a, b in zip(rows, rows[1:])]
    engine_gaps = [b["engine_frame"] - a["engine_frame"] for a, b in zip(rows, rows[1:])]
    if any(gap != 1 for gap in gaps + engine_gaps):
        raise ValueError("Frames are missing, repeated, or out of order")
    result = {"status": "PASS", "samples": len(rows), "first": rows[0]["frame"], "last": rows[-1]["frame"],
              "scope": "engine-frame continuity"}
    if fixed_fps is not None:
        if any(type(row.get("game_delta_s")) not in (int, float)
               or not math.isclose(row["game_delta_s"], 1 / fixed_fps, rel_tol=1e-4)
               for row in rows):
            raise ValueError("Sample time step does not match the declared fixed FPS")
        result["fixed_simulation_fps"] = fixed_fps
    if path.suffix.lower() == ".csv":
        timestamps = [row["time"] for row in rows]
        intervals = [b - a for a, b in zip(timestamps, timestamps[1:])]
        if any(not math.isfinite(t) or t < 0 for t in timestamps) or any(gap <= 0 for gap in intervals):
            raise ValueError("Capture timestamps must be finite and strictly increasing")
        result["capture_clock_ms"] = {"median": median(intervals) * 1000, "max": max(intervals) * 1000}
    return result
