---
name: ue-automation-evidence
description: Select a focused native Automation or PIE check for a change and collect diagnostic or release evidence when required.
---

# Verify the change

In Development, run `ueagent run --native --project MyGame.uproject --test MyGame.Smoke` with the game's exact test name and editor flags. UBT chooses the incremental actions. For rendered input and game assertions use `ueagent scenario MyGame.uproject --profile playtest.json`. Select `--mode diagnosis` when the question needs media and the profile specifies a capture duration.

On Apple Silicon, use a matching Mac UE and Xcode, pass `--engine` when needed, and close all Unreal Editor instances before the native run. Verify `result.json` and the named test in `Automation/index.json`. Label an actual editor run as Editor Automation / NullRHI. The bundled TestHost passed `DevKit.Observation.ActorLocation` on Apple Silicon with UE 5.8.4. Fixture-engine CI covers Python orchestration only.

Read the verdict and exact test name first. Open the build or editor log when needed. In Diagnosis, capture only the action that reproduces the fault. In Release, exercise the agreed package, player roles and recovery path. Distinguish compiled, observed in PIE, observed in a package, and accepted by a player.

Stop when the check answers the question. Keep the result directory and sufficient input to reproduce it. Preserve an unresolved permission or provider failure before moving to independent work.

For a continuous gameplay showcase, record with OBS Studio (NVENC) capturing real player input in one continuous take; never splice segments, never script camera/state changes a player cannot perform. Offscreen FFrameGrabber capture (`docs/Guides/OFFSCREEN_CAPTURE.md`) is for diagnosis/evidence only, not player showcases. Scenario/automation recordings are test evidence and must not be presented as player gameplay. Probe scripts are read-only observation; state-changing fixtures belong in isolated tests only. Capture PASS is not Player Path PASS. Before acceptance, decode the entire MP4 and verify frame count, duration, audio alignment and SHA-256.

[Choose evidence by mode](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/VERIFICATION.html). The installed distribution also includes `share/ueagentdevkit/manual/Agent/VERIFICATION.md`.

> **适用范围（2026-12-09 修订）**：离屏抓帧/FFrameGrabber 管道仅用于诊断与验证证据，不是玩家演示的录制方法。玩家演示必须用 OBS Studio（NVENC）录制玩家真实输入：一镜到底、禁止分段拼接、禁止脚本切视角/传送/改状态冒充玩家操作，录制前逐镜头核对玩家路径与视角权限。选型纪律：动手前先列成熟方案并说明为什么不用，再考虑自研。
