"""Record, extract, or compare local video evidence."""
import argparse
from decimal import Decimal, InvalidOperation
from html import escape
import json
from math import isfinite
import os
import re
from pathlib import Path
import subprocess
import sys
import time
import uuid


def compare_frames(ffmpeg, before, after, offsets, dest, info, before_offset=0, after_offset=0):
    panels = (
        "scale=w='max(2,trunc(min(960,540*dar)/2)*2)':"
        "h='max(2,trunc(min(540,960/dar)/2)*2)',setsar=1,"
        "pad=960:540:(ow-iw)/2:(oh-ih)/2,format=rgb24"
    )
    filters = (
        "[0:v:0]trim=end_frame=1,setpts=PTS-STARTPTS,split[left_source][left_panel];"
        "[1:v:0]trim=end_frame=1,setpts=PTS-STARTPTS,split[right_source][right_panel];"
        f"[left_panel]{panels}[left];[right_panel]{panels}[right];"
        "[left][right]hstack=shortest=1[out]"
    )
    frames = []
    info.update(before=str(before), after=str(after), requested_seconds=offsets,
                before_offset=before_offset, after_offset=after_offset, frames=frames)
    for number, offset in enumerate(offsets, 1):
        before_seconds = float(Decimal(str(offset)) + Decimal(str(before_offset)))
        after_seconds = float(Decimal(str(offset)) + Decimal(str(after_offset)))
        name = f"pair-{number:04d}.png"
        left = f"before-{number:04d}.png"
        right = f"after-{number:04d}.png"
        targets = [(left, "[left_source]"), (right, "[right_source]"), (name, "[out]")]
        outputs = []
        for filename, stream in targets:
            outputs.extend(["-map", stream, "-frames:v", "1", "-update", "1", str(dest / filename)])
        result = subprocess.run(
            [ffmpeg, "-v", "error", "-nostdin", "-n", "-filter_complex_threads", "1",
             "-ss", f"{before_seconds:.9f}", "-i", str(before),
             "-ss", f"{after_seconds:.9f}", "-i", str(after), "-filter_complex", filters, *outputs],
            capture_output=True, text=True, errors="replace"
        )
        if result.returncode or any(not (dest / filename).is_file() or not (dest / filename).stat().st_size
                                    for filename, _ in targets):
            detail = result.stderr.strip()
            raise ValueError(f"No frame pair at {offset:g}s in both videos" + (f" ({detail})" if detail else ""))
        frames.append({"video_seconds": offset, "before_seconds": before_seconds,
                       "after_seconds": after_seconds, "before_image": left,
                       "after_image": right, "image": name})

    pairs = "\n".join(
        f'<figure><figcaption>{frame["video_seconds"]:g} s '
        f'(before {frame["before_seconds"]:g} s, after {frame["after_seconds"]:g} s)</figcaption>'
        f'<img loading="lazy" src="{frame["image"]}" alt="Before and after at {frame["video_seconds"]:g} seconds">'
        '</figure>' for frame in frames
    )
    (dest / "index.html").write_text(
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>Video frame comparison</title>'
        '<style>body{font:1rem system-ui;margin:2rem auto;padding:0 1rem;max-width:1200px}'
        'header{display:grid;grid-template-columns:1fr 1fr;gap:1rem;overflow-wrap:anywhere}'
        'figure{margin:1rem 0 2rem}img{display:block;width:100%;height:auto}</style>'
        '<h1>Video frame comparison</h1>'
        f'<header><div><b>Before</b><br>{escape(before.name)}</div>'
        f'<div><b>After</b><br>{escape(after.name)}</div></header>{pairs}</html>',
        encoding="utf-8",
    )
    info["index"] = "index.html"


