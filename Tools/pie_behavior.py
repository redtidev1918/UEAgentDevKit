"""Drive one Monolith PIE capture in an explicitly selected isolated test project."""
import argparse
import asyncio
from datetime import timedelta
import json
import math
from pathlib import Path
import subprocess
import sys
import time
import uuid

from mcp import ClientSession
from mcp_readback import call, http_transport

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from Tools.Hygiene.recovery import ART
SAMPLE = """import unreal, json
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pawn = unreal.GameplayStatics.get_player_pawn(world, 0) if world else None
print(json.dumps(dict(
    project=unreal.Paths.convert_relative_path_to_full(unreal.Paths.get_project_file_path()),
    engine_frame=unreal.SystemLibrary.get_frame_count(),
    world=world.get_path_name() if world else None,
    actor=pawn.get_path_name() if pawn else None,
    actor_class=pawn.get_class().get_path_name() if pawn else None,
    cm=list(pawn.get_actor_location().to_tuple()) if pawn else None,
    seconds=unreal.GameplayStatics.get_time_seconds(world) if world else None,
    paused=unreal.GameplayStatics.is_game_paused(world) if world else None)))"""


def write(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


async def drive(session, project, folder, profile, result, bindings):
    async def action(name, **params):
        return await call(session, "editor_query", {"action":name, "params":params})

    async def python(code):
        reply = await action("run_python", command=code, unattended=True)
        if not reply["ok"]:
            raise ValueError(str(reply["output"]))
        return [entry["output"] for entry in reply["output"]]

    async def sample(label):
        state = json.loads((await python(SAMPLE))[-1])
        if Path(state["project"]).resolve() != project:
            raise ValueError("MCP target project changed")
        state["screenshots_present"] = sorted(p.name for p in (folder / "frames").glob("*.png"))
        with (folder / "events.jsonl").open("a", encoding="utf-8") as log:
            log.write(json.dumps(dict(label=label, monotonic=time.monotonic(), **state)) + "\n")
        return state

    if (await sample("preflight"))["world"]:
        raise ValueError("Target already has a play world")
    if bindings is not None:
        if not project.is_relative_to(ART / "Labs"):
            raise ValueError("Fixture edits are limited to generated labs under Artifacts/Labs")
        fixture = (ROOT / "Tools/TestHost/MovementFixture.py").read_text(encoding="utf-8")
        output = await python(f"bindings_enabled = {bindings == 'on'}\n" + fixture)
        write(folder / "blueprint.json", dict(bindings=bindings, output=output))
    clip = await action("capture_pie_movement_clip", map=profile["map"], duration=profile["duration"],
                        capture_interval=profile["capture_interval"], output_path=str(folder / "frames"),
                        marker=folder.name, discard_first_frames=1)
    sid = clip["session_id"]
    finished = False
    try:
        deadline = time.monotonic() + profile["ready_timeout"]
        while True:
            if time.monotonic() >= deadline:
                raise TimeoutError("PIE pawn readiness deadline")
            before = await sample("wait-until-pawn")
            if before["actor"] and "UEDPIE_" in before["world"]:
                break
            await asyncio.sleep(.1)
        if bindings and before["actor_class"] != "/Game/DevKitMovement/BP_InputPawn.BP_InputPawn_C":
            raise ValueError("Map did not spawn the fixture pawn")
        for paused in (True, False):
            await python(f"unreal.GameplayStatics.set_game_paused(world, {paused})")
            if (await sample("pause" if paused else "resume"))["paused"] != paused:
                raise ValueError("Pause state did not change")
        steps = profile.get("steps")
        if steps is None:
            steps = [{"op":"down","key":profile["key"]}, {"op":"wait","seconds":profile["hold_seconds"]},
                     {"op":"up","key":profile["key"]}]
        for step in steps:
            op = step["op"]
            if op in ("down","up"):
                await action("pie_inject_key", key=step["key"], event="pressed" if op == "down" else "released")
                await sample(f"key-{op}-{step['key']}")
            elif op == "axis":
                await action("pie_inject_key", key=step["key"], event="axis", axis_value=step["value"])
                await sample(f"axis-{step['key']}-{step['value']}")
            elif op == "wait":
                if not 0 <= step["seconds"] < profile["duration"]:
                    raise ValueError("Wait exceeds capture duration")
                await asyncio.sleep(step["seconds"])
            elif op in ("sample","marker"):
                await sample(op + "-" + step["label"])
            else:
                raise ValueError("Unknown input operation: " + str(op))
        after = await sample("after-input")
        if before["actor"] != after["actor"] or not after["cm"]:
            raise ValueError("Sampled pawn identity changed")
        result["displacement_cm"] = math.dist(before["cm"], after["cm"])
        deadline = time.monotonic() + profile["duration"] + 15
        while time.monotonic() < deadline:
            await sample("capture-progress")
            report = await action("poll_pie_smoke", session_id=sid)
            if report["status"] != "running":
                break
            await asyncio.sleep(.25)
        else:
            raise TimeoutError("Capture completion deadline")
        write(folder / "capture.json", report)
        finished = report["status"] == "complete"
        files = sorted((folder / "frames").glob("*.png"))
        if not finished or not report.get("ok") or not report.get("capture_validity", {}).get("captured_ok") or not files:
            raise ValueError("Missing valid rendered frames; see capture.json")
        result.update(frames=len(files), status="PASS" if result["displacement_cm"] >= profile["min_cm"] else "FAIL")
    finally:
        if not finished:
            await action("stop_pie_smoke", session_id=sid)
        for _ in range(40):
            if not (await sample("teardown"))["world"]:
                break
            await asyncio.sleep(.1)
        else:
            raise ValueError("Owned PIE world still present after teardown")


async def run(args):
    folder = ART / "Runs" / ("pie-" + uuid.uuid4().hex)
    folder.mkdir(parents=True)
    print(folder, flush=True)
    project = args.project.resolve(strict=True)
    sys.path.insert(0,str(ROOT))
    from Tools.Hygiene.lifecycle import begin, finish, budget
    begin(folder,project,"pie",{"argv":sys.argv[1:]})
    profile = json.loads(args.profile.read_text(encoding="utf-8-sig"))
    profile.update({k:v for k,v in vars(args).items() if k in ("min_cm","ready_timeout") and v is not None})
    write(folder / "manifest.json", dict(project=str(project), profile=profile, args=sys.argv[1:]))
    result = dict(status="ERROR", input_path="APlayerController::InputKey", scope="rendered PIE")
    editor_log = project.parent / "Saved/Logs" / (project.stem + ".log")
    log_start = None
    try:
        if not (0 < profile["duration"] <= 120 and
                ("steps" in profile or 0 < profile["hold_seconds"] < profile["duration"])
                and 0 < profile["capture_interval"] <= profile["duration"]
                and 0 <= profile["ready_timeout"] <= 120 and math.isfinite(profile["min_cm"])
                and profile["min_cm"] > 0):
            raise ValueError("Invalid scenario timing or movement threshold")
        budget(folder,256*1024**2)
        command = [sys.executable, "-X","utf8", str(ROOT / "Tools/connect_editor.py"), "--project",
                   str(project), "--capability","animgraph","--client","codex","--no-register"]
        if args.engine:
            command.extend(["--engine", str(args.engine)])
        proc = subprocess.run(command,capture_output=True,timeout=360)
        link = json.loads(proc.stdout)
        write(folder / "connection.json", link)
        if proc.returncode or not link.get("identity", {}).get("verified") or link["provider"] != "monolith":
            raise ValueError("Monolith connection failed")
        log_start = editor_log.stat()
        async with http_transport(link["endpoint"]) as streams, ClientSession(
            *streams[:2], read_timeout_seconds=timedelta(seconds=30)
        ) as session:
            await session.initialize()
            await drive(session, project, folder, profile, result, args.fixture_bindings)
    except Exception as error:
        while isinstance(error, BaseExceptionGroup):
            error = error.exceptions[0]
        result.update(status="TIMEOUT" if isinstance(error, TimeoutError) else "ERROR", detail=str(error))
    if log_start is not None:
        try:
            with editor_log.open("rb") as log:
                current = editor_log.stat()
                if current.st_ino != log_start.st_ino or current.st_size < log_start.st_size:
                    raise ValueError("Editor log rotated during PIE")
                log.seek(log_start.st_size)
                (folder / "editor.log").write_bytes(log.read(current.st_size - log_start.st_size))
                result["log_offset"] = log_start.st_size
        except (OSError, ValueError) as error:
            result.update(status="ERROR", log_error=str(error))
    write(folder / "result.json", result)
    (folder / "report.md").write_text(f"# {folder.name}\n\n{result['status']} · {result['scope']}\n\n"
        + json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result))
    finish(folder,result["status"],manifest="manifest.json",report="report.md")
    return int(result["status"] != "PASS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True, help="Dedicated lab project; may launch an editor and load a map")
    parser.add_argument("--engine", type=Path, help="Explicit Unreal Engine root")
    parser.add_argument("--profile", type=Path, default=ROOT / "Tools/TestHost/PIEMovement.json")
    parser.add_argument("--min-cm", type=float)
    parser.add_argument("--ready-timeout", type=float)
    parser.add_argument("--fixture-bindings", choices=("on","off"), help="Set and compile the generated lab pawn's movement binding")
    sys.exit(asyncio.run(run(parser.parse_args())))
