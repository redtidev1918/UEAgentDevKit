import hashlib
import os
from pathlib import Path
import subprocess
import shutil
import pytest
from Tools.Hygiene import recovery as rec
from Tools.Hygiene.audit import digest, git_report
from Tools.Hygiene.lifecycle import save, budget
from Tools.Hygiene.cli import compare
from Hooks.check_staged import blocked


@pytest.fixture
def recording(tmp_path, monkeypatch):
    art = tmp_path / "Artifacts"
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".gitignore").write_text("Artifacts/\n")
    monkeypatch.setattr(rec, "ART", art)
    run = art / "Runs/recording-42"
    folder = run / "copy/Saved/LiveCapture/42"
    folder.mkdir(parents=True)
    raw = folder / "video.bgra"
    raw.write_bytes(b"abc" * 5000)
    clip = run / "gameplay.mp4"
    clip.write_bytes(b"fixture")
    save(run / "result.json", dict(status="PASS", sha256=digest(clip), video=clip.name))
    save(run / "lifecycle.json", dict(id=run.name, kind="recording", state="PASS"))
    return run, raw


@pytest.mark.skipif(os.name != "nt", reason="Windows archive and release APIs")
def test_archive_release_restore(recording, tmp_path, monkeypatch):
    run, raw = recording
    plan = tmp_path / "plan.json"
    save(plan, rec.plan(run))
    sha = digest(raw)
    rec.operate("archive", plan)
    rec.operate("verify", plan)
    with pytest.raises(ValueError):
        rec.operate("release", plan, "wrong approval")
    monkeypatch.setattr(rec, "check_idle", lambda _: None)
    with raw.open("rb"), pytest.raises(OSError):
        rec.operate("release", plan, digest(plan))
    raw.write_bytes(b"changed")
    with pytest.raises(ValueError):
        rec.operate("release", plan, digest(plan))
    raw.write_bytes(b"abc" * 5000)
    rec.operate("release", plan, digest(plan))
    assert not raw.exists() and (run / "gameplay.mp4").exists()
    rec.operate("restore", plan)
    assert digest(raw) == sha
    rec.operate("restore", plan)


def test_failed_active_project_and_plugin_are_protected(recording):
    run, raw = recording
    for rel in [
        "copy/Plugins/Vendor/Binaries/library.dll",
        "gameplay.mp4",
        "../other/notes.txt",
    ]:
        with pytest.raises(ValueError):
            rec.scratch(run, rel)
    (run / "copy/.git").mkdir()
    with pytest.raises(ValueError):
        rec.plan(run)
    (run / "copy/.git").rmdir()
    for state in ("running", "FAIL"):
        save(run / "lifecycle.json", dict(kind="recording", id=run.name, state=state))
        with pytest.raises(ValueError):
            rec.plan(run)
    assert raw.exists()


def test_force_added_scratch_is_protected(recording, tmp_path):
    run, raw = recording
    subprocess.run(
        ["git", "-C", str(tmp_path), "add", "-f", "--", str(raw)], check=True
    )
    with pytest.raises(ValueError, match="untracked"):
        rec.check_git_protection(raw)
    assert raw.exists()


def test_staged_hook(tmp_path):
    import sys

    checker = Path(__file__).resolve().parents[2] / "Hooks/check_staged.py"
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    candidate = tmp_path / "Saved/LiveCapture/record.bgra"
    candidate.parent.mkdir(parents=True)
    candidate.write_bytes(b"capture")
    subprocess.run(["git", "add", "-f", "--", str(candidate)], cwd=tmp_path, check=True)
    assert subprocess.run([sys.executable, str(checker)], cwd=tmp_path).returncode == 1


def test_links_and_junctions(recording, tmp_path):
    run, raw = recording
    os.link(raw, run / "other")
    with pytest.raises(ValueError):
        rec.plan(run)
    if os.name != "nt":
        return
    dest = tmp_path / "elsewhere"
    dest.mkdir()
    junction = run / "copy/Intermediate"
    subprocess.run(
        ["cmd.exe", "/d", "/c", "mklink", "/J", str(junction), str(dest)], check=True
    )
    with pytest.raises(ValueError):
        rec.plan(run)
    junction.rmdir()


def test_missing_unpublished_and_corrupt_pointer(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()

    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])

    git("init", "-q")
    git("config", "user.name", "fixture")
    git("config", "user.email", "fixture@example.invalid")
    original = b"unpublished asset"
    oid = hashlib.sha256(original).hexdigest()
    (repo / "sample").write_text(
        f"version https://git-lfs.github.com/spec/v1\noid sha256:{oid}\nsize {len(original)}\n"
    )
    git("add", "sample")
    git("commit", "-qm", "local only")
    (repo / "working.txt").write_text("keep")
    data = git_report(repo)
    assert data["dirty_entries"] and oid in data["lfs"]["local_only_ref_candidates"]
    assert data["lfs"]["missing_or_wrong_size_at_head"] == [oid]
    obj = repo / ".git/lfs/objects" / oid[:2] / oid[2:4] / oid
    obj.parent.mkdir(parents=True, exist_ok=True)
    obj.write_bytes(b"x" * len(original))
    assert git_report(repo, True)["lfs"]["corrupt_head_oids"] == [oid]
    assert (repo / "working.txt").read_text() == "keep"


def test_budget_hook_and_migration(tmp_path):
    with pytest.raises(ValueError):
        budget(tmp_path, shutil.disk_usage(tmp_path).free + 1)
    assert blocked("Plugins/X/Intermediate/a.obj")
    assert not blocked("Plugins/Vendor/Binaries/lib.dll")
    assert not blocked("SourceArt/glove.obj")
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir()
    b.mkdir()
    (a / "file").write_bytes(b"1")
    (b / "file").write_bytes(b"1")
    assert compare(a, b)["status"] == "PASS"
    (b / "file").write_bytes(b"2")
    assert compare(a, b)["status"] == "FAIL"
