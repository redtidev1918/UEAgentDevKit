---
name: ue-automation-evidence
description: Run targeted Unreal Engine Automation tests or PIE scenarios matched to Development, Diagnosis, or Release mode.
---

Default to **Development** mode. Never treat every available verification tool as mandatory.

## Modes and stop conditions

- **Development (default)**: Choose the smallest checks that cover the changed behavior. Use an incremental build only when needed (or `--skip-build` when binaries match), exact Automation tests, or fast PIE (`ueagent scenario PROJECT --profile SCENARIO --no-record --no-evidence`, reusing `--endpoint` when the editor is already connected). Once enough evidence exists, continue to the next in-scope item.
- **Diagnosis**: Only enable video/audio capture, `media compare`, `media check-frames`, bone traces, or Unreal Insights when reproducing or isolating a specific defect. Stop once the root cause is identified or fixed.
- **Release**: Batch meaningful changes for broader regression at the project milestone. Add rendered gameplay, audio, multiplayer topologies, Cook/Shipping and recovery checks where they cover the actual delivery.

## Commands

- Targeted Automation: `ueagent run --native --project <uproject> --test <exact-test-name>` (or `--profile <profile.json>`). Add `--skip-build` when binaries already match the current `git_sha`/dirty state. Verify an existing report with `ueagent check-report <index.json> --test <exact-test-name>`.
- Decoupled PIE Scenario: `ueagent scenario <uproject> --profile <scenario.json>` supports `--no-record`, `--no-video`, `--no-audio`, `--no-assertions`, `--no-evidence`, and `--endpoint <loopback-url>` so each run only executes what the task needs.
- On-demand media diagnostics: `ueagent media compare BEFORE AFTER --run DIR` for A/B clips; `ueagent media check-frames events.jsonl --first FIRST --last LAST --fixed-fps 60` for fixed-step replays (omit `--fixed-fps` for viewport CSV).
- Dedicated fixtures (only when needed): `ueagent pie` / `ueagent compare` for movement fixtures; `ueagent uap-lab --audio --standalone-trace` for disposable host traces.

## Rules

- Reuse prior results only when the relevant code, assets, engine/provider, inputs and settings still match. Record the revision or worktree changes and the evidence path. Rerun only affected checks before expanding to batch regression.
- Read the concise CLI summary first; open `editor.log`, `build.log`, `events.jsonl`, or `result.json` only when investigating a failure.
- Close the target editor before a native NullRHI run, or use an isolated host.
- For suspect animation, trace the generation history and compare source curves, expected retargeted poses, raw tracks, and compressed evaluation before adjusting downstream layers or IK. Verify absolute poses for static tracks. Rebuild confirmed defects and cold-read them back.
- Report build, Automation, PIE, packaging, real execution and human playtest separately. Formal feature acceptance needs the actual consumer and the intended behavior. Follow the project's gate for human acceptance, real network topologies or packaged runtime.
