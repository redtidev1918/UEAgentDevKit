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
@pytest.mark.parametrize("preview", [True, False])
def test_never_switches_startup_target(preview_target, tmp_path, monkeypatch, failure, preview):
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
    args = SimpleNamespace(project=project, engine=None, epic_preview=preview, mcp_port=None,
                           provider="epic-mcp" if preview else "auto", capability="blueprint", client="codex",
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


@pytest.mark.parametrize("preview", [True, False])
def test_discovery_rejects_only_foreign_listener(preview_target, tmp_path, monkeypatch, preview):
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
    args = SimpleNamespace(project=project, engine=None, epic_preview=preview, mcp_port=None,
                           provider="epic-mcp" if preview else "auto", capability="blueprint", client="codex",
                           asset="/Game/DevKitPreview/BP_PreviewPawn", no_install=True,
                           no_register=True, auto_enable=False, dry_run=False)
    result = connect_editor.auto(args)
    assert not result["ok"] and not result.get("launched")
    assert "endpoint missing" in result["roles"][0]["attempts"][-1]["error"]


def test_default_59_playtest_preset_cannot_mask_missing_mcp(preview_target, tmp_path, monkeypatch):
    project, snapshot, editor, connect = preview_target
    snapshot["http_candidates"] = snapshot["http_candidates"][:1]
    project.write_text(json.dumps({"EngineAssociation": "5.9", "Plugins": [
        {"Name": "UnrealAgentPlayer", "Enabled": True}]}))
    folder = tmp_path / "Engine/Plugins/Experimental/Toolsets/EditorToolset"
    folder.mkdir(parents=True)
    (folder / "EditorToolset.uplugin").write_text("{}")
    monkeypatch.setattr(connect, "plugin_state", lambda *a: [
        {"plugin": "ModelContextProtocol", "enabled": True, "declared_engine": "5.9.0"}])
    monkeypatch.setattr(editor, "read_playtest_preset", lambda *a: {"state": "preset-discovered"})
    args = SimpleNamespace(project=project, engine=None, provider="auto", capability="auto",
                           asset=None, client="codex", no_install=False, no_register=False,
                           auto_enable=False, dry_run=False)
    result = editor.auto(args)
    assert result["playtest"]["state"] == "preset-discovered"
    assert not result["ok"] and not result["verified_capabilities"]
    assert "endpoint missing" in editor.summarize_report(result)["error"]


@pytest.mark.parametrize("platform", ["win32", "darwin"])
def test_default_59_scope_and_no_install(preview_target, tmp_path, monkeypatch, platform):
    monkeypatch.setattr("sys.platform", platform)
    project, snapshot, editor, connect = preview_target
    snapshot["editor_pids"] = []
    snapshot["http_candidates"] = []
    project.write_text(json.dumps({"EngineAssociation": "5.9", "Plugins": [
        {"Name": "BlueprintToolsets", "Enabled": True}
    ]}))
    for name in ("EditorToolset", "BlueprintToolsets"):
        folder = tmp_path / "Engine/Plugins/Experimental/Toolsets" / name
        folder.mkdir(parents=True)
        (folder / f"{name}.uplugin").write_text("{}")

    def plugins(project, engine, name, model):
        assert name == "epic-mcp"
        return [{"plugin": "ModelContextProtocol", "enabled": True, "declared_engine": "5.9.0"}]

    monkeypatch.setattr(connect, "plugin_state", plugins)
    monkeypatch.setattr(editor, "install", lambda *a, **kw: pytest.fail("unexpected install"))
    args = SimpleNamespace(project=project, engine=None, provider="auto", capability="auto",
                           asset=None, client="codex", no_install=False, no_register=False,
                           auto_enable=False, dry_run=True)
    plan = editor.auto(args)
    assert not plan["installations"]
    assert [(r["role"], r["provider"]) for r in plan["roles"] if r["provider"]] == [
        ("editor", "epic-mcp")]
    args.capability = "blueprint"
    with pytest.raises(ValueError, match="--asset"):
        editor.auto(args)
    args.asset = "/Game/Fixture"
    plan = editor.auto(args)
    assert plan["provider"] == "epic-mcp" and plan["roles"][0]["state"] == "eligible"
    assert not plan["installations"] and "preview" not in plan
    shadow = tmp_path / "Plugins/BlueprintToolsets.uplugin"
    shadow.parent.mkdir()
    shadow.write_text("{}")
    assert editor.auto(args)["roles"][0]["state"] == "failed"
    args.provider = "monolith"
    with pytest.raises(ValueError, match="Epic MCP"):
        editor.auto(args)


@pytest.mark.parametrize("ue59", [False, True])
def test_camera_schema_and_normalized_transform(ue59, capsys):
    from Tools.provider.scripts.probe import read_epic_camera

    group = "EditorToolset.EditorAppToolset"
    tools = {"tools": [{"name": group + ".GetCameraTransform"}]}
    xyz = {"x": 1, "y": 2, "z": 3}
    rotation = {"pitch": 0, "yaw": 1, "roll": 2}
    expected = {"location": xyz, "rotation": rotation, "scale": xyz}

    class Session:
        async def call_tool(self, name, arguments):
            if name == "list_toolsets":
                text = group
            elif name == "call_tool":
                assert arguments == {"toolset_name": group, "tool_name": "GetCameraTransform",
                                     "arguments": {}}
                text = json.dumps({"returnValue": self.transform})
            elif ue59:
                assert name == "describe_toolsets" and arguments == {"toolset_names": [group]}
                text = json.dumps({"toolsets": {group: tools}})
            else:
                assert name == "describe_toolset" and arguments == {"toolset_name": group}
                text = json.dumps(tools)
            return SimpleNamespace(isError=False, content=[SimpleNamespace(type="text", text=text)])

    session = Session()
    session.transform = {"translation": xyz, "rotation": rotation, "scale3D": xyz} if ue59 else expected
    asyncio.run(read_epic_camera(session, ue59))
    assert json.loads(capsys.readouterr().out)["GetCameraTransform"] == expected
    session.transform = {}
    with pytest.raises(RuntimeError):
        asyncio.run(read_epic_camera(session, ue59))


@pytest.mark.parametrize("scenario", ["owner_changed", "expired", "ready"])
def test_cold_readback_rechecks_owner_before_retry(preview_target, tmp_path, monkeypatch, scenario):
    import launch_editor
    import discover

    project, snapshot, editor, connect = preview_target
    folder = tmp_path / "Engine/Plugins/Experimental/Toolsets/EditorToolset"
    folder.mkdir(parents=True)
    (folder / "EditorToolset.uplugin").write_text("{}")
    snapshot.update(target_listeners=[{"LocalPort": 19590, "LocalAddress": "127.0.0.1"}])
    monkeypatch.setattr(discover, "discover", lambda *a: dict(snapshot, editor_pids=[], http_candidates=[]))
    def launch(project, engine, flags, **kwargs):
        nonlocal port
        port = int(flags[-1].split("=")[1])
        snapshot["http_candidates"][1]["url"] = f"http://127.0.0.1:{port}/mcp"
        snapshot["target_listeners"][0]["LocalPort"] = port
        return {"action": "launched", "pid": 59, "discover": snapshot}

    port = None
    monkeypatch.setattr(launch_editor, "prepare", launch)
    monkeypatch.setattr(connect, "plugin_state", lambda *a: [
        {"plugin": "ModelContextProtocol", "enabled": True, "declared_engine": "5.9.0"}])
    monkeypatch.setattr(connect, "handshake", lambda *a, **kw: {"tool_count": 4})
    elapsed = 0

    def advance(seconds):
        nonlocal elapsed
        elapsed += seconds

    monkeypatch.setattr(editor, "time", SimpleNamespace(monotonic=lambda: elapsed, sleep=advance))
    calls = []
    owners = [59]
    monkeypatch.setattr(discover, "snapshot", lambda: {"listeners": snapshot["target_listeners"]})

    def listener_owners(listeners, observed_port):
        assert observed_port == port
        if calls and scenario == "expired":
            advance(30)
        return owners

    monkeypatch.setattr(discover, "listener_owners", listener_owners)
    monkeypatch.setattr(launch_editor, "running_editors", lambda *a: [
        {"pid": 59, "exe": str(tmp_path / "UnrealEditor.exe"), "command_line": f'Editor.exe "{project}"'}])

    def readback(args, details, env, check_identity):
        calls.append(details["endpoint"])
        assert len(calls) <= 2
        if len(calls) == 2:
            assert args.readback_timeout == 29
        if scenario == "owner_changed":
            owners[:] = [58]
        return dict(details, viewport={"verified": len(calls) == 2})

    monkeypatch.setattr(editor, "verify_and_register", readback)
    args = SimpleNamespace(project=project, engine=None, provider="auto", capability="editor",
                           client="codex", no_install=False, no_register=False,
                           auto_enable=False, dry_run=False)
    result = editor.auto(args)
    assert result["ok"] == (scenario == "ready")
    assert calls == [f"http://127.0.0.1:{port}/mcp"] * (2 if scenario == "ready" else 1)
