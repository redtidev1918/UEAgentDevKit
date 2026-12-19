"""A pressure stop must not count as an abandoned process or an accepted build."""
from argparse import Namespace

import pytest

import ueagent
from Tools.Hygiene import build_policy, build_retry, host, jobs, resources


@pytest.fixture
def project(tmp_path, monkeypatch):
    path = tmp_path / "Example.uproject"
    path.write_text("{}")
    monkeypatch.setattr(jobs, "root", lambda: tmp_path / "jobs")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.delenv("UEAGENT_RESERVE_GIB", raising=False)
    machine = dict(version="5.9.0", available=8 * host.GIB, physical=32 * host.GIB,
                   processes=[], volumes={k: dict(free=128 * host.GIB, external=False)
                                          for k in ("engine", "project", "output", "temp")})
    monkeypatch.setattr(host, "probe", lambda *args: machine.copy())
    monkeypatch.setattr(host, "sample", lambda: machine.copy())
    return path


@pytest.fixture
def clock(monkeypatch):
    times = [0]
    monkeypatch.setattr(build_retry, "time", Namespace(monotonic=lambda: times[0],
                                                       sleep=lambda s: times.__setitem__(0, times[0] + s)))
    return times


def test_stable_window_resets_on_competition_or_dip(project, clock, monkeypatch):
    def sample():
        t = clock[0]
        return dict(available=(5 if t == 6 else 8) * host.GIB,
                    processes=[dict(name="cl")] if t == 14 else [])
    monkeypatch.setattr(host, "sample", sample)
    build_retry.wait_for_headroom(8 * host.GIB)
    assert clock[0] == 25
    with pytest.raises(ValueError, match="stabilize"):
        build_retry.wait_for_headroom(9 * host.GIB, timeout=12)


@pytest.mark.parametrize("retry,again", [(False, False), (True, False), (True, True)])
def test_controlled_stop_is_local_to_one_invocation(project, clock, monkeypatch, retry, again):
    attempts = []
    def compile_one(args, plan):
        with jobs.Job("build", project, plan) as job:
            attempts.append(job.row["id"])
            if len(attempts) == 1 or again:
                raise jobs.ControlledStop("pressure")
            assert plan["retry_of"] == attempts[0] and not plan["retry_on_pressure"]
            assert plan["policy"] == "conservative" and plan["max_actions"] == 1
            assert plan["memory_floor_bytes"] == 2345 * 1024**2
            job.update(verification="confirmed")
            return 0
    monkeypatch.setattr(resources, "compile_one", compile_one)
    args = ["build", str(project), "--target", "Example", "--memory-floor-mib", "2345"]
    assert resources.main(args + (["--retry-on-pressure"] if retry else [])) == int(not retry or again)
    assert len(set(attempts)) == len(attempts) == (2 if retry else 1)
    result = jobs.status()
    assert not result["approval_required"] and not result["active"] and not result["recovery_pending"]
    assert result["conservative_next"] == (not retry or again)
    assert result["counts"]["pressure_stopped"] == (2 if again else 1)
    assert result["latest"][0].get("retry_of") == (attempts[0] if retry else None)
    assert resources.main(["plan", str(project), "--target", "Example"]) == 0


@pytest.mark.parametrize("cold", [False, True])
def test_native_retry_preserves_strict_identity(project, clock, monkeypatch, cold):
    calls = []
    def execute(args, path, plan, job, *, expected):
        calls.append(job.row["id"])
        if len(calls) == 1:
            job.update(cold_binding=cold)
            raise jobs.ControlledStop("pressure")
        assert plan["retry_of"] == calls[0]
        return 0
    monkeypatch.setattr(ueagent, "_execute", execute)
    args = Namespace(project=project, engine=None, native=True, target=None,
                     test="Example.Map", retry_on_pressure=True)
    if cold:
        with pytest.raises(ValueError, match="clean workspace"):
            ueagent.execute(args)
        assert len(calls) == 1
    else:
        assert ueagent.execute(args) == 0
        assert len(calls) == 2
    assert not jobs.status()["active"]


@pytest.mark.parametrize("error", [jobs.Unsafe, ValueError])
def test_errors_never_retry(project, clock, error):
    def attempt(plan):
        with jobs.Job("build", project, plan):
            raise error("unexpected failure")
    with pytest.raises(error):
        build_retry.run(None, {"retry_on_pressure": True}, attempt)
    current = jobs.status()
    assert current["approval_required"] == (error is jobs.Unsafe)
    assert current["window"] == 1 and clock[0] == 0


def test_retry_refuses_a_new_hold_or_failed_replan(project, clock, monkeypatch):
    attempts = []
    def attempt(plan):
        with jobs.Job("build", project, plan):
            attempts.append(plan)
            raise jobs.ControlledStop("pressure")
    monkeypatch.setattr(build_policy, "plan", lambda *a: dict(allowed=False, blocked=["low disk"]))
    args = Namespace(project=project, engine=None)
    with pytest.raises(ValueError, match="low disk"):
        build_retry.run(args, dict(host=dict(available=8 * host.GIB), retry_on_pressure=True,
                                   kind="build", targets={"Example": "Development"}), attempt)
    assert len(attempts) == 1
    jobs.report_freeze()
    with pytest.raises(ValueError, match="incident"):
        build_retry.wait_for_headroom(8 * host.GIB)
    assert jobs.status()["approval_required"]
