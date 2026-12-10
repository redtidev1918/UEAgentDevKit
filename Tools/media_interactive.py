"""Interactive and config-driven OBS recording built on UEAgentDevKit media helpers."""
from __future__ import annotations

import ctypes
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading
import time
from typing import Any, Callable

from Tools import media_diagnostics

STATE_LABELS = {
    "idle": "未录 (idle)",
    "preparing": "准备中 (preparing)",
    "preflight": "试录 (preflight)",
    "recording": "正式录制 (recording)",
    "reconnecting": "重连 OBS 中 (reconnecting)",
    "stopping": "正在收尾 (stopping)",
    "finalizing": "正在写文件 (finalizing)",
    "done": "已完成 (done)",
    "needs_review": "待复核 (needs_review)",
    "failed": "失败 (failed)",
}

ACTIVE_STATES = {"preparing", "preflight", "recording", "reconnecting", "stopping", "finalizing"}
SENSITIVE_KEYS = {"password", "obs_password", "token", "secret"}

MOD_ALT = 0x0001
MOD_CONTROL = 0x0002
MOD_SHIFT = 0x0004
MOD_WIN = 0x0008
MOD_NOREPEAT = 0x4000
WM_HOTKEY = 0x0312
WM_QUIT = 0x0012


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def _pid_alive(pid: int | None) -> bool:
    if not pid or pid <= 0:
        return False
    if sys.platform == "win32":
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        handle = kernel32.OpenProcess(0x1000, False, int(pid))
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return False
            return code.value == 259  # STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def parse_hotkey(spec: str) -> tuple[int, int, str]:
    """Parse a hotkey spec like 'ctrl+shift+f9' into (win32_modifiers, vk_code, display_name)."""
    raw_parts = [part.strip().lower() for part in spec.split("+") if part.strip()]
    if not raw_parts:
        raise ValueError("Hotkey cannot be empty")
    mod_map = {
        "ctrl": (MOD_CONTROL, "Ctrl"),
        "control": (MOD_CONTROL, "Ctrl"),
        "shift": (MOD_SHIFT, "Shift"),
        "alt": (MOD_ALT, "Alt"),
        "win": (MOD_WIN, "Win"),
    }
    mods = 0
    mod_labels: list[str] = []
    key_token: str | None = None
    for part in raw_parts:
        if part in mod_map:
            bit, label = mod_map[part]
            if not (mods & bit):
                mods |= bit
                mod_labels.append(label)
        elif key_token is None:
            key_token = part
        else:
            raise ValueError(f"Multiple main keys in hotkey spec: {spec!r}")
    if key_token is None:
        raise ValueError(f"Hotkey spec missing main key: {spec!r}")
    if re.fullmatch(r"f([1-9]|1[0-2])", key_token):
        num = int(key_token[1:])
        vk = 0x70 + (num - 1)
        key_label = f"F{num}"
    elif len(key_token) == 1 and key_token.isalnum():
        vk = ord(key_token.upper())
        key_label = key_token.upper()
    else:
        raise ValueError(f"Unsupported hotkey key {key_token!r} in {spec!r}; use F1-F12 or A-Z/0-9")
    display = "+".join([*mod_labels, key_label])
    return mods | MOD_NOREPEAT, vk, display


