---
name: ue-automation-evidence
description: Select a focused native Automation or PIE check for a change and collect diagnostic or release evidence when required.
---

# Verify the change

Before repeating work, consider the [optional delivery evidence checklist](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/VERIFICATION.html#delivery-evidence) in `share/ueagentdevkit/manual/Agent/VERIFICATION.md`. Compare candidate identity, platform, scenario and evidence type per question. Record REUSE, GAP or BLOCKED separately from the project verdict. Reuse evidence of a failure, too. Name the smallest missing check and its prerequisites.

Before any Windows or Mac compilation, including generated scripts and direct UBT/UAT calls, check `ueagent resources status` and the [resource guide](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/HYGIENE.html#build-resources) in `share/ueagentdevkit/manual/Guides/HYGIENE.md`. Prefer a matching artifact. Preview with `ueagent resources plan PROJECT --target TARGET`. Never bypass a block. After a freeze or missing completion, inspect read-only and wait for explicit user approval.

In Development, run `ueagent run --native --project MyGame.uproject --test MyGame.Smoke` with the game's exact test name or dot-separated group and editor flags. UBT chooses the incremental actions. For rendered input and game assertions use `ueagent scenario MyGame.uproject --profile playtest.json`. Select `--mode diagnosis` when the question needs media and the profile specifies a capture duration.

For a required set of native tests, record exact full paths in a nonempty JSON array before execution. Add `--expect-tests expected.json` to the run. Keep its entire output directory. Use `ueagent check-report RUN/Automation/index.json --test MyGame.Smoke --expect-tests expected.json --evidence RUN` for offline review. Report raw outcomes, completeness and loaded module identity separately. Stop on missing or unverified evidence. See [strict checks](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/VERIFICATION.html#strict-automation).

Default to background `ueagent run --native` (NullRHI) for numerical and logic checks. On Windows, run alongside foreground PIE only when resources permit and the instances are independent and identified. Stagger large builds. For the same game, reuse a separate matching checkout or run sequentially. On macOS, follow the isolated-run editor requirements.

Wait for lock release and automatically retry the same check only for confirmed pre-build volume contention that meets the guardrails above. Record contention and the retry outcome. Investigate other reservation failures separately.

On Apple Silicon, use a matching Mac UE and Xcode, pass `--engine` when needed, and close all Unreal Editor instances before the native run. Verify `result.json` and the named test in `Automation/index.json`. Label an actual editor run as Editor Automation / NullRHI. The bundled TestHost passed `DevKit.Observation.ActorLocation` on Apple Silicon with UE 5.8.4. Fixture-engine CI covers Python orchestration only.

Read the verdict and exact test name first. Open the build or editor log when needed. In Diagnosis, capture only the action that reproduces the fault. In Release, exercise the agreed package, player roles and recovery path. Distinguish compiled, observed in PIE, observed in a package, and accepted by a player.

Stop when the check answers the question. Keep the result directory and sufficient input to reproduce it. Preserve an unresolved permission or provider failure before moving to independent work.

Run automation, fixed-step export and live viewport readback as technical verification. A project Probe runs trusted Python through the editor and can modify runtime state. `--allow-project-probe` authorizes execution and provides no read-only sandbox. Limit state-changing fixtures to isolated tests. Report automation results separately from media quality and player reachability.

For a public showcase use OBS and a real player path, with no injected state or fabricated results. Follow the [capture selection guide](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/OFFSCREEN_CAPTURE.html) and the [four acceptance levels](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/VERIFICATION.html). The installed manual includes `share/ueagentdevkit/manual/Guides/OFFSCREEN_CAPTURE.md` and `share/ueagentdevkit/manual/Agent/VERIFICATION.md`.
