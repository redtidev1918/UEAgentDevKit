---
name: ue-automation-evidence
description: Run an exact Unreal Engine Automation test and verify its evidence on Windows.
---

Run `ueagent doctor --project <uproject>` first. Then run `ueagent run --native --project <uproject> --test <exact-test-name>`. For a stored configuration, pass `--profile <profile.json>` instead. Preserve the engine version, exact test name, editor exit code and the generated Automation index. Verify an existing index with `ueagent check-report <index.json> --test <exact-test-name>`.

Use an isolated test project or close the target editor before a native run. For engine-supported temporary-world tests, prefer the engine's test world wrapper. Keep business assertions in the project and verify teardown with repeated runs in the same process. Record visual, audio and real-input behavior separately from NullRHI results.

For a rendered project scenario with recording, install the media extra, prepare ViewportCapture with `ueagent setup --capture-project PROJECT`, and build the Editor target. Run `ueagent scenario PROJECT --profile SCENARIO`. Keep inputs, optional trusted probes and gameplay assertions with the game. Check `result.json`, `events.jsonl`, and `artifacts.json` together. Verify the recording covers the assertion samples and check source FPS and audio RMS.

Use `ueagent pie` and `ueagent compare BEFORE AFTER` for the dedicated movement-fixture workflow. Use `ueagent media compare` for matched video frames. For a disposable host, `ueagent uap-lab --audio --standalone-trace` builds the player and capture plugin and collects a rendered clip, master mix and standalone trace.

Before treating a fixed-step clip as sequential animation evidence, run `ueagent media check-frames events.jsonl --first FIRST --last LAST --fixed-fps 60`. Keep the command, source log and exported media together. For viewport capture CSV, omit `--fixed-fps`. Report capture clock, simulation time and actual presentation timing as separate measurements.
