"""UE project inspection, isolated Automation, and offline report validation."""
import argparse
from datetime import datetime, timezone
import json
import os
import shutil
from pathlib import Path
import re
import signal
import socket
import subprocess
import sys
import time
import uuid

from Tools.environment import inspect, read_json
from Tools.report import summarize, unverified, validate_expected

ROOT = Path(__file__).resolve().parent
HOST = ROOT / "TestHost/AgentDevTestHost.uproject"
PROVIDER = ROOT / "Tools/provider/scripts"


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def summarize_doctor(env):
    summary = dict(
        project=env["project"],
        engine=env["engine"],
        version=env["version"],
        missing=env["missing"],
        editors=env["editors"],
        module_count=len(env.get("modules", [])),
        plugin_count=len(env.get("declared_plugins", [])),
    )
    if lfs := env.get("lfs"):
        summary["lfs"] = lfs
    if git := env.get("git"):
        summary["git_sha"] = git.get("sha", "")[:12]
        summary["git_dirty"] = bool(git.get("status", "").strip())
    if inv := env.get("mcp_inventory"):
        summary["mcp_inventory"] = dict(
            editor_pids=inv.get("editor_pids", []),
            http_candidates=[c.get("url") for c in inv.get("http_candidates", []) if c.get("url")],
            errors=inv.get("errors", []),
        )
    if ep := env.get("mcp_endpoint"):
        summary["mcp_endpoint"] = dict(
            url=ep.get("url"),
            tool_count=ep.get("tool_count", len(ep.get("tools", []))),
        )
    return summary


def execute(args):
    from Tools.Hygiene import build_policy, jobs, resources
    expected = validate_expected(read_json(args.expect_tests), args.test) if getattr(args, "expect_tests", None) else None
    project = args.project.resolve(strict=True)
    target = args.target or project.stem + "Editor"
    plan = build_policy.plan(project, args.engine, args, "automation", {target: "Development"})
    if getattr(args, "dry_run", False):
        return resources.preview(plan)
    build_policy.require(plan)
    with jobs.Job("automation", project, plan) as job:
        code = _execute(args, project, plan, job, expected=expected)
        job.update(exit=code)
        return code


def _identity_result(check, *args, **kwargs):
    # A missing or malformed receipt never erases the report's failed cases.
    try:
        return check(*args, **kwargs)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        return unverified(str(error))


def recorded_run(index):
    """Keep this run's known conflicts and execution errors across selectors."""
    folder = index.parent.parent
    if index != folder / "Automation/index.json":
        return {}
    try:
        run = read_json(folder / "result.json")
        if Path(run["index"]).resolve() != index.resolve():
            return {}
    except (OSError, ValueError, KeyError, TypeError):
        return {}
    if run.get("status") == "STALE" and (not isinstance(run.get("artifact"), dict)
                                         or run["artifact"].get("status") != "STALE"):
        run["artifact"] = dict(status="STALE", reasons=["Original run recorded an artifact conflict"])
        return run
    try:
        artifact = run.get("artifact", {})
        row = read_json(folder / "artifact.json") if artifact.get("evidence") else artifact
        images, loaded = row.get("images"), row.get("loaded")
        if row.get("stale") or (images and loaded and any(images.get(k) != v for k, v in loaded.items())):
            run["artifact"] = dict(status="STALE", reasons=["Recorded module evidence conflicts with this run"])
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        pass
    return run


