"""Read two known engine fixtures through the selected provider, using the MCP SDK."""
import argparse
import asyncio
import json
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

SKY = "/Engine/EngineSky/BP_Sky_Sphere"
ANIM = "/Engine/Tutorial/SubEditors/TutorialAssets/Character/TutorialTPP_AnimBlueprint"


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


async def graph(url, provider):
    if provider == "nwiro":
        tool, asset = "read_blueprint", SKY
        args = {"assetPath": asset, "graph":"UserConstructionScript"}
    else:
        tool, asset = "animation_query", ANIM
        args = {"action":"get_nodes", "params":{"asset_path":asset, "graph_name":"AnimGraph","include_anim_graph":True}}
    async with streamablehttp_client(url) as streams, ClientSession(*streams[:2]) as session:
        init = await session.initialize()
        if init.serverInfo.name.lower() != provider:
            raise ValueError("Provider identity changed")
        data = await call(session, tool, args)
    if not isinstance(data, dict):
        raise ValueError("Expected a graph object from the provider")
    nodes = data.get("nodes", [])
    if provider == "nwiro":
        verified = data.get("name") == args["graph"] and any(
            node.get("class") == "K2Node_FunctionEntry" and any(pin.get("connectedTo") for pin in node.get("pins", []))
            for node in nodes)
    else:
        verified = data.get("asset_path") == asset and any(
            node.get("class") == "AnimGraphNode_Root" and any(pin.get("connections", 0) > 0
                for pin in node.get("connected_pins", [])) for node in nodes)
    return dict(provider=provider, asset=asset, tool=tool, verified=verified, data=data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("url")
    parser.add_argument("provider", choices=("nwiro", "monolith"))
    args = parser.parse_args()
    print(json.dumps(asyncio.run(graph(args.url, args.provider)), ensure_ascii=True))
