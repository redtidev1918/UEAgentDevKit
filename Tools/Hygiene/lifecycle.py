"""Lifecycle records for DevKit-owned runs. Interrupted producers remain active."""

import json
import os
import shutil
import uuid
from pathlib import Path
from datetime import datetime, timezone

from Tools.Hygiene.audit import git, files, digest


def space_budget(run, estimate, reserve_gib=2):
    free = shutil.disk_usage(run).free
    reserve = int(os.environ.get("UEAGENT_RESERVE_GIB", reserve_gib)) * (1024**3)
    target = int(os.environ.get("UEAGENT_TARGET_GIB", reserve // (1024**3))) * (1024**3)
    if reserve < 0 or target < 0 or estimate < 0:
        raise ValueError("Expected a non-negative disk budget")
    projected = free - estimate
    return dict(free=free, estimated_bytes=estimate, reserve_bytes=reserve,
                below_target=projected < max(target, reserve),
                allowed=projected >= reserve)


def budget(run, estimate, reserve_gib=2):
    result = space_budget(run, estimate, reserve_gib)
    save(run / "disk-budget.json", result)
    if not result["allowed"]:
        raise ValueError("Insufficient free space for this run; see disk-budget.json")


def estimate_copy(source):
    errors = []
    total = sum(
        n
        for name in ("Source", "Build", "Content", "Plugins", "Config", "Binaries")
        if (source / name).is_dir()
        for p, n in files(
            source / name, errors, {"intermediate", "saved", "deriveddatacache", ".git"}
        )
    )
    if errors:
        raise ValueError("Cannot estimate source copy: " + errors[0])
    return total


def save(path, value):
    tmp = path.with_name("." + uuid.uuid4().hex)
    tmp.write_text(json.dumps(value, ensure_ascii=True, indent=2), encoding="utf8")
    os.replace(tmp, path)


def begin(run, source, kind, options):
    try:
        head = git(source.parent, "rev-parse", "HEAD").decode().strip()
        dirty = bool(git(source.parent, "status", "--porcelain"))
    except (ValueError, OSError):
        head, dirty = None, None
    inputs = {}
    if source.is_file():
        inputs["descriptor_sha256"] = digest(source)
        if source.suffix.lower() == ".uproject":
            from Tools.environment import find_engine, read_json

            try:
                descriptor = read_json(source)
                engine = (
                    find_engine(descriptor["EngineAssociation"], options.get("engine"))
                    / "Engine"
                )
                inputs.update(
                    engine=read_json(engine / "Build/Build.version"),
                    build_id=read_json(engine / "Binaries/Win64/UnrealEditor.modules")[
                        "BuildId"
                    ],
                    declared_plugins=descriptor.get("Plugins", []),
                )
            except (ValueError, KeyError, OSError) as exc:
                inputs["discovery_error"] = str(exc)
    save(
        run / "lifecycle.json",
        dict(
            id=run.name,
            kind=kind,
            state="running",
            pid=os.getpid(),
            started=datetime.now(timezone.utc).isoformat(),
            source=str(source),
            head=head,
            dirty=dirty,
            options=options,
            inputs=inputs,
            free_at_start=shutil.disk_usage(run).free,
        ),
    )


def cache_review(host):
    """List compiler outputs for review after a successful isolated build."""
    errors = []
    entries = []
    for path, size in files(host, errors, {".git", ".svn", "content", "saved", "sourceart"}):
        parts = [part.casefold() for part in path.relative_to(host).parts]
        if path.suffix.lower() in {".pch", ".obj"} and ("intermediate", "build") in zip(parts, parts[1:]):
            entries.append({"path": str(path), "bytes": size})
    return dict(host=str(host), entries=entries, logical_bytes=sum(x["bytes"] for x in entries),
                status="incomplete" if errors else "pending review", scan_errors=errors)


def finish(run, state, **details):
    path = run / "lifecycle.json"
    record = json.loads(path.read_text(encoding="utf8"))
    if state == "PASS":
        host = run / "copy"
        if details.get("host"):
            host = Path(details["host"])
        managed_lab = run.parent.parent / "Labs"
        if host.is_dir() and host.resolve() == host and (host == run / "copy" or host.parent == managed_lab):
            save(run / "build-cache-review.json", cache_review(host))
            record["cache_review"] = "build-cache-review.json"
    outputs = sorted(p.name for p in run.iterdir() if p.name != "lifecycle.json")
    classifications = {}
    for name in outputs:
        if state not in ("PASS", "READY"):
            role = "incident evidence"
        elif name == "copy":
            role = "isolated playable input; preserve pending review"
        elif name in ("uap.tar", "plugin.tar"):
            role = "recoverable pinned dependency"
        elif name in ("ready.txt", "start.txt"):
            role = "coordination marker"
        else:
            role = "retained output or input evidence"
        classifications[name] = role
    record.update(
        state=state,
        finished=datetime.now(timezone.utc).isoformat(),
        details=details,
        free_at_finish=shutil.disk_usage(run).free,
        outputs=outputs,
        classifications=classifications,
        retention="permanent evidence; reviewed scratch eligible"
        if state == "PASS"
        else ("reusable lab" if state == "READY" else "preserve incident"),
        archive="see HygieneReports plans and HygieneVault",
        restore="hygiene restore PLAN",
    )
    save(path, record)