def _execute(args, project, plan, job, *, expected=None):
    from Tools import artifact_identity
    from Tools.Hygiene import resources, build_watch, jobs
    from Tools.Hygiene.lfs import require_assets
    require_assets(project)
    mac = sys.platform == "darwin"
    from Tools.Hygiene.recovery import ART
    folder = ART / "Runs" / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ-") + uuid.uuid4().hex[:8])
    folder.mkdir(parents=True)
    from Tools.Hygiene.lifecycle import begin, finish, budget
    begin(folder, project, "automation", {"argv":sys.argv[1:],"engine":str(args.engine) if args.engine else None})
    print(folder, flush=True)
    write(folder / "resource-plan.json", plan)
    test = args.test
    result = dict(status="ERROR", test=test, scope="Editor Automation / NullRHI")
    result["resource_job"] = job.row["id"]
    manifest = dict(project=str(project), expected=test, seed=None,
                    utc=datetime.now(timezone.utc).isoformat(), invocation=sys.argv[1:])
    index = folder / "Automation/index.json"
    strict = getattr(args, "strict_identity", False)
    if expected is not None:
        manifest["expected_tests"] = expected
    result.update(summarize({"tests":[]}, test, expected=expected, strict_identity=strict,
                            artifact=unverified("No completed editor run")))
    result.update(index=str(index), raw_status="ERROR", status="ERROR")
    write(folder / "manifest.json", manifest)
    commands = folder / "commands.jsonl"

    def start(argv, output):
        with commands.open("a", encoding="utf-8") as log:
            log.write(json.dumps(argv) + "\n")
        options = {"start_new_session": True} if mac else {"creationflags": subprocess.CREATE_NO_WINDOW}
        return subprocess.Popen(argv, stdout=output, stderr=subprocess.STDOUT, **options)

    def stop(process):
        if process.poll() is None:
            if mac:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            else:
                process.kill()
            process.wait()

    from Tools.Hygiene.storage import VolumeBudget, build_logs
    monitor = None
    try:
        monitor = VolumeBudget(project, folder)
        monitor.acquire()
        monitor.check(2 * 1024**3)
        budget(folder, 2 * 1024**3, monitor.settings["reserveGiB"])
        env = inspect(project, args.engine)
        write(folder / "environment.json", env)
        if git := env.get("git"):
            result["git_sha"] = git.get("sha", "")[:12]
            result["git_dirty"] = bool(git.get("status", "").strip())
        build_required = not args.native or bool(env["modules"] or args.target or
                                                 (project.parent / "Source").is_dir() or
                                                 any((project.parent / "Plugins").rglob("*.Build.cs")))
        if not build_required and (plan.get("no_uba_detour") or plan.get("no_uba")):
            raise ValueError("These build controls cannot apply to content-only automation without a UBT build")
        required = ("editor", "build", "ubt") if build_required else ("editor",)
        missing = [env["paths"][key] for key in required if env["paths"][key] in env["missing"]]
        if missing:
            raise ValueError(f"Missing engine tools: {missing}")
        if any(not Path(p["project"]).is_absolute() or Path(p["project"]).resolve() == project for p in env["editors"]):
            if mac:
                raise ValueError("Close running Unreal Editor instances before isolated macOS Automation")
            raise ValueError("An editor has this project name or its project identity is unknown")
        target = args.target or project.stem + "Editor"
        if not re.fullmatch(r"[A-Za-z0-9_]+", target) or not re.fullmatch(r"[A-Za-z0-9_.]+", test):
            raise ValueError("Supply an Editor target and a dotted Automation test path or group")
        if not mac and any(c in str(project) + env["paths"]["build"] for c in '&|<>^%!"\r\n'):
            raise ValueError("Unsupported Windows batch path character")
        result["build"] = "incremental UBT" if build_required else "content-only native automation"
        if strict:
            binding = artifact_identity.begin(project, env, target, folder)
        if build_required:
            if env["version"] != plan["host"]["version"]:
                raise ValueError("Engine changed after resource planning")
            logs = build_logs(folder, Path(env["engine"]) / "Engine")
            build = resources.build_args(env, project, target, "Development", logs / "UBT.log", plan)
            path = folder / "build.log"
            with path.open("wb") as log:
                build_proc = start(build, log)
                result["build_exit"] = build_watch.supervise(job, plan, path, build_proc, monitor, args.timeout)
                result["concurrency"] = job.row["verification"]
            if result["build_exit"]:
                raise ValueError("Build failed; inspect build.log")
        if any(row.get("hold") for row in jobs.status()["active"]):
            raise ValueError("Incident recorded during build. Automation withheld")
        engine_log = folder / "editor.log"
        report_dir = folder / "Automation"
        extra_args = list(getattr(args, "editor_arg", None) or [])
        if any(not isinstance(a, str) or not a.strip() or any(c in a for c in "\r\n") for a in extra_args):
            raise ValueError("Each editor_arg must be a single-line nonempty string")
        argv = [env["paths"]["editor"], str(project), "/Engine/Maps/Entry", "-unattended", "-NullRHI",
                "-nosound", "-nosplash", "-NoMessaging", "-FORCELOGFLUSH", *extra_args,
                f"-ExecCmds=Automation RunTests {test};Quit", f"-ReportExportPath={report_dir}", f"-AbsLog={engine_log}"]
        if not args.native:
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            argv.extend(["-EnablePlugins=ModelContextProtocol", "-ModelContextProtocolStartServer", f"-ModelContextProtocolPort={port}"])
        with (folder / "console.log").open("wb") as output:
            if strict:
                artifact_identity.built(binding)
            if index.exists() or index.is_symlink():
                raise ValueError("Automation/index.json already exists before editor launch")
            observing = False
            proc = start(argv, output)
            deadline = time.monotonic() + args.timeout
            try:
                if strict:
                    observer = artifact_identity.observe(binding, proc)
                    observing = True
                job.running(proc, stage="automation")
                while not args.native and proc.poll() is None and time.monotonic() < deadline:
                    monitor.check()
                    if engine_log.exists() and f"Starting MCP server on port {port}" in engine_log.read_text(errors="replace"):
                        listeners = subprocess.check_output(["netstat", "-ano", "-p", "tcp"], text=True)
                        if re.search(rf"127\.0\.0\.1:{port}\s+\S+\s+\S+\s+{proc.pid}\s*$", listeners, re.M):
                            scripts = PROVIDER
                            sys.path.insert(0, str(scripts))
                            from connect import ConnectError, handshake
                            try:
                                discovery = handshake({"url": f"http://127.0.0.1:{port}/mcp"}, scripts,
                                                      timeout=max(1, deadline - time.monotonic()))
                            except ConnectError as exc:
                                write(folder / "mcp-error.json", dict(port=port,pid=proc.pid,error=str(exc),
                                                                     details=getattr(exc,"details",{})))
                                time.sleep(.25)
                                continue
                            if not discovery["tool_count"]:
                                raise ValueError("MCP discovery returned zero tools")
                            write(folder / "mcp.json", dict(port=port, pid=proc.pid, **discovery))
                            break
                    time.sleep(.25)
                if not strict:
                    result["artifact"] = _identity_result(artifact_identity.current, project, env, target, proc)
                result["editor_exit"] = monitor.wait(proc, max(.01, deadline - time.monotonic()))
            finally:
                stop(proc)
                if observing:
                    result["artifact"] = _identity_result(
                        artifact_identity.finish, binding, observer, index,
                        result.get("editor_exit", getattr(proc, "returncode", None)))
        if index.is_file():
            result.update(summarize(read_json(index), test, expected=expected,
                                    artifact=result["artifact"], strict_identity=strict))
        elif engine_log.exists() and "No automation tests matched" in engine_log.read_text(errors="replace"):
            result["status"] = result["raw_status"] = "NOT_RUN"
        if result["editor_exit"] or (not args.native and not (folder / "mcp.json").exists()):
            if result["status"] in ("PASS", "STALE", "UNVERIFIED"):
                result["status"] = "ERROR"
            if expected is not None or result["status"] == "ERROR":
                result["error"] = "Editor exit or MCP discovery failed"
        if not index.exists():
            result["detail"] = "No Automation/index.json; inspect editor.log"
    except (jobs.Unsafe, subprocess.TimeoutExpired, KeyboardInterrupt) as error:
        write(folder / "result.json", dict(result, status="ERROR", error=str(error)))
        finish(folder, "ERROR", detail=type(error).__name__)
        raise
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        result.update(status="ERROR", error=str(error))
    finally:
        if monitor:
            monitor.close()
    if monitor:
        result["minimum_sampled_free_bytes"] = monitor.minimum
        result["storage"] = monitor.measurements()
    write(folder / "result.json", result)
    (folder / "report.md").write_text(f"# {test}\n\n{result['status']} · {result['scope']}\n\n"
        + json.dumps(result, ensure_ascii=False, indent=2) + "\n\nSee commands.jsonl, environment.json, build.log, editor.log, mcp.json and Automation/index.json for completed stages.\n", encoding="utf-8")
    print(json.dumps(result))
    finish(folder, result["status"], environment="environment.json", report="report.md")
    if result["status"] == "PASS":
        from Tools.Hygiene.lifecycle import rotate_automation_logs
        try:
            rotate_automation_logs(folder, project, test, monitor.settings)
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as error:
            print(f"Log retention deferred: {error}", file=sys.stderr)
    return 0 if result["status"] == "PASS" else 1


