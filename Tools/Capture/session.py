"""PIE viewport and master-submix capture. Load inside the editor's Python VM."""
from pathlib import Path
import sys
import time

import unreal


class Capture:
    def __init__(self, world, destination, seconds, capture_id=None, *, video=True, audio=True):
        if not video and not audio:
            raise ValueError("Enable at least one of video or audio capture")
        self.destination = Path(destination).resolve(strict=True)
        self.world = world
        self.id = capture_id or str(time.time_ns())
        self.video = video
        self.audio = audio
        if self.video and not unreal.ViewportFrames.begin_frames(world, self.id):
            raise RuntimeError("ViewportCapture requires a live PIE viewport")
        self.started = time.perf_counter()
        self.previous = -1.0
        self.next_sample = 0
        self.mac_cadence = sys.platform == "darwin"
        self.auto_disable = None
        if self.audio:
            # Idle submixes may skip render blocks, shortening WAVs across silent passages.
            self.auto_disable = unreal.SystemLibrary.get_console_variable_int_value("au.NeverDisableSubmixes")
            try:
                unreal.SystemLibrary.execute_console_command(world, "au.NeverDisableSubmixes 1")
                unreal.AudioMixerLibrary.start_recording_output(world, seconds)
            except Exception:
                if self.video:
                    unreal.ViewportFrames.finish_frames()
                self.restore_submix_setting()
                raise

    def restore_submix_setting(self):
        if self.audio and self.auto_disable is not None:
            if unreal.SystemLibrary.get_console_variable_int_value("au.NeverDisableSubmixes") == 1:
                unreal.SystemLibrary.execute_console_command(self.world, f"au.NeverDisableSubmixes {self.auto_disable}")

    def frame(self):
        if not self.video:
            return
        elapsed = time.perf_counter() - self.started
        slot = int(elapsed * 30)
        if (slot >= self.next_sample if self.mac_cadence else elapsed - self.previous >= 1 / 30):
            unreal.ViewportFrames.take_frame(elapsed)
            # Keep the Mac sampling deadlines on the capture clock across variable Slate ticks.
            self.next_sample = slot + 1
            self.previous = elapsed

    def finish(self):
        try:
            if self.audio:
                unreal.AudioMixerLibrary.stop_recording_output(
                    self.world, unreal.AudioRecordingExportType.WAV_FILE, "game", str(self.destination)
                )
        finally:
            if self.video:
                unreal.ViewportFrames.finish_frames()
            self.restore_submix_setting()
        return self.id


def record_pie(project, destination, seconds, capture_id, *, video=True, audio=True):
    """Start a bounded capture in the current PIE world without taking over its lifecycle."""
    import json
    import traceback
    actual = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.get_project_file_path()))
    if actual.resolve() != Path(project).resolve():
        raise ValueError("Editor project changed")
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
    if not world or "UEDPIE_" not in world.get_path_name():
        raise ValueError("Start PIE before recording")
    capture = Capture(world, destination, seconds + 1, capture_id, video=video, audio=audio)
    begin = unreal.GameplayStatics.get_time_seconds(world)
    receipt = Path(destination) / "capture.json"

    def tick(_delta):
        elapsed = time.perf_counter() - capture.started
        try:
            capture.frame()
            if elapsed < seconds:
                return
            game_seconds = unreal.GameplayStatics.get_time_seconds(world) - begin
            capture.finish()
            result = dict(status="PASS", wall_seconds=elapsed, game_seconds=game_seconds,
                          game_seconds_per_second=game_seconds / elapsed)
        except Exception:
            result = dict(status="ERROR", detail=traceback.format_exc())
            try:
                capture.finish()
            except Exception:
                pass
        unreal.unregister_slate_post_tick_callback(handle)
        temp = receipt.with_suffix(".tmp")
        temp.write_text(json.dumps(result), encoding="utf8")
        temp.replace(receipt)

    handle = unreal.register_slate_post_tick_callback(tick)
