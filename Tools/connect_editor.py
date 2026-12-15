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

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from environment import find_engine, read_json
from provider_install import install, package_for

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
    app_data = (Path.home() / "Library/Application Support" if sys.platform == "darwin"
                else Path(os.environ["LOCALAPPDATA"]))
    receipts = app_data / "UEAgentDevKit/registrations" / sha256(config.encode()).hexdigest()[:16]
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


def read_umg(project, pid, args):
    probe = subprocess.run([sys.executable, str(ROOT / "Tools/umg_readback.py"), str(project),
                            str(pid), args.umg_alias, *(["--widget", args.widget] if args.widget else [])],
                           capture_output=True, encoding="utf-8", timeout=60)
    return json.loads(probe.stdout) if probe.stdout.strip() else {"verified": False, "error": "UMG probe failed to start"}


def verify_and_register(args, report, env, check_identity=None):
    if report.get("ok") and not args.dry_run and report["provider"] == "epic-mcp":
        sys.path.insert(0, str(SCRIPTS))
        from connect import probe_command
        epic59 = getattr(args, "epic59", False) or getattr(args, "epic_preview", False)
        timeout = getattr(args, "readback_timeout", 60)
        if args.capability == "blueprint" and (sys.platform == "darwin" or epic59):
            command = [*probe_command(), str(SCRIPTS / "probe.py"), "--epic-blueprint",
                       "--asset", args.asset, "http", report["endpoint"]]
            if epic59:
                command.insert(-2, "--epic-blueprint-59")
            probe = subprocess.run(command, capture_output=True, encoding="utf-8", timeout=timeout, env=env)
            report["graph"] = (json.loads(probe.stdout.strip().splitlines()[-1]) if not probe.returncode
                               else {"verified": False, "error": "Epic Blueprint graph probe did not complete"})
        elif args.capability == "niagara":
            command = [*probe_command(), str(SCRIPTS / "probe.py"), "--epic-niagara"]
            if asset := getattr(args, "asset", None):
                command.extend(["--asset", asset])
            probe = subprocess.run([*command, "http", report["endpoint"]], capture_output=True,
                                   encoding="utf-8", timeout=60, env=env)
            if probe.returncode:
                report["niagara"] = {"verified": False, "stage": "transport",
                                     "error": probe.stderr.strip() or "Niagara readback did not complete"}
            else:
                try:
                    result = json.loads(probe.stdout.strip().splitlines()[-1])
                    if not isinstance(result, dict) or not isinstance(result.get("verified"), bool):
                        raise ValueError("Missing verification status")
                    report["niagara"] = result
                except (IndexError, ValueError):
                    report["niagara"] = {"verified": False, "stage": "response",
                                         "error": "Could not decode the Niagara probe report"}
        else:
            camera = subprocess.run([*probe_command(), str(SCRIPTS / "probe.py"), "--epic-camera",
                                     *(["--epic-camera-59"] if epic59 else []),
                                     "http", report["endpoint"]], capture_output=True,
                                     encoding="utf-8", timeout=timeout, env=env)
            if camera.returncode:
                report["viewport"] = {"verified": False, "next": "Check EditorToolset and the active viewport"}
            else:
                transform = json.loads(camera.stdout.strip().splitlines()[-1])["GetCameraTransform"]
                report["viewport"] = {"verified": True, "transform": transform}
    proof_role = "blueprint" if args.capability == "editor" else args.capability
    if (report.get("ok") and not args.dry_run and
            (report["provider"], proof_role) in {
                ("nwiro", "blueprint"), ("monolith", "animgraph"), ("monolith", "blueprint"),
                ("pinwright", "blueprint"), ("pinwright", "animgraph")}):
        sys.path.insert(0, str(SCRIPTS))
        from connect import probe_command
        command = [*probe_command(), str(ROOT / "Tools/mcp_readback.py"), report["endpoint"],
                   report["provider"], "--capability", proof_role]
        if asset := getattr(args, "asset", None):
            command.extend(["--asset", asset])
        if report["provider"] == "pinwright":
            command.extend(["--token-file", str(Path(report["project"]).parent / "Saved/PinWright/gateway-token")])
        probe = subprocess.run(command, capture_output=True, encoding="utf-8", timeout=50, env=env)
        evidence = json.loads(probe.stdout) if probe.returncode == 0 else {}
        data = evidence.get("data", {})
        nodes = data.get("nodes", []) if isinstance(data, dict) else []
        report["graph"] = dict(verified=evidence.get("verified", False), asset=evidence.get("asset"), nodes=len(nodes),
                               role=args.capability, classes=[n.get("class", n.get("nodeType")) for n in nodes[:8]])
    if check_identity:
        check_identity()
    if (report.get("ok") and args.client == "codex" and not (args.dry_run or args.no_register)
            and capability_verified(args.capability, report)):
        try:
            report["registration"] = register_codex(report)
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            report.update(ok=False, stage="register", error=str(exc))
    return report


