"""Test selection, run outcomes and build identity remain independent."""
import json
import sys
from contextlib import nullcontext
from unittest.mock import Mock

import pytest

import Tools
import ueagent
from Tools import report


# Same shape and ordering as the two redacted Automation exports.
REQUIRED = ["Water.HistoricalVortex", "Water.Spray"]
OLD = {"tests": [{"fullTestPath": REQUIRED[1], "state": "Success"}]}
NEW = {"tests": [{"fullTestPath": REQUIRED[0], "state": "Success"}, *OLD["tests"]]}


@pytest.mark.parametrize("strict", [False, True])
def test_one_case_does_not_complete_the_group(strict):
    assert report.verdict(OLD, "Water") == "PASS"
    result = report.summarize(OLD, "Water", expected=REQUIRED, strict_identity=strict)
    assert result["raw_status"] == "PASS"
    assert result["status"] == "INCOMPLETE"
    assert result["completeness"]["missing"] == ["Water.HistoricalVortex"]
    assert result["artifact"]["status"] == "UNVERIFIED"


@pytest.mark.parametrize("cases, final, category", [
    ([], "NOT_RUN", "missing"),
    (["Success"], "INCOMPLETE", "missing"),
    (["Skipped", "Success"], "INCOMPLETE", "skipped"),
    (["InProcess", "Success"], "INCOMPLETE", "unfinished"),
    (["NotRun", "Success"], "INCOMPLETE", "unfinished"),
    (["Fail"], "FAIL", "missing"),
    (["Fail", "Success"], "FAIL", "completed"),
    (["Success", "Success"], "PASS", "completed"),
])
def test_completeness(cases, final, category):
    rows = [dict(fullTestPath=k, state=v) for k,v in zip(REQUIRED,cases)]
    rows.append(dict(fullTestPath=REQUIRED[0]+".Child", state="Success"))
    result = report.summarize({"tests":rows}, "Water", expected=REQUIRED, artifact={"status":"VERIFIED"})
    assert result["status"] == final
    assert result["completeness"][category]
    assert result["completeness"]["status"] == ("COMPLETE" if category == "completed" else "INCOMPLETE")


@pytest.mark.parametrize("strict", [False, True])
def test_duplicate_and_failure_do_not_disappear_behind_stale_artifact(strict):
    failed = dict(fullTestPath=REQUIRED[1], state="Fail", entries=[{"event":{"message":"assertion failed"}}])
    artifact = {"status":"STALE", "reasons":["wrong module"]}
    result = report.summarize({"tests":[*NEW["tests"],failed]}, "Water", expected=REQUIRED,
                              artifact=artifact, strict_identity=strict)
    assert result["status"] == result["raw_status"] == "FAIL"
    assert result["failures"] == [failed]
    assert result["completeness"]["duplicates"] == [REQUIRED[1]]
    assert result["artifact"] == artifact


@pytest.mark.parametrize("expected", [None, REQUIRED])
@pytest.mark.parametrize("identity, daily, strict", [
    ("VERIFIED", "PASS", "PASS"),
    ("UNVERIFIED", "PASS", "UNVERIFIED"),
    ("STALE", "STALE", "STALE"),
])
def test_coverage_does_not_select_identity_policy(expected, identity, daily, strict):
    artifact = {"status": identity}
    assert report.verdict(NEW, "Water", expected=expected, artifact=artifact) == daily
    assert report.verdict(NEW, "Water", expected=expected, artifact=artifact, strict_identity=True) == strict


@pytest.mark.parametrize("bad", [[], {}, "", None, [1], [""], [" "], ["Water.Spray "],
                                 ["Water.*"], ["Water..Test"], ["Waterfall.Spray"], REQUIRED*2])
