---
name: ue-automation-evidence
description: Select a focused native Automation or PIE check for a change and collect diagnostic or release evidence when required.
---

# Verify the change

In Development, run `ueagent run --native --project MyGame.uproject --test MyGame.Smoke` with the game's exact test name or dot-separated group and editor flags. UBT chooses the incremental actions. For rendered input and game assertions use `ueagent scenario MyGame.uproject --profile playtest.json`. Select `--mode diagnosis` when the question needs media and the profile specifies a capture duration.

Run numerical and logic checks in the background by default with `ueagent run --native` (NullRHI). On Windows, keep foreground PIE running in a separate, identified project instance and stagger only large builds. Use a separate checkout of the same revision when both checks need the same game. On macOS, follow the isolated-run editor requirements. If another managed writer holds a shared output or temporary volume lock, the agent waits for release and automatically retries the same check. Record the observed contention and retry outcome. A lock conflict alone does not put the task in a queue. Investigate other reservation errors separately.

On Apple Silicon, use a matching Mac UE and Xcode, pass `--engine` when needed, and close all Unreal Editor instances before the native run. Verify `result.json` and the named test in `Automation/index.json`. Label an actual editor run as Editor Automation / NullRHI. The bundled TestHost passed `DevKit.Observation.ActorLocation` on Apple Silicon with UE 5.8.4. Fixture-engine CI covers Python orchestration only.

Read the verdict and exact test name first. Open the build or editor log when needed. In Diagnosis, capture only the action that reproduces the fault. In Release, exercise the agreed package, player roles and recovery path. Distinguish compiled, observed in PIE, observed in a package, and accepted by a player.

Stop when the check answers the question. Keep the result directory and sufficient input to reproduce it. Preserve an unresolved permission or provider failure before moving to independent work.

Run automation, fixed-step export and live viewport readback as technical verification. A project Probe runs trusted Python through the editor and can modify runtime state. `--allow-project-probe` authorizes execution and provides no read-only sandbox. Limit state-changing fixtures to isolated tests. Report automation results separately from media quality and player reachability.

For a public showcase use OBS and a real player path, with no injected state or fabricated results. Follow the [capture selection guide](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/OFFSCREEN_CAPTURE.html) and the [four acceptance levels](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/VERIFICATION.html). The installed manual includes `share/ueagentdevkit/manual/Guides/OFFSCREEN_CAPTURE.md` and `share/ueagentdevkit/manual/Agent/VERIFICATION.md`.
