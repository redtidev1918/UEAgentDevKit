"""Exercise opt-in UBT controls without probing the live host or starting UE."""
import json
import subprocess
import sys
from types import SimpleNamespace

import pytest

import ueagent
from Tools.Hygiene import build_policy as policy, host, jobs, resources, storage


WARNING_MIB = 1875
WARNING = WARNING_MIB * 1024**2
FLAGS = ["--memory-warning-mib", str(WARNING_MIB), "--no-uba-detour"]


@pytest.fixture
def project(tmp_path, monkeypatch):
    project = tmp_path / "Sample.uproject"
    project.write_text("{}")
    machine = dict(platform="win32", version="5.9.0", available=8 * host.GIB, physical=32 * host.GIB,
                   processes=[], volumes={key: dict(free=128 * host.GIB, external=False)
                                          for key in ("project", "engine", "temp", "output")})
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.delenv("UEAGENT_RESERVE_GIB", raising=False)
    monkeypatch.setattr(host, "probe", lambda *a: machine)
    monkeypatch.setattr(jobs, "root", lambda: tmp_path / "ledger")
    monkeypatch.setattr(subprocess, "Popen", lambda *a, **kw: pytest.fail("unexpected subprocess"))
    return project


def invoke(monkeypatch, capsys, args, code=0):
    monkeypatch.setattr(sys, "argv", ["ueagent", *args])
    assert ueagent.main() == code
    return json.loads(capsys.readouterr().out.splitlines()[-1])


def command(project, plan):
    env = dict(paths=dict(build="Build.bat", ubt="UnrealBuildTool.dll"),
               engine=str(project.parent), version="5.9.0")
    return resources.build_args(env, project, next(iter(plan["targets"])), "Development",
                                project.with_suffix(".log"), plan)


@pytest.mark.parametrize("op", ["run", "plan", "build"])
def test_direct_controls_flow_to_plan_and_ubt(project, monkeypatch, capsys, op):
    args = (["run", "--native", "--project", str(project), "--test", "Sample.Test", "--target", "SampleEditor"]
            if op == "run" else ["resources", op, str(project), "--target", "Sample"])
    plan = invoke(monkeypatch, capsys, [*args, "--dry-run", "--max-actions", "1", *FLAGS])
    assert plan["allowed"] and plan["no_uba_detour"] and plan["pressure_action"] == "warn"
    assert plan["memory_warning_bytes"] == WARNING
    monkeypatch.setattr(resources, "sys", SimpleNamespace(platform="win32"))
    argv = command(project, plan)
    assert argv.count("-UBANoDetour") == 1 and "-MaxParallelActions=1" in argv
    assert set(FLAGS).isdisjoint(argv)
    assert not jobs.root().exists()


def test_controls_are_default_off_and_zero_is_explicitly_disabled(project, monkeypatch, capsys):
    args = ["resources", "plan", str(project), "--target", "Sample", "--monitor", "off"]
    plan = invoke(monkeypatch, capsys, args)
    assert plan == invoke(monkeypatch, capsys, [*args, "--memory-warning-mib", "0"])
    assert not plan["no_uba_detour"] and plan["memory_warning_bytes"] == 0
    assert "-UBANoDetour" not in command(project, plan)


def test_installed_ubt_receives_only_the_official_switch(project, monkeypatch, capsys):
    engine = project.parent / "Engine"
    runtime = engine / "Binaries/ThirdParty/DotNet/8.0/win-x64/dotnet.exe"
    runtime.parent.mkdir(parents=True)
    runtime.touch()
    (engine / "Build").mkdir()
    (engine / "Build/InstalledBuild.txt").touch()
    args = ["resources", "plan", str(project), "--target", "Sample", "--no-uba-detour"]
    plan = invoke(monkeypatch, capsys, args)
    monkeypatch.setattr(resources, "sys", SimpleNamespace(platform="win32"))
    argv = command(project, plan)
    assert argv[:2] == [str(runtime), "UnrealBuildTool.dll"]
    assert argv[-1] == "-UBANoDetour" and "-NoUBA" not in argv
    assert not list(engine.rglob("BuildConfiguration.xml"))
    monkeypatch.setattr(resources, "sys", SimpleNamespace(platform="darwin"))
    with pytest.raises(ValueError, match="Windows UE 5.9"):
        command(project, plan)


