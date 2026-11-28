"""Read-only Windows/UE project inspection."""
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import winreg


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def command(*args):
    return subprocess.check_output(args, text=True, encoding="utf-8", errors="replace", timeout=30).strip()


def find_engine(association, explicit):
    if explicit or os.getenv("UE5_ROOT"):
        return Path(explicit or os.environ["UE5_ROOT"]).resolve()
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
    query = r"""@(Get-CimInstance Win32_Process -Filter "Name LIKE 'UnrealEditor%.exe'" | ForEach-Object {
      $path = [regex]::Match($_.CommandLine, '(?i)"([^"]+\.uproject)"|([^\s"]+\.uproject)')
      [PSCustomObject]@{pid=$_.ProcessId;project=$path.Value.Trim('"')}
    })"""
    return json.loads(command("powershell.exe", "-NoProfile", "-Command", "ConvertTo-Json -Compress -InputObject (" + query + ")"))


def inspect(project, explicit):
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
    paths = {key: str(engine / rel) for key, rel in {
        "build": "Build/BatchFiles/Build.bat", "uat": "Build/BatchFiles/RunUAT.bat",
        "ubt": "Binaries/DotNET/UnrealBuildTool/UnrealBuildTool.dll",
        "editor": "Binaries/Win64/UnrealEditor-Cmd.exe"}.items()}
    missing = [p for p in paths.values() if not Path(p).is_file()]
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
                powershell=command("powershell", "-NoProfile", "-Command", "$PSVersionTable.PSVersion.ToString()"))
