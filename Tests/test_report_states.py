import pytest
from Tools.report import verdict
from Tools.environment import inspect

@pytest.mark.parametrize(("states", "expected"), [
    ([], "NOT_RUN"), (["Success"], "PASS"), (["Fail"], "FAIL"),
    (["InProcess"], "ERROR"), (["Success", "Success"], "ERROR"),
])
def test_report_states(states, expected):
    cases = [{"fullTestPath": "DevKit.Case", "state": state} for state in states]
    assert verdict({"tests": cases}, "DevKit.Case") == expected

def test_version_conflict(tmp_path):
    project = tmp_path / "Lab.uproject"
    project.write_text('{"EngineAssociation":"5.8"}')
    version = tmp_path / "Engine/Build/Build.version"
    version.parent.mkdir(parents=True)
    version.write_text('{"MajorVersion":5,"MinorVersion":7,"PatchVersion":4}')
    with pytest.raises(ValueError, match="conflicts"):
        inspect(project, tmp_path)

@pytest.mark.parametrize(("states", "status", "counts"), [
    (["Success", "Success"], "PASS", {"PASS": 2}),
    (["Success", "Fail"], "FAIL", {"PASS": 1, "FAIL": 1}),
    (["Success", "Skipped"], "ERROR", {"PASS": 1, "SKIPPED": 1}),
    (["Success", "InProcess"], "ERROR", {"PASS": 1, "ERROR": 1}),
])
def test_prefix_records_each_descendant(states, status, counts):
    from Tools.report import summarize
    paths = ["Game.Flight.Land", "Game.Flight.Input.Steer"]
    rows = [dict(fullTestPath=path, state=state) for path, state in zip(paths, states)]
    rows.append(dict(fullTestPath="Game.FlightSchool.Fly", state="Success"))
    result = summarize({"tests": rows}, "Game.Flight")
    assert result["status"] == status
    assert result["counts"] == counts
    assert [case["fullTestPath"] for case in result["cases"]] == paths
    assert [case["state"] for case in result["cases"]] == states
    assert verdict({"tests": rows}, "Game.Fli") == "NOT_RUN"
