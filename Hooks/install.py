"""Install the shared staged-path check into one repository's local Git hooks."""
import argparse
import os
from pathlib import Path
import shlex
import subprocess


def install(repo):
    args = ["git", "-C", str(repo), "rev-parse", "--path-format=absolute"]
    common = Path(subprocess.check_output([*args, "--git-common-dir"], text=True).strip())
    hook = Path(subprocess.check_output([*args, "--git-path", "hooks/pre-commit"], text=True).strip())
    if hook.resolve() != common.resolve() / "hooks/pre-commit":
        raise ValueError("Custom hooks directory: integrate the checker with the existing hook")
    for value in os.environ.get("UEAGENT_PROTECTED_ROOTS", "").split(os.pathsep):
        if value:
            root = Path(value).expanduser().resolve()
            if repo.resolve().is_relative_to(root) or common.resolve().is_relative_to(root):
                raise ValueError("Protected source project")
    checker = Path(__file__).resolve().with_name("check_staged.py")
    hook.parent.mkdir(exist_ok=True)
    with hook.open("x", encoding="utf8", newline="\n") as stream:
        stream.write("#!/bin/sh\nexec python -X utf8 " + shlex.quote(checker.as_posix()) + "\n")
    hook.chmod(0o755)
    return hook


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    try:
        print(install(parser.parse_args().repo))
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, str(exc) + "\n")
