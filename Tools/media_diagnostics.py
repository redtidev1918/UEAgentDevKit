"""Window identity and FFmpeg evidence for an individual media run."""
import hashlib
import json
from math import isfinite
import os
from pathlib import Path
import shutil
import subprocess


def windows(executable):
    import ctypes
    from ctypes import wintypes
    try:
        import win32api
        import win32gui
        import win32process
        import pywintypes
    except ImportError as exc:
        raise ValueError("Window capture needs Windows and ueagentdevkit[windows,media]") from exc

    executable = executable.resolve(strict=True)
    matches = []
    image_name = ctypes.WinDLL("kernel32", use_last_error=True).QueryFullProcessImageNameW
    image_name.argtypes = (wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD))

    def visit(hwnd, unused):
        if not win32gui.IsWindowVisible(hwnd) or win32gui.GetClassName(hwnd) != "UnrealWindow":
            return
        pid = win32process.GetWindowThreadProcessId(hwnd)[1]
        try:
            handle = win32api.OpenProcess(0x1000, False, pid)
            try:
                buffer = ctypes.create_unicode_buffer(32768)
                capacity = wintypes.DWORD(len(buffer))
                if not image_name(int(handle), 0, buffer, ctypes.byref(capacity)):
                    return
                path = Path(buffer.value)
            finally:
                handle.Close()
            if path == executable:
                matches.append(dict(pid=pid, hwnd=hwnd, title=win32gui.GetWindowText(hwnd),
                                    executable=str(path)))
        except pywintypes.error:
            pass  # Window closed, or this process is inaccessible.

    win32gui.EnumWindows(visit, None)
    return matches


def capture(ff, args, dest, info):
    targets = [w for w in windows(args.exe) if w["pid"] == args.pid and w["hwnd"] == args.hwnd]
    if len(targets) != 1:
        raise ValueError("Selected Unreal window disappeared or changed owner. Run media windows again.")
    probe_executable()
    info.update(target=targets[0], fps_limit=args.fps, encoder=args.encoder, requested_seconds=args.seconds)
    graph = (f"gfxcapture=hwnd={args.hwnd}:display_border=1:capture_cursor=0:max_framerate={args.fps},"
             "hwdownload,format=bgra,scale=" + str(args.width) + ":-2,format=yuv420p")
    target = dest / "window.mp4"
    result = subprocess.run([ff, "-v", "error", "-nostdin", "-n", "-filter_complex", graph,
                             "-t", str(args.seconds), "-an", "-c:v", args.encoder, str(target)],
                            capture_output=True, text=True, errors="replace", timeout=args.seconds + 30)
    if result.returncode:
        raise ValueError("Window capture failed. Check FFmpeg gfxcapture HWND support, Windows capture "
                         "permission and encoder availability. " + result.stderr[-2000:])
    verify(ff, target, info)
    if info["metadata"]["seconds"] + 2 / args.fps < args.seconds:
        raise ValueError("Target window did not supply the requested duration")


def probe_executable():
    probe = os.environ.get("FFPROBE") or shutil.which("ffprobe")
    if not probe or not shutil.which(probe):
        raise ValueError("Install FFprobe on PATH or set FFPROBE to the executable path")
    return probe


def verify(ff, video, info):
    result = subprocess.run([
        probe_executable(), "-v", "error", "-protocol_whitelist", "file,pipe", "-show_entries",
        "format=duration:stream=index,codec_type,codec_name,width,height,avg_frame_rate,duration",
        "-of", "json", str(video)], capture_output=True, text=True, errors="replace", timeout=60)
    if result.returncode:
        raise ValueError(f"Cannot inspect {video.name}: {result.stderr.strip()}")
    details = json.loads(result.stdout)
    stream = next((s for s in details["streams"] if s["codec_type"] == "video"), None)
    duration = float((stream or {}).get("duration", details["format"].get("duration", 0)))
    if not stream or not isfinite(duration) or duration <= 0:
        raise ValueError("Expected a video stream with positive duration")
    decoded = subprocess.run([ff, "-v", "error", "-xerror", "-nostdin", "-protocol_whitelist", "file,pipe",
                              "-i", str(video), "-map", "0:v:0", "-map", "0:a?", "-f", "null", "-"],
                             capture_output=True, text=True, errors="replace")
    if decoded.returncode:
        raise ValueError(f"Cannot decode {video.name}: {decoded.stderr.strip()}")
    with video.open("rb") as data:
        info.update(video=str(video), sha256=hashlib.file_digest(data, "sha256").hexdigest(),
                    metadata=dict(seconds=duration, streams=details["streams"]))