def load_record_config(config_path: Path) -> dict[str, Any]:
    """Load a JSON recording config; reject embedded secrets."""
    raw = json.loads(config_path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Recording config must be a JSON object")
    for key in raw:
        if key.lower() in SENSITIVE_KEYS:
            raise ValueError(f"Do not store {key!r} in config files; use OBS_PASSWORD environment variable")
    return raw


def check_directory_and_space(directory: Path, min_free_gb: float = 5.0) -> dict[str, Any]:
    """Verify directory is writable and has sufficient free disk space."""
    directory.mkdir(parents=True, exist_ok=True)
    probe = directory / f".ueagent-write-test-{os.getpid()}.tmp"
    try:
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
    except OSError as exc:
        raise ValueError(f"Recording directory is not writable ({directory}): {exc}") from exc
    usage = shutil.disk_usage(directory)
    free_gb = round(usage.free / (1024**3), 2)
    if free_gb < min_free_gb:
        raise ValueError(f"Insufficient disk space in {directory}: {free_gb} GB free, need at least {min_free_gb} GB")
    return {"directory": str(directory.resolve()), "free_gb": free_gb}


class SessionTracker:
    """Persist structured state and human-readable log lines without ever logging secrets."""

    def __init__(self, run_dir: Path, session_dir: Path, mode: str, scene: str, hotkey_label: str | None = None):
        self.run_dir = run_dir.resolve()
        self.session_dir = session_dir.resolve()
        self.state_file = self.session_dir / "state.json"
        self.latest_file = self.run_dir / "latest-session.json"
        self.log_file = self.session_dir / "session.log"
        self.stop_signal_file = self.session_dir / "stop.signal"
        self.data: dict[str, Any] = {
            "session_dir": str(self.session_dir),
            "controller_pid": os.getpid(),
            "mode": mode,
            "scene": scene,
            "hotkey": hotkey_label,
            "state": "preparing",
            "state_label": STATE_LABELS["preparing"],
            "owned_recording": False,
            "stop_trigger_count": 0,
            "stop_called_count": 0,
            "elapsed_seconds": 0.0,
            "output_bytes": 0,
            "video": None,
            "verdict": None,
            "message": "",
            "next_step": "",
            "updated_at": _utc_now(),
        }
        self._flush()

    def _flush(self) -> None:
        self.data["updated_at"] = _utc_now()
        self.data["state_label"] = STATE_LABELS.get(self.data["state"], self.data["state"])
        _atomic_write_json(self.state_file, self.data)
        _atomic_write_json(self.latest_file, {
            "session_dir": str(self.session_dir),
            "state_file": str(self.state_file),
            "stop_signal_file": str(self.stop_signal_file),
            "controller_pid": self.data["controller_pid"],
            "mode": self.data["mode"],
            "state": self.data["state"],
            "state_label": self.data["state_label"],
            "owned_recording": self.data["owned_recording"],
            "updated_at": self.data["updated_at"],
        })

    def log(self, message: str, *, state: str | None = None, next_step: str | None = None, **fields: Any) -> None:
        if state is not None:
            self.data["state"] = state
        if next_step is not None:
            self.data["next_step"] = next_step
        for key, value in fields.items():
            if key.lower() not in SENSITIVE_KEYS:
                self.data[key] = value
        self.data["message"] = message
        self._flush()
        line = f"[{datetime.now().strftime('%H:%M:%S')}] [{self.data['state']}] {message}"
        with self.log_file.open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")
        print(line, flush=True)


class WindowsHotkeyListener:
    """Register a global Win32 hotkey that works even when the game window has foreground focus."""

    def __init__(self, spec: str, on_trigger: Callable[[], None]):
        self.mods, self.vk, self.display = parse_hotkey(spec)
        self.on_trigger = on_trigger
        self.registered = False
        self.error: str | None = None
        self._thread: threading.Thread | None = None
        self.thread_id: int | None = None
        self._ready = threading.Event()
        self._stop_event = threading.Event()

    def start(self) -> bool:
        if sys.platform != "win32":
            self.error = "Global hotkey is only supported on Windows"
            return False

        def _loop() -> None:
            from ctypes import wintypes

            user32 = ctypes.WinDLL("user32", use_last_error=True)
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            user32.RegisterHotKey.argtypes = (wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT)
            user32.RegisterHotKey.restype = wintypes.BOOL
            user32.UnregisterHotKey.argtypes = (wintypes.HWND, ctypes.c_int)
            user32.UnregisterHotKey.restype = wintypes.BOOL
            user32.PeekMessageW.argtypes = (
                ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT
            )
            user32.PeekMessageW.restype = wintypes.BOOL

            self.thread_id = int(kernel32.GetCurrentThreadId())
            if not user32.RegisterHotKey(None, 1, self.mods, self.vk):
                err = ctypes.get_last_error()
                self.error = f"RegisterHotKey({self.display}) failed (WinError {err})"
                self._ready.set()
                return
            self.registered = True
            self._ready.set()
            try:
                msg = wintypes.MSG()
                while not self._stop_event.is_set():
                    while user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
                        if msg.message == WM_HOTKEY and msg.wParam == 1:
                            self.on_trigger()
                    self._stop_event.wait(0.02)
            finally:
                user32.UnregisterHotKey(None, 1)

        self._thread = threading.Thread(target=_loop, name="ueagent-hotkey", daemon=True)
        self._thread.start()
        self._ready.wait(timeout=3.0)
        return self.registered

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=2.0)