def kit_version():
    # A checkout can run under a Python that also has an older wheel.
    project = ROOT / "pyproject.toml"
    if project.is_file():
        import tomllib
        return tomllib.loads(project.read_text(encoding="utf-8"))["project"]["version"]
    from importlib.metadata import version
    return version("ueagentdevkit")


class ShowVersion(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        print(f"ueagent {kit_version()}")
        parser.exit()


def main():
    from Tools.Hygiene import jobs, resources
    action = sys.argv[1:2]
    if action == ["resources"]:
        return resources.main(sys.argv[2:])
    if action == ["perf"]:
        from Tools.perf_cli import main as perf
        return perf(sys.argv[2:])
    heavy = action and (action[0] in ("pie", "scenario", "verify-animation", "record") or
                        action == ["media"] and sys.argv[2:3] in (["window"], ["record"], ["compare-video"]))
    if heavy and not set(sys.argv[2:]).intersection({"-h", "--help", "--dry-run"}):
        try:
            with jobs.Job(action[0]) as job:
                job.running()
                code = dispatch()
                job.update(exit=code)
                return code
        except (OSError, ValueError) as exc:
            print(json.dumps(dict(status="ERROR", error=str(exc))))
            return 1
    return dispatch()


def dispatch():
    action = sys.argv[1:2]
    commands = {"connect": "connect_editor", "pie": "pie_behavior", "pie-lab": "make_pie_lab",
                "timeline": "timeline", "compare": "compare_behavior", "mux": "mux", "record": "record",
                "scenario": "scenario", "verify-animation": "animation_runtime_verify",
                "pck": "AssetInspector/godot_pck"}
    if action and action[0] in commands:
        return subprocess.call([sys.executable, "-X", "utf8",
                                str(ROOT / "Tools" / (commands[action[0]] + ".py")), *sys.argv[2:]])
    if action == ["hygiene"]:
        from Tools.Hygiene.cli import main as hygiene
        return hygiene(sys.argv[2:])
    if action in (["inspector"], ["windows"], ["media"]):
        del sys.argv[1]
        try:
            if action == ["media"]:
                from Tools.media import main as media
                return media()
            from Tools.optional_diagnostics import main as diagnostics
            return diagnostics(action[0])
        except (ImportError, OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
            print(json.dumps({"status": "ERROR", "error": str(exc)}))
            return 1
    if sys.argv[1:2] == ["uap-lab"]:
        from Tools.uap_lab import main as uap_lab
        del sys.argv[1]
        try:
            return uap_lab()
        except (OSError, ValueError, subprocess.SubprocessError) as error:
            print(json.dumps(dict(status="ERROR", error=str(error))))
            return 1
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action=ShowVersion, nargs=0, help="Show the UEAgentDevKit version and exit")
    subs = parser.add_subparsers(dest="action", required=True)
    setup = subs.add_parser("setup", help="Inspect dependencies and configure local providers")
    setup.add_argument("--install-lfs", action="store_true", help="Install official Git LFS through the platform package manager")
    setup.add_argument("--init-lfs", action="store_true", help="Initialize Git LFS filters without changing repository hooks")
    setup.add_argument("--umg-plugin", type=Path, help="Locally installed UmgMcp.uplugin")
    setup.add_argument("--umg-alias", default="umg58")
    setup.add_argument("--skills-dir", type=Path, help="Install DevKit agent skills into this directory")
    group = setup.add_mutually_exclusive_group()
    group.add_argument("--global", dest="integration", action="store_const", const="install",
                       help="Install or update user skills and initialize local experience")
    group.add_argument("--global-status", dest="integration", action="store_const", const="status",
                       help="Report user integration paths and status without writing")
    group.add_argument("--remove-global", dest="integration", action="store_const", const="remove",
                       help="Remove managed user integration and keep experience and settings")
    setup.add_argument("--codex", action="store_true", help="Include Codex instructions in a global operation")
    setup.add_argument("--capture-project", type=Path, help="Install and enable the source viewport capture plugin")
    for name in ("connect", "timeline", "compare", "pie-lab", "mux", "record", "pck"):
        subs.add_parser(name)
    association = subs.add_parser("association", help="Inspect the .uproject file association as JSON")
    modes = association.add_mutually_exclusive_group()
    modes.add_argument("--wizard", action="store_true", help="Open the interactive diagnosis and repair wizard")
    modes.add_argument("--launcher-reports-error", action="store_true",
                             help="Record that Epic still shows the file association warning")
    subs.add_parser("resources", help="Plan builds, check load and review interruptions")
    subs.add_parser("perf", help="Analyze and compare exported Unreal Insights CPU events offline")
    subs.add_parser("uap-lab", help="Build the pinned UnrealAgentPlayer and exercise a disposable rendered host")
    for action in ("inspector", "windows", "media", "hygiene"):
        subs.add_parser(action)
    subs.add_parser("pie", help="Run rendered PIE movement and evidence capture in a dedicated test host")
    subs.add_parser("scenario", help="Run a project-defined PIE scenario and collect gameplay evidence")
    subs.add_parser("verify-animation", help="Run Layered Blend, state-machine and Montage probes in a disposable lab")
    for name in ("doctor", "run"):
        sub = subs.add_parser(name)
        sub.add_argument("--project", type=Path)
        sub.add_argument("--profile", type=Path, help="Read project, engine and Automation defaults from JSON")
        sub.add_argument("--engine", type=Path)
        if name == "doctor":
            discovery = sub.add_mutually_exclusive_group()
            discovery.add_argument("--mcp", action="store_true", help="Include read-only upstream plugin and listener inventory")
            discovery.add_argument("--mcp-url", help="List tools at an explicit loopback endpoint")
            sub.add_argument("--verbose", action="store_true", help="Print full environment JSON instead of a concise summary")
        if name == "run":
            from Tools.Hygiene.build_policy import options
            options(sub, direct=True)
            sub.add_argument("--test")
            sub.add_argument("--expect-tests", type=Path, metavar="JSON",
                             help="Require every exact test path in a nonempty JSON array")
            sub.add_argument("--strict-identity", action="store_true",
                             help="Capture strict provenance and require a verified native artifact")
            sub.add_argument("--target")
            sub.add_argument("--native", action="store_true", help="Use UE Automation without the optional MCP provider")
            sub.add_argument("--skip-build", action="store_true", help="Compatibility flag. Native targets always receive an incremental UBT check.")
            sub.add_argument("--editor-arg", action="append", default=[], help="Extra flag passed to UnrealEditor-Cmd (repeatable)")
            sub.add_argument("--timeout", type=int, default=300, help="Seconds per stage")
    check = subs.add_parser("check-report")
    check.add_argument("index", type=Path)
    check.add_argument("--test", required=True)
    check.add_argument("--expect-tests", type=Path, metavar="JSON",
                       help="Require every exact test path in a nonempty JSON array")
    check.add_argument("--strict-identity", action="store_true",
                       help="Require strict provenance from the run containing Automation/index.json")
    check.add_argument("--evidence", type=Path, metavar="RUN_FOLDER",
                       help="Specify the original run directory and require strict identity")
    args = parser.parse_args()
    try:
        if sys.platform == "darwin":
            if args.action == "run" and not args.native:
                raise ValueError("Use ueagent run --native on macOS")
        if args.action == "setup":
            if args.integration:
                if args.install_lfs or args.init_lfs or args.umg_plugin or args.capture_project:
                    parser.error("Run project and dependency setup separately from global setup")
                if args.codex and args.skills_dir:
                    parser.error("--codex uses the standard user skills directory")
                from Tools.setup import global_setup
                result = global_setup(args.integration, codex=args.codex, skills_dir=args.skills_dir)
                print(json.dumps(dict(result, version=kit_version()), indent=2))
                return int(args.integration != "status" and bool(result["conflicts"]))
            if args.codex:
                parser.error("--codex requires --global, --global-status or --remove-global")
            from importlib.util import find_spec
            packages = {name: bool(find_spec(name)) for name in ("mcp", "imageio_ffmpeg", "obsws_python", "pywinauto")}
            from Tools.setup import umg_bridge, install_skills, install_capture
            from Tools.Hygiene.lfs import configure
            lfs = configure(Path.cwd(), args.install_lfs, args.init_lfs)
            print(json.dumps(dict(provider_scripts=str(PROVIDER), packages=packages, lfs=lfs,
                                  umg=umg_bridge(args.umg_plugin, args.umg_alias) if args.umg_plugin else None,
                                  skills=install_skills(args.skills_dir) if args.skills_dir else None,
                                  capture=install_capture(args.capture_project) if args.capture_project else None,
                                  clients={name: shutil.which(name) for name in ("codex", "dsh")},
                                  next="ueagent connect PROJECT.uproject --dry-run"), indent=2))
            return int(not packages["mcp"] or not (PROVIDER / "connect.py").is_file())
        if args.action == "association":
            if sys.platform == "darwin":
                if args.wizard or args.launcher_reports_error:
                    raise ValueError("On macOS, use Finder Get Info > Open with to review or change the default app")
                from tempfile import TemporaryDirectory

                query = """
ObjC.import("AppKit");
function run(args) {
    const project = $.NSURL.fileURLWithPath(args[0]);
    const app = $.NSWorkspace.sharedWorkspace.URLForApplicationToOpenURL(project);
    const handler = app.isNil() ? null : ObjC.unwrap(app.path);
    const bundle_id = handler ? ObjC.unwrap($.NSBundle.bundleWithURL(app).bundleIdentifier) : null;
    return JSON.stringify({platform: "macos", extension: ".uproject", handler, bundle_id});
}
"""
                with TemporaryDirectory() as directory:
                    probe = Path(directory) / "DevKitProbe.uproject"
                    probe.write_text('{"FileVersion":3}', encoding="utf-8")
                    output = subprocess.check_output(
                        ["/usr/bin/osascript", "-l", "JavaScript", "-e", query, str(probe)],
                        encoding="utf-8", timeout=30,
                    )
                print(json.dumps(json.loads(output)))
                return 0
            windows = Path(os.environ["SystemRoot"])
            system = windows / ("Sysnative" if (windows / "Sysnative").is_dir() else "System32")
            shell = shutil.which("pwsh.exe") or system / "WindowsPowerShell/v1.0/powershell.exe"
            folder = ROOT / "External/unreal-association-doctor"
            if not (folder / "Repair-UnrealAssociation.ps1").is_file():
                folder = Path(sys.prefix) / "share/ueagentdevkit/association"
            host = [str(shell), "-NoLogo", "-NoProfile", "-ExecutionPolicy", "RemoteSigned"]
            if args.wizard:
                return subprocess.call([*host, "-File", str(folder / "Start-Doctor.ps1")])
            script = folder / "Repair-UnrealAssociation.ps1"
            command = ("[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false); "
                       "& $env:UEAGENT_ASSOCIATION_SCRIPT -Mode Diagnose")
            if args.launcher_reports_error:
                command += " -LauncherReportsError"
            return subprocess.call([*host, "-NonInteractive", "-Command", command],
                                   env=dict(os.environ, UEAGENT_ASSOCIATION_SCRIPT=str(script)))
        if args.action in ("doctor", "run"):
            from Tools.project_profile import apply_project_defaults
            apply_project_defaults(args, HOST)
        if args.action == "run":
            return execute(args)
        if args.action == "check-report":
            expected = validate_expected(read_json(args.expect_tests), args.test) if args.expect_tests else None
            strict = args.strict_identity or args.evidence is not None
            index = args.index.resolve()
            run = recorded_run(index)
            artifact = run.get("artifact")
            if not isinstance(artifact, dict) or artifact.get("status") != "STALE":
                artifact = None
            if strict and not artifact:
                from Tools import artifact_identity
                folder = args.evidence or index.parent.parent
                artifact = _identity_result(artifact_identity.verify, folder, index,
                                            expected=expected, test=args.test)
            result = summarize(read_json(args.index), args.test, expected=expected,
                               artifact=artifact, strict_identity=strict)
            result.update(test=args.test, index=str(args.index))
            for key in ("build_exit", "editor_exit"):
                if key in run:
                    result[key] = run[key]
            if run.get("status") == "FAIL" or run.get("failures"):
                result.update(status="FAIL", original_failures=run.get("failures", []))
            elif (run.get("build_exit") or run.get("editor_exit") or run.get("status") == "ERROR"):
                if result["status"] in ("PASS", "UNVERIFIED"):
                    result.update(status="ERROR", error="Original run reported an execution error")
            print(json.dumps(result))
            return int(result["status"] != "PASS")
        env = inspect(args.project.resolve(), args.engine)
        from Tools.Hygiene.lfs import environment as lfs_environment, project_pointers
        pointers = project_pointers(args.project.resolve())
        env["lfs"] = {**lfs_environment(args.project.resolve().parent), "unresolved_assets": len(pointers),
                      "examples": pointers[:5]}
        if args.mcp:
            script = PROVIDER / "discover.py"
            inventory = subprocess.check_output([sys.executable, "-X", "utf8", str(script),
                "--project", env["project"], "--engine", env["engine"]], timeout=90)
            env["mcp_inventory"] = json.loads(inventory)
        if args.mcp_url:
            from Tools.mcp_endpoint import probe
            env["mcp_endpoint"] = probe(args.mcp_url)
        if args.verbose:
            print(json.dumps(env, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(summarize_doctor(env), ensure_ascii=False))
        return int(bool(pointers or env["missing"] or env.get("mcp_inventory", {}).get("errors")))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(json.dumps({"status":"ERROR","error":str(error)}))
        return 1


if __name__ == "__main__":
    sys.exit(main())
