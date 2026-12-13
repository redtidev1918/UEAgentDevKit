"""Read-only Unreal project inspection."""
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def command(*args):
    return subprocess.check_output(args, text=True, encoding="utf-8", errors="replace", timeout=30).strip()


def find_engine(association, explicit):
    if explicit or os.getenv("UE5_ROOT"):
        return Path(explicit or os.environ["UE5_ROOT"]).resolve()
    if sys.platform == "darwin":
        from configparser import ConfigParser

        epic = Path.home() / "Library/Application Support/Epic"
        installs = ConfigParser(interpolation=None, delimiters=("=",), strict=False)
        installs.read(epic / "UnrealEngine/Install.ini", encoding="utf-8-sig")
        registered = installs["Installations"] if installs.has_section("Installations") else {}
        numeric = re.fullmatch(r"\d+\.\d+", association)
        candidates = set()
        registered_roots = []
        if numeric:
            app = "UE_" + association
            default = Path("/Users/Shared/Epic Games") / app
            manifest = epic / "UnrealEngineLauncher/LauncherInstalled.dat"
            if (default / "Engine/Build/Build.version").is_file():
                candidates.add(default.resolve())
            if manifest.is_file():
                for entry in read_json(manifest).get("InstallationList", []):
                    location = entry.get("InstallLocation")
                    if entry.get("AppName") == app and location and Path(location).is_absolute():
                        root = Path(location).resolve()
                        if (root / "Engine/Build/Build.version").is_file():
                            candidates.add(root)
            journal = epic.parent / "com.epicgames.eglv2/installations.jsonl"
            if journal.is_file():
                latest = {}
                for line in journal.read_text(encoding="utf-8-sig").splitlines():
                    try:
                        entry = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if isinstance(entry, dict) and isinstance(entry.get("installationId"), str):
                        latest[entry["installationId"]] = entry
                for entry in latest.values():
                    location = entry.get("dir")
                    if (entry.get("artifactId") == app and entry.get("platform") == "Mac"
                            and entry.get("namespace") == "ue" and entry.get("complete") is True
                            and isinstance(location, str) and Path(location).is_absolute()):
                        registered_roots.append(Path(location))
        key = association.strip("{}").casefold()
        for identifier, location in registered.items():
            if not Path(location).is_absolute() or (not numeric and identifier.strip("{}").casefold() != key):
                continue
            registered_roots.append(Path(location))
        for root in registered_roots:
            root = root.resolve()
            version = root / "Engine/Build/Build.version"
            if not version.is_file():
                continue
            if numeric:
                build = read_json(version)
                if f'{build["MajorVersion"]}.{build["MinorVersion"]}' != association:
                    continue
            candidates.add(root)
        if len(candidates) == 1:
            return candidates.pop()
        if candidates:
            raise ValueError("Multiple macOS engines match EngineAssociation; specify --engine")
        raise ValueError("Supply --engine or set UE5_ROOT for this EngineAssociation on macOS")
    if sys.platform != "win32":
        raise ValueError("Unreal project inspection requires Windows or macOS")
    import winreg

    for hive, key, value in [
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Epic Games\Unreal Engine\Builds", association),
        (winreg.HKEY_LOCAL_MACHINE, rf"SOFTWARE\EpicGames\Unreal Engine\{association}", "InstalledDirectory"),
    ]:
        try:
            with winreg.OpenKey(hive, key) as reg:
                candidate = Path(winreg.QueryValueEx(reg, value)[0])
                if (candidate / "Engine/Build/Build.version").is_file():
                    return candidate
        except OSError:
            pass
    launcher = Path(os.environ["ProgramData"]) / "Epic/UnrealEngineLauncher/LauncherInstalled.dat"
    if launcher.is_file():
        for entry in read_json(launcher)["InstallationList"]:
            if entry["AppName"] == "UE_" + association:
                candidate = Path(entry["InstallLocation"])
                if (candidate / "Engine/Build/Build.version").is_file():
                    return candidate
    raise ValueError("Supply --engine or set UE5_ROOT for this EngineAssociation")


def editors():
    if sys.platform == "darwin":
        # ps cannot recover unambiguous argument boundaries from a command line.
        result = []
        for line in command("/bin/ps", "-axww", "-o", "pid=,comm=").splitlines():
            pid, executable = line.split(maxsplit=1)
            if Path(executable).name in {"UnrealEditor", "UnrealEditor-Cmd"}:
                result.append(dict(pid=int(pid), project=""))
        return result
    query = r"""@(Get-CimInstance Win32_Process -Filter "Name LIKE 'UnrealEditor%.exe'" | ForEach-Object {
      $path = [regex]::Match($_.CommandLine, '(?i)"([^"]+\.uproject)"|([^\s"]+\.uproject)')
      [PSCustomObject]@{pid=$_.ProcessId;project=$path.Value.Trim('"')}
    })"""
    return json.loads(command("powershell.exe", "-NoProfile", "-Command", "ConvertTo-Json -Compress -InputObject (" + query + ")"))


def inspect(project, explicit):
    if sys.platform not in {"win32", "darwin"}:
        raise ValueError("Unreal project inspection requires Windows or macOS")
    if project.suffix.lower() != ".uproject":
        raise ValueError("Expected .uproject")
    desc = read_json(project)
    association = desc["EngineAssociation"]
    root = find_engine(association, explicit)
    engine = root / "Engine"
    version = read_json(engine / "Build/Build.version")
    release = ".".join(str(version[k]) for k in ("MajorVersion", "MinorVersion", "PatchVersion"))
    if re.fullmatch(r"\d+\.\d+", association) and association != release.rsplit(".", 1)[0]:
        raise ValueError(f"Engine {release} conflicts with {association}")
    mac = sys.platform == "darwin"
    paths = {key: str(engine / rel) for key, rel in {
        "build": "Build/BatchFiles/Mac/Build.sh" if mac else "Build/BatchFiles/Build.bat",
        "uat": "Build/BatchFiles/RunUAT.sh" if mac else "Build/BatchFiles/RunUAT.bat",
        "ubt": "Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll",
        "editor": ("Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor" if mac else
                   "Binaries/Win64/UnrealEditor-Cmd.exe")}.items()}
    missing = [p for p in paths.values() if not Path(p).is_file()]
    if mac:
        editor = Path(paths["editor"])
        for tool in (editor, engine / "Binaries/Mac/ShaderCompileWorker"):
            if tool.is_file() and not os.access(tool, os.X_OK):
                raise ValueError(f"Not executable: {tool}. Verify the Mac engine installation and volume permissions.")
    git = ["git", "--no-optional-locks", "-C", str(project.parent)]
    revision = None
    if shutil.which("git") and subprocess.run([*git, "rev-parse", "--git-dir"], capture_output=True).returncode == 0:
        revision = {k: command(*git, *args) for k, args in {
            "sha": ["rev-parse", "HEAD"], "branch": ["branch", "--show-current"],
            "status": ["status", "--porcelain"], "worktrees": ["worktree", "list"]}.items()}
    return dict(project=str(project), association=association, engine=str(root), version=release,
                paths=paths, missing=missing, modules=desc.get("Modules", []),
                declared_plugins=desc.get("Plugins", []), editors=editors(), git=revision,
                python=sys.version.split()[0], platform=platform.platform(),
                powershell=None if mac else command("powershell", "-NoProfile", "-Command", "$PSVersionTable.PSVersion.ToString()"))