def comparison_offsets(args, parser):
    interval_options = (args.start, args.end, args.interval)
    if args.seconds:
        if any(value is not None for value in interval_options):
            parser.error("Use --seconds or --start/--end/--interval")
        return args.seconds
    if any(value is None for value in interval_options):
        parser.error("Supply --seconds or all of --start, --end and --interval")
    try:
        start, end, step = map(Decimal, interval_options)
        if not (all(value.is_finite() for value in (start, end, step))
                and 0 <= start <= end and step > 0):
            raise ValueError
        count = (end - start) // step + 1
    except (ArithmeticError, ValueError, InvalidOperation):
        parser.error("Expected finite times with 0 <= start <= end and a positive interval")
    if count > 10_000:
        parser.error("A single comparison can contain up to 10,000 time points")
    return [float(start + step * i) for i in range(int(count))]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    opts = p.add_subparsers(dest="action", required=True)
    inventory = opts.add_parser("windows", help="List visible Unreal window IDs for an exact executable")
    inventory.add_argument("--exe", type=Path, required=True)
    window = opts.add_parser("window", help="Record a specific Unreal window on Windows or macOS")
    window.add_argument("--exe", type=Path, required=True)
    window.add_argument("--pid", type=int, required=True)
    window.add_argument("--hwnd", type=int, required=True)
    window.add_argument("--fps", type=int, choices=range(1, 121), default=30, metavar="1..120")
    window.add_argument("--width", type=int, default=1280)
    window.add_argument("--encoder", choices=["libx264", "h264_nvenc", "h264_amf", "h264_qsv"], default="libx264")
    window.add_argument("--seconds", type=float, required=True)
    analyze = opts.add_parser("analyze", help="Probe, decode, hash and sample a clip")
    analyze.add_argument("video", type=Path)
    render = opts.add_parser("compare-video", help="Render two event-aligned panels with elapsed time")
    render.add_argument("before", type=Path)
    render.add_argument("after", type=Path)
    render.add_argument("--before-offset", type=float, default=0)
    render.add_argument("--after-offset", type=float, default=0)
    render.add_argument("--labels", nargs=2, default=["Before", "After"])
    render.add_argument("--speed", type=float, default=1)
    render.add_argument("--seconds", type=float, required=True, help="Duration on the source timeline")
    clip = opts.add_parser("record")
    clip.add_argument("--scene", required=True)
    clip.add_argument("--seconds", type=float, default=10)
    clip.add_argument("--port", type=int, default=4455)
    clip.add_argument("--exe", type=Path, help="Verify the dedicated OBS source against this Unreal executable")
    clip.add_argument("--pid", type=int)
    clip.add_argument("--hwnd", type=int)
    extract = opts.add_parser("extract")
    extract.add_argument("video", type=Path)
    extract.add_argument("--seconds", type=float, required=True, help="Video PTS offset for key frame")
    extract.add_argument("--audio", action="store_true")
    compare = opts.add_parser("compare", help="Compare two clips at matching video time offsets")
    compare.add_argument("before", type=Path, help="Clip for the left panel")
    compare.add_argument("after", type=Path, help="Clip for the right panel")
    compare.add_argument("--seconds", nargs="+", action="extend", type=float,
                         help="Video time offsets in seconds, in output order")
    for flag in ("start", "end", "interval"):
        compare.add_argument("--" + flag, help="Time in seconds for the comparison range")
    compare.add_argument("--before-offset", type=float, default=0, help="Seconds to add to the left video")
    compare.add_argument("--after-offset", type=float, default=0, help="Seconds to add to the right video")
    check = opts.add_parser("check-frames", help="Validate capture or replay engine-frame continuity")
    check.add_argument("input", type=Path)
    check.add_argument("--first", type=int, help="First sample frame, inclusive")
    check.add_argument("--last", type=int, help="Last sample frame, inclusive")
    check.add_argument("--fixed-fps", type=float, help="Check the declared simulation step in per-frame replay JSONL")
    for s in (clip, extract, compare, window, analyze, render):
        s.add_argument("--run", type=Path, required=True)
    a = p.parse_args()
    if a.action == "record" and any(x is not None for x in (a.exe, a.pid, a.hwnd)):
        if a.exe is None or not a.pid or not a.hwnd or min(a.pid, a.hwnd) < 1:
            p.error("Pass --exe, --pid and --hwnd together")
    from Tools import media_diagnostics
    if a.action == "windows":
        try:
            print(json.dumps(media_diagnostics.windows(a.exe), indent=2))
        except (OSError, ValueError) as exc:
            p.error(str(exc))
        return 0
    if a.action == "window" and (a.width < 2 or a.width > 8192 or a.width % 2 or min(a.pid, a.hwnd) <= 0):
        p.error("Supply a positive PID/HWND and even width from 2 to 8192")
    if a.action == "compare-video" and (not 0.125 <= a.speed <= 8 or not 0 < a.seconds <= 3600
            or any(not isfinite(t) or t < 0 for t in (a.before_offset, a.after_offset))):
        p.error("Expected nonnegative finite offsets, duration up to 3600 s and speed from 0.125 to 8")
    if a.action == "check-frames":
        from Tools.capture_check import check_frames
        print(json.dumps(check_frames(a.input, a.first, a.last, a.fixed_fps), indent=2))
        return 0
    offsets = comparison_offsets(a, p) if a.action == "compare" else [getattr(a, "seconds", 0)]
    if (not a.run.is_dir() or any(not isfinite(t) or t < 0 for t in offsets)
            or (a.action in ("record", "window") and not 0 < a.seconds <= 3600)):
        p.error("Expected existing run and a valid duration")
    if a.action == "compare" and (
            any(not isfinite(v) for v in (a.before_offset, a.after_offset))
            or any(not isfinite(t + v) or t + v < 0 for t in offsets for v in (a.before_offset, a.after_offset))
    ):
        p.error("Adjusted video times must be finite and nonnegative")
    dest = a.run / ("media-"+uuid.uuid4().hex)
    dest.mkdir()
    info = {"run":a.run.resolve().name, "operation":a.action, "utc_start_ns":time.time_ns(),
            "simulation_frame":None}
    try:
        if a.action == "record":
            import obsws_python as obs
            client = obs.ReqClient(host="127.0.0.1",port=a.port,password=os.environ.get("OBS_PASSWORD",""),timeout=5)
            if client.get_record_status().output_active or client.get_current_program_scene().current_program_scene_name != a.scene:
                raise ValueError("OBS must be idle and show the requested scene")
            if a.exe:
                import imageio_ffmpeg
                media_diagnostics.probe_executable()
                if sys.platform == "darwin":
                    output_dir = Path(client.get_record_directory().record_directory)
                    if output_dir.stat().st_dev != a.run.stat().st_dev:
                        raise ValueError("Set the OBS recording directory to the same volume as --run")
                target = media_diagnostics.unique_obs_window(a.exe, a.pid, a.hwnd)
                info.update(target=target, obs=media_diagnostics.obs_target(client, a.scene, target))
            client.start_record()
            try:
                if a.exe and sys.platform == "darwin":
                    startup_deadline = time.monotonic() + 5
                    while not client.get_record_status().output_active:
                        if time.monotonic() >= startup_deadline:
                            raise ValueError("OBS did not start recording. Close any OBS dialogs and inspect its output log")
                        time.sleep(0.1)
                info.update(scene=a.scene, record_ack_ns=time.time_ns())
                deadline = time.monotonic() + a.seconds
                while (remaining := deadline - time.monotonic()) > 0:
                    time.sleep(min(remaining, 0.5) if a.exe else remaining)
                    if a.exe:
                        target = media_diagnostics.unique_obs_window(a.exe, a.pid, a.hwnd)
                        if target != info["target"] or media_diagnostics.obs_target(client, a.scene, target) != info["obs"]:
                            raise ValueError("OBS target changed during recording")
            finally:
                if not a.exe or client.get_record_status().output_active:
                    info["video"] = client.stop_record().output_path
            if a.exe:
                if not info.get("video"):
                    raise ValueError("OBS stopped before returning a recording path; inspect its output log")
                media_diagnostics.wait_for_obs_output(Path(info["video"]))
                media_diagnostics.analyze(imageio_ffmpeg.get_ffmpeg_exe(), Path(info["video"]), dest, info)
                if sys.platform == "darwin" and not any(
                    stream["codec_type"] == "audio" for stream in info["metadata"]["streams"]
                ):
                    raise ValueError("OBS did not produce an audio track")
                duration = info["metadata"]["seconds"]
                if duration < a.seconds - max(0.25, a.seconds * 0.05):
                    raise ValueError("OBS video ended before the requested interval")
                for event in info["detections"]:
                    black = re.search(r"black_duration:([0-9.]+)", event)
                    if black and float(black[1]) >= duration * 0.95:
                        raise ValueError("OBS capture is black throughout the sampled interval")
        else:
            import imageio_ffmpeg
            ff = imageio_ffmpeg.get_ffmpeg_exe()
            if a.action == "window":
                media_diagnostics.capture(ff, a, dest, info)
            elif a.action == "compare-video":
                media_diagnostics.render(ff, a, dest.resolve(), info)
            elif a.action == "analyze":
                media_diagnostics.analyze(ff, a.video.resolve(strict=True), dest, info)
            elif a.action == "compare":
                compare_frames(ff, a.before.resolve(strict=True), a.after.resolve(strict=True),
                               offsets, dest, info, a.before_offset, a.after_offset)
            else:
                prefix = [ff,"-v","error","-nostdin","-n","-i",str(a.video.resolve(strict=True))]
                subprocess.run([*prefix,"-ss",str(a.seconds),"-frames:v","1",str(dest/"key.png")],check=True)
                if not (dest/"key.png").is_file():
                    raise ValueError("No video frame at requested time")
                if a.audio:
                    subprocess.run([*prefix,"-map","0:a:0","-vn",str(dest/"audio.wav")],check=True)
                info.update(video=str(a.video.resolve()),video_seconds=a.seconds)
        info["status"] = "PASS"
    except Exception as exc:
        info.update(status="ERROR",error=str(exc))
    finally:
        info["utc_end_ns"] = time.time_ns()
        (dest/"media.json").write_text(json.dumps(info,indent=2))
        print(dest,info["status"])
    return int(info["status"] != "PASS")
