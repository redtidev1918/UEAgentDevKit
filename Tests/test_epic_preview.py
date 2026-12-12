import asyncio
import json
from types import SimpleNamespace

import pytest

from Tools.provider.scripts.probe import read_epic_blueprint


def test_preview_reads_graph_from_the_requested_asset():
    group = "BlueprintToolsets.BlueprintToolset"
    asset = "/Game/DevKitPreview/BP_PreviewPawn"
    path = asset + ".BP_PreviewPawn"

    class Session:
        async def call_tool(self, name, arguments):
            if name == "list_toolsets":
                body = f"- {group}: Blueprint operations"
            elif name == "describe_toolsets":
                assert arguments == {"toolset_names": [group]}
                body = json.dumps({"toolsets": {group: {"tools": [{"name": f"{group}.ListGraphs"}]}}})
            else:
                assert name == "call_tool"
                assert arguments == {
                    "toolset_name": group,
                    "tool_name": "ListGraphs",
                    "arguments": {"blueprint": {"refPath": path}},
                }
                body = json.dumps({"returnValue": [{"refPath": self.graph}]})
            return SimpleNamespace(isError=False, content=[SimpleNamespace(type="text", text=body)])

    session = Session()
    session.graph = path + ":EventGraph"
    evidence = asyncio.run(read_epic_blueprint(session, asset, preview_59=True))
    assert evidence["verified"] and evidence["role"] == "blueprint"
    session.graph = "/Game/Other.Other:EventGraph"
    assert not asyncio.run(read_epic_blueprint(session, asset, preview_59=True))["verified"]


@pytest.fixture
def preview_target(tmp_path, monkeypatch):
    import sys
    from pathlib import Path

    tools = Path(__file__).resolve().parents[1] / "Tools"
    monkeypatch.syspath_prepend(str(tools))
    monkeypatch.syspath_prepend(str(tools / "provider/scripts"))
    import connect
    import connect_editor
    import discover

    project = tmp_path / "Host.uproject"
    project.write_text('{"EngineAssociation":"5.9"}')
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(connect_editor, "find_engine", lambda *args: tmp_path)
    snapshot = {
        "errors": [], "editor_pids": [59],
        "build_version": {"MajorVersion": 5, "MinorVersion": 9, "PatchVersion": 0},
        "http_candidates": [
            {"listener_pids": [pid], "provider_hint": "ModelContextProtocol",
             "url": f"http://127.0.0.1:{port}/mcp"}
            for pid, port in [(58, 19580), (59, 19590)]
        ],
    }
    monkeypatch.setattr(discover, "discover", lambda *args: snapshot)

    def forbidden(*args, **kwargs):
        pytest.fail("No handshake, asset probe or launch allowed for a mismatched port")

    import launch_editor
    monkeypatch.setattr(launch_editor, "prepare", forbidden)
    monkeypatch.setattr(connect, "handshake", forbidden)
    monkeypatch.setattr(connect_editor, "verify_and_register", forbidden)
    monkeypatch.setattr(discover, "snapshot", forbidden)
    return project, snapshot, connect_editor, connect


def test_project_argument_cannot_be_another_editors_reference(preview_target):
    project, _, editor, _ = preview_target
    assert editor.single_project_argument(f'Editor.exe "{project}"', project)
    assert editor.single_project_argument(f'Editor.exe -Project="{project}" -log', project)
    assert not editor.single_project_argument(f'Editor.exe -ReferenceProject="{project}"', project)
    assert not editor.single_project_argument(f'Editor.exe Other.uproject -Ref="{project}"', project)


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost", "[::1]", "example.org"])
def test_only_loopback_bypasses_proxy_settings(monkeypatch, host):
    from Tools.provider.scripts import probe

    class Inspected(Exception):
        pass

    def transport(endpoint, headers, **options):
        if host == "example.org":
            assert not options
        else:
            client = options["httpx_client_factory"]()
            assert not client.trust_env
        raise Inspected

    monkeypatch.setenv("HTTP_PROXY", "http://127.0.0.1:49999")
    monkeypatch.setenv("NO_PROXY", "")
    monkeypatch.setattr(probe, "streamablehttp_client", transport)
    args = SimpleNamespace(transport="http", endpoint=f"http://{host}:19590/mcp",
                           bearer_token_file=None, bearer_token_env=None)
    with pytest.raises(Inspected):
        asyncio.run(probe.probe(args))


