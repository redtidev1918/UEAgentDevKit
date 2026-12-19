"""Synthetic hosts and children only. No UE programs or live machine load tests."""
from argparse import Namespace
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest

import ueagent
from Tools.Hygiene import build_policy as policy, build_watch as watch, host, jobs, resources, storage
from Tools.Hygiene.host import GIB, UNKNOWN
REAL_PROBE = host.probe
REAL_SAMPLE = host.sample


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.delenv("UEAGENT_RESERVE_GIB", raising=False)
    monkeypatch.setattr(jobs, "root", lambda: tmp_path / "ledger")
    monkeypatch.setattr(jobs, "boot", lambda: 500)
    monkeypatch.setattr(jobs, "identity", lambda pid: 600)
    monkeypatch.setattr(host, "probe", lambda *a: machine(16, True))
    monkeypatch.setattr(host, "sample", lambda: dict(available=8 * GIB, at=1))
    monkeypatch.setattr(host, "WindowsCounters", lambda: UNKNOWN)


def machine(ram=64, external=False, warm=False):
    return dict(physical=ram * GIB, available=ram // 2 * GIB, version="5.9.0", processes=[],
                volumes={k: dict(free=120 * GIB, external=external)
                         for k in ("engine", "project", "output", "temp")},
                artifacts={k: dict(pch="candidate" if warm else "not_seen") for k in ("Demo", "DemoEditor")})


GAME = {"Demo": "Development"}
BOTH = dict(GAME, DemoEditor="Development")
LOG = ("Executing up to 1 actions based on MaxProcessorCount override\n"
       "Using Unreal Build Accelerator local executor to run 42 action(s)\n[1/42] Compile Demo.cpp\n")


def decide(data, targets=GAME, kind="build", **kw):
    return policy.decide(dict(storage.DEFAULTS, **kw), data, targets, kind)


@pytest.mark.parametrize("kind", ["automation", "plugin", "package", "uap", "build"])
def test_cold_build_does_not_compete_with_ubt(kind):
    data = machine(16, True)
    data.update(available=int(.8 * GIB), commit=99, commit_limit=100,
                processes=[dict(name="cl"), dict(name="flutter"), dict(name="link")])
    targets = BOTH if kind == "package" else GAME
    plan = decide(data, targets, kind, resourceMonitor="off")
    assert plan["allowed"] and plan["policy"] == "balanced"
    assert not plan["serial_targets"] and plan["max_actions"] is None
    assert {"external storage", "other compiler activity"} <= set(plan["risks"])
    if kind == "build":
        assert decide(data, maxParallelActions=2)["max_actions"] == 2
        assert decide(data, buildPolicy="conservative")["allowed"]

def test_warm_host_and_internal_storage():
    for ram in (16, 64):
        result = decide(machine(ram, warm=True))
        assert result["allowed"] and result["policy"] == "balanced"
        assert result["max_actions"] is None and not result["risks"].count("external storage")
    assert decide(machine(warm=True), BOTH, "package")["allowed"]
    assert not decide(machine(warm=True), BOTH, "package", maxParallelActions=2)["allowed"]
    assert not decide(machine(warm=True), BOTH, "package", serialTargets=True)["allowed"]


def test_bounded_pch_candidate(tmp_path, monkeypatch):
    monkeypatch.setattr(host.sys, "platform", "win32")
    folder = tmp_path / "Intermediate/Build/Win64/x64/Demo/Development/Engine"
    folder.mkdir(parents=True)
    (folder / "Unit.h.pch").write_bytes(b"test")
    assert host.artifacts(tmp_path / "Demo.uproject", "Demo", "Development")["pch"] == "candidate"
    assert host.artifacts(tmp_path / "Demo.uproject", "DemoEditor", "Development")["pch"] == "not_seen"


def test_unknown_critical_inputs_block():
    assert not decide(dict(machine(), version=UNKNOWN))["allowed"]
    assert not decide({"error": "probe timeout"})["allowed"]
    for key in ("processes", "physical", "available"):
        assert decide(dict(machine(), **{key: UNKNOWN}))["allowed"]
    assert decide(dict(machine(), pressure="critical"))["allowed"]


