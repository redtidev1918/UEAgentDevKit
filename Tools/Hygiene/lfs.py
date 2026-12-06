"""Readiness and explicit recovery for Git LFS worktrees."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

from Tools.Hygiene.lifecycle import space_budget

HEADER = b"version https://git-lfs.github.com/spec/v1"
ASSET_SUFFIXES = {".uasset", ".umap", ".ubulk", ".uexp"}


def invoke(root, *args, check=True):
    return subprocess.run(
        ["git", "--no-optional-locks", "-C", str(root), *args],
        encoding="utf-8", errors="replace", capture_output=True, check=check, timeout=60,
    )


def environment(root):
    if not shutil.which("git"):
        return {"git": False, "installed": False, "initialized": False}
    version = invoke(root, "lfs", "version", check=False)
    process = invoke(root, "config", "--get", "filter.lfs.process", check=False)
    return {"git": True, "installed": version.returncode == 0,
            "version": version.stdout.strip() or None,
            "initialized": process.stdout.strip() == "git-lfs filter-process",
            "skip_smudge": os.getenv("GIT_LFS_SKIP_SMUDGE", "").lower() in {"1", "true", "yes"}}


def configure(root, install=False, initialize=False):
    state = environment(root)
    if not state["git"]:
        raise ValueError("Install Git before setting up Git LFS")
    if install and not state["installed"]:
        command = (["brew", "install", "git-lfs"] if sys.platform == "darwin" else
                   ["winget", "install", "--exact", "--id", "GitHub.GitLFS", "--source", "winget"]
                   if sys.platform == "win32" else None)
        if not command or not shutil.which(command[0]):
            raise ValueError("Install official Git LFS or make the platform package manager available")
        subprocess.run(command, stdout=sys.stderr, check=True, timeout=600)
        state = environment(root)
    if initialize:
        if not state["installed"]:
            raise ValueError("Git LFS is unavailable in this shell; refresh PATH after installation")
        # Git LFS rejects conflicting filters by default. Configure only filters, not repository hooks.
        invoke(root, "lfs", "install", "--skip-repo")
        state = environment(root)
    return state


def project_pointers(project):
    """Check runtime package stubs without Git or LFS, including exported worktrees."""
    root = project.parent
    roots = [root / "Content", *root.glob("Plugins/**/Content")]
    pointers = []
    for folder in roots:
        for item in folder.rglob("*"):
            if item.suffix.lower() not in ASSET_SUFFIXES or item.is_symlink() or not item.is_file():
                continue
            if item.stat().st_size <= 1024:
                with item.open("rb") as stream:
                    if stream.readline(128).rstrip() == HEADER:
                        pointers.append(str(item.relative_to(root)))
    return sorted(set(pointers))


def require_assets(project):
    pointers = project_pointers(project)
    if pointers:
        raise ValueError(f"{len(pointers)} unresolved Git LFS UE asset pointers, including {pointers[0]}. "
                         "Run ueagent hygiene lfs-audit PROJECT --recover before building or launching.")


def inventory(root, verify_checkout=False):
    config = environment(root)
    if not config["installed"]:
        raise ValueError("Install official Git LFS to inspect missing objects")
    lines = invoke(root, "lfs", "env").stdout.splitlines()
    storage = next((line.partition("=")[2] for line in lines if line.startswith("LocalMediaDir=")), "")
    if not storage or not Path(storage).is_absolute():
        raise ValueError("Git LFS did not report an absolute object-cache directory")
    rows = json.loads(invoke(root, "lfs", "ls-files", "--json").stdout)["files"]
    missing = {row["oid"]: row["size"] for row in rows if not row["downloaded"]}
    pending = [row for row in rows if not row["checkout"]]
    if verify_checkout:
        for row in rows:
            path = root / row["name"]
            if path.is_symlink() or not path.resolve().is_relative_to(root) or not path.is_file():
                raise ValueError(f"Git LFS checkout is missing or outside the worktree: {row['name']}")
            with path.open("rb") as stream:
                actual = hashlib.file_digest(stream, "sha256").hexdigest()
            if actual != row["oid"]:
                raise ValueError(f"Git LFS checkout differs from its recorded object: {row['name']}")
    return dict(environment=config, object_cache=storage, tracked_files=len(rows),
                missing_objects=len(missing), download_bytes=sum(missing.values()),
                pending_paths=[row["name"] for row in pending],
                checkout_bytes=sum(row["size"] for row in pending))


def recover(root, project):
    before = inventory(root)
    estimates = {}
    for path, size in ((root, before["checkout_bytes"]), (Path(before["object_cache"]), before["download_bytes"])):
        while not path.exists():
            path = path.parent
        device = path.stat().st_dev
        location, total = estimates.get(device, (path, 0))
        estimates[device] = (location, total + size)
    budgets = [{"path": str(path), **space_budget(path, size)} for path, size in estimates.values()]
    print(json.dumps({"preflight": budgets, "missing_objects": before["missing_objects"]}), file=sys.stderr)
    if any(not row["allowed"] for row in budgets):
        raise ValueError("Insufficient disk space for Git LFS recovery")
    # Use the configured origin credentials/cache. Override fetch path filters for this one recovery.
    subprocess.run(["git", "-C", str(root), "lfs", "pull", "-I", "", "-X", "", "origin"],
                   stdout=sys.stderr, check=True, timeout=3600)
    check = invoke(root, "-c", "lfs.fetchexclude=", "lfs", "fsck", "--dry-run", check=False)
    if check.returncode:
        raise ValueError("Git LFS integrity check failed. Run git lfs fsck --dry-run for details.")
    after = inventory(root, verify_checkout=True)
    if after["pending_paths"] or after["missing_objects"]:
        raise ValueError("Git LFS recovery left unresolved paths or missing objects")
    if project:
        require_assets(project)
    return dict(status="PASS", preflight=budgets, before=before, after=after)
