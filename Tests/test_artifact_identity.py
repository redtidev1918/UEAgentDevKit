"""Native acceptance using temporary files and a simulated Editor PID. No UE tools."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import ueagent
from Tools import artifact_identity as identity, report
from Tools.environment import read_json


EXPECTED = ["Water.HistoricalVortex", "Water.Spray"]


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf8")


class Project:
    def __init__(self, root, monkeypatch, platform="Win64"):
        self.root = root.resolve()
        self.host = platform
        self.patch = monkeypatch
        mac = platform == "Mac"
        monkeypatch.setattr(identity, "sys", SimpleNamespace(platform="darwin" if mac else "win32"))
        engine = self.root / "UE"
        self.editor = engine / ("UnrealEditor" if mac else "UnrealEditor.exe")
        write(self.editor, "editor")
        write(engine / "Engine/Build/Build.version", {"MajorVersion": 5, "MinorVersion": 9})
        self.project = self.root / "Demo/Demo.uproject"
        modules = [{"Name": "Demo", "Type": "Runtime"}]
        write(self.project, {"Modules": modules})
        self.source = self.project.parent / "Source/Demo/Demo.cpp"
        write(self.source, "// v1")
        self.image = self.project.parent / "Binaries" / platform / (
            "UnrealEditor-Demo.dylib" if mac else "UnrealEditor-Demo.dll")
        self.env = dict(engine=str(engine), paths={"editor": str(self.editor)}, modules=modules,
                        git={"sha": "a" * 40})

    def start(self, name="first"):
        self.folder = self.root / "Runs" / name
        self.folder.mkdir(parents=True)
        self.index = self.folder / "Automation/index.json"
        write(self.folder / "manifest.json", dict(project=str(self.project), expected="Water",
              expected_tests=EXPECTED, invocation=["run", "--native", "--test", "Water",
                                                   "--expect-tests", "expected.json"]))
        self.row = identity.begin(self.project, self.env, "DemoEditor", self.folder)

    def build(self, log=None, build_id="demo"):
        if not self.image.exists():
            write(self.image, "compiled v1")
        write(self.image.with_name("DemoEditor.target"),
              dict(TargetName="DemoEditor", TargetType="Editor", Configuration="Development",
                   Platform=self.host, Version={"BuildId": "demo"}))
        write(self.image.with_name("UnrealEditor.modules"),
              dict(BuildId=build_id, Modules={"Demo": self.image.name}))
        if log is None:
            log = (f"[1/2] Compile [x64] Demo.cpp\n[2/2] Link [x64] {self.image.name}\n"
                   if self.row["cold"] else "Target is up to date\n")
        write(self.folder / "build.log", log)
        identity.built(self.row)

    def run(self, *, loaded=None, project=None, editor=None, cases=EXPECTED, code=0):
        live = Mock(pid=1234)
        live.create_time.return_value = 12345.0
        live.exe.return_value = str(editor or self.editor)
        live.cmdline.return_value = [live.exe.return_value, str(project or self.project), "-NullRHI"]
        live.is_running.side_effect = [True, False]
        process = Mock(return_value=live)
        self.patch.setattr(identity.psutil, "Process", process)
        if loaded is None:
            loaded = self.image
        if self.host == "Mac":
            # Use native temp paths even when simulating a Mac receipt on Windows.
            self.patch.setattr(identity, "_loaded", lambda p: {str(loaded)})
        elif loaded == "denied":
            live.memory_maps.side_effect = identity.psutil.AccessDenied(live.pid)
        else:
            live.memory_maps.return_value = [SimpleNamespace(path=str(loaded))]
        observer = identity.observe(self.row, SimpleNamespace(pid=live.pid))
        observer[1].join(timeout=2)
        process.assert_called_once_with(live.pid)
        write(self.index, {"tests": [dict(fullTestPath=path, state="Success") for path in cases]})
        artifact = identity.finish(self.row, observer, self.index, code)
        result = report.summarize(read_json(self.index), "Water", expected=EXPECTED, artifact=artifact,
                                  strict_identity=True)
        result.update(test="Water", build_exit=0, editor_exit=code, index=str(self.index))
        write(self.folder / "result.json", result)
        return result

    def offline(self):
        artifact = identity.verify(self.folder, self.index, expected=EXPECTED, test="Water")
        return report.summarize(read_json(self.index), "Water", expected=EXPECTED, artifact=artifact,
                                strict_identity=True)


@pytest.fixture
def demo(tmp_path, monkeypatch):
    return Project(tmp_path, monkeypatch)


@pytest.mark.parametrize("platform", ["Win64", "Mac"])
def test_witnessed_build_then_noop_reuses_only_that_binding(tmp_path, monkeypatch, platform):
    demo = Project(tmp_path, monkeypatch, platform)
    demo.start()
    cold = demo.folder
    demo.build()
    assert demo.run()["status"] == "PASS"
    assert demo.offline()["status"] == "PASS"
    assert read_json(cold / "artifact-input.json")["cold"] is True
    demo.start("again")
    demo.build()
    assert demo.run()["status"] == "PASS"
    assert demo.offline()["artifact"]["status"] == "VERIFIED"
    row = read_json(demo.folder / "artifact.json")
    assert not row["cold"] and row["source_run"] == str(cold)
    assert row["loaded"] == row["images"]
    assert set(row["loaded"]) == {str(demo.image)}


def test_real_binding_cannot_fill_a_missing_case(demo):
    demo.start()
    demo.build()
    result = demo.run(cases=EXPECTED[1:])
    assert result["status"] == "INCOMPLETE"
    assert result["completeness"]["missing"] == [EXPECTED[0]]
    assert result["artifact"]["status"] == "VERIFIED"
    replay = demo.offline()
    assert replay["status"] == "INCOMPLETE"
    assert replay["artifact"]["status"] == "VERIFIED"


@pytest.mark.parametrize("conflict", [None, "target", "id", "path", "editor", "project", "missing"])
def test_daily_uses_only_current_output_and_observed_module(demo, monkeypatch, conflict):
    demo.start()
    demo.build(build_id="other" if conflict == "id" else "demo")
    receipt = demo.image.with_name("DemoEditor.target")
    if conflict == "target":
        write(receipt, dict(read_json(receipt), TargetName="WrongEditor"))
    if conflict in ("id", "path"):
        write(receipt, dict(read_json(receipt), Configuration=None))
    if conflict == "missing":
        receipt.unlink()
    for probe in ("_inputs", "_empty", "_digest", "_receipt", "_cold_source", "observe", "finish"):
        monkeypatch.setattr(identity, probe, lambda *_: pytest.fail("unexpected strict scan"))
    live = Mock()
    live.cmdline.return_value = ["Wrong.uproject"] if conflict == "project" else [str(demo.project)]
    live.exe.return_value = str(demo.root / "wrong-editor" if conflict == "editor" else demo.editor)
    monkeypatch.setattr(identity.psutil, "Process", lambda pid: live)
    loaded = demo.root / "Other" / demo.image.name if conflict == "path" else demo.image
    monkeypatch.setattr(identity, "_loaded", lambda proc: {str(loaded)})
    result = identity.current(demo.project, demo.env, "DemoEditor", SimpleNamespace(pid=1234))
    assert result["status"] == ("UNVERIFIED" if conflict in (None, "missing") else "STALE")
    if conflict is None:
        assert result["module_paths"] == result["loaded_paths"] == [str(demo.image)]


@pytest.mark.parametrize("case", ["script", "binary", "wrong-module"])
def test_macos_launcher_only_exempts_script_interpreter(tmp_path, monkeypatch, case):
    demo = Project(tmp_path, monkeypatch, "Mac")
    if case != "binary":
        write(demo.editor, "#!/bin/sh\n")
    demo.start()
    demo.build()
    live = Mock()
    live.exe.return_value = "/bin/sh"
    live.cmdline.return_value = ["/bin/sh", str(demo.editor), str(demo.project)]
    monkeypatch.setattr(identity.psutil, "Process", lambda pid: live)
    image = demo.root / demo.image.name if case == "wrong-module" else demo.image
    monkeypatch.setattr(identity, "_loaded", lambda p: {str(image)})
    result = identity.current(demo.project, demo.env, "DemoEditor", SimpleNamespace(pid=1234))
    assert result["status"] == ("UNVERIFIED" if case == "script" else "STALE")


@pytest.mark.parametrize("changed", ["source", "plugin", "shader", "config"])
def test_uncompiled_local_changes_with_same_git_sha(demo, changed):
    demo.start()
    demo.build()
    assert demo.run()["status"] == "PASS"
    root = demo.project.parent
    if changed == "plugin":
        write(root / "Plugins/Local/Local.uplugin", {})
        write(root / "Plugins/Local/Source/Local.cpp", "// added")
    else:
        write({"source": demo.source, "shader": root / "Shaders/Wake.usf",
               "config": root / "Config/DefaultGame.ini"}[changed], "// changed")
    assert demo.offline()["status"] == "STALE"
    demo.start("no-rebuild")
    demo.build()
    result = demo.run()
    assert result["raw_status"] == "PASS"
    assert result["artifact"]["status"] == result["status"] == "STALE"


@pytest.mark.parametrize("conflict", ["image", "directory", "editor", "project"])
def test_observed_conflict_beats_a_complete_green_report(demo, conflict):
    demo.start()
    demo.build()
    kwargs = {}
    if conflict == "image":
        write(demo.image, "older bytes placed back after build")
    else:
        original = {"directory": demo.image, "editor": demo.editor, "project": demo.project}[conflict]
        wrong = demo.root / "Other" / original.name
        write(wrong, original.read_text(encoding="utf8"))
        kwargs["loaded" if conflict == "directory" else conflict] = wrong
    result = demo.run(**kwargs)
    assert result["raw_status"] == "PASS" and result["completeness"]["status"] == "COMPLETE"
    assert result["artifact"]["status"] == result["status"] == "STALE"
    assert demo.offline()["status"] == "STALE"


@pytest.mark.parametrize("missing", ["provenance", "compile", "link", "observation",
                                     "receipt-match", "normal-exit", "new-report", "stable-source"])
def test_missing_evidence_never_mints_a_binding(demo, missing):
    if missing == "provenance":
        write(demo.project.parent / "Intermediate/Build/old.obj", "unknown")
    demo.start()
    if missing == "new-report":
        write(demo.index, {"tests": []})
    if missing == "stable-source":
        write(demo.source, "// changed during UBT")
    log = {"compile": f"Link {demo.image.name}", "link": "Compile Demo.cpp\nLink Other.dll"}
    demo.build(log=log.get(missing), build_id="other" if missing == "receipt-match" else "demo")
    result = demo.run(loaded="denied" if missing == "observation" else None,
                      code=1 if missing == "normal-exit" else 0)
    assert result["raw_status"] == "PASS"
    assert result["status"] == ("STALE" if missing == "receipt-match" else "UNVERIFIED")
    assert result["artifact"]["reasons"]
    assert not list((demo.folder.parent / "NativeBindings").glob("*.json"))


@pytest.mark.parametrize("changed", ["report", "selector", "expected", "input", "output", "exit", "editor"])
def test_offline_rechecks_the_original_run(demo, changed):
    demo.start()
    demo.build()
    assert demo.run()["status"] == "PASS"
    if changed == "report":
        write(demo.index, dict(read_json(demo.index), replaced=True))
    elif changed == "editor":
        write(demo.editor, "different executable")
    else:
        file, key, value = {
            "selector": ("manifest", "expected", "Water.Spray"),
            "expected": ("manifest", "expected_tests", EXPECTED[1:]),
            "input": ("artifact-input", "inputs", "other"),
            "output": ("artifact-build", "images", {}),
            "exit": ("result", "editor_exit", 1),
        }[changed]
        path = demo.folder / (file + ".json")
        write(path, {**read_json(path), key: value})
    assert demo.offline()["status"] == ("STALE" if changed == "editor" else "UNVERIFIED")


def test_expired_source_receipt_does_not_certify_an_incremental_build(demo):
    demo.start()
    demo.build()
    assert demo.run()["status"] == "PASS"
    receipt, = (demo.folder.parent / "NativeBindings").glob("*.json")
    write(receipt, dict(read_json(receipt), source_run=str(demo.folder.parent / "absent")))
    demo.start("incremental")
    demo.build()
    assert demo.run()["status"] == "UNVERIFIED"


def test_offline_cli_follows_incremental_binding_back_to_the_original_log(demo, monkeypatch, capsys):
    demo.start()
    cold = demo.folder
    demo.build()
    assert demo.run()["status"] == "PASS"
    demo.start("reuse")
    demo.build()
    assert demo.run()["status"] == "PASS"
    manifest = demo.root / "expected.json"
    write(manifest, EXPECTED)
    monkeypatch.setattr(sys, "argv", ["ueagent", "check-report", str(demo.index), "--test", "Water",
                                     "--expect-tests", str(manifest), "--evidence", str(demo.folder)])

    def check(status):
        assert ueagent.main() == int(status != "PASS")
        result = json.loads(capsys.readouterr().out)
        assert result["status"] == status and result["raw_status"] == "PASS"

    check("PASS")
    write(demo.image, "different bytes after the run")
    check("STALE")
    write(demo.image, "compiled v1")
    write(cold / "build.log", "Target is up to date")
    check("UNVERIFIED")
    (cold / "build.log").unlink()
    check("UNVERIFIED")


def test_mac_lsof_only_reads_mapped_images_for_launch_pid(monkeypatch):
    monkeypatch.setattr(identity, "sys", SimpleNamespace(platform="darwin"))
    image = "/tmp/Project Dir/UnrealEditor-Demo.dylib"
    query = Mock(return_value=f"p1234\nftxt\nn{image}\nn/tmp/UnrealEditor\nnrelative.dylib\n")
    monkeypatch.setattr(identity.subprocess, "check_output", query)
    assert identity._loaded(SimpleNamespace(pid=1234)) == {str(Path(image).resolve())}
    args = query.call_args.args[0]
    assert args[args.index("-p") + 1] == "1234"
    assert args[args.index("-d") + 1] == "txt"
