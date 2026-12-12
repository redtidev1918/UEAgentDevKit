"""Discover MCP tools and optionally read from a verified Epic toolset."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client


def bearer_token(args):
    """Read a Bearer token from a file or environment variable; never print it."""
    if args.bearer_token_file:
        token = Path(args.bearer_token_file).read_text(encoding="utf-8-sig").strip()
    elif args.bearer_token_env:
        token = os.environ.get(args.bearer_token_env, "").strip()
    else:
        return None
    if not token:
        raise SystemExit("Bearer token source is empty; refusing to send an unauthenticated probe")
    return token


def http_headers(args):
    token = bearer_token(args)
    if not token:
        return None
    # Some gateways require an exact "Bearer <token>" prefix; others reject it.
    prefix = "" if args.bearer_raw else "Bearer "
    return {"Authorization": f"{prefix}{token}"}



async def read_epic_camera(session, ue59=False):
    group = "EditorToolset.EditorAppToolset"
    camera = "GetCameraTransform"

    async def query(name, arguments):
        result = await session.call_tool(name, arguments)
        if result.isError:
            raise RuntimeError(f"{name}: {result.content}")
        return "\n".join(item.text for item in result.content if item.type == "text")

    groups = await query("list_toolsets", {})
    if group not in groups:
        raise RuntimeError(f"Editor did not advertise {group}")
    if ue59:
        schema = json.loads(await query("describe_toolsets", {"toolset_names": [group]}))
        description = schema["toolsets"][group]
    else:
        description = json.loads(await query("describe_toolset", {"toolset_name": group}))
    if not any(tool["name"].split(".")[-1] == camera for tool in description["tools"]):
        raise RuntimeError(f"{group} did not advertise {camera}")
    response = await query("call_tool", {"toolset_name": group, "tool_name": camera, "arguments": {}})
    transform = json.loads(response).get("returnValue")
    if ue59 and isinstance(transform, dict):
        fields = {"translation": ("x", "y", "z"), "rotation": ("pitch", "yaw", "roll"),
                  "scale3D": ("x", "y", "z")}
        if not all(isinstance(transform.get(key), dict) and
                   all(type(transform[key].get(axis)) in (int, float) for axis in axes)
                   for key, axes in fields.items()):
            raise RuntimeError("Invalid UE 5.9 camera transform")
        transform = {"location": transform["translation"], "rotation": transform["rotation"],
                     "scale": transform["scale3D"]}
    if not isinstance(transform, dict) or not {"location", "rotation", "scale"} <= transform.keys():
        raise RuntimeError(f"Unexpected camera result: {response}")
    print(json.dumps({camera: transform}))


NIAGARA_TOOLS = "NiagaraToolsets.NiagaraToolset_System"
NIAGARA_TEMPLATE = "/Niagara/DefaultAssets/Templates/Systems/DirectionalBurst.DirectionalBurst"


async def read_epic_niagara(session, asset=None):
    """Check the actual registered Niagara toolset with a read-only system probe."""
    path = asset or NIAGARA_TEMPLATE
    leaf = path.rsplit("/", 1)[-1]

    def failure(stage, error):
        return {"verified": False, "stage": stage, "asset": path, "error": error}

    async def text_query(name, arguments, stage):
        result = await session.call_tool(name, arguments)
        content = "\n".join(item.text for item in result.content if item.type == "text")
        return (None, failure(stage, content or f"{name} returned an MCP error")) if result.isError else (content, None)

    if not path.startswith("/") or not leaf:
        return failure("asset-path", "Use an Unreal package or object path")
    if "." not in leaf:
        path += "." + leaf
    groups, error = await text_query("list_toolsets", {}, "toolset-discovery")
    if error:
        return error
    if not re.search(r"(?m)^- " + re.escape(NIAGARA_TOOLS) + r":", groups):
        return failure("toolset-discovery", "The matched editor did not register NiagaraToolsets")
    description, error = await text_query("describe_toolset", {"toolset_name": NIAGARA_TOOLS}, "tool-schema")
    if error:
        return error
    try:
        tool = next(item for item in json.loads(description)["tools"]
                    if item["name"].rsplit(".", 1)[-1] == "GetSystemSummary")
        reference = tool["inputSchema"]["properties"]["system"]["properties"]["refPath"]
        if reference["type"] != "string":
            raise ValueError("system.refPath is not a string")
    except (KeyError, StopIteration, TypeError, ValueError):
        return failure("tool-schema", "Expected GetSystemSummary with a system.refPath string")
    response, error = await text_query("call_tool", {"toolset_name": NIAGARA_TOOLS,
        "tool_name": "GetSystemSummary", "arguments": {"system": {"refPath": path}}}, "asset-read")
    if error:
        return error
    try:
        result = json.loads(response)["returnValue"]
        if result is None or isinstance(result, dict) and result.get("systemName") in ("", "None"):
            return failure("asset-read", f"Niagara provider could not read {path}")
        if not isinstance(result["systemName"], str) or not isinstance(result["emitters"], list):
            raise TypeError("Unexpected system summary")
    except (KeyError, TypeError, ValueError):
        return failure("response", "Unexpected GetSystemSummary result")
    return {"verified": True, "asset": path, "system_name": result["systemName"],
            "emitters": result["emitters"], "toolset": NIAGARA_TOOLS}


async def read_epic_blueprint(session, asset, preview_59=False):
    group = "editor_toolset.toolsets.blueprint.BlueprintTools"
    folder, _, leaf = (asset or "").rpartition("/")
    if (folder != "/Game" and not folder.startswith("/Game/")) or not leaf:
        return {"verified": False, "error": "Supply a known /Game Blueprint path"}
    path = asset if "." in leaf else f"{asset}.{leaf}"
    try:
        tool = "list_graphs"
        if preview_59:
            listed = await session.call_tool("list_toolsets", {})
            groups = "\n".join(item.text for item in listed.content if item.type == "text")
            matches = [
                name for name in re.findall(r"(?m)^- ([\w.]+):", groups)
                if name.rsplit(".", 1)[-1].replace("_", "").casefold() == "blueprinttoolset"
            ]
            if listed.isError or len(matches) != 1:
                raise ValueError("The matched editor did not advertise one UE 5.9 BlueprintToolset")
            group = matches[0]
            described = await session.call_tool("describe_toolsets", {"toolset_names": [group]})
            if described.isError:
                raise ValueError("Could not read the UE 5.9 BlueprintToolset schema")
            schema = json.loads("\n".join(item.text for item in described.content if item.type == "text"))
            names = [item["name"].rsplit(".", 1)[-1] for item in schema["toolsets"][group]["tools"]]
            tool = next((name for name in names if name.replace("_", "").casefold() == "listgraphs"), None)
            if tool is None:
                raise ValueError("The BlueprintToolset did not advertise ListGraphs")
        result = await session.call_tool("call_tool", {
            "toolset_name": group, "tool_name": tool,
            "arguments": {"blueprint": {"refPath": path}},
        })
        raw = "\n".join(part.text for part in result.content if part.type == "text")
        graphs = json.loads(raw)["returnValue"] if not result.isError else None
        if (not isinstance(graphs, list) or not graphs
                or not all(isinstance(graph, dict) and isinstance(graph.get("refPath"), str)
                           and graph["refPath"].startswith(path + ":") for graph in graphs)):
            raise ValueError("No readable Blueprint graphs")
    except (KeyError, ValueError, TypeError) as error:
        return {"verified": False, "asset": path, "error": str(error)}
    return {"verified": True, "role": "blueprint", "asset": path, "graphs": graphs}


async def probe(args):
    if args.transport == "http":
        options = {}
        if sys.platform == "darwin" and urlsplit(args.endpoint).hostname in {"127.0.0.1", "localhost", "::1"}:
            import httpx

            options["httpx_client_factory"] = lambda **kwargs: httpx.AsyncClient(trust_env=False, **kwargs)
        transport = streamablehttp_client(args.endpoint, headers=http_headers(args), **options)
    else:
        transport = stdio_client(StdioServerParameters(command=args.endpoint, args=args.arguments))
    async with transport as streams:
        async with ClientSession(*streams[:2]) as session:
            info = await session.initialize()
            records = [{"serverInfo": info.serverInfo.model_dump()}]
            print(json.dumps(info.serverInfo.model_dump(), ensure_ascii=False))
            cursor = None
            while True:
                page = await session.list_tools(cursor=cursor)
                for tool in page.tools:
                    record = {"name": tool.name, "inputSchema": tool.inputSchema}
                    records.append(record)
                    print(json.dumps(record, ensure_ascii=False))
                cursor = page.nextCursor
                if not cursor:
                    break
            if args.out:
                # Evidence capture: one JSON object per line, no credentials.
                with open(args.out, "w", encoding="utf-8") as stream:
                    for record in records:
                        stream.write(json.dumps(record, ensure_ascii=False) + "\n")
            if args.epic_camera:
                await read_epic_camera(session, args.epic_camera_59)
            if args.epic_blueprint:
                print(json.dumps(await read_epic_blueprint(session, args.asset, args.epic_blueprint_59)))
            if args.epic_niagara:
                print(json.dumps(await read_epic_niagara(session, args.asset)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--epic-camera-59", action="store_true", help="use the UE 5.9 camera schema")
    parser.add_argument("--epic-camera", action="store_true", help="read the Epic HTTP editor viewport after discovery")
    parser.add_argument("--epic-niagara", action="store_true", help="read a system through the registered Niagara Toolset")
    parser.add_argument("--epic-blueprint", action="store_true", help="read graph references from a known Blueprint")
    parser.add_argument("--epic-blueprint-59", action="store_true", help="discover the UE 5.9 Blueprint readback operation")
    parser.add_argument("--asset", help="Known Niagara or Blueprint asset for the selected probe")
    parser.add_argument("--bearer-token-file", help="file holding a Bearer token for an authenticated HTTP endpoint")
    parser.add_argument("--bearer-token-env", help="environment variable holding a Bearer token")
    parser.add_argument("--bearer-raw", action="store_true",
                        help="send the token without the 'Bearer ' prefix (provider-specific)")
    parser.add_argument("--out", help="also write the serverInfo and tool list as JSONL here")
    parser.add_argument("transport", choices=["http", "stdio"])
    parser.add_argument("endpoint", help="URL or stdio executable")
    parser.add_argument("arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if (args.epic_camera or args.epic_niagara or args.epic_blueprint) and args.transport != "http":
        parser.error("Epic toolset verification requires the http transport")
    if args.transport == "http" and args.arguments:
        parser.error("HTTP mode takes a single URL")
    if args.transport != "http" and (args.bearer_token_file or args.bearer_token_env):
        parser.error("Bearer options apply to the http transport only")
    if args.bearer_token_file and args.bearer_token_env:
        parser.error("Pass either --bearer-token-file or --bearer-token-env, not both")
    asyncio.run(asyncio.wait_for(probe(args), timeout=30))
