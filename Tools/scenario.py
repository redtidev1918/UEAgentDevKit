"""Start rendered PIE, run a project scenario and collect synchronized gameplay evidence."""

import argparse
import asyncio
from datetime import timedelta
import os
import signal
import hashlib
import json
import math
import operator
from pathlib import Path
import subprocess
import sys
import time
from urllib.parse import urlsplit
import uuid

from mcp import ClientSession
from mcp_readback import call, http_transport

from pie_behavior import SAMPLE
from record import collect_recording, start_recording
from Tools.Hygiene.lifecycle import begin, finish, save
from Tools.Hygiene.recovery import ART


COMPARE = {"eq": operator.eq, "gte": operator.ge, "lte": operator.le}
MOUSE_AXES = {"MouseX", "MouseY", "MouseWheelAxis"}
MOUSE_AXIS_LIMIT = 1000


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def validate_endpoint(endpoint):
    parsed = urlsplit(endpoint)
    if parsed.scheme not in ("http", "https") or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("--endpoint must be a loopback http(s) URL")
    return endpoint


def load_profile(path, allow_probe, *, check_assertions=True, require_recording=None):
    profile = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(profile, dict) or profile.get("version") != 1:
        raise ValueError("Expected a version 1 scenario")
    for flag in ("allow_silence", "video", "audio", "evidence"):
        if flag in profile and type(profile[flag]) is not bool:
            raise ValueError(f"{flag} must be a boolean")
    if require_recording is None:
        require_recording = profile.get("video", True) or profile.get("audio", True)
    seconds = profile.get("seconds")
    ready = profile.setdefault("ready_timeout", 45)
    fps = profile.get("min_fps")
    if not (number(ready) and 0 < ready <= 120 and (fps is None or number(fps) and 0 < fps <= 30)):
        raise ValueError("Invalid capture duration, readiness timeout or minimum frame rate")
    if require_recording or seconds is not None:
        if not (number(seconds) and 0 < seconds <= 120):
            raise ValueError("Invalid capture duration, readiness timeout or minimum frame rate")
    level = profile.get("map")
    if level is not None and (not isinstance(level, str) or not level.startswith("/Game/")):
        raise ValueError("Use a /Game/ asset path for the map")
    probe = None
    if "probe" in profile:
        relative = Path(profile["probe"])
        candidate = (path.parent / relative).resolve()
        if not allow_probe or relative.is_absolute() or not candidate.is_relative_to(path.parent.resolve()):
            raise ValueError("A script beside the scenario requires --allow-project-probe")
        probe = candidate.read_text(encoding="utf-8-sig")
    steps = profile.get("steps")
    assertions = profile.get("assertions", [] if not check_assertions else None)
    if not isinstance(steps, list) or not steps:
        raise ValueError("Provide input steps and at least one assertion")
    if check_assertions and (not isinstance(assertions, list) or not assertions):
        raise ValueError("Provide input steps and at least one assertion")
    if not isinstance(assertions, list):
        raise ValueError("assertions must be a list")
    names, held, wait = {"before", "after"}, set(), 0.0
    for step in steps:
        op = step["op"]
        if op in ("down", "up", "axis"):
            key = step["key"]
            if not isinstance(key, str) or not key.strip():
                raise ValueError("The input key must be named")
            if op == "axis":
                # Mouse axes are raw per-frame counts; other analog keys are normalised to [-1, 1].
                limit = MOUSE_AXIS_LIMIT if key in MOUSE_AXES else 1
                if not number(step["value"]) or not -limit <= step["value"] <= limit:
                    raise ValueError(f"Axis values for {key} must be within [-{limit}, {limit}]")
                hold = step.get("hold_seconds", 0)
                if not number(hold) or not 0 <= hold <= 60:
                    raise ValueError("hold_seconds must be within [0, 60]")
                wait += hold
            elif (key in held) != (op == "up"):
                raise ValueError("Unmatched input step for " + key)
            elif op == "down":
                held.add(key)
            else:
                held.remove(key)
        elif op == "wait" and number(step["seconds"]) and step["seconds"] >= 0:
            wait += step["seconds"]
        elif op == "sample" and isinstance(step["label"], str) and step["label"] and step["label"] not in names:
            names.add(step["label"])
        else:
            raise ValueError("Unknown or invalid scenario step: " + str(step))
    if held or (require_recording and wait >= seconds):
        raise ValueError("Release every pressed key and leave time for assertions within the recording")
    for assertion in assertions:
        value = assertion["value"]
        if assertion.get("sample", "after") not in names or assertion.get("op") not in COMPARE:
            raise ValueError("Unknown scenario assertion sample or operator")
        if not isinstance(assertion["field"], str) or not assertion["field"]:
            raise ValueError("Name the field to assert")
        if assertion["op"] != "eq" and not number(value):
            raise ValueError("Ordered assertions require finite numbers")
    return profile, probe


