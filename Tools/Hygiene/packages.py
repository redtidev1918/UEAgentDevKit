"""Build an isolated Shipping stage and promote an explicitly accepted candidate."""

from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import sys
import uuid

from Tools.environment import inspect, read_json
from Tools.Hygiene.audit import digest
from Tools.Hygiene.lifecycle import begin, finish, save
from Tools.Hygiene.recovery import ART, guarded, locked
from Tools.Hygiene.storage import VolumeBudget, policy, build_logs


@contextmanager
def exclusive(path):
    if os.name != "nt":
        import fcntl

        with guarded(path).open("a+b") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield
        return

    import msvcrt

    with guarded(path).open("a+b") as handle:
        handle.seek(0)
        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            yield
        finally:
            handle.seek(0)
            msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)


def inventory(root):
    result = {}
    def visit(folder):
        for item in guarded(folder).iterdir():
            guarded(item)
            if item.is_dir():
                visit(item)
            elif item.is_file():
                result[item.relative_to(root).as_posix()] = digest(item)
            else:
                raise ValueError(f"Unexpected stage entry {item}")
    visit(root)
    return result


def mac_launcher(stage, project_name):
    candidates = []
    for app in sorted((stage / "Mac").glob("*.app")):
        contents = guarded(app / "Contents")
        plist = guarded(contents / "Info.plist")
        if not plist.is_file():
            continue
        with plist.open("rb") as stream:
            executable = plistlib.load(stream).get("CFBundleExecutable")
        if not isinstance(executable, str) or Path(executable).name != executable:
            continue
        launcher = guarded(contents / "MacOS" / executable)
        if launcher.is_file() and os.access(launcher, os.X_OK):
            if app.stem == project_name:
                return launcher
            candidates.append(launcher)
    if len(candidates) != 1:
        raise ValueError("Expected one runnable project app bundle in the Mac stage")
    return candidates[0]


def build(project, root, args, history):
    from . import build_policy, jobs
    plan = build_policy.package_plan(args)
    build_policy.require(plan)
    with jobs.Job("package", project, plan) as job:
        return _build(project, root, args, history, job, plan)