def query_record_status(run_dir: Path) -> dict[str, Any]:
    """Read the latest interactive/sample recording session state under --run without switching to OBS."""
    latest = run_dir.resolve() / "latest-session.json"
    if not latest.is_file():
        return {
            "state": "idle",
            "state_label": STATE_LABELS["idle"],
            "message": "尚未开始录制",
            "run_dir": str(run_dir.resolve()),
        }
    pointer = json.loads(latest.read_text(encoding="utf-8"))
    state_file = Path(pointer["state_file"])
    data = json.loads(state_file.read_text(encoding="utf-8")) if state_file.is_file() else dict(pointer)
    alive = _pid_alive(data.get("controller_pid"))
    if data.get("state") in ACTIVE_STATES and not alive:
        data["state"] = "failed"
        data["state_label"] = STATE_LABELS["failed"]
        data["message"] = "录制控制进程已意外结束；请检查 session.log 与 OBS 输出目录确认原片状态"
    data["controller_alive"] = alive
    return data


def request_record_stop(run_dir: Path) -> dict[str, Any]:
    """Signal an active session owned by this tool to stop cleanly; never touch external OBS recordings."""
    status = query_record_status(run_dir)
    if status.get("state") not in {"preflight", "recording", "reconnecting", "stopping"} or not status.get("controller_alive"):
        return {
            "accepted": False,
            "state": status.get("state", "idle"),
            "state_label": status.get("state_label", STATE_LABELS["idle"]),
            "message": "当前没有由本工具启动且正在进行的录制；不会触碰 OBS 中其他录制",
        }
    if not status.get("owned_recording"):
        return {
            "accepted": False,
            "state": status.get("state"),
            "state_label": status.get("state_label"),
            "message": "当前会话尚未确认开录所有权；未触发停录",
        }
    signal_file = Path(status["session_dir"]) / "stop.signal"
    already_requested = signal_file.is_file()
    if not already_requested:
        signal_file.write_text(_utc_now(), encoding="utf-8")
    return {
        "accepted": True,
        "already_requested": already_requested,
        "state": status.get("state"),
        "state_label": status.get("state_label"),
        "message": "已重复收到停录请求，等待当前收尾完成（不会第二次停录）" if already_requested else "已发送停录信号，正在留尾收尾",
    }


def _windows_selector(target: dict[str, Any]) -> str:
    def encode(value: str) -> str:
        return value.replace("#", "#22").replace(":", "#3A")

    return ":".join(map(encode, (target["title"], "UnrealWindow", Path(target["executable"]).name)))