@pytest.mark.parametrize("system", ["win32", "darwin"])
def test_memory_models(system, monkeypatch):
    # Restore just the production sampler under a fully mocked OS.
    sample = REAL_SAMPLE
    monkeypatch.setattr(host.sys, "platform", system)
    monkeypatch.setattr(host, "psutil", SimpleNamespace(
        virtual_memory=lambda: SimpleNamespace(total=5, available=3),
        swap_memory=lambda: SimpleNamespace(used=2, sout=1), process_iter=lambda _: []))
    monkeypatch.setattr(host, "windows_commit", lambda: (4, 9))
    monkeypatch.setattr(host, "output", lambda *a: b"2")
    row = sample()
    if system == "darwin":
        assert row["pressure"] == "warning" and row["swap_used"] == 2 and row["commit"] == UNKNOWN
    else:
        assert row["commit"] == 4 and row["commit_limit"] == 9 and row["swap_used"] == UNKNOWN


def test_config_precedence_and_rollback(tmp_path):
    p = tmp_path / "Demo.uproject"
    (tmp_path / "UEAgentDevKit").mkdir()
    (tmp_path / "Config").mkdir()
    (tmp_path / "UEAgentDevKit/storage.json").write_text('{"buildPolicy":"balanced"}')
    path = tmp_path / "Config/UEAgentStorage.json"
    path.write_text('{"buildPolicy":"conservative"}')
    assert policy.settings(p, None)["buildPolicy"] == "conservative"
    assert policy.settings(p, Namespace(build_policy="performance"))["buildPolicy"] == "performance"
    path.write_text("{}")
    assert policy.settings(p, None)["buildPolicy"] == "balanced"
    with pytest.raises(ValueError):
        policy.settings(p, Namespace(max_actions=0))


def test_transaction_rechecks_after_planning(tmp_path):
    with jobs.Job("build") as first:
        first.running()
        with pytest.raises(ValueError, match="Resource gate"):
            with jobs.Job("obs"):
                pytest.fail()
        with pytest.raises(ValueError, match="live"):
            jobs.acknowledge(first.row["id"], True)
    with jobs.Job("obs"):
        pass
    assert not jobs.status()["active"]


@pytest.mark.parametrize("outcome", ["cancelled", "failed", "completed"])
def test_ordinary_termination(outcome):
    try:
        with jobs.Job("build") as job:
            if outcome == "cancelled":
                raise KeyboardInterrupt
            job.update(exit=int(outcome == "failed"))
    except KeyboardInterrupt:
        pass
    assert not jobs.status()["active"]
    assert jobs.status()["latest"][0]["state"] == outcome


@pytest.mark.parametrize("case", ["pid-reuse", "crashed", "reboot", "denied"])
def test_stale_owner_blocks_until_explicit_recovery(case, monkeypatch):
    job = jobs.Job("build")
    job.__enter__()
    job.running()
    monkeypatch.setattr(jobs, "identity", lambda pid: {"pid-reuse": 900, "crashed": None,
                                                        "reboot": 600, "denied": UNKNOWN}[case])
    if case == "reboot":
        monkeypatch.setattr(jobs, "boot", lambda: 700)
    row = jobs.status()["active"][0]
    assert row["state"] == ("unknown" if case == "denied" else "interrupted")
    with pytest.raises(ValueError, match="Resource gate"):
        with jobs.Job("build"):
            pytest.fail()
    with pytest.raises(ValueError):
        jobs.acknowledge(row["id"], False)
    jobs.acknowledge(row["id"], True)
    assert not jobs.status()["active"]
    with pytest.raises(ValueError):
        jobs.acknowledge(row["id"], True)


def test_surviving_child_blocks_ack(monkeypatch):
    job = jobs.Job("build")
    job.__enter__()
    job.running(SimpleNamespace(pid=77))
    monkeypatch.setattr(jobs, "identity", lambda pid: 600 if pid == 77 else None)
    assert jobs.status()["active"][0]["state"] == "running"
    with pytest.raises(ValueError):
        jobs.acknowledge(job.row["id"], True)


@pytest.mark.parametrize("text", ["-MaxParallelActions=1\n", LOG.replace("1 actions", "5 actions"),
                                   LOG.replace("local", "distributed"), "[1/42] Compile\n", ""])
def test_unverified_or_wrong_limit_fails(tmp_path, text):
    log = tmp_path / "log"
    log.write_text(text)
    with pytest.raises(jobs.Unsafe):
        watch.Evidence().read(log, 1)


