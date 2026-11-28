"""Capture a named, preconfigured OBS scene or extract evidence from a local clip."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time
import uuid

def main():
    p = argparse.ArgumentParser(description=__doc__)
    opts = p.add_subparsers(dest="action", required=True)
    clip = opts.add_parser("record")
    clip.add_argument("--scene", required=True)
    clip.add_argument("--seconds", type=float, default=10)
    clip.add_argument("--port", type=int, default=4455)
    extract = opts.add_parser("extract")
    extract.add_argument("video", type=Path)
    extract.add_argument("--seconds", type=float, required=True, help="Video PTS offset for key frame")
    extract.add_argument("--audio", action="store_true")
    for s in (clip, extract):
        s.add_argument("--run", type=Path, required=True)
    a = p.parse_args()
    if not a.run.is_dir() or a.seconds < 0 or (a.action == "record" and not 0 < a.seconds <= 3600):
        p.error("Expected existing run and a valid duration")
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
            client.start_record()
            try:
                info.update(scene=a.scene, record_ack_ns=time.time_ns())
                time.sleep(a.seconds)
            finally:
                info["video"] = client.stop_record().output_path
        else:
            import imageio_ffmpeg
            ff = imageio_ffmpeg.get_ffmpeg_exe()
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
