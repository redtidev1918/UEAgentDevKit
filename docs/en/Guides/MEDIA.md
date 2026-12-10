# Visuals and media

## Record a public player showcase

1. In OBS Studio, bind the actual game window and game audio. Use supported hardware encoding. On Windows with NVIDIA, prefer NVENC. Apple Silicon can use the Apple VideoToolbox hardware encoder available in OBS. On other systems select from the encoders actually available. Use the delivery specification for resolution and frame rate. The Windows RTX 3060 workflow uses NVENC at 30 fps. [OBS hardware encoding](https://obsproject.com/kb/hardware-encoding)
2. Before recording, list each shot's player input, menu entry and allowed camera. Use the actual game build and normal gameplay state. Remove any shot that requires a debug camera, a direct game-function call, teleportation, state injection or a bypassed menu. A recording script may control OBS. The player operates the game.
3. Record a 15-second sample showing menu input, gameplay and corresponding game audio. Decode it fully and inspect black or frozen frames, audio sync, frame timing and OBS rendering/encoding lag. Fix the source or settings before recording the full run. For Windows, the repository's `scripts/obs-player-sample.ps1` wraps the existing `media record` command.
4. Run OBS once from the opening menu through gameplay and results. Keep the original file, build revision, input timeline, OBS log, start/end timestamps and SHA-256. Apply the [four acceptance levels](../Agent/VERIFICATION.md).

## Assisted interactive recording (Windows)

Keep the timed `ueagent media record --seconds` workflow for the 15-second sample. Use `--interactive` for the full take by reusing OBS WebSocket, target validation and output analysis without wrapping OBS a second time. The player operates the game. The executable, launch arguments, OBS scene, output directory and stop key live in a project-side JSON config (see `scripts/obs-interactive-record.example.json`; pass any OBS password only via `OBS_PASSWORD`, never in config files or logs).

~~~powershell
# 15-second preflight sample using the same project config
ueagent media record --config my-game.json --seconds 15

# Interactive full take: prompts to play only after OBS confirms active recording with growing duration and bytes
ueagent media record --config my-game.json --interactive

# Check recording state or request a clean backup stop without switching back to OBS
ueagent media record-status --run C:\CaptureRuns\MyGame
ueagent media record-stop --run C:\CaptureRuns\MyGame
~~~

1. **Prepare and sample.** Verify process, window, OBS source, writable output directory and available space. Refuse to start if OBS is busy, the target is ambiguous or the source does not match. Leave the current OBS settings alone. Play back the 15-second sample and check for black or frozen frames, legible UI and a known game sound; an audio track alone is not proof of audio capture.
2. **Confirm recording before cueing the player.** Start at the game menu. Tell the player to begin only after OBS reports an active recording with advancing time and non-zero output bytes. Expose `idle`, `preparing`, `preflight`, `recording`, `stopping`, `finalizing`, `done`, `needs_review` and `failed` states via `ueagent media record-status`.
3. **Stop on a player signal.** On Windows, register a nonconflicting global stop hotkey (`ctrl+shift+f9` by default) that works with the game in focus, or use `ueagent media record-stop`. Allow a two-second tail by default. Do not guess from gameplay or stop on a timer. Duplicate stop signals trigger `StopRecord` at most once. Reconcile OBS state after a disconnect before acting; if ownership cannot be confirmed or the game exits early, preserve what was recorded, mark `NEEDS_REVIEW`, and never stop an external recording.
4. **Verify the file.** Wait for OBS to stop and the file to finish writing. Decode it in full, check black/frozen frames and silence, and report its path, duration, SHA-256 and any failures. Keep each original and its session record separately. Do not log credentials or overwrite previous recordings.

Platform boundary: global stop hotkeys are currently verified on Windows only. macOS retains the existing `--seconds` paths and does not advertise an unverified interactive stop key.

## Edit the recording

For the full take, preserve the original sequence. Only speed up inactive wait intervals and show the speed factor, overlay captions or extract a clean poster. Keep repeated attempts as separate takes. Take a highlight from one contiguous interval of an accepted full take. FFmpeg concatenation is available for promotional montages, comparisons and diagnostic clips.

Use [capture methods](OFFSCREEN_CAPTURE.md) for fixed-step exports and viewport diagnostics.

### Inspect, compare and edit footage

Install the media extra and put FFprobe on PATH, or set `FFPROBE` to its executable. From a checkout use `python -m pip install ".[media,windows]"`. The optional window command checks the executable path, PID and visible Unreal HWND before starting Windows Graphics Capture. Use `ueagent windows --project PROJECT` to identify the editor first. For packaged games use the running game binary inside Binaries/Win64. Use distinct HWNDs and run directories for each client. This capture is silent. The existing PIE recorder captures the viewport and master mix.

~~~powershell
# Use an exclusive OBS instance with WebSocket authentication. Set OBS_PASSWORD in this session.
# Disable all global desktop/microphone devices. Select exact title matching and a unique window title.
# Verify priority=1 in the source settings returned by WebSocket. This check requires 0.8.1 or later.
# Use specific-window Game Capture or Window Capture with Windows Graphics Capture explicitly selected.
ueagent media windows --exe "$exe"
ueagent media record --scene Game --exe "$exe" --pid $gamePid --hwnd $hwnd --seconds 15 --run .
ueagent media window --exe "$exe" --pid $gamePid --hwnd $hwnd --seconds 8 --width 1280 --fps 30 --run .
ueagent media analyze first.mp4 --run .
ueagent media compare-video first.mp4 side.mp4 --before-offset 1.2 --after-offset 2.4 --seconds 3 --labels "Player" "Side" --speed 0.5 --run .
~~~

On v0.11.0, install `ueagentdevkit[media]==0.11.0` on macOS. Allow Screen & System Audio Recording for the app running `ueagent` and for OBS. Keep the Unreal window open and visible. Use `media windows --exe` with the binary under `Contents/MacOS` and pass its numeric window ID as `--hwnd`. In OBS use a dedicated scene with one **macOS Screen Capture** source in **Window Capture** mode, select that window, unmute the source, disable all global audio inputs, and set the recording directory on the same volume as `--run`. Independent `media window` uses ScreenCaptureKit on macOS 15+ and records the owning application’s audio. See the matrix for current duration, freeze and audio/video alignment results. The independent macOS recorder does not activate its own app. Compare source statuses and native and final frame counts and timestamps around each freeze flag. Measure sync with multiple paired visual and game sound cues. If a cue is missing, retain the frames and logs and leave sync acceptance open.

Find the same event in both logs before choosing offsets. The burned-in clock shows elapsed output time. When the actions change speed independently, align each interval separately. Read the contact sheet first. Black, freeze and silence thresholds locate intervals for review. Confirm the outcome with game assertions. Record paths to the inputs, events, build and local output alongside `media.json`.

For a diagnostic comparison, FFmpeg can trim and join two intervals. Use a fresh output path. Add `subtitles=captions.srt` when the build has libass. FFmpeg also provides `xfade`, `amix`, `volume`, `blend`, `xstack` and frame selection filters. For a diagnostic recording that needs pause or resume, use an exclusive OBS instance configured with only the intended window and game audio. The obsws-python request client exposes `start_record`, `get_record_status`, `pause_record`, `resume_record` and `stop_record`. Keep the returned output path. A shared instance or an already-active recording is unsuitable.

~~~powershell
ffmpeg -n -ss 1 -t 2 -i game.mp4 -ss 5 -t 2 -i game.mp4 -filter_complex "[0:v][1:v]concat=n=2:v=1:a=0[out]" -map "[out]" -c:v libx264 -pix_fmt yuv420p demo.mp4
ueagent media analyze demo.mp4 --run .
~~~

### Retrieve a specific observation

FFmpeg's select filter addresses decoded frame indices, starting at zero. For a variable-frame-rate clip use presentation time to align two sources. For example, these commands extract frame 42, decoder key frames in a four-second interval, or scene changes above a threshold. Inspect the resulting timestamps and the adjacent frames. Limit the interval first on long recordings.

~~~powershell
ffmpeg -n -i game.mp4 -vf "select=eq(n\,42)" -frames:v 1 frame42.png
ffmpeg -n -skip_frame nokey -i game.mp4 -t 4 -fps_mode vfr key-%03d.png
ffmpeg -n -i game.mp4 -t 4 -vf "select=gt(scene\,0.35),showinfo" -fps_mode vfr scene-%03d.png
~~~

For a half-transparent overlay or pixel difference, normalize crop, aspect ratio, resolution, event offsets and frame rate first. Feed the aligned streams to `blend=all_opacity=0.5` or `blend=all_mode=difference`. Differences also reflect camera poses, illumination and animation phase. [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html)


> FFmpeg concat must not be used for one-continuous-take player showcase videos; splicing different sessions into a continuous take is prohibited.
