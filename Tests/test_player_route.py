import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
import pytest

def test_player_route_requires_live_listener_owner(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "Tools"))
    import connect_editor
    project = tmp_path / "Sample.uproject"
    directory = tmp_path / "Saved/Logs"
    directory.mkdir(parents=True)
    (directory/"Sample.log").write_text("LogUAPRuntime: Agent RC HTTP port set to 19895")
    discover = SimpleNamespace(snapshot=lambda: {"listeners": []}, listener_owners=Mock(return_value=[77]))
    launch = SimpleNamespace(running_editors=lambda *args: [{"pid": 77, "exe": str(tmp_path/"Editor.exe")}])
    transport = Mock()
    transport.return_value.getresponse.return_value.status = 200
    transport.return_value.getresponse.return_value.read.return_value = json.dumps(
        {"Presets": [{"Name": "UAP_Preset"}]}).encode()
    monkeypatch.setattr(connect_editor.http.client, "HTTPConnection", transport)
    result = connect_editor.read_playtest_preset(project, tmp_path, 77, discover, launch)
    assert result["state"] == "preset-discovered"
    transport.return_value.request.assert_called_once_with("GET", "/remote/presets")
    discover.listener_owners.return_value = [88]
    with pytest.raises(ValueError, match="identity changed"):
        connect_editor.read_playtest_preset(project, tmp_path, 77, discover, launch)
    assert transport.call_count == 1
