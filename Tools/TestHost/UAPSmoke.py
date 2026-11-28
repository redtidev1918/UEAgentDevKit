"""Run inside the disposable UEAgentDevKit UAP host via -ExecCmds."""
import json
import os
import time
import traceback
import shutil
from pathlib import Path
import unreal

def run_smoke():
    project = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.get_project_file_path())).resolve()
    if project != Path(os.environ["DEVKIT_UAP_HOST"]).resolve():
        raise RuntimeError("UAP fixture project mismatch")
    output = Path(os.environ["DEVKIT_UAP_OUTPUT"])
    api = unreal.get_editor_subsystem(unreal.UAPAgentSubsystem)
    editor = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem)
    started = time.monotonic()
    capture = None
    audio_requested = os.environ.get("DEVKIT_UAP_AUDIO") == "1"
    state = {"stage": "start", "samples": [], "plugin": api.get_plugin_version(),
             "project": str(project), "pid": os.getpid(), "port": api.get_remote_control_port()}
    def sample():
        world = editor.get_game_world()
        pawn = unreal.GameplayStatics.get_player_pawn(world, 0) if world else None
        if pawn:
            pos = pawn.get_actor_location()
            return {"time": time.monotonic()-started, "utc_ns": time.time_ns(),
                    "engine_frame": unreal.SystemLibrary.get_frame_count(), "world": world.get_path_name(),
                    "pawn": pawn.get_path_name(), "xyz": [pos.x, pos.y, pos.z]}
    def finish(status):
        state["status"] = status
        output.joinpath("result.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
        unreal.unregister_slate_post_tick_callback(handle)
        unreal.SystemLibrary.quit_editor()
    def tick(dt):
        nonlocal capture
        try:
            if capture:
                capture.frame()
            if time.monotonic()-started > 90:
                raise TimeoutError(state["stage"])
            if state['stage'] in ('press', 'hold', 'capture'):
                frames = state.setdefault('frames', [])
                if not frames or time.monotonic()-started-frames[-1]['time'] >= 0.12:
                    world = editor.get_game_world()
                    begin = time.monotonic()-started
                    path = unreal.DevKitViewport.capture_game_frame(world, len(frames))
                    if not path:
                        raise RuntimeError('PIE game viewport readback failed')
                    frame = sample()
                    frame.update(file=Path(path).name, read_begin=begin)
                    frames.append(frame)
                    dest = output / 'frames'
                    dest.mkdir(exist_ok=True)
                    shutil.copyfile(path, dest / frame['file'])
                    shutil.copyfile(path, output/'viewport.png')
            if state["stage"] == "start":
                state["cursor"] = api.get_log_cursor()
                if api.is_pie_in_progress() or not api.start_pie():
                    raise RuntimeError("PIE start refused")
                state["stage"] = "ready"
            elif state["stage"] == "ready":
                first = sample()
                if first:
                    if audio_requested:
                        ready = state.setdefault("ready_time", time.monotonic())
                        if time.monotonic() - ready < 3:
                            return
                        from devkit_capture import Capture
                        world = editor.get_game_world()
                        capture = Capture(world, output, 15)
                        sound = unreal.load_asset("/Engine/EditorSounds/GamePreview/PossessPlayer")
                        pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
                        unreal.GameplayStatics.play_sound_at_location(
                            world, sound, pawn.get_actor_location(), unreal.Rotator())
                    state["samples"].append(first)
                    state["clients"] = json.loads(api.list_clients())
                    (output/"ui.json").write_text(api.dump_viewport_ui(""), encoding="utf-8")
                    state["stage"] = "press"
            elif state["stage"] == "press":
                if time.monotonic()-started-state["frames"][0]["time"] >= 0.8:
                    if not api.inject_key("W", True, False, ""):
                        raise RuntimeError("W press rejected")
                    state["press_time"] = time.monotonic()-started
                    state["stage"] = "hold"
            elif state["stage"] == "hold":
                current = sample()
                if current:
                    state["samples"].append(current)
                if current and current["time"] - state["press_time"] >= 1:
                    state["released"] = api.inject_key("W", False, False, "")
                    state["release_time"] = time.monotonic()-started
                    state['stage'] = 'capture'
            elif state['stage'] == 'capture' and time.monotonic()-started-state['release_time'] >= (8 if audio_requested else 0.8):
                import math
                state["distance_cm"] = math.dist(state["samples"][0]["xyz"], state["samples"][-1]["xyz"])
                state["log_end"] = api.get_log_cursor()
                (output/"log-since.json").write_text(
                    api.get_logs_since(state["cursor"], 150, "", unreal.AgentLogVerbosity.VERY_VERBOSE),
                    encoding="utf-8")
                if capture:
                    state["capture_id"] = capture.finish()
                    capture = None
                state["stop"] = json.loads(api.stop_pie_ex())
                state["stage"] = "stop"
            elif (state["stage"] == "stop" and not api.is_pie_in_progress()
                  and ("capture_id" not in state or (output / "game.wav").is_file())):
                state["minimum_cm"] = float(os.environ.get("DEVKIT_UAP_MIN_CM", "5"))
                finish("PASS" if state["released"] and state["distance_cm"] >= state["minimum_cm"] else "FAIL")
        except Exception:
            state["error"] = traceback.format_exc()
            if capture:
                try:
                    capture.finish()
                finally:
                    capture = None
            api.stop_pie_ex()
            finish("ERROR")
    handle = unreal.register_slate_post_tick_callback(tick)

if os.environ.get("DEVKIT_UAP_OUTPUT"):
    run_smoke()
