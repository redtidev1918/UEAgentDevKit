"""Manage the shared staged-path check in a repository's local Git hooks."""

import argparse
from contextlib import contextmanager
import os
from pathlib import Path, PurePosixPath, PureWindowsPath
import shlex
import stat
import subprocess
import tempfile


def git_path(repo, *args):
    result = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--path-format=absolute", *args],
        encoding="utf-8",
        capture_output=True,
    )
    if result.returncode:
        error = result.stderr.strip()
        if args[0] == "--git-path":
            raise ValueError(f"Cannot resolve the Hook path in {repo}: {error}. Check core.hooksPath.")
        raise ValueError(f"Cannot locate the Git working tree at {repo}: {error}. Use a Git working tree.")
    return Path(result.stdout.rstrip("\r\n"))


def hook_path(repo):
    try:
        top = git_path(repo, "--show-toplevel").resolve()
        common = git_path(top, "--git-common-dir").resolve()
        hook = git_path(top, "--git-path", "hooks") / "pre-commit"
    except FileNotFoundError as exc:
        raise ValueError("Git is unavailable. Install Git and put it on PATH.") from exc

    for value in os.environ.get("UEAGENT_PROTECTED_ROOTS", "").split(os.pathsep):
        if value:
            root = Path(value).expanduser().resolve()
            if any(path.is_relative_to(root) for path in (top, common, hook.parent.resolve())):
                raise ValueError(f"Protected source project or hooks directory under {root}.")
    return hook


def read_regular(path):
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(mode):
        raise ValueError(f"{path} is not a regular file. Review it manually.")
    return path.read_bytes(), stat.S_IMODE(mode)


def legacy_hook(data):
    # Match the full two-line script. The first installer emitted shlex
    # quoting; some deployments also have the same command double-quoted.
    prefix = "#!/bin/sh\nexec python -X utf8 "
    try:
        script = data.decode("utf-8").replace("\r\n", "\n")
        if not script.startswith(prefix) or script.count("\n") != 2 or not script.endswith("\n"):
            return False
        argument, = shlex.split(script[len(prefix):-1])
    except ValueError:
        return False
    path = PurePosixPath(argument)
    if not (path.is_absolute() or PureWindowsPath(argument).is_absolute()):
        return False
    if path.parts[-2:] != ("Hooks", "check_staged.py"):
        return False
    if script == prefix + shlex.quote(argument) + "\n":
        return True
    if not any(char in argument for char in ("\\", '"', "$", "\x60")):
        return script == prefix + '"' + argument + '"\n'
    return False


def create_file(path, data, mode):
    with path.open("xb") as stream:
        try:
            stream.write(data)
            stream.flush()
            path.chmod(mode)
        except OSError:
            stream.close()
            path.unlink()
            raise


def replace_file(path, previous, data, mode):
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".ueagentdevkit-", delete=False) as stream:
        temporary = Path(stream.name)
    try:
        temporary.write_bytes(data)
        temporary.chmod(mode)
        if read_regular(path) != previous:
            raise ValueError(f"{path} changed during the operation. Review it and retry.")
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def lock_hook(hook):
    lock = hook.with_name("pre-commit.ueagentdevkit.lock")
    try:
        stream = lock.open("xb")
    except FileExistsError as exc:
        raise ValueError(
            f"Hook operation already in progress ({lock}). "
            "If interrupted, inspect the Hook and backup before removing the stale lock."
        ) from exc
    try:
        stream.close()
        yield
    finally:
        lock.unlink()


def install(repo, *, migrate=False, uninstall=False):
    hook = hook_path(repo)
    backup = hook.with_name("pre-commit.ueagentdevkit-legacy")
    template = Path(__file__).resolve().with_name("pre-commit").read_bytes().replace(b"\r\n", b"\n")
    try:
        if uninstall and not hook.parent.exists():
            return hook
        hook.parent.mkdir(parents=True, exist_ok=True)
        with lock_hook(hook):
            current = read_regular(hook)
            original = read_regular(backup)
            if current and current[0] == template:
                if uninstall:
                    if original:
                        if not legacy_hook(original[0]):
                            raise ValueError(f"Unrecognized backup at {backup}. Review it before restoring.")
                        replace_file(hook, current, *original)
                        backup.unlink()
                        print(f"Restored legacy Hook at {hook}. Its old DevKit path may be invalid.")
                    else:
                        if read_regular(hook) != current:
                            raise ValueError(f"{hook} changed during the operation. Review it and retry.")
                        hook.unlink()
                    return hook
                return hook

            if original:
                raise ValueError(f"Existing backup at {backup}. Review it and the current Hook before retrying.")
            if current:
                if not uninstall and legacy_hook(current[0]):
                    if not migrate:
                        raise ValueError(f"Legacy DevKit Hook at {hook}. Use --migrate to back it up and replace it.")
                    create_file(backup, *current)
                    replace_file(hook, current, template, 0o755)
                    print(f"Migrated legacy Hook at {hook}. Backup: {backup}")
                else:
                    raise ValueError(f"Existing pre-commit Hook at {hook} is outside this operation. Review it manually.")
            elif not uninstall:
                if migrate:
                    raise ValueError(f"No legacy Hook at {hook}. Run without --migrate to install.")
                create_file(hook, template, 0o755)
    except OSError as exc:
        raise ValueError(f"Cannot update Hook at {hook}: {exc}. Check directory access and existing files.") from exc
    return hook


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--migrate", action="store_true", help="Back up and replace a recognized legacy Hook")
    actions.add_argument("--uninstall", action="store_true", help="Remove this Hook or restore its legacy backup")
    options = parser.parse_args()
    try:
        print(install(options.repo, migrate=options.migrate, uninstall=options.uninstall))
    except (OSError, RuntimeError, ValueError) as exc:
        parser.exit(1, f"UEAgentDevKit Hook: {exc}\n")


if __name__ == "__main__":
    main()
