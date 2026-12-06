"""Use the configured Codex stdio bridge in a separate, non-exclusive client session."""
import argparse
import asyncio
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp_readback import call


async def probe(project, pid, alias, widget=None):
    cli = shutil.which("codex")
    if not cli:
        raise ValueError("Codex CLI unavailable")
    setting = subprocess.run([cli, "mcp", "get", alias, "--json"], capture_output=True, timeout=15)
    if setting.returncode:
        raise ValueError("Configured stdio bridge unavailable: " + alias)
    config = json.loads(setting.stdout)
    tr = config["transport"]
    if not config.get("enabled") or tr["type"] != "stdio":
        raise ValueError("Expected an enabled stdio bridge")
    params = StdioServerParameters(command=tr["command"], args=tr.get("args", []),
                                   cwd=tr.get("cwd"), env=dict(os.environ, **(tr.get("env") or {})))
    async with stdio_client(params) as streams, ClientSession(*streams) as session:
        await session.initialize()
        inventory = await call(session, "list_umg_mcp_servers", {})
        matches = [s for s in inventory["servers"] if Path(s["project_file"]).resolve() == project
                   and s["process_id"] == pid and s["available"] and s["host"] in ("127.0.0.1","::1")]
        if len(matches) != 1:
            raise ValueError("No unique live UMG instance for the target path and PID")
        instance = matches[0]
        if sys.platform == "darwin":
            listeners = subprocess.run(
                ["/usr/sbin/lsof", "-nP", "-a", f"-iTCP:{int(instance['port'])}", "-sTCP:LISTEN", "-Fp"],
                capture_output=True, text=True, timeout=10,
            )
            owners = {line for line in listeners.stdout.splitlines() if line.startswith("p")}
            if listeners.returncode or owners != {f"p{pid}"}:
                raise ValueError("UMG listener ownership changed")
        binding = await call(session, "connect_umg_mcp", dict(host=instance["host"], port=instance["port"], exclusive=False))
        if binding.get("server_instance_id") != instance["server_instance_id"]:
            raise ValueError("UMG instance changed")
        if widget:
            folder, name = widget.rsplit("/", 1)
            assets = await call(session, "list_assets", dict(package_path=folder, class_name="WidgetBlueprint"))
            if not any(row["path"] == widget + "." + name for row in assets["assets"]):
                raise ValueError("Existing widget blueprint not found in the inventory")
            bound = await call(session, "set_target_umg_asset", {"asset_path": widget})
            if bound.get("action") != "loaded" or bound.get("asset_path") != widget:
                raise ValueError("Unexpected widget target")
            tree = await call(session, "get_widget_tree", {})
            if not tree.get("root_widget") or not tree.get("widget_tree"):
                raise ValueError("Widget has no readable root")
            return dict(verified=True, project=str(project), pid=pid, widget=widget,
                        root_widget=tree["root_widget"], tree=tree["widget_tree"])
        assets = await call(session, "list_assets", dict(package_path="/Engine/EngineSky", class_name="Blueprint", max_count=5))
        if not any(asset["path"] == "/Engine/EngineSky/BP_Sky_Sphere.BP_Sky_Sphere" for asset in assets.get("assets", [])):
            raise ValueError("Expected the EngineSky BP_Sky_Sphere blueprint")
    return dict(verified=True, alias=alias, pid=pid, port=instance["port"], project=str(project), assets=assets["assets"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("project", type=Path)
    parser.add_argument("pid", type=int)
    parser.add_argument("alias")
    parser.add_argument("--widget")
    args = parser.parse_args()
    try:
        print(json.dumps(asyncio.run(asyncio.wait_for(probe(args.project.resolve(), args.pid, args.alias, args.widget), 30))))
    except Exception as exc:
        while isinstance(exc, BaseExceptionGroup):
            exc = exc.exceptions[0]
        print(json.dumps({"verified":False, "error":str(exc)[:250]}))
        raise SystemExit(1)
