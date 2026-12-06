import json
import os
import shutil
import subprocess
from types import SimpleNamespace

import pytest
from unittest.mock import Mock

from Tools import media_diagnostics as media


@pytest.mark.skipif(os.sys.platform != "darwin", reason="ScreenCaptureKit is macOS-only")
def test_mac_window_owner_requires_exact_pid_and_id(monkeypatch):
    pytest.importorskip("ScreenCaptureKit")
    from Tools import mac_capture

    quartz = mac_capture.Quartz
    monkeypatch.setattr(quartz, "CGWindowListCopyWindowInfo", lambda *_: [
        {quartz.kCGWindowNumber: 42, quartz.kCGWindowOwnerPID: 10},
    ])
    assert mac_capture._owns_window(10, 42)
    assert not mac_capture._owns_window(11, 42)
    assert not mac_capture._owns_window(10, 43)


@pytest.mark.parametrize("kind", ["game_capture", "window_capture"])
def test_obs_exact_window_guard(kind, monkeypatch):
    monkeypatch.setattr(media, "sys", SimpleNamespace(platform="win32"))
    client = Mock()
    client.get_current_program_scene.return_value.current_program_scene_name = "Play"
    transform = {"sourceWidth":960, "sourceHeight":540}
    item = {"sourceName":"Game", "sceneItemEnabled":True, "sceneItemTransform":transform}
    client.get_scene_item_list.return_value.scene_items = [item]
    target = {"title":"Game: #1", "executable":"Game.exe"}
    settings = {"window":"Game#3A #221:UnrealWindow:Game.exe", "capture_mode":"window",
                "method":2, "priority":1}
    client.get_input_settings.return_value = SimpleNamespace(input_kind=kind, input_settings=settings)
    audio = SimpleNamespace(**dict.fromkeys(("desktop1","desktop2","mic1","mic2","mic3","mic4")))
    client.get_special_inputs.return_value = audio
    assert media.obs_target(client, "Play", target)["kind"] == kind
    for fallback in (0, 2, None):
        settings["priority"] = fallback
        with pytest.raises(ValueError, match="exact title priority"):
            media.obs_target(client, "Play", target)
    settings["priority"] = 1
    transform["sourceWidth"] = 0
    with pytest.raises(ValueError, match="no captured surface"):
        media.obs_target(client, "Play", target)
    transform["sourceWidth"] = 960
    audio.mic1 = "Microphone"
    with pytest.raises(ValueError, match="audio"):
        media.obs_target(client, "Play", target)
    audio.mic1 = None
    settings.update(method=0, capture_mode="any_fullscreen")
    with pytest.raises(ValueError, match="specific-window"):
        media.obs_target(client, "Play", target)
    client.get_scene_item_list.return_value.scene_items.append(item)
    with pytest.raises(ValueError, match="one enabled"):
        media.obs_target(client, "Play", target)


def test_obs_mac_rejects_other_windows_and_capture_modes(monkeypatch):
    monkeypatch.setattr(media, "sys", SimpleNamespace(platform="darwin"))
    client = Mock()
    client.get_current_program_scene.return_value.current_program_scene_name = "Play"
    client.get_scene_item_list.return_value.scene_items = [
        {"sourceName": "Game", "sceneItemEnabled": True,
         "sceneItemTransform": {"sourceWidth": 960, "sourceHeight": 540}},
    ]
    client.get_special_inputs.return_value = SimpleNamespace(
        **dict.fromkeys(("desktop1", "desktop2", "mic1", "mic2", "mic3", "mic4"))
    )
    settings = {"type": 1, "window": 42}
    client.get_input_settings.return_value = SimpleNamespace(input_kind="screen_capture", input_settings=settings)
    client.get_input_mute.return_value.input_muted = False
    assert media.obs_target(client, "Play", {"hwnd": 42})["selector"] == 42
    for mode, window in [(0, 42), (2, 42), (1, 41)]:
        settings.update(type=mode, window=window)
        with pytest.raises(ValueError, match="exact window ID"):
            media.obs_target(client, "Play", {"hwnd": 42})


def test_obs_waits_for_muxer_writer_to_close(tmp_path):
    pytest.importorskip("win32file")
    path = tmp_path / "clip.mkv"
    with path.open("wb") as output:
        output.write(b"header")
        output.flush()
        with pytest.raises(ValueError, match="finalize"):
            media.wait_for_obs_output(path, timeout=0)
    media.wait_for_obs_output(path, timeout=0)


def test_disappeared_window_never_starts_encoder(tmp_path, monkeypatch):
    monkeypatch.setattr(media, "windows", lambda exe: [dict(pid=8, hwnd=10)])
    with pytest.raises(ValueError, match="changed owner"):
        media.capture("missing-encoder", SimpleNamespace(exe=tmp_path, pid=9, hwnd=10), tmp_path, {})


def test_missing_probe_explains_install(monkeypatch, tmp_path):
    monkeypatch.delenv("FFPROBE", raising=False)
    monkeypatch.setattr(media.shutil, "which", lambda tool: None)
    with pytest.raises(ValueError, match="FFPROBE"):
        media.verify("ffmpeg", tmp_path / "invalid.mp4", {})


def test_audio_only_rejected(monkeypatch, tmp_path):
    monkeypatch.setattr(media, "probe_executable", lambda: "probe")
    metadata = {"streams": [{"codec_type": "audio"}], "format": {"duration": "2"}}
    monkeypatch.setattr(media.subprocess, "run", lambda *a, **kw:
                        SimpleNamespace(returncode=0, stdout=json.dumps(metadata)))
    with pytest.raises(ValueError, match="video stream"):
        media.verify("ffmpeg", tmp_path / "audio.mp4", {})


def test_decode_detect_and_render_with_media_tools(tmp_path):
    ff = pytest.importorskip("imageio_ffmpeg").get_ffmpeg_exe()
    if not shutil.which(os.environ.get("FFPROBE") or "ffprobe"):
        pytest.skip("FFprobe not installed")
    source = tmp_path / "source.mp4"
    subprocess.run([ff, "-loglevel", "error", "-nostdin", "-n", "-f", "lavfi", "-i",
                    "color=black:s=64x48:r=30:d=2", "-c:v", "libx264", str(source)], check=True)
    info = {}
    media.analyze(ff, source, tmp_path, info)
    assert info["metadata"]["seconds"] == 2
    assert (tmp_path / info["contact_sheet"]).stat().st_size > 0
    assert any("black_start" in event for event in info["detections"])
    args = SimpleNamespace(before=source, after=source, before_offset=0.5, after_offset=1,
                           labels=["Left 50%", "Right: 1s"], seconds=0.5, speed=0.5)
    media.render(ff, args, tmp_path, info)
    assert info["metadata"]["seconds"] == pytest.approx(1, abs=1 / 30)
    with pytest.raises(ValueError, match="Cannot inspect|Cannot decode|Expected a video"):
        media.verify(ff, tmp_path / "label0.txt", {})
