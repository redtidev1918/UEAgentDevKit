"""Build an isolated Win64 Shipping stage and promote an explicitly accepted candidate."""

from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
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


def build(project, root, args, history):
    env = inspect(project, args.engine)
    if env["editors"]:
        raise ValueError("Close active editors before a Shipping build")
    key = uuid.uuid4().hex
    run = guarded(root / key)
    stage = run / "stage"
    argv = [env["paths"]["uat"], "BuildCookRun", f"-project={project}", "-platform=Win64",
            "-clientconfig=Shipping", "-build", "-cook", "-stage", "-pak", "-package",
            "-unattended", f"-stagingdirectory={stage}"]
    if any(re.search(r'[&|<>^%!"\r\n]', arg) for arg in argv):
        raise ValueError("Unsupported Windows batch path character")
    if args.peak_gib is None:
        args.peak_gib = policy(project)["packagePeakGiB"]
    if args.peak_gib <= 0:
        raise ValueError("Supply a positive estimated peak size")
    monitor = VolumeBudget(project, root)
    monitor.check(args.peak_gib * 1024**3)
    run.mkdir()
    begin(run, project, "shipping-candidate", {"engine": env["engine"], "argv": argv})
    history["candidate"] = key
    save(root / "history.json", history)
    try:
        monitor.acquire()
        monitor.check(args.peak_gib * 1024**3)
        logs = build_logs(run, Path(env["engine"]) / "Engine")
        with (run / "build.log").open("wb") as log:
            process = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT,
                                       env=dict(os.environ, uebp_LogFolder=str(logs), uebp_FinalLogFolder=str(logs)))
            try:
                code = monitor.wait(process, args.timeout)
            finally:
                if process.poll() is None:
                    subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], check=True)
        if code:
            raise ValueError(f"UAT exited {code}, inspect {run}")
        if not (stage / "Windows" / (project.stem + ".exe")).is_file():
            raise ValueError("Expected the project launcher in the Windows stage")
        manifest = inventory(stage)
        save(run / "files.json", manifest)
        save(run / "verbose-logs.json", {"build.log": digest(run / "build.log"), **{
            "native-logs/" + name: sha for name, sha in inventory(logs).items()
            if Path(name).suffix.lower() in {".log", ".json", ".txt"}
        }})
        finish(run, "READY", storage=monitor.measurements())
    except Exception as exc:
        finish(run, "FAIL", detail=str(exc), storage=monitor.measurements())
        raise
    finally:
        monitor.close()
    return {"candidate": key, "stage": str(stage)}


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
                except (OSError, ValueError) as exc:
                    entry["retention"] = f"deferred: {exc}"
                save(path, history)
        return history
