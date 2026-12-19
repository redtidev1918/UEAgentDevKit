"""Exercise cancellation with synthetic processes, memory samples and a private ledger."""
import json
import subprocess
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from Tools.Hygiene import build_policy, build_watch as watch, host, jobs


LOG = ("Executing up to 1 actions based on MaxProcessorCount override\n"
       "Using Unreal Build Accelerator local executor to run 5 action(s)\n")


@pytest.fixture
def case(monkeypatch, tmp_path):
    monkeypatch.setattr(jobs, "root", lambda: tmp_path)
    monkeypatch.setattr(jobs, "identity", lambda pid: 55)
    monkeypatch.setattr(jobs, "boot", lambda: 5)
    monkeypatch.setattr(watch, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setattr(host, "sample", Mock(return_value={"available": 4 * host.GIB}))
    monkeypatch.setattr(build_policy, "available_bytes", Mock(return_value=host.GIB))
    log = tmp_path / "build.log"
    log.write_text(LOG)
    plan = dict(max_actions=1, targets={"Demo": "Development"}, monitor="minimal",
                pressure_action="warn", policy="balanced", memory_floor_bytes=host.GIB)
    child = Mock(pid=72)
    child.create_time.return_value = 59
    child.is_running.return_value = False
    process = Mock(pid=71, returncode=None)
    process.create_time.return_value = 55
    process.poll.side_effect = lambda: process.returncode
    process.is_running.side_effect = lambda: process.returncode is None
    process.children.return_value = [child]

    def wait(timeout):
        if process.returncode is None:
            raise subprocess.TimeoutExpired("mock", timeout)
        return process.returncode

    def cancel(args, **kwargs):
        assert args == ["taskkill", "/T", "/F", "/PID", "71"]
        process.returncode = 1
        return SimpleNamespace(returncode=0)

    process.wait.side_effect = wait
    monkeypatch.setattr(subprocess, "run", Mock(side_effect=cancel))
    monkeypatch.setattr(host, "psutil", SimpleNamespace(
        Process=Mock(return_value=process), wait_procs=Mock(return_value=([process, child], []))))

    def run(kind="build"):
        with jobs.Job(kind, plan=plan) as job:
            return watch.supervise(job, plan, log, process, Mock(), 30)

    return SimpleNamespace(run=run, plan=plan, log=log, process=process, child=child)


@pytest.mark.parametrize("kind", ["build", "automation"])
def test_floor_cancels_before_full_poll_and_records_alarm(case, kind):
    with pytest.raises(jobs.ControlledStop):
        case.run(kind)
    row = jobs.status()["latest"][0]
    assert row["state"] == "pressure_stopped" and not row["hold"]
    assert row["verification"] == "unverified" and row["child_exit"] == 1
    assert row["stopped_processes"] == [[71, 55], [72, 59]]
    assert row["minimum_available"] == row["stop_available"] == host.GIB
    data = json.loads((jobs.root() / (row["id"] + ".jsonl")).read_text())
    assert data["available"] == data["memory_floor_bytes"] == host.GIB and data["stop"]
    assert case.process.wait.call_args_list[0].args[0] == .2
    host.psutil.wait_procs.assert_called_once_with([case.process, case.child], timeout=2)
    host.sample.assert_not_called()
    subprocess.run.assert_called_once()


@pytest.mark.parametrize("partial", ["", "Using toolchain", LOG.splitlines()[0]])
def test_pressure_before_first_action_cannot_verify_the_build(case, partial):
    case.log.write_text(partial)
    with pytest.raises(jobs.ControlledStop):
        case.run()
    assert jobs.status()["latest"][0]["verification"] == "unverified"
    with pytest.raises(jobs.Unsafe):
        watch.Evidence().read(case.log, 1, final=True)


@pytest.mark.parametrize("survivor", [True, False])
def test_mac_requires_an_empty_process_group(case, monkeypatch, survivor):
    def killpg(pid, sig):
        assert pid == case.process.pid
        if sig:
            case.process.returncode = -sig
        elif not survivor:
            raise ProcessLookupError

    monkeypatch.setattr(watch.sys, "platform", "darwin")
    monkeypatch.setattr(watch.os, "killpg", killpg, raising=False)
    with pytest.raises(jobs.Unsafe) as caught:
        case.run()
    assert isinstance(caught.value, jobs.ControlledStop) is not survivor
    assert jobs.status()["latest"][0]["hold"] is survivor
    subprocess.run.assert_not_called()


@pytest.mark.parametrize("failure", ["probe", "pid", "unknown", "exit", "descendant",
                                     "taskkill", "cap", "log", "package", "missing"])
def test_uncertain_stops_still_hold(case, failure, monkeypatch):
    if failure == "probe":
        build_policy.available_bytes.return_value = host.UNKNOWN
    elif failure == "pid":
        case.process.create_time.return_value = 99
    elif failure == "unknown":
        monkeypatch.setattr(jobs, "identity", lambda pid: host.UNKNOWN)
    elif failure == "exit":
        case.process.returncode = 0
        host.sample.return_value = dict(available=host.GIB - 1)
    elif failure == "descendant":
        host.psutil.wait_procs.return_value = ([case.process], [case.child])
    elif failure == "taskkill":
        subprocess.run.side_effect = OSError("denied")
    elif failure == "cap":
        case.log.write_text(LOG.replace("1 actions", "4 actions"))
    elif failure == "log":
        case.log.write_text("[1/4] Compile Demo.cpp\n")
    elif failure == "missing":
        case.log.unlink()
    with pytest.raises(jobs.Unsafe) as caught:
        case.run("package" if failure == "package" else "build")
    assert not isinstance(caught.value, jobs.ControlledStop)
    assert jobs.status()["active"][0]["hold"]
    if failure in ("pid", "exit"):
        subprocess.run.assert_not_called()
    elif failure == "unknown":
        subprocess.run.assert_called_once()


@pytest.mark.parametrize("floor", [0, host.GIB])
def test_fast_probe_preserves_minimum_without_extra_full_samples(case, floor):
    case.plan["memory_floor_bytes"] = floor
    build_policy.available_bytes.return_value = 2 * host.GIB
    case.process.wait.side_effect = [subprocess.TimeoutExpired("mock", .2), 0]
    case.process.poll.side_effect = lambda: 0
    assert case.run() == 0
    assert build_policy.available_bytes.call_count == bool(floor)
    assert jobs.status()["latest"][0]["minimum_available"] == (2 if floor else 4) * host.GIB
    assert host.sample.call_count == (1 if floor else 2)
    subprocess.run.assert_not_called()


def test_sustained_pressure_records_trigger_sample(case, monkeypatch):
    case.plan.update(memory_floor_bytes=0, pressure_action="stop")
    monkeypatch.setattr(host, "sample", lambda: dict(available=100))
    ticks = iter(range(0, 600, 6))
    monkeypatch.setattr(watch, "time", SimpleNamespace(monotonic=lambda: next(ticks)))
    with pytest.raises(jobs.ControlledStop):
        with jobs.Job("automation", plan=case.plan) as job:
            watch.supervise(job, case.plan, case.log, case.process, Mock(), 500)
    rows = (jobs.root() / (job.row["id"] + ".jsonl")).read_text().splitlines()
    assert len(rows) == 3 and json.loads(rows[-1])["stop"] == "Sustained resource pressure"
    build_policy.available_bytes.assert_not_called()
