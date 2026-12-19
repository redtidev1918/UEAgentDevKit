"""Read-only build plans, single-target compilation and explicit incident review."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from Tools.environment import inspect
from . import build_policy, build_watch, jobs, storage
from .recovery import ART


def preview(plan):
    print(json.dumps(plan, ensure_ascii=False))
    return int(not plan["allowed"])


def build_args(env, project, target, configuration, log, plan):
    mac = sys.platform == "darwin"
    build = [env["paths"]["build"], target, "Mac" if mac else "Win64", configuration,
             f"-Project={project}", "-WaitMutex", f"-Log={log}", "-NoHotReloadFromIDE"]
    engine = Path(env["engine"]) / "Engine"
    if mac:
        build.insert(0, "/bin/bash")
    else:
        if any(c in str(project) + build[0] + str(log) for c in '&|<>^%!"\r\n'):
            raise ValueError("Unsupported Windows batch path character")
        runtimes = list((engine / "Binaries/ThirdParty/DotNet").glob("*/win-x64/dotnet.exe"))
        if len(runtimes) == 1 and (engine / "Build/InstalledBuild.txt").exists():
            build[:1] = [str(runtimes[0]), env["paths"]["ubt"]]
    if plan["max_actions"]:
        build.append(f"-MaxParallelActions={plan['max_actions']}")
    if plan.get("no_uba_detour"):
        if not build_policy.supports_no_detour(sys.platform, env.get("version")):
            raise ValueError("--no-uba-detour requires Windows UE 5.9")
        build.append("-UBANoDetour")
    # Environment checks and volume locking can take time after the host probe.
    if floor := plan.get("memory_floor_bytes"):
        if problem := build_policy.floor_problem(build_policy.available_bytes(), floor):
            raise ValueError(f"Build blocked before launch: {problem}")
    return build


def compile_one(args, plan):
    from .lfs import require_assets
    from .lifecycle import begin, finish, save
    project = args.project
    build_policy.require(plan)
    require_assets(project)
    env = inspect(project, args.engine)
    if env["editors"] or env["version"] != plan["host"]["version"]:
        raise ValueError("Review live editors and resolved engine before compilation")
    target, configuration = next(iter(plan["targets"].items()))
    with jobs.Job("build", project, plan) as job:
        run = ART / "Runs" / ("build-" + job.row["id"])
        run.mkdir(parents=True)
        begin(run, project, "build", {"engine": env["engine"], "target": target, "configuration": configuration})
        budget = storage.VolumeBudget(project, run)
        try:
            budget.acquire()
            budget.check(plan["estimated_peak_bytes"])
            logs = storage.build_logs(run, Path(env["engine"]) / "Engine")
            argv = build_args(env, project, target, configuration, logs / "UBT.log", plan)
            save(run / "resource-plan.json", plan)
            save(run / "command.json", argv)
            path = run / "build.log"
            with path.open("wb") as stream:
                process = subprocess.Popen(argv, stdout=stream, stderr=subprocess.STDOUT,
                                           start_new_session=sys.platform == "darwin",
                                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                code = build_watch.supervise(job, plan, path, process, budget, args.timeout)
            finish(run, "PASS" if code == 0 else "FAIL", build_exit=code)
        except BaseException:
            finish(run, "FAIL")
            raise
        finally:
            budget.close()
    print(json.dumps(dict(run=str(run), job=job.row)))
    return int(code != 0)


def parser():
    cli = argparse.ArgumentParser(prog="ueagent resources", description=__doc__)
    sub = cli.add_subparsers(dest="op", required=True)
    for name in ("plan", "build"):
        cmd = sub.add_parser(name, help="Preview only" if name == "plan" else "Build one named UBT target")
        cmd.add_argument("project", type=Path)
        cmd.add_argument("--engine", type=Path)
        cmd.add_argument("--target", action="append", required=True)
        cmd.add_argument("--configuration", choices=("Development", "Shipping", "DebugGame"), default="Development")
        cmd.add_argument("--peak-gib", type=int, default=2)
        cmd.add_argument("--fresh", action="store_true", help="Treat this workspace as newly isolated")
        if name == "plan":
            cmd.add_argument("--rebuild", action="store_true", help="Model a cold rebuild without cleaning")
            cmd.add_argument("--purpose", choices=("source", "learn", "feature", "ab"), default="source")
            cmd.add_argument("--evidence", type=Path, help="Existing trace or executable for review")
        else:
            cmd.add_argument("--timeout", type=int, default=1800)
        build_policy.options(cmd, direct=True)
    sub.add_parser("status", help="Read live tasks and unresolved incidents")
    sub.add_parser("history", help="Summarize the most recent 100 tasks")
    sub.add_parser("hold", help="Persist a reported freeze without starting UE")
    ack = sub.add_parser("acknowledge", help="Resolve one incident without rerunning it")
    ack.add_argument("id")
    ack.add_argument("--approved", action="store_true", required=True)
    wrap = sub.add_parser("wrap", help="Coordinate a trusted external non-build workflow")
    wrap.add_argument("--kind", choices=("shader", "cook", "gauntlet", "pie", "obs", "render", "insights"), required=True)
    wrap.add_argument("command", nargs=argparse.REMAINDER)
    return cli


def main(argv):
    args = parser().parse_args(argv)
    try:
        if args.op in ("plan", "build"):
            args.project = args.project.resolve(strict=True)
            if args.project.suffix.lower() != ".uproject" or not args.project.is_file():
                raise ValueError("Expected a .uproject")
            if len(args.target) != len(set(args.target)):
                raise ValueError("Duplicate target")
            if args.op == "build" and args.timeout <= 0:
                raise ValueError("Timeout must be positive")
            targets = dict.fromkeys(args.target, args.configuration)
            plan = build_policy.plan(args.project, args.engine, args, "build", targets)
            if args.op == "plan":
                candidate = bool(args.evidence and args.evidence.is_file())
                plan.update(purpose=args.purpose, evidence_candidate=candidate,
                            recommendation="review matching evidence before building"
                            if candidate and args.purpose in ("feature", "learn") else
                            "verify source, content, engine and configuration before reuse")
            if args.op == "plan" or args.dry_run:
                return preview(plan)
            from . import build_retry
            return build_retry.run(args, plan, lambda current: compile_one(args, current))
        if args.op == "status":
            result = jobs.status()
        elif args.op == "history":
            with jobs.database() as db:
                recent = jobs.rows(db, False)
            result = dict(tasks=recent, durations=[round(r["updated"] - r["started"], 2)
                           for r in recent if r["state"] in ("completed", "failed")])
        elif args.op == "hold":
            result = jobs.report_freeze()
        elif args.op == "acknowledge":
            result = jobs.acknowledge(args.id, args.approved)
        else:
            command = args.command[1:] if args.command[:1] == ["--"] else args.command
            if not command:
                raise ValueError("Expected an external executable and arguments")
            if Path(command[0]).stem.lower() in ("build", "runuat", "unrealbuildtool", "automationtool", "ueagent"):
                raise ValueError("Use the managed build command instead of wrapping a build")
            with jobs.Job(args.kind) as job:
                process = subprocess.Popen(command)
                job.running(process)
                job.update(exit=process.wait())
            result = job.row
        print(json.dumps(result, ensure_ascii=False))
        return int(bool(result.get("exit")))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "ERROR", "error": str(error)}))
        return 1
