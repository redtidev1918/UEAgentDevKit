"""Prepare the optional UMG stdio bridge from a locally installed plugin."""
import hashlib
from importlib.metadata import PackageNotFoundError, distribution
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def umg_bridge(descriptor, alias):
    descriptor = descriptor.resolve(strict=True)
    bridge = descriptor.parent / "Resources/Python"
    entry = (bridge / "UmgMcpServer.py").resolve(strict=True)
    lock = (bridge / "uv.lock").read_bytes()
    key = hashlib.sha256(os.fsencode(entry) + lock).hexdigest()[:16]
    if sys.platform == "darwin":
        location = descriptor.parent.parent.parent / "Saved/UEAgentDevKit/bridges" / key
        python = location / "bin/python"
    else:
        location = Path(os.environ["LOCALAPPDATA"]) / "UEAgentDevKit/bridges" / key
        python = location / "Scripts/python.exe"
    launcher = Path(__file__).resolve().parent / "provider/scripts/run_bridge.py"
    args = ["-u", str(launcher), str(entry)]
    codex = shutil.which("codex")
    uv = shutil.which("uv")
    if not codex or not uv:
        raise ValueError("UMG setup requires Codex CLI and uv on PATH")
    def inspect():
        result = subprocess.run([codex, "mcp", "get", alias, "--json"], capture_output=True,
                                encoding="utf8", timeout=30)
        if not result.returncode:
            return json.loads(result.stdout)
        if alias in result.stderr and "No MCP server" in result.stderr:
            return None
        raise ValueError("Cannot inspect Codex alias " + alias)
    existing = inspect()
    def matches(config):
        transport = config.get("transport", {})
        return config.get("enabled") and transport.get("type") == "stdio" and (
            Path(transport.get("command", "")) == python and transport.get("args") == args)
    if existing and not matches(existing):
        raise ValueError("Alias already has different settings. Select another --umg-alias.")
    subprocess.run([uv, "sync", "--frozen", "--no-install-project", "--project", str(bridge)],
                   env=dict(os.environ, UV_PROJECT_ENVIRONMENT=str(location)), check=True, timeout=600)
    if not existing:
        subprocess.run([codex, "mcp", "add", alias, "--", str(python), *args], check=True,
                       capture_output=True, timeout=30)
    if not matches(inspect() or {}):
        raise ValueError("Codex bridge configuration readback failed")
    return {"alias": alias, "entry": str(entry), "registered": True}


def install_skills(destination):
    source = Path(__file__).resolve().parents[1] / "Skills"
    files = sorted(source.glob("*/SKILL.md"))
    if not files:
        try:
            packaged = distribution("ueagentdevkit")
        except PackageNotFoundError:
            raise ValueError("Missing packaged skills") from None
        # A uv-isolated run can import the wheel from its cache outside sys.prefix.
        files = sorted(
            Path(packaged.locate_file(entry)) for entry in packaged.files or ()
            if entry.name == "SKILL.md"
            and entry.parts[-5:-2] == ("share", "ueagentdevkit", "skills")
        )
        if not files or any(not file.is_file() for file in files):
            raise ValueError("Missing packaged skills")
    targets = [(file, destination / file.parent.name / file.name) for file in files]
    for file, target in targets:
        if target.exists() and target.read_bytes() != file.read_bytes():
            raise ValueError("Existing skill differs: " + str(target))
    installed = []
    for file, target in targets:
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            with target.open("xb") as out:
                out.write(file.read_bytes())
        except FileExistsError:
            if target.read_bytes() != file.read_bytes():
                raise ValueError("Existing skill differs: " + str(target)) from None
        installed.append(str(target))
    return installed


def blueprint_bridge(descriptor):
    bridge = descriptor.resolve(strict=True).parent / "Resources/BlueprintMCPServer"
    lock = (bridge / "uv.lock").read_bytes()
    key = hashlib.sha256(os.fsencode(bridge) + lock).hexdigest()[:16]
    env = Path(os.environ["LOCALAPPDATA"]) / "UEAgentDevKit/bridges" / key
    executable = env / "Scripts/unreal-blueprint-mcp.exe"
    uv = shutil.which("uv")
    if not uv:
        raise ValueError("BlueprintMCP bridge setup requires uv on PATH")
    subprocess.run([uv, "sync", "--frozen", "--no-dev", "--project", str(bridge)],
                   env=dict(os.environ, UV_PROJECT_ENVIRONMENT=str(env)), capture_output=True,
                   check=True, timeout=600)
    if not executable.is_file():
        raise ValueError("BlueprintMCP stdio executable is missing after setup")
    return executable


def install_capture(project):
    from Tools.environment import editors, find_engine, read_json
    project = project.resolve(strict=True)
    if project.suffix.casefold() != ".uproject":
        raise ValueError("Select an existing .uproject")
    if sys.platform == "darwin":
        sys.path.insert(0, str(Path(__file__).resolve().parent / "provider/scripts"))
        from enable_plugins import require_closed

        require_closed(project)
    elif any(not entry["project"] or Path(entry["project"]).resolve() == project for entry in editors()):
        raise ValueError("Close the target editor before installing ViewportCapture")
    engine = find_engine(read_json(project)["EngineAssociation"], None)
    source = Path(__file__).resolve().parent / "Capture/ViewportCapture"
    plugins = project.parent / "Plugins"
    plugins.mkdir(exist_ok=True)
    dest = plugins / source.name
    if dest.exists():
        for file in source.rglob("*"):
            if file.is_file() and (dest / file.relative_to(source)).read_bytes() != file.read_bytes():
                raise ValueError("Installed ViewportCapture differs from this distribution")
    else:
        with tempfile.TemporaryDirectory(dir=plugins) as temp:
            stage = Path(temp) / source.name
            shutil.copytree(source, stage)
            stage.rename(dest)
    cmd = [sys.executable, str(source.parents[1] / "provider/scripts/enable_plugins.py"),
           "--project", str(project), "--engine", str(engine), "--plugin", source.name]
    plan = json.loads(subprocess.check_output(cmd, timeout=90))
    activated = json.loads(subprocess.check_output([*cmd, "--expect-sha", plan["before_sha256"], "--apply"],
                                                  timeout=90))
    return dict(plugin=str(dest), activation=activated, next="Build the project's Editor target and start PIE")
