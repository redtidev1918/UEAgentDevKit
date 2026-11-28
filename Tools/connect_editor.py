"""Use the pinned upstream capability router and register an exact Codex endpoint."""
import argparse
import http.client
import re
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import socket
import time
from urllib.parse import urlsplit

from environment import find_engine, read_json

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = Path(__file__).resolve().parent / "provider/scripts"


def read_playtest_preset(project, engine, pid, discover, launch_editor):
    log = project.parent / "Saved/Logs" / (project.stem + ".log")
    with log.open("rb") as stream:
        stream.seek(max(0, stream.seek(0, 2) - 4_000_000))
        ports = re.findall(rb"LogUAPRuntime: (?:Agent RC HTTP port set to|Assigned RC HTTP port) (\d+)", stream.read())
    if not ports:
        raise ValueError("No UAP RC port in current project log")
    port = int(ports[-1])
    live = discover.snapshot()
    editors = launch_editor.running_editors(project, live)
    if (len(editors) != 1 or editors[0]["pid"] != pid or not editors[0]["exe"]
            or not Path(editors[0]["exe"]).resolve().is_relative_to(engine.resolve())
            or discover.listener_owners(live["listeners"], port) != [pid]):
        raise ValueError("UAP endpoint identity changed")
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=4)
    try:
        connection.request("GET", "/remote/presets")
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError(f"UAP preset lookup returned {response.status}")
        presets = json.loads(response.read(512_000)).get("Presets", [])
        if not any(p.get("Name") == "UAP_Preset" for p in presets):
            raise ValueError("Editor UAP_Preset missing")
    finally:
        connection.close()
    return {"state":"preset-discovered","pid":pid,"port":port,"readback":"UAP_Preset"}


