# Capture methods and evidence

## A. OBS Studio for public player showcases

Use OBS Studio to record the target game window and its audio while the player uses the shipped menu, inputs and camera permissions. Use the actual project and build under review. If the source fails to capture, fix the OBS setup before resuming showcase recording. The short sample, encoder selection, timestamps and single-take rules are in the [media guide](MEDIA.md).

Movie Render Queue renders authored sequences and prearranged shots offline. Use it for cinematic output. [Epic Movie Render Pipeline](https://dev.epicgames.com/documentation/unreal-engine/movie-render-pipeline-in-unreal-engine?lang=en-US)

## B. Fixed-step offscreen export for technical verification

Use fixed-step capture in a disposable test host to repeat a visual check, compare frames, or diagnose a failure automatically. You can use test inputs and fixtures here. Label the output as technical verification.

1. Fix the map, input sequence, seed and initial state in a disposable host. Check the output volume with `ueagent hygiene preflight`. Example for Windows UE 5.8: `UnrealEditor-Cmd.exe Demo.uproject /Game/Maps/Demo -game -RenderOffscreen -d3d12 -UseFixedTimeStep -FPS=30 -ForceRes -ResX=1280 -ResY=720 -NoScreenMessages`. Keep a rendering device active. In `LaunchEngineLoop.cpp`, UE reads the fixed-step and FPS options. A simulation step represents 1/30 second even when writing the image takes longer.
2. Replay the game's own inputs. Use `-DumpMovie` for scene frames. For native UI, use distinct names with `FScreenshotRequest::RequestScreenshot(Name, true, false)` in the test fixture. Keep one request outstanding at a time and allow the last image to finish writing. Log the input, frame number and state transition. Check for missing numbers and competing screenshot requests.
3. Encode a contiguous event interval. For example, `ffmpeg -framerate 30 -start_number 20 -i Frame%05d.png -frames:v 90 -c:v libx264 -pix_fmt yuv420p -movflags +faststart clip.mp4` takes 90 frames starting at 20 for a three-second clip. Decode the entire output and check its frame count and duration.
4. Compare adjacent images around the moving subject. Inspect the start, middle, end and event frames against the gameplay log. Water, lighting and timers can change pixels even when a character is stationary. Retain representative frames, inputs, logs and the clip SHA-256. See [storage and recovery](HYGIENE.md).

An export encoded at 30 fps describes playback cadence. Measure real-time performance separately with frame-time telemetry from the target build and hardware.

## C. Real-time viewport readback with `FFrameGrabber`

Use existing in-engine capture when a diagnostic needs PIE, UMG/Slate readback, capture-clock analysis or audio/visual cue alignment. This path samples a live viewport. The fixed-step method above advances a controlled simulation.

Consider custom `FFrameGrabber`, a bounded SPSC queue and an encoder only when existing technical capture cannot supply the required data. Keep encoding off the game thread, record frame IDs and monotonic capture times, and fail the run on queue overflow or an encoder error. Compare sampled frames to game and audio events. Report the observed capture cadence and sync for that run. See the [verification criteria](../Agent/VERIFICATION.md).
