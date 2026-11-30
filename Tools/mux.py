"""Mux timestamped PIE viewport frames and the output of the game's master submix."""

import array
import bisect
import csv
import hashlib
import json
import math
from pathlib import Path
import argparse
import subprocess
import wave


def inspect_audio(audio, *, allow_silence=False):
    audio = Path(audio)
    with wave.open(str(audio), "rb") as wav:
        rate, channels = wav.getframerate(), wav.getnchannels()
        duration = wav.getnframes() / rate
        if wav.getsampwidth() != 2 or channels != 2 or not duration > 0:
            raise ValueError("Incomplete stereo PCM master mix")
        pcm = array.array("h", wav.readframes(wav.getnframes()))
    rms = math.sqrt(sum(x * x for x in pcm) / len(pcm))
    if rms < 1 and not allow_silence:
        raise ValueError("Silent mix")
    with audio.open("rb") as finished:
        checksum = hashlib.file_digest(finished, "sha256").hexdigest()
    return dict(status="PASS", audio=audio.name, seconds=duration,
                audio_hz=rate, rms=rms, channels=channels, sha256=checksum)


def export(capture, audio, target, ffmpeg, *, allow_silence=False):
    if target.exists():
        raise FileExistsError(target)
    with (capture / "frames.csv").open(encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    times = [float(row["time"]) for row in rows]
    if len(times) < 2 or any(not math.isfinite(t) or t < 0 for t in times) or any(b <= a for a, b in zip(times, times[1:])):
        raise ValueError("Missing frames or invalid capture clock")
    width, height = int(rows[0]["width"]), int(rows[0]["height"])
    stride = width * height * 4
    raw = capture / "video.bgra"
    if raw.stat().st_size != stride * len(rows) or any(
        (int(row["width"]), int(row["height"])) != (width, height) for row in rows
    ):
        raise ValueError("Raw capture dimensions changed or capture truncated")
    audio_info = None
    if audio is not None:
        audio_info = inspect_audio(audio, allow_silence=allow_silence)
        duration = audio_info["seconds"]
        if times[0] > 0.5 or abs(times[-1] - duration) > 0.5:
            raise ValueError(
                f"Mismatched coverage: {len(times)} frames from {times[0]:.3f} "
                f"to {times[-1]:.3f}s, audio {duration:.3f}s"
            )
    else:
        duration = times[-1]
        if not duration > 0:
            raise ValueError("Invalid capture duration")

    from tempfile import NamedTemporaryFile
    with NamedTemporaryFile(dir=target.parent, suffix=".mp4", delete=False) as partial:
        temp = Path(partial.name)
    args = [
        ffmpeg,
        "-v",
        "error",
        "-nostdin",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "bgra",
        "-video_size",
        f"{width}x{height}",
        "-framerate",
        "30",
        "-i",
        "pipe:0",
    ]
    if audio is not None:
        args.extend(["-i", str(audio), "-map", "0:v:0", "-map", "1:a:0"])
    else:
        args.extend(["-map", "0:v:0"])
    args.extend([
        "-vf",
        "scale=960:-2",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "veryfast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
    ])
    if audio is not None:
        args.extend(["-c:a", "aac", "-b:a", "192k", "-shortest"])
    args.extend(["-movflags", "+faststart", str(temp)])
    with (
        raw.open("rb") as stream,
        subprocess.Popen(args, stdin=subprocess.PIPE) as encoder,
    ):
        previous = -1
        try:
            for frame in range(math.ceil(duration * 30)):
                idx = max(0, bisect.bisect_right(times, frame / 30) - 1)
                if idx != previous:
                    stream.seek(idx * stride)
                    buffer = stream.read(stride)
                    previous = idx
                encoder.stdin.write(buffer)
        finally:
            encoder.stdin.close()
        if encoder.wait() != 0:
            raise ValueError("Video encoding failed")
    verify_cmd = [
        ffmpeg,
        "-v",
        "error",
        "-xerror",
        "-nostdin",
        "-i",
        str(temp),
        "-map",
        "0:v:0",
    ]
    if audio is not None:
        verify_cmd.extend(["-map", "0:a:0"])
    verify_cmd.extend(["-f", "null", "-"])
    subprocess.run(verify_cmd, check=True, timeout=120)
    temp.rename(target)
    with target.open("rb") as finished:
        checksum = hashlib.file_digest(finished, "sha256").hexdigest()
    result = dict(status="PASS", video=target.name, seconds=duration, frames=len(rows),
                  source_fps=(len(times) - 1) / (times[-1] - times[0]),
                  max_frame_gap=max(b - a for a, b in zip(times, times[1:])),
                  sha256=checksum)
    if audio_info is not None:
        result.update(audio_hz=audio_info["audio_hz"], rms=audio_info["rms"], channels=audio_info["channels"])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path, help="Folder containing frames.csv and video.bgra")
    parser.add_argument("audio", type=Path, help="Matching stereo PCM master mix")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    import imageio_ffmpeg
    print(json.dumps(export(args.capture, args.audio, args.output, imageio_ffmpeg.get_ffmpeg_exe())))
