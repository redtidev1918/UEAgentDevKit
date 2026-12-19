import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from Tools import environment


pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="macOS CLI and process behavior")


def test_mac_launcher_reads_mounted_install_and_ignores_stale_rows(tmp_path, monkeypatch):
    monkeypatch.delenv("UE5_ROOT", raising=False)
    monkeypatch.setattr(environment.Path, "home", lambda: tmp_path)
    engine = tmp_path / "SSD/Epic Games/UE_9.17"
    build = engine / "Engine/Build"
    build.mkdir(parents=True)
    (build / "Build.version").touch()
    manifest = tmp_path / "Library/Application Support/Epic/UnrealEngineLauncher/LauncherInstalled.dat"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({"InstallationList": [
        {"AppName": "UE_9.17", "InstallLocation": str(tmp_path / "unmounted")},
        {"AppName": "UE_9.17", "InstallLocation": str(engine)},
    ]}))
    assert environment.find_engine("9.17", None) == engine


def test_mac_eglv2_uses_latest_install_state(tmp_path, monkeypatch):
    monkeypatch.delenv("UE5_ROOT", raising=False)
    monkeypatch.setattr(environment.Path, "home", lambda: tmp_path)
    engine = tmp_path / "External SSD/UE_9.17"
    version = engine / "Engine/Build/Build.version"
    version.parent.mkdir(parents=True)
    version.write_text('{"MajorVersion":9,"MinorVersion":17}')
    journal = tmp_path / "Library/Application Support/com.epicgames.eglv2/installations.jsonl"
    journal.parent.mkdir(parents=True)
    entry = dict(installationId="A", artifactId="UE_9.17", platform="Mac", namespace="ue",
                 dir=str(engine), complete=True)
    journal.write_text('{}\n' + json.dumps(entry) + '\n{"partial"')
    assert environment.find_engine("9.17", None) == engine
    journal.write_text(json.dumps(entry) + "\n" + json.dumps(dict(entry, complete=False)))
    with pytest.raises(ValueError, match="Supply --engine"):
        environment.find_engine("9.17", None)


def test_mac_registered_engine_matches_version_and_guid(tmp_path, monkeypatch):
    monkeypatch.delenv("UE5_ROOT", raising=False)
    monkeypatch.setattr(environment.Path, "home", lambda: tmp_path)
    engine = tmp_path / "external drive"
    version = engine / "Engine/Build/Build.version"
    version.parent.mkdir(parents=True)
    version.write_text('{"MajorVersion":9,"MinorVersion":17}')
    registry = tmp_path / "Library/Application Support/Epic/UnrealEngine/Install.ini"
    registry.parent.mkdir(parents=True)
    registry.write_text(f"[Installations]\nABCD-5678={engine}\n")
    assert environment.find_engine("9.17", None) == engine
    assert environment.find_engine("{ABCD-5678}", None) == engine


def test_mac_project_arguments_preserve_spaces_and_reject_ambiguous_paths():
    from Tools.provider.scripts.mac_processes import project_arguments

    project = "/Volumes/Test Drive/My Game.uproject"
    assert project_arguments(["-Project=" + project, "-game"]) == [project]
    assert project_arguments([project, "-project=Other.uproject"]) == []


def test_mac_editor_pid_with_spaces(monkeypatch):
    monkeypatch.setattr(environment, "command", lambda *argv: (
        "14 /Volumes/Build Drive/UE_5.8/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor\n"
        "20 /bin/zsh"
    ))
    assert environment.editors() == [{"pid": 14, "project": ""}]


