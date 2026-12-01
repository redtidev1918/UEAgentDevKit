"""Exercise configuration and PIE ownership without launching UE."""

import asyncio
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Tools"))
import scenario


def test_requires_matching_key_release_and_explicit_probe_permission(tmp_path):
    profile = {"version": 1, "seconds": 5, "steps": [{"op": "down", "key": "W"}],
               "assertions": [{"field": "displacement_cm", "op": "gte", "value": 100}]}
    file = tmp_path / "scenario.json"
    file.write_text(json.dumps(profile))
    with pytest.raises(ValueError, match="Release every pressed key"):
        scenario.load_profile(file, False)
    profile["steps"].append({"op": "up", "key": "W"})
    profile["probe"] = "state.py"
    file.write_text(json.dumps(profile))
    (file.parent / "state.py").write_text('print("{}")')
    with pytest.raises(ValueError, match="--allow-project-probe"):
        scenario.load_profile(file, False)
    parsed, probe = scenario.load_profile(file, True)
    assert probe == 'print("{}")'
    assert scenario.evaluate(parsed["assertions"], {"after": {}})[0]["passed"] is False


@pytest.mark.parametrize("existing", [True, False])
def test_pie_ownership_and_timeout(existing, tmp_path, monkeypatch):
    project = tmp_path / "Fixture.uproject"
    actions = []

    async def fake_call(session, tool, payload):
        action = payload["action"]
        actions.append(action)
        if action == "run_python":
            in_pie = existing or ("start_pie" in actions and "stop_pie" not in actions)
            data = {"project": str(project), "actor": None, "world": "UEDPIE_0" if in_pie else None}
            return {"ok": True, "output": [{"output": json.dumps(data)}]}
        return {"started": True}

    monkeypatch.setattr(scenario, "call", fake_call)
    profile = {"ready_timeout": 0.01}
    expected = ValueError if existing else TimeoutError
    with pytest.raises(expected):
        asyncio.run(scenario.play(None, project, profile, None, tmp_path, None, {}))
    assert ("start_pie" in actions) is not existing
    assert ("stop_pie" in actions) is not existing
    assert json.loads((tmp_path / "events.jsonl").read_text().splitlines()[-1])["label"] == (
        "preflight" if existing else "teardown")


def test_decoupled_profile_and_options(tmp_path):
    profile = {"version": 1, "video": False, "audio": False, "steps": [{"op": "wait", "seconds": 0.01}]}
    file = tmp_path / "fast.json"
    file.write_text(json.dumps(profile))
    parsed, probe = scenario.load_profile(file, False, check_assertions=False)
    assert probe is None
    assert "seconds" not in parsed
    with pytest.raises(ValueError, match="loopback"):
        scenario.validate_endpoint("http://example.com:8080/mcp")
    assert scenario.validate_endpoint("http://127.0.0.1:12345/mcp") == "http://127.0.0.1:12345/mcp"


def test_play_without_recording_or_assertions(tmp_path, monkeypatch):
    project = tmp_path / "Fixture.uproject"
    actions = []
    pos = [0.0, 0.0, 0.0]

    async def fake_call(session, tool, payload):
        action = payload["action"]
        actions.append(action)
        if action == "run_python":
            in_pie = "start_pie" in actions and "stop_pie" not in actions
            data = {"project": str(project), "actor": "Pawn0" if in_pie else None,
                    "world": "UEDPIE_0" if in_pie else None, "cm": list(pos)}
            return {"ok": True, "output": [{"output": json.dumps(data)}]}
        if action == "pie_inject_key" and payload["params"].get("event") == "pressed":
            pos[0] += 150.0
        return {"started": True, "ok": True}

    monkeypatch.setattr(scenario, "call", fake_call)
    profile = {
        "ready_timeout": 1.0,
        "steps": [{"op": "down", "key": "W"}, {"op": "up", "key": "W"}],
        "assertions": [{"field": "displacement_cm", "op": "gte", "value": 100}],
    }
    result = {}
    asyncio.run(scenario.play(None, project, profile, None, tmp_path, None, result,
                              video=False, audio=False, run_assertions=True))
    assert result["recording"] == {"status": "SKIPPED"}
    assert result["assertions"][0]["passed"] is True
    summary = scenario.summarize_result({"status": "PASS", **result})
    assert summary["assertions"] == {"passed": 1, "total": 1}
    assert "failed_assertions" not in summary

    actions.clear()
    result_no_assert = {}
    asyncio.run(scenario.play(None, project, profile, None, tmp_path, None, result_no_assert,
                              video=False, audio=False, run_assertions=False))
    assert result_no_assert["assertions"] == []
    assert result_no_assert["recording"] == {"status": "SKIPPED"}


def test_concise_summaries_and_skip_build():
    import connect_editor
    import ueagent

    doc = ueagent.summarize_doctor({
        "project": "D:/Game/Game.uproject",
        "engine": "D:/UE_5.8",
        "version": "5.8.0",
        "missing": [],
        "editors": [{"pid": 42, "project": "D:/Game/Game.uproject"}],
        "modules": [{"Name": "Game"}],
        "declared_plugins": [{"Name": "A"}, {"Name": "B"}],
        "git": {"sha": "0123456789abcdef", "status": " M Source/Foo.cpp"},
        "mcp_inventory": {"editor_pids": [42], "http_candidates": [{"url": "http://127.0.0.1:9999/mcp"}], "errors": []},
    })
    assert doc["module_count"] == 1
    assert doc["plugin_count"] == 2
    assert doc["git_sha"] == "0123456789ab"
    assert doc["git_dirty"] is True
    assert "declared_plugins" not in doc

    conn = connect_editor.summarize_report({
        "ok": True,
        "project": "D:/Game/Game.uproject",
        "engine_version": "5.8.0",
        "readiness": "ready",
        "provider": "monolith",
        "endpoint": "http://127.0.0.1:9999/mcp",
        "identity": {"verified": True, "pid": 42},
        "roles": [{"role": "editor", "provider": "monolith", "state": "verified", "attempts": [{"provider": "monolith"}]}],
        "task_routes": {"editor": {"provider": "monolith"}},
    })
    assert conn["provider"] == "monolith"
    assert conn["endpoint"] == "http://127.0.0.1:9999/mcp"
    assert conn["identity"]["verified"] is True
    assert conn["roles"] == {"editor": {"provider": "monolith", "state": "verified"}}
    assert "task_routes" not in conn


def test_mouse_axis_accepts_raw_counts_and_hold(tmp_path):
    def load(step):
        file = tmp_path / "scenario.json"
        file.write_text(json.dumps({"version": 1, "seconds": 5, "steps": [step],
                                    "assertions": [{"field": "seconds", "op": "gte", "value": 0}]}))
        return scenario.load_profile(file, False)

    load({"op": "axis", "key": "MouseY", "value": -40, "hold_seconds": 0.5})
    with pytest.raises(ValueError, match="Gamepad_LeftY must be within"):
        load({"op": "axis", "key": "Gamepad_LeftY", "value": 2})
    with pytest.raises(ValueError, match="hold_seconds"):
        load({"op": "axis", "key": "MouseX", "value": 5, "hold_seconds": 61})
    with pytest.raises(ValueError, match="leave time"):
        load({"op": "axis", "key": "MouseX", "value": 5, "hold_seconds": 5})
