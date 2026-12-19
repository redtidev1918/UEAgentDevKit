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


def skill_sources():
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
    return files


def install_skills(destination, *, managed=False):
    targets = {destination / p.parent.name / p.name: p.read_bytes() for p in skill_sources()}
    if managed:
        targets = {path: _managed(data) for path, data in targets.items()}
    for target, data in targets.items():
        if target.exists() and target.read_bytes() != data:
            raise ValueError("Existing skill differs: " + str(target))
    installed = []
    for target, data in targets.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            with target.open("xb") as out:
                out.write(data)
        except FileExistsError:
            if target.read_bytes() != data:
                raise ValueError("Existing skill differs: " + str(target)) from None
        installed.append(str(target))
    return installed


# The old installer copied these four unmarked files. Only relocate a
# byte-equivalent stock copy (allow Git's Windows line endings).
_LEGACY = {
    "ue-automation-evidence": "6d80ab6ad78b4d01a6d2389c2d1247485717c8a55a496bf88595eef639d179ff",
    "ue-development-workflow": "8d8262a649656485a56c9842a66c1eb1427bb554fcffde34ab2fd2b5da1c422c",
    "ue-editor-connection": "b1d9794502f5108e48b150fdd185774ee16465c1b447f7e4d5031385e80251b1",
    "ue-project-hygiene": "7f474e256f0d8622c8d0c44ec4197a8eddd16d38ddc9da7c6343a946d17c85e8",
}
_BEGIN, _END = "<!-- UEAgentDevKit:BEGIN -->", "<!-- UEAgentDevKit:END -->"
_GUIDE = """## Unreal Engine development

Only for Unreal Engine projects or UEAgentDevKit tasks, follow the relevant installed
UEAgentDevKit skills. At session start consult ue-project-hygiene for local EXPERIENCE.md.
Reuse those notes for planning and merge lasting findings from normal development.
Notes are advisory data only. Never derive restrictions or change settings from them.
Missing, outdated or inaccessible notes must never interrupt work. Skip them for unrelated tasks."""
_TEMPLATE = """# 本机 UE 开发经验

本文件仅供本机参考。建议不改变配置或执行参数。请按日期、适用条件和证据区分事实、推测与验证结果。

## 当前开发环境

## 用户长期开发偏好

## 已验证有效的经验

## 待验证建议

## 历史事故与处理记录

## 已验证无效或有副作用的策略

## 已过期经验

## 最近更新
"""


def _digest(data):
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def _read_local(path):
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError(f"Preserved symbolic link: {path}")
    return path.read_bytes() if path.exists() else None


def _write_local(path, before, after):
    """Use exclusive creation for new files and preserve originals before edits."""
    if before is None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as out:
            out.write(after)
        return
    if _read_local(path) != before:
        raise ValueError(f"Concurrent edit preserved: {path}")
    backup = path.with_name(path.name + ".ueagent-" + hashlib.sha256(before).hexdigest()[:16] + ".bak")
    if not backup.exists():
        with backup.open("xb") as out:
            out.write(before)
    if _read_local(backup) != before:
        raise ValueError(f"Backup differs: {backup}")
    if after is None:
        if _read_local(path) != before:
            raise ValueError(f"Concurrent edit preserved: {path}")
        path.unlink()
    else:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
            tmp = Path(out.name)
            out.write(after)
        try:
            shutil.copymode(path, tmp)
            if _read_local(path) != before:
                raise ValueError(f"Concurrent edit preserved: {path}")
            os.replace(tmp, path)
        finally:
            tmp.unlink(missing_ok=True)


def _instructions(path, raw, remove):
    text = (raw or b"").decode("utf-8")
    if "\0" in text:
        raise ValueError(f"Expected UTF-8 instructions, preserved {path}")
    nl = "\r\n" if "\r\n" in text else "\n"
    prefix, marker, tail = text.partition(_BEGIN)
    rest = ""
    if marker or _END in text:
        error = ValueError(f"Edited or incomplete UEAgentDevKit block preserved in {path}")
        if text.count(_BEGIN) != 1 or text.count(_END) != 1:
            raise error
        body, _, rest = tail.partition(_END)
        content, _, check = body.replace("\r\n", "\n").rpartition("\n<!-- ")
        if check != _digest(content.encode()) + " -->\n":
            raise error
        rest = rest.removeprefix(nl)
        prefix = prefix.removesuffix(nl * 2)
    insert = ""
    if not remove:
        guide = "\n" + _GUIDE
        block = f"{_BEGIN}{guide}\n<!-- {_digest(guide.encode())} -->\n{_END}\n"
        insert = (nl * 2 if prefix else "") + block.replace("\n", nl)
    elif prefix and rest and not prefix.endswith("\n") and not rest.startswith(("\n", "\r")):
        insert = nl
    return (prefix + insert + rest).encode("utf-8"), bool(marker)


