import json
import sys
from unittest.mock import Mock
import pytest
from Tools import optional_diagnostics as diag

def test_inspector_rejects_reowned_port(tmp_path, monkeypatch):
    monkeypatch.setattr(diag.sys, "platform", "win32")
    project = tmp_path / "Isolated.uproject"
    project.write_text("{}")
    report = tmp_path / "connect.json"
    report.write_text(json.dumps({"roles": [{"role": "editor", "connection": {
        "endpoint": "http://127.0.0.1:19884/mcp", "identity": {"verified": True, "pid": 25}}}]}))
    output = tmp_path / "schema.json"
    monkeypatch.setattr(sys, "argv", ["inspector", "--project", str(project), "--report", str(report),
                                      "--snapshot", str(output)])
    monkeypatch.setattr(diag, "editors", lambda: [{"project": str(project), "pid": 25}])
    call = Mock(return_value="26")
    monkeypatch.setattr(diag.subprocess, "check_output", call)
    with pytest.raises(ValueError, match="owner changed"):
        diag.main("inspector")
    assert call.call_count == 1
    assert not output.exists()

def test_same_name_project_is_not_target(tmp_path, monkeypatch):
    project = tmp_path / "Sample.uproject"
    project.touch()
    monkeypatch.setattr(sys, "argv", ["windows", "--project", str(project)])
    monkeypatch.setattr(diag, "editors", lambda: [{"project": str(tmp_path/"other"/project.name), "pid": 9}])
    with pytest.raises(ValueError, match="exact project"):
        diag.main("windows")
