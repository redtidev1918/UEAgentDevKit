"""Build and exercise a pinned UnrealAgentPlayer in a private disposable TestHost."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import uuid
import tarfile
import tempfile

from Tools.environment import find_engine
from Tools.Hygiene.recovery import ART
from Tools.Hygiene.lifecycle import begin, finish, budget

ROOT = Path(__file__).resolve().parents[1]
PIN = "de20261c5025b9241e0f651170d7b6857b88b6a8"
URL = "https://github.com/ImagineTheGames/UnrealAgentPlayer.git"

def restore_uap(dest, archive):
    upstream = ART / "Upstream/UnrealAgentPlayer"
    if not upstream.exists():
        upstream.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=upstream.parent) as tmp:
            checkout = Path(tmp)/"checkout"
            subprocess.run(["git","clone","--no-checkout",URL,str(checkout)],check=True)
            try:
                checkout.rename(upstream)
            except FileExistsError:
                pass
    dest.mkdir(parents=True, exist_ok=False)
    subprocess.run(["git","-C",str(upstream),"archive","-o",str(archive),PIN+":Plugin"],check=True)
    with tarfile.open(archive) as tar:
        tar.extractall(dest,filter="data")
    (dest/"LICENSE").write_bytes(subprocess.check_output(["git","-C",str(upstream),"show",PIN+":LICENSE"]))
    if sys.platform == "darwin":
        descriptor = dest / "UnrealAgentPlayer.uplugin"
        plugin = json.loads(descriptor.read_text(encoding="utf-8-sig"))
        allowlists = [plugin["SupportedTargetPlatforms"],
                      *[module["PlatformAllowList"] for module in plugin["Modules"]]]
        if not all(platforms == ["Win64"] for platforms in allowlists):
            raise ValueError("Pinned UnrealAgentPlayer platform declarations changed")
        for platforms in allowlists:
            platforms.append("Mac")
        descriptor.write_text(json.dumps(plugin, indent=2) + "\n", encoding="utf8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    from Tools.Hygiene import build_policy, jobs, resources
    build_policy.options(parser)
    parser.add_argument("--engine")
    parser.add_argument("--min-cm", type=float, default=5.0, help="Required Pawn displacement")
    parser.add_argument("--video", action="store_true", help="Encode a timestamped clip of the PIE game's viewport")
    parser.add_argument("--audio", action="store_true", help="Record the PIE master submix and mux it with the game viewport")
    parser.add_argument("--standalone-trace", action="store_true", help="Launch a bounded -game session and collect a CPU/frame trace")
    args = parser.parse_args()
    if not math.isfinite(args.min_cm) or args.min_cm < 0:
        parser.error("--min-cm must be finite and nonnegative")
    engine = find_engine("5.8", args.engine) / "Engine"
    project = ROOT / "Tools/TestHost/AgentDevTestHost.uproject"
    args.fresh = True
    plan = build_policy.plan(project, engine.parent, args, "uap", {"AgentDevTestHostEditor": "Development"})
    if args.dry_run:
        return resources.preview(plan)
    build_policy.require(plan)
    with jobs.Job("uap", project, plan) as job:
        code = exercise(args, engine, plan, job)
        job.update(exit=code)
        return code


def exercise(args, engine, plan, job):
    from Tools.Hygiene import build_watch, storage, jobs
    mac = sys.platform == "darwin"
    platform = "Mac" if mac else "Win64"
    build = (["/bin/bash", str(engine / "Build/BatchFiles/Mac/Build.sh")] if mac
             else [str(engine / "Build/BatchFiles/Build.bat")])
    editor = engine / ("Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" if mac
                       else "Binaries/Win64/UnrealEditor.exe")
    run = ART / "Runs" / ("uap-" + uuid.uuid4().hex)
    run.mkdir(parents=True)
    print(run, flush=True)
    host = ART / "Labs" / ("UAP" + uuid.uuid4().hex[:8])
    begin(run, ROOT / "Tools/TestHost/AgentDevTestHost.uproject", "uap", dict(host=str(host),engine=str(engine.parent),uap=PIN,video=args.video,min_cm=args.min_cm,trace=args.standalone_trace))
    plugin = host / "Plugins/UnrealAgentPlayer"
    project = host / "AgentDevTestHost.uproject"
    try:
        budget(run, 2 * 1024**3)
        restore_uap(plugin, run/"plugin.tar")
        shutil.copytree(ROOT / "Tools/TestHost/Source", host / "Source")
        desc = json.loads((ROOT / "Tools/TestHost/AgentDevTestHost.uproject").read_text())
        desc["Plugins"].append({"Name":"UnrealAgentPlayer","Enabled":True})
        if args.audio:
            shutil.copytree(ROOT / "Tools/Capture/ViewportCapture", host / "Plugins/ViewportCapture")
            desc["Plugins"].append({"Name":"ViewportCapture","Enabled":True})
        project.write_text(json.dumps(desc))
        budget_monitor = storage.VolumeBudget(project, run)
        try:
            budget_monitor.acquire()
            budget_monitor.check(plan["estimated_peak_bytes"])
            argv = [*build, "AgentDevTestHostEditor", platform, "Development", "-Project=" + str(project),
                    "-NoHotReloadFromIDE", "-NoHotReload", "-WaitMutex"]
            if plan["max_actions"]:
                argv.append(f"-MaxParallelActions={plan['max_actions']}")
            with (run / "build.log").open("wb") as log:
                process = subprocess.Popen(argv, stdout=log, stderr=subprocess.STDOUT, start_new_session=mac,
                                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                if build_watch.supervise(job, plan, run / "build.log", process, budget_monitor, 900):
                    raise ValueError("UAP host compilation failed")
            job.running(stage="exercise")
        finally:
            budget_monitor.close()
        startup = host / "Content/Python"
        startup.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / "Tools/TestHost/UAPSmoke.py", startup / "init_unreal.py")
        if args.audio:
            shutil.copyfile(ROOT / "Tools/Capture/session.py", startup / "devkit_capture.py")
        env = dict(os.environ, DEVKIT_UAP_HOST=str(project), DEVKIT_UAP_OUTPUT=str(run),
                   DEVKIT_UAP_MIN_CM=str(args.min_cm), DEVKIT_UAP_AUDIO=str(int(args.audio)))
        cache_args = []
        if mac:
            for flag, name in (("ZenDataPath", "ZenData"), ("LocalDataCachePath", "DDC")):
                cache = ART / name
                cache.mkdir(exist_ok=True)
                cache_args.append(f"-{flag}={cache}")
        subprocess.run([str(editor),str(project), *cache_args,
            "/Engine/Maps/Templates/Template_Default","-unattended","-nosplash",
            "-ini:EditorSettings:[/Script/UnrealEd.EditorPerformanceSettings]:bThrottleCPUWhenNotForeground=False",
            "-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.LevelEditorMiscSettings]:bAllowBackgroundAudio=True,[/Script/UnrealEd.LevelEditorPlaySettings]:EnableGameSound=True",
            "-abslog="+str(run/"editor.log")],
            env=env,check=True,timeout=600)
        result=json.loads((run/"result.json").read_text())
        if args.standalone_trace and result["status"] == "PASS":
            trace = run / "standalone.utrace"
            with socket.socket() as sock:
                sock.bind(("127.0.0.1", 0))
                port = sock.getsockname()[1]
            log = run / "standalone.log"
            proc = subprocess.run([str(editor),str(project), *cache_args,
                "/Engine/Maps/Templates/Template_Default","-game","-nullrhi","-nosound","-unattended",
                "-benchmark","-seconds=12","-RCWebControlEnable",f"-UAPRCPort={port}","-trace=cpu,frame",
                "-tracefile="+str(trace),"-abslog="+str(log)],timeout=180,check=True)
            logs = log.read_text(encoding="utf-8",errors="replace")
            if (not trace.is_file() or not trace.stat().st_size or "Bringing World" not in logs
                    or f"Agent RC HTTP port set to {port}" not in logs or "LogExit: Exiting" not in logs):
                raise ValueError("Standalone trace, world, requested runtime port or clean exit missing")
            result["standalone"] = {"trace_bytes":trace.stat().st_size,"requested_port":port,"exit":proc.returncode}
            (run/"result.json").write_text(json.dumps(result,indent=2))
        if args.audio and result["status"] == "PASS":
            from Tools.mux import export
            import imageio_ffmpeg
            result["recording"] = export(host / "Saved/LiveCapture" / result["capture_id"],
                                         run / "game.wav", run / "gameplay.mp4", imageio_ffmpeg.get_ffmpeg_exe())
            (run/"result.json").write_text(json.dumps(result, indent=2))
        elif args.video and result["status"] == "PASS":
            import imageio_ffmpeg
            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
            frames = result["frames"]
            listing = run / "frames/clip.ffconcat"
            lines = ["ffconcat version 1.0"]
            for current, following in zip(frames, frames[1:]):
                lines.extend(["file " + current["file"], f"duration {following['time'] - current['time']:.6f}"])
            lines.append("file " + frames[-1]["file"])
            listing.write_text("\n".join(lines)+"\n", encoding="ascii")
            subprocess.run([ffmpeg,"-v","error","-nostdin","-n","-f","concat",
                "-i",str(listing),"-vf","scale=640:-2","-fps_mode","vfr","-threads","2","-pix_fmt",
                "yuv420p",str(run/"gameplay.mp4")],check=True,timeout=120)
            result["video"] = "gameplay.mp4"
            (run/"result.json").write_text(json.dumps(result,indent=2))
    except (jobs.Unsafe, subprocess.TimeoutExpired):
        finish(run, "FAIL")
        raise
    except (ImportError, OSError, ValueError, subprocess.SubprocessError) as exc:
        result={"status":"ERROR","error":str(exc),"project":str(project),"revision":PIN}
        (run/"failure.json").write_text(json.dumps(result,indent=2))
    summary = {k:v for k,v in result.items() if k not in {"samples","frames","clients"}}
    summary["revision"] = PIN
    (run/"summary.json").write_text(json.dumps(summary,indent=2))
    files = [name for name in ("summary.json","result.json","build.log","editor.log","viewport.png",
              "gameplay.mp4","ui.json","log-since.json","standalone.utrace","failure.json") if (run/name).is_file()]
    links = " · ".join(f"[{name}]({name})" for name in files)
    (run/"report.md").write_text(f"# {run.name}\n\n{result['status']} · UnrealAgentPlayer {PIN[:7]}\n\n"
        f"Project: {project}\n\nThreshold: {args.min_cm:g} cm. Displacement: {result.get('distance_cm','unknown')} cm.\n\n"
        + links + "\n",encoding="utf-8")
    print(json.dumps(summary,ensure_ascii=True))
    finish(run, result["status"], report="report.md", host=str(host))
    return int(result["status"] != "PASS")