def evaluate(assertions, states):
    checks = []
    for rule in assertions:
        state = states[rule.get("sample", "after")]
        field = rule["field"]
        present = field in state
        actual = state.get(field)
        passed = (present and (rule["op"] == "eq" or number(actual))
                  and COMPARE[rule["op"]](actual, rule["value"]))
        checks.append(dict(rule, actual=actual, present=present, passed=passed))
    return checks


def connect_monolith(project, folder, local_ddc, save_connection=True):
    cmd = [sys.executable, "-X", "utf8", str(Path(__file__).with_name("connect_editor.py")),
           str(project), "--provider", "monolith", "--capability", "editor", "--no-register", "--auto-enable"]
    if local_ddc:
        cmd.extend(("--local-ddc", str(local_ddc)))
    launched = subprocess.run(cmd, capture_output=True, encoding="utf8", timeout=400)
    link = json.loads(launched.stdout)
    if save_connection:
        save(folder / "connection.json", link)
    if launched.returncode or link.get("provider") != "monolith" or not link.get("identity", {}).get("verified"):
        raise ValueError("Monolith connection failed; inspect connection.json")
    return link


def close_editor(pid, timeout=30):
    """Ask an editor this run cold-started to exit, then force it if it does not.

    A running editor (the user's session) is never launched here, so it is never closed.
    """
    if sys.platform == "darwin":
        import psutil

        try:
            editor = psutil.Process(pid)
            if Path(editor.exe()).name != "UnrealEditor":
                return {"pid": pid, "closed": "identity-changed"}
            editor.send_signal(signal.SIGTERM)
            try:
                editor.wait(timeout)
            except psutil.TimeoutExpired:
                editor.kill()
                editor.wait(10)
                return {"pid": pid, "closed": "forced"}
        except psutil.NoSuchProcess:
            pass
        return {"pid": pid, "closed": "requested"}
    subprocess.run(["taskkill", "/PID", str(pid)], capture_output=True)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        probe = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, encoding="utf8")
        if str(pid) not in probe.stdout:
            return {"pid": pid, "closed": "requested"}
        time.sleep(1)
    subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)
    return {"pid": pid, "closed": "forced"}


def summarize_result(result):
    summary = {"status": result["status"]}
    if "options" in result:
        summary["options"] = result["options"]
    if "assertions" in result:
        checks = result["assertions"]
        failed = [c for c in checks if not c.get("passed")]
        summary["assertions"] = {"passed": len(checks) - len(failed), "total": len(checks)}
        if failed:
            summary["failed_assertions"] = failed
    if "recording" in result:
        rec = result["recording"]
        rec_summary = {"status": rec.get("status")}
        for key in ("video", "audio", "seconds", "source_fps", "rms", "detail"):
            if key in rec:
                rec_summary[key] = rec[key]
        summary["recording"] = rec_summary
    if "detail" in result:
        summary["detail"] = result["detail"]
    if "editor" in result:
        summary["editor"] = result["editor"]
    return summary


