"""Offline CLI coverage, including comparison refusal and read-only inputs."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

from Tools.perf_cli import main, REQUIRED


def run_sample(folder, name, duration, artifact):
    folder.mkdir(exist_ok=True)
    header = "ThreadName,ThreadId,TimerName,StartTime,EndTime\n"
    frames = folder / f"{name}-frames.csv"
    frames.write_text(header + f"Game Frames,2,{name},0,{duration}\n")
    events = folder / f"{name}-events.csv"
    events.write_text(header + f"GameThread,1,Render,0,{duration/2}\n")
    info = {"conditions": dict.fromkeys(REQUIRED, "fixed"), "artifact": artifact}
    context = folder / "input.json"
    context.write_text(json.dumps(info))
    output = folder / f"{name}.json"
    args = ["analyze", "--frames", str(frames), "--events", str(events), "--event", "Render",
            "--no-wait", "--context", str(context), "--output", str(output)]
    assert main(args) == 0
    assert main(args) == 1  # do not clobber an existing report
    return str(output)


def test_medians_and_signed_delta(tmp_path, capsys):
    a = [run_sample(tmp_path, str(i), i/1000, "v1") for i in (10, 12, 100)]
    b = [run_sample(tmp_path, str(i), i/1000, "v2") for i in (7, 9)]
    capsys.readouterr()
    assert main(["compare", "--before", *a, "--after", *b]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["before"]["median"]["frame_ms"] == 12
    assert data["after"]["count"] == 2
    assert data["delta_ms"] == {"frame_ms": -4, "event_ms": -2}
    assert main(["compare", "--before", *a, "--after", *b, a[0]]) == 1
    assert main(["compare", "--before", *a, b[0], "--after", b[1]]) == 1


@pytest.mark.parametrize("problem", ["map", "extra", "artifact", "event", "empty", "missing",
                                    "digest", "duplicate", "negative", "nan", "badjson", "schema"])
def test_incomparable(tmp_path, capsys, problem):
    a = run_sample(tmp_path, "a", 1, "same")
    b = run_sample(tmp_path, "b", 2, "same")
    data = json.loads(Path(b).read_text())
    if problem in ("map", "extra"):
        data["context"]["conditions"][problem] = "different"
    elif problem == "artifact":
        data["context"]["artifact"] = ""
    elif problem == "event":
        data["query"]["event"] = "Other"
    elif problem == "empty":
        data["context"] = None
    elif problem == "missing":
        del data["context"]["conditions"]["input"]
    elif problem == "digest":
        del data["events_sha256"]
    elif problem == "duplicate":
        data["events_sha256"] = json.loads(Path(a).read_text())["events_sha256"]
    elif problem in ("negative", "nan"):
        data["metrics"]["event_ms"] = -1 if problem == "negative" else float("nan")
    elif problem == "schema":
        del data["schema"]
    Path(b).write_text(json.dumps(data) if problem != "badjson" else "[")
    capsys.readouterr()
    assert main(["compare", "--before", a, "--after", b]) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "ERROR"


def test_public_command(tmp_path):
    result = subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1] / "ueagent.py"),
                             "perf", "analyze", "--frames", "missing", "--events", "missing",
                             "--event", "Unknown"], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 1
    assert json.loads(result.stdout)["status"] == "ERROR"