def _build(project, root, args, history, job, plan):
    from .build_policy import uba_args
    from .build_watch import supervise
    from Tools.Hygiene.lfs import require_assets

    require_assets(project)
    env = inspect(project, args.engine)
    if env["version"] != plan["host"]["version"]:
        raise ValueError("Engine changed after planning")
    if env["editors"]:
        raise ValueError("Close active editors before a Shipping build")
    key = uuid.uuid4().hex
    run = guarded(root / key)
    stage = run / "stage"
    mac = sys.platform == "darwin"
    argv = [*(["/bin/bash"] if mac else []), env["paths"]["uat"], "BuildCookRun",
            f"-project={project}", "-platform=Mac" if mac else "-platform=Win64",
            "-clientconfig=Shipping", "-build", "-cook", "-stage", "-pak", "-package",
            "-unattended", f"-stagingdirectory={stage}"]
    argv.extend(uba_args(plan, sys.platform, env["version"], via_uat=True))
    if mac:
        cache = root.parent.parent
        zen = Path(os.environ.get("UE-ZenDataPath", cache / "ZenData")).resolve()
        ddc = Path(os.environ.get("UE-LocalDataCachePath", cache / "DDC")).resolve()
        if any('"' in str(path) for path in (zen, ddc)):
            raise ValueError("Unsupported quote in the Mac cache path")
        # UAT strips trailing quotes from AdditionalCookerOptions.
        argv.extend(["-clientarchitecture=arm64",
                     f'-AdditionalCookerOptions=-ZenDataPath="{zen}" -LocalDataCachePath="{ddc}" -stdout'])
    elif any(re.search(r'[&|<>^%!"\r\n]', arg) for arg in argv):
        raise ValueError("Unsupported Windows batch path character")
    if args.peak_gib is None:
        args.peak_gib = policy(project)["packagePeakGiB"]
    if args.peak_gib <= 0:
        raise ValueError("Supply a positive estimated peak size")
    if mac:
        zen.mkdir(parents=True, exist_ok=True)
        ddc.mkdir(parents=True, exist_ok=True)
    monitor = VolumeBudget(project, root, *([Path(env["engine"]), zen, ddc] if mac else []))
    monitor.check(args.peak_gib * 1024**3)
    run.mkdir()
    save(run / "resource-plan.json", plan)
    options = {"engine": env["engine"], "argv": argv, "resource_job": job.row["id"]}
    if mac:
        options.update(zen=str(zen), ddc=str(ddc))
    begin(run, project, "shipping-candidate", options)
    history["candidate"] = key
    save(root / "history.json", history)
    try:
        monitor.acquire()
        monitor.check(args.peak_gib * 1024**3)
        logs = build_logs(run, Path(env["engine"]) / "Engine")
        native_env = dict(os.environ, uebp_LogFolder=str(logs), uebp_FinalLogFolder=str(logs))
        if mac:
            native_env.update({"UE-ZenDataPath": str(zen), "UE-LocalDataCachePath": str(ddc)})
        with (run / "build.log").open("wb") as log:
            process = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT,
                                       env=native_env, start_new_session=mac,
                                       creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            code = supervise(job, plan, run / "build.log", process, monitor, args.timeout)
        if code:
            raise ValueError(f"UAT exited {code}, inspect {run}")
        if mac:
            launcher = mac_launcher(stage, project.stem)
        elif not (stage / "Windows" / (project.stem + ".exe")).is_file():
            raise ValueError("Expected the project launcher in the Windows stage")
        manifest = inventory(stage)
        save(run / "files.json", manifest)
        save(run / "verbose-logs.json", {"build.log": digest(run / "build.log"), **{
            "native-logs/" + name: sha for name, sha in inventory(logs).items()
            if Path(name).suffix.lower() in {".log", ".json", ".txt"}
        }})
        finish(run, "READY", storage=monitor.measurements())
    except (Exception, KeyboardInterrupt) as exc:
        finish(run, "FAIL", detail=str(exc), storage=monitor.measurements())
        raise
    finally:
        monitor.close()
    result = {"candidate": key, "stage": str(stage), "resource_job": job.row["id"]}
    if mac:
        result["launcher"] = str(launcher)
    return result


