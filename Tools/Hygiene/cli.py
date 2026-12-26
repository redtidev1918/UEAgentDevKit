"""UEAgentDevKit project hygiene CLI and interactive menu."""

import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid
import zipfile

from Tools.Hygiene.audit import audit, digest, files, git_report
from Tools.Hygiene.lifecycle import cache_review, save, space_budget
from Tools.Hygiene.recovery import ART, guarded, operate, plan

REPORTS = ART / "HygieneReports"


def directory(path):
    p = Path(path).expanduser().resolve(strict=True)
    if p.is_file() and p.suffix.lower() == ".uproject":
        return p.parent
    if not p.is_dir():
        raise ValueError("Supply a directory or .uproject")
    return p


def volumes(targets):
    """Group source, archive and restore paths by their actual file system."""
    grouped = {}
    for target in targets:
        path = Path(target).expanduser().resolve(strict=True)
        device = path.stat().st_dev
        if device not in grouped:
            usage = shutil.disk_usage(path)
            grouped[device] = dict(paths=[], total_bytes=usage.total, free_bytes=usage.free)
        grouped[device]["paths"].append(str(path))
    return list(grouped.values())


def discover(root):
    errors = []
    projects = [
        str(p)
        for p, _ in files(
            root,
            errors,
            {
                ".git",
                "saved",
                "intermediate",
                "deriveddatacache",
                "content",
                "node_modules",
            },
        )
        if p.suffix.lower() == ".uproject"
    ]
    return dict(root=str(root), projects=sorted(projects), scan_errors=errors)


def tree(root):
    result = {}
    for folder, dirs, names in os.walk(
        root, onerror=lambda exc: (_ for _ in ()).throw(exc)
    ):
        for name in dirs + names:
            p = Path(folder) / name
            if p.is_symlink() or getattr(p.lstat(), "st_file_attributes", 0) & 1024:
                raise ValueError("Migration requires separate link handling: " + str(p))
            result[str(p.relative_to(root))] = None if name in dirs else digest(p)
    return result


def compare(source, restored):
    if source.is_relative_to(restored) or restored.is_relative_to(source):
        raise ValueError("Choose independent non-nested trees")
    a, b = tree(source), tree(restored)
    diff = [
        k
        for k in sorted(a.keys() | b.keys())
        if k not in a or k not in b or a[k] != b[k]
    ]
    return dict(
        status="FAIL" if diff else "PASS",
        source=str(source),
        restored=str(restored),
        entries=len(a),
        differences=diff,
        scope="directory names, file names and SHA-256; engine startup and remote LFS need separate verification",
    )


def report(action, data):
    REPORTS.mkdir(parents=True, exist_ok=True)
    path = REPORTS / (action + "-" + uuid.uuid4().hex + ".json")
    save(path, data)
    print(str(path))
    if action == "plan":
        print("Plan SHA-256:", digest(path))
    if "status" in data:
        print(data["status"])
    return int(data.get("status") == "FAIL" or bool(data.get("scan_errors")))


