import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

import pytest

from Hooks.install import install


HOOKS = Path(__file__).resolve().parents[2] / "Hooks"
CHECKER = HOOKS / "check_staged.py"


def git(repo, *args, env=None, check=True):
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        env=env,
        capture_output=True,
        encoding="utf-8",
        check=check,
    )


def stage(repo, path):
    file = repo / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("fixture\n", encoding="utf-8")
    git(repo, "add", "--", path)


def make_devkit(root):
    (root / "Hooks").mkdir(parents=True)
    return Path(shutil.copyfile(CHECKER, root / "Hooks" / CHECKER.name))


@pytest.fixture
def checkout(tmp_path, monkeypatch):
    repo = tmp_path / "game repo"
    repo.mkdir()
    global_config = tmp_path / "empty.gitconfig"
    global_config.touch()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(global_config))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.delenv("UEAGENT_PROTECTED_ROOTS", raising=False)
    monkeypatch.delenv("UEAGENTDEVKIT_ROOT", raising=False)
    monkeypatch.setenv("PATH", str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"])
    git(repo, "init", "--quiet")
    git(repo, "config", "user.name", "Hook Test")
    git(repo, "config", "user.email", "hook@example.invalid")

    user_dir = tmp_path / "isolated home"
    user_dir.mkdir()
    monkeypatch.setenv("APPDATA", str(user_dir))
    monkeypatch.setenv("USERPROFILE", str(user_dir))
    monkeypatch.setenv("HOME", str(user_dir))
    if sys.platform == "win32":
        config = user_dir / "UEAgentDevKit" / "root.txt"
    else:
        config = user_dir / "Library" / "Application Support" / "UEAgentDevKit" / "root.txt"
    config.parent.mkdir(parents=True)
    return repo, config


def commit(repo, *, env=None):
    return git(repo, "commit", "-m", "Hook fixture", env=env, check=False)


def rejected(repo, message):
    before = git(repo, "ls-files", "--stage", "-z").stdout
    result = commit(repo)
    assert result.returncode != 0, result.stdout
    assert message in result.stderr
    assert git(repo, "ls-files", "--stage", "-z").stdout == before
    return result.stderr


def test_install_checks_real_commits_and_uninstalls(checkout, monkeypatch):
    repo, _ = checkout
    monkeypatch.setenv("UEAGENTDEVKIT_ROOT", str(HOOKS.parent))
    hook = install(repo)
    assert hook.resolve() == (repo / ".git" / "hooks" / "pre-commit").resolve()
    before = hook.read_bytes(), hook.stat().st_mtime_ns
    assert install(repo) == hook
    assert (hook.read_bytes(), hook.stat().st_mtime_ns) == before

    stage(repo, "Source/regular.cpp")
    (repo / "Saved" / "Cooked").mkdir(parents=True)
    (repo / "Saved" / "Cooked" / "unstaged.pak").touch()
    assert commit(repo).returncode == 0

    stage(repo, "Intermediate/generated.obj")
    rejected(repo, "Generated path in Git index: Intermediate/generated.obj")
    install(repo, uninstall=True)
    assert not hook.exists()
    assert commit(repo).returncode == 0


@pytest.mark.parametrize(
    "path",
    [
        "Artifacts/a",
        ".vs/a",
        "DerivedDataCache/a",
        "Intermediate/a",
        "Saved/Cooked/a",
        "Saved/LiveCapture/a",
        "Saved/LiveCaptures/a",
        "Saved/StagedBuilds/a",
        "Plugins/Sample/Intermediate/a",
    ],
)
def test_rejects_generated_paths(checkout, monkeypatch, path):
    repo, _ = checkout
    monkeypatch.setenv("UEAGENTDEVKIT_ROOT", str(HOOKS.parent))
    install(repo)
    stage(repo, path)
    rejected(repo, f"Generated path in Git index: {path}")
    assert (repo / path).read_text(encoding="utf-8") == "fixture\n"


def test_config_move_and_live_update(checkout, tmp_path):
    repo, config = checkout
    source = tmp_path / "old DevKit"
    destination = tmp_path / "new DevKit 迁移"
    make_devkit(source)
    config.write_text(f"{source}\n", encoding="utf-8-sig")
    hook = install(repo)
    before = hook.read_bytes(), hook.stat().st_mtime_ns
    stage(repo, "one.txt")
    assert commit(repo).returncode == 0

    source.rename(destination)
    stage(repo, "two.txt")
    rejected(repo, "does not exist")
    config.write_text(f"{destination}\n", encoding="utf-8")
    assert commit(repo).returncode == 0

    checker = destination / "Hooks" / CHECKER.name
    checker.write_text("raise RuntimeError('checker regression')\n", encoding="utf-8")
    stage(repo, "three.txt")
    diagnostics = rejected(repo, "Review the traceback")
    assert "RuntimeError: checker regression" in diagnostics
    shutil.copyfile(CHECKER, checker)
    assert commit(repo).returncode == 0
    assert (hook.read_bytes(), hook.stat().st_mtime_ns) == before


def test_windows_drive_migration(checkout, tmp_path):
    if sys.platform != "win32":
        pytest.skip("Windows drive-letter integration")
    from_dir = os.environ.get("UEAGENT_HOOK_TEST_FROM")
    to_dir = os.environ.get("UEAGENT_HOOK_TEST_TO")
    if not from_dir and not to_dir:
        pytest.skip("Set UEAGENT_HOOK_TEST_FROM and UEAGENT_HOOK_TEST_TO to existing roots on different drives")
    assert from_dir and to_dir
    from_root, to_root = Path(from_dir).resolve(strict=True), Path(to_dir).resolve(strict=True)
    assert from_root.drive.casefold() != to_root.drive.casefold()

    repo, config = checkout
    with tempfile.TemporaryDirectory(dir=from_root, prefix="Hook old ") as old, \
         tempfile.TemporaryDirectory(dir=to_root, prefix="Hook new ") as new:
        source = Path(old) / "DevKit with spaces"
        destination = Path(new) / source.name
        checker = make_devkit(source)

        # Exercise the deployed double-quoted template on the old drive.
        hook = repo / ".git" / "hooks" / "pre-commit"
        original = f'#!/bin/sh\nexec python -X utf8 "{checker.as_posix()}"\n'.encode("utf-8")
        hook.write_bytes(original)
        hook.chmod(0o755)
        stage(repo, "legacy.txt")
        assert commit(repo).returncode == 0

        config.write_text(f"{source}\n", encoding="utf-8")
        install(repo, migrate=True)
        managed = hook.read_bytes()
        backup = hook.with_name("pre-commit.ueagentdevkit-legacy")
        assert backup.read_bytes() == original
        assert install(repo, migrate=True).read_bytes() == managed
        stage(repo, "before.txt")
        assert commit(repo).returncode == 0

        shutil.move(source, destination)
        stage(repo, "after.txt")
        rejected(repo, "does not exist")
        config.write_text(f"{destination}\n", encoding="utf-8")
        assert commit(repo).returncode == 0
        assert hook.read_bytes() == managed

        install(repo, uninstall=True)
        assert hook.read_bytes() == original and not backup.exists()
        stage(repo, "rollback.txt")
        rejected(repo, "can't open file")
        install(repo, migrate=True)
        assert commit(repo).returncode == 0


def test_environment_overrides_config_and_resolves_home(checkout, monkeypatch):
    repo, config = checkout
    home = Path.home()
    valid = home / "DevKit with spaces"
    make_devkit(valid)
    config.write_text(str(home / "missing"), encoding="utf-8")
    install(repo)

    monkeypatch.setenv("UEAGENTDEVKIT_ROOT", "~/DevKit with spaces")
    stage(repo, "one.txt")
    assert commit(repo).returncode == 0

    config.write_text(str(valid), encoding="utf-8")
    monkeypatch.setenv("UEAGENTDEVKIT_ROOT", str(home / "gone"))
    stage(repo, "two.txt")
    rejected(repo, "Correct UEAGENTDEVKIT_ROOT")
    monkeypatch.delenv("UEAGENTDEVKIT_ROOT")
    assert commit(repo).returncode == 0


def test_lookup_errors_block_commit(checkout, tmp_path):
    repo, config = checkout
    install(repo)
    stage(repo, "one.txt")
    rejected(repo, "UEAGENTDEVKIT_ROOT is unset")

    config.mkdir()
    rejected(repo, "Cannot read configuration")
    config.rmdir()
    config.write_bytes(b"\xff")
    rejected(repo, "is not UTF-8")
    config.write_text("one\ntwo\n", encoding="utf-8")
    rejected(repo, "exactly one absolute DevKit path")
    config.write_text("relative/path", encoding="utf-8")
    rejected(repo, "must contain an absolute DevKit path")

    config.write_text(str(tmp_path), encoding="utf-8")
    rejected(repo, "check_staged.py is missing")


def test_missing_python_blocks_commit(checkout, tmp_path, monkeypatch):
    repo, _ = checkout
    install(repo)
    stage(repo, "one.txt")
    executable = str(Path(shutil.which("git")).resolve())
    monkeypatch.setenv("PATH", str(tmp_path))
    result = subprocess.run(
        [executable, "-C", str(repo), "commit", "-m", "Hook fixture"],
        capture_output=True, text=True,
    )
    assert result.returncode != 0
    assert "Python 3.11+ is unavailable" in result.stderr


@pytest.mark.parametrize("quote", [shlex.quote, lambda path: f'"{path}"'])
def test_legacy_migration_and_rollback(checkout, tmp_path, quote):
    repo, config = checkout
    checker = make_devkit(tmp_path / "DevKit space")
    config.write_text(str(checker.parent.parent), encoding="utf-8")
    hook = repo / ".git" / "hooks" / "pre-commit"
    original = ("#!/bin/sh\nexec python -X utf8 " + quote(checker.as_posix()) + "\n").encode()
    hook.write_bytes(original)
    hook.chmod(0o755)

    with pytest.raises(ValueError, match="Use --migrate"):
        install(repo)
    assert hook.read_bytes() == original
    installer = [sys.executable, str(HOOKS / "install.py"), str(repo)]
    result = subprocess.run([*installer, "--migrate"], capture_output=True, encoding="utf-8", check=True)
    assert "Migrated legacy Hook" in result.stdout
    backup = hook.with_name("pre-commit.ueagentdevkit-legacy")
    assert backup.read_bytes() == original
    stage(repo, "one.txt")
    assert commit(repo).returncode == 0

    result = subprocess.run([*installer, "--uninstall"], capture_output=True, encoding="utf-8", check=True)
    assert "Its old DevKit path may be invalid" in result.stdout
    assert hook.read_bytes() == original
    assert not backup.exists()
    stage(repo, "two.txt")
    assert commit(repo).returncode == 0


@pytest.mark.parametrize("managed", [False, True])
def test_custom_hook_is_preserved(checkout, managed):
    repo, _ = checkout
    hook = repo / ".git" / "hooks" / "pre-commit"
    template = (
        (HOOKS / "pre-commit").read_bytes() if managed
        else b'#!/bin/sh\nexec python -X utf8 "/elsewhere/Hooks/check_staged.py"\n'
    )
    script = template + b"echo unexpected\n"
    hook.write_bytes(script)
    for options in ({}, {"migrate": True}, {"uninstall": True}):
        with pytest.raises(ValueError, match="Existing pre-commit Hook"):
            install(repo, **options)
        assert hook.read_bytes() == script
        assert not hook.with_name("pre-commit.ueagentdevkit-legacy").exists()


@pytest.mark.parametrize("location", ["default", "relative", "absolute"])
def test_custom_path_and_worktree(checkout, tmp_path, monkeypatch, location):
    repo, _ = checkout
    monkeypatch.setenv("UEAGENTDEVKIT_ROOT", str(HOOKS.parent))
    stage(repo, "initial.txt")
    assert commit(repo).returncode == 0
    worktree = tmp_path / "linked tree"
    git(repo, "worktree", "add", "-b", "linked", str(worktree))
    if location == "relative":
        configured = "repo hooks"
        expected = worktree / configured / "pre-commit"
    elif location == "absolute":
        configured = str(tmp_path / "shared hooks")
        expected = Path(configured) / "pre-commit"
    else:
        expected = repo / ".git" / "hooks" / "pre-commit"
    if location != "default":
        git(repo, "config", "core.hooksPath", configured)

    inner = worktree / "subdir"
    inner.mkdir()
    assert install(inner).resolve() == expected.resolve()
    if location == "relative":
        assert install(repo).resolve() == (repo / configured / "pre-commit").resolve()
    else:
        assert install(repo).resolve() == expected.resolve()

    stage(worktree, "Saved/LiveCaptures/clip")
    rejected(worktree, "Generated path in Git index")
    if location != "default":
        assert git(repo, "config", "--get", "core.hooksPath").stdout.strip() == configured
        assert not (repo / ".git" / "hooks" / "pre-commit").exists()

    monkeypatch.setenv("UEAGENT_PROTECTED_ROOTS", str(repo))
    with pytest.raises(ValueError, match="Protected source"):
        install(worktree, uninstall=True)


def test_install_errors(checkout, tmp_path, monkeypatch):
    repo, _ = checkout
    with pytest.raises(ValueError, match="Use a Git working tree"):
        install(tmp_path)
    blocker = repo / "file-as-hook-directory"
    blocker.touch()
    git(repo, "config", "core.hooksPath", blocker.name)
    with pytest.raises(ValueError, match="Check core.hooksPath|Cannot update Hook"):
        install(repo)

    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(ValueError, match="Git is unavailable"):
        install(repo)
