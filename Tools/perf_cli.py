"""Compare event-aligned Unreal Insights exports, without opening a project."""

import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import statistics

from Tools.perf import analyze


SCHEMA = "ueagent.perf.sample.v1"
REQUIRED = {"hardware", "engine", "configuration", "resolution", "map", "input",
            "warmup", "cache", "capture"}
QUERY = ("event", "thread", "frame_track", "occurrence", "wait", "start_event")


def read_object(path):
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: expected JSON object")
    return value


def nonempty(value):
    return isinstance(value, str) and value.strip()


def context(data):
    if not isinstance(data, dict) or not nonempty(data.get("artifact")):
        raise ValueError("Provide --context with artifact and conditions for every sample")
    conditions = data.get("conditions")
    if not isinstance(conditions, dict) or not REQUIRED.issubset(conditions):
        raise ValueError("Required conditions: " + ", ".join(sorted(REQUIRED)))
    if not all(nonempty(k) and nonempty(v) for k, v in conditions.items()):
        raise ValueError("Condition names and values must be nonempty strings")
    return {"artifact": data["artifact"], "conditions": conditions}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def sample(args):
    query = {key: getattr(args, key) for key in QUERY}
    info = context(read_object(args.context)) if args.context else None
    metrics = analyze(args.frames, args.events, **query)
    return {"schema": SCHEMA, "query": query, "context": info, "metrics": metrics,
            "frames_sha256": digest(args.frames), "events_sha256": digest(args.events)}


def checked_metrics(row):
    q = row.get("query")
    if row.get("schema") != SCHEMA or not isinstance(q, dict) or set(q) != set(QUERY):
        raise ValueError(f"Expected a {SCHEMA} sample")
    if (not all(nonempty(q[k]) for k in ("event", "thread", "frame_track"))
            or type(q["occurrence"]) is not int or q["occurrence"] < 1
            or any(q[k] is not None and not nonempty(q[k]) for k in ("wait", "start_event"))):
        raise ValueError("Invalid event selection")
    keys = {"frame_ms", "event_ms"}
    if q["wait"]:
        keys.update(("wait_frame_ms", "wait_before_ms", "wait_during_ms", "wait_after_ms"))
    if q["start_event"]:
        keys.add("start_to_event_end_ms")
        if q["wait"]:
            keys.add("wait_start_to_event_end_ms")
    data = row.get("metrics")
    if not isinstance(data, dict) or not nonempty(data.get("frame")):
        raise ValueError("Missing frame")
    for k in keys:
        value = data.get(k)
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError(f"Invalid or missing timing: {k}")
    return {k: data[k] for k in sorted(keys)}


def compare(before, after):
    if not before or not after:
        raise ValueError("Both groups require samples")
    seen = set()
    result = {"schema": "ueagent.perf.comparison.v1", "scope": "CPU observations only",
              "artifact_verification": "not performed"}
    for group, rows in (("before", before), ("after", after)):
        samples = []
        sources = []
        for row in rows:
            values = checked_metrics(row)
            info = context(row.get("context"))
            if result.setdefault("query", row["query"]) != row["query"]:
                raise ValueError("Event selection differs between samples")
            conditions = info["conditions"]
            baseline = result.setdefault("conditions", conditions)
            if baseline != conditions:
                changed = [k for k in baseline.keys() | conditions.keys()
                           if baseline.get(k) != conditions.get(k)]
                raise ValueError("Mismatched conditions: " + ", ".join(sorted(changed)))
            if samples and artifact != info["artifact"]:
                raise ValueError(f"Mixed artifacts within {group}")
            artifact = info["artifact"]
            for key in ("frames_sha256", "events_sha256"):
                value = row.get(key)
                if not isinstance(value, str) or not re.fullmatch("[0-9a-f]{64}", value):
                    raise ValueError(f"Missing or invalid {key}")
                if (key, value) in seen:
                    raise ValueError(f"Repeated export: {key}={value}")
                seen.add((key, value))
            samples.append(values)
            sources.append({k: row[k] for k in ("frames_sha256", "events_sha256")})
        result[group] = {"artifact": artifact, "count": len(samples), "sources": sources,
                         "median": {k: round(statistics.median(s[k] for s in samples), 5)
                                    for k in samples[0]}}
    a, b = result["before"]["median"], result["after"]["median"]
    result["delta_ms"] = {k: round(b[k] - a[k], 5) for k in a}
    return result


def main(argv):
    parser = argparse.ArgumentParser(prog="ueagent perf", description=__doc__)
    commands = parser.add_subparsers(required=True, dest="command")
    measure = commands.add_parser("analyze", help="Measure one event and its enclosing frame")
    measure.add_argument("--frames", type=Path, required=True)
    measure.add_argument("--events", type=Path, required=True)
    measure.add_argument("--event", required=True, help="Exact target timer name")
    measure.add_argument("--thread", default="GameThread")
    measure.add_argument("--frame-track", default="Game Frames")
    measure.add_argument("--occurrence", type=int, default=1, help="One-based occurrence")
    wait = measure.add_mutually_exclusive_group()
    wait.add_argument("--wait", default="MainThreadWaitingOnAsyncLoadingThread")
    wait.add_argument("--no-wait", action="store_const", const=None, dest="wait")
    measure.add_argument("--start-event", help="Measure from an earlier timer start")
    measure.add_argument("--context", type=Path, help="Artifact and conditions JSON for comparison")
    diff = commands.add_parser("compare", help="Compare compatible sample medians (after minus before)")
    for group in ("before", "after"):
        diff.add_argument("--" + group, type=Path, nargs="+", required=True)
    for command in (measure, diff):
        command.add_argument("--output", type=Path, help="Create a new JSON file instead of stdout")
    args = parser.parse_args(argv)
    try:
        if args.command == "analyze":
            data = sample(args)
        else:
            data = compare([read_object(p) for p in args.before], [read_object(p) for p in args.after])
        text = json.dumps(data, indent=2, allow_nan=False)
        if args.output:
            with args.output.open("x", encoding="utf-8") as dest:
                dest.write(text + "\n")
        else:
            print(text)
        return 0
    except (ValueError, OSError, OverflowError) as exc:
        print(json.dumps({"status": "ERROR", "error": str(exc)}))
        return 1