def test_invalid_manifest_rejected_before_planning(tmp_path, monkeypatch, capsys, bad):
    required = tmp_path / "required.json"
    ueagent.write(required,bad)
    from Tools.Hygiene import build_policy
    monkeypatch.setattr(build_policy, "plan", lambda *a: pytest.fail("unexpected resource planning"))
    monkeypatch.setattr(sys, "argv", ["ueagent","run","--native","--test","Water","--expect-tests",str(required)])
    assert ueagent.main() == 1
    assert json.loads(capsys.readouterr().out)["status"] == "ERROR"


@pytest.mark.parametrize("receipt, final", [
    (None,"PASS"), ("VERIFIED","PASS"), ("STALE","STALE"), ("UNVERIFIED","UNVERIFIED"),
])
def test_offline_cli(tmp_path, monkeypatch, capsys, receipt, final):
    required, index = tmp_path/"expected.json", tmp_path/"index.json"
    ueagent.write(required, REQUIRED)
    ueagent.write(index, NEW)
    verify = Mock(return_value={"status":receipt,"reasons":[]})
    monkeypatch.setattr("Tools.artifact_identity.verify", verify)
    argv = ["ueagent","check-report",str(index),"--test","Water"]
    monkeypatch.setattr(sys, "argv", argv)
    assert ueagent.main() == 0
    basic = json.loads(capsys.readouterr().out)
    assert basic["status"] == basic["selected_status"] == basic["report_status"] == "PASS"
    argv.extend(["--expect-tests",str(required)])
    if receipt:
        argv.extend(["--evidence",str(tmp_path)])
    assert ueagent.main() == int(final!="PASS")
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == final and result["raw_status"] == "PASS"
    assert result["strict_identity"] is bool(receipt)
    assert result["completeness"]["status"] == "COMPLETE"
    assert result["artifact"]["status"] == (receipt or "UNVERIFIED")
    assert result["index"] == str(index)
    if receipt:
        verify.assert_called_once_with(tmp_path,index,expected=REQUIRED,test="Water")
    else:
        verify.assert_not_called()


def test_offline_strict_without_manifest_resolves_run(tmp_path, monkeypatch, capsys):
    index = tmp_path / "Automation/index.json"
    index.parent.mkdir()
    ueagent.write(index, NEW)
    verify = Mock(return_value=report.unverified("no cold binding"))
    monkeypatch.setattr("Tools.artifact_identity.verify", verify)
    monkeypatch.setattr(sys, "argv", ["ueagent", "check-report", str(index), "--test", "Water", "--strict-identity"])
    assert ueagent.main() == 1
    result = json.loads(capsys.readouterr().out)
    assert result["strict_identity"] is True
    assert result["raw_status"] == "PASS" and result["status"] == "UNVERIFIED"
    verify.assert_called_once_with(tmp_path, index, expected=None, test="Water")


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("manifest", [False, True])
@pytest.mark.parametrize("conflict", [
    {"status": "STALE", "reasons": ["wrong DLL"]},
    {"status": "UNVERIFIED", "images": {"Demo.dll": "a" * 64}, "loaded": {"Demo.dll": "b" * 64}},
])
def test_offline_replay_preserves_module_conflict(tmp_path, monkeypatch, capsys, strict, manifest, conflict):
    index = tmp_path / "Automation/index.json"
    index.parent.mkdir()
    ueagent.write(index, NEW)
    ueagent.write(tmp_path / "result.json", dict(status=conflict["status"], test="Water",
                                               index=str(index), artifact=conflict))
    argv = ["ueagent", "check-report", str(index), "--test", "Water"]
    if manifest:
        required = tmp_path / "expected.json"
        ueagent.write(required, REQUIRED)
        argv.extend(["--expect-tests", str(required)])
    if strict:
        argv.append("--strict-identity")
    monkeypatch.setattr(sys, "argv", argv)
    assert ueagent.main() == 1
    result = json.loads(capsys.readouterr().out)
    assert result["raw_status"] == "PASS"
    assert result["status"] == result["artifact"]["status"] == "STALE"