@pytest.mark.parametrize("available", [WARNING + 1, WARNING, WARNING - 1, 0, host.UNKNOWN, None])
def test_warning_never_changes_user_concurrency(project, monkeypatch, capsys, available):
    host.probe().update(available=available, pressure="critical", commit=99, commit_limit=100)
    args = ["resources", "plan", str(project), "--target", "Sample", "--max-actions", "6",
            "--memory-warning-mib", str(WARNING_MIB), "--monitor", "off"]
    plan = invoke(monkeypatch, capsys, args)
    assert plan["allowed"] and plan["policy"] == "balanced" and plan["max_actions"] == 6
    assert plan["pressure_action"] == "warn"
    assert plan["host"]["commit"] == 99 and "memory pressure" in plan["risks"]
    warned = any("--memory-warning-mib" in risk for risk in plan["risks"])
    assert warned == (isinstance(available, int) and available <= WARNING)
    if not isinstance(available, int):
        assert "host memory unavailable" in plan["risks"]
    assert "-MaxParallelActions=6" in command(project, plan)


@pytest.mark.parametrize("kind", ["package", "plugin"])
def test_memory_alone_does_not_block_uat(project, kind):
    targets = {"Sample": "Shipping", "SampleEditor": "Development"}
    host.probe().update(available=0, physical=host.UNKNOWN, pressure="critical", commit_limit=host.UNKNOWN)
    plan = policy.decide(dict(storage.DEFAULTS, resourceMonitor="off"), host.probe(), targets, kind)
    assert plan["allowed"] and plan["risks"] and plan["max_actions"] is None
    assert plan["policy"] == "balanced" and not plan["serial_targets"]


def test_legacy_stop_config_is_advisory_without_rewriting(project, monkeypatch, capsys):
    assert storage.DEFAULTS["pressureAction"] == "warn"
    config = project.parent / "Config/UEAgentStorage.json"
    config.parent.mkdir()
    original = '{"pressureAction":"stop"}'
    config.write_text(original)
    assert storage.policy(project)["pressureAction"] == "warn"
    host.probe().update(available=1)
    args = ["resources", "plan", str(project), "--target", "Sample", "--build-policy", "conservative"]
    plan = invoke(monkeypatch, capsys, args)
    assert plan["allowed"] and plan["pressure_action"] == "warn" and plan["max_actions"] == 1
    assert config.read_text() == original


def test_no_builtin_ram_threshold(project):
    machine = host.probe()
    targets = {"Sample": "Development"}
    baseline = policy.decide(storage.DEFAULTS, machine, targets, "build")
    low = policy.decide(storage.DEFAULTS, dict(machine, available=1, physical=1024), targets, "build")
    assert low["risks"] == baseline["risks"]
    assert low["allowed"] and low["policy"] == "balanced" and low["max_actions"] is None


def test_legacy_pressure_flags_are_only_a_warning(project, monkeypatch, capsys):
    args = ["resources", "plan", str(project), "--target", "Sample"]
    legacy = invoke(monkeypatch, capsys, [*args, "--memory-floor-mib", "2048", "--retry-on-pressure"])
    assert legacy == invoke(monkeypatch, capsys, [*args, "--memory-warning-mib", "2048"])
    assert legacy["max_actions"] is None and legacy["pressure_action"] == "warn"


@pytest.mark.parametrize("platform,version", [("darwin", "5.9.0"), ("win32", "5.8.4"),
                                              ("win32", "5.9.x"), ("win32", "5.10.0")])
def test_detour_is_limited_to_windows_59(project, monkeypatch, capsys, platform, version):
    host.probe().update(platform=platform, version=version)
    args = ["resources", "plan", str(project), "--target", "Sample", "--no-uba-detour"]
    plan = invoke(monkeypatch, capsys, args, 1)
    assert any("--no-uba-detour" in reason for reason in plan["blocked"])


