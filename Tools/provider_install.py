"""Install reviewed, pinned provider packages into a project."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen
from zipfile import ZipFile

# Pin only builds reviewed for a supported route. Never infer a download from source URLs.
PACKAGES = {
    ("pinwright", "5.4"): (
        "PinWright", "1.0.0",
        "https://github.com/PinWright/pinwright-ue/releases/download/v1.0.0/"
        "PinWright-1.0.0-UE5.4-Win64.zip",
        "92f58c11c5947c4a172bd5b859d2f3a20d33ada079b0ba153e955b197b9af49a",
    ),
    ("monolith", "5.8"): (
        "Monolith", "0.25.0",
        "https://github.com/tumourlove/monolith/releases/download/v0.25.0/"
        "Monolith-v0.25.0-UE5.8.zip",
        "abc16a5bd9d8845fdf7a9e7b7dc4eb0a78456d44cc1318879d3ba5646f445bb4",
    ),
    ("monolith", "5.7"): (
        "Monolith", "0.25.0",
        "https://github.com/tumourlove/monolith/releases/download/v0.25.0/"
        "Monolith-v0.25.0-UE5.7.zip",
        "1d7b06766b5a08a31e287bdbcc25fdf57c1dc88117946e91809f6b2948ca70e9",
    ),
    ("umgmcp", "5.8"): (
        "UmgMcp", "1.0.12",
        "https://github.com/winyunq/UnrealMotionGraphicsMCP/releases/download/v1.0.12/"
        "UmgMcp-v1.0.12-UE5.8-Win64.zip",
        "7e00490843aa053540c1aebcf19c8575e52cbd67464e254e0007cdf1b3abc7f3",
    ),
}
SOURCE_PACKAGES = {
    ("blueprintmcp", "5.4"): (
        "BlueprintMCP", "0.0.1",
        "https://codeload.github.com/Hal-cell/unreal-blueprint-mcp/zip/"
        "84ed184e8db3116e167dc6c3d2b1e9a1a52ddcd9",
        "24fd407dfeb40214b818326a847cc9373f8d3e2d319e9e5d71fd1dff041f2169",
    )
}

MAC_SOURCE_PACKAGES = {
    ("monolith", "5.8"): (
        "Monolith", "0.25.0",
        "https://codeload.github.com/tumourlove/monolith/zip/1587b73176af70f87c9f3ff8284b7f6b6ef9177c",
        "5341be5a69276487978f0d6ea99d5ef863e7ea10e2a3e66f0b613716f8e4f82d",
    ),
    ("umgmcp", "5.8"): (
        "UmgMcp", "1.0.12",
        "https://codeload.github.com/winyunq/UnrealMotionGraphicsMCP/zip/a0494ef819f03e3f75eda2a049078b2bedac4fec",
        "559c7a54433e94ed2825f4899e01148a08422941960c7142c9895d85d2e6c8b9",
    ),
}


def package_for(provider, version, source=False):
    key = (provider, ".".join(version.split(".")[:2]))
    if sys.platform == "darwin":
        return MAC_SOURCE_PACKAGES.get(key) if source else None
    catalog = SOURCE_PACKAGES if source else PACKAGES
    return catalog.get(key) if os.name == "nt" else None


def unpack(archive, destination):
    total = 0
    seen = set()
    for member in archive.infolist():
        path = PurePosixPath(member.filename)
        mode = stat.S_IFMT(member.external_attr >> 16)
        key = member.filename.rstrip("/").casefold()
        if (not path.parts or path.is_absolute() or any(part in ("..", ".") or ":" in part
                or part.endswith((".", " ")) for part in path.parts)
                or "\\" in member.filename or mode not in (0, stat.S_IFREG, stat.S_IFDIR)
                or key in seen):
            raise ValueError("Unexpected path or file type in provider archive")
        seen.add(key)
        total += member.file_size
        if total > 1_000_000_000:
            raise ValueError("Provider archive expands beyond its size limit")
        target = destination.joinpath(*path.parts)
        if member.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(member) as source, target.open("xb") as out:
                shutil.copyfileobj(source, out)


def build_source(engine, descriptor, output):
    source = descriptor.parents[2]
    server = source / "server"
    if not (server / "uv.lock").is_file() or not (source / "LICENSE").is_file():
        raise ValueError("The pinned BlueprintMCP source archive is incomplete")
    uat = engine / "Engine/Build/BatchFiles/RunUAT.bat"
    if not uat.is_file():
        raise ValueError("Unreal AutomationTool is required for source provider builds")
    with tempfile.TemporaryDirectory(prefix="uab-", ignore_cleanup_errors=True) as temp:
        staging = Path(temp)
        inputs = staging / "src"
        shutil.copytree(descriptor.parent, inputs)
        tcp = inputs / "Source/BlueprintMCP/Private/TCPServer.cpp"
        data = tcp.read_bytes()
        original = b"FIPv4Endpoint Endpoint(FIPv4Address::Any, static_cast<uint16>(Port))"
        if data.count(original) != 1:
            raise ValueError("Pinned BlueprintMCP listener declaration has changed")
        tcp.write_bytes(data.replace(original, b"FIPv4Endpoint Endpoint(FIPv4Address(127, 0, 0, 1), static_cast<uint16>(Port))")
                        .replace(b"TCP server listening on 0.0.0.0:", b"TCP server listening on 127.0.0.1:"))
        built = staging / "out"
        build = subprocess.run([str(uat), "BuildPlugin", f"-Plugin={inputs / descriptor.name}",
                                f"-Package={built}", "-TargetPlatforms=Win64"],
                               capture_output=True, text=True, errors="replace", timeout=1200)
        if build.returncode:
            raise ValueError("BlueprintMCP source build failed:\n" + (build.stdout + build.stderr)[-4000:])
        shutil.copytree(built, output, ignore=shutil.ignore_patterns("HostProject"))
    shutil.copytree(server, output / "Resources/BlueprintMCPServer")
    shutil.copy2(source / "LICENSE", output / "LICENSE")
    return output / descriptor.name


def build_mac_source(engine, descriptor, output):
    uat = engine / "Engine/Build/BatchFiles/RunUAT.sh"
    if not uat.is_file():
        raise ValueError("Unreal AutomationTool is required for source provider builds")
    inputs = output.parent / "mac-source"
    shutil.copytree(descriptor.parent, inputs)
    staged = inputs / descriptor.name
    if descriptor.stem == "UmgMcp":
        data = json.loads(staged.read_text(encoding="utf-8-sig"))
        module = next((row for row in data["Modules"] if row["Name"] == "UmgMcp"), None)
        if not module or module.get("PlatformAllowList") != ["Win64"]:
            raise ValueError("Pinned UmgMcp module allowlist changed")
        module["PlatformAllowList"].append("Mac")
        staged.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        bridge = inputs / "Source/UmgMcp/Private/Bridge/UmgMcpBridge.cpp"
        original = 'FPaths::Combine(FPlatformProcess::UserSettingsDir(), TEXT("UmgMcp"), TEXT("instances"))'
        code = bridge.read_text(encoding="utf-8-sig")
        if code.count(original) != 1:
            raise ValueError("Pinned UmgMcp discovery directory changed")
        bridge.write_text(code.replace(original,
            'FPaths::Combine(FPaths::ProjectSavedDir(), TEXT("UmgMcp"), TEXT("instances"))'), encoding="utf-8")
        blueprint = inputs / "Source/UmgMcp/Private/Blueprint/UmgBlueprintFunctionSubsystem.cpp"
        code = blueprint.read_text(encoding="utf-8-sig")
        loop = ("for (UEdGraphNode* NextNode : NextNodes)\n"
                "            {\n                Current = NextNode;\n                break;\n            }")
        if code.count(loop) != 1:
            raise ValueError("Pinned UmgMcp single-node traversal changed")
        blueprint.write_text(code.replace(loop, "Current = *NextNodes.CreateConstIterator();"), encoding="utf-8")
    log_dir = output.parent.parent / "Saved/ProviderBuilds"
    log_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=log_dir, prefix=descriptor.stem + "-", suffix=".log", delete=False) as log:
        build = subprocess.run(
            ["/bin/bash", str(uat), "BuildPlugin", f"-Plugin={staged}", f"-Package={output}",
             "-TargetPlatforms=Mac", f"-Log={log.name}.uat"],
            stdout=log, stderr=subprocess.STDOUT, timeout=3600,
            env=dict(os.environ, TMPDIR=str(output.parent)),
        )
    if build.returncode:
        raise ValueError(f"{descriptor.stem} source build failed; see {log.name}")
    return output / descriptor.name


def install(project, engine, package, assert_closed, source=False):
    if not source:
        return _install(project, engine, package, assert_closed, source)
    from Tools.Hygiene import build_policy, jobs
    plan = build_policy.plan(project, engine, None, "plugin", {"HostProjectEditor": "Development"})
    build_policy.require(plan)
    with jobs.Job("plugin", project, plan) as job:
        job.running(stage="BuildPlugin")
        return _install(project, engine, package, assert_closed, source)


def _install(project, engine, package, assert_closed, source):
    name, version, url, digest = package
    folder = project.parent / "Plugins"
    assert_closed()
    mac = sys.platform == "darwin"
    if mac and source:
        from Tools.Hygiene.lifecycle import space_budget
        for location in (project.parent, engine):
            if not space_budget(location, 40 * 1024**3)["allowed"]:
                raise ValueError(f"Insufficient space for Mac provider source build on {location}")
    folder.mkdir(exist_ok=True)
    target = folder / name
    if target.exists():
        raise ValueError(f"Existing provider directory is preserved: {target}")
    with tempfile.TemporaryDirectory(prefix=".ueagentdevkit-", dir=project.parent,
                                     ignore_cleanup_errors=True) as stage:
        root = Path(stage)
        download = root / "provider.zip"
        with urlopen(url, timeout=45) as response, download.open("wb") as out:
            hasher = hashlib.sha256()
            size = 0
            while chunk := response.read(1024 * 1024):
                size += len(chunk)
                if size > 300_000_000:
                    raise ValueError("Provider download exceeds its size limit")
                hasher.update(chunk)
                out.write(chunk)
        if hasher.hexdigest() != digest:
            raise ValueError("Provider archive SHA-256 mismatch")
        content = root / "content"
        with ZipFile(download) as archive:
            unpack(archive, content)
        descriptors = list(content.rglob("*.uplugin"))
        if len(descriptors) != 1 or descriptors[0].name != name + ".uplugin":
            raise ValueError("Provider archive does not contain the expected plugin")
        descriptor = descriptors[0]
        if source:
            assert_closed()
            builder = build_mac_source if mac else build_source
            descriptor = builder(engine, descriptor, root / "built")
        data = json.loads(descriptor.read_text(encoding="utf-8-sig"))
        if str(data.get("VersionName")) != version:
            raise ValueError("Unexpected provider version")
        modules = Path("Binaries") / ("Mac" if mac else "Win64") / "UnrealEditor.modules"
        def metadata(path):
            return json.loads(path.read_text(encoding="utf-8-sig"))
        binary = descriptor.parent / modules
        engine_build = metadata(engine / "Engine" / modules).get("BuildId")
        plug = metadata(binary)
        binaries = plug.get("Modules") or {}
        if (not engine_build or plug.get("BuildId") != engine_build or not binaries
                or any(Path(dll).name != dll or not (binary.parent / dll).is_file()
                       for dll in binaries.values())):
            raise ValueError("Provider binaries do not match this engine build")
        # Same-volume directory rename. Windows fails if another installer won the race.
        for delay in (0.15, 0.3, 0.6, None):
            assert_closed()
            try:
                if mac and target.exists():
                    raise ValueError(f"Existing provider directory is preserved: {target}")
                descriptor.parent.rename(target)
                break
            except PermissionError as exc:
                if delay is None or getattr(exc, "winerror", None) not in (5, 32, 33) or target.exists():
                    raise
                time.sleep(delay)
    return {"descriptor": str(target / (name + ".uplugin")), "version": version,
            "sha256": digest, "source_build": source}
