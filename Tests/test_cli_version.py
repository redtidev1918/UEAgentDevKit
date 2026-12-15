"""Check the source CLI and, on macOS CI, the installed console script."""
import os
from pathlib import Path
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def test_version_outside_checkout(tmp_path):
    expected = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    (tmp_path / "pyproject.toml").write_text('[project]\nname = "other"\nversion = "99.0"\n')
    commands = [[sys.executable, str(ROOT / "ueagent.py")]]
    if installed := os.environ.get("UEAGENT_TEST_CLI"):
        commands.append([installed])
    for command in commands:
        result = subprocess.run([*command, "--version"], cwd=tmp_path, text=True, capture_output=True)
        assert result.returncode == 0, result.stderr
        assert result.stdout == f"ueagent {expected}\n"
        assert result.stderr == ""


def test_missing_action_still_fails(tmp_path):
    result = subprocess.run([sys.executable, str(ROOT / "ueagent.py")], cwd=tmp_path, capture_output=True)
    assert result.returncode == 2