@pytest.mark.parametrize("original, selector", [("Water", "Water.Spray"), ("Water.Spray", "Water")])
def test_new_selector_inherits_only_the_matching_run_conflict(tmp_path, monkeypatch, capsys, original, selector):
    index = tmp_path / "Automation/index.json"
    index.parent.mkdir()
    ueagent.write(index, NEW)
    receipt = dict(test=original, index=str(index), artifact={"status": "STALE"})
    monkeypatch.setattr(sys, "argv", ["ueagent", "check-report", str(index), "--test", selector])
    ueagent.write(tmp_path / "result.json", receipt)
    assert ueagent.main() == 1
    assert json.loads(capsys.readouterr().out)["status"] == "STALE"
    ueagent.write(tmp_path / "result.json", dict(receipt, index=str(tmp_path / "other/index.json")))
    assert ueagent.main() == 0
    assert json.loads(capsys.readouterr().out)["status"] == "PASS"


@pytest.mark.parametrize("error, artifact", [("STALE", {"status": "STALE"}), ("STALE", None),
                                            ("ERROR", {"status": "UNVERIFIED"}), ("FAIL", None)])
def test_relative_report_keeps_execution_failures(tmp_path, monkeypatch, capsys, error, artifact):
    index = tmp_path / "Automation/index.json"
    index.parent.mkdir()
    ueagent.write(index, NEW)
    ueagent.write(tmp_path / "result.json", dict(test="Water", index=str(index), status=error,
                  editor_exit=5 if error == "ERROR" else 0,
                  failures=[{"fullTestPath": "Water.Spray", "state": "Fail"}] if error == "FAIL" else [],
                  artifact=artifact))
    monkeypatch.chdir(index.parent)
    monkeypatch.setattr(sys, "argv", ["ueagent", "check-report", "index.json", "--test", "Water"])
    assert ueagent.main() == 1
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == error and result["selected_status"] == "PASS"


