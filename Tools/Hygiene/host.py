"""Bounded read-only probes. Never invoke UBT or walk an asset tree."""
import ctypes as ct
from functools import lru_cache
import itertools
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import time

try:
    import psutil
except ImportError:
    psutil = None

UNKNOWN = "unknown"
GIB = 1024 ** 3
COMPILERS = {"cl", "clang", "clang++", "link", "lld-link"}
HEAVY = COMPILERS | {"unrealbuildtool", "automationtool", "shadercompileworker",
                     "unrealeditor", "unrealeditor-cmd", "unrealinsights", "obs64",
                     "obs", "ubaagent", "metal", "xcodebuild"}


def attempt(fn):
    try:
        value = fn()
        return value if value is not None else UNKNOWN
    except Exception:
        # Permissions and unavailable devices can break individual probes.
        return UNKNOWN


def output(*args):
    return subprocess.check_output(args, stderr=subprocess.DEVNULL, timeout=2,
                                   creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def windows_commit():
    from ctypes.wintypes import DWORD
    size = ct.c_size_t

    class Info(ct.Structure):
        _fields_ = [("cb", DWORD), ("total", size), ("limit", size),
                    ("other", size * 7), ("page", size), ("counts", DWORD * 3)]

    info = Info()
    info.cb = ct.sizeof(info)
    if not ct.windll.psapi.GetPerformanceInfo(ct.byref(info), info.cb):
        raise OSError("GetPerformanceInfo failed")
    return info.total * info.page, info.limit * info.page


def busy():
    rows = []
    for p in psutil.process_iter(["name"]):
        try:
            name = (p.info["name"] or "").lower().removesuffix(".exe")
            if name == "dotnet":
                name = next((Path(arg).stem.lower() for arg in p.cmdline()[1:4]
                             if Path(arg).name.lower() in {"unrealbuildtool.dll", "automationtool.dll"}), "")
            if name in HEAVY:
                rows.append(dict(name=name, pid=p.pid, rss=attempt(lambda: p.memory_info().rss)))
        except (psutil.Error, OSError):
            continue
    return rows


def sample():
    vm = attempt(lambda: psutil.virtual_memory())
    data = dict(at=time.time(), platform=sys.platform, physical=getattr(vm, "total", UNKNOWN),
                available=getattr(vm, "available", UNKNOWN), pressure=UNKNOWN,
                commit=UNKNOWN, commit_limit=UNKNOWN, swap_used=UNKNOWN, swap_out=UNKNOWN,
                cpu_pct=attempt(lambda: psutil.cpu_percent(interval=0.05)),
                disk_latency_ms=UNKNOWN, disk_queue=UNKNOWN, compiler_rss=UNKNOWN)
    if sys.platform == "darwin":
        swap = attempt(lambda: psutil.swap_memory())
        data.update(swap_used=getattr(swap, "used", UNKNOWN), swap_out=getattr(swap, "sout", UNKNOWN),
                    pressure=attempt(lambda: {1: "normal", 2: "warning", 4: "critical"}[int(
                        output("/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level"))]))
    elif sys.platform == "win32":
        result = attempt(windows_commit)
        if result != UNKNOWN:
            data["commit"], data["commit_limit"] = result
        data["physical_used_pct"] = getattr(vm, "percent", UNKNOWN)
    jobs = attempt(busy)
    if jobs != UNKNOWN:
        compilers = [r["rss"] for r in jobs if r["name"] in COMPILERS]
        if UNKNOWN not in compilers:
            data["compiler_rss"] = sum(compilers)
    data["processes"] = jobs
    return data


@lru_cache(maxsize=16)
def mac_disk(mount):
    return plistlib.loads(output("/usr/sbin/diskutil", "info", "-plist", str(mount)))


def devices():
    if sys.platform != "win32":
        return {}
    script = r"""$ErrorActionPreference='Stop'
    $rows = @(Get-Partition | Where-Object DriveLetter | ForEach-Object {
      $disk = Get-Disk -Number $_.DiskNumber
      [pscustomobject]@{drive=[string]$_.DriveLetter;bus=[string]$disk.BusType}
    })
    ConvertTo-Json -InputObject $rows -Compress"""
    return {row["drive"].upper(): row["bus"] for row in json.loads(output(
        "powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script))}


def volume(path, inventory):
    path = Path(path).resolve()
    while not path.exists() and path.parent != path:
        path = path.parent
    mount = path
    # Path.is_mount() does not support Windows on Python 3.11.
    while mount != mount.parent and not os.path.ismount(mount):
        mount = mount.parent
    result = dict(volume=str(mount), free=shutil.disk_usage(path).free, bus=UNKNOWN,
                  external=UNKNOWN, medium=UNKNOWN)
    if inventory is None:
        return result
    if sys.platform == "win32":
        bus = inventory.get(mount.drive.rstrip(":").upper(), UNKNOWN)
        result["bus"] = bus
        if bus in {"USB", "SD", "MMC", "1394"}:
            result["external"] = True
        elif bus in {"NVMe", "SATA", "ATA"}:
            result["external"] = False
    elif sys.platform == "darwin":
        disk = attempt(lambda: mac_disk(mount))
        if isinstance(disk, dict):
            result["bus"] = disk.get("BusProtocol", UNKNOWN)
            if isinstance(disk.get("Internal"), bool):
                result["external"] = not disk["Internal"]
            if isinstance(disk.get("SolidState"), bool):
                result["medium"] = "ssd" if disk["SolidState"] else "rotational"
    return result


def artifacts(project, target, config):
    """Look only at target-specific metadata and bounded shared PCH directories."""
    platform, arch = ("Mac", "arm64") if sys.platform == "darwin" else ("Win64", "x64")
    base = project.parent / "Intermediate/Build" / platform
    dirs = [base / suffix / target / config for suffix in (arch, "")]
    module = "UnrealEd" if target.endswith("Editor") else "Engine"
    found = False
    for folder in dirs:
        for directory in (folder / module, folder):
            if directory.is_dir():
                with os.scandir(directory) as entries:
                    for entry in itertools.islice(entries, 128):
                        if entry.name.endswith((".pch", ".gch")) and entry.stat().st_size:
                            found = True
    return dict(intermediate=any(d.is_dir() for d in dirs), pch="candidate" if found else "not_seen",
                makefile=any((d / "Makefile.bin").is_file() for d in dirs))


def inspect_inputs(request, *, diagnostics=True):
    from Tools.environment import find_engine, read_json
    project = Path(request["project"])
    engine = request["engine"]
    if not engine:
        engine = attempt(lambda: str(find_engine(read_json(project)["EngineAssociation"], None)))
    version = attempt(lambda: read_json(Path(engine) / "Engine/Build/Build.version")) if engine != UNKNOWN else UNKNOWN
    if isinstance(version, dict):
        version = attempt(lambda: ".".join(str(version[k]) for k in ("MajorVersion", "MinorVersion", "PatchVersion")))
    paths = dict(project=project.parent, engine=engine, output=request["output"],
                 temp=os.getenv("TEMP") or os.getenv("TMPDIR") or "/tmp",
                 cache=os.getenv("UE-LocalDataCachePath", UNKNOWN))
    if sys.platform == "win32" and os.getenv("ProgramData"):
        paths["uba_default"] = str(Path(os.environ["ProgramData"]) / "Epic/UnrealBuildAccelerator")
    inventory = attempt(devices) if diagnostics else None
    volumes = {}
    for key, path in paths.items():
        if path != UNKNOWN:
            volumes[key] = attempt(lambda: volume(path, {} if inventory == UNKNOWN else inventory))
    if not diagnostics:
        return dict(version=version, volumes=volumes, probe=UNKNOWN, error="optional host probe unavailable")
    readings = attempt(sample)
    targets = {t: attempt(lambda: artifacts(project, t, config)) for t, config in request["targets"].items()}
    msvc = os.getenv("VCToolsVersion", "")
    toolchain = "MSVC environment " + msvc if msvc and msvc.replace(".", "").isdigit() else UNKNOWN
    return dict(version=version, toolchain=toolchain, executor=UNKNOWN, unity=UNKNOWN, adaptive_unity=UNKNOWN,
                estimated_actions=UNKNOWN, volumes=volumes, artifacts=targets,
                cores=attempt(lambda: psutil.cpu_count(logical=False)), logical=os.cpu_count() or UNKNOWN,
                **(readings if isinstance(readings, dict) else {}))


def probe(project, engine, output_dir, targets):
    # Bound total wall time even if a removable volume or a native API stalls.
    request = dict(project=str(project), engine=str(engine) if engine else None,
                   output=str(output_dir), targets=targets)
    try:
        return json.loads(subprocess.check_output(
            [sys.executable, "-B", "-m", "Tools.Hygiene.host"], input=json.dumps(request).encode(),
            cwd=Path(__file__).resolve().parents[2], timeout=8, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)))
    except (OSError, ValueError, subprocess.SubprocessError):
        return inspect_inputs(request, diagnostics=False)


class WindowsCounters:
    """English PDH names work on localized Windows. Never enable missing counters."""
    names = {
        "pages_in_s": (r"\Memory\Pages Input/sec", 1),
        "disk_latency_ms": (r"\PhysicalDisk(_Total)\Avg. Disk sec/Transfer", 1000),
        "disk_queue": (r"\PhysicalDisk(_Total)\Current Disk Queue Length", 1),
    }

    def __init__(self):
        self.query = ct.c_void_p()
        self.handles = {}
        self.pdh = ct.windll.pdh
        if self.pdh.PdhOpenQueryW(None, 0, ct.byref(self.query)):
            raise OSError("PDH not available")
        for key, (name, _) in self.names.items():
            handle = ct.c_void_p()
            if not self.pdh.PdhAddEnglishCounterW(self.query, name, 0, ct.byref(handle)):
                self.handles[key] = handle
        self.pdh.PdhCollectQueryData(self.query)

    def read(self):
        class Value(ct.Structure):
            _fields_ = [("status", ct.c_uint32), ("value", ct.c_double)]

        data = dict.fromkeys(self.names, UNKNOWN)
        if not self.pdh.PdhCollectQueryData(self.query):
            for key, handle in self.handles.items():
                result = Value()
                if not self.pdh.PdhGetFormattedCounterValue(handle, 0x200, None, ct.byref(result)):
                    if result.status in (0, 1):
                        data[key] = round(result.value * self.names[key][1], 3)
        return data

    def close(self):
        self.pdh.PdhCloseQuery(self.query)



if __name__ == "__main__":
    print(json.dumps(inspect_inputs(json.load(sys.stdin))))
