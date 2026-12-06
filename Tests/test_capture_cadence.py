import runpy
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest


@pytest.mark.parametrize("platform", ["darwin", "win32"])
def test_capture_cadence_at_sixty_slate_ticks(platform, monkeypatch):
    times = [i / 60 for i in range(60)]
    ticks = iter([0, *times])
    frames = []
    viewport = SimpleNamespace(begin_frames=lambda *_: True, take_frame=frames.append)
    monkeypatch.setitem(sys.modules, "unreal", SimpleNamespace(ViewportFrames=viewport))
    script = Path(__file__).resolve().parents[1] / "Tools/Capture/session.py"
    module = runpy.run_path(str(script))
    capture = module["Capture"]
    monkeypatch.setitem(capture.frame.__globals__, "sys", SimpleNamespace(platform=platform))
    monkeypatch.setitem(capture.frame.__globals__, "time", SimpleNamespace(
        perf_counter=lambda: next(ticks), time_ns=lambda: 1,
    ))
    run = capture(None, Path.cwd(), 1, audio=False)
    for _ in range(60):
        run.frame()
    expected = []
    for tick in times:
        if tick - (expected[-1] if expected else -1) >= 1 / 30:
            expected.append(tick)
    if platform == "win32":
        assert frames == expected
    else:
        assert len(frames) == 30
