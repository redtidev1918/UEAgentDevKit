"""Start rendered PIE, run a project scenario and collect synchronized gameplay evidence."""

import argparse
import asyncio
from datetime import timedelta
import hashlib
import json
import math
import operator
from pathlib import Path
import subprocess
import sys
import time
import uuid

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from mcp_readback import call

from pie_behavior import SAMPLE
from record import collect_recording, start_recording
from Tools.Hygiene.lifecycle import begin, finish, save
from Tools.Hygiene.recovery import ART


COMPARE = {"eq": operator.eq, "gte": operator.ge, "lte": operator.le}


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def load_profile(path, allow_probe):
    profile = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(profile, dict) or profile.get("version") != 1:
        raise ValueError("Expected a version 1 scenario")
    seconds = profile.get("seconds")
    ready = profile.setdefault("ready_timeout", 45)
    fps = profile.get("min_fps")
    if not (number(seconds) and 0 < seconds <= 120 and number(ready) and 0 < ready <= 120
            and (fps is None or number(fps) and 0 < fps <= 30)):
        raise ValueError("Invalid capture duration, readiness timeout or minimum frame rate")
    level = profile.get("map")
    if level is not None and (not isinstance(level, str) or not level.startswith("/Game/")):
        raise ValueError("Use a /Game/ asset path for the map")
    if type(profile.get("allow_silence", False)) is not bool:
        raise ValueError("allow_silence must be a boolean")
    probe = None
    if "probe" in profile:
        relative = Path(profile["probe"])
        candidate = (path.parent / relative).resolve()
        if not allow_probe or relative.is_absolute() or not candidate.is_relative_to(path.parent.resolve()):
            raise ValueError("A script beside the scenario requires --allow-project-probe")
        probe = candidate.read_text(encoding="utf-8-sig")
    steps, assertions = profile.get("steps"), profile.get("assertions")
    if not isinstance(steps, list) or not steps or not isinstance(assertions, list) or not assertions:
        raise ValueError("Provide input steps and at least one assertion")
    names, held, wait = {"before", "after"}, set(), 0.0
    for step in steps:
        op = step["op"]
        if op in ("down", "up", "axis"):
            key = step["key"]
            if not isinstance(key, str) or not key.strip():
                raise ValueError("The input key must be named")
            if op == "axis":
                if not number(step["value"]) or not -1 <= step["value"] <= 1:
                    raise ValueError("Axis values must be within [-1, 1]")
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
    if held or wait >= seconds:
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


def connect_monolith(project, folder, local_ddc):
    cmd = [sys.executable, "-X", "utf8", str(Path(__file__).with_name("connect_editor.py")),
           str(project), "--provider", "monolith", "--capability", "editor", "--no-register", "--auto-enable"]
    if local_ddc:
        cmd.extend(("--local-ddc", str(local_ddc)))
    launched = subprocess.run(cmd, capture_output=True, encoding="utf8", timeout=400)
    link = json.loads(launched.stdout)
    save(folder / "connection.json", link)
    if launched.returncode or link.get("provider") != "monolith" or not link.get("identity", {}).get("verified"):
        raise ValueError("Monolith connection failed; inspect connection.json")
    return link


async def play(session, project, profile, probe, run, ffmpeg, result):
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
        await start_recording(action, project, run, profile["seconds"], capture_id)
        capture_started = time.monotonic()
        try:
            states["before"] = await sample("before")
            for step in profile["steps"]:
                op = step["op"]
                if (run / "capture.json").exists():
                    raise ValueError("Recording completed before the input sequence")
                if op == "wait":
                    await asyncio.sleep(step["seconds"])
                elif op == "sample":
                    states[step["label"]] = await sample(step["label"], with_probe=True)
                elif op == "axis":
                    axes.add(step["key"])
                    await inject(step["key"], "axis", axis_value=step["value"])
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
            if (run / "capture.json").exists() or time.monotonic() - capture_started >= profile["seconds"]:
                raise ValueError("Recording completed before the final assertion sample")
            result["assertions"] = evaluate(profile["assertions"], states)
        finally:
            try:
                for key in sorted(held):
                    await inject(key, "released")
                for key in sorted(axes):
                    await inject(key, "axis", axis_value=0)
            finally:
                result["recording"] = await collect_recording(
                    project, run, profile["seconds"], capture_id, ffmpeg, profile.get("min_fps"),
                    allow_silence=profile.get("allow_silence", False))
    finally:
        await action("stop_pie")
        async with asyncio.timeout(15):
            while (await sample("teardown"))["world"]:
                await asyncio.sleep(.2)


