"""Offline regressions for TimingInsights.ExportTimingEvents CSV analysis."""
import pytest

from Tools.perf import analyze


HEADER = "ThreadName,ThreadId,TimerId,TimerName,StartTime,EndTime,Depth\n"
FRAME = "Game Frames,3,7,Game Frame 7,1.0,1.10,1\n"
TARGET = "GameThread,9,2,Draw,1.04,1.08,3\n"
WAIT = "GameThread,9,4,MainThreadWaitingOnAsyncLoadingThread,1.01,1.02,3\n"


@pytest.fixture
def exports(tmp_path):
    def measure(events, frames=FRAME, header=HEADER, **selectors):
        frame_path = tmp_path / "frames.csv"
        event_path = tmp_path / "events.csv"
        frame_path.write_text(HEADER + frames, encoding="utf-8-sig")
        event_path.write_text(header + events, encoding="utf-8-sig")
        selectors.setdefault("event", "Draw")
        return analyze(frame_path, event_path, **selectors)
    return measure


def test_clip_waits_to_each_window_and_merge_nested_intervals(exports):
    result = exports(TARGET + """GameThread,9,0,Start,0.1,0.3,0
GameThread,9,0,Start,0.95,0.97,0
GameThread,9,0,Start,1.06,1.07,0
GameThread,9,1,Block,1.075,1.12,1
GameThread,9,1,Block,0.94,1.01,1
GameThread,9,1,Block,1.001,1.003,2
GameThread,9,1,Block,1.01,1.045,1
GameThread,9,1,Block,1.04,1.05,2
GameThread,9,1,Block,1.061,1.061,1
Worker,4,1,Block,1,1.1,2
""", wait="Block", start_event="Start")
    assert result == {
        "frame": "Game Frame 7", "frame_ms": 100, "event_ms": 40,
        "wait_frame_ms": 75, "wait_before_ms": 40, "wait_during_ms": 15,
        "wait_after_ms": 20, "start_to_event_end_ms": 130,
        "wait_start_to_event_end_ms": 105,
    }


def test_occurrence_is_chronological_and_track_specific(exports):
    result = exports("""RHIThread,7,1,"Draw, indexed",1.05,1.0501234,2
GameThread,9,1,"Draw, indexed",1.02,1.05,2
RHIThread,7,1,"Draw, indexed",1.03,1.04,2
""", FRAME + "Render Frames,4,11,Render Frame 11,1,1.12,1\n",
                     event="Draw, indexed", occurrence=2, thread="RHIThread",
                     frame_track="Render Frames", wait=None)
    assert result == {"frame": "Render Frame 11", "frame_ms": 120, "event_ms": 0.1234}


def test_wait_outside_frame_is_zero_but_absent_timer_is_unknown(exports):
    assert exports(TARGET + WAIT)["wait_before_ms"] == 10
    assert exports(TARGET + WAIT.replace("1.01,1.02", "0.7,0.8"))["wait_frame_ms"] == 0
    with pytest.raises(ValueError, match="missing wait timer"):
        exports(TARGET + WAIT.replace("GameThread", "Worker"))


@pytest.mark.parametrize("options,reason", [
    ({"thread": "Worker"}, "missing track"),
    ({"frame_track": "Render Frames"}, "missing track"),
    ({"event": "DrawMesh"}, "found 0"),
    ({"start_event": "Start"}, "missing start event"),
    ({"occurrence": 2}, "found 1"),
    ({"occurrence": 0}, "positive integer"),
    ({"occurrence": True}, "positive integer"),
    ({"wait": ""}, "nonempty"),
])
def test_invalid_selection(exports, options, reason):
    with pytest.raises(ValueError, match=reason):
        exports(TARGET + WAIT + "GameThread,9,7,Start,1.09,1.10,1\n", **options)


@pytest.mark.parametrize("frames,reason", [
    (FRAME + FRAME, "enclosing frame"),
    (FRAME.replace("1.10", "1.07"), "enclosing frame"),
    (FRAME + FRAME.replace("3,7", "4,7"), "multiple ThreadIds"),
    (FRAME.replace("1.10", "NaN"), "time range"),
])
def test_require_one_intact_frame(exports, frames, reason):
    with pytest.raises(ValueError, match=reason):
        exports(TARGET + WAIT, frames)


@pytest.mark.parametrize("row,reason", [
    (WAIT.replace(",9,", ",8,"), "multiple ThreadIds"),
    (WAIT.replace(",9,", ",,"), "empty ThreadId"),
    (WAIT.replace("1.02", "Infinity"), "time range"),
    (WAIT.replace("1.02", "1.00"), "time range"),
    (WAIT.replace("1.02", "bad"), "timestamp"),
    ("truncated", "column count"),
])
def test_corrupt_track(exports, row, reason):
    with pytest.raises(ValueError, match=reason):
        exports(TARGET + row)


def test_bad_headers_and_missing_files(exports, tmp_path):
    with pytest.raises(ValueError, match="ThreadId"):
        exports(TARGET, header=HEADER.replace("ThreadId", "Id"))
    with pytest.raises(ValueError, match="TimerName"):
        exports(TARGET, header=HEADER.replace("TimerId", "TimerName"))
    with pytest.raises(ValueError, match="cannot read"):
        analyze(tmp_path / "frames.csv", tmp_path / "missing.csv", event="Draw")
