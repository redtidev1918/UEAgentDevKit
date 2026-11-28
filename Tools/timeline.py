"""Index the observations and images actually present in one saved run."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import re


def timeline(root, profile, run_id):
    rows = defaultdict(lambda: {"events": [], "images": []})
    warnings = []
    requests = set()
    sample_frames = set()
    matches = set()
    if "events" in profile:
        path = root / profile["events"]
        previous_time = None
        previous_frame = -1
        with path.open(encoding="utf-8-sig") as stream:
            for line_no, line in enumerate(stream, 1):
                try:
                    event = json.loads(line)
                    frame = event[profile["frame_field"]]
                    if type(frame) is not int or frame < 0:
                        raise ValueError("invalid frame index")
                    kind = event[profile["type_field"]]
                    if not isinstance(kind, str):
                        raise ValueError("invalid event type")
                except (KeyError, ValueError, TypeError) as error:
                    warnings.append(f"line {line_no}: {error}")
                    continue
                if frame < previous_frame:
                    warnings.append(f"out of order frame at line {line_no}")
                previous_frame = frame
                clock = event.get(profile.get("time_field"))
                if clock is not None:
                    if not isinstance(clock, (int, float)) or not math.isfinite(clock):
                        warnings.append(f"invalid clock at line {line_no}")
                    else:
                        if previous_time is not None and clock < previous_time:
                            warnings.append(f"clock regressed at line {line_no}")
                        previous_time = clock
                if kind == profile.get("sample_kind"):
                    if frame in sample_frames:
                        warnings.append(f"duplicate sample at frame {frame}")
                    sample_frames.add(frame)
                source_line = event.get("line")
                fields = {k:event[k] for k in profile["include"] if k in event}
                rows[frame]["events"].append(dict(kind=kind, source_line=line_no, fields=fields))
                action = event.get("input")
                if action is not None and not isinstance(action, dict):
                    warnings.append(f"invalid input at line {line_no}")
                elif action and action.get("action") == "screenshot":
                    if type(source_line) is not int:
                        warnings.append(f"missing screenshot source line at {line_no}")
                    else:
                        if (frame, source_line) in requests:
                            warnings.append(f"duplicate screenshot request at {line_no}")
                        requests.add((frame, source_line))
    pattern = re.compile(profile["image_pattern"])
    images = []
    for path in sorted(root.glob(profile["image_glob"])):
        match = pattern.fullmatch(path.name)
        if not match:
            warnings.append(f"unrecognized image: {path.name}")
            continue
        tags = match.groupdict()
        data = path.read_bytes()
        if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
            warnings.append(f"invalid PNG header: {path.name}")
            continue
        entry = dict(file=path.name, sha256=sha256(data).hexdigest(), tags=tags)
        images.append(entry)
        if tags.get("frame") is not None:
            frame = int(tags["frame"])
            key = (frame, int(tags["line"]) if tags.get("line") else None)
            if key in matches:
                warnings.append(f"duplicate image key {key}")
            matches.add(key)
            rows[frame]["images"].append(path.name)
            if requests and key not in requests:
                warnings.append(f"image without matching request: {path.name}")
    for missing in sorted(requests - matches):
        warnings.append(f"missing image for request {missing}")
    if not images:
        warnings.append("no images matched")
    stride = profile.get("sample_stride")
    if stride and sample_frames:
        ordered = sorted(sample_frames)
        for left, right in zip(ordered, ordered[1:]):
            if right-left > stride:
                warnings.append(f"sample gap between {left} and {right} (expected stride {stride})")
    return dict(run_id=run_id, root=str(root), basis=profile["basis"], seed=profile.get("seed"),
                source=profile.get("source"), images=images, warnings=warnings,
                frames=[dict(frame=k, **v) for k,v in sorted(rows.items())])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    if not root.is_dir():
        parser.error("root must be a run directory")
    data = timeline(root, json.loads(args.profile.read_text(encoding="utf-8")), args.run_id)
    with args.output.open("x", encoding="utf-8") as output:
        json.dump(data, output, ensure_ascii=False, indent=2)
    print(json.dumps({"frames":len(data["frames"]), "images":len(data["images"]), "warnings":data["warnings"]}))
    raise SystemExit(int(bool(data["warnings"])))
