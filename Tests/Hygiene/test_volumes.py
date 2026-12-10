import json

from Tools.Hygiene.cli import main
from Tools.Hygiene.lifecycle import finish, save


def test_volume_snapshot_groups_two_paths_on_same_disk(tmp_path, capsys):
    other = tmp_path / "restore"
    other.mkdir()
    assert main(["volumes", str(tmp_path), str(other)]) == 0
    volume, = json.loads(capsys.readouterr().out)
    assert volume["paths"] == [str(tmp_path.resolve()), str(other.resolve())]
    assert 0 <= volume["free_bytes"] <= volume["total_bytes"]


def test_volume_snapshot_rejects_missing_directory(tmp_path):
    missing = tmp_path / "missing"
    assert main(["volumes", str(missing)]) == 1
    assert not missing.exists()


def test_successful_copy_lists_cache_and_failed_copy_preserves_scene(tmp_path):
    for state in ("PASS", "ERROR"):
        run = tmp_path / state
        host = run / "copy"
        for rel in ("Plugins/P/Intermediate/Build/test.pch", "SourceArt/glove.obj", "Binaries/game.dll"):
            path = host / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"item")
        save(run / "lifecycle.json", {"state": "running"})
        finish(run, state)
        review = run / "build-cache-review.json"
        assert review.exists() == (state == "PASS")
        if state == "PASS":
            assert json.loads(review.read_text())["entries"] == [
                {"path": str(host / "Plugins/P/Intermediate/Build/test.pch"), "bytes": 4}]
