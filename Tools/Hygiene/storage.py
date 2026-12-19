"""Resolve storage settings for the machine and the selected Unreal project."""

import json
import os
from pathlib import Path
import shutil
import tempfile
import time
import subprocess
from contextlib import ExitStack


def rotation_access(path):
    """Request DELETE access without marking the file for deletion or excluding readers."""
    import ctypes
    from ctypes import wintypes

    api = ctypes.WinDLL("kernel32", use_last_error=True)
    create = api.CreateFileW
    create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                       wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    create.restype = wintypes.HANDLE
    handle = create(str(path), 0x10000, 7, None, 3, 0, None)
    if handle == wintypes.HANDLE(-1).value:
        error = ctypes.get_last_error()
        if error in (2, 3):
            return
        reason = {5: "delete access denied", 32: "sharing violation", 33: "lock violation"}
        raise OSError(f"Cannot rotate {path}: {reason.get(error, 'open failed')} (Win32 {error})")
    api.CloseHandle(wintypes.HANDLE(handle))


def build_logs(run, engine):
    """Allocate private text logs. UE 5.8 installed UBT also rotates a global UBA trace."""
    logs = run / "native-logs"
    logs.mkdir()
    with tempfile.NamedTemporaryFile(dir=logs):
        pass
    version = json.loads((engine / "Build/Build.version").read_text(encoding="utf-8-sig"))
    if (os.name == "nt" and (version["MajorVersion"], version["MinorVersion"]) == (5, 8)
            and (engine / "Build/InstalledBuild.txt").exists()):
        rotation_access(Path(os.environ["LOCALAPPDATA"]) / "UnrealBuildTool/Trace.uba")
    return logs


DEFAULTS = {"reserveGiB": 20, "targetFreeGiB": 50, "recordByDefault": False,
            "keepPlayablePackages": 1, "reuseCompatibleLabs": True, "autoPruneOwnedScratch": True,
            "keepSuccessfulLogs": 2, "packagePeakGiB": 30,
            "buildPolicy": "auto", "maxParallelActions": 0, "resourceMonitor": "standard",
            "pressureAction": "warn", "allowHeavyOverlap": False, "serialTargets": False}


def machine_root():
    return Path(os.environ.get("LOCALAPPDATA", Path.home() / ".config")) / "UEAgentDevKit"


def policy(project=None):
    settings = DEFAULTS.copy()
    paths = [machine_root() / "storage.json"]
    if project:
        paths.append(project.parent / "Config/UEAgentStorage.json")
    for path in paths:
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            if not isinstance(data, dict):
                raise ValueError(f"Expected a JSON object in {path}")
            for key, value in data.items():
                if key not in DEFAULTS or type(value) is not type(DEFAULTS[key]):
                    raise ValueError(f"Invalid storage setting {key} in {path}")
                settings[key] = value
    # Older installations may still request "stop". Keep the file intact and
    # apply the current advisory-only behavior to the effective settings.
    if settings["pressureAction"] == "stop":
        settings["pressureAction"] = "warn"
    for key, env in (("reserveGiB", "UEAGENT_RESERVE_GIB"), ("targetFreeGiB", "UEAGENT_TARGET_GIB")):
        if env in os.environ:
            settings[key] = int(os.environ[env])
        if settings[key] < 0:
            raise ValueError(f"Negative {key}")
    if settings["keepPlayablePackages"] < 1:
        raise ValueError("At least one accepted package must be retained")
    if settings["keepSuccessfulLogs"] < 1 or settings["packagePeakGiB"] < 1:
        raise ValueError("Log retention and package peak must be positive")
    return settings


class VolumeBudget:
    """Sample the volumes used by a native build, including the host temp directory."""

    def __init__(self, project, run, *extra_volumes):
        from .jobs import fingerprint
        self.writers = {fingerprint(path.resolve()) for path in (project.parent, run)}
        self.settings = policy(project)
        self.volumes = {}
        for path in (project.parent, run, Path(tempfile.gettempdir()), *extra_volumes):
            self.volumes.setdefault(path.stat().st_dev, path)
        self.minimum = {}
        self.initial = {}
        self.started = time.monotonic()
        self.locks = ExitStack()

    def acquire(self):
        """Exclude writers to the same project or output directory."""
        directory = Path(os.environ.get("LOCALAPPDATA", tempfile.gettempdir())) / "UEAgentDevKit/locks"
        directory.mkdir(parents=True, exist_ok=True)
        try:
            for writer in sorted(self.writers):
                handle = self.locks.enter_context((directory / f"writer-{writer}.lock").open("a+b"))
                if os.name == "nt":
                    import msvcrt

                    handle.seek(0)
                    msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl

                    fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            self.close()
            raise ValueError(f"Cannot reserve output directories: {exc}") from exc

    def close(self):
        self.locks.close()

    def measurements(self):
        volumes = {}
        for key, initial in self.initial.items():
            final = shutil.disk_usage(key).free
            minimum = min(final, self.minimum[key])
            volumes[key] = dict(initial_free=initial, final_free=final, minimum_sampled_free=minimum,
                                net_used_delta=initial-final, sampled_peak_delta=initial-minimum)
        return dict(elapsed_seconds=time.monotonic() - self.started, volumes=volumes)

    def check(self, estimate=0):
        for path in self.volumes.values():
            free = shutil.disk_usage(path).free
            key = str(path)
            self.initial.setdefault(key, free)
            self.minimum[key] = min(free, self.minimum.get(key, free))
            if free - estimate < self.settings["reserveGiB"] * 1024**3:
                raise ValueError(f"Storage reserve reached on volume containing {path}")

    def wait(self, process, timeout):
        deadline = time.monotonic() + timeout
        while True:
            self.check()
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise subprocess.TimeoutExpired(process.args, timeout)
            try:
                return process.wait(min(2, remaining))
            except subprocess.TimeoutExpired:
                pass
