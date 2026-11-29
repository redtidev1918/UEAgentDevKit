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