@pytest.fixture
def native_run(tmp_path, monkeypatch):
    """Exercise the CLI, replacing UE, filesystem probes and the persistent job ledger."""
    from Tools.Hygiene import build_policy, build_watch, jobs, lfs, lifecycle, recovery, resources, storage
    project = tmp_path/"Demo.uproject"
    project.touch()
    env = dict(engine=str(tmp_path),modules=[{"Name": "Demo"}],editors=[],missing=[],version="5.9",
               paths={"editor":"Editor","build":"Build","ubt":"UBT"})
    plan = {"host":{"version":"5.9"}}
    job = Mock(row={"id":"job","verification":{}})
    monitor = Mock(settings={"reserveGiB":1},minimum=123)
    monitor.measurements.return_value = {}
    monkeypatch.setattr(ueagent, "inspect", lambda *a:env)
    monkeypatch.setattr(recovery, "ART", tmp_path)
    monkeypatch.setattr(storage, "VolumeBudget", lambda *a:monitor)
    monkeypatch.setattr(storage, "build_logs", lambda *a:tmp_path)
    monkeypatch.setattr(lfs, "require_assets", lambda *a:None)
    for name in ("begin","budget","finish","rotate_automation_logs"):
        monkeypatch.setattr(lifecycle, name, Mock())
    monkeypatch.setattr(resources,"build_args",lambda *a:["Build"])
    monkeypatch.setattr(build_policy, "plan", lambda *a: plan)
    monkeypatch.setattr(build_policy, "require", Mock())
    monkeypatch.setattr(jobs, "Job", lambda *a: nullcontext(job))
    monkeypatch.setattr(jobs,"status",lambda:{"active":[]})
    calls = []
    fake = Mock()
    fake.begin.side_effect = lambda *a: calls.append("begin") or {}
    fake.built.side_effect = lambda b: calls.append("built")
    fake.observe.side_effect = lambda b,p: calls.append("observe") or "watch"
    monkeypatch.setattr(Tools,"artifact_identity",fake,raising=False)
    monkeypatch.setattr(ueagent.subprocess,"CREATE_NO_WINDOW",0,raising=False)

    def launch(argv, **kwargs):
        calls.append(argv[0])
        return Mock()

    monkeypatch.setattr(ueagent.subprocess,"Popen",launch)

    def run(*, strict, manifest=True, outcome=NEW, exit_code=0, build_exit=0, identity="UNVERIFIED"):
        def wait(*args):
            calls.append("wait")
            if outcome:
                target = next((tmp_path/"Runs").iterdir())/"Automation"
                target.mkdir()
                ueagent.write(target/"index.json",outcome)
            return exit_code

        monitor.wait.side_effect = wait
        monkeypatch.setattr(build_watch, "supervise", lambda *a: build_exit)
        fake.current.side_effect = lambda *a: calls.append("current") or {"status":identity,"reasons":[]}
        fake.finish.side_effect = lambda *a: calls.append("finish") or {"status":identity,"reasons":[]}
        argv = ["ueagent", "run", "--native", "--project", str(project), "--test", "Water"]
        if manifest:
            required = tmp_path / "expected.json"
            ueagent.write(required, REQUIRED)
            argv.extend(["--expect-tests", str(required)])
        if strict:
            argv.append("--strict-identity")
        monkeypatch.setattr(sys, "argv", argv)
        code = ueagent.main()
        folder, = (tmp_path/"Runs").iterdir()
        result = ueagent.read_json(folder/"result.json")
        assert code == int(result["status"] != "PASS")
        assert result["build_exit"] == build_exit
        assert result["strict_identity"] is strict
        if manifest:
            assert ueagent.read_json(folder/"manifest.json")["expected_tests"] == REQUIRED
        if build_exit:
            assert calls == (["begin", "Build"] if strict else ["Build"])
        else:
            if strict:
                assert calls == ["begin","Build","built","Editor","observe","wait","finish"]
                fake.begin.assert_called_once_with(project.resolve(), env, "DemoEditor", folder)
                fake.finish.assert_called_once_with({}, "watch", folder/"Automation/index.json", exit_code)
            else:
                assert calls == ["Build", "Editor", "current", "wait"]
                for operation in (fake.begin, fake.built, fake.observe, fake.finish):
                    operation.assert_not_called()
                assert not list(folder.glob("artifact*.json"))
            assert result["editor_exit"] == exit_code
            assert result["artifact"]["status"] == identity
        return result

    return run


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("outcome, exit_code, status", [
    (OLD,0,"INCOMPLETE"), (NEW,0,"PASS"), (NEW,5,"ERROR"), (None,0,"ERROR"),
    ({"tests":[dict(fullTestPath=REQUIRED[0],state="Fail")]},5,"FAIL"),
])
def test_mock_run_order_and_result(native_run, strict, outcome, exit_code, status):
    result = native_run(strict=strict, outcome=outcome, exit_code=exit_code,
                        identity="VERIFIED" if strict else "UNVERIFIED")
    assert result["status"] == status
    assert result["raw_status"] == (report.verdict(outcome,"Water") if outcome else "ERROR")


@pytest.mark.parametrize("manifest", [False, True])
@pytest.mark.parametrize("strict, identity, status", [
    (False, "UNVERIFIED", "PASS"), (True, "UNVERIFIED", "UNVERIFIED"),
    (False, "STALE", "STALE"), (True, "STALE", "STALE"),
])
def test_no_retry_or_implicit_strict_check(native_run, manifest, strict, identity, status):
    result = native_run(strict=strict, manifest=manifest, identity=identity)
    assert result["raw_status"] == "PASS"
    assert result["status"] == status


@pytest.mark.parametrize("strict", [False, True])
def test_failed_build_never_retries_or_launches_editor(native_run, strict):
    result = native_run(strict=strict, build_exit=6)
    assert result["status"] == "ERROR"
    assert "editor_exit" not in result