def register_codex(report):
    endpoint = report["endpoint"]
    url = urlsplit(endpoint)
    service = next(s for s in report["stages"] if s["stage"] == "service")
    if not report["identity"]["verified"] or url.hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("Expected a verified local editor endpoint")
    token_env = None
    if service["auth_scheme"] == "bearer" and report["provider"] == "pinwright":
        token_env = os.environ.get("UEAGENT_PINWRIGHT_TOKEN_ENV", "PINWRIGHT_TOKEN")
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", token_env):
            raise ValueError("Expected an environment variable name for PinWright")
        token_file = Path(report["project"]).parent / "Saved/PinWright/gateway-token"
        if not os.environ.get(token_env) or os.environ[token_env] != token_file.read_text(encoding="utf-8-sig").strip():
            raise ValueError(f"Load this project's Saved/PinWright/gateway-token into {token_env} and start the client in that environment")
    elif service["auth_scheme"] not in (None, "", "none"):
        raise ValueError("This endpoint requires authentication. Use the upstream provider-specific registration flow.")
    digest = sha256((os.path.normcase(report["project"]) + "|" + report["provider"]).encode()).hexdigest()[:12]
    name = "ue-devkit-" + digest
    cli = shutil.which("codex")
    if not cli:
        raise ValueError("Codex CLI missing from PATH; use -NoRegister for SDK verification")
    def get():
        p = subprocess.run([cli, "mcp", "get", name, "--json"], capture_output=True, text=True, timeout=30)
        if not p.returncode:
            return json.loads(p.stdout)
        if "No MCP server" in p.stderr and name in p.stderr:
            return None
        raise ValueError(f"Cannot inspect Codex entry {name}; run codex mcp get {name}")
    existing = get()
    action = "reused"
    config = os.path.normcase(str(Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")).resolve()))
    receipts = Path(os.environ["LOCALAPPDATA"]) / "UEAgentDevKit/registrations" / sha256(config.encode()).hexdigest()[:16]
    receipt = receipts / (name + ".json")
    def fingerprint(entry):
        return sha256(json.dumps(entry, sort_keys=True).encode()).hexdigest()
    def matches(entry):
        transport = entry.get("transport", {})
        return transport.get("url") == endpoint and transport.get("bearer_token_env_var") == token_env
    if existing and not matches(existing):
        if not receipt.is_file() or read_json(receipt).get("fingerprint") != fingerprint(existing):
            raise ValueError(f"Existing {name} differs from the managed configuration; preserved for inspection")
        action = "updated"
    if existing is None or action == "updated":
        if existing is None:
            action = "added"
        auth_args = ["--bearer-token-env-var", token_env] if token_env else []
        subprocess.run([cli, "mcp", "add", name, "--url", endpoint, *auth_args], check=True, capture_output=True, timeout=30)
        existing = get()
    if not existing or not existing.get("enabled") or not matches(existing):
        raise ValueError(f"Existing entry {name} differs or is disabled. Inspect it before changing it.")
    if action in ("added", "updated"):
        receipts.mkdir(parents=True, exist_ok=True)
        receipt.write_text(json.dumps({"fingerprint":fingerprint(existing)}), encoding="utf-8")
    return dict(name=name, action=action, endpoint=endpoint, client="codex", verified="CLI configuration readback")


def connect_one(args, expected=None):
    project = args.project.resolve()
    if args.capability == "umg":
        sys.path.insert(0, str(SCRIPTS))
        import launch_editor
        import routing
        engine = find_engine(read_json(project)["EngineAssociation"], args.engine)
        v = launch_editor.engine_version(engine)
        version = ".".join(str(v[key]) for key in ("MajorVersion", "MinorVersion", "PatchVersion"))
        if routing.route(routing.load(), version, "umg")["selected"] == "umgmcp":
            return connect_umg(args, project, engine)
    cmd = [sys.executable, "-X", "utf8", str(SCRIPTS / "connect.py"), "--json", "--project", str(project),
           "--client", args.client, "--capability", args.capability, "--engine",
           str(find_engine(read_json(project)["EngineAssociation"], args.engine))]
    if args.dry_run:
        cmd.append("--dry-run")
    if args.provider != "auto":
        cmd.extend(["--provider", args.provider])
    if args.auto_enable or args.dry_run:
        cmd.append("--auto-enable")
    if args.no_register or args.client == "codex":
        cmd.append("--no-register")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    run = subprocess.run(cmd, capture_output=True, encoding="utf-8", env=env, timeout=750)
    if not run.stdout.strip():
        raise ValueError("Upstream connection returned no report: " + run.stderr[-400:])
    report = json.loads(run.stdout)
    if expected and report.get("ok") and (report["endpoint"], report["identity"]["pid"]) != expected:
        raise ValueError("Provider endpoint or editor PID changed during discovery; retry AUTO")
    return verify_and_register(args, report, env)


def connect_umg(args, project, engine):
    import connect
    import launch_editor
    import routing
    if args.provider not in ("auto", "umgmcp") or args.client != "codex":
        raise ValueError("This UMG stdio adapter uses the configured Codex bridge")
    plugins = connect.plugin_state(project, engine, "umgmcp", routing.load())
    if not plugins:
        raise ValueError("Install the licensed UmgMcp plugin for this engine, then run setup --umg-plugin")
    if (not any(p["enabled"] for p in plugins) and not (args.auto_enable or args.dry_run)
            and not launch_editor.running_editors(project)):
        raise ValueError("Enable the installed UMG plugin with --auto-enable")
    if not any(p["enabled"] for p in plugins) and (args.auto_enable or args.dry_run):
        command = [sys.executable, str(SCRIPTS / "enable_plugins.py"), "--project", str(project),
                   "--engine", str(engine), "--plugin", plugins[0]["plugin"]]
        plan = json.loads(subprocess.check_output(command, timeout=90))
        if not args.dry_run:
            subprocess.check_output([*command, "--apply", "--expect-sha", plan["before_sha256"]], timeout=180)
    if args.dry_run:
        return dict(ok=True, project=str(project), provider="umgmcp", plugins=plugins, dry_run=True)
    report = launch_editor.prepare(project, engine, require_http=False)
    deadline = time.monotonic() + (90 if report["action"] == "launched" else 0)
    while True:
        detail = read_umg(project, report["pid"], args)
        if detail.get("verified") or time.monotonic() >= deadline:
            return dict(ok=detail.get("verified", False), launch=report["action"], project=str(project),
                        identity=dict(verified=detail.get("verified", False), pid=report["pid"]),
                        readback=detail, provider="umgmcp")
        time.sleep(1)


def read_umg(project, pid, args):
    probe = subprocess.run([sys.executable, str(ROOT / "Tools/umg_readback.py"), str(project),
                            str(pid), args.umg_alias, *(["--widget", args.widget] if args.widget else [])],
                           capture_output=True, encoding="utf-8", timeout=60)
    return json.loads(probe.stdout) if probe.stdout.strip() else {"verified": False, "error": "UMG probe failed to start"}


def verify_and_register(args, report, env, check_identity=None):
    if report.get("ok") and not args.dry_run and report["provider"] == "epic-mcp":
        sys.path.insert(0, str(SCRIPTS))
        from connect import probe_command
        camera = subprocess.run([*probe_command(), str(SCRIPTS / "probe.py"), "--epic-camera",
                                 "http", report["endpoint"]], capture_output=True,
                                encoding="utf-8", timeout=60, env=env)
        if camera.returncode:
            report["viewport"] = {"verified": False, "next": "Check EditorToolset and the active viewport"}
        else:
            transform = json.loads(camera.stdout.strip().splitlines()[-1])["GetCameraTransform"]
            report["viewport"] = {"verified": True, "transform": transform}
    if report.get("ok") and not args.dry_run and report["provider"] in ("nwiro", "monolith"):
        sys.path.insert(0, str(SCRIPTS))
        from connect import probe_command
        probe = subprocess.run([*probe_command(), str(ROOT / "Tools/mcp_readback.py"), report["endpoint"],
                                report["provider"]], capture_output=True, encoding="utf-8", timeout=50, env=env)
        evidence = json.loads(probe.stdout) if probe.returncode == 0 else {}
        data = evidence.get("data", {})
        nodes = data.get("nodes", []) if isinstance(data, dict) else []
        report["graph"] = dict(verified=evidence.get("verified", False), asset=evidence.get("asset"), nodes=len(nodes),
                               classes=[n.get("class") for n in nodes[:8]])
    if check_identity:
        check_identity()
    if report.get("ok") and args.client == "codex" and not (args.dry_run or args.no_register):
        try:
            report["registration"] = register_codex(report)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            report.update(ok=False, stage="register", error=str(exc))
    return report


def auto(args):
    """Plan once from descriptors, then attach only to attributed listeners."""
    from copy import copy
    sys.path.insert(0, str(SCRIPTS))
    import connect
    import discover
    import launch_editor
    import routing

    project = args.project.resolve(strict=True)
    engine = find_engine(read_json(project)["EngineAssociation"], args.engine)
    snapshot = discover.discover(project, engine)
    errors = [msg for msg in snapshot["errors"] if snapshot["editor_pids"] or
              msg != "Require one editor with full target .uproject path"]
    if errors or len(snapshot["editor_pids"]) > 1:
        raise ValueError("Ambiguous editor identity or failed discovery: " + str(snapshot["errors"]))
    v = snapshot["build_version"]
    version = ".".join(str(v[k]) for k in ("MajorVersion", "MinorVersion", "PatchVersion"))
    model = routing.load()
    installed = snapshot["plugins_not_load_verified"]
    if args.auto_enable:
        names = set()
        for role in ("editor", "blueprint", "animgraph", "umg"):
            name = routing.route(model, version, role)["selected"]
            if name:
                names.update(p["plugin"] for p in connect.plugin_state(project, engine, name, model)
                             if not p["enabled"])
        if names:
            command = [sys.executable, str(SCRIPTS / "enable_plugins.py"), "--project", str(project),
                       "--engine", str(engine)]
            for name in sorted(names):
                command.extend(["--plugin", name])
            plan = json.loads(subprocess.check_output(command, timeout=90))
            if args.dry_run:
                return dict(ok=True, project=str(project), dry_run=True, activation=plan)
            subprocess.run([*command, "--apply", "--expect-sha", plan["before_sha256"]], check=True,
                           stdout=subprocess.PIPE, timeout=180)
            installed = discover.discover(project, engine)["plugins_not_load_verified"]
    rows = []
    providers = {}
    for role in ("editor", "blueprint", "animgraph", "umg"):
        name = routing.route(model, version, role)["selected"]
        row = dict(role=role, provider=name, state="unavailable")
        rows.append(row)
        if not name:
            continue
        if name == "umgmcp":
            row.update(state="external-stdio", detail="Use umg58.list_umg_mcp_servers and match the target PID")
            continue
        names = {s.lower() for s in routing.providers(model)[name]["pluginNames"]}
        descriptors = [p for p in installed if Path(p["descriptor"]).stem.lower() in names]
        def enabled(p):
            flag = p["project_explicit_enabled"]
            return flag if flag is not None else discover.read_json(Path(p["descriptor"])).get("EnabledByDefault", False)
        if descriptors and all(enabled(p) for p in descriptors):
            row["state"] = "eligible"
        elif descriptors:
            row["state"] = "disabled"
        providers.setdefault(name, []).append(row)
    def endpoints(inv, name):
        return [c for c in inv["http_candidates"] if c.get("listener_pids") == inv["editor_pids"]
                and len(inv["editor_pids"]) == 1 and connect.HINT_PREFIX[name] in
                str(c.get("provider_hint","")).lower()]
    ready = []
    for name, group in providers.items():
        live = endpoints(snapshot, name)
        if len(live) > 1:
            for row in group:
                row["state"] = "ambiguous-endpoint"
        elif live or (not snapshot["editor_pids"] and group[0]["state"] == "eligible"):
            ready.append(name)
        elif group[0]["state"] == "eligible":
            for row in group:
                row["state"] = "no-live-endpoint"
    result = dict(project=str(project), engine_version=version, mode="auto", roles=rows,
                  editor_pids=snapshot["editor_pids"], dry_run=args.dry_run)
    result["playtest"] = {
        "fixture_command": "python ueagent.py uap-lab",
        "target_plugin_declared": any(p.get("Name") == "UnrealAgentPlayer" and p.get("Enabled")
                                      for p in discover.read_json(project).get("Plugins", [])),
        "started": False,
    }
    if args.dry_run:
        result["ok"] = True
        return result
    if ready and not snapshot["editor_pids"]:
        flags = []
        if "epic-mcp" in ready:
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                flags = [*connect.LAUNCH_ARGS["epic-mcp"], f"-ModelContextProtocolPort={sock.getsockname()[1]}"]
        try:
            launched = launch_editor.prepare(project, engine, flags, timeout=90)
        except launch_editor.LaunchError as exc:
            startup = {key: exc.details[key] for key in (
                "pid", "launch_log", "editor_log", "turnkey_sdk_exit_code", "hint", "cache_hint"
            ) if key in exc.details}
            result.update(ok=False, stage=exc.stage, error=str(exc), startup=startup)
            return result
        snapshot = launched["discover"]
        result["editor_pids"] = snapshot["editor_pids"]
        deadline = time.monotonic() + 15
        while any(not endpoints(snapshot, name) for name in ready) and time.monotonic() < deadline:
            time.sleep(.5)
            snapshot = discover.discover(project, engine)
    if not ready and not snapshot["editor_pids"] and any(r["state"] == "external-stdio" for r in rows):
        plugins = connect.plugin_state(project, engine, "umgmcp", model)
        if any(p["enabled"] for p in plugins):
            umg = connect_umg(args, project, engine)
            result["editor_pids"] = [umg["identity"]["pid"]]
    used = set()
    connected = 0
    for name in ready:
        matches = endpoints(snapshot, name)
        group = providers[name]
        if len(matches) != 1 or matches[0]["url"] in used:
            for row in group:
                row["state"] = "endpoint-missing-or-conflicting"
            continue
        used.add(matches[0]["url"])
        child = copy(args)
        child.capability = group[0]["role"]
        child.auto_enable = False
        try:
            candidate = matches[0]
            url = urlsplit(candidate["url"])
            if url.hostname not in {"127.0.0.1","localhost","::1"}:
                raise ValueError("Provider did not advertise a loopback URL")
            pid = result["editor_pids"][0]
            def identity():
                live = discover.snapshot()
                editors = launch_editor.running_editors(project, live)
                if ([p["pid"] for p in editors] != [pid] or not editors[0]["exe"]
                        or not Path(editors[0]["exe"]).resolve().is_relative_to(engine.resolve())
                        or discover.listener_owners(live["listeners"], url.port) != [pid]):
                    raise ValueError("Live project path, executable or port owner changed")
            identity()
            if args.client == "codex":
                handshake = connect.handshake(candidate, SCRIPTS, timeout=45)
                if not handshake["tool_count"]:
                    raise ValueError("Empty provider tool list")
                details = dict(ok=True, project=str(project), provider=name, endpoint=candidate["url"],
                               identity=dict(verified=True, pid=pid), tools=handshake["tool_count"],
                               stages=[dict(stage="service",auth_scheme=(candidate.get("auth") or {}).get("scheme"))])
                verify_and_register(child, details, dict(os.environ, PYTHONIOENCODING="utf-8"), identity)
            else:
                details = connect_one(child, (candidate["url"], pid))
            valid = (details.get("ok") and details.get("endpoint") == matches[0]["url"]
                     and [details["identity"]["pid"]] == result["editor_pids"])
            for row in group:
                proof = details.get("viewport", details.get("graph", {})).get("verified")
                proved_role = {"epic-mcp":"editor", "nwiro":"blueprint", "monolith":"animgraph"}.get(name)
                row.update(state=("verified" if proof and row["role"] == proved_role else "transport-only") if valid else "failed", connection=details)
            connected += bool(valid)
        except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
            for row in group:
                row.update(state="failed", error=str(exc))
    for row in rows:
        if row["state"] != "external-stdio" or args.client != "codex" or len(result["editor_pids"]) != 1:
            continue
        try:
            detail = read_umg(project, result["editor_pids"][0], args)
        except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
            detail = {"verified":False, "error":str(exc)}
        row.update(state=("verified" if detail.get("root_widget") else "transport-only")
                   if detail["verified"] else "external-stdio", readback=detail)
        connected += bool(detail["verified"])
    if result["playtest"]["target_plugin_declared"] and len(result["editor_pids"]) == 1:
        try:
            result["playtest"].update(read_playtest_preset(project, engine, result["editor_pids"][0], discover, launch_editor))
        except (OSError, ValueError, http.client.HTTPException, RuntimeError) as exc:
            result["playtest"].update(state="unverified", error=str(exc))
    playable = result["playtest"].get("state") == "preset-discovered"
    result.update(ok=connected > 0 or playable, connected=connected)
    by_provider = {row["provider"]:row for row in rows if row["provider"]}
    result["task_routes"] = {}
    for capability in model["capabilities"]:
        provider = routing.route(model, version, capability)["selected"]
        row = by_provider.get(provider, {})
        result["task_routes"][capability] = dict(provider=provider, provider_state=row.get("state"),
            readback_verified=(row.get("state") == "verified" and row.get("role") == capability))
    if result["playtest"]["target_plugin_declared"]:
        result["task_routes"]["playtest"] = dict(provider="unreal-agent-player",
            provider_state=result["playtest"].get("state","unverified"), preset_verified=playable)
    result["readiness"] = ("unavailable" if not result["ok"] else
                           "partial" if any(r["state"] != "verified" for r in rows) else "ready")
    return result


def main():
    os.environ["PYTHONIOENCODING"] = "utf-8"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, nargs="?", help="Unreal project descriptor")
    parser.add_argument("--project", type=Path)
    parser.add_argument("--provider", default="auto")
    parser.add_argument("--widget", help="Read a known /Game widget tree from the matched UMG instance")
    parser.add_argument("--client", default="codex")
    parser.add_argument("--capability", default="auto")
    parser.add_argument("--engine")
    parser.add_argument("--umg-alias", default="umg58", help="Existing Codex stdio registration for UMG")
    for flag in ("dry-run", "no-register", "auto-enable"):
        parser.add_argument("--" + flag, action="store_true")
    args = parser.parse_args()
    if args.target and args.project:
        parser.error("Supply one .uproject path")
    args.project = args.project or args.target
    if args.project is None:
        picker = ("[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);"
                  "Add-Type -AssemblyName System.Windows.Forms;"
                  "$d=New-Object Windows.Forms.OpenFileDialog;"
                  "$d.Filter='Unreal project (*.uproject)|*.uproject';"
                  "try { if($d.ShowDialog() -eq 'OK'){$d.FileName} } finally {$d.Dispose()}")
        selected = subprocess.check_output(["powershell.exe", "-NoProfile", "-STA", "-Command", picker],
                                           encoding="utf8").strip()
        if not selected:
            return 2
        args.project = Path(selected)
    if args.capability == "auto" and args.provider != "auto":
        parser.error("Select --capability with an explicit provider")
    report = auto(args) if args.capability == "auto" else connect_one(args)
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return int(not report.get("ok"))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        sys.exit(1)
