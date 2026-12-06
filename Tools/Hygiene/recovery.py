"""Archive and release only allowlisted scratch from completed, owned recording runs."""

import ctypes
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import uuid
import tempfile
import zipfile
from pathlib import Path
from contextlib import contextmanager

from Tools.Hygiene.audit import digest, files, git

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ART = ROOT / "Artifacts" if (ROOT / "pyproject.toml").is_file() else Path(
    os.environ.get("LOCALAPPDATA", Path.home())
) / "UEAgentDevKit" / "Artifacts"
ART = Path(os.environ.get("UEAGENT_ARTIFACTS", DEFAULT_ART)).expanduser().resolve()


def guarded(path):
    path = Path(os.path.abspath(path))
    if not path.is_relative_to(ART) or any(
        p.is_symlink() or getattr(p.lstat(), "st_file_attributes", 0) & 1024
        for p in [path, *path.parents]
        if p.exists() or p.is_symlink()
    ):
        raise ValueError("Outside owned directory or reparse point: " + str(path))
    return path


def checked_run(run):
    run = guarded(run)
    if run.parent != ART / "Runs" or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*-\d+", run.name):
        raise ValueError("Expected an owned recording run")
    meta = json.loads(guarded(run / "lifecycle.json").read_text(encoding="utf8"))
    result = json.loads(guarded(run / "result.json").read_text(encoding="utf8"))
    if "video" in result:
        video = Path(result["video"])
    else:
        # Older recorders identified their output only by its digest.
        candidates = list(run.glob("*.mp4"))
        if len(candidates) != 1:
            raise ValueError("Cannot identify the recording output")
        video = Path(candidates[0].name)
    if (meta["id"] != run.name or meta["kind"] != run.name.split("-")[0]
            or meta["state"] != "PASS" or result["status"] != "PASS"
            or video.name != str(video) or video.suffix.lower() != ".mp4"
            or digest(guarded(run / video)) != result["sha256"]):
        raise ValueError("Active, failed or unverified recording")
    return run


def scratch(run, rel):
    if Path(rel).is_absolute() or ":" in rel or ".." in Path(rel).parts:
        raise ValueError("Expected a relative path inside the run")
    p = guarded(run / rel)
    relative = p.relative_to(run)
    if any((a / ".git").exists() for a in p.parents if a.is_relative_to(run)):
        raise ValueError("Nested Git workspace is protected")
    raw = Path("copy/Saved/LiveCapture") / run.name.split("-")[1] / "video.bgra"
    allowed = relative == raw or (
        relative.is_relative_to("copy/Intermediate/Build")
        and p.suffix.lower() in {".pch", ".obj"}
    )
    if not allowed or (p.exists() and (not p.is_file() or p.stat().st_nlink != 1)):
        raise ValueError("Protected or linked file: " + str(p))
    return p


def check_git_protection(p):
    # A tool installation normally owns an artifact directory outside Git.
    probe = subprocess.run(["git", "-C", str(p.parent), "rev-parse", "--show-toplevel"],
                           env=dict(os.environ, LC_ALL="C"), capture_output=True)
    if probe.returncode:
        if b"not a git repository" in probe.stderr and not any(
                (folder / ".git").exists() for folder in p.parents):
            return
        raise ValueError("Cannot establish Git ownership of recording scratch")
    root = Path(os.fsdecode(probe.stdout.strip())).resolve()
    if not p.is_relative_to(root):
        raise ValueError("Git working tree identity changed")
    name = p.relative_to(root).as_posix()
    if git(root, "ls-files", "-z", "--", name) or not git(
        root, "check-ignore", "--", name
    ):
        raise ValueError("Only ignored, untracked DevKit scratch is eligible")


def plan(run):
    run = checked_run(run)
    errors = []
    candidates = []
    raw = run / "copy/Saved/LiveCapture" / run.name.split("-")[1] / "video.bgra"
    if guarded(raw).is_file():
        candidates.append(raw)
    tmp = guarded(run / "copy/Intermediate/Build")
    if tmp.is_dir():
        candidates.extend(
            p for p, _ in files(tmp, errors) if p.suffix.lower() in {".obj", ".pch"}
        )
    if errors:
        raise ValueError(str(errors))
    entries = []
    for p in candidates:
        rel = str(p.relative_to(run))
        p = scratch(run, rel)
        entries.append(
            dict(
                path=rel,
                bytes=p.stat().st_size,
                allocated_bytes=allocated(p),
                sha256=digest(p),
                reason="capture buffer or compiler intermediate",
                risk="regeneration costs time",
                restore="hygiene restore",
            )
        )
    return dict(run=str(run), entries=entries)


