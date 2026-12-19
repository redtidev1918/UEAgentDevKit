"""Exercise real subprocess lifetimes with synthetic readings in a private ledger."""
import io
import json
import subprocess
import sys
from unittest.mock import Mock

import pytest

from Tools.Hygiene import build_policy, build_watch, host, jobs, storage


@pytest.fixture(autouse=True)
def ledger(monkeypatch, tmp_path):
    monkeypatch.setattr(jobs, "root", lambda: tmp_path / "ledger")


@pytest.mark.parametrize("exit_code", [0, 7])
def test_live_pressure_never_cancels_retries_or_holds(tmp_path, monkeypatch, capsys, exit_code):
    # A sample from a 16 GiB workstation followed by further pressure. No
    # physical memory is allocated to reproduce the readings.
    samples = iter([1572347904, 340 * 1024**2])
    monkeypatch.setattr(build_watch, "stop_owned", lambda *_: pytest.fail("unexpected cancellation"))
    monkeypatch.setattr(host, "sample", lambda: dict(
        available=next(samples, 1), pressure="critical", commit=99, commit_limit=100))
    plan = dict(targets={"Example": "Development"}, policy="conservative", max_actions=1,
                monitor="minimal", memory_warning_bytes=2400 * 1024**2)
    log = tmp_path / "build.log"
    log.write_text("Executing up to 1 actions based on MaxProcessorCount override\n"
                   "Using Unreal Build Accelerator local executor to run 1 action(s)\n")
    result = tmp_path / "finished"
    command = [sys.executable, "-c", "import pathlib, sys, time; time.sleep(1.6); "
               "pathlib.Path(sys.argv[1]).write_text('done'); sys.exit(int(sys.argv[2]))",
               str(result), str(exit_code)]
    other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        with jobs.Job("build", plan=plan) as job, subprocess.Popen(command) as child:
            assert build_watch.supervise(job, plan, log, child, Mock(), 20) == exit_code
        status = jobs.status()
        row = status["latest"][0]
        assert row["state"] == ("completed" if exit_code == 0 else "failed")
        assert result.read_text() == "done" and status["window"] == 1
        assert not status["active"] and not status["approval_required"] and not status["recovery_pending"]
        assert capsys.readouterr().err.count("Resource warning") == 1
        events = [json.loads(s) for s in (jobs.root() / (row["id"] + ".jsonl")).read_text().splitlines()]
        assert events[0]["available"] == 1572347904 and events[-1]["available"] < events[0]["available"]
        with jobs.Job("build", plan=plan) as following:
            subprocess.run([sys.executable, "-c", "pass"], check=True, timeout=10)
            following.update(exit=0)
        assert jobs.status()["latest"][0]["state"] == "completed"
        assert other.poll() is None
    finally:
        other.terminate()
        other.wait(timeout=10)


@pytest.mark.parametrize("fault", ["probe", "jsonl", "stderr", "module", "missing-log"])
def test_diagnostics_cannot_control_a_live_process(tmp_path, monkeypatch, fault):
    def failed(*args, **kw):
        raise OSError("observer offline")
    closed = io.StringIO()
    closed.close()
    monkeypatch.setattr(sys, "stderr", closed)
    monkeypatch.setattr(host, "sample", failed if fault == "probe" else lambda: dict(available=1))
    if fault == "jsonl":
        monkeypatch.setattr(build_watch, "record", failed)
    if fault == "module":
        monkeypatch.setattr(build_watch, "sample", failed)
    monkeypatch.setattr(build_watch, "stop_owned", lambda *_: pytest.fail("unexpected cancellation"))
    plan = dict(targets={"Demo": "Development"}, policy="balanced", max_actions=None,
                monitor="standard", memory_warning_bytes=2)
    log = tmp_path / "ubt.log"
    if fault != "missing-log":
        log.touch()
    with jobs.Job("build", plan=plan) as job, subprocess.Popen(
            [sys.executable, "-c", "import time; time.sleep(1.3)"]) as child:
        assert build_watch.supervise(job, plan, log, child, Mock(), 10) == 0
    assert job.row["state"] == "completed" and not jobs.status()["active"]
    if fault in ("jsonl", "module", "probe"):
        assert job.row["monitor_error"] == "OSError"
    else:
        assert job.row["warning"] == "low available RAM"

def test_acknowledged_memory_record_does_not_force_serial_recovery():
    row = dict(id="legacy", kind="build", state="interrupted", hold=True,
               reason="Managed build descendants remain after cancellation", stop_available=123)
    with jobs.database(True) as db:
        jobs.save(db, row)
    assert jobs.status()["approval_required"]
    jobs.acknowledge("legacy", True)
    status = jobs.status()
    assert not status["recovery_pending"] and not status["approval_required"]
    machine = dict(version="5.9.0", processes=[], physical=16 * host.GIB, available=1572347904,
                   volumes={k: dict(free=120 * host.GIB, external=False)
                            for k in ("project", "engine", "output", "temp")})
    plan = build_policy.decide(storage.DEFAULTS, machine, {"Demo": "Development"}, "build", history=status)
    assert plan["allowed"] and plan["max_actions"] is None
    jobs.report_freeze()
    assert jobs.status()["approval_required"]
