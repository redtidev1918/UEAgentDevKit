import json
import os
import shutil
import subprocess
from types import SimpleNamespace

import pytest

from Tools import media_diagnostics as media


def test_disappeared_window_never_starts_encoder(tmp_path, monkeypatch):
    monkeypatch.setattr(media, "windows", lambda exe: [dict(pid=8, hwnd=10)])
    with pytest.raises(ValueError, match="changed owner"):
        media.capture("missing-encoder", SimpleNamespace(exe=tmp_path, pid=9, hwnd=10), tmp_path, {})


def test_missing_probe_explains_install(monkeypatch, tmp_path):
    monkeypatch.delenv("FFPROBE", raising=False)
    monkeypatch.setattr(media.shutil, "which", lambda tool: None)
    with pytest.raises(ValueError, match="FFPROBE"):
        media.verify("ffmpeg", tmp_path / "invalid.mp4", {})


def test_audio_only_rejected(monkeypatch, tmp_path):
    monkeypatch.setattr(media, "probe_executable", lambda: "probe")
    metadata = {"streams": [{"codec_type": "audio"}], "format": {"duration": "2"}}
    monkeypatch.setattr(media.subprocess, "run", lambda *a, **kw:
                        SimpleNamespace(returncode=0, stdout=json.dumps(metadata)))
    with pytest.raises(ValueError, match="video stream"):
        media.verify("ffmpeg", tmp_path / "audio.mp4", {})


def test_decode_detect_and_render_with_media_tools(tmp_path):
    ff = pytest.importorskip("imageio_ffmpeg").get_ffmpeg_exe()
    if not shutil.which(os.environ.get("FFPROBE") or "ffprobe"):
        pytest.skip("FFprobe not installed")
    source = tmp_path / "source.mp4"
    subprocess.run([ff, "-loglevel", "error", "-nostdin", "-n", "-f", "lavfi", "-i",
                    "color=black:s=64x48:r=30:d=2", "-c:v", "libx264", str(source)], check=True)
    info = {}
    media.analyze(ff, source, tmp_path, info)
    assert info["metadata"]["seconds"] == 2
    assert (tmp_path / info["contact_sheet"]).stat().st_size > 0
    assert any("black_start" in event for event in info["detections"])
    args = SimpleNamespace(before=source, after=source, before_offset=0.5, after_offset=1,
                           labels=["Left 50%", "Right: 1s"], seconds=0.5, speed=0.5)
    media.render(ff, args, tmp_path, info)
    assert info["metadata"]["seconds"] == pytest.approx(1, abs=1 / 30)
    with pytest.raises(ValueError, match="Cannot inspect|Cannot decode|Expected a video"):
        media.verify(ff, tmp_path / "label0.txt", {})
