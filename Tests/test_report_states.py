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
