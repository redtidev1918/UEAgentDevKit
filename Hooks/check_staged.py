"""Check only staged paths. SourceArt OBJ meshes and plugin redistributables are valid."""

from pathlib import PurePosixPath
import os
import subprocess
import sys


def blocked(name):
    p = PurePosixPath(name.lower())
    return (
        p.parts[0] in {"artifacts", ".vs", "deriveddatacache", "intermediate"}
        or p.parts[:2]
        in {("saved", "cooked"), ("saved", "livecapture"), ("saved", "stagedbuilds")}
        or ("plugins" in p.parts and "intermediate" in p.parts)
    )


if __name__ == "__main__":
    changes = subprocess.check_output(
        ["git", "diff", "--cached", "--diff-filter=ACMR", "--name-only", "-z"]
    )
    bad = [
        os.fsdecode(p) for p in changes.split(b"\0") if p and blocked(os.fsdecode(p))
    ]
    for path in bad:
        print("Generated path in Git index:", path, file=sys.stderr)
    sys.exit(bool(bad))
