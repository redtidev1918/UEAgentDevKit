"""Isolated job ledger. No engine, shared job records or host pressure."""
import json
import subprocess
from types import SimpleNamespace

import pytest

from Tools.Hygiene import build_policy, host, jobs, storage


@pytest.fixture(autouse=True)
def ledger(tmp_path, monkeypatch):
    monkeypatch.setattr(jobs, "root", lambda: tmp_path / "ledger")
    monkeypatch.setattr(jobs, "identity", lambda pid: 10 if pid > 0 else None)
    monkeypatch.setattr(jobs, "boot", lambda: 5)


@pytest.mark.parametrize("stage,code", [("Compile", 6), ("UHT", 5), ("Link", 1120)])
def test_tool_failure_does_not_gate_the_next_build(tmp_path, stage, code):
    project = tmp_path / "Demo.uproject"
    for _ in range(2):
        with jobs.Job("build", project) as job:
            job.running(stage=stage)
            job.update(exit=code)
        status = jobs.status()
        assert status["latest"][0]["state"] == "failed"
        assert status["latest"][0]["exit"] == code
        assert not status["approval_required"] and not status["recovery_pending"]
    with jobs.Job("build", project):
        pass
    assert jobs.status()["consecutive_failures"] == 0


@pytest.mark.parametrize("error,state", [
    (KeyboardInterrupt(), "cancelled"),
    (subprocess.TimeoutExpired("UBT", 10), "cancelled"),
    (jobs.Unsafe("Requested concurrency unverified"), "failed"),
    (ValueError("Module verification failed"), "failed"),
])
def test_confirmed_exit_never_needs_acknowledgement(error, state):
    with pytest.raises(type(error)):
        with jobs.Job("automation") as job:
            job.running(SimpleNamespace(pid=42, poll=lambda: 1))
            raise error
    status = jobs.status()
    assert status["latest"][0]["state"] == state
    assert not status["active"] and not status["approval_required"]
    with jobs.Job("build"):
        pass


@pytest.mark.parametrize("error,code", [(KeyboardInterrupt(), None), (jobs.Unconfirmed("tree unknown"), 0)])
def test_unconfirmed_writer_requires_review(error, code):
    with pytest.raises(type(error)):
        with jobs.Job("build") as job:
            job.running(SimpleNamespace(pid=42, poll=lambda: code))
            raise error
    assert jobs.status()["approval_required"]
    with pytest.raises(ValueError, match="still running"):
        jobs.acknowledge(job.row["id"], True)


def test_missing_completion_is_not_success():
    with pytest.raises(jobs.Unconfirmed):
        with jobs.Job("build") as job:
            job.running(SimpleNamespace(pid=42, poll=lambda: None))
    assert jobs.status()["latest"][0]["state"] == "unknown"


def test_legacy_final_sample_is_a_failure_not_a_hold():
    original = dict(id="old", kind="build", state="interrupted", stage="build", hold=True,
                    owner=(-1, 10), child=(-2, 10), exit=0,
                    reason="Sustained resource pressure. Inspect samples before resuming")
    with jobs.database(True) as db:
        jobs.save(db, original)
    status = jobs.status()
    assert status["latest"][0]["state"] == "failed"
    assert not status["approval_required"] and not status["active"]
    with jobs.Job("build"):
        pass
    with jobs.database() as db:
        assert json.loads(db.execute("SELECT data FROM jobs WHERE id='old'").fetchone()[0])["hold"]


@pytest.mark.parametrize("change", [
    {"exit": None}, {"child": None}, {"child": (12, 10)}, {"owner": (10, 10)}, {"child": (12, host.UNKNOWN)},
    {"reason": "Managed build descendants remain after cancellation", "stop_available": 1024},
    {"kind": "reported-freeze"}, {"stage": "automation"},
])
def test_legacy_memory_note_cannot_hide_a_real_incident(change):
    row = dict(id="old", kind="build", state="interrupted", stage="build", hold=True,
               owner=(-1, 10), child=(-2, 10), exit=1, reason="Monitoring failed during conservative build")
    with jobs.database(True) as db:
        jobs.save(db, {**row, **change})
    assert jobs.status()["approval_required"]


def test_recorded_freeze_is_not_silently_cleared_by_build_history():
    with jobs.Job("build") as job:
        incident = jobs.report_freeze()
        job.update(exit=0, verification="confirmed")
    assert jobs.status()["recovery_pending"]
    jobs.acknowledge(incident["id"], True)
    status = jobs.status()
    assert not status["active"] and not status["recovery_pending"]
    assert status["counts"]["interrupted"] == 1


def test_transaction_excludes_only_same_known_directory_even_with_opt_in(tmp_path):
    first = tmp_path / "A" / "First.uproject"
    other = tmp_path / "B" / "Other.uproject"
    alias = tmp_path / "B" / ".." / "A" / "Alias.uproject"
    with jobs.Job("build", first, plan={"overlap": True}) as active:
        with jobs.Job("package", other):
            pass
        assert not jobs.conflicts(active.row, other)
        assert jobs.conflicts(active.row, alias, overlap=True)
        with pytest.raises(ValueError, match="Resource gate"):
            with jobs.Job("plugin", alias, plan={"overlap": True}):
                pytest.fail("The projects share a build directory")
        assert jobs.conflicts(active.row, None)
        assert jobs.conflicts({"project": active.row["project"]}, first)
        assert jobs.conflicts({"project": jobs.fingerprint(None)}, first)
        assert not jobs.conflicts({"project": active.row["project"]}, other)
        assert jobs.conflicts({"hold": True, "overlap": True}, other, overlap=True)


def test_preview_and_transaction_agree_during_another_project_build(tmp_path):
    machine = dict(version="5.9.0", physical=16 * host.GIB, available=int(.8 * host.GIB),
                   processes=[{"name": "cl"}], pressure="critical", commit=99, commit_limit=100,
                   volumes={key: dict(free=100 * host.GIB, external=True)
                            for key in ("project", "engine", "output", "temp")})
    first = tmp_path / "A" / "Demo.uproject"
    second = tmp_path / "B" / "Demo.uproject"

    def preview(project):
        return build_policy.decide(storage.DEFAULTS, machine, {"Demo": "Development"}, "build",
                                   history=jobs.status(), project=project)

    with jobs.Job("build", first):
        assert not preview(first)["allowed"]
        plan = preview(second)
        assert plan["allowed"] and plan["max_actions"] is None
        with jobs.Job("build", second, plan):
            assert not preview(second)["allowed"]
    assert preview(first)["allowed"] and preview(second)["allowed"]
