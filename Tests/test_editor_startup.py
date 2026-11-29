"""A stale log must not block a new launch after a port moves to a known project."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Tools/provider/scripts"))
from launch_editor import ambiguous_listeners


def test_guard_keeps_unknown_owner_and_ignores_other_project(tmp_path):
    target = tmp_path / "playtest" / "Game.uproject"
    other = tmp_path / "original" / "Game.uproject"
    for path in (target, other):
        path.parent.mkdir()
        path.touch()
    snapshot = {"processes": [
        {"ProcessId": 42, "CommandLine": f'UnrealEditor.exe "{other}" -log'},
        {"ProcessId": 43, "CommandLine": None},
    ]}
    rows = [
        {"url": "other", "listener_pids": [42]},
        {"url": "unverified", "listener_pids": [43]},
        {"url": "mixed", "listener_pids": [42, 44]},
        {"url": "nwiro", "listener_pids": [43], "provider_hint": "NwiroIntegrationKit"},
        {"url": "closed", "listener_pids": []},
    ]
    assert ambiguous_listeners(target, snapshot, rows) == ["unverified", "mixed", "nwiro"]
    assert ambiguous_listeners(target, snapshot, rows, ("monolith",)) == ["unverified", "mixed"]
