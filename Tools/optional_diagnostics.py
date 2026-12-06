"""Read-only native window inventory and optional Inspector protocol checks."""
import argparse
import sys
import json
from pathlib import Path
import shutil
import subprocess
from urllib.parse import urlparse
from Tools.environment import editors

def main(action):
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", required=True,type=Path)
    if action == "inspector":
        parser.add_argument("--report",required=True,type=Path)
        parser.add_argument("--role",default="editor")
        parser.add_argument("--snapshot",required=True,type=Path)
        parser.add_argument("--baseline",type=Path)
        parser.add_argument("--read",action="store_true")
    a = parser.parse_args()
    project = a.project.resolve(strict=True)
    mac = sys.platform == "darwin" and action == "inspector"
    if mac:
        sys.path.insert(0, str(Path(__file__).resolve().parent / "provider/scripts"))
        import discover

        matches = [{"pid": row["ProcessId"]} for row in discover.snapshot()["processes"]
                   if discover.process_matches(row, project)]
    else:
        matches = [row for row in editors() if row["project"] and Path(row["project"]).resolve() == project]
    if len(matches) != 1:
        raise ValueError("Expected one live editor for exact project")
    pid = matches[0]["pid"]
    if action == "windows":
        import importlib.util
        if importlib.util.find_spec("pywinauto") is None:
            raise ValueError("Install ueagentdevkit[windows] for window inventory")
        from pywinauto import Desktop
        rows = [{"title":w.window_text(),"class":w.class_name(),"enabled":w.is_enabled(),"handle":w.handle}
                for w in Desktop(backend="win32").windows(process=pid,visible_only=False)]
        print(json.dumps({"pid":pid,"windows":rows},ensure_ascii=True))
        return 0
    role, = [r for r in json.loads(a.report.read_text(encoding="utf-8-sig"))["roles"] if r["role"] == a.role]
    conn = role["connection"]
    uri = urlparse(conn["endpoint"])
    identity = conn["identity"]
    if (uri.scheme != "http" or uri.hostname not in {"127.0.0.1","localhost","::1"}
            or not identity.get("verified") or identity.get("pid") != pid):
        raise ValueError("Unverified endpoint")
    host = "[::1]" if uri.hostname == "::1" else uri.hostname
    if not uri.port or conn["endpoint"] != f"http://{host}:{uri.port}/mcp":
        raise ValueError("Expected a local MCP URL with an explicit port")
    def invoke(args):
        if mac:
            live = discover.snapshot()
            owners = {str(owner) for owner in discover.listener_owners(live["listeners"], uri.port)}
            if [row["ProcessId"] for row in live["processes"] if discover.process_matches(row, project)] != [pid]:
                raise ValueError("Editor identity changed")
        else:
            owner = subprocess.check_output(["powershell","-NoProfile","-Command",
                f"Get-NetTCPConnection -State Listen -LocalPort {int(uri.port)} | Select-Object -ExpandProperty OwningProcess"],text=True)
            owners = set(owner.split())
        if owners != {str(pid)}:
            raise ValueError("Endpoint owner changed")
        cmd=[shutil.which("npx.cmd") or "npx","--yes","@modelcontextprotocol/inspector@2.17.0","--cli",
             conn["endpoint"],"--transport","http",*args]
        output=subprocess.check_output(cmd,timeout=120,text=True,encoding="utf8")
        return json.loads(output)
    listing=invoke(["--method","tools/list"])
    if listing.get("nextCursor") or listing.get("result",{}).get("nextCursor"):
        raise ValueError("Paginated schema requires further discovery")
    tools=listing.get("tools",listing.get("result",{}).get("tools"))
    if not isinstance(tools,list) or not tools:
        raise ValueError("Inspector returned no tools")
    schema={t["name"]: t["inputSchema"] for t in tools}
    if a.read:
        if a.role != "editor" or "list_toolsets" not in schema:
            raise ValueError("Read requires Epic editor role")
        readback=invoke(["--method","tools/call","--tool-name","list_toolsets"])
        if readback.get("isError") or not readback.get("content"):
            raise ValueError("Epic read failed")
    with a.snapshot.open("x",encoding="utf8") as stream:
        json.dump(schema,stream,indent=2,sort_keys=True)
    changed=a.baseline is not None and json.loads(a.baseline.read_text()) != schema
    print(json.dumps({"pid":pid,"tools":len(schema),"changed":changed}))
    return int(changed)
