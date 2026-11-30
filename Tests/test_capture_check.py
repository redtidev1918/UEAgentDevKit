import json

import pytest

from Tools.capture_check import check_frames


def scenario(tmp_path, samples):
    path = tmp_path / "events.jsonl"
    rows = [{"type": "command", "frame": 10}]
    rows.extend(dict(type="sample", frame=f, engine_frame=e, game_delta_s=dt) for f, e, dt in samples)
    path.write_text("\n".join(map(json.dumps, rows)), encoding="utf-8")
    return path


def test_fixed_step_samples(tmp_path):
    path = scenario(tmp_path, [(10, 101, 1 / 60), (11, 102, 1 / 60), (12, 103, 1 / 60)])
    assert check_frames(path, 11, 12, 60)["samples"] == 2
    with pytest.raises(ValueError, match="time step"):
        check_frames(path, 10, 12, 30)
    with pytest.raises(ValueError, match="endpoints"):
        check_frames(path, 9, 12, 60)


@pytest.mark.parametrize("second", [(12, 103), (10, 101), (11, 104), (11, 100)])
def test_gap_or_duplicate_is_rejected(tmp_path, second):
    path = scenario(tmp_path, [(10, 101, 1 / 60), (*second, 1 / 60)])
    with pytest.raises(ValueError, match="out of order"):
        check_frames(path)


def test_capture_clock_is_not_simulation_clock(tmp_path):
    path = tmp_path / "frames.csv"
    path.write_text("time,engine_frame,width,height\n0.0,34,1280,720\n0.02,35,1280,720\n", encoding="utf-8")
    result = check_frames(path)
    assert result["capture_clock_ms"] == {"median": 20.0, "max": 20.0}
    assert "fixed_simulation_fps" not in result
    with pytest.raises(ValueError, match="time step"):
        check_frames(path, fixed_fps=60)
    path.write_text("time,engine_frame\n0.03,34\n0.02,35\n", encoding="utf-8")
    with pytest.raises(ValueError, match="timestamps"):
        check_frames(path)