@pytest.mark.parametrize("selector", ["DevKit.Observation.ActorLocation", "DevKit.Observation"])
def test_mac_native_cli(tmp_path, selector):
    engine = tmp_path / "Epic Games/UE_5.8/Engine"
    project = tmp_path / "Isolated Host/AgentDevTestHost.uproject"
    project.parent.mkdir()
    project.write_text('{"EngineAssociation":"5.8","Modules":[{"Name":"AgentDevTestHost"}]}')
    version = engine / "Build/Build.version"
    version.parent.mkdir(parents=True)
    version.write_text('{"MajorVersion":5,"MinorVersion":8,"PatchVersion":4}')
    (version.parent / "InstalledBuild.txt").touch()
    build = engine / "Build/BatchFiles/Mac/Build.sh"
    build.parent.mkdir(parents=True)
    build.write_text('#!/bin/sh\ntest "$1" = AgentDevTestHostEditor && test "$2" = Mac && echo "Target is up to date"\n')
    build.chmod(0o755)
    (build.parent.parent / "RunUAT.sh").touch()
    ubt = engine / "Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll"
    ubt.parent.mkdir(parents=True)
    ubt.touch()
    editor = engine / "Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
    editor.parent.mkdir(parents=True)
    case = "DevKit.Observation.ActorLocation"
    report = json.dumps({"tests": [{"fullTestPath": case, "state": "Success"}]})
    editor.write_text(f'''#!/bin/sh
for arg do
    case "$arg" in
        -ReportExportPath=*) report_dir="${{arg#*=}}" ;;
        "-ExecCmds=Automation RunTests {selector};Quit") requested=yes ;;
    esac
done
test "$requested" = yes && test -n "$report_dir" || exit 2
mkdir -p "$report_dir"
printf '%s\\n' '{report}' > "$report_dir/index.json"
''')
    editor.chmod(0o644)
    with pytest.raises(ValueError, match="Not executable: .*UnrealEditor"):
        environment.inspect(project, engine.parent)
    editor.chmod(0o755)
    worker = engine / "Binaries/Mac/ShaderCompileWorker"
    worker.touch()
    with pytest.raises(ValueError, match="Not executable: .*ShaderCompileWorker"):
        environment.inspect(project, engine.parent)
    worker.chmod(0o755)
    artifacts = tmp_path / "Artifacts"
    source = Path(__file__).resolve().parents[1] / "ueagent.py"
    installed = os.getenv("UEAGENT_TEST_CLI")
    cli = [installed] if installed else [sys.executable, str(source)]

    def invoke(*args):
        proc = subprocess.run([*cli, *args], cwd=tmp_path, text=True, capture_output=True,
                              env=dict(os.environ, UEAGENT_ARTIFACTS=str(artifacts),
                                       LOCALAPPDATA=str(tmp_path), UEAGENT_RESERVE_GIB="0"))
        assert proc.returncode == 0, proc.stdout + proc.stderr
        return proc.stdout

    identity = ("--project", str(project), "--engine", str(engine.parent))
    doctor = json.loads(invoke("doctor", *identity, "--verbose"))
    assert doctor["project"] == str(project.resolve())
    assert doctor["version"] == "5.8.4"
    assert doctor["missing"] == []
    assert doctor["paths"]["editor"] == str(editor.resolve())
    folder = Path(invoke("run", "--native", *identity, "--test", selector).splitlines()[0])
    result = json.loads((folder / "result.json").read_text())
    assert result["status"] == "PASS"
    assert result["counts"] == {"PASS": 1}
    assert result["cases"] == [{"fullTestPath": case, "state": "Success", "status": "PASS"}]
    assert result["build_exit"] == result["editor_exit"] == 0
    assert (folder / "report.md").is_file()
    assert json.loads(invoke("check-report", str(folder / "Automation/index.json"), "--test", case))["status"] == "PASS"


def test_mac_managed_release_requires_a_plan(tmp_path):
    source = Path(__file__).resolve().parents[1] / "ueagent.py"
    result = subprocess.run([sys.executable, str(source), "hygiene", "release", str(tmp_path), "--approve", "fixture"],
                            capture_output=True, text=True)
    assert result.returncode == 1
    assert str(tmp_path) in result.stderr


def test_mac_release_refuses_a_replaced_file(tmp_path, monkeypatch):
    from Tools.Hygiene import recovery

    monkeypatch.setattr(recovery, "ART", tmp_path)
    original = tmp_path / "original"
    scratch = tmp_path / "scratch"
    scratch.write_bytes(b"capture")
    with recovery.locked(scratch) as (_, remove):
        scratch.rename(original)
        scratch.write_bytes(b"replacement")
        with pytest.raises(ValueError, match="identity"):
            remove()
    assert scratch.read_bytes() == b"replacement"
    assert original.read_bytes() == b"capture"
