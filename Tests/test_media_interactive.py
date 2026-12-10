import json
from pathlib import Path
import threading
import time
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from Tools import media_diagnostics
from Tools import media_interactive as mi


class FakeOBSClient:
    def __init__(self, *, scene="Game", active=False, video_path=None, grow_duration=True, drop_on_poll=None, active_after_reconnect=True):
        self.scene = scene
        self.active = active
        self.video_path = video_path
        self.grow_duration = grow_duration
        self.drop_on_poll = drop_on_poll
        self.active_after_reconnect = active_after_reconnect
        self.duration_ms = 0
        self.output_bytes = 0
        self.poll_count = 0
        self.start_calls = 0
        self.stop_calls = 0
        self.reconnected = False

    def get_record_status(self):
        self.poll_count += 1
        if self.drop_on_poll and self.poll_count == self.drop_on_poll and not self.reconnected:
            raise ConnectionError("Simulated WebSocket drop")
        if self.active and self.grow_duration:
            self.duration_ms += 250
            self.output_bytes += 4096
        return SimpleNamespace(
            output_active=self.active,
            output_duration=self.duration_ms,
            output_bytes=self.output_bytes,
        )

    def get_current_program_scene(self):
        return SimpleNamespace(current_program_scene_name=self.scene)

    def start_record(self):
        self.start_calls += 1
        self.active = True

    def stop_record(self):
        self.stop_calls += 1
        self.active = False
        if self.video_path is not None:
            Path(self.video_path).write_bytes(b"fake-mp4-data")
        return SimpleNamespace(output_path=str(self.video_path) if self.video_path else None)


def test_parse_hotkey_and_config_rejects_secrets(tmp_path):
    mods, vk, label = mi.parse_hotkey("ctrl+shift+f9")
    assert label == "Ctrl+Shift+F9"
    assert vk == 0x78
    assert mods & mi.MOD_CONTROL and mods & mi.MOD_SHIFT

    with pytest.raises(ValueError, match="Unsupported hotkey"):
        mi.parse_hotkey("ctrl+spacebar")

    cfg_path = tmp_path / "bad.json"
    cfg_path.write_text(json.dumps({"scene": "Game", "obs_password": "secret"}), encoding="utf-8")
    with pytest.raises(ValueError, match="OBS_PASSWORD"):
        mi.load_record_config(cfg_path)


def test_obs_target_accepts_matching_windows_app_audio(monkeypatch):
    monkeypatch.setattr(media_diagnostics, "sys", SimpleNamespace(platform="win32"))
    client = Mock()
    client.get_current_program_scene.return_value.current_program_scene_name = "Play"
    target = {"title": "HexKingdom", "executable": "UnrealEditor.exe"}
    selector = "HexKingdom:UnrealWindow:UnrealEditor.exe"
    client.get_scene_item_list.return_value.scene_items = [
        {"sourceName": "Video", "sceneItemEnabled": True, "sceneItemTransform": {"sourceWidth": 1280, "sourceHeight": 720}},
        {"sourceName": "Audio", "sceneItemEnabled": True, "sceneItemTransform": {"sourceWidth": 0, "sourceHeight": 0}},
    ]
    audio_settings = {"window": selector, "priority": 1}

    def fake_settings(name):
        if name == "Video":
            return SimpleNamespace(
                input_kind="game_capture",
                input_settings={"capture_mode": "window", "window": selector, "priority": 1},
            )
        return SimpleNamespace(input_kind="wasapi_process_output_capture", input_settings=audio_settings)

    client.get_input_settings.side_effect = fake_settings
    client.get_special_inputs.return_value = SimpleNamespace(
        **dict.fromkeys(("desktop1", "desktop2", "mic1", "mic2", "mic3", "mic4"))
    )

    res = media_diagnostics.obs_target(client, "Play", target)
    assert res["source"] == "Video"
    assert res["audio_source"] == "Audio"

    audio_settings["window"] = "WrongGame:UnrealWindow:UnrealEditor.exe"
    with pytest.raises(ValueError, match="application audio capture"):
        media_diagnostics.obs_target(client, "Play", target)


def test_refuses_when_obs_already_recording(tmp_path):
    dest = tmp_path / "session-1"
    dest.mkdir()
    client = FakeOBSClient(scene="Game", active=True)
    with pytest.raises(ValueError, match="already recording"):
        mi.run_interactive_record(
            connect_fn=lambda: client,
            scene="Game",
            run_dir=tmp_path,
            dest=dest,
            info={},
            hotkey=None,
            analyze_output=False,
        )
    assert client.start_calls == 0
    assert client.stop_calls == 0
    assert client.active is True