def test_invalid_or_unsupported_build_controls(project, monkeypatch, capsys):
    args = ["resources", "plan", str(project), "--target", "Sample"]
    result = invoke(monkeypatch, capsys, [*args, "--memory-warning-mib", "-1"], 1)
    assert "nonnegative" in result["error"]
    plan = invoke(monkeypatch, capsys, [*args, "--target", "SampleEditor", *FLAGS], 1)
    assert not plan["allowed"]
    for kind in ("package", "plugin", "uap"):
        plan = policy.decide(storage.DEFAULTS, host.probe(), {"Sample": "Development"},
                             kind, no_uba_detour=True)
        assert not plan["allowed"]
    args = ["run", "--project", str(project), "--test", "Sample.Test", "--dry-run", *FLAGS]
    assert "--native" in invoke(monkeypatch, capsys, args, 1)["error"]


def test_content_only_never_silently_ignores_build_controls(project, monkeypatch, capsys):
    from Tools.Hygiene import lifecycle, lfs, recovery
    monkeypatch.setattr(recovery, "ART", project.parent)
    monkeypatch.setattr(storage.VolumeBudget, "check", lambda *a: None)
    monkeypatch.setattr(lifecycle, "budget", lambda *a: None)
    monkeypatch.setattr(lifecycle, "begin", lambda *a: None)
    monkeypatch.setattr(lifecycle, "finish", lambda *a, **kw: None)
    monkeypatch.setattr(lfs, "require_assets", lambda p: None)
    monkeypatch.setattr(ueagent, "inspect", lambda *a: dict(modules=[]))
    args = ["run", "--native", "--project", str(project), "--test", "Sample.Test", *FLAGS]
    assert "content-only" in invoke(monkeypatch, capsys, args, 1)["error"]


@pytest.mark.parametrize("route", ["build", "package", "run"])
def test_no_uba_is_explicit_and_reaches_the_compile_executor(project, monkeypatch, capsys, route):
    if route == "package":
        args = ["hygiene", "package-build", str(project)]
    elif route == "run":
        args = ["run", "--native", "--project", str(project), "--test", "Sample.Test", "--target", "SampleEditor"]
    else:
        args = ["resources", "build", str(project), "--target", "Sample"]
    default = invoke(monkeypatch, capsys, [*args, "--dry-run"])
    plan = invoke(monkeypatch, capsys, [*args, "--dry-run", "--no-uba"])
    assert default["allowed"] and not default["no_uba"]
    assert plan["allowed"] and plan["no_uba"] and not plan["no_uba_detour"]
    assert default["max_actions"] == plan["max_actions"]
    if route == "package":
        assert policy.uba_args(plan, "win32", "5.9.0", via_uat=True) == ["-UBTArgs=-NoUBA"]
        assert policy.uba_args(default, "win32", "5.9.0", via_uat=True) == []
    else:
        monkeypatch.setattr(resources, "sys", SimpleNamespace(platform="win32"))
        assert command(project, plan).count("-NoUBA") == 1
        assert "-NoUBA" not in command(project, default)
    assert not (project.parent / "Config").exists()
    assert not jobs.root().exists()


def test_no_uba_refuses_conflicting_detour_and_unknown_host(project, monkeypatch, capsys):
    args = ["resources", "plan", str(project), "--target", "Sample", "--no-uba"]
    result = invoke(monkeypatch, capsys, [*args, "--no-uba-detour"], 1)
    assert any("cannot be combined" in reason for reason in result["blocked"])
    host.probe().update(platform="darwin")
    result = invoke(monkeypatch, capsys, args, 1)
    assert any("--no-uba requires Windows UE 5.9" in reason for reason in result["blocked"])


def test_no_uba_rejected_for_non_native_run(project, monkeypatch, capsys):
    args = ["run", "--project", str(project), "--test", "Sample.Test", "--dry-run", "--no-uba"]
    assert "--native" in invoke(monkeypatch, capsys, args, 1)["error"]
