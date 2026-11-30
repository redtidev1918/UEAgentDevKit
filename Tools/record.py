"""Record the selected project's live PIE viewport and master mix at wall-clock speed."""
import argparse
import asyncio
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import time

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from mcp_readback import call

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS.parent))
from Tools.Hygiene.lifecycle import begin, budget, finish, save
from Tools.Hygiene.recovery import ART
from Tools.mux import export, inspect_audio


async def start_recording(action, project, run, seconds, capture_id, *, video=True, audio=True):
    if not video and not audio:
        return
    if video:
        size = await action("run_python", command=
            "import unreal, json\nw=unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()\n"
            "assert w is not None, 'Start PIE before recording'\n"
            "print(json.dumps(list(unreal.GameplayStatics.get_player_controller(w, 0).get_viewport_size())))",
            unattended=True)
        width, height = json.loads(size["output"][-1]["output"])
        if min(width, height) <= 0:
            raise ValueError("PIE viewport has no dimensions")
        budget(run, (math.ceil(seconds * 30) + 2) * width * height * 4)
    else:
        budget(run, max(16 * 1024**2, math.ceil(seconds * 48000 * 4 * 2)))
    script = (TOOLS / "Capture/session.py").read_text(encoding="utf8")
    script += f"\nrecord_pie({str(project)!r}, {str(run)!r}, {seconds!r}, {capture_id!r}, video={video!r}, audio={audio!r})"
    reply = await action("run_python", command=script, unattended=True)
    if not reply.get("ok"):
        raise ValueError("Viewport and audio capture could not start: " + str(reply.get("output")))


async def collect_recording(project, run, seconds, capture_id, ffmpeg, min_fps=None, *,
                            allow_silence=False, video=True, audio=True, keep_raw_frames=True):
    if not video and not audio:
        return {"status": "SKIPPED"}
    deadline = time.monotonic() + seconds + 30
    while time.monotonic() < deadline:
        if (run / "capture.json").is_file():
            info = json.loads((run / "capture.json").read_text(encoding="utf8"))
            if info["status"] != "PASS":
                raise ValueError(info["detail"])
            if not audio or (run / "game.wav").is_file():
                break
        await asyncio.sleep(.2)
    else:
        raise TimeoutError("Viewport or WAV export did not complete")
    if video:
        original = project.parent / "Saved/LiveCapture" / capture_id
        raw = run / "copy/Saved/LiveCapture" / capture_id
        raw.parent.mkdir(parents=True)
        shutil.move(str(original), raw)
        result = await asyncio.to_thread(
            export, raw, (run / "game.wav") if audio else None, run / "gameplay.mp4",
            ffmpeg, allow_silence=allow_silence)
        if not keep_raw_frames:
            shutil.rmtree(run / "copy", ignore_errors=True)
    else:
        result = await asyncio.to_thread(
            inspect_audio, run / "game.wav", allow_silence=allow_silence)
    result.update(info)
    if video and min_fps and result["source_fps"] < min_fps:
        result.update(status="FAIL", detail="Source frame rate below the requested minimum. Check editor background throttling.")
    return result


async def capture(args):
    try:
        import imageio_ffmpeg
    except ImportError:
        sys.exit("Recording requires the media extra. Install ueagentdevkit[media] from the same release or checkout.")
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    project = args.project.resolve(strict=True)
    capture_id = str(time.time_ns())
    run = ART / "Runs" / ("recording-" + capture_id)
    run.mkdir(parents=True)
    begin(run, project, "recording", {"seconds": args.seconds})
    print(run, flush=True)
    try:
        cmd = [sys.executable, "-X", "utf8", str(TOOLS / "connect_editor.py"), str(project),
               "--capability", "animgraph", "--no-register"]
        link = json.loads(subprocess.check_output(cmd, timeout=400))
        if link.get("provider") != "monolith" or not link.get("identity", {}).get("verified"):
            raise ValueError("Recording requires the Monolith editor provider and ViewportCapture")
        async with streamablehttp_client(link["endpoint"]) as io, ClientSession(*io[:2]) as session:
            await session.initialize()
            async def action(name, **params):
                return await call(session, "editor_query", {"action": name, "params": params})
            await start_recording(action, project, run, args.seconds, capture_id)
        result = await collect_recording(project, run, args.seconds, capture_id, ffmpeg, args.min_fps)
    except Exception as exc:
        while isinstance(exc, BaseExceptionGroup):
            exc = exc.exceptions[0]
        result = dict(status="ERROR", detail=str(exc))
    save(run / "result.json", result)
    finish(run, result["status"], report="result.json")
    print(json.dumps(result))
    return int(result["status"] != "PASS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--seconds", type=float, default=10)
    parser.add_argument("--min-fps", type=float, help="Fail the run if actual captured frames fall below this rate")
    args = parser.parse_args()
    if not 0 < args.seconds <= 120:
        parser.error("Duration must be in (0, 120] seconds")
    if args.min_fps is not None and not 0 < args.min_fps <= 30:
        parser.error("Minimum frame rate must be in (0, 30]")
    sys.exit(asyncio.run(capture(args)))
