"""Compare the launched editor and declared project modules with UBT output.

Only a clean project build can establish a new binding. Reusing an existing
binary requires the same previously witnessed binding. Never clean a project
or force a build to improve the verdict.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import threading
import subprocess

import psutil

from Tools.environment import read_json


def _digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _key(data):
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def _write(path, data):
    with path.open("x", encoding="utf8") as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False)


def _inputs(row):
    project = Path(row["project"])
    root = project.parent
    files = {project, Path(row["engine"]) / "Engine/Build/Build.version"}
    modules = [root, *(f.parent for f in (root / "Plugins").rglob("*.uplugin"))]
    for base in modules:
        files.update(base.glob("*.uplugin"))
        for sub in ("Source", "Config", "Shaders"):
            files.update(p for p in (base / sub).rglob("*") if p.is_file())
    return _key({str(f): _digest(f) for f in files})


def _empty(root):
    # Cold means no reusable project objects, PCH, manifests or module images.
    for base in [root, *(f.parent for f in (root / "Plugins").rglob("*.uplugin"))]:
        for name in ("Intermediate/Build", "Binaries"):
            if any(p.is_file() for p in (base / name).rglob("*")):
                return False
    return True


def _scope(row):
    return {k: row[k] for k in ("project", "engine", "program", "target", "platform",
                                 "configuration", "names")}


def _launch(project, env, target):
    project = Path(project).resolve()
    return dict(project=str(project), target=target,
               platform="Mac" if sys.platform == "darwin" else "Win64",
               configuration="Development", engine=str(Path(env["engine"]).resolve()),
               program=str(Path(env["paths"]["editor"]).resolve()),
               names=sorted(m["Name"] for m in env["modules"]), problems=[], stale=[])


def current(project, env, target, process):
    """One path snapshot. Never poll, hash binaries, or create a provenance receipt."""
    row = _launch(project, env, target)
    expected, loaded = set(), set()
    try:
        if row["names"]:
            expected = _module_paths(row, paths_only=True)
    except (OSError, ValueError, TypeError, KeyError) as error:
        row["problems"].append(str(error))
    try:
        live = psutil.Process(process.pid)
        program = Path(row["program"])
        executable = live.exe()
        try:
            args = live.cmdline()
        except (OSError, psutil.Error) as error:
            args = []
            row["problems"].append(str(error))
        if executable and Path(executable).resolve() != program:
            # A macOS script launcher reports its interpreter as the executable.
            interpreter = False
            if sys.platform == "darwin" and args[1:2] == [str(program)]:
                with program.open("rb") as stream:
                    interpreter = stream.read(2) == b"#!"
            if not interpreter:
                row["stale"].append("Actual editor path differs from launch")
        projects = [Path(a).resolve() for a in args if a.lower().endswith(".uproject")]
        if projects and projects != [Path(row["project"])]:
            row["stale"].append("Editor command line names a different project")
        if expected:
            names = {p.name.lower() for p in expected}
            loaded = {Path(f) for f in _loaded(live) if Path(f).name.lower() in names}
            if loaded - expected:
                row["stale"].append("Loaded project module path differs from UBT")
    except (OSError, ValueError, psutil.Error, AttributeError, subprocess.SubprocessError) as error:
        row["problems"].append(str(error))
    return dict(status="STALE" if row["stale"] else "UNVERIFIED",
                reasons=row["stale"] + row["problems"] + ["Strict identity not requested"],
                module_paths=sorted(map(str, expected)), loaded_paths=sorted(map(str, loaded)))


def begin(project, env, target, folder):
    row = dict(_launch(project, env, target), folder=str(folder.resolve()))
    try:
        row.update(inputs=_inputs(row), editor_sha256=_digest(Path(row["program"])),
                   cold=_empty(Path(row["project"]).parent))
        if (folder / "Automation/index.json").exists():
            row["problems"].append("Report already present before build")
        if not row["names"] or any(not re.fullmatch(r"\w+", name) for name in row["names"]):
            row["problems"].append("No supported declared native project modules")
    except OSError as error:
        row["problems"].append(str(error))
    _write(folder / "artifact-input.json", row)
    return row


def _module_paths(row, *, paths_only=False):
    root = Path(row["project"]).parent
    binaries = root / "Binaries" / row["platform"]
    try:
        receipt = read_json(binaries / (row["target"] + ".target"))
    except (OSError, ValueError):
        receipt = {}
    if not isinstance(receipt, dict):
        receipt = {}
    required = dict(TargetName=row["target"], Platform=row["platform"],
                    Configuration=row["configuration"], TargetType="Editor")
    for key, value in required.items():
        if receipt.get(key) and receipt[key] != value:
            row["stale"].append(f"UBT {key} differs from the requested editor build")
    manifest = read_json(binaries / "UnrealEditor.modules")
    version = receipt.get("Version")
    build_id = version.get("BuildId") if isinstance(version, dict) else None
    manifest_id = manifest.get("BuildId") if isinstance(manifest, dict) else None
    if build_id and manifest_id and build_id != manifest_id:
        row["stale"].append("UBT receipt and module manifest have different build IDs")
    if not paths_only and not (all(receipt.get(k) for k in required) and manifest_id and build_id):
        raise ValueError("Incomplete UBT receipt or module manifest")
    images = set()
    for name in row["names"]:
        path = (binaries / manifest["Modules"][name]).resolve()
        if path.parent != binaries.resolve() or path.suffix not in (".dll", ".dylib"):
            row["stale"].append("Declared project module outside expected binaries or format")
            raise ValueError("Unsupported module location")
        images.add(path)
    if len(images) != len(row["names"]):
        raise ValueError("Ambiguous module mapping")
    return images


def _images(row):
    return {str(path): _digest(path) for path in _module_paths(row)}


def _binding(row):
    return dict(**_scope(row), editor_sha256=row["editor_sha256"], images=row["images"],
                inputs=row["inputs"])


def _receipt(row):
    return Path(row["folder"]).parent / "NativeBindings" / (_key(_scope(row)) + ".json")


def _cold_source(source_run, binding, folder):
    """The lookup file alone is never a witness for reused objects."""
    source = Path(source_run).resolve()
    if source.parent != folder.parent:
        return False
    before = read_json(source / "artifact-input.json")
    linked = read_json(source / "artifact-build.json")
    actual = read_json(source / "artifact.json")
    return (actual["cold"] and Path(actual["folder"]) == source
            and Path(actual["source_run"]) == source
            and before["cold"] and before["folder"] == actual["folder"]
            and _scope(before) == _scope(actual) and before["inputs"] == actual["inputs"]
            and before["editor_sha256"] == actual["editor_sha256"]
            and _binding(linked) == _binding(actual) == binding
            and _digest(source / "build.log") == linked["build_sha256"] == actual["build_sha256"]
            and _digest(source / "Automation/index.json") == actual["report_sha256"]
            and _evaluate(actual)["status"] == "VERIFIED")


def built(row):
    folder = Path(row["folder"])
    try:
        if (folder / "Automation/index.json").exists():
            row["problems"].append("Report predates this launch")
        row["images"] = _images(row)
        if row["problems"] or row["stale"]:
            return
        if _inputs(row) != row["inputs"]:
            row["problems"].append("Build inputs changed during UBT")
            return
        if row["cold"]:
            log = (folder / "build.log").read_text(encoding="utf-8", errors="replace")
            row["build_sha256"] = _digest(folder / "build.log")
            if not re.search(r"\bCompile\b", log) or not all(
                re.search(r"\bLink\b[^\n]*" + re.escape(Path(image).name) + r"(?:\s|$)", log)
                for image in row["images"]
            ):
                row["problems"].append("Missing compile/link observations")
                return
            row["source_run"] = str(folder)
        elif _receipt(row).is_file():
            previous = read_json(_receipt(row))
            if not _cold_source(previous["source_run"], previous["binding"], folder):
                row["problems"].append("Unverifiable prior build")
                return
            if previous["binding"] == _binding(row):
                row["source_run"] = previous["source_run"]
            elif previous["binding"]["images"] == row["images"] and previous["binding"]["inputs"] != row["inputs"]:
                row["stale"].append("Same witnessed binaries belong to different build inputs")
        if not row.get("source_run"):
            row["problems"].append("Incremental output has no matching pre-build binding")
    except (OSError, ValueError, TypeError, KeyError) as error:
        row["problems"].append(f"Build binding unavailable: {error}")
    finally:
        _write(folder / "artifact-build.json", row)


def _loaded(process):
    if sys.platform == "darwin":
        # psutil does not expose memory_maps on macOS. Only mapped text
        # images for the observed PID qualify, not arbitrary open files.
        files = subprocess.check_output(
            ["/usr/sbin/lsof", "-nP", "-a", "-p", str(process.pid), "-d", "txt", "-Fn"],
            timeout=2, stderr=subprocess.DEVNULL, text=True)
        return {str(Path(f[1:]).resolve()) for f in files.splitlines()
                if f.startswith("n/") and f.endswith(".dylib")}
    return {str(Path(m.path).resolve()) for m in process.memory_maps(grouped=False)
            if os.path.isabs(m.path) and m.path.lower().endswith((".dll", ".dylib"))}


def observe(row, process):
    """Poll just the editor we started, off the existing timeout/monitor loop."""
    stop = threading.Event()
    row["pid"] = process.pid
    row["loaded"] = {}

    def watch():
        try:
            live = psutil.Process(process.pid)
            row["started"] = live.create_time()
            row["actual_program"] = str(Path(live.exe()).resolve())
            row["actual_project"] = [str(Path(a).resolve()) for a in live.cmdline()
                                     if a.lower().endswith(".uproject")]
            if not row.get("images"):
                return
            expected = {Path(f).name.lower() for f in row["images"]}
            while not stop.is_set() and live.is_running():
                try:
                    paths = _loaded(live)
                    for path in paths:
                        if Path(path).name.lower() in expected and path not in row["loaded"]:
                            row["loaded"][path] = _digest(Path(path))
                    if len(row["loaded"]) >= len(expected):
                        return
                except psutil.AccessDenied:
                    break
                stop.wait(.5)
        except (OSError, ValueError, psutil.Error, AttributeError, subprocess.SubprocessError) as error:
            row["observation_error"] = str(error)

    thread = threading.Thread(target=watch, daemon=True)
    thread.start()
    return stop, thread


def _evaluate(row):
    problems = list(row["problems"])
    stale = list(row["stale"])
    if not row.get("actual_program") or not row.get("actual_project"):
        problems.append("Could not observe editor or project command line")
    if ((row.get("actual_program") and Path(row["actual_program"]) != Path(row["program"]))
            or (row.get("actual_project") and [Path(p) for p in row["actual_project"]] != [Path(row["project"])])):
        stale.append("Actual editor or project path differs from launch")
    if not row.get("images") or not row.get("source_run"):
        problems.append("No verified native build provenance")
    images = row.get("images", {})
    if not images.keys() <= row["loaded"].keys():
        problems.append("Not all project modules observed in editor")
    if any(images.get(path) != digest for path, digest in row["loaded"].items()):
        stale.append("Loaded project module path or digest differs from build")
    if row["exit"] != 0 or not row.get("report_sha256"):
        problems.append("Missing normal editor exit or report")
    return dict(status="STALE" if stale else "UNVERIFIED" if problems else "VERIFIED",
                reasons=stale + problems, evidence=str(Path(row["folder"]) / "artifact.json"))


def finish(row, observer, index, exit_code):
    stop, thread = observer
    stop.set()
    thread.join(timeout=3)
    row["exit"] = exit_code
    if thread.is_alive():
        row["problems"].append("Module observation did not finish")
    try:
        row["report_sha256"] = _digest(index)
        if _images(row) != row["images"]:
            row["stale"].append("Bound project modules changed during Automation")
        if _inputs(row) != row["inputs"]:
            row["problems"].append("Inputs changed during Automation")
        if _digest(Path(row["program"])) != row["editor_sha256"]:
            row["stale"].append("Editor changed during Automation")
    except (OSError, KeyError, ValueError, TypeError) as error:
        row["problems"].append(f"Final evidence unavailable: {error}")
    result = _evaluate(row)
    _write(Path(result["evidence"]), row)
    if result["status"] == "VERIFIED" and row["cold"]:
        path = _receipt(row)
        path.parent.mkdir(exist_ok=True)
        tmp = path.with_suffix("." + index.parent.parent.name + ".tmp")
        _write(tmp, dict(binding=_binding(row), source_run=row["source_run"]))
        tmp.replace(path)
    return result


def verify(folder, index, *, expected, test):
    """Recheck an archived run without attributing it to another checkout."""
    folder = folder.resolve()
    manifest = read_json(folder / "manifest.json")
    run = read_json(folder / "result.json")
    row = read_json(folder / "artifact.json")
    before = read_json(folder / "artifact-input.json")
    built_row = read_json(folder / "artifact-build.json")
    if (manifest["expected"] != test or manifest.get("expected_tests") != expected
            or manifest["project"] != row["project"] or run["test"] != test
            or Path(run["index"]) != index.resolve()
            or Path(row["folder"]) != folder or index.resolve() != folder / "Automation/index.json"
            or _digest(index) != row["report_sha256"]
            or any(before.get(k) != row.get(k) for k in (*_scope(row), "inputs", "cold", "editor_sha256"))
            or any(built_row.get(k) != row.get(k) for k in ("images", "source_run", "inputs"))):
        return dict(status="UNVERIFIED", reasons=["Report and run evidence do not match"])
    verdict = _evaluate(row)
    if verdict["status"] == "VERIFIED":
        if (run["status"] == "ERROR" or run["artifact"]["status"] != "VERIFIED"
                or run["build_exit"] or run["editor_exit"]
                or ("--native" not in manifest["invocation"] and not (folder / "mcp.json").is_file())
                or not row.get("pid") or not row.get("started")):
            return dict(status="UNVERIFIED", reasons=["Original run or editor identity no longer verifiable"])
        if _digest(Path(row["program"])) != row["editor_sha256"]:
            return dict(status="STALE", reasons=["Editor executable differs from the recorded build"])
        if not _cold_source(row["source_run"], _binding(row), folder):
            return dict(status="UNVERIFIED", reasons=["Missing or conflicting original build evidence"])
        if _inputs(row) != row["inputs"] or _images(row) != row["images"] or row["stale"]:
            return dict(status="STALE", reasons=["Bound inputs or modules differ from current project"])
    return verdict
