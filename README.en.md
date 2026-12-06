# UEAgentDevKit

**An Unreal Engine development and verification toolkit for AI agents.**

[![PyPI](https://img.shields.io/pypi/v/ueagentdevkit?color=blue)](https://pypi.org/project/ueagentdevkit/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)](https://pypi.org/project/ueagentdevkit/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20x64%20%7C%20macOS%20arm64-0078D6)](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/COMPATIBILITY.html)
[![License](https://img.shields.io/badge/License-MIT-green)](https://github.com/redtidev1918/UEAgentDevKit/blob/main/LICENSE)
[![Docs](https://img.shields.io/badge/Docs-EN%20%7C%20中文-black)](https://redtidev1918.github.io/UEAgentDevKit/en/)

[简体中文](https://github.com/redtidev1918/UEAgentDevKit/blob/main/README.md) · [Documentation](https://redtidev1918.github.io/UEAgentDevKit/en/) · [Quickstart](https://redtidev1918.github.io/UEAgentDevKit/en/QUICKSTART.html) · [CLI Reference](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/CLI.html) · [Support Matrix](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/COMPATIBILITY.html) · [PyPI](https://pypi.org/project/ueagentdevkit/)

Give AI agents a closed loop in real Unreal Engine projects: **identify the project → make the edit → verify in-game → hand off reproducible evidence**. Unreal Editor MCP exposes editor operations; UEAgentDevKit verifies the project and editor process around those operations, runs project-owned tests and playtest inputs, captures side-by-side recordings and diagnostics, and keeps the results ready for the next developer.

![A live Unreal Editor capture and a comparison of the same movement input before and after a Blueprint edit](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

> **Demo highlight**: Replaying the same `W` movement input in the test map moved the pawn **0 m before the Blueprint edit and 16 m afterward**. The clip combines a live editor capture with the before/after replay comparison. View the [comparison image](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png) · [run data](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json).

---

## Quickstart

Windows x64 and macOS Apple Silicon both use Python 3.11+. Start with a project that opens locally and use an exact test name from that project.

### Windows · PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install ueagentdevkit==0.11.0
ueagent doctor --project .\MyGame.uproject
ueagent setup --skills-dir "$env:USERPROFILE\.codex\skills"
ueagent run --native --project .\MyGame.uproject --test MyGame.Smoke
```

### macOS · zsh / Bash

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install ueagentdevkit==0.11.0
ueagent doctor --project ./MyGame.uproject
ueagent setup --skills-dir "$HOME/.codex/skills"
ueagent run --native --project ./MyGame.uproject --test MyGame.Smoke
```

Mac runtime evidence for v0.11.0 covers selected UE 5.8.4 workflows. Mac capture is experimental. Windows passed this release’s CI, with historical real-UE evidence recorded separately.

[First session](docs/en/QUICKSTART.md) · [Git LFS checks and recovery](docs/en/Guides/ENVIRONMENT.md#git-lfs) · [Compatibility and runtime evidence](docs/en/Reference/COMPATIBILITY.md)

---

## Core Capabilities & Commands

Choose the `ueagent` entry point that matches your development task:

| Task | How it works | Key Commands | Guide |
| --- | --- | --- | --- |
| **Understand & edit assets** | Match the target project and editor PID, route to a supported MCP provider for Blueprint, AnimGraph, UMG, or Niagara, and read back edits after saving. | `ueagent connect` | [Editor Connection](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/MCP.html) |
| **Native tests & playtesting** | Run a named native UE Automation test, or replay project-owned inputs and assertions in rendered PIE. | `ueagent run --native`<br>`ueagent scenario` | [First Native Test](https://redtidev1918.github.io/UEAgentDevKit/en/Tutorials/FIRST_AUTOMATION.html) · [Scenario Format](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/PROJECT_PROFILE.html#scenario) |
| **Diagnose & compare** | Align observations on a shared timeline: inspect Unreal Insights for hitches, RenderDoc for GPU defects, or side-by-side recordings for behavior changes. | `ueagent media compare-video`<br>`ueagent timeline` | [Diagnostics](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/DIAGNOSTICS.html) · [Media](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/MEDIA.html) |
| **Hygiene & handoff** | Check volume budgets, promote accepted Shipping candidates, and audit Git LFS and recovery paths before cleanup. | `ueagent hygiene preflight`<br>`ueagent hygiene audit` | [Project Hygiene](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/HYGIENE.html) |

---

## Bundled Agent Skills

Running `ueagent setup --skills-dir <dir>` installs four focused Skills so your agent picks the right workflow automatically:

- **`ue-development-workflow`**: Start from the active map and gameplay class, reproduce before editing, and leave a clear handoff after verification.
- **`ue-editor-connection`**: Verify project path, editor PID, and provider capability, and always read back authored changes after compile and save.
- **`ue-automation-evidence`**: Match evidence depth to the task—**Development** for focused checks, **Diagnosis** for reproducible faults, and **Release** for packaged deliverables and recovery checks.
- **`ue-project-hygiene`**: Verify disk budgets, active processes, Git LFS state, and restore paths before large builds, recordings, or cleanups.

See [Agent Getting Started](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/GETTING_STARTED.html) and [Verification Modes](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/VERIFICATION.html).

---

## Engine Support & Boundaries

- **Tested engines & providers**: Verified on **UE 5.8.4** (Epic Niagara Toolsets, Monolith, UmgMcp) and **UE 5.4.4** (PinWright, BlueprintMCP). Other versions probe locally installed compatible providers and confirm capability via live readback.
- **Clear ownership**:
  - **Unreal Engine** owns the build system, editor, and test runtime.
  - **UEAgentDevKit** owns project/process verification, MCP routing, Automation and PIE Scenario orchestration, media comparison, and project hygiene.
  - **Your game project** owns maps, assets, playtest inputs, and pass conditions—the toolkit contains zero game-specific hardcoding.

Read the [Architecture Overview](https://redtidev1918.github.io/UEAgentDevKit/en/Architecture/OVERVIEW.html), [Support Matrix](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/COMPATIBILITY.html), and [Third-Party Notices](https://github.com/redtidev1918/UEAgentDevKit/blob/main/THIRD_PARTY.md).

---

## Community & License

[Documentation](https://redtidev1918.github.io/UEAgentDevKit/en/) · [Contributing](https://github.com/redtidev1918/UEAgentDevKit/blob/main/CONTRIBUTING.md) · [Issues](https://github.com/redtidev1918/UEAgentDevKit/issues) · [Latest Release](https://github.com/redtidev1918/UEAgentDevKit/releases/latest) · [MIT License](https://github.com/redtidev1918/UEAgentDevKit/blob/main/LICENSE)