def prepare_obs_scene(
    client: Any,
    scene: str,
    target: dict[str, Any],
    *,
    capture_cursor: bool = True,
    with_audio: bool = True,
    preview_timeout: float = 60.0,
    tracker: SessionTracker | None = None,
) -> dict[str, Any]:
    """Non-destructively prepare a dedicated OBS scene for the exact target window without touching user settings."""
    if sys.platform != "win32":
        raise ValueError("--prepare-scene is currently supported on Windows only")
    if client.get_record_status().output_active:
        raise ValueError("OBS is already recording; refusing to touch scene or start a new recording")

    scenes = [item["sceneName"] for item in client.get_scene_list().scenes]
    if scene not in scenes:
        client.create_scene(scene)

    selector = _windows_selector(target)
    video_name = f"{scene}_Video"
    audio_name = f"{scene}_Audio"
    video_settings = {
        "capture_mode": "window",
        "window": selector,
        "priority": 1,
        "capture_cursor": bool(capture_cursor),
    }
    audio_settings = {
        "window": selector,
        "priority": 1,
    }

    existing_items = client.get_scene_item_list(scene).scene_items
    existing_by_name = {item["sourceName"]: item for item in existing_items}

    # Disable any stale unrelated items in this dedicated scene (never delete user's other scenes).
    for item in existing_items:
        if item["sourceName"] not in {video_name, audio_name}:
            client.remove_scene_item(scene, item["sceneItemId"])

    def _upsert_input(name: str, kind: str, settings: dict[str, Any]) -> None:
        if name in existing_by_name:
            client.set_input_settings(name, settings, True)
            client.set_scene_item_enabled(scene, existing_by_name[name]["sceneItemId"], True)
        else:
            try:
                client.create_input(scene, name, kind, settings, True)
            except Exception:
                # Input already exists in another scene; attach or update settings.
                client.set_input_settings(name, settings, True)
                client.create_scene_item(scene, name, True)

    _upsert_input(video_name, "game_capture", video_settings)
    if with_audio:
        _upsert_input(audio_name, "wasapi_process_output_capture", audio_settings)

    client.set_current_program_scene(scene)

    # Fit video to canvas once the game presents its first D3D12 frame.
    deadline = time.monotonic() + preview_timeout
    last_log = 0.0
    while True:
        try:
            obs_info = media_diagnostics.obs_target(client, scene, target)
            return obs_info
        except ValueError as exc:
            if "no captured surface" not in str(exc) or time.monotonic() >= deadline:
                raise
            now = time.monotonic()
            if tracker and now - last_log >= 10.0:
                tracker.log(f"等待游戏窗口呈现首帧画面（{target['title']}）...")
                last_log = now
            time.sleep(0.5)


def launch_and_wait_window(
    exe: Path,
    launch_args: list[str],
    *,
    timeout: float = 90.0,
    tracker: SessionTracker | None = None,
) -> tuple[subprocess.Popen[Any], dict[str, Any]]:
    """Launch the game executable without any input injection and wait for its exact UnrealWindow."""
    exe = exe.resolve(strict=True)
    before_pids = {w["pid"] for w in media_diagnostics.windows(exe)}
    if tracker:
        tracker.log(
            f"即将打开窗口：游戏主窗口（{exe.name} {' '.join(launch_args)}），请勿手动重复启动",
            next_step="等待游戏窗口加载完成并进入主菜单",
        )
    proc = subprocess.Popen([str(exe), *launch_args], cwd=str(exe.parent))
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise ValueError(f"Game process exited early with code {proc.returncode}")
        for win in media_diagnostics.windows(exe):
            if (win["pid"] == proc.pid or win["pid"] not in before_pids) and win.get("title", "").strip():
                target = media_diagnostics.unique_obs_window(exe, win["pid"], win["hwnd"])
                return proc, target
        time.sleep(0.5)
    raise ValueError(f"Timed out after {timeout:.0f}s waiting for visible UnrealWindow from {exe.name}")


def confirm_obs_recording_started(
    client: Any,
    *,
    timeout: float = 10.0,
    poll_interval: float = 0.25,
) -> tuple[float, int]:
    """Wait until OBS confirms output_active=True AND output_duration is strictly increasing with output_bytes > 0."""
    deadline = time.monotonic() + timeout
    first_duration: float | None = None
    while time.monotonic() < deadline:
        status = client.get_record_status()
        active = bool(getattr(status, "output_active", False))
        duration_ms = float(getattr(status, "output_duration", 0) or 0)
        output_bytes = int(getattr(status, "output_bytes", 0) or 0)
        if active:
            if first_duration is None:
                first_duration = duration_ms
            elif duration_ms > first_duration and output_bytes > 0:
                return duration_ms / 1000.0, output_bytes
        time.sleep(poll_interval)
    raise ValueError("OBS did not confirm active recording with growing duration and bytes; refusing to prompt play")


def _reconnect_obs(
    connect_fn: Callable[[], Any],
    *,
    tracker: SessionTracker,
    attempts: int = 8,
    base_delay: float = 0.5,
) -> Any:
    last_exc: Exception | None = None
    for idx in range(1, attempts + 1):
        tracker.log(
            f"OBS WebSocket 连接中断，正在第 {idx}/{attempts} 次重连并先核实 OBS 实际状态...",
            state="reconnecting",
        )
        time.sleep(min(base_delay * idx, 3.0))
        try:
            client = connect_fn()
            # Immediately query actual OBS state after reconnecting.
            client.get_record_status()
            return client
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
    raise ValueError(f"OBS WebSocket disconnect could not be recovered after {attempts} attempts: {last_exc}")