async def play(session, project, profile, probe, run, ffmpeg, result, *,
               video=True, audio=True, run_assertions=True, keep_raw_frames=True):
    record_media = video or audio

    async def action(name, **params):
        return await call(session, "editor_query", {"action": name, "params": params})

    async def python(command):
        response = await action("run_python", command=f"exec({command!r}, {{}})", unattended=True)
        if not response["ok"]:
            raise ValueError(str(response.get("output")))
        return json.loads(response["output"][-1]["output"])

    async def sample(label, with_probe=False):
        state = await python(SAMPLE)
        if Path(state["project"]).resolve() != project:
            raise ValueError("MCP target project changed")
        if with_probe:
            if state["actor"] != states["before"]["actor"] or state["world"] != states["before"]["world"]:
                raise ValueError("PIE pawn or world changed during the scenario")
            state["displacement_cm"] = math.dist(states["before"]["cm"], state["cm"])
        elif label == "before":
            state["displacement_cm"] = 0.0
        if (with_probe or label == "before") and probe:
            fields = await python(probe)
            if not isinstance(fields, dict):
                raise ValueError("The project probe must print a JSON object")
            state.update({"probe." + key: value for key, value in fields.items()})
        with (run / "events.jsonl").open("a", encoding="utf8") as stream:
            stream.write(json.dumps(dict(label=label, monotonic=time.monotonic(), **state)) + "\n")
        return state

    async def inject(key, event, **params):
        reply = await action("pie_inject_key", key=key, event=event, **params)
        # InputKey may return handled=false while updating PlayerInput's key state.
        if reply.get("ok") is False:
            raise ValueError("Input injection failed: " + str(reply))

    if (await sample("preflight"))["world"]:
        raise ValueError("Target already has a PIE world")
    if profile.get("map"):
        await action("load_level", path=profile["map"], dirty_policy="refuse")
    if not (await action("start_pie"))["started"]:
        raise ValueError("Scenario did not start a new PIE session")
    states, held, axes = {}, set(), set()
    capture_id = str(time.time_ns())
    try:
        async with asyncio.timeout(profile["ready_timeout"]):
            while True:
                state = await sample("waiting")
                if state["actor"] and state["world"] and "UEDPIE_" in state["world"]:
                    break
                await asyncio.sleep(.2)
        capture_started = None
        if record_media:
            await start_recording(action, project, run, profile["seconds"], capture_id, video=video, audio=audio)
            capture_started = time.monotonic()
        try:
            states["before"] = await sample("before")
            for step in profile["steps"]:
                op = step["op"]
                if record_media and (run / "capture.json").exists():
                    raise ValueError("Recording completed before the input sequence")
                if op == "wait":
                    await asyncio.sleep(step["seconds"])
                elif op == "sample":
                    states[step["label"]] = await sample(step["label"], with_probe=True)
                elif op == "axis":
                    axes.add(step["key"])
                    hold = step.get("hold_seconds", 0)
                    await inject(step["key"], "axis", axis_value=step["value"], hold_seconds=hold)
                    if hold:
                        await asyncio.sleep(hold)
                else:
                    key = step["key"]
                    if op == "down":
                        held.add(key)
                    await inject(key, "pressed" if op == "down" else "released")
                    if op == "up":
                        held.remove(key)
                with (run / "events.jsonl").open("a", encoding="utf8") as stream:
                    stream.write(json.dumps(dict(step=step, monotonic=time.monotonic())) + "\n")
            states["after"] = await sample("after", with_probe=True)
            if record_media and ((run / "capture.json").exists() or time.monotonic() - capture_started >= profile["seconds"]):
                raise ValueError("Recording completed before the final assertion sample")
            result["assertions"] = evaluate(profile.get("assertions", []), states) if run_assertions else []
        finally:
            try:
                for key in sorted(held):
                    await inject(key, "released")
                for key in sorted(axes):
                    await inject(key, "axis", axis_value=0)
            finally:
                if record_media:
                    result["recording"] = await collect_recording(
                        project, run, profile["seconds"], capture_id, ffmpeg, profile.get("min_fps"),
                        allow_silence=profile.get("allow_silence", False),
                        video=video, audio=audio, keep_raw_frames=keep_raw_frames)
                else:
                    result["recording"] = {"status": "SKIPPED"}
    finally:
        await action("stop_pie")
        async with asyncio.timeout(15):
            while (await sample("teardown"))["world"]:
                await asyncio.sleep(.2)


def resolve_options(args, profile, record_default=False):
    diagnostic = getattr(args, "mode", "development") != "development"
    capture = diagnostic or record_default
    video = False if (args.no_record or args.no_video) else profile.get("video", capture)
    audio = False if (args.no_record or args.no_audio) else profile.get("audio", capture)
    assertions = not args.no_assertions
    evidence = False if args.no_evidence else profile.get("evidence", diagnostic)
    return dict(video=video, audio=audio, assertions=assertions, evidence=evidence)


