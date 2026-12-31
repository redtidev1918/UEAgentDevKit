# Diagnose a running game

On macOS, use `ueagent inspector --project PROJECT --report CONNECT_JSON --snapshot SCHEMA_JSON` to list the exact live Provider schema. Apple Silicon UE 5.8.4 returned 31 Monolith tools after the CLI checked the project, PID and listener. The optional Inspector package may report a Node version advisory.

On Windows and macOS, use the [build resource checks](HYGIENE.md#build-resources) to choose an existing trace, runnable package or required target. For a reported freeze, lost supervision or an unconfirmed exit, follow the read-only investigation there before considering any reproduction below.

## Troubleshoot agent integration {#global-setup}

Run `ueagent setup --global-status` under the original account. Include `--codex` or `--skills-dir "DIR"` if selected at installation. Check `complete` and `conflicts`. A successful exit only tells you the query ran. If `complete` is `true`, the files are in place for the target you checked. To see what the client actually loaded, open a fresh session and check the sources of its instructions and Skills. You do not need to start UE for either check.

| Symptom | What to check |
| --- | --- |
| The CLI does not recognize the global options | Compare `ueagent --version` and `uv tool list`. Check the executable path with `Get-Command ueagent` on Windows or `command -v ueagent` on macOS. [Upgrade the active installation](../Agent/GETTING_STARTED.md#global-upgrade). |
| The client cannot find the Skills | Check whether it supports `~/.agents/skills`. You can [select a different user directory](../Agent/GETTING_STARTED.md#global-setup). Installing Skills alone cannot guarantee invocation in every session. |
| A fresh Codex session lacks guidance | Default setup skips instructions. Run `ueagent setup --global-status --codex` to check `codex_home` and `instructions`. To add guidance, run `ueagent setup --global --codex`. A nonempty `AGENTS.override.md` takes precedence. When the active file changes in the same directory, rerun setup to move the intact guidance. Removal checks both files. Before changing `CODEX_HOME`, run `ueagent setup --remove-global --codex` in the original environment to remove the old guidance and managed Skills. |
| Skills are missing, duplicated or out of date | Inspect `skills_dir`, `skills` and `conflicts`. Check for disabled Skills in the client or duplicate names in the project. If there are no conflicts, rerun `ueagent setup --global` with the original options and check again. Restart the client if a Skill still does not appear. |
| `experience_present` is `false` or notes cannot be updated | Check the path in `experience` and the current user's access. Restore lost notes from backup or rerun setup for a blank template. Existing notes are preserved. Keep working and merge [local notes](HYGIENE.md#machine-experience) when writable. |

### Migration and conflicts

`--global --codex` checks the legacy `skills` directory under Codex home (default `~/.codex/skills`). It migrates only the `SKILL.md` files of the [four named Skills](../Agent/GETTING_STARTED.md) that match known distribution copies, allowing LF and CRLF differences. Setup keeps a `.ueagent-*.bak` backup beside an original file before changing it.

If `conflicts` reports local edits, back up the affected files before resolving each conflict.

- **Skill file**. Use `ueagent setup --skills-dir "<empty temporary directory>"` to extract the bundled copies and compare their contents. Globally managed copies have an extra marker at the end of `SKILL.md`. You can maintain a custom Skill separately. To resume managed updates, move that copy outside discovery directories and rerun `ueagent setup --global` with the original options.
- **Codex guidance**. Keep personal instructions outside the markers. Restore only the managed block if a backup contains an intact copy. Otherwise review and remove only the damaged DevKit block, preserving other instructions. Retry installation or removal with `--codex`.

## Choose a diagnostic by the question

| Question | First check | Evidence to keep |
| --- | --- | --- |
| Which C++ implementation runs? | Generate a compilation database for the editor target, then use the agent's clangd definitions and references. Follow the class default and the map's actual consumer. | Target, engine version, selected translation unit and diagnostics |
| Why did a passing suite leave identity unverified? | Check the [selected mode and results](../Agent/VERIFICATION.md#strict-automation). A single snapshot can miss a later load. Missing history alone does not justify a rebuild. For `STALE`, check the actual target, engine and module paths. Review digests if a strict run recorded them. | `result.json`, UBT log, editor log and available identity records |
| Which thread took the time? | Inspect an existing Insights trace first. Capture only if the required interval is missing. Export timer statistics headlessly. Use PresentMon for presented frames and RenderDoc for one problematic GPU frame. | Trace, event boundaries and filtered CSV |
| Did a remote player observe the change? | Use the game's existing multiplayer test or a Gauntlet node with a server and two clients. Assert unique owners, authority and peer state, then disconnect one player. | Per-role logs, build, transport, map, input and assertions |
| Which asset is the game using? | Query Asset Registry in Editor Python, load the selected asset and inspect its skeleton and material slots. Follow the reference from the map or pawn. Reopen after saving edits. | Object paths and cold readback |
| Can this input be recovered? | Run Hygiene preflight and the project's archive verification. For a separate restic repository run `restic check --read-data`, restore to a new directory and compare file hashes. | Snapshot ID, restore directory and both SHA-256 values |
| Is Android packaging on Windows blocked by the toolchain or staging? | [Check UBT SDK validation, the Cook log and APK contents](ENVIRONMENT.md#windows-android). | SDK versions, build and Cook logs, APK asset inventory and a separate device result |

### Index a UE module and inspect a trace

In PowerShell set `$engine` to the engine root, `$project` to the absolute project file and `$run` to a fresh evidence directory. Substitute the project's editor target and source file. UBT generates the flags for UHT headers and engine macros. Point clangd at that directory and check its log for the actual compilation command.

~~~powershell
& "$engine/Engine/Build/BatchFiles/Build.bat" -Mode=GenerateClangDatabase MyGameEditor Win64 Development "-Project=$project" "-OutputDir=$run"
clangd "--compile-commands-dir=$run" "--check=$source"
~~~

Capture with `-trace=frame,cpu,gpu -tracefile=...` on the process executing the test. Use absolute paths in this PowerShell example. Open the resulting CSV and inspect counts and time units. Match input, map, build, resolution and warm-up for a comparison. Fixed-step replay and screenshot readback distort frame pacing.

~~~powershell
"TimingInsights.ExportTimerStatistics `"$run/timers.csv`"" | Set-Content "$run/export.rsp" -Encoding ascii
& "$engine/Engine/Binaries/Win64/UnrealInsights.exe" "-OpenTraceFile=$run/game.utrace" -NoUI -AutoQuit "-ExecOnAnalysisCompleteCmd=@=$run/export.rsp"
~~~

PresentMon 2.x accepts `--process_id PID --timed 15 --terminate_after_timed --output_file frames.csv`. The UE-bundled 1.8 uses single dashes. Select one swap chain and phase, then compute nearest-rank P95/P99 of positive frame intervals in milliseconds. Report the 1% low convention explicitly (1000 divided by the mean of the slowest 1% of intervals). ETW access was denied on the test account. Use RenderDoc's event browser and pipeline state manually when an identified draw or render target needs inspection. [PresentMon CLI](https://github.com/GameTechDev/PresentMon/blob/main/README-ConsoleApplication.md) · [Timing export](https://dev.epicgames.com/community/learning/knowledge-base/lwx6/unreal-engine-unreal-insights-automated-trace-analysis-and-csv-export) · [Gauntlet](https://dev.epicgames.com/documentation/en-us/unreal-engine/running-gauntlet-tests-in-unreal-engine)

### Decide whether two performance runs are comparable {#performance-comparison}

Find traces and exports for the same action in both runs. Use the [delivery evidence checklist](../Agent/VERIFICATION.md#delivery-evidence) to identify gaps. DevKit 0.15.0 adds `ueagent perf` for offline analysis of CPU events exported by Unreal Insights. The game can stay closed. `ueagent compare` still compares displacement. Build monitoring measures compilation load.

Record three separate findings.

| Question | Evidence to retain |
| --- | --- |
| What ran? | For both baseline and candidate, record the revision, engine version, build configuration and digests of the actual executable and associated data. |
| Are the runs comparable? | Name the intended change. Match hardware, resolution, quality settings, map, seed, input, warm-up and cache state. Align the interval by event. Keep real-time runs without recording separate from diagnostic captures. |
| Did performance change? | For comparable intervals, give sample counts, units and calculation methods. Report frame-time P50, P95 and P99 where useful. Separate game thread, render thread and GPU timings. Use agreed project thresholds for improvement, no material change or regression. Report gameplay assertions separately. |

For example, if the baseline used a cold start and the candidate ran after warm-up, record the observed averages of 60 and 80 FPS. Leave the effect of the optimization unresolved. Look for a matching cold start on the candidate and collect only that interval if missing.

#### Measure waits around a scene rebuild

When a player opens a map, the game thread may wait for assets before it rebuilds the scene. How much waiting happens before the rebuild, inside it and during the rest of that frame?

**1. Export two tracks from the same trace.** The `timers.csv` example above produces aggregate statistics. Save the next two lines as `D:/run/events.rsp`. Use a separate directory for each run and substitute your absolute paths.

~~~text
TimingInsights.ExportTimingEvents "D:/run/frames.csv" -columns=ThreadName,ThreadId,TimerId,TimerName,StartTime,EndTime,Depth -threads=*Frames
TimingInsights.ExportTimingEvents "D:/run/game-thread.csv" -columns=ThreadName,ThreadId,TimerId,TimerName,StartTime,EndTime,Depth -threads=GameThread
~~~

~~~powershell
& "$engine/Engine/Binaries/Win64/UnrealInsights.exe" "-OpenTraceFile=D:/run/game.utrace" -NoUI -AutoQuit "-ExecOnAnalysisCompleteCmd=@=D:/run/events.rsp"
~~~

**2. Select a frame by event.** From the export directory, replace `RebuildScene` and `BeginMap` with timer names on the same thread in your trace. Omit `--start-event BeginMap` to examine just one frame.

~~~sh
ueagent perf analyze --frames frames.csv --events game-thread.csv --event RebuildScene --start-event BeginMap
~~~

By default the command finds the first occurrence on `GameThread` and requires exactly one enclosing frame on `Game Frames`. Use `--occurrence 2` to select the second occurrence. For other tracks, export the corresponding thread and set `--thread` and `--frame-track`.

The tool clips `MainThreadWaitingOnAsyncLoadingThread` intervals to the frame and merges overlaps. All results use milliseconds. Suppose the event takes 12 ms and the thread waits 8 ms in the frame. If 3 ms of waiting falls inside the event, they cover 17 ms together. Adding the durations would count those 3 ms twice.

| Field in `metrics` | Measurement |
| --- | --- |
| `frame_ms`, `event_ms` | Whole frame and target event durations |
| `wait_frame_ms` | Waiting within the frame |
| `wait_before_ms`, `wait_during_ms`, `wait_after_ms` | Waiting in the frame before, during and after the event |
| `start_to_event_end_ms`, `wait_start_to_event_end_ms` | Duration and waits from the specified start through the end of the target |

The last row requires `--start-event`. The tool chooses the latest start event that began at or before the target. This interval can span frames. Check it for waits that shifted to earlier frames.

If the selected thread lacks the wait timer, check the trace channels and filters. Use `--wait` to name a different timer or `--no-wait` to omit all wait fields. A missing timer cannot establish zero waiting.

**3. Compare independent samples.** Prepare a `context.json` for each run. Replace every example value with the observed conditions. Identify the running binary and associated data in `artifact`. Verify their provenance separately.

~~~json
{
  "artifact": "build-A",
  "conditions": {
    "hardware": "workstation-1",
    "engine": "UE 5.9.0",
    "configuration": "Win64 Development D3D12 High",
    "resolution": "1920x1080",
    "map": "Main",
    "input": "open map once, seed 42",
    "warmup": "one unmeasured launch",
    "cache": "warm",
    "capture": "CPU + frame trace, no recording"
  }
}
~~~

Use nonempty strings for all values. Add any extra conditions such as a frame cap to `conditions`. Both groups must share all condition keys and values. Each group must use one `artifact` value. The value can differ between groups. For a feature toggle in the same binary, save the launch arguments separately and document the one factor you varied.

~~~sh
ueagent perf analyze --frames frames.csv --events game-thread.csv --event RebuildScene --start-event BeginMap --context context.json --output a1.json
~~~

Both commands write JSON to standard output by default. The `--output` flag only creates new files. Repeat for three more independent samples, saving them as `a2.json`, `b1.json` and `b2.json`. Place all four reports in one directory and run the comparison there.

~~~sh
ueagent perf compare --before a1.json a2.json --after b1.json b2.json --output comparison.json
~~~

The command reports group medians and computes `delta_ms` as after minus before. Missing or unequal conditions and different measurement settings cause a nonzero exit. The tool checks the reports' SHA-256 digests and rejects repeated frame or event exports across all samples. Digests alone cannot establish whether both files came from one trace. Keep the original trace and export commands.

A single sample per group supports observation only. A successful comparison still requires a project review of input conditions, artifact identity, gameplay and visuals. CPU event durations alone cannot establish GPU time or displayed frame rate.

### Repeat a project diagnosis

- **Gameplay C++.** Open the project with a clangd client using the generated database. In the actual class header, go to the definition of an overridden method. Find references from a second translation unit and use type hierarchy to open the engine base. Open the project's generated `Intermediate/Build/.../Inc/<Module>/UHT/*.gen.cpp` and follow a reflected call inside its generated wrapper back to the implementation. Save paths and line numbers. If navigation fails, confirm the target built with UBT and UHT before changing source.
- **Frame pacing.** Run the same build and input twice in real time. Keep both event files and traces. In the response file above use `TimingInsights.ExportTimingEvents "D:/run/ticks.csv" -threads=GameThread -timers=FEngineLoop::Tick -columns=StartTime,EndTime`. Use forward slashes inside quoted response-file paths on Windows. For wall intervals keep consecutive engine frame numbers in the matched action only. Keep the GPU query and the trace-wide Tick distribution separate. Close the comparison when both intervals are aligned or document the missing clock.
- **Packaged multiplayer.** Start with `RunUAT.bat RunUnreal -project=GAME.uproject -build=STAGED_DIRECTORY -platform=Win64 -configuration=Development -test=UE.BootTest`. Then use `-test=UE.NetworkAutomation.ListenServer -map=/Game/Maps/YOUR_MAP -clientip=127.0.0.1`. Save each role log. The project must supply its test inputs, nonzero displacement and distinct owner/authority/peer assertions, and its completion signal. A node timeout after two joins establishes connectivity only. Run the game's existing packaged test when it already provides these assertions and exit handling.
- **Field trials.** Use `ueagent run --project GAME.uproject --native --test Full.Test.Name` for the red and green checks. Match the project's editor plugin flags with repeated `--editor-arg`. UBT checks cached dependencies on each native target run. Count invoked builds and launched tests from each run's `commands.jsonl`; retain the failing and passing Automation reports. Record the tested UI, game state or unit of work. A frame-rate or productivity improvement needs its own measured baseline.

### Reproduce the low-resolution scene

In a disposable D3D12 game host enable UE's RenderDoc plugin, set its binary path to the official installation, launch with `-AttachRenderDoc` and wait for the gameplay HUD. For this controlled reproduction, set `r.ScreenPercentage 50` in a 960×540 window and execute `renderdoc.CaptureFrame`. Keep the RDC from Saved/RenderDocCaptures and its SHA-256. The thumbnail preserves the symptom. The XML records the actual D3D12 commands.

~~~powershell
renderdoccmd thumb -o frame.png $capture
renderdoccmd convert -f $capture -o frame.xml -c xml
Get-FileHash -Algorithm SHA256 $capture
~~~

Inspect `RSSetViewports` and its Width/Height values, or select draws in RenderDoc's Event Browser and inspect the rasterizer viewport. Keep the capture and measured counts. The XML can be regenerated and was about 0.8 GB in this example.

### Run a release check on the staged deliverable

Use the project's existing RunUAT BuildCookRun or BuildGraph script with its map list and target configuration. Start the staged executable, record its hash and test the formal entry point. For Gauntlet, use the project's node name with `RunUAT RunUnreal -project=... -build=... -test=...`. The node must define the roles and the game's pass conditions. Keep client logs separate. To examine replication, enable Network Insights on the scoped test run; packet capture with TShark is an additional diagnostic when engine events leave an unanswered transport question.

For optional supply-chain checks, scan the release input tree or staging directory. `gitleaks git . --redact` checks repository history, `syft dir:STAGE -o spdx-json=sbom.json` inventories staged packages, and `osv-scanner scan source -r STAGE` checks supported manifests. Keep reports local and resolve license findings against upstream notices. These are upstream CLI recipes. [Gitleaks](https://github.com/gitleaks/gitleaks) · [Syft](https://github.com/anchore/syft) · [OSV-Scanner](https://google.github.io/osv-scanner/usage/scan-source)

### Choose an asset or porting tool

Start by reading the project's source, importer settings and reference data. In Editor Python, `unreal.AssetRegistryHelpers.get_asset_registry()` can enumerate assets by class. Load the selected mesh and inspect `mesh.get_editor_property("skeleton")` and `mesh.get_editor_property("materials")`. For a changed animation, compare source and retargeted curves, compressed evaluation and a pose observed on the actual pawn. For an external interchange file, use a new output directory and the relevant upstream CLI. Blender background mode can run a project-owned import inspection script with `blender --background --factory-startup --python inspect_asset.py -- input.fbx`. Blender is a guidance-only path.

For a port, record the original revision, license, source function or resource path, observed input and expected behavior. Keep game assets and research outputs in the authorized project. Use the existing PCK inspector for supported packages. Choose format-specific tools only when source or metadata leaves a concrete question unanswered. Runtime instrumentation and binary decompilation have no role in the verified workflows above.

For window capture, aligned footage and FFmpeg recipes, see [Visual and media evidence](MEDIA.md).
