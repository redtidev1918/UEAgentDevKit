# Visual and media evidence

On macOS, the shared ViewportCapture module and master submix were exercised in rendered UE 5.8.4 PIE. Keep the host and output on the SSD. Record the actual source frame rate and detector results even when video export succeeds. In the initial run, the encoded tail triggered the freeze detector and strict engine-frame continuity failed. Mac samples on capture-clock intervals. Continue to report source cadence and verified audio/video markers separately. See the [platform evidence matrix](../Reference/FEATURE_PARITY.md).

Use the internal recorder when you need PIE viewport pixels and the game master mix. For an external game use the target-bound OBS workflow below. Save the input identity, event time, contact sheet and decoded output digest. See the [continuous capture guide](OFFSCREEN_CAPTURE.md) for when to use a single-take real-time viewport capture versus fixed-step offscreen export, plus queue limits and acceptance checks.

### Take a 15-second sample before recording a continuous player demo

Bind the game's window and audio in a dedicated OBS scene. Select NVIDIA NVENC H.264 and 30 fps. Run `scripts/obs-player-sample.ps1 -Executable <exe> -GamePid <pid> -Hwnd <hwnd> -Run <directory>` to invoke the existing `media record` command. Use the game controls while the script starts and stops OBS. If Game Capture cannot hook the process, try OBS Windows Graphics Capture and verify picture and audio again. Use the encoder built into OBS for live recording.

The sample should show a menu action and visible gameplay with the corresponding game sound. Decode the complete sample and check for black frames, freezes, audio sync and OBS rendering or encoding lag. For the full take, map each shot to a player input, menu entry and permitted camera. Record from opening to results with one start and one stop. Keep the native file, start and end times, SHA-256 and input timestamps. Mark accelerated wait periods with the speed factor. Measure player playback drops, recording drops and real-time game frame rates in their respective environments.

### Inspect, compare and edit footage

Install the media extra and put FFprobe on PATH, or set `FFPROBE` to its executable. From a checkout use `python -m pip install ".[media,windows]"`. The optional window command checks the executable path, PID and visible Unreal HWND before starting Windows Graphics Capture. Use `ueagent windows --project PROJECT` to identify the editor first. For packaged games use the running game binary inside Binaries/Win64. Use distinct HWNDs and run directories for each client. This capture is silent. The existing PIE recorder captures the viewport and master mix.

~~~powershell
# Use an exclusive OBS instance with WebSocket authentication. Set OBS_PASSWORD in this session.
# Disable all global desktop/microphone devices. Select exact title matching and a unique window title.
# Verify priority=1 in the source settings returned by WebSocket. This check requires 0.8.1 or later.
# Use specific-window Game Capture or Window Capture with Windows Graphics Capture explicitly selected.
ueagent media windows --exe "$exe"
ueagent media record --scene Game --exe "$exe" --pid $gamePid --hwnd $hwnd --seconds 8 --run .
ueagent media window --exe "$exe" --pid $gamePid --hwnd $hwnd --seconds 8 --width 1280 --fps 30 --run .
ueagent media analyze first.mp4 --run .
ueagent media compare-video first.mp4 side.mp4 --before-offset 1.2 --after-offset 2.4 --seconds 3 --labels "Player" "Side" --speed 0.5 --run .
~~~

On v0.11.0, install `ueagentdevkit[media]==0.11.0` on macOS. Allow Screen & System Audio Recording for the app running `ueagent` and for OBS. Keep the Unreal window open and visible. Use `media windows --exe` with the binary under `Contents/MacOS` and pass its numeric window ID as `--hwnd`. In OBS use a dedicated scene with one **macOS Screen Capture** source in **Window Capture** mode, select that window, unmute the source, disable all global audio inputs, and set the recording directory on the same volume as `--run`. Independent `media window` uses ScreenCaptureKit on macOS 15+ and records the owning application’s audio. See the matrix for current duration, freeze and audio/video alignment results. The independent macOS recorder does not activate its own app. Compare source statuses and native and final frame counts and timestamps around each freeze flag. Measure sync with multiple paired visual and game sound cues. If a cue is missing, retain the frames and logs and leave sync acceptance open.

Find the same event in both logs before choosing offsets. The burned-in clock shows elapsed output time. When the actions change speed independently, align each interval separately. Read the contact sheet first. Black, freeze and silence thresholds locate intervals for review. Confirm the outcome with game assertions. Record paths to the inputs, events, build and local output alongside `media.json`.

For additional edits use FFmpeg directly. This example trims and joins two sections of one video. Use a fresh output path. Add `subtitles=captions.srt` when the build has libass. FFmpeg also provides `xfade`, `amix`, `volume`, `blend`, `xstack` and frame selection filters. For interactive pause/resume use an exclusive OBS instance configured with only the intended window and game audio. The obsws-python request client exposes `start_record`, `get_record_status`, `pause_record`, `resume_record` and `stop_record`. Keep the returned output path. A shared instance or an already-active recording is unsuitable.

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


> FFmpeg concat is for ordinary editing/comparison/montage only. It must not be used for one-continuous-take player showcase videos.

## Player-Path and Evidence Classification (2026-12-09)

Decide first: technical verification or public player showcase, then choose tools.
- OBS continuous recording (NVENC, 30 fps, audio, 15s precheck, one start/stop, keep raw file/logs/SHA-256): default for public player showcases via normal launch, real menus, normal input, settlement, exit.
- Fixed-step offscreen frame export: technical/diagnostic evidence only; proves picture/simulation, not realtime frame rate; never call it realtime 30 fps.
- FFrameGrabber viewport readback: technical capture (PIE/UMG/diagnosis), not the showcase default; never recommend it as the generic continuous-showcase method.
- UE Automation/Scenario: automated testing; label evidence; never auto-upgrade to player showcase.
Player path: every showcase action must be performable by a normal player. No direct game-function state changes, Editor Python/Provider runtime edits, SetTouchLooking/AddTouchLookDelta fabrication, scripted unauthorized cameras, teleports, progress/resource/result edits, menu bypass, or multi-session splicing. Shots impossible via player path are cut or labeled technical demos.
Precheck each shot: entry, keys, real menu existence, default-view feasibility, camera permission, internal-function need, single-OBS-take feasibility; the 15s sample is performed by an operator in the visible window, scripts only control recording.
FFmpeg concat only for montage/comparison/diagnosis/highlights; one-take full versions forbid splicing/replacement/hidden jumps, allowing only labeled wait speedup, subtitles, poster extraction; highlights come only from accepted full takes.
Probe/Fixture: probes are test/observation aids, not player input; --allow-project-probe is not a read-only guarantee; fixtures that change state belong in isolated tests only.
Acceptance levels: Automation PASS != Capture PASS != Player Path PASS != Showcase PASS.
Selection discipline: mature solutions first, custom builds need explicit justification.
