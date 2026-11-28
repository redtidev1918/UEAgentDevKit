"""Read-only inventory. Never follow directory junctions or materialize Git LFS content."""

import hashlib
import os
import stat
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

CACHE = {"intermediate", "deriveddatacache", "cooked", "zen", "stagedbuilds"}


def files(root, errors, excluded=()):
    stack = [root]
    while stack:
        folder = stack.pop()
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    try:
                        info = entry.stat(follow_symlinks=False)
                        if (
                            stat.S_ISLNK(info.st_mode)
                            or getattr(info, "st_file_attributes", 0) & 1024
                        ):
                            continue
                        path = Path(entry.path)
                        if stat.S_ISDIR(info.st_mode):
                            if entry.name.casefold() not in excluded:
                                stack.append(path)
                        elif stat.S_ISREG(info.st_mode):
                            yield path, info.st_size
                    except OSError as exc:
                        errors.append(str(exc))
        except OSError as exc:
            errors.append(str(exc))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def git(root, *args, data=None):
    proc = subprocess.run(
        [
            "git",
            "--no-optional-locks",
            "-c",
            "core.fsmonitor=false",
            "-c",
            "filter.lfs.process=",
            "-c",
            "filter.lfs.clean=",
            "-c",
            "filter.lfs.required=false",
            "-C",
            str(root),
            *args,
        ],
        input=data,
        capture_output=True,
        env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0"),
    )
    if proc.returncode:
        raise ValueError(proc.stderr.decode("utf8", "replace").strip() or str(args))
    return proc.stdout


def git_report(root, verify_content=False):
    try:
        common = Path(
            os.fsdecode(
                git(
                    root, "rev-parse", "--path-format=absolute", "--git-common-dir"
                ).strip()
            )
        )
    except ValueError as exc:
        return {"error": str(exc)}

    def lines(*args):
        return git(root, *args).decode("utf8", "replace").splitlines()

    history = git(root, "rev-list", "--objects", "--all").splitlines()
    names = dict((line.partition(b" ")[0], line.partition(b" ")[2]) for line in history)
    objects = git(
        root,
        "cat-file",
        "--batch-check=%(objectname) %(objecttype) %(objectsize)",
        data=b"".join(k + b"\n" for k in names),
    ).splitlines()
    sizes = [
        (int(n), oid)
        for row in objects
        if len(v := row.split()) == 3
        for oid, kind, n in [v]
        if kind == b"blob"
    ]
    head_tree = {
        row.partition(b"\t")[2]: row.partition(b"\t")[0].split()[2]
        for row in git(root, "ls-tree", "-r", "-z", "HEAD").split(b"\0")
        if row
    }
    current = set(head_tree.values())
    unpublished = {
        row.split()[0]
        for row in git(
            root, "rev-list", "--objects", "HEAD", "--not", "--remotes"
        ).splitlines()
    }
    small = [oid for size, oid in sizes if 100 <= size <= 1024]
    pointers = git(
        root, "cat-file", "--batch", data=b"".join(oid + b"\n" for oid in small)
    )
    import io
    import re

    stream = io.BytesIO(pointers)
    media = {}
    pointer_blobs = set()
    for oid in small:
        length = int(stream.readline().split()[-1])
        body = stream.read(length)
        stream.read(1)
        match = re.fullmatch(
            rb"version https://git-lfs.github.com/spec/v1\r?\n(?:ext-[^\n]+\n)*oid sha256:([a-f0-9]{64})\r?\nsize (\d+)\r?\n?",
            body,
        )
        if match:
            pointer_blobs.add(oid)
            key = match[1].decode()
            flags = media.setdefault(key, [int(match[2]), False, False])
            flags[1] |= oid in current
            flags[2] |= oid in unpublished
    config = (
        lines("config", "--get-regexp", "^lfs[.]storage$")
        if "lfs.storage" in lines("config", "--name-only", "--list")
        else []
    )
    storage = Path(config[-1].split(" ", 1)[1]) if config else Path("lfs")
    base = (common / storage / "objects").resolve()
    missing = []
    corrupt = []
    for key, (size, head, _) in media.items():
        obj = base / key[:2] / key[2:4] / key
        if head and (not obj.is_file() or obj.stat().st_size != size):
            missing.append(key)
        elif head and verify_content and digest(obj) != key:
            corrupt.append(key)
    status = lines("status", "--porcelain", "--untracked-files=normal")
    paths = [
        p
        for p, v in head_tree.items()
        if v in pointer_blobs or p.lower().endswith((b".umap", b".uasset"))
    ]
    attrs = git(
        root,
        "check-attr",
        "--cached",
        "-z",
        "--stdin",
        "filter",
        data=b"".join(p + b"\0" for p in paths),
    ).split(b"\0")
    rules = [
        os.fsdecode(p)
        for p, attr, value in zip(attrs[::3], attrs[1::3], attrs[2::3])
        if value != b"lfs" or head_tree[p] not in pointer_blobs
    ]
    return dict(
        common_dir=str(common),
        head=lines("rev-parse", "HEAD")[0],
        dirty_entries=len(status),
        worktrees=lines("worktree", "list", "--porcelain"),
        branches=lines("branch", "-vv"),
        git_objects=lines("count-objects", "-v"),
        historical_largest=[
            dict(bytes=n, path=os.fsdecode(names[o]))
            for n, o in sorted(sizes, reverse=True)[:12]
        ],
        lfs=dict(
            storage=str(base),
            history_oids=len(media),
            head_oids=sum(v[1] for v in media.values()),
            history_unique_bytes=sum(v[0] for v in media.values()),
            head_unique_bytes=sum(v[0] for v in media.values() if v[1]),
            corrupt_head_oids=corrupt if verify_content else None,
            missing_or_wrong_size_at_head=missing,
            local_only_ref_candidates=[k for k, v in media.items() if v[2]],
            remote_object_presence="unknown; local remote-tracking refs only",
            asset_or_pointer_rule_warnings=rules,
            tracked_rules=lines("ls-files", "*gitattributes"),
        ),
    )


def audit(root, duplicates=False):
    errors, projects, sizes, buckets = [], [], defaultdict(list), Counter()
    for path, n in files(root, errors):
        parts = tuple(x.lower() for x in path.relative_to(root).parts)
        if path.suffix.lower() == ".uproject":
            projects.append(str(path))
        group = next(
            (s for s in parts[:-1] if s in CACHE),
            parts[0] if len(parts) > 1 else "(root)",
        )
        buckets[group] += n
        if duplicates and n and ".git" not in parts:
            sizes[n].append(path)
    groups = []
    for size, paths in sizes.items():
        if len(paths) < 2:
            continue
        hashes = defaultdict(list)
        for path in paths:
            try:
                hashes[digest(path)].append(str(path))
            except OSError as exc:
                errors.append(str(exc))
        groups.extend(
            dict(bytes_each=size, sha256=h, paths=ps)
            for h, ps in hashes.items()
            if len(ps) > 1
        )
    return dict(
        root=str(root),
        projects=sorted(projects),
        logical_bytes=sum(buckets.values()),
        categories=dict(buckets),
        scan_errors=errors,
        git=git_report(root),
        duplicates=groups,
        reclaimable_bytes_verified=0,
    )