async def run(args, profile, probe, ffmpeg):
    import msvcrt

    project = args.project.resolve(strict=True)
    folder = ART / "Runs" / ("scenario-" + uuid.uuid4().hex)
    folder.mkdir(parents=True)
    print(folder, flush=True)
    begin(folder, project, "scenario", {"profile": str(args.profile)})
    save(folder / "scenario.json", profile)
    if probe is not None:
        save(folder / "probe.json", {"sha256": hashlib.sha256(probe.encode("utf8")).hexdigest()})
    result = {"status": "ERROR"}
    try:
        lock_path = project.parent / "Saved" / "UEAgentScenario.lock"
        lock_path.parent.mkdir(exist_ok=True)
        with lock_path.open("a+b") as lock:
            lock.seek(0)
            try:
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                raise ValueError("This project already has an active scenario") from exc
            link = connect_monolith(project, folder, args.local_ddc)
            async with streamablehttp_client(link["endpoint"]) as io, ClientSession(
                    *io[:2], read_timeout_seconds=timedelta(seconds=90)) as session:
                identity = await session.initialize()
                if identity.serverInfo.name.lower() != "monolith":
                    raise ValueError("MCP provider identity changed")
                await play(session, project, profile, probe, folder, ffmpeg, result)
        result["status"] = "PASS" if (all(check["passed"] for check in result["assertions"])
                                     and result["recording"]["status"] == "PASS") else "FAIL"
    except Exception as error:
        while isinstance(error, BaseExceptionGroup):
            error = error.exceptions[0]
        result.update(status="TIMEOUT" if isinstance(error, TimeoutError) else "ERROR",
                      detail=str(error) or type(error).__name__)
    save(folder / "result.json", result)
    save(folder / "artifacts.json", {file.relative_to(folder).as_posix(): file.stat().st_size
                                    for file in sorted(folder.rglob("*"))
                                    if file.is_file() and file != folder / "lifecycle.json"})
    finish(folder, result["status"], manifest="artifacts.json", report="result.json")
    print(json.dumps(result))
    return int(result["status"] != "PASS")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Existing .uproject with ViewportCapture built and enabled")
    parser.add_argument("--profile", type=Path, required=True, help="Version 1 JSON scenario")
    parser.add_argument("--allow-project-probe", action="store_true", help="Run the trusted Python probe named by the scenario")
    parser.add_argument("--local-ddc", type=Path, help="Use an existing filesystem DDC directory on cold launch")
    args = parser.parse_args()
    if args.project.suffix.casefold() != ".uproject" or not args.project.is_file():
        parser.error("Select an existing .uproject")
    if args.local_ddc is not None and not args.local_ddc.is_dir():
        parser.error("--local-ddc must be an existing directory")
    try:
        profile, probe = load_profile(args.profile, args.allow_project_probe)
        import imageio_ffmpeg
    except ImportError:
        parser.error("Install ueagentdevkit[media] to record the scenario")
    except (TypeError, ValueError, KeyError, OSError) as error:
        parser.error(str(error))
    return asyncio.run(run(args, profile, probe, imageio_ffmpeg.get_ffmpeg_exe()))


if __name__ == "__main__":
    sys.exit(main())