def capability_verified(role, details):
    if role == "editor" and details.get("viewport", {}).get("verified"):
        return True
    if role == "umg":
        return bool(details.get("readback", {}).get("root_widget"))
    if role == "niagara":
        return bool(details.get("niagara", {}).get("verified"))
    graph = details.get("graph") or {}
    return graph.get("role") == role and bool(graph.get("verified"))


def register_blueprint_bridge(project, executable, client):
    if client != "codex" or not (cli := shutil.which("codex")):
        raise ValueError("BlueprintMCP stdio registration requires Codex CLI or --no-register")
    name = "ue-blueprint-" + sha256(os.path.normcase(str(project)).encode()).hexdigest()[:12]

    def inspect():
        result = subprocess.run([cli, "mcp", "get", name, "--json"], capture_output=True,
                                encoding="utf-8", timeout=30)
        if not result.returncode:
            return json.loads(result.stdout)
        if "No MCP server" in result.stderr and name in result.stderr:
            return None
        raise ValueError(f"Cannot inspect Codex entry {name}")

    config = inspect()
    if config is None:
        subprocess.run([cli, "mcp", "add", name, "--", str(executable)], check=True,
                       capture_output=True, timeout=30)
        config = inspect()
    transport = (config or {}).get("transport", {})
    if (not config or not config.get("enabled") or transport.get("type") != "stdio"
            or Path(transport.get("command", "")) != executable or transport.get("args")):
        raise ValueError(f"Existing Codex entry {name} differs from the verified bridge")
    return {"name": name, "client": client, "verified": "CLI configuration readback"}


def single_project_argument(command, project):
    """Require one positional or -project= argument, including DOS short paths."""
    if not command or command.casefold().count(".uproject") != 1:
        return False
    match = re.search(r'(?:^|\s)(?:-project=)?(?:"([^"]+\.uproject)"|([^\s"=]+\.uproject))(?=$|\s)',
                      command, re.I)
    if not match:
        return False
    path = Path(match[1] or match[2])
    return path.is_absolute() and path.samefile(project)


