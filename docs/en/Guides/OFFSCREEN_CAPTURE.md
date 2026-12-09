# Capture continuous action when desktop recording drops frames

A real-time recorder can miss frames when rendering, desktop capture and encoding compete for GPU, CPU or disk time. Identifying the bottleneck requires frame timing and encoder telemetry. For an action demonstration, advance the simulation in fixed steps, save images, then encode them offline.

1. Fix the map, input sequence, seed and initial state in a disposable host. Check the output volume with `ueagent hygiene preflight`. Example for Windows UE 5.8: `UnrealEditor-Cmd.exe Demo.uproject /Game/Maps/Demo -game -RenderOffscreen -d3d12 -UseFixedTimeStep -FPS=30 -ForceRes -ResX=1280 -ResY=720 -NoScreenMessages`. Keep a rendering device active. In `LaunchEngineLoop.cpp`, UE reads the fixed-step and FPS options. A simulation step represents 1/30 second even when writing the image takes longer.
2. Replay the game's own inputs. Use `-DumpMovie` for scene frames. For native UI, use distinct names with `FScreenshotRequest::RequestScreenshot(Name, true, false)` in the test fixture. Keep one request outstanding at a time and allow the last image to finish writing. Log the input, frame number and state transition. Check for missing numbers and competing screenshot requests.
3. Encode a contiguous event interval. For example, `ffmpeg -framerate 30 -start_number 20 -i Frame%05d.png -frames:v 90 -c:v libx264 -pix_fmt yuv420p -movflags +faststart clip.mp4` takes 90 frames starting at 20 for a three-second clip. Decode the entire output and check its frame count and duration.
4. Compare adjacent images around the moving subject. Inspect the start, middle, end and event frames against the gameplay log. Water, lighting and timers can change pixels even when a character is stationary. Retain representative frames, inputs, logs and the clip SHA-256. See [storage and recovery](HYGIENE.md).

**Frame export establishes what appeared on screen. Real-time performance requires a separate measurement.** A suitable caption is “Windows offscreen replay, encoded at 30 fps.”

## Complementing single-take real-time viewport capture

Full gameplay showcases should be recorded as a **single continuous take** (title UI → entry → core mechanics → settlement → exit) rather than spliced from fragments; splicing makes controls look like dropped frames and hides state continuity. Only labeled speed-ups on pure wait segments, caption overlays, and clean poster extraction belong in post-processing.

When the host can sustain 30 fps in real time and native audio is needed, use real-time viewport capture alongside offscreen fixed-step export:

1. Disable background CPU throttling and Slate throttling (`-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.EditorPerformanceSettings]:bThrottleCPUWhenNotForeground=False`, `-ExecCmds="t.MaxFPS 30,Slate.bAllowThrottling 0"`) so an unfocused `-game` window is not capped near 10 fps.
2. Read back `FSceneViewport` (including native UMG/Slate HUD) via `FFrameGrabber`, moving pixel buffers into an SPSC queue on the game thread and piping them on a dedicated background thread straight to a hardware encoder (e.g. `ffmpeg -c:v h264_nvenc`), reducing sustained disk bandwidth from ~110 MB/s (raw BGRA) to `< 1 MB/s` to avoid disk-I/O stalls and swap freezes. Start `UAudioMixerBlueprintLibrary::StartRecordingOutput` in the same session, log its wall-clock start, and align the WAV against `frames.csv` during encoding.
3. **Evidence boundary**: real-time `FFrameGrabber` plus audio capture supports smoothness, pacing, and audio-visual behavior; fixed-step offscreen export supports deterministic frame-accurate visuals under heavy load. Keep both labels distinct in captions.