def test_split_log_and_noop(tmp_path):
    log = tmp_path / "log"
    log.write_bytes(LOG[:20].encode())
    ev = watch.Evidence()
    with pytest.raises(jobs.Unsafe):
        ev.read(log, 1)
    log.write_bytes(LOG.encode())
    assert ev.read(log, 1) == "confirmed"
    assert ev.last_action == 1 and ev.total == 42
    log.write_text("Target is up to date\n")
    assert watch.Evidence().read(log, 1) == "no actions"


def test_repeated_pressure_is_recorded_without_intervention(tmp_path, monkeypatch):
    path = tmp_path / "samples"
    summary = {}
    for mib in [8000, 1499, 820, 300, 2048, 200]:
        monkeypatch.setattr(host, "sample", lambda: dict(available=mib * 1024**2, pressure="critical"))
        watch.sample(path, summary, 0, None)
    assert summary == {"minimum_available": 200 * 1024**2}
    assert len(path.read_text().splitlines()) == 6
    assert not jobs.status()["approval_required"]

@pytest.mark.parametrize("command", ["plan", "build", "run", "package"])
def test_read_only_preview(command, tmp_path, monkeypatch, capsys):
    project = tmp_path / "Demo.uproject"
    project.write_text("{}")
    if command == "package":
        args = ["hygiene", "package-build", str(project), "--dry-run"]
    elif command == "run":
        args = ["run", "--native", "--project", str(project), "--test", "Demo.Test", "--dry-run"]
    else:
        args = ["resources", command, str(project), "--target", "Demo", "--dry-run"]
    monkeypatch.setattr(sys, "argv", ["ueagent", *args])
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **kw: pytest.fail("unexpected process"))
    assert ueagent.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert result["max_actions"] is None
    assert not jobs.root().exists()


def test_simulated_run_build_and_editor(tmp_path, monkeypatch, capsys):
    from Tools.Hygiene import recovery, lifecycle, lfs
    project = tmp_path / "Demo.uproject"
    project.write_text('{"Modules":[{}]}')
    monkeypatch.setattr(recovery, "ART", tmp_path)
    monkeypatch.setattr(storage, "build_logs", lambda *a: tmp_path)
    monkeypatch.setattr(storage.VolumeBudget, "check", lambda *a: None)
    monkeypatch.setattr(lifecycle, "budget", lambda *a: None)
    monkeypatch.setattr(lifecycle, "begin", lambda *a: None)
    monkeypatch.setattr(lifecycle, "finish", lambda *a, **k: None)
    monkeypatch.setattr(lfs, "require_assets", lambda p: None)
    monkeypatch.setattr(ueagent, "inspect", lambda *a: dict(
        paths=dict(build="fake-build", editor="fake-editor", ubt="fake-ubt"),
        version="5.9.0", engine=str(tmp_path), missing=[], modules=[{}], editors=[]))
    commands = []

    def fake(argv, stdout, **kwargs):
        commands.append(argv)
        if "fake-build" in argv[:2]:
            stdout.write(LOG.encode())
            stdout.flush()
        elif argv[0] == "fake-editor":
            directory = Path(next(x.split("=", 1)[1] for x in argv if x.startswith("-ReportExportPath=")))
            directory.mkdir()
            (directory / "index.json").write_text('{"tests":[{"fullTestPath":"Demo.Test","state":"Success"}]}')
        else:
            pytest.fail(str(argv))
        return SimpleNamespace(pid=77, poll=lambda: 0, wait=lambda *a: 0)

    monkeypatch.setattr(subprocess, "Popen", fake)
    monkeypatch.setattr(sys, "argv", ["ueagent", "run", "--native", "--project", str(project),
                                     "--test", "Demo.Test", "--max-actions", "1"])
    assert ueagent.main() == 0
    assert "-MaxParallelActions=1" in commands[0]
    assert jobs.status()["latest"][0]["verification"] == "confirmed"