def test_refuses_wrong_scene_before_starting(tmp_path):
    dest = tmp_path / "session-wrong-scene"
    dest.mkdir()
    client = FakeOBSClient(scene="OtherScene", active=False)
    with pytest.raises(ValueError, match="requested scene"):
        mi.run_interactive_record(
            connect_fn=lambda: client,
            scene="Game",
            run_dir=tmp_path,
            dest=dest,
            info={},
            hotkey=None,
            analyze_output=False,
        )
    assert client.start_calls == 0
    assert client.stop_calls == 0


def test_confirmed_start_gate_requires_growing_duration(tmp_path):
    dest = tmp_path / "session-no-growth"
    dest.mkdir()
    client = FakeOBSClient(scene="Game", active=False, grow_duration=False)
    with pytest.raises(ValueError, match="growing duration"):
        mi.run_interactive_record(
            connect_fn=lambda: client,
            scene="Game",
            run_dir=tmp_path,
            dest=dest,
            info={},
            hotkey=None,
            start_timeout=0.3,
            poll_interval=0.05,
            analyze_output=False,
        )
    log_text = (dest / "session.log").read_text(encoding="utf-8")
    assert "可以开始玩" not in log_text


def test_interactive_record_status_and_idempotent_stop(tmp_path, monkeypatch):
    dest = tmp_path / "session-ok"
    dest.mkdir()
    out_video = tmp_path / "out.mp4"
    client = FakeOBSClient(scene="Game", active=False, video_path=out_video)
    monkeypatch.setattr(media_diagnostics, "wait_for_obs_output", lambda path, timeout=10: None)

    # Idle status before starting.
    assert mi.query_record_status(tmp_path)["state"] == "idle"
    assert mi.request_record_stop(tmp_path)["accepted"] is False

    stop_results = []

    def trigger_stops():
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            st = mi.query_record_status(tmp_path)
            if st.get("state") == "recording":
                stop_results.append(mi.request_record_stop(tmp_path))
                stop_results.append(mi.request_record_stop(tmp_path))
                return
            time.sleep(0.05)

    t = threading.Thread(target=trigger_stops, daemon=True)
    t.start()
    info = {}
    mi.run_interactive_record(
        connect_fn=lambda: client,
        scene="Game",
        run_dir=tmp_path,
        dest=dest,
        info=info,
        hotkey=None,
        tail_seconds=0.1,
        poll_interval=0.05,
        analyze_output=False,
    )
    t.join(timeout=2.0)

    assert len(stop_results) == 2
    assert stop_results[0]["accepted"] is True and stop_results[0]["already_requested"] is False
    assert stop_results[1]["accepted"] is True and stop_results[1]["already_requested"] is True
    assert client.start_calls == 1
    assert client.stop_calls == 1
    assert info["stop_called_count"] == 1
    assert info["verdict"] == "PASS"
    assert mi.query_record_status(tmp_path)["state"] == "done"
    assert "🔴 已开录，可以开始玩！" in (dest / "session.log").read_text(encoding="utf-8")


def test_reconnect_checks_obs_state_and_resumes(tmp_path, monkeypatch):
    dest = tmp_path / "session-reconnect"
    dest.mkdir()
    out_video = tmp_path / "reconnected.mp4"
    client = FakeOBSClient(scene="Game", active=False, video_path=out_video, drop_on_poll=5)
    monkeypatch.setattr(media_diagnostics, "wait_for_obs_output", lambda path, timeout=10: None)

    connect_count = {"n": 0}

    def connect_fn():
        connect_count["n"] += 1
        if connect_count["n"] > 1:
            client.reconnected = True
        return client

    def stop_after_reconnect():
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            if client.reconnected and mi.query_record_status(tmp_path).get("state") == "recording":
                mi.request_record_stop(tmp_path)
                return
            time.sleep(0.05)

    t = threading.Thread(target=stop_after_reconnect, daemon=True)
    t.start()
    info = {}
    mi.run_interactive_record(
        connect_fn=connect_fn,
        scene="Game",
        run_dir=tmp_path,
        dest=dest,
        info=info,
        hotkey=None,
        tail_seconds=0.05,
        poll_interval=0.05,
        analyze_output=False,
    )
    t.join(timeout=2.0)

    assert connect_count["n"] >= 2
    assert client.start_calls == 1
    assert client.stop_calls == 1
    assert info["verdict"] == "PASS"


def test_macos_rejects_unverified_global_hotkey(tmp_path, monkeypatch):
    monkeypatch.setattr(mi, "sys", SimpleNamespace(platform="darwin"))
    dest = tmp_path / "session-mac"
    dest.mkdir()
    with pytest.raises(ValueError, match="Windows"):
        mi.run_interactive_record(
            connect_fn=lambda: FakeOBSClient(),
            scene="Game",
            run_dir=tmp_path,
            dest=dest,
            info={},
            hotkey="ctrl+shift+f9",
            analyze_output=False,
        )
