import hashlib
from pathlib import Path
import shutil
import subprocess

import pytest

from Tools.Hygiene import lfs


def test_unreal_asset_gate_without_git(tmp_path):
    project = tmp_path / "Game.uproject"
    content = tmp_path / "Plugins/Example/Content"
    content.mkdir(parents=True)
    asset = content / "Level.umap"
    asset.write_bytes(lfs.HEADER + b"\n")
    with pytest.raises(ValueError, match="unresolved Git LFS"):
        lfs.require_assets(project)
    asset.write_bytes(b"\xc1\x83\x2a\x9e")
    lfs.require_assets(project)


@pytest.mark.skipif(not shutil.which("git-lfs"), reason="official Git LFS executable")
def test_inventory_and_local_recovery(tmp_path, monkeypatch):
    root, remote, work = (tmp_path / name for name in ("source", "origin", "checkout"))
    for folder in (root, remote):
        folder.mkdir()
    lfs.invoke(remote, "init", "--bare")
    lfs.invoke(root, "init")
    lfs.invoke(root, "lfs", "install", "--local", "--skip-repo")
    lfs.invoke(root, "config", "user.name", "LFS Fixture")
    lfs.invoke(root, "config", "user.email", "lfs@example.invalid")
    lfs.invoke(root, "lfs", "track", "*.uasset")
    (root / "Content").mkdir()
    asset = b"\xc1\x83\x2a\x9e" + bytes(4096)
    (root / "Content/Asset.uasset").write_bytes(asset)
    lfs.invoke(root, "add", ".")
    lfs.invoke(root, "commit", "-m", "Add LFS project asset")
    lfs.invoke(root, "remote", "add", "origin", str(remote))
    lfs.invoke(root, "push", "origin", "HEAD")
    lfs.invoke(root, "lfs", "push", "origin", "HEAD")
    monkeypatch.setenv("GIT_LFS_SKIP_SMUDGE", "1")
    lfs.invoke(root, "clone", str(remote), str(work))
    before = lfs.inventory(work)
    assert before["missing_objects"] == 1
    assert before["download_bytes"] == len(asset)
    assert before["pending_paths"] == ["Content/Asset.uasset"]
    config = (work / ".git/config").read_bytes()
    monkeypatch.setenv("UEAGENT_RESERVE_GIB", "0")
    result = lfs.recover(work, work / "Game.uproject")
    assert result["status"] == "PASS"
    assert (work / "Content/Asset.uasset").read_bytes() == asset
    digest = hashlib.sha256(asset).hexdigest()
    assert (Path(result["after"]["object_cache"]) / digest[:2] / digest[2:4] / digest).read_bytes() == asset
    assert (work / ".git/config").read_bytes() == config

    (work / "Content/Asset.uasset").write_bytes(b"x" * len(asset))
    with pytest.raises(ValueError, match="differs from its recorded object"):
        lfs.inventory(work, verify_checkout=True)
    assert (work / "Content/Asset.uasset").read_bytes() == b"x" * len(asset)