def retire(root, key):
    if not re.fullmatch("[0-9a-f]{32}", key):
        raise ValueError("Invalid package identity")
    run = guarded(root / key)
    stage = guarded(run / "stage")
    if (run / ".keep").exists():
        return "retained: explicitly protected"
    meta = read_json(guarded(run / "lifecycle.json"))
    if meta["kind"] != "shipping-candidate" or meta["state"] != "READY" or meta["dirty"] is not False or not meta["head"]:
        return "retained: rebuild inputs need review"
    manifest = read_json(guarded(run / "files.json"))
    actual = inventory(stage) if stage.exists() else {}
    if any(manifest.get(name) != sha for name, sha in actual.items()):
        return "retained: contents changed"
    if sys.platform == "darwin" and stage.exists():
        from Tools.Hygiene.recovery import check_git_protection, check_idle

        for name in actual:
            check_git_protection(guarded(stage / name))

        def check_open(folder):
            opened = subprocess.run(["/usr/sbin/lsof", "-t", "+D", str(folder)],
                                    capture_output=True, text=True, timeout=60)
            if opened.stdout or opened.stderr or opened.returncode != 1:
                raise ValueError("Potential active package process or open file")

        check_idle(run)
        check_open(stage)
        staged = guarded(run / (".retiring-" + uuid.uuid4().hex))
        stage.rename(staged)
        try:
            check_open(staged)
            if inventory(staged) != actual:
                raise ValueError("Package changed during retirement")
        except (OSError, ValueError, subprocess.SubprocessError):
            # Preserve the quarantined copy if another process recreated stage.
            if not stage.exists() and not stage.is_symlink():
                staged.rename(stage)
            raise
        shutil.rmtree(staged)
        actual = {}
    # Acquire the executables first. A running game prevents exclusive access.
    from contextlib import ExitStack
    with ExitStack() as stack:
        held = {}
        for name in actual:
            if Path(name).suffix.lower() == ".exe":
                held[name] = stack.enter_context(locked(guarded(stage / name)))
        for name, sha in actual.items():
            if name not in held:
                with locked(guarded(stage / name)) as (stream, remove):
                    if hashlib.file_digest(stream, "sha256").hexdigest() != sha:
                        raise ValueError("Package changed during retirement")
                    remove()
        for name, (stream, remove) in held.items():
            if hashlib.file_digest(stream, "sha256").hexdigest() != actual[name]:
                raise ValueError("Executable changed during retirement")
            remove()
    for folder, _, _ in os.walk(stage, topdown=False):
        guarded(folder).rmdir()
    log_record = guarded(run / "verbose-logs.json")
    if log_record.is_file():
        for name, sha in read_json(log_record).items():
            path = guarded(run / name)
            if not (path == run / "build.log" or path.is_relative_to(run / "native-logs")):
                raise ValueError("Invalid owned log path")
            if path.is_file():
                with locked(path) as (stream, remove):
                    if hashlib.file_digest(stream, "sha256").hexdigest() == sha:
                        remove()
    return "retired"


def manage(args):
    project = args.project.resolve(strict=True)
    if project.suffix.lower() != ".uproject":
        raise ValueError("Select an existing .uproject")
    identity = hashlib.sha256(os.path.normcase(str(project)).encode()).hexdigest()[:24]
    root = guarded(ART / "Builds" / identity)
    root.mkdir(parents=True, exist_ok=True)
    with exclusive(root / "lock"):
        path = guarded(root / "history.json")
        history = read_json(path) if path.exists() else {"project": str(project), "accepted": [], "current": None, "candidate": None}
        if Path(history["project"]) != project:
            raise ValueError("Project identity mismatch")
        if args.action == "package-status":
            return dict(history, root=str(root))
        if args.action == "package-build":
            if history["candidate"]:
                raise ValueError("Accept or reject the existing candidate first")
            return build(project, root, args, history)
        key = args.candidate
        if not re.fullmatch("[0-9a-f]{32}", key) or history["candidate"] != key:
            raise ValueError("Expected the pending candidate ID")
        run = guarded(root / key)
        if args.action == "package-reject":
            history["candidate"] = None
            history.setdefault("rejected", []).append(key)
        else:
            if read_json(guarded(run / "lifecycle.json")).get("state") != "READY":
                raise ValueError("Only a successfully staged candidate can be accepted")
            evidence = read_json(args.evidence)
            if evidence.get("candidate") != key or evidence.get("status") != "PASS" or not str(evidence.get("check") or "").strip():
                raise ValueError("Acceptance JSON requires this candidate ID, status PASS and a check description")
            if inventory(guarded(run / "stage")) != read_json(guarded(run / "files.json")):
                raise ValueError("Stage changed since UAT completed")
            save(run / "acceptance.json", evidence)
            history["accepted"].append({"id": key, "pinned": args.pin or evidence.get("rebuildVerified") is not True})
            history.update(current=key, candidate=None)
        save(path, history)
        settings = policy(project)
        if not settings["autoPruneOwnedScratch"]:
            return history
        keep = settings["keepPlayablePackages"]
        for entry in history["accepted"][:-keep]:
            if not entry["pinned"] and entry.get("retention") != "retired":
                try:
                    entry["retention"] = retire(root, entry["id"])
                except (OSError, ValueError, subprocess.SubprocessError) as exc:
                    entry["retention"] = f"deferred: {exc}"
                save(path, history)
        return history
