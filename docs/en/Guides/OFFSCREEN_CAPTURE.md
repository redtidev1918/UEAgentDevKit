# Capture continuous action when desktop recording drops frames

A real-time recorder can miss frames when rendering, desktop capture and encoding compete for GPU, CPU or disk time. Identifying the bottleneck requires frame timing and encoder telemetry. For an action demonstration, advance the simulation in fixed steps, save images, then encode them offline.

1. Fix the map, input sequence, seed and initial state in a disposable host. Check the output volume with `ueagent hygiene preflight`. Example for Windows UE 5.8: `UnrealEditor-Cmd.exe Demo.uproject /Game/Maps/Demo -game -RenderOffscreen -d3d12 -UseFixedTimeStep -FPS=30 -ForceRes -ResX=1280 -ResY=720 -NoScreenMessages`. Keep a rendering device active. In `LaunchEngineLoop.cpp`, UE reads the fixed-step and FPS options. A simulation step represents 1/30 second even when writing the image takes longer.
2. Replay the game's own inputs. Use `-DumpMovie` for scene frames. For native UI, use distinct names with `FScreenshotRequest::RequestScreenshot(Name, true, false)` in the test fixture. Keep one request outstanding at a time and allow the last image to finish writing. Log the input, frame number and state transition. Check for missing numbers and competing screenshot requests.
3. Encode a contiguous event interval. For example, `ffmpeg -framerate 30 -start_number 20 -i Frame%05d.png -frames:v 90 -c:v libx264 -pix_fmt yuv420p -movflags +faststart clip.mp4` takes 90 frames starting at 20 for a three-second clip. Decode the entire output and check its frame count and duration.
4. Compare adjacent images around the moving subject. Inspect the start, middle, end and event frames against the gameplay log. Water, lighting and timers can change pixels even when a character is stationary. Retain representative frames, inputs, logs and the clip SHA-256. See [storage and recovery](HYGIENE.md).

**Frame export establishes what appeared on screen. Real-time performance requires a separate measurement.** A suitable caption is “Windows offscreen replay, encoded at 30 fps.”

## Choose a mature capture path first

Compare existing options with a short sample before writing a custom pipeline:

- External packaged window: first try OBS with a specific target window; verify game audio, freeze detection and frame timestamps.
- PIE viewport and master mix: first try the project's existing Unreal recorder and confirm continuous frames and audio sync.
- Deterministic visuals or exact state under heavy load: use fixed-step offscreen frame export, but do not present it as real-time frame-rate evidence.
- Only consider `FFrameGrabber` + a bounded SPSC queue + FFmpeg/NVENC when existing recorders cannot meet the combined requirements for native UMG/Slate, game mix and continuous real-time cadence.

Run a short end-to-end sample for each candidate and record why alternatives were rejected. Do not default to uncompressed BGRA disk dumps or fragment splicing.

## Complementing single-take real-time viewport capture

Full gameplay showcases should be recorded as a **single continuous take** (title UI → entry → core mechanics → settlement → exit) rather than spliced from fragments; splicing makes controls look like dropped frames and hides state continuity. Only labeled speed-ups on pure wait segments, caption overlays, and clean poster extraction belong in post-processing.

When the host can sustain 30 fps in real time and native audio is needed, prefer mature tools first — **OBS Studio (hardware encoding + obs-websocket)** or **UE Movie Render Queue** for deterministic offline output — and fall back to in-engine viewport readback only when desktop capture APIs (WGC/DDA/GDI) are denied in the current session:

1. Disable background CPU throttling and Slate throttling (`-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.EditorPerformanceSettings]:bThrottleCPUWhenNotForeground=False`, `-ExecCmds="t.MaxFPS 30,Slate.bAllowThrottling 0"`) so an unfocused `-game` window is not capped near 10 fps.
2. Read back `FSceneViewport` (including native UMG/Slate HUD) via `FFrameGrabber`. Move pixel buffers on the game thread into a **bounded SPSC queue**, then pipe them from a dedicated background thread to a hardware encoder such as `ffmpeg -c:v h264_nvenc`. This reduces sustained disk writes from roughly 110 MB/s for raw BGRA frames to the much lower rate of the compressed video. Set the queue capacity explicitly from the resolution and memory budget, and record current and peak frame/byte counts. An unbounded queue can consume all available memory when the encoder falls behind.
3. Never drop frames silently. A full queue, discontinuous frame numbers or wall-clock timestamps, pipe write errors, or an abnormal encoder exit must fail the take; record again rather than hiding gaps. Do not make the game thread wait for encoder disk writes. If the consumer cannot keep up, stop the take and adjust encoder load or capture settings before retrying.
4. Before a long take, confirm that the FFmpeg build includes `h264_nvenc`, the driver can initialize it, and a short sample sustains 30 fps. Record frame indices, monotonic wall-clock timestamps, queue high-water marks, the FFmpeg exit code and the audio capture start. Accept the output only after the encoder exits normally, the full file decodes, frame count and duration match the capture log, audio sync passes, and the SHA-256 is saved.
5. Start `UAudioMixerBlueprintLibrary::StartRecordingOutput` in the same session, log its wall-clock start, and align the WAV against `frames.csv` during encoding.
6. **Evidence boundary**: real-time `FFrameGrabber` plus audio capture supports smoothness, pacing, and audio-visual behavior; fixed-step offscreen export supports deterministic frame-accurate visuals under heavy load. Keep both labels distinct in captions.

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
