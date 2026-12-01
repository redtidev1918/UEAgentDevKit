---
name: ue-automation-evidence
description: Run targeted Unreal Engine Automation tests or PIE scenarios matched to Development, Diagnosis, or Release mode.
---

Default to **Development** mode. Never treat every available verification tool as mandatory.

## Modes and stop conditions

- **Development (default)**: Run only the incremental build (or `--skip-build` when source and assets match the last build), the targeted Automation test, or a fast PIE check (`ueagent scenario PROJECT --profile SCENARIO --no-record --no-evidence`, reusing `--endpoint` when the editor is already connected). Stop once the target check passes.
- **Diagnosis**: Only enable video/audio capture, `media compare`, `media check-frames`, bone traces, or Unreal Insights when reproducing or isolating a specific defect. Stop once the root cause is identified or fixed.
- **Release**: Reserve full regression suites, recorded gameplay with audio, Shipping builds, and full evidence bundles for milestone delivery.

## Commands

- Targeted Automation: `ueagent run --native --project <uproject> --test <exact-test-name>` (or `--profile <profile.json>`). Add `--skip-build` when binaries already match the current `git_sha`/dirty state. Verify an existing report with `ueagent check-report <index.json> --test <exact-test-name>`.
- Decoupled PIE Scenario: `ueagent scenario <uproject> --profile <scenario.json>` supports `--no-record`, `--no-video`, `--no-audio`, `--no-assertions`, `--no-evidence`, and `--endpoint <loopback-url>` so each run only executes what the task needs.
- On-demand media diagnostics: `ueagent media compare BEFORE AFTER --run DIR` for A/B clips; `ueagent media check-frames events.jsonl --first FIRST --last LAST --fixed-fps 60` for fixed-step replays (omit `--fixed-fps` for viewport CSV).
- Dedicated fixtures (only when needed): `ueagent pie` / `ueagent compare` for movement fixtures; `ueagent uap-lab --audio --standalone-trace` for disposable host traces.

## Rules

- Reuse prior build/test results on the same code, asset, and input version; state the SHA/input basis when reusing.
- Read the concise CLI summary first; open `editor.log`, `build.log`, `events.jsonl`, or `result.json` only when investigating a failure.
- Close the target editor before a native NullRHI run, or use an isolated host.
- For suspect animation, trace the generation history and compare source curves, expected retargeted poses, raw tracks, and compressed evaluation before adjusting downstream layers or IK. Verify absolute poses for static tracks. Rebuild confirmed defects and cold-read them back.
- Keep scope honest: passing Automation, generated video, a live process, or a clean package build only proves that check—real gameplay acceptance requires human playtest.
