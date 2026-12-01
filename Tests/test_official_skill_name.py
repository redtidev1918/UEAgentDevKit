"""Epic MCP registered in a Claude project must use the name Epic's official skills look for."""
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Tools" / "provider" / "scripts"))
import register_client


def test_epic_mcp_in_claude_project_uses_official_skill_name():
    args = SimpleNamespace(provider="epic-mcp", name=None)
    assert register_client.host_entry_name(args, "claude", "epic-mcp-58-abc") == "unreal-mcp"


def test_other_hosts_providers_and_explicit_names_are_unchanged():
    assert register_client.host_entry_name(SimpleNamespace(provider="epic-mcp", name=None), "codex", "n") == "n"
    assert register_client.host_entry_name(SimpleNamespace(provider="monolith", name=None), "claude", "n") == "n"
    assert register_client.host_entry_name(SimpleNamespace(provider="epic-mcp", name="mine"), "claude", "mine") == "mine"


def test_connect_summary_keeps_the_cold_start_flag():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "Tools"))
    import connect_editor
    summary = connect_editor.summarize_report({"ok": True, "launched": True, "identity": {"pid": 7}})
    assert summary["launched"] is True
