"""Exercise opt-in UBT controls without probing the live host or starting UE."""
import json
import subprocess
import sys
from types import SimpleNamespace

import pytest

import ueagent
from Tools.Hygiene import build_policy as policy, host, jobs, resources, storage


FLOOR_MIB = 1875
FLOOR = FLOOR_MIB * 1024**2
FLAGS = ["--memory-floor-mib", str(FLOOR_MIB), "--no-uba-detour", "--retry-on-pressure"]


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
    assert plan["allowed"] and plan["no_uba_detour"] and plan["retry_on_pressure"]
    assert plan["memory_floor_bytes"] == FLOOR
    monkeypatch.setattr(resources, "sys", SimpleNamespace(platform="win32"))
    monkeypatch.setattr(policy, "available_bytes", lambda: FLOOR + 1)
    argv = command(project, plan)
    assert argv.count("-UBANoDetour") == 1 and "-MaxParallelActions=1" in argv
    assert set(FLAGS).isdisjoint(argv)
    assert not jobs.root().exists()


def test_controls_are_default_off_and_zero_is_explicitly_disabled(project, monkeypatch, capsys):
    args = ["resources", "plan", str(project), "--target", "Sample", "--monitor", "off"]
    plan = invoke(monkeypatch, capsys, args)
    assert plan == invoke(monkeypatch, capsys, [*args, "--memory-floor-mib", "0"])
    assert not plan["no_uba_detour"] and not plan["retry_on_pressure"] and plan["memory_floor_bytes"] == 0
    monkeypatch.setattr(policy, "available_bytes", lambda: pytest.fail("floor disabled"))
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


@pytest.mark.parametrize("available", [FLOOR - 1, FLOOR, host.UNKNOWN, None])
def test_memory_floor_gates_plan_and_rechecks_before_launch(project, monkeypatch, capsys, available):
    args = ["resources", "plan", str(project), "--target", "Sample", "--memory-floor-mib", str(FLOOR_MIB)]
    plan = invoke(monkeypatch, capsys, args)
    host.probe()["available"] = available
    blocked = invoke(monkeypatch, capsys, args, 1)
    assert any("--memory-floor-mib" in reason for reason in blocked["blocked"])
    monkeypatch.setattr(host, "psutil", SimpleNamespace(virtual_memory=lambda: SimpleNamespace(available=available)))
    with pytest.raises(ValueError, match="before launch"):
        command(project, plan)


@pytest.mark.parametrize("platform,version", [("darwin", "5.9.0"), ("win32", "5.8.4"),
                                              ("win32", "5.9.x"), ("win32", "5.10.0")])
def test_detour_is_limited_to_windows_59(project, monkeypatch, capsys, platform, version):
    host.probe().update(platform=platform, version=version)
    args = ["resources", "plan", str(project), "--target", "Sample", "--no-uba-detour"]
    plan = invoke(monkeypatch, capsys, args, 1)
    assert any("--no-uba-detour" in reason for reason in plan["blocked"])


@pytest.mark.parametrize("extra", [["--memory-floor-mib", "1"], ["--retry-on-pressure"]])
def test_pressure_controls_require_monitoring(project, monkeypatch, capsys, extra):
    args = ["resources", "plan", str(project), "--target", "Sample", "--monitor", "off"]
    plan = invoke(monkeypatch, capsys, [*args, *extra], 1)
    assert not plan["allowed"] and any("monitoring" in reason for reason in plan["blocked"])


def test_invalid_or_unsupported_build_controls(project, monkeypatch, capsys):
    args = ["resources", "plan", str(project), "--target", "Sample"]
    result = invoke(monkeypatch, capsys, [*args, "--memory-floor-mib", "-1"], 1)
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
