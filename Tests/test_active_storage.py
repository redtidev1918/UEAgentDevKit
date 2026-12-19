"""Exercise storage failures with small staged files and real Windows file handles."""
import json
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
import uuid

import pytest

from Tools.Hygiene import storage


@pytest.mark.skipif(sys.platform != "darwin", reason="macOS Launch Services")
def test_mac_association_reports_current_handler():
    cli = Path(__file__).resolve().parents[1] / "ueagent.py"
    result = json.loads(subprocess.check_output([sys.executable, str(cli), "association"], timeout=40))
    assert result["extension"] == ".uproject"
    assert result["platform"] == "macos"
    assert result["handler"] is None or Path(result["handler"]).is_absolute()


@pytest.mark.skipif(sys.platform != "darwin", reason="macOS app-bundle permissions")
def test_mac_stage_resolves_project_bundle(tmp_path, monkeypatch):
    from Tools.Hygiene import packages, recovery

    monkeypatch.setattr(recovery, "ART", tmp_path)
    for name in ("OtherApp", "Game"):
        contents = tmp_path / "stage/Mac" / (name + ".app") / "Contents"
        launcher = contents / "MacOS/ActualBinary"
        launcher.parent.mkdir(parents=True)
        launcher.touch(mode=0o755)
        (contents / "Info.plist").write_bytes(plistlib.dumps({"CFBundleExecutable": launcher.name}))
    assert packages.mac_launcher(tmp_path / "stage", "Game") == launcher
    with pytest.raises(ValueError, match="one runnable"):
        packages.mac_launcher(tmp_path / "stage", "Unknown")


@pytest.mark.skipif(sys.platform != "darwin", reason="macOS bundle retirement")
def test_mac_retirement_preserves_live_stage(tmp_path, monkeypatch):
    from Tools.Hygiene import packages, recovery
    from Tools.Hygiene.lifecycle import save

    monkeypatch.setattr(recovery, "ART", tmp_path)
    key = uuid.uuid4().hex
    run = tmp_path / key
    stage = run / "stage"
    launcher = stage / "Mac/Game.app/Contents/MacOS/Game"
    launcher.parent.mkdir(parents=True)
    shutil.copyfile("/bin/sleep", launcher)
    launcher.chmod(0o755)
    save(run / "lifecycle.json", dict(kind="shipping-candidate", state="READY", dirty=False, head="fixture"))
    save(run / "files.json", packages.inventory(stage))
    with subprocess.Popen([str(launcher), "60"]) as running:
        try:
            with pytest.raises(ValueError, match="active package"):
                packages.retire(tmp_path, key)
            assert launcher.exists()
        finally:
            running.terminate()
    assert packages.retire(tmp_path, key) == "retired"
    assert not stage.exists()


def test_policy_precedence_and_budget(tmp_path, monkeypatch):
    project = tmp_path / "Example.uproject"
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.delenv("UEAGENT_RESERVE_GIB", raising=False)
    for folder, value in (("UEAgentDevKit", 3), ("Config", 4)):
        directory = tmp_path / folder
        directory.mkdir()
        name = "storage.json" if folder == "UEAgentDevKit" else "UEAgentStorage.json"
        (directory / name).write_text(json.dumps({"reserveGiB": value}))
    assert storage.policy(project)["reserveGiB"] == 4
    monkeypatch.setenv("UEAGENT_RESERVE_GIB", "5")
    monitor = storage.VolumeBudget(project, tmp_path)
    monkeypatch.setattr(storage.shutil, "disk_usage", lambda path: SimpleNamespace(free=6 * 1024**3))
    monitor.check(1024**3)
    with pytest.raises(ValueError, match="reserve"):
        monitor.check(1024**3 + 1)


