import asyncio
import json
from types import SimpleNamespace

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