def allocated(path):
    if os.name != "nt":
        return path.stat().st_blocks * 512

    from ctypes import wintypes as w
    import msvcrt

    class Standard(ctypes.Structure):
        _fields_ = [
            ("allocation", ctypes.c_int64),
            ("end", ctypes.c_int64),
            ("links", w.DWORD),
            ("pending", ctypes.c_byte),
            ("directory", ctypes.c_byte),
        ]

    info = Standard()
    query = ctypes.WinDLL("kernel32", use_last_error=True).GetFileInformationByHandleEx
    query.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
    with path.open("rb") as src:
        if not query(
            msvcrt.get_osfhandle(src.fileno()),
            1,
            ctypes.byref(info),
            ctypes.sizeof(info),
        ):
            raise ctypes.WinError(ctypes.get_last_error())
    return info.allocation


@contextmanager
def locked(p):
    if sys.platform == "darwin":
        import fcntl

        p = guarded(p)
        with os.fdopen(os.open(p, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
            fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            original = os.fstat(stream.fileno())
            if not stat.S_ISREG(original.st_mode) or original.st_nlink != 1:
                raise ValueError("Expected an unlinked regular scratch file")

            def check_handles(path):
                result = subprocess.run(["/usr/sbin/lsof", "-t", "--", str(path)], capture_output=True,
                                        text=True, timeout=15)
                if result.stderr or result.returncode not in (0, 1) or set(result.stdout.split()) - {str(os.getpid())}:
                    raise ValueError("Potential active scratch reader or writer")

            def remove():
                check_handles(p)
                # POSIX locks are advisory. Stage the entry atomically and verify the moved inode.
                parent = Path(tempfile.mkdtemp(prefix=".ueagent-release-", dir=p.parent))
                staged = parent / p.name
                try:
                    current = p.lstat()
                    if not os.path.samestat(current, original) or current.st_nlink != 1:
                        raise ValueError("Scratch identity changed")
                    p.rename(staged)
                    try:
                        moved = staged.lstat()
                        if (not os.path.samestat(moved, original) or moved.st_nlink != 1
                                or (moved.st_size, moved.st_mtime_ns) != (original.st_size, original.st_mtime_ns)):
                            raise ValueError("Scratch changed during release")
                        check_handles(staged)
                    except (OSError, ValueError, subprocess.SubprocessError):
                        os.link(staged, p, follow_symlinks=False)
                        staged.unlink()
                        raise
                    staged.unlink()
                finally:
                    if not staged.exists() and not staged.is_symlink():
                        parent.rmdir()
            yield stream, remove
        return

    # Deny concurrent opens and delete the very same verified NT handle.
    from ctypes import wintypes as w
    import msvcrt

    k = ctypes.WinDLL("kernel32", use_last_error=True)
    create = k.CreateFileW
    create.argtypes = [
        w.LPCWSTR,
        w.DWORD,
        w.DWORD,
        ctypes.c_void_p,
        w.DWORD,
        w.DWORD,
        w.HANDLE,
    ]
    create.restype = w.HANDLE
    handle = create(str(p), 0x80010000, 0, None, 3, 0x00200000, None)
    if handle == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    with os.fdopen(fd, "rb") as stream:
        final_path = k.GetFinalPathNameByHandleW
        final_path.argtypes = [w.HANDLE, w.LPWSTR, w.DWORD, w.DWORD]
        final_path.restype = w.DWORD
        buffer = ctypes.create_unicode_buffer(32768)
        count = final_path(handle, buffer, len(buffer), 0)
        if not 0 < count < len(buffer):
            raise ctypes.WinError(ctypes.get_last_error())
        actual = Path(buffer.value.removeprefix("\\\\?\\"))
        if actual != p or os.fstat(fd).st_nlink != 1:
            raise ValueError("Opened file identity changed; keeping original")

        def remove():
            flag = ctypes.c_ubyte(1)
            method = k.SetFileInformationByHandle
            method.argtypes = [w.HANDLE, ctypes.c_int, ctypes.c_void_p, w.DWORD]
            if not method(handle, 4, ctypes.byref(flag), 1):
                raise ctypes.WinError(ctypes.get_last_error())

        yield stream, remove


def operate(action, plan_path, approval=None):
    payload = plan_path.read_bytes()
    doc = json.loads(payload)
    run = checked_run(Path(doc["run"]))
    if action == "release" and (
        not approval or hashlib.sha256(payload).hexdigest() != approval
    ):
        raise ValueError("Release requires approval of this plan SHA-256")
    if action == "release":
        check_idle(run)
    vault = guarded(ART / "HygieneVault")
    if action == "archive":
        vault.mkdir(exist_ok=True)
    done = 0
    before = shutil.disk_usage(run).free
    for row in doc["entries"]:
        key = row["sha256"]
        if not re.fullmatch(r"[0-9a-f]{64}", key):
            raise ValueError("Invalid object hash")
        p = scratch(run, row["path"])
        obj = guarded(vault / (key + ".zip"))
        if action == "archive" and not obj.exists():
            temp = vault / (uuid.uuid4().hex + ".tmp")
            try:
                with zipfile.ZipFile(
                    temp, "x", zipfile.ZIP_DEFLATED, compresslevel=1
                ) as z:
                    z.write(p, "data")
                with zipfile.ZipFile(temp) as z, z.open("data") as s:
                    if hashlib.file_digest(s, "sha256").hexdigest() != key:
                        raise ValueError("Source changed during archive")
                os.replace(temp, obj)
            finally:
                temp.unlink(missing_ok=True)
        with zipfile.ZipFile(obj) as z, z.open("data") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != key:
                raise ValueError("Archive verification failed")
        if action == "restore" and not p.exists():
            # Publish atomically without replacing another writer's file.
            p.parent.mkdir(parents=True, exist_ok=True)
            temp = p.parent / uuid.uuid4().hex
            try:
                with (
                    zipfile.ZipFile(obj) as z,
                    z.open("data") as src,
                    temp.open("xb") as out,
                ):
                    shutil.copyfileobj(src, out)
                if digest(temp) != key:
                    raise ValueError("Restored hash mismatch")
                if os.name == "nt":
                    temp.rename(p)
                else:
                    os.link(temp, p, follow_symlinks=False)
            finally:
                temp.unlink(missing_ok=True)
        if action == "release" and p.exists():
            check_git_protection(p)
            with tempfile.TemporaryDirectory(dir=vault) as directory:
                restored = Path(directory) / "restored"
                with (
                    zipfile.ZipFile(obj) as z,
                    z.open("data") as src,
                    restored.open("xb") as dst,
                ):
                    shutil.copyfileobj(src, dst)
                if digest(restored) != key:
                    raise ValueError("Disk restore validation failed")
            check_idle(run)
            check_git_protection(p)
            with locked(p) as (src, remove):
                if hashlib.file_digest(src, "sha256").hexdigest() != key:
                    raise ValueError("File changed after approval")
                remove()
        if action == "restore" and digest(p) != key:
            raise ValueError("Existing restore destination differs")
        done += 1
    return dict(
        action=action,
        run=str(run),
        plan=str(plan_path.resolve()),
        plan_sha256=hashlib.sha256(payload).hexdigest(),
        archive_objects=[row["sha256"] for row in doc["entries"]],
        verified_objects=done,
        volume_free_delta=shutil.disk_usage(run).free - before,
    )


def check_idle(run):
    if sys.platform == "darwin":
        import psutil

        names = re.compile(r"^(UnrealEditor.*|UnrealBuildTool|AutomationTool|dotnet|clang.*|UnrealPak|ShaderCompileWorker|ffmpeg.*|Uba.*)$", re.I)
        for proc in psutil.process_iter(("name", "cmdline")):
            name = proc.info["name"] or ""
            if names.fullmatch(name):
                command = proc.info["cmdline"]
                if not command or any(str(run) in arg for arg in command):
                    raise ValueError("Potential active writer: " + name)
        return

    query = """$ErrorActionPreference='Stop'
$p=@(Get-CimInstance Win32_Process | Where-Object {$_.Name -match '^(UnrealEditor.*|UnrealBuildTool|AutomationTool|dotnet|cl|link|ffmpeg.*|UnrealPak|ShaderCompileWorker|Uba.*)[.]exe$'} | Select-Object Name,CommandLine)
ConvertTo-Json -InputObject $p -Compress"""
    raw = subprocess.check_output(
        ["powershell.exe", "-NoProfile", "-Command", query], timeout=60
    )
    for p in json.loads(raw):
        cmd = (p["CommandLine"] or "").replace("/", "\\").lower()
        if (
            not cmd
            or str(run).lower() in cmd
            or p["Name"].lower() in {"cl.exe", "link.exe", "unrealbuildtool.exe"}
        ):
            raise ValueError("Potential active writer: " + p["Name"])