def test_other_cli_process_cannot_enter_while_job_active(tmp_path, monkeypatch):
    # A second Python interpreter competes for the same SQLite ledger.
    monkeypatch.setattr(jobs, "root", lambda: tmp_path / "UEAgentDevKit/Resources")
    monkeypatch.setattr(jobs, "identity", lambda pid: host.psutil.Process(pid).create_time())
    monkeypatch.setattr(jobs, "boot", host.psutil.boot_time)
    script = """from Tools.Hygiene.jobs import Job
with Job('build'):
    print('ok')
"""
    with jobs.Job("build") as job:
        job.running()
        result = subprocess.run([sys.executable, "-B", "-c", script], capture_output=True, timeout=15)
        assert result.returncode and b"Resource gate" in result.stderr
    assert subprocess.check_output([sys.executable, "-B", "-c", script], timeout=15).strip() == b"ok"


def test_reported_freeze_holds_across_commands(capsys):
    assert resources.main(["hold"]) == 0
    row = json.loads(capsys.readouterr().out)
    assert row["hold"]
    with pytest.raises(ValueError):
        with jobs.Job("render"):
            pytest.fail()
    assert resources.main(["acknowledge", row["id"], "--approved"]) == 0
    status = jobs.status()
    assert not status["active"] and not status["recovery_pending"]
    assert policy.decide(storage.DEFAULTS, machine(warm=True), GAME, "build", history=status)["max_actions"] is None


def test_bounded_observations(tmp_path, monkeypatch):
    path = tmp_path / "resource.jsonl"
    path.write_bytes(b"x" * 524288)
    monkeypatch.setattr(host, "sample", lambda: dict(available=1, processes=[{"name": "private"}]))
    watch.sample(path, {}, 0, None)
    assert path.with_suffix(".previous.jsonl").is_file()
    assert "private" not in path.read_text()


def test_cap_verification_after_exit_cannot_cancel_or_lock(tmp_path, monkeypatch):
    path = tmp_path / "build.log"
    path.write_text(LOG.replace("1 actions", "6 actions"))
    owned = SimpleNamespace(pid=70, wait=lambda timeout: 0, poll=lambda: 0)
    monkeypatch.setattr(watch, "stop_owned", lambda *_: pytest.fail("unexpected cancellation"))
    with pytest.raises(jobs.Unsafe):
        with jobs.Job("build") as job:
            watch.supervise(job, decide(machine(16), buildPolicy="conservative"), path, owned, None, 30)
    assert not jobs.status()["active"] and job.row["verification"] == "unverified"

def test_timeout_degrades_without_starting_ue(tmp_path, monkeypatch):
    def timeout(*a, **kw):
        assert kw["timeout"] <= 10
        raise subprocess.TimeoutExpired("mock", 1)
    monkeypatch.setattr(subprocess, "check_output", timeout)
    result = REAL_PROBE(tmp_path / "Sample.uproject", None, tmp_path, GAME)
    assert result["probe"] == UNKNOWN and not decide(result)["allowed"]
    folder = tmp_path / "Engine/Build"
    folder.mkdir(parents=True)
    (folder / "Build.version").write_text('{"MajorVersion":5,"MinorVersion":9,"PatchVersion":0}')
    monkeypatch.setattr(host.shutil, "disk_usage", lambda _: SimpleNamespace(free=100 * GIB))
    result = REAL_PROBE(tmp_path / "Sample.uproject", tmp_path, tmp_path, GAME)
    assert result["probe"] == UNKNOWN and result["version"] == "5.9.0"
    assert decide(result)["allowed"] and decide(result)["max_actions"] is None
    result["volumes"]["temp"]["free"] = 0
    assert not decide(result)["allowed"]


def test_explicit_unforwardable_package_cap_refused_before_stage(tmp_path, monkeypatch):
    from Tools.Hygiene import packages
    project = tmp_path / "Demo.uproject"
    project.write_text("{}")
    args = Namespace(project=project, engine=None, max_actions=2)
    monkeypatch.setattr(packages, "_build", lambda *a: pytest.fail("UAT must not run"))
    with pytest.raises(ValueError, match="UAT cannot guarantee"):
        packages.build(project, tmp_path, args, {})


def test_manual_performance_overlap_requires_both_opt_ins():
    plan = decide(machine(warm=True), buildPolicy="performance", allowHeavyOverlap=True)
    with jobs.Job("build", plan=plan):
        with jobs.Job("build", plan=plan):
            with pytest.raises(ValueError):
                with jobs.Job("obs"):
                    pytest.fail()