@pytest.mark.parametrize("failure", ["exit", "pid", "port", "shadow"])
def test_preview_never_switches_startup_target(preview_target, tmp_path, monkeypatch, failure):
    import discover
    import launch_editor

    project, snapshot, editor, connect = preview_target
    project.write_text(json.dumps({"EngineAssociation": "5.9", "AdditionalPluginDirectories": ["Extra"],
                                   "Plugins": [{"Name": "BlueprintToolsets", "Enabled": True}]}))
    folder = tmp_path / "Engine/Plugins/Experimental/Toolsets/BlueprintToolsets"
    folder.mkdir(parents=True)
    (folder / "BlueprintToolsets.uplugin").write_text("{}")
    monkeypatch.setattr(connect, "plugin_state", lambda *args: [
        {"plugin": "ModelContextProtocol", "enabled": True, "declared_engine": "5.9.0"}])
    monkeypatch.setattr(discover, "discover", lambda *a: dict(snapshot, editor_pids=[], http_candidates=[]))

    def launch(*args, **kwargs):
        if failure == "exit":
            raise launch_editor.LaunchError("wait", "Editor exited", pid=57, discover=snapshot)
        if failure == "shadow":
            pytest.fail("must reject shadowed toolset before launch")
        if failure == "port":
            port = int(args[2][-1].split("=")[1])
            snapshot["http_candidates"][1]["url"] = f"http://127.0.0.1:{port % 65535 + 1}/mcp"
        return {"action": "launched", "pid": 57 if failure == "pid" else 59, "discover": snapshot}

    if failure == "shadow":
        (tmp_path / "Extra").mkdir()
        (tmp_path / "Extra/BlueprintToolsets.uplugin").write_text("{}")
    monkeypatch.setattr(launch_editor, "prepare", launch)
    args = SimpleNamespace(project=project, engine=None, epic_preview=True, mcp_port=None,
                           provider="epic-mcp", capability="blueprint", client="codex",
                           asset="/Game/DevKitPreview/BP_PreviewPawn", no_install=True,
                           no_register=True, auto_enable=False, dry_run=False)
    result = editor.auto(args)
    assert not result["ok"]
    if failure == "port":
        assert "port changed" in result["roles"][0]["attempts"][-1]["error"]


def test_preview_rejects_foreign_port_before_handshake(preview_target):
    project, snapshot, connect_editor, _ = preview_target
    args = SimpleNamespace(project=project, engine=None, epic_preview=True, mcp_port=19580)
    for pids in ([59], []):
        snapshot["editor_pids"] = pids
        with pytest.raises(ValueError, match="--mcp-port 19580"):
            connect_editor.auto(args)


def test_preview_discovery_rejects_only_foreign_listener(preview_target, tmp_path, monkeypatch):
    project, snapshot, connect_editor, connect = preview_target
    snapshot["http_candidates"] = snapshot["http_candidates"][:1]
    project.write_text(json.dumps({"EngineAssociation": "5.9", "Plugins": [
        {"Name": "BlueprintToolsets", "Enabled": True}
    ]}))
    descriptor = tmp_path / "Engine/Plugins/Experimental/Toolsets/BlueprintToolsets/BlueprintToolsets.uplugin"
    descriptor.parent.mkdir(parents=True)
    descriptor.write_text("{}")
    monkeypatch.setattr(connect, "plugin_state", lambda *args: [
        {"plugin": "ModelContextProtocol", "enabled": True, "declared_engine": "5.9.0"}
    ])
    args = SimpleNamespace(project=project, engine=None, epic_preview=True, mcp_port=None,
                           provider="epic-mcp", capability="blueprint", client="codex",
                           asset="/Game/DevKitPreview/BP_PreviewPawn", no_install=True,
                           no_register=True, auto_enable=False, dry_run=False)
    result = connect_editor.auto(args)
    assert not result["ok"] and not result.get("launched")
    assert "endpoint missing" in result["roles"][0]["attempts"][-1]["error"]
