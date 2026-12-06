"""Read two known engine fixtures through the selected provider, using the MCP SDK."""
import argparse
import asyncio
import json
import sys
from urllib.parse import urlsplit
from pathlib import Path
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client

SKY = "/Engine/EngineSky/BP_Sky_Sphere"
ANIM = "/Engine/Tutorial/SubEditors/TutorialAssets/Character/TutorialTPP_AnimBlueprint"


def http_transport(url, **options):
    if sys.platform == "darwin" and urlsplit(url).hostname in {"127.0.0.1", "localhost", "::1"}:
        import httpx

        options["httpx_client_factory"] = lambda **kwargs: httpx.AsyncClient(trust_env=False, **kwargs)
    return streamablehttp_client(url, **options)


async def call(session, name, args):
    reply = await session.call_tool(name, args)
    if reply.isError or not reply.content:
        raise ValueError(str(reply.content)[:1000])
    text = reply.content[0].text
    try:
        data = json.loads(text)
    except ValueError:
        return text
    if isinstance(data, dict) and (data.get("success") is False
                                   or (data.get("ok") is False and data.get("status") != "running")
                                   or data.get("status") == "error" or data.get("error")):
        raise ValueError(str(data)[:1000])
    return data


async def graph(url, provider, capability=None, asset=None, token_file=None):
    capability = capability or ("blueprint" if provider == "nwiro" else "animgraph")
    graph_name = ("AnimGraph" if capability == "animgraph" else
                  "EventGraph" if asset else "UserConstructionScript")
    asset = asset or (ANIM if capability == "animgraph" else SKY)
    if provider == "pinwright":
        tool = "call"
        args = {"method": "blueprint.graph.get_nodes",
                "args": {"assetPath": asset, "graphName": graph_name}}
    elif provider == "nwiro":
        tool = "read_blueprint"
        args = {"assetPath": asset, "graph": graph_name}
    elif capability == "blueprint":
        tool = "blueprint_query"
        args = {"action": "get_graph_data", "params": {"asset_path": asset, "graph_name": graph_name}}
    else:
        tool = "animation_query"
        args = {"action": "get_nodes", "params": {"asset_path": asset, "graph_name": graph_name,
                                                  "include_anim_graph": True}}
    headers = ({"Authorization": "Bearer " + token_file.read_text(encoding="utf-8-sig").strip()}
               if token_file else None)
    async with http_transport(url, headers=headers) as streams, ClientSession(*streams[:2]) as session:
        init = await session.initialize()
        if init.serverInfo.name.lower() != provider:
            raise ValueError("Provider identity changed")
        data = await call(session, tool, args)
        if provider == "pinwright" and isinstance(data, dict):
            data = data.get("result", data.get("data", data))
    if not isinstance(data, dict):
        raise ValueError("Expected a graph object from the provider")
    nodes = data.get("nodes", [])
    if provider == "pinwright":
        prefix = "AnimGraphNode_" if capability == "animgraph" else "K2Node_"
        verified = data.get("graphName") == graph_name and any(
            str(node.get("nodeType", "")).rsplit(".", 1)[-1].startswith(prefix) for node in nodes)
    elif provider == "nwiro":
        verified = data.get("name") == graph_name and any(
            any(pin.get("connectedTo") for pin in node.get("pins", []))
            for node in nodes)
    elif capability == "blueprint":
        verified = data.get("graph_name") == graph_name and any(
            str(node.get("class", node.get("node_class", ""))).startswith(("K2Node_", "UK2Node_"))
            for node in nodes)
    else:
        verified = data.get("asset_path") == asset and any(
            node.get("class") == "AnimGraphNode_Root" and any(pin.get("connections", 0) > 0
                for pin in node.get("connected_pins", [])) for node in nodes)
    return dict(provider=provider, asset=asset, tool=tool, verified=verified, data=data)


async def blueprint_bridge(command, asset):
    asset = asset or SKY
    params = StdioServerParameters(command=command)
    async with stdio_client(params) as streams, ClientSession(*streams) as session:
        await session.initialize()
        ping = await call(session, "ping_ue", {})
        if not isinstance(ping, dict) or ping.get("ok") is not True:
            raise ValueError("BlueprintMCP could not confirm its editor backend")
        data = await call(session, "get_blueprint", {"name": asset})
    nodes = []
    if isinstance(data, dict) and data.get("ok") is True and data.get("path") == asset:
        graphs = [data, *(data.get("functions") or {}).values()]
        nodes = [node for graph in graphs for node in (graph.get("anchors") or {}).values()
                 if str(node.get("k2_node_class", "")).startswith("K2Node_")]
    return dict(provider="blueprintmcp", asset=asset, verified=bool(nodes), nodes=len(nodes), data=data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("provider", choices=("nwiro", "monolith", "blueprintmcp", "pinwright"))
    parser.add_argument("--capability", choices=("blueprint", "animgraph"))
    parser.add_argument("--asset")
    parser.add_argument("--token-file", type=Path)
    args = parser.parse_args()
    operation = (blueprint_bridge(args.url, args.asset) if args.provider == "blueprintmcp"
                 else graph(args.url, args.provider, args.capability, args.asset, args.token_file))
    print(json.dumps(asyncio.run(operation), ensure_ascii=True))