def run_interactive_record(
    *,
    connect_fn: Callable[[], Any],
    scene: str,
    run_dir: Path,
    dest: Path,
    info: dict[str, Any],
    exe: Path | None = None,
    pid: int | None = None,
    hwnd: int | None = None,
    launch_args: list[str] | None = None,
    hotkey: str | None = "ctrl+shift+f9",
    tail_seconds: float = 2.0,
    window_timeout: float = 90.0,
    preview_timeout: float = 60.0,
    prepare_scene: bool = False,
    capture_cursor: bool = True,
    with_audio: bool = True,
    min_free_gb: float = 5.0,
    poll_interval: float = 0.25,
    start_timeout: float = 10.0,
    analyze_output: bool = True,
    ffmpeg_path: str | None = None,
) -> dict[str, Any]:
    """Run an interactive player-controlled OBS recording session with strict guards and verification."""
    if hotkey and sys.platform != "win32":
        raise ValueError(
            "Global stop hotkeys are only supported and verified on Windows. "
            "On macOS/Linux, use fixed --seconds or pass --no-hotkey and stop with 'ueagent media record-stop'."
        )

    hotkey_display: str | None = None
    if hotkey:
        _, _, hotkey_display = parse_hotkey(hotkey)

    tracker = SessionTracker(run_dir, dest, mode="interactive", scene=scene, hotkey_label=hotkey_display)
    info.update(mode="interactive", scene=scene, hotkey=hotkey_display, tail_seconds=tail_seconds)

    stop_event = threading.Event()
    stop_lock = threading.Lock()
    stop_state = {"trigger_count": 0, "stop_called_count": 0, "reason": None}
    listener: WindowsHotkeyListener | None = None
    owned_recording = False
    interrupted_reason: str | None = None
    client: Any = None

    def _on_stop_signal(reason: str) -> None:
        with stop_lock:
            stop_state["trigger_count"] += 1
            tracker.data["stop_trigger_count"] = stop_state["trigger_count"]
            if not stop_event.is_set():
                stop_state["reason"] = reason
                stop_event.set()
                tracker.log(
                    f"收到停录请求（{reason}），保留 {tail_seconds:.1f} 秒收尾后自动停录...",
                    state="stopping",
                    next_step="请稍候，等待 OBS 写完文件并完成自动验收",
                )
            else:
                tracker.log(
                    f"已忽略重复停录请求（累计 {stop_state['trigger_count']} 次），不会触发第二次停录"
                )

    try:
        # 1. Check disk space & output directory writability.
        space_info = check_directory_and_space(run_dir, min_free_gb=min_free_gb)
        info["storage"] = space_info
        tracker.log(f"目录与磁盘空间检查通过：{space_info['directory']}（可用 {space_info['free_gb']} GB）")

        # 2. Connect to OBS and refuse immediately if OBS is already recording.
        client = connect_fn()
        initial_status = client.get_record_status()
        if getattr(initial_status, "output_active", False):
            raise ValueError("OBS is already recording; refusing to take over or stop an existing recording")

        if analyze_output:
            media_diagnostics.probe_executable()

        # 3. Resolve or launch exact game window.
        target: dict[str, Any] | None = None
        if exe is not None:
            if pid and hwnd:
                target = media_diagnostics.unique_obs_window(exe, pid, hwnd)
            elif launch_args is not None:
                _, target = launch_and_wait_window(exe, launch_args, timeout=window_timeout, tracker=tracker)
                pid, hwnd = target["pid"], target["hwnd"]
            else:
                matches = media_diagnostics.windows(exe)
                if len(matches) != 1:
                    raise ValueError(
                        f"Expected exactly 1 visible UnrealWindow for {exe.name}, found {len(matches)}. "
                        "Pass --pid and --hwnd or configure launch_args."
                    )
                target = media_diagnostics.unique_obs_window(exe, matches[0]["pid"], matches[0]["hwnd"])
                pid, hwnd = target["pid"], target["hwnd"]

            info["target"] = target
            tracker.log(f"已锁定游戏窗口：{target['title']} (PID={target['pid']}, HWND={target['hwnd']})")

            if prepare_scene:
                info["obs"] = prepare_obs_scene(
                    client,
                    scene,
                    target,
                    capture_cursor=capture_cursor,
                    with_audio=with_audio,
                    preview_timeout=preview_timeout,
                    tracker=tracker,
                )
            else:
                if client.get_current_program_scene().current_program_scene_name != scene:
                    raise ValueError(f"OBS must show the requested scene {scene!r} (or pass --prepare-scene)")
                info["obs"] = media_diagnostics.obs_target(client, scene, target)
            tracker.log(f"OBS 窗口绑定校验通过：场景={scene}，视频源={info['obs']['source']}")
        else:
            if client.get_current_program_scene().current_program_scene_name != scene:
                raise ValueError(f"OBS must be idle and show the requested scene {scene!r}")

        # 4. Register global stop hotkey on Windows (fallback to record-stop if registration fails).
        if hotkey:
            listener = WindowsHotkeyListener(hotkey, lambda: _on_stop_signal(f"热键 {hotkey_display}"))
            if listener.start():
                tracker.log(
                    f"全局停录热键已注册：{hotkey_display}（游戏前台有焦点时生效）",
                    hotkey_registered=True,
                    hotkey_thread_id=listener.thread_id,
                )
            else:
                tracker.log(
                    f"全局热键注册失败（{listener.error}）；已启用备用停录命令：ueagent media record-stop --run \"{run_dir}\"",
                    hotkey_registered=False,
                )

        # 5. Start OBS recording and wait for confirmed active + growing duration/bytes.
        client.start_record()
        owned_recording = True
        tracker.data["owned_recording"] = True
        elapsed_s, out_bytes = confirm_obs_recording_started(
            client, timeout=start_timeout, poll_interval=min(poll_interval, 0.25)
        )
        info["record_ack_ns"] = time.time_ns()
        stop_hint = f"按 {hotkey_display} 结束" if (listener and listener.registered) else f"运行 record-stop 或在聊天发「收工」结束"
        tracker.log(
            f"🔴 已开录，可以开始玩！（OBS 确认写入中：{elapsed_s:.2f}s / {out_bytes} bytes；{stop_hint}）",
            state="recording",
            elapsed_seconds=elapsed_s,
            output_bytes=out_bytes,
            next_step=f"现在请切到游戏开始试玩；结束后{stop_hint}",
        )

        # 6. Monitor recording until player requests stop (or OBS stops / game exits).
        while not stop_event.is_set():
            if tracker.stop_signal_file.is_file():
                _on_stop_signal("外部停录命令")
                break
            try:
                status = client.get_record_status()
            except Exception:  # noqa: BLE001
                client = _reconnect_obs(connect_fn, tracker=tracker)
                status = client.get_record_status()
                if not getattr(status, "output_active", False):
                    interrupted_reason = "OBS WebSocket 重连后发现录制已停止（未自动重开，已保留现场）"
                    tracker.log(interrupted_reason, state="finalizing")
                    break
                tracker.log("OBS WebSocket 已恢复，且确认原录制仍在持续进行中", state="recording")

            if not getattr(status, "output_active", False):
                interrupted_reason = "OBS 录制在收到停录信号前已外部停止（未自动重开，已保留现场）"
                tracker.log(interrupted_reason, state="finalizing")
                break

            tracker.data["elapsed_seconds"] = round(float(getattr(status, "output_duration", 0) or 0) / 1000.0, 2)
            tracker.data["output_bytes"] = int(getattr(status, "output_bytes", 0) or 0)
            tracker._flush()

            if exe is not None and pid and hwnd:
                try:
                    current_target = media_diagnostics.unique_obs_window(exe, pid, hwnd)
                    if current_target != info["target"]:
                        interrupted_reason = "游戏窗口标题或归属在录制中发生变化，保留已有素材"
                        tracker.log(interrupted_reason, state="stopping")
                        break
                except ValueError:
                    interrupted_reason = "游戏窗口已关闭或退出，正在安全收尾并保留已有素材"
                    tracker.log(interrupted_reason, state="stopping")
                    break

            stop_event.wait(timeout=poll_interval)

        # 7. Tail drain if stopped by player request.
        if stop_event.is_set() and tail_seconds > 0 and interrupted_reason is None:
            drain_end = time.monotonic() + tail_seconds
            while time.monotonic() < drain_end:
                time.sleep(min(0.1, max(0.0, drain_end - time.monotonic())))

        # 8. Idempotent single StopRecord call (only if we own it and OBS is still active).
        if owned_recording:
            try:
                status = client.get_record_status()
            except Exception:  # noqa: BLE001
                client = _reconnect_obs(connect_fn, tracker=tracker)
                status = client.get_record_status()

            if getattr(status, "output_active", False) and stop_state["stop_called_count"] == 0:
                tracker.log("正在停止 OBS 录制并等待文件落盘...", state="finalizing")
                stop_state["stop_called_count"] += 1
                tracker.data["stop_called_count"] = stop_state["stop_called_count"]
                stop_resp = client.stop_record()
                info["video"] = getattr(stop_resp, "output_path", None)

        info["stop_trigger_count"] = stop_state["trigger_count"]
        info["stop_called_count"] = stop_state["stop_called_count"]
        if interrupted_reason:
            info["interrupted_reason"] = interrupted_reason

        # 9. Verify output file & run media_diagnostics.analyze.
        video_path = Path(info["video"]) if info.get("video") else None
        if not video_path:
            raise ValueError("OBS stopped without returning a recording file path; check OBS output directory and logs")

        media_diagnostics.wait_for_obs_output(video_path)
        info["video"] = str(video_path)
        tracker.data["video"] = str(video_path)

        review_reasons: list[str] = []
        if interrupted_reason:
            review_reasons.append(interrupted_reason)

        if analyze_output:
            if ffmpeg_path is None:
                import imageio_ffmpeg

                ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()
            media_diagnostics.analyze(ffmpeg_path, video_path, dest, info)
            duration = float(info["metadata"]["seconds"])
            streams = info["metadata"]["streams"]
            has_audio = any(s["codec_type"] == "audio" for s in streams)
            if with_audio and not has_audio:
                review_reasons.append("输出文件缺少音轨")
            for event in info.get("detections", []):
                black = re.search(r"black_duration:([0-9.]+)", event)
                if black and float(black[1]) >= duration * 0.95:
                    review_reasons.append("录制画面几乎全程黑屏")
                    break
            if has_audio:
                silence_total = sum(
                    float(m[1])
                    for event in info.get("detections", [])
                    if (m := re.search(r"silence_duration:([0-9.]+)", event))
                )
                if duration > 2.0 and silence_total >= duration * 0.98:
                    review_reasons.append("音轨全程静音（请确认游戏内是否有发声操作或音频源是否绑定正确）")

        if review_reasons:
            info["verdict"] = "needs_review"
            info["review_reasons"] = review_reasons
            tracker.log(
                f"录制已落盘但需人工复核（{'；'.join(review_reasons)}）：{video_path}",
                state="needs_review",
                verdict="needs_review",
                next_step="请先回看原片与 contact.png，确认无误再采用；不会覆盖之前的合格原片",
            )
        else:
            info["verdict"] = "PASS"
            dur = info.get("metadata", {}).get("seconds", tracker.data.get("elapsed_seconds", 0.0))
            sha = info.get("sha256", "")
            tracker.log(
                f"录制完成并通过解码检查：{video_path}（时长 {dur:.2f}s，SHA-256={sha[:12]}...）",
                state="done",
                verdict="PASS",
                next_step="可回看成片或开始下一段录制",
            )
        return info

    except Exception as exc:  # noqa: BLE001
        info["verdict"] = "failed"
        info["error"] = str(exc)
        preserved = bool(info.get("video") and Path(info["video"]).is_file())
        tracker.log(
            f"录制中止：{exc}（原片是否保住：{'是 -> ' + str(info['video']) if preserved else '无有效新文件'}）",
            state="failed",
            verdict="failed",
            next_step="请按上方失败原因修复后再重试，已有合格原片未被改动",
        )
        raise
    finally:
        if listener is not None:
            listener.stop()