def auto(args):
    """Plan once from descriptors, then attach only to attributed listeners."""
    from copy import copy
    sys.path.insert(0, str(SCRIPTS))
    import connect
    import discover
    import launch_editor
    import routing

    project = args.project.resolve(strict=True)
    from Tools.Hygiene.lfs import require_assets
    require_assets(project)
    engine = find_engine(read_json(project)["EngineAssociation"], args.engine)
    snapshot = discover.discover(project, engine)
    errors = [msg for msg in snapshot["errors"] if snapshot["editor_pids"] or
              msg != "Require one editor with full target .uproject path"]
    if errors or len(snapshot["editor_pids"]) > 1:
        raise ValueError("Ambiguous editor identity or failed discovery: " + str(snapshot["errors"]))
    v = snapshot["build_version"]
    version = ".".join(str(v[k]) for k in ("MajorVersion", "MinorVersion", "PatchVersion"))
    preview = getattr(args, "epic_preview", False)
    if preview and (sys.platform != "win32" or routing.engine_key(version) != "5.9"):
        raise ValueError("--epic-preview requires Win64 with UE 5.9")

    epic59 = (sys.platform in {"win32", "darwin"} and routing.engine_key(version) == "5.9"
             and getattr(args, "client", "codex") == "codex")

    def endpoints(inv, name):
        return [c for c in inv["http_candidates"] if c.get("listener_pids") == inv["editor_pids"]
                and len(inv["editor_pids"]) == 1 and connect.HINT_PREFIX[name] in
                str(c.get("provider_hint","")).lower()]

    port = getattr(args, "mcp_port", None)
    if port is not None:
        matches = endpoints(snapshot, "epic-mcp")
        if len(matches) != 1 or urlsplit(matches[0]["url"]).port != port:
            raise ValueError(f"--mcp-port {port} does not match a unique Epic MCP endpoint "
                             "owned by the running target editor")
    model = routing.load()
    platform = "Mac" if sys.platform == "darwin" else "Win64"
    module_file = Path("Binaries") / platform / "UnrealEditor.modules"
    engine_modules = engine / "Engine" / module_file
    engine_build = read_json(engine_modules).get("BuildId") if engine_modules.is_file() else None
    def assert_closed():
        if sys.platform == "darwin":
            from enable_plugins import require_closed

            require_closed(project)
        elif launch_editor.running_editors(project):
            raise ValueError("Close the target editor before installing or enabling providers")

    roles = ("editor", "blueprint", "animgraph", "umg") if args.capability == "auto" else (args.capability,)
    choices = {}
    changes = {}
    local_plugins = {}
    attempted_installs = {}
    failed_installs = {}
    rows = []
    for role in roles:
        route = routing.route(model, version, role)
        names = [p["provider"] for p in route["candidates"] if p["in_declared_route"]]
        if not names:
            names = [p["provider"] for p in route["candidates"]]
        # An upstream build can be tried before local compatibility history exists.
        # Its Build ID and the same live readback gate still apply.
        trial_monolith = (routing.engine_key(version) == "5.7" and
                          role in ("blueprint", "animgraph") and args.client == "codex"
                          and package_for("monolith", version) is not None)
        if trial_monolith and "monolith" not in names:
            names.append("monolith")
        epic_blueprint = (sys.platform == "darwin" and role == "blueprint"
                          and getattr(args, "asset", None) and routing.engine_key(version) == "5.8")
        if epic59:
            # UE 5.9 uses separate readback schemas for the viewport and named Blueprints.
            supported = role == "editor" or (role == "blueprint" and getattr(args, "asset", None))
            names = ["epic-mcp"] if supported else []
            if role == "blueprint" and not supported and args.capability == "blueprint":
                raise ValueError("Supply --asset /Game/... for UE 5.9 Blueprint readback")
        elif epic_blueprint:
            names = ["epic-mcp", *[name for name in names if name != "epic-mcp"]]
        if args.provider != "auto":
            if epic59 and args.provider not in names:
                raise ValueError("UE 5.9 requires Epic MCP and either editor or blueprint with --asset")
            if (not epic59 and args.provider not in {p["provider"] for p in route["candidates"]}
                    and not (trial_monolith and args.provider == "monolith")
                    and not (epic_blueprint and args.provider == "epic-mcp")):
                raise ValueError(f"{args.provider} is not verified for {role} on UE {version}")
            names = [args.provider]
        row = dict(role=role, provider=names[0] if names else None, state="unavailable", attempts=[])
        rows.append(row)
        for name in names:
            try:
                if name not in local_plugins:
                    local_plugins[name] = (connect.plugin_state(project, engine, name, model, role)
                                           if role == "niagara" else connect.plugin_state(project, engine, name, model))
                plugins = local_plugins[name]
                required = set(routing.providers(model)[name].get("capabilityPlugins", {}).get(role, []))
                if epic59:
                    toolset = "BlueprintToolsets" if role == "blueprint" else "EditorToolset"
                    root = engine / "Engine/Plugins/Experimental/Toolsets" / toolset
                    if not (root / f"{toolset}.uplugin").is_file():
                        raise ValueError(f"Missing engine {toolset}")
                    if role == "blueprint" and not any(
                            p.get("Name") == toolset and p.get("Enabled")
                            for p in read_json(project).get("Plugins", [])):
                        raise ValueError(f"Enable the engine's {toolset} in the target project first")
                    directories = ["Plugins", *read_json(project).get("AdditionalPluginDirectories", [])]
                    if any(p.stem.casefold() in {"modelcontextprotocol", toolset.casefold()}
                           for folder in directories for p in (project.parent / folder).rglob("*.uplugin")):
                        raise ValueError(f"Use the engine's {toolset} and Unreal MCP on {platform} UE 5.9")
                if required:
                    required.update(routing.providers(model)[name]["pluginNames"])
                    if missing := required - {plugin["plugin"] for plugin in plugins}:
                        row["attempts"].append(dict(provider=name, state="not-installed",
                                                     error="Missing plugins: " + ", ".join(sorted(missing))))
                        continue
                mismatch = None
                for p in plugins:
                    if p["declared_engine"] and routing.engine_key(p["declared_engine"]) != routing.engine_key(version):
                        mismatch = "Installed plugin declares a different UE minor version"
                        break
                    if not engine_build or not p.get("descriptor"):
                        continue
                    modules = Path(p["descriptor"]).parent / module_file
                    if modules.is_file() and read_json(modules).get("BuildId") != engine_build:
                        mismatch = "Installed plugin binaries do not match this engine Build ID"
                        break
                if mismatch:
                    row["attempts"].append(dict(provider=name, state="incompatible",
                                                 error=mismatch))
                    continue
                available = (required <= {p["plugin"] for p in plugins if p["enabled"]}
                             if required else any(p["enabled"] for p in plugins))
                package = package_for(name, version)
                source_build = False
                if package is None and getattr(args, "build_source", False):
                    package = package_for(name, version, source=True)
                    source_build = package is not None
                if (not plugins and package and not getattr(args, "no_install", False)
                        and not any(a["state"] in ("eligible", "planned-install") for a in row["attempts"])
                        and not snapshot["editor_pids"]):
                    if name in failed_installs:
                        raise ValueError(failed_installs[name])
                    if name not in attempted_installs:
                        try:
                            attempted_installs[name] = None if args.dry_run else install(
                                project, engine, package, assert_closed, source=source_build)
                        except (OSError, ValueError) as exc:
                            failed_installs[name] = str(exc)
                            raise
                    if args.dry_run:
                        row["attempts"].append(dict(provider=name, state="planned-install",
                                                    version=package[1], source_build=source_build))
                        continue
                    plugins = connect.plugin_state(project, engine, name, model)
                    local_plugins[name] = plugins
                    available = any(p["enabled"] for p in plugins)
                if plugins and not available and not snapshot["editor_pids"] and (
                        args.auto_enable or name in attempted_installs or (required and args.dry_run)):
                    changes[name] = [p["plugin"] for p in plugins if not p["enabled"]]
                    available = True
                state = "eligible" if available else "disabled" if plugins else "not-installed"
                if name == "umgmcp" and not plugins:
                    state = "external-stdio"
                attempt = dict(provider=name, state=state)
                if not plugins:
                    attempt["source"] = routing.providers(model)[name]["source"]
                row["attempts"].append(attempt)
                if available or (plugins and snapshot["editor_pids"]):
                    choices.setdefault(role, []).append(name)
            except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
                row["attempts"].append(dict(provider=name, state="failed", error=str(exc)))
        if row["attempts"]:
            best = next((a for a in row["attempts"] if a["state"] in ("eligible", "planned-install")),
                        row["attempts"][0])
            row.update(provider=best["provider"], state=best["state"])
            if row["state"] == "not-installed":
                row["state"] = "unavailable"
    def activate(plugins):
        command = [sys.executable, str(SCRIPTS / "enable_plugins.py"), "--project", str(project),
                   "--engine", str(engine)]
        for plugin in sorted(set(plugins)):
            command.extend(["--plugin", plugin])
        plan = json.loads(subprocess.check_output(command, timeout=90))
        if not args.dry_run:
            assert_closed()
            subprocess.run([*command, "--apply", "--expect-sha", plan["before_sha256"]],
                           check=True, stdout=subprocess.PIPE, timeout=180)
        return plan

    if changes:
        try:
            activation = activate(p for items in changes.values() for p in items)
        except (OSError, ValueError, subprocess.SubprocessError):
            activation = {}
            for name, plugins in changes.items():
                try:
                    activation[name] = activate(plugins)
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    for row in rows:
                        options = choices.get(row["role"], [])
                        if name in options:
                            options.remove(name)
                            row["attempts"].append(dict(provider=name, state="activation-failed",
                                                        error=str(exc)))
                            if row["provider"] == name:
                                row.update(provider=options[0] if options else name,
                                           state="eligible" if options else "failed")
    ready = list(dict.fromkeys(name for names in choices.values() for name in names))
    result = dict(project=str(project), engine_version=version, mode="auto", roles=rows,
                  editor_pids=snapshot["editor_pids"], dry_run=args.dry_run,
                  installations=[item for item in attempted_installs.values() if item])
    if preview:
        result["mode"] = "preview"
        result["preview"] = {"platform": "Win64", "operation": "blueprint.list_graphs"}
    if changes:
        result["activation"] = activation
    result["playtest"] = {
        "fixture_command": "python ueagent.py uap-lab",
        "target_plugin_declared": any(p.get("Name") == "UnrealAgentPlayer" and p.get("Enabled")
                                      for p in discover.read_json(project).get("Plugins", [])),
        "started": False,
    }
    if args.dry_run:
        result["ok"] = True
        if len(rows) == 1:
            result.update(provider=rows[0]["provider"], capability=rows[0]["role"])
        return result
    cold_start = bool(ready and not snapshot["editor_pids"])
    if cold_start:
        http_names = [n for n in ready if n not in ("umgmcp", "blueprintmcp")]
        flags = []
        if any(name in ready for name in ("epic-mcp", "generalblueprint")):
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                launch_port = sock.getsockname()[1]
                flags = [*connect.LAUNCH_ARGS["epic-mcp"], f"-ModelContextProtocolPort={launch_port}"]
        if "monolith" in ready:
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                flags.append(f"-ini:Monolith:[/Script/MonolithCore.MonolithSettings]:ServerPort={sock.getsockname()[1]}")
        if cache := getattr(args, "local_ddc", None):
            flags.extend(("-ddc=InstalledNoZenLocalFallback", f"-LocalDataCachePath={cache}"))
        # Callers own this editor only when the run cold-started it.
        result["launched"] = True
        try:
            launched = launch_editor.prepare(project, engine, flags, timeout=120,
                                             require_http=bool(http_names),
                                             provider_hints=tuple(connect.HINT_PREFIX[name] for name in http_names))
        except launch_editor.LaunchError as exc:
            startup = {key: exc.details[key] for key in (
                "pid", "launch_log", "editor_log", "turnkey_sdk_exit_code", "hint", "cache_hint", "candidates"
            ) if key in exc.details}
            result.update(stage=exc.stage, error=str(exc), startup=startup)
            if epic59:
                result.update(ok=False, launched=bool(startup.get("launch_log")))
                return result
            pending = exc.details.get("discover", {})
            if not pending.get("editor_pids"):
                result["ok"] = False
                return result
            launched = {"discover": pending}
        snapshot = launched.get("discover") or discover.discover(project, engine)
        if epic59:
            result["launched"] = launched["action"] == "launched"
            if snapshot.get("errors") or snapshot["editor_pids"] != [launched["pid"]]:
                result.update(ok=False, error="Editor identity changed during startup")
                return result
        result["editor_pids"] = snapshot["editor_pids"]
        deadline = time.monotonic() + 15
        while any(not endpoints(snapshot, name) for name in http_names) and time.monotonic() < deadline:
            time.sleep(.5)
            snapshot = discover.discover(project, engine)
            if epic59 and (snapshot.get("errors") or snapshot["editor_pids"] != result["editor_pids"]):
                result.update(ok=False, error="Editor identity changed during discovery")
                return result
    connected = set()
    results = {}

    def attach(name, role):
        child = copy(args)
        child.epic59 = epic59
        child.provider, child.capability, child.auto_enable = name, role, False
        if name == "umgmcp":
            if args.client != "codex":
                raise ValueError("The UMG stdio adapter uses the configured Codex bridge")
            if not args.no_register and (client := shutil.which("codex")):
                configured = subprocess.run([client, "mcp", "get", args.umg_alias, "--json"],
                                            capture_output=True, encoding="utf-8", timeout=30)
                if (configured.returncode and "No MCP server" in configured.stderr
                        and args.umg_alias in configured.stderr):
                    from setup import umg_bridge
                    umg_bridge(Path(local_plugins[name][0]["descriptor"]), args.umg_alias)
            deadline = time.monotonic() + (90 if cold_start else 0)
            while True:
                detail = read_umg(project, result["editor_pids"][0], child)
                if detail.get("verified") or time.monotonic() >= deadline:
                    break
                time.sleep(1)
            return dict(ok=detail.get("verified", False), readback=detail, provider=name,
                        identity=dict(verified=detail.get("verified", False), pid=result["editor_pids"][0]),
                        project=str(project), error=detail.get("error"))
        if name == "blueprintmcp":
            from setup import blueprint_bridge

            pid = result["editor_pids"][0]
            def verify_bridge_owner():
                live = discover.snapshot()
                editors = launch_editor.running_editors(project, live)
                listeners = live["listeners"]
                if ([p["pid"] for p in editors] != [pid]
                        or not editors[0]["exe"] or not Path(editors[0]["exe"]).resolve().is_relative_to(engine.resolve())
                        or discover.listener_owners(listeners, 55558) != [pid]
                        or any(l["LocalAddress"] not in {"127.0.0.1", "::1"} for l in listeners
                               if int(l["LocalPort"]) == 55558)):
                    raise ValueError("BlueprintMCP TCP port 55558 is not owned exclusively by the target editor on loopback")
            deadline = time.monotonic() + (90 if cold_start else 0)
            while True:
                try:
                    verify_bridge_owner()
                    break
                except ValueError:
                    if time.monotonic() >= deadline:
                        raise
                    time.sleep(1)
            descriptor = next(p["descriptor"] for p in local_plugins[name]
                              if (Path(p["descriptor"]).parent / "Resources/BlueprintMCPServer/uv.lock").is_file())
            executable = blueprint_bridge(Path(descriptor))
            cmd = [*connect.probe_command(), str(ROOT / "Tools/mcp_readback.py"), str(executable), name]
            if asset := getattr(args, "asset", None):
                cmd.extend(["--asset", asset])
            evidence = json.loads(subprocess.check_output(cmd, timeout=50))
            verify_bridge_owner()
            report = dict(ok=True, provider=name, identity=dict(verified=True, pid=pid),
                          graph=dict(verified=evidence["verified"], asset=evidence["asset"],
                                     nodes=evidence["nodes"], role=role))
            if evidence["verified"] and not args.no_register:
                report["registration"] = register_blueprint_bridge(project, executable, args.client)
                verify_bridge_owner()
            return report
        matches = endpoints(snapshot, name)
        if len(matches) != 1:
            raise ValueError("Provider endpoint missing or ambiguous for this editor")
        candidate = matches[0]
        url = urlsplit(candidate["url"])
        if epic59 and result.get("launched") and url.port != launch_port:
            raise ValueError("Epic MCP port changed during editor startup")
        if url.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("Provider did not advertise a loopback URL")
        if (name == "monolith" or epic59) and any(
            listener["LocalAddress"] not in {"127.0.0.1", "::1"}
            for listener in snapshot["target_listeners"] if int(listener["LocalPort"]) == url.port
        ):
            raise ValueError("Provider must listen on loopback only")
        if args.client == "codex":
            pid = result["editor_pids"][0]
            def identity():
                live = discover.snapshot()
                editors = launch_editor.running_editors(project, live)
                if ([p["pid"] for p in editors] != [pid] or not editors[0]["exe"]
                        or not Path(editors[0]["exe"]).resolve().is_relative_to(engine.resolve())
                        or discover.listener_owners(live["listeners"], url.port) != [pid]):
                    raise ValueError("Live project path, executable or port owner changed")
                # macOS process_matches already checked the original argv boundaries.
                if (epic59 and sys.platform == "win32"
                        and not single_project_argument(editors[0].get("command_line"), project)):
                    raise ValueError("Expected a single matching editor project argument")
                if (name == "monolith" or epic59) and any(
                    str(listener.get("LocalAddress")) not in {"127.0.0.1", "::1"}
                    for listener in live["listeners"] if int(listener.get("LocalPort", 0)) == url.port
                ):
                    raise ValueError("Provider must listen on loopback only")
            identity()
            handshake = connect.handshake(candidate, SCRIPTS, timeout=45)
            if epic59:
                identity()
            if not handshake["tool_count"]:
                raise ValueError("Empty provider tool list")
            details = dict(ok=True, project=str(project), provider=name, endpoint=candidate["url"],
                           identity=dict(verified=True, pid=pid), tools=handshake["tool_count"],
                           stages=[dict(stage="service", auth_scheme=(candidate.get("auth") or {}).get("scheme"))])
            env = dict(os.environ, PYTHONIOENCODING="utf-8")
            # A new 5.9 editor can publish MCP before the toolsets and asset
            # registry are ready. Retry only readbacks on the original endpoint.
            deadline = time.monotonic() + 30
            report = verify_and_register(child, details, env, identity)
            while (epic59 and cold_start and report.get("ok")
                   and not capability_verified(role, report) and time.monotonic() + 1 < deadline):
                time.sleep(1)
                identity()
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                child.readback_timeout = remaining
                report = verify_and_register(child, details, env, identity)
            return report
        return connect_one(child, (candidate["url"], result["editor_pids"][0]))

    for row in rows:
        first_transport = None
        for name in choices.get(row["role"], []):
            key = (name, row["role"])
            if key not in results:
                try:
                    results[key] = attach(name, row["role"])
                except (ValueError, RuntimeError, OSError, IndexError, StopIteration, subprocess.SubprocessError) as exc:
                    results[key] = dict(ok=False, error=str(exc))
            details = results[key]
            if not details.get("ok"):
                row["attempts"].append(dict(provider=name, state="failed", error=details.get("error")))
                continue
            if capability_verified(row["role"], details):
                row.update(provider=name, state="verified", connection=details)
                connected.add(name)
                break
            row["attempts"].append(dict(provider=name, state="capability-unverified",
                                         **({"error": details["niagara"]["error"]}
                                            if details.get("niagara", {}).get("error") else {})))
            if first_transport is None:
                first_transport = (name, details)
        else:
            if first_transport:
                name, details = first_transport
                row.update(provider=name, state="transport-only", connection=details)
                connected.add(name)
            elif choices.get(row["role"]):
                row["state"] = "failed"
    if result["playtest"]["target_plugin_declared"] and len(result["editor_pids"]) == 1:
        try:
            result["playtest"].update(read_playtest_preset(project, engine, result["editor_pids"][0], discover, launch_editor))
        except (OSError, ValueError, http.client.HTTPException, RuntimeError) as exc:
            result["playtest"].update(state="unverified", error=str(exc))
    playable = result["playtest"].get("state") == "preset-discovered"
    result["connected"] = len(connected)
    if args.capability != "auto" and rows[0].get("connection"):
        result.update(rows[0]["connection"])
    verified_roles = [row["role"] for row in rows if row["state"] == "verified"]
    result["verified_capabilities"] = [] if preview else verified_roles
    if preview:
        result["preview"]["state"] = rows[0]["state"]
    result["ok"] = bool(verified_roles or (not epic59 and playable and args.capability == "auto"))
    if result["ok"] and result.get("stage") == "wait":
        result["startup_warning"] = result.pop("error")
        result.pop("stage")
    if epic59 and not result["ok"]:
        reason = next((a["error"] for row in rows for a in reversed(row["attempts"]) if a.get("error")),
                      "Epic MCP readback failed. Check the target editor and enabled toolsets.")
        result.update(stage="capability", error=reason)
    elif args.capability != "auto" and not result["ok"]:
        result.update(stage="capability", error=f"No provider verified {args.capability} on UE {version}")
    by_role = {row["role"]: row for row in rows}
    by_provider = {row["provider"]: row for row in rows if row["provider"]}
    result["task_routes"] = {}
    for capability in model["capabilities"]:
        row = by_role.get(capability)
        provider = row["provider"] if row is not None else routing.route(model, version, capability)["selected"]
        if row is None:
            row = by_provider.get(provider, {})
        state = row.get("state")
        if state == "verified" and capability != row["role"]:
            state = "connected"
        result["task_routes"][capability] = dict(provider=provider, provider_state=state,
            readback_verified=(row.get("state") == "verified" and row.get("role") == capability))
    if result["playtest"]["target_plugin_declared"]:
        result["task_routes"]["playtest"] = dict(provider="unreal-agent-player",
            provider_state=result["playtest"].get("state","unverified"), preset_verified=playable)
    result["readiness"] = ("transport-only" if not result["ok"] and connected else
                           "unavailable" if not result["ok"] else
                           "partial" if any(r["state"] != "verified" for r in rows) else "ready")
    return result