async def run(args, profile, probe, ffmpeg, options=None):
    if options is None:
        options = resolve_options(args, profile)
    project = args.project.resolve(strict=True)
    folder = ART / "Runs" / ("scenario-" + uuid.uuid4().hex)
    folder.mkdir(parents=True)
    print(folder, flush=True)
    begin(folder, project, "scenario", {"profile": str(args.profile), **options})
    if options["evidence"]:
        save(folder / "scenario.json", profile)
        if probe is not None:
            save(folder / "probe.json", {"sha256": hashlib.sha256(probe.encode("utf8")).hexdigest()})
    result = {"status": "ERROR", "options": options}
    launched_pid = None
    try:
        lock_path = project.parent / "Saved" / "UEAgentScenario.lock"
        lock_path.parent.mkdir(exist_ok=True)
        with lock_path.open("a+b") as lock:
            lock.seek(0)
            try:
                if os.name == "nt":
                    import msvcrt

                    msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError as exc:
                raise ValueError("This project already has an active scenario") from exc
            if args.endpoint:
                endpoint = validate_endpoint(args.endpoint)
            else:
                link = connect_monolith(project, folder, args.local_ddc, save_connection=options["evidence"])
                endpoint = link["endpoint"]
                if link.get("launched") and not args.keep_editor:
                    launched_pid = link["identity"]["pid"]
            async with http_transport(endpoint) as io, ClientSession(
                    *io[:2], read_timeout_seconds=timedelta(seconds=90)) as session:
                identity = await session.initialize()
                if identity.serverInfo.name.lower() != "monolith":
                    raise ValueError("MCP provider identity changed")
                await play(session, project, profile, probe, folder, ffmpeg, result,
                           video=options["video"], audio=options["audio"],
                           run_assertions=options["assertions"], keep_raw_frames=options["evidence"])
        assertions_ok = all(check["passed"] for check in result.get("assertions", []))
        recording_ok = result["recording"]["status"] in ("PASS", "SKIPPED")
        result["status"] = "PASS" if (assertions_ok and recording_ok) else "FAIL"
    except Exception as error:
        while isinstance(error, BaseExceptionGroup):
            error = error.exceptions[0]
        result.update(status="TIMEOUT" if isinstance(error, TimeoutError) else "ERROR",
                      detail=str(error) or type(error).__name__)
    if launched_pid:
        result["editor"] = close_editor(launched_pid)
    save(folder / "result.json", result)
    manifest = None
    if options["evidence"]:
        save(folder / "artifacts.json", {file.relative_to(folder).as_posix(): file.stat().st_size
                                        for file in sorted(folder.rglob("*"))
                                        if file.is_file() and file != folder / "lifecycle.json"})
        manifest = "artifacts.json"
    finish(folder, result["status"], manifest=manifest, report="result.json")
    print(json.dumps(result if args.verbose else summarize_result(result)))
    return int(result["status"] != "PASS")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Existing .uproject")
    parser.add_argument("--profile", type=Path, required=True, help="Version 1 JSON scenario")
    parser.add_argument("--allow-project-probe", action="store_true", help="Run the trusted Python probe named by the scenario")
    parser.add_argument("--local-ddc", type=Path, help="Use an existing filesystem DDC directory on cold launch")
    parser.add_argument("--endpoint", help="Reuse an already-verified loopback Monolith MCP endpoint")
    parser.add_argument("--no-record", action="store_true", help="Skip both video and audio recording")
    parser.add_argument("--mode", choices=("development", "diagnosis", "release"), default="development",
                        help="Development runs assertions only by default. Diagnosis and release request capture and evidence.")
    parser.add_argument("--no-video", action="store_true", help="Skip viewport video recording")
    parser.add_argument("--no-audio", action="store_true", help="Skip master submix audio recording")
    parser.add_argument("--no-assertions", action="store_true", help="Run steps without evaluating assertions")
    parser.add_argument("--no-evidence", action="store_true", help="Skip extra evidence files and discard raw frames after MP4 verification")
    parser.add_argument("--verbose", action="store_true", help="Print full JSON result instead of a concise summary")
    parser.add_argument("--keep-editor", action="store_true", help="Leave an editor this run cold-started open afterwards")
    args = parser.parse_args()
    if args.project.suffix.casefold() != ".uproject" or not args.project.is_file():
        parser.error("Select an existing .uproject")
    if args.local_ddc is not None and not args.local_ddc.is_dir():
        parser.error("--local-ddc must be an existing directory")
    try:
        if args.endpoint:
            validate_endpoint(args.endpoint)
        raw_profile = json.loads(args.profile.read_text(encoding="utf-8-sig"))
        from Tools.Hygiene.storage import policy
        if not isinstance(raw_profile, dict):
            raise ValueError("Expected a version 1 scenario")
        options = resolve_options(args, raw_profile, policy(args.project.resolve())["recordByDefault"])
        require_recording = options["video"] or options["audio"]
        profile, probe = load_profile(
            args.profile, args.allow_project_probe,
            check_assertions=not args.no_assertions, require_recording=require_recording)
        ffmpeg = None
        if options["video"]:
            import imageio_ffmpeg
            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        parser.error("Install ueagentdevkit[media] to record video, or pass --no-video / --no-record")
    except (TypeError, ValueError, KeyError, OSError) as error:
        parser.error(str(error))
    return asyncio.run(run(args, profile, probe, ffmpeg, options))


if __name__ == "__main__":
    sys.exit(main())