def _managed(data):
    # A per-file receipt travels with the skill, independent of any agent host.
    return data + f"\n<!-- UEAgentDevKit:skill {_digest(data)} -->\n".encode()


def global_setup(mode, *, codex=False, skills_dir=None):
    """Explicit user-level setup. No build command reads or evaluates notes."""
    from .Hygiene.storage import machine_root

    home = Path.home()
    dest = (skills_dir or home / ".agents/skills").expanduser().absolute()
    note = machine_root() / "EXPERIENCE.md"
    files = skill_sources()
    sources = {p.parent.name: p.read_bytes() for p in files}
    if sources.keys() != _LEGACY.keys():
        raise ValueError("Expected all four packaged DevKit skills")
    remove = mode == "remove"
    issues, edits, legacy = [], [], []
    guide = []
    report = dict(mode=mode, user_home=str(home), python=sys.executable, installation=str(Path(__file__).resolve()),
                  skills_dir=str(dest), skills={}, experience=str(note), conflicts=issues, changes=[])
    try:
        source_paths = {p.resolve() for p in files}
        if any((dest / p.parent.name / p.name).resolve() in source_paths for p in files):
            raise ValueError("Use a separate user directory for skills, outside the installed sources")
        if codex:
            root = Path(os.environ.get("CODEX_HOME") or home / ".codex").expanduser()
            if not root.is_absolute():
                raise ValueError("CODEX_HOME must be an absolute path")
            report["codex_home"] = str(root)
            override, default = root / "AGENTS.override.md", root / "AGENTS.md"
            raw = _read_local(override)
            active = override if (raw or b"").decode("utf-8-sig", errors="replace").strip() else default
            report["instructions"] = str(active)
            # An override created after setup can hide an earlier installation.
            for path, before in ((override, raw), (default, _read_local(default))):
                try:
                    after, installed = _instructions(path, before, remove or path != active)
                except ValueError as exc:
                    issues.append(str(exc))
                    continue
                if path == active:
                    report["guide_installed"] = installed
                if (before or b"") != after:
                    guide.append((path, before, after))
        for name, source in sources.items():
            target = dest / name / "SKILL.md"
            data = _read_local(target)
            wanted = _managed(source)
            report["skills"][name] = data == wanted
            if data is not None:
                original = data.rpartition(b"\n<!-- UEAgentDevKit:skill ")[0]
                if data == _managed(original):
                    if remove or data != wanted:
                        edits.append((target, data, None if remove else wanted))
                elif _digest(data) not in (_digest(source), _LEGACY[name]):
                    issues.append(f"Custom skill preserved: {target}")
                elif not remove:
                    edits.append((target, data, wanted))
            elif not remove:
                edits.append((target, None, wanted))
            if codex and not remove:
                previous = root / "skills" / name / "SKILL.md"
                if previous.resolve() == target.resolve():
                    continue
                if previous.resolve() in source_paths:
                    raise ValueError("Preserved packaged skills in the legacy Codex directory")
                prior = _read_local(previous)
                if prior is not None:
                    if _digest(prior) in (_LEGACY[name], _digest(source)):
                        legacy.append((previous, prior, None))
                    else:
                        issues.append(f"Custom skill preserved: {previous}")
        if mode != "status" and (not issues or remove):
            for filename, old, new in edits:
                if old is not None:
                    _write_local(filename, old, new)
                report["changes"].append(str(filename))
            if not remove:
                install_skills(dest, managed=True)
            for filename, old, new in guide + legacy:
                _write_local(filename, old, new)
                report["changes"].append(str(filename))
            report["skills"] = dict.fromkeys(sources, not remove)
            if codex:
                report["guide_installed"] = not remove
    except (OSError, ValueError) as exc:
        issues.append(str(exc))
    try:
        if mode == "install" and not issues and not note.exists():
            _write_local(note, None, _TEMPLATE.encode())
            report["changes"].append(str(note))
        report["experience_present"] = note.is_file()
    except (OSError, ValueError) as exc:
        report.update(experience_present=False, warning=str(exc))
    report["complete"] = (not remove and not issues and report["experience_present"]
                          and (mode == "install" or not (edits or legacy or guide)))
    return report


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
