"""Compare two completed movement runs with identical project, profile and input path."""
import argparse
import json
from pathlib import Path


def load(folder, name):
    return json.loads((folder / name).read_text(encoding="utf-8-sig"))


def compare(before, after):
    manifests = [load(folder, "manifest.json") for folder in (before, after)]
    results = [load(folder, "result.json") for folder in (before, after)]
    for field in ("project", "profile"):
        if manifests[0][field] != manifests[1][field]:
            raise ValueError("Runs differ in " + field)
    if results[0]["input_path"] != results[1]["input_path"]:
        raise ValueError("Different input paths")
    if any(r["status"] not in ("PASS","FAIL") for r in results):
        raise ValueError("A completed game assertion is required for both runs")
    cm = [r["displacement_cm"] for r in results]
    return dict(before=before.name, after=after.name, status=[r["status"] for r in results],
                delta_cm=cm[1]-cm[0], displacement_cm=cm, threshold_cm=manifests[0]["profile"]["min_cm"],
                input=manifests[0]["profile"], rendered_frames=[r["frames"] for r in results])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(compare(args.before, args.after), indent=2))
    except (OSError, KeyError, ValueError) as exc:
        parser.exit(1, f"Comparison unavailable: {exc}\n")