@pytest.mark.skipif(sys.platform != "win32", reason="NT file sharing and managed Windows stages")
def test_rollover_and_failure(tmp_path, monkeypatch):
    from Tools.Hygiene import packages, recovery
    from Tools.Hygiene.lifecycle import save
    monkeypatch.setattr(packages, "ART", tmp_path)
    monkeypatch.setattr(recovery, "ART", tmp_path)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    project = tmp_path / "Example.uproject"
    project.write_text("{}")
    args = SimpleNamespace(project=project, action="package-status", pin=False, evidence=tmp_path / "pass.json")
    root = Path(packages.manage(args)["root"])
    history = root / "history.json"

    def stage(state="READY"):
        key = uuid.uuid4().hex
        run = root / key
        folder = run / "stage/Windows"
        folder.mkdir(parents=True)
        (folder / "Example.exe").write_bytes(bytes(4096))
        save(run / "lifecycle.json", dict(state=state, kind="shipping-candidate", head="revision", dirty=False))
        save(run / "files.json", packages.inventory(run / "stage"))
        data = json.loads(history.read_text()) if history.exists() else {"current": None, "accepted": [], "project": str(project)}
        save(history, dict(data, candidate=key))
        args.candidate = key
        args.action = "package-accept"
        save(args.evidence, dict(candidate=key, status="PASS", check="fixture", rebuildVerified=True))
        return folder

    first = stage()
    accepted = packages.manage(args)["current"]
    for state in ("running", "FAIL"):
        stage(state)
        with pytest.raises(ValueError, match="successfully staged"):
            packages.manage(args)
        args.action = "package-reject"
        assert packages.manage(args)["current"] == accepted
        assert (first / "Example.exe").stat().st_size == 4096
    for _ in range(3):
        latest = stage()
        packages.manage(args)
        assert latest.exists() and not first.exists()
        first = latest
    protected = first
    (protected.parent.parent / ".keep").touch()
    stage()
    packages.manage(args)
    assert protected.exists()
    altered = stage()
    (altered / "Example.exe").write_bytes(b"replacement")
    with pytest.raises(ValueError, match="changed since UAT"):
        packages.manage(args)
    assert json.loads(history.read_text())["current"] != args.candidate
    args.action = "package-reject"
    packages.manage(args)
    edited = stage()
    packages.manage(args)
    (edited / "user-input.txt").write_text("unique")
    stage()
    packages.manage(args)
    assert (edited / "user-input.txt").read_text() == "unique"
    assert (edited / "Example.exe").exists()


@pytest.mark.skipif(sys.platform not in {"win32", "darwin"}, reason="Native verified file removal")
def test_bounded_verbose_logs(tmp_path, monkeypatch):
    from Tools.Hygiene import recovery, lifecycle
    monkeypatch.setattr(recovery, "ART", tmp_path)
    project = tmp_path / "Example.uproject"
    sizes = []
    for round_number in range(5):
        folder = tmp_path / "Runs" / f"20261204T00000{round_number}Z-fixture"
        folder.mkdir(parents=True)
        lifecycle.save(folder / "lifecycle.json", dict(state="PASS", kind="automation", source=str(project)))
        (folder / "console.log").write_bytes(bytes(65536))
        def size():
            return sum(p.stat().st_size for p in folder.parent.rglob("*") if p.is_file())
        peak = size()
        lifecycle.rotate_automation_logs(folder, project, "Example.Check", storage.DEFAULTS)
        sizes.append((peak, size()))
        assert len(list(folder.parent.rglob("console.log"))) == min(round_number + 1, 2)
    print("Synthetic run tree bytes (before retention, after):", sizes)
    assert sizes[-1][1] - sizes[-2][1] < 1024


@pytest.mark.skipif(sys.platform not in {"win32", "darwin"}, reason="Native volume locking")
def test_directory_competition_and_release(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    project = tmp_path / "Example.uproject"
    a, b = (storage.VolumeBudget(project, tmp_path) for _ in range(2))
    a.acquire()
    try:
        independent = tmp_path / "Other"
        independent.mkdir()
        c = storage.VolumeBudget(independent / "Other.uproject", independent)
        c.acquire()
        c.close()
        with pytest.raises(ValueError, match="reserve output"):
            b.acquire()
    finally:
        a.close()
    b.acquire()
    b.close()