def analyze(ff, video, dest, info):
    verify(ff, video, info)
    streams = info["metadata"]["streams"]
    interval = info["metadata"]["seconds"] / 12
    command = [ff, "-hide_banner", "-nostdin", "-nostats", "-n", "-i", str(video),
               "-map", "0:v:0", "-vf", "blackdetect=d=0.2,freezedetect=d=0.5"]
    if any(s["codec_type"] == "audio" for s in streams):
        command += ["-map", "0:a:0", "-af", "silencedetect=n=-50dB:d=0.5"]
    with (dest / "detection.log").open("x", encoding="utf8") as log:
        subprocess.run([*command, "-f", "null", "-"], stderr=log, check=True)
    info["detections"] = [line.strip() for line in (dest / "detection.log").read_text(
        encoding="utf8", errors="replace").splitlines() if any(key in line for key in
        ("black_start:", "freeze_", "silence_start:", "silence_end:"))]
    # Sample the first frame of each time bucket, including very short clips.
    graph = (f"select='isnan(prev_selected_t)+gt(floor(t/{interval:.12g}),"
             f"floor(prev_selected_t/{interval:.12g}))',scale=240:-2,tile=4x3")
    sheet = dest / "contact.png"
    subprocess.run([ff, "-v", "error", "-nostdin", "-n", "-i", str(video), "-vf", graph,
                    "-frames:v", "1", str(sheet)], check=True)
    if not sheet.is_file():
        raise ValueError("No decoded samples for contact sheet")
    info["contact_sheet"] = sheet.name


def render(ff, args, dest, info):
    probe_executable()
    command = [ff, "-v", "error", "-nostdin", "-n"]
    graph = []
    info.update(inputs=[], speed=args.speed, source_seconds=args.seconds)
    for index, (clip, offset, label) in enumerate(zip(
            (args.before, args.after), (args.before_offset, args.after_offset), args.labels)):
        source = clip.resolve(strict=True)
        info["inputs"].append(dict(video=str(source), offset=offset, label=label))
        command.extend(["-ss", str(offset), "-t", str(args.seconds), "-i", str(source)])
        name = f"label{index}.txt"
        (dest / name).write_text(label, encoding="utf8")
        graph.append(f"[{index}:v:0]setpts=(PTS-STARTPTS)/{args.speed},fps=30,"
                     "scale=640:360:force_original_aspect_ratio=decrease:force_divisible_by=2,"
                     "pad=640:360:(ow-iw)/2:(oh-ih)/2,setsar=1,"
                     f"drawtext=textfile={name}:expansion=none:fontcolor=white:fontsize=22:"
                     f"box=1:boxcolor=black@0.7:x=10:y=10[p{index}]")
    graph.append("[p0][p1]hstack=shortest=1,drawtext=text='%{pts\\:hms}':x=10:y=h-th-8:"
                 "fontcolor=white:fontsize=18:box=1:boxcolor=black@0.7[v]")
    target = dest / "comparison.mp4"
    subprocess.run([*command, "-filter_complex", ";".join(graph), "-map", "[v]", "-an",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(target)],
                   cwd=dest, check=True)
    verify(ff, target, info)
    if info["metadata"]["seconds"] + 1 / 30 < args.seconds / args.speed:
        raise ValueError("One clip ended before the requested comparison interval")
