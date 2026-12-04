import argparse
import json
from types import SimpleNamespace

import pytest

from Tools.Hygiene.lifecycle import space_budget
from Tools.mcp_endpoint import probe
from Tools.project_profile import apply_project_defaults


def test_profile_paths_relative_to_profile_and_cli_wins(tmp_path):
    profile = tmp_path / "config" / "profile.json"
    profile.parent.mkdir()
    profile.write_text(json.dumps({
        "project": "../Game.uproject",
        "engine": "../Engine Root",
        "automation": {
            "test": "Game.Smoke",
            "target": "GameEditor",
            "editor_args": ["-DisablePlugins=Monolith"],
        },
    }))
    args = argparse.Namespace(profile=profile, action="run", project=None, engine=None,
                              target=None, test="Game.Override", editor_arg=["-NoVerifyGC"])
    apply_project_defaults(args, tmp_path / "Fixture.uproject")
    assert args.project.resolve() == tmp_path / "Game.uproject"
    assert args.engine.resolve() == tmp_path / "Engine Root"
    assert args.target == "GameEditor"
    assert args.test == "Game.Override"
    assert args.editor_arg == ["-DisablePlugins=Monolith", "-NoVerifyGC"]


def test_profile_rejects_invalid_editor_args(tmp_path):
    profile = tmp_path / "profile.json"
    profile.write_text(json.dumps({
        "project": "Game.uproject",
        "automation": {"editor_args": ["-DisablePlugins=Monolith", ""]},
    }))
    args = argparse.Namespace(profile=profile, action="run", project=None, engine=None,
                              target=None, test="Game.Smoke", editor_arg=[])
    with pytest.raises(ValueError, match="editor_args"):
        apply_project_defaults(args, tmp_path / "Fixture.uproject")


def test_disk_budget_has_no_workstation_drive_policy(tmp_path, monkeypatch):
    gib = 1024**3
    monkeypatch.delenv("UEAGENT_RESERVE_GIB", raising=False)
    monkeypatch.delenv("UEAGENT_TARGET_GIB", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    monkeypatch.setattr("Tools.Hygiene.lifecycle.shutil.disk_usage",
                        lambda _: SimpleNamespace(free=5 * gib))
    assert not space_budget(tmp_path, gib)["allowed"]
    assert space_budget(tmp_path, gib)["reserve_bytes"] == 20 * gib
    monkeypatch.setenv("UEAGENT_RESERVE_GIB", "3")
    monkeypatch.setenv("UEAGENT_TARGET_GIB", "6")
    budget = space_budget(tmp_path, 2 * gib)
    assert budget["allowed"] and budget["below_target"]


@pytest.mark.parametrize("url", [
    "http://example.com:8000/mcp",
    "http://name:secret@127.0.0.1:8000/mcp",
    "http://127.0.0.1/mcp",
])
def test_mcp_rejects_remote_endpoint_and_embedded_credentials(url):
    with pytest.raises(ValueError, match="loopback"):
        probe(url)