def menu(target):
    print("UEAgentDevKit 工程治理 | " + str(target))
    options = {
        "1": "discover",
        "2": "lfs-audit",
        "3": "plan",
        "4": "dedup",
        "5": "runs",
        "6": "assets",
        "7": "archive",
        "8": "migration",
        "9": "audit",
    }
    while True:
        print(
            "1 工程发现  2 Git/LFS  3 缓存计划  4 重复扫描  5 实验清单\n6 UE 资产引用  7 验证并归档计划  8 迁移校验  9 存储报告  0 退出"
        )
        try:
            pick = input("> ").strip().lstrip("\ufeff")
        except EOFError:
            return 0
        if pick == "0":
            return 0
        if pick not in options:
            continue
        op = options[pick]
        argv = [op]
        if op in ("archive", "plan", "assets"):
            argv.append(
                input(
                    {
                        "archive": "计划 JSON",
                        "plan": "启用兼容适配器的已完成录制 Run 目录",
                        "assets": "实验副本 .uproject",
                    }[op]
                    + ": "
                ).strip('" ')
            )
        elif op != "runs":
            argv.append(str(target))
            if op == "migration":
                argv.append(input("已恢复的独立目录: ").strip('" '))
        main(argv)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    for name in ("package-build", "package-accept", "package-reject", "package-status"):
        command = sub.add_parser(name)
        command.add_argument("project", type=Path)
        if name == "package-build":
            from .build_policy import options
            options(command, package=True)
            command.add_argument("--engine", type=Path)
            command.add_argument("--peak-gib", type=int, help="Override the policy estimate for this build")
            command.add_argument("--timeout", type=int, default=7200)
        elif name != "package-status":
            command.add_argument("candidate")
            if name == "package-accept":
                command.add_argument("--evidence", type=Path, required=True)
                command.add_argument("--pin", action="store_true")
    preflight = sub.add_parser("preflight", help="Check peak incremental space before a manual build or capture")
    preflight.add_argument("path", type=directory)
    preflight.add_argument("--peak-gib", type=int, required=True)
    sub.add_parser("volumes", help="Snapshot free space on source, archive and restore volumes").add_argument("paths", nargs="+", type=Path)
    for op in (
        "menu",
        "discover",
        "audit",
        "lfs-audit",
        "dedup",
        "plan",
        "archive",
        "verify",
        "restore",
        "release",
        "migration",
        "cache-review",
        "runs",
        "assets",
    ):
        p = sub.add_parser(op)
        if op != "runs":
            p.add_argument(
                "target",
                type=Path,
                **(
                    {"nargs": "?", "default": Path.cwd()}
                    if op in ("menu", "discover", "audit", "dedup", "lfs-audit")
                    else {}
                ),
            )
        if op == "migration":
            p.add_argument("restored", type=Path)
        if op == "release":
            p.add_argument("--approve", required=True)
        if op == "lfs-audit":
            mode = p.add_mutually_exclusive_group()
            mode.add_argument("--verify-content", action="store_true")
            mode.add_argument("--current", action="store_true", help="Report current checkout coverage and missing Git LFS bytes")
            mode.add_argument("--recover", action="store_true", help="Preflight, pull from origin and verify current Git LFS assets")
    args = parser.parse_args(argv)
    op = args.action
    try:
        if op.startswith("package-"):
            from Tools.Hygiene.packages import manage
            if op == "package-build" and args.dry_run:
                from .build_policy import package_plan
                from .resources import preview
                return preview(package_plan(args))
            print(json.dumps(manage(args), indent=2))
            return 0
        if op == "preflight":
            result = space_budget(args.path, args.peak_gib * 1024**3)
            print(json.dumps(result, indent=2))
            return int(not result["allowed"])
        if op == "volumes":
            print(json.dumps(volumes(args.paths), ensure_ascii=False, indent=2))
            return 0
        if op == "menu":
            return menu(args.target)
        if op in ("archive", "verify", "restore", "release"):
            return report(op, operate(op, args.target, getattr(args, "approve", None)))
        if op == "runs":
            data = {"runs": []}
            for parent in ("Runs", "Labs"):
                for path in sorted((ART / parent).glob("*")):
                    if path.is_dir():
                        manifest = path / "lifecycle.json"
                        row = (
                            json.loads(manifest.read_bytes())
                            if manifest.is_file()
                            else dict(state="legacy-unclassified")
                        )
                        errors = []
                        used = sum(n for _, n in files(path, errors))
                        data["runs"].append(
                            dict(
                                path=str(path),
                                manifest=row,
                                logical_bytes=used,
                                scan_errors=errors,
                            )
                        )
            return report(op, data)
        root = directory(args.target)
        if op == "cache-review":
            return report(op, cache_review(root))
        if op == "assets":
            project = guarded(args.target.resolve(strict=True))
            if project.suffix.lower() != ".uproject" or not any(
                project.is_relative_to(ART / n) for n in ("Labs", "Runs")
            ):
                raise ValueError(
                    "Asset Registry inspection runs in an isolated lab/copy"
                )
            from Tools.environment import find_engine
            from Tools.environment import editors

            mac = sys.platform == "darwin"
            if mac:
                sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "provider/scripts"))
                from enable_plugins import require_closed

                require_closed(project)
            elif any(Path(e["project"]).resolve() == project for e in editors()):
                raise ValueError("Close the lab editor before Asset Registry scan")
            engine = find_engine(
                json.loads(project.read_text(encoding="utf-8-sig"))[
                    "EngineAssociation"
                ],
                None,
            )
            REPORTS.mkdir(parents=True, exist_ok=True)
            output = REPORTS / ("assets-" + uuid.uuid4().hex + ".json")
            script = Path(__file__).with_name("registry_scan.py")
            editor = engine / ("Engine/Binaries/Mac/UnrealEditor-Cmd" if mac
                               else "Engine/Binaries/Win64/UnrealEditor-Cmd.exe")
            cache_args = []
            if mac:
                for flag, name in (("ZenDataPath", "ZenData"), ("LocalDataCachePath", "DDC")):
                    cache = Path(os.environ.get("UE-" + flag, ART / name)).resolve()
                    cache.mkdir(parents=True, exist_ok=True)
                    cache_args.append(f"-{flag}={cache}")
                cache_args.append(f"-abslog={output.with_suffix('.log')}")
            subprocess.run(
                [
                    str(editor),
                    str(project),
                    "-run=pythonscript",
                    f"-script={script}",
                    "-unattended",
                    "-nullrhi",
                    "-nosound",
                    *cache_args,
                ],
                env=dict(os.environ, DEVKIT_ASSET_REPORT=str(output)),
                stdout=sys.stderr if mac else None,
                check=True,
                timeout=900,
            )
            if not output.is_file():
                raise ValueError("Asset Registry returned no report")
            print(output)
            return 0
        if op == "discover":
            data = discover(root)
        elif op == "lfs-audit":
            if args.current or args.recover:
                from Tools.Hygiene.lfs import inventory, invoke, recover

                repo = Path(invoke(root, "rev-parse", "--show-toplevel").stdout.strip()).resolve(strict=True)
                project = args.target.resolve() if args.target.suffix.lower() == ".uproject" else None
                data = recover(repo, project) if args.recover else inventory(repo)
            else:
                data = git_report(root, args.verify_content)
        elif op == "plan":
            data = plan(root)
        elif op == "migration":
            data = compare(root, directory(args.restored))
        else:
            data = audit(root, op == "dedup")
        return report(op, data)
    except (
        ValueError,
        KeyError,
        OSError,
        RuntimeError,
        subprocess.SubprocessError,
        zipfile.BadZipFile,
    ) as exc:
        print(str(exc), file=sys.stderr)
        return 1