def summarize_report(report):
    summary = {key: report[key] for key in (
        "ok", "project", "engine_version", "readiness", "dry_run",
        "editor_pids", "verified_capabilities", "provider", "capability",
        "endpoint", "identity", "registration", "error", "startup_warning", "launched",
    ) if key in report}
    if "preview" in report:
        summary["preview"] = report["preview"]
    if "graph" in report and ("preview" in report or report.get("provider") == "epic-mcp"):
        summary["graph"] = report["graph"]
    if "roles" in report:
        summary["roles"] = {
            row["role"]: {k: row[k] for k in ("provider", "state") if k in row}
            for row in report["roles"]
        }
    if "niagara" in report:
        summary["niagara"] = report["niagara"]
    if report.get("playtest", {}).get("target_plugin_declared"):
        summary["playtest"] = {k: report["playtest"][k] for k in ("state", "port", "error") if k in report["playtest"]}
    return summary


def main():
    os.environ["PYTHONIOENCODING"] = "utf-8"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path, nargs="?", help="Unreal project descriptor")
    parser.add_argument("--project", type=Path)
    parser.add_argument("--provider", default="auto")
    parser.add_argument("--widget", help="Read a known /Game widget tree from the matched UMG instance")
    parser.add_argument("--asset", help="Asset to read for --capability blueprint, animgraph or niagara")
    parser.add_argument("--client", default="codex")
    parser.add_argument("--capability", default="auto")
    parser.add_argument("--engine")
    parser.add_argument("--local-ddc", type=Path, help="Use an existing filesystem DDC directory on cold launch")
    parser.add_argument("--umg-alias", default="umg58", help="Existing Codex stdio registration for UMG")
    parser.add_argument("--epic-preview", action="store_true", help="Use isolated Win64 UE 5.9 Blueprint checks without registration or installation")
    parser.add_argument("--mcp-port", type=int, help="Require this running Epic preview endpoint port")
    for flag in ("dry-run", "no-register", "auto-enable", "no-install", "build-source", "verbose"):
        parser.add_argument("--" + flag, action="store_true")
    args = parser.parse_args()
    if args.mcp_port is not None and (not args.epic_preview or not 1 <= args.mcp_port <= 65535):
        parser.error("--mcp-port requires --epic-preview and a port from 1 to 65535")
    if args.target and args.project:
        parser.error("Supply one .uproject path")
    args.project = args.project or args.target
    if args.local_ddc:
        args.local_ddc = args.local_ddc.resolve()
        if not args.local_ddc.is_dir():
            parser.error("--local-ddc must be an existing directory")
    if args.project is None:
        if sys.platform == "darwin":
            picker = ('try\n'
                      'return POSIX path of (choose file with prompt "Choose an Unreal project")\n'
                      'on error number -128\nreturn ""\nend try')
            command = ["/usr/bin/osascript", "-e", picker]
        else:
            picker = ("[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false);"
                      "Add-Type -AssemblyName System.Windows.Forms;"
                      "$d=New-Object Windows.Forms.OpenFileDialog;"
                      "$d.Filter='Unreal project (*.uproject)|*.uproject';"
                      "try { if($d.ShowDialog() -eq 'OK'){$d.FileName} } finally {$d.Dispose()}")
            command = ["powershell.exe", "-NoProfile", "-STA", "-Command", picker]
        selected = subprocess.check_output(command, encoding="utf8").strip()
        if not selected:
            return 2
        args.project = Path(selected)
        if args.project.suffix.lower() != ".uproject":
            parser.error("Choose an Unreal .uproject file")
    if args.capability == "auto" and args.provider != "auto":
        parser.error("Select --capability with an explicit provider")
    if args.asset and args.capability not in ("blueprint", "animgraph", "niagara"):
        parser.error("--asset requires --capability blueprint, animgraph or niagara")
    if args.epic_preview:
        if (args.provider != "epic-mcp" or args.capability != "blueprint" or not args.asset
                or args.client != "codex" or args.auto_enable or args.build_source):
            parser.error("--epic-preview requires explicit epic-mcp Blueprint readback and a known --asset")
        args.no_register = args.no_install = True
    report = auto(args)
    if args.verbose:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(json.dumps(summarize_report(report), ensure_ascii=False))
    return int(not report.get("ok"))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}))
        sys.exit(1)
