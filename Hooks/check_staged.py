"""Check only staged paths. SourceArt OBJ meshes and plugin redistributables are valid."""

from pathlib import PurePosixPath
import os
import subprocess
import sys


def blocked(name):
    p = PurePosixPath(name.lower())
    return (
        p.parts[0] in {"artifacts", ".vs", "deriveddatacache", "intermediate"}
        or p.parts[:2] in {
            ("saved", "cooked"),
            ("saved", "livecapture"),
            ("saved", "livecaptures"),
            ("saved", "stagedbuilds"),
        }
        or ("plugins" in p.parts and "intermediate" in p.parts)
    )


if __name__ == "__main__":
    try:
        changes = subprocess.check_output(
            ["git", "diff", "--cached", "--diff-filter=ACMR", "--name-only", "-z"]
        )
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"Cannot read the Git index: {exc}. Verify Git is available and the index is readable.", file=sys.stderr)
        sys.exit(2)
    bad = [
        os.fsdecode(p) for p in changes.split(b"\0") if p and blocked(os.fsdecode(p))
    ]
    for path in bad:
        print("Generated path in Git index:", path, file=sys.stderr)
    if bad:
        print("Unstage the generated paths and try the commit again.", file=sys.stderr)
    sys.exit(bool(bad))
