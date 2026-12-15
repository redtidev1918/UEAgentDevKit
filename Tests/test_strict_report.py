"""Regression for a fresh one-case PASS masking an omitted required case."""
import json
import sys
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import Tools
import ueagent
from Tools import report


# Same shape and ordering as the two redacted Automation exports.
REQUIRED = ["Water.HistoricalVortex", "Water.Spray"]
OLD = {"tests": [{"fullTestPath": REQUIRED[1], "state": "Success"}]}
NEW = {"tests": [{"fullTestPath": REQUIRED[0], "state": "Success"}, *OLD["tests"]]}


def test_one_case_does_not_complete_the_group():
    assert report.verdict(OLD, "Water") == "PASS"
    result = report.summarize(OLD, "Water", expected=REQUIRED)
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


def test_duplicate_and_failure_do_not_disappear_behind_stale_artifact():
    failed = dict(fullTestPath=REQUIRED[1], state="Fail", entries=[{"event":{"message":"assertion failed"}}])
    artifact = {"status":"STALE", "reasons":["wrong module"]}
    result = report.summarize({"tests":[*NEW["tests"],failed]}, "Water", expected=REQUIRED, artifact=artifact)
    assert result["status"] == result["raw_status"] == "FAIL"
    assert result["failures"] == [failed]
    assert result["completeness"]["duplicates"] == [REQUIRED[1]]
    assert result["artifact"] == artifact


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
    (None,"UNVERIFIED"), ("VERIFIED","PASS"), ("STALE","STALE"), ("UNVERIFIED","UNVERIFIED"),
])
def test_offline_cli(tmp_path, monkeypatch, capsys, receipt, final):
    required, index = tmp_path/"expected.json", tmp_path/"index.json"
    ueagent.write(required, REQUIRED)
    ueagent.write(index, NEW)
    verify = Mock(return_value={"status":receipt,"reasons":[]})
    monkeypatch.setattr(Tools, "artifact_identity", SimpleNamespace(verify=verify), raising=False)
    argv = ["ueagent","check-report",str(index),"--test","Water"]
    monkeypatch.setattr(sys, "argv", argv)
    assert ueagent.main() == 0
    assert json.loads(capsys.readouterr().out) == {"status":"PASS","test":"Water"}
    argv.extend(["--expect-tests",str(required)])
    if receipt:
        argv.extend(["--evidence",str(tmp_path)])
    assert ueagent.main() == int(final!="PASS")
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == final and result["raw_status"] == "PASS"
    assert result["completeness"]["status"] == "COMPLETE"
    assert result["artifact"]["status"] == (receipt or "UNVERIFIED")
    assert result["index"] == str(index)
    if receipt:
        verify.assert_called_once_with(tmp_path,index,expected=REQUIRED,test="Water")
    else:
        verify.assert_not_called()


@pytest.mark.parametrize("outcome, exit_code, status", [
    (OLD,0,"INCOMPLETE"), (NEW,0,"PASS"), (NEW,5,"ERROR"), (None,0,"ERROR"),
    ({"tests":[dict(fullTestPath=REQUIRED[0],state="Fail")]},5,"FAIL"),
])
def test_mock_run_order_and_result(tmp_path, monkeypatch, outcome, exit_code, status):
    from Tools.Hygiene import build_watch, jobs, lfs, lifecycle, recovery, resources, storage
    project = tmp_path/"Demo.uproject"
    env = dict(engine=str(tmp_path),modules=["Demo"],editors=[],missing=[],version="5.9",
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
    monkeypatch.setattr(build_watch,"supervise",lambda *a:0)
    monkeypatch.setattr(jobs,"status",lambda:{"active":[]})
    calls = []
    fake = Mock()
    fake.begin.side_effect = lambda *a: calls.append("begin") or {}
    fake.built.side_effect = lambda b: calls.append("built")
    fake.observe.side_effect = lambda b,p: calls.append("observe") or "watch"
    fake.finish.side_effect = lambda *a: calls.append("finish") or {"status":"VERIFIED","reasons":[]}
    monkeypatch.setattr(Tools,"artifact_identity",fake,raising=False)
    monkeypatch.setattr(ueagent.subprocess,"CREATE_NO_WINDOW",0,raising=False)

    def launch(argv, **kwargs):
        calls.append(argv[0])
        return Mock()

    def wait(*args):
        calls.append("wait")
        if outcome:
            target = next((tmp_path/"Runs").iterdir())/"Automation"
            target.mkdir()
            ueagent.write(target/"index.json",outcome)
        return exit_code

    monkeypatch.setattr(ueagent.subprocess,"Popen",launch)
    monitor.wait.side_effect = wait
    args = SimpleNamespace(engine=None,target=None,native=True,test="Water",timeout=5)
    assert ueagent._execute(args,project,plan,job,expected=REQUIRED) == int(status!="PASS")
    folder = next((tmp_path/"Runs").iterdir())
    assert calls == ["begin","Build","built","Editor","observe","wait","finish"]
    fake.begin.assert_called_once_with(project,env,"DemoEditor",folder)
    fake.finish.assert_called_once_with({},"watch",folder/"Automation/index.json",exit_code)
    assert ueagent.read_json(folder/"manifest.json")["expected_tests"] == REQUIRED
    result = ueagent.read_json(folder/"result.json")
    assert result["status"] == status
    assert result["raw_status"] == (report.verdict(outcome,"Water") if outcome else "ERROR")
    assert result["artifact"]["status"] == "VERIFIED"
