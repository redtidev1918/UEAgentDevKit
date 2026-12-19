---
name: ue-automation-evidence
description: Select a focused native Automation or PIE check for a change and collect diagnostic or release evidence when required.
---

# Verify the change

Take one required check from the agreed scope. Before repeating work, consider the [optional delivery evidence checklist](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/VERIFICATION.html#delivery-evidence) in `share/ueagentdevkit/manual/Agent/VERIFICATION.md`. Match the candidate, platform, scenario and evidence type. Before compiling, cooking, installing a package or recording, identify the gap that could change this verdict.

Record REUSE, GAP or BLOCKED, the project verdict, artifact identity and next action separately. REUSE can support FAIL. Keep the clip and fix only a failed requirement in scope. Defer other findings unless the user expands the scope. A single pass cannot establish integration.

Before any Windows or Mac compilation, including generated scripts and direct UBT/UAT calls, check `ueagent resources status` and the [resource guide](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/HYGIENE.html#build-resources) in `share/ueagentdevkit/manual/Guides/HYGIENE.md`. Prefer a matching artifact. Preview with `ueagent resources plan PROJECT --target TARGET`. Never bypass a block. After a freeze or missing completion, inspect read-only and wait for explicit user approval.

Check `approval_required` for holds and `conservative_next` for replanning. A confirmed `pressure_stopped` needs no acknowledgement. Do not kill the supervisor or wrap it in a retry loop. For a direct build, choose `--memory-floor-mib N` per workload if needed. `--retry-on-pressure` permits one checked retry, except for a cold `--expect-tests` build.

In Development, run `ueagent run --native --project MyGame.uproject --test MyGame.Smoke` with the game's exact test name or dot-separated group and editor flags. UBT chooses the incremental actions. For rendered input and game assertions use `ueagent scenario MyGame.uproject --profile playtest.json`. Select `--mode diagnosis` when the question needs media and the profile specifies a capture duration.

For a required set of native tests, record exact full paths in a nonempty JSON array before execution. Add `--expect-tests expected.json` to the run. Keep its entire output directory. Use `ueagent check-report RUN/Automation/index.json --test MyGame.Smoke --expect-tests expected.json --evidence RUN` for offline review. Report raw outcomes, completeness and loaded module identity separately. Stop on missing or unverified evidence. Even if every case passes, an UNVERIFIED artifact leaves strict acceptance UNVERIFIED. Check the original run records first. See [strict checks](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/VERIFICATION.html#strict-automation).

Default to background `ueagent run --native` (NullRHI) for numerical and logic checks. On Windows, run alongside foreground PIE only when resources permit and the instances are independent and identified. Stagger large builds. For the same game, reuse a separate matching checkout or run sequentially. On macOS, follow the isolated-run editor requirements.

For CPU timing, reuse [Unreal Insights CSV exports](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/DIAGNOSTICS.html#performance-comparison). Run `ueagent perf analyze` per trace with its context, then `ueagent perf compare` on independent samples. Check artifact identity, equivalent inputs and shifted waits separately. A median delta alone cannot verify an optimization.

For pre-build volume contention alone, wait for lock release and retry the same check under the guardrails above. Record contention and the retry outcome. Investigate other reservation failures separately. Preserve a stopped cold run and use a new clean checkout to establish strict provenance.

On Apple Silicon, use a matching Mac UE and Xcode, pass `--engine` when needed, and close all Unreal Editor instances before the native run. Verify `result.json` and the named test in `Automation/index.json`. Label an actual editor run as Editor Automation / NullRHI. The bundled TestHost passed `DevKit.Observation.ActorLocation` on Apple Silicon with UE 5.8.4. Fixture-engine CI covers Python orchestration only.

Read the verdict and exact test name first. Open the build or editor log when needed. In Diagnosis, capture only the action that reproduces the fault. In Release, exercise the agreed package, player roles and recovery path. Distinguish compiled, observed in PIE, observed in a package, and accepted by a player.

Stop when the check answers the question. Keep the result directory and sufficient input to reproduce it. If blocked, cite the blocker, what would resolve it and the smallest next step. Do not substitute an unrelated run.

Run automation, fixed-step export and live viewport readback as technical verification. A project Probe runs trusted Python through the editor and can modify runtime state. `--allow-project-probe` authorizes execution and provides no read-only sandbox. Limit state-changing fixtures to isolated tests. Report automation results separately from media quality and player reachability.

For a public showcase use OBS and a real player path, with no injected state or fabricated results. Follow the [capture selection guide](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/OFFSCREEN_CAPTURE.html) and the [four acceptance levels](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/VERIFICATION.html). The installed manual includes `share/ueagentdevkit/manual/Guides/OFFSCREEN_CAPTURE.md` and `share/ueagentdevkit/manual/Agent/VERIFICATION.md`.
