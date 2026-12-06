# UEAgentDevKit

**An Unreal Engine development and verification toolkit for AI agents.**

[![PyPI](https://img.shields.io/pypi/v/ueagentdevkit?color=blue)](https://pypi.org/project/ueagentdevkit/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)](https://pypi.org/project/ueagentdevkit/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20x64%20%7C%20macOS%20arm64%20preview-0078D6)](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/COMPATIBILITY.html)
[![License](https://img.shields.io/badge/License-MIT-green)](https://github.com/redtidev1918/UEAgentDevKit/blob/main/LICENSE)
[![Docs](https://img.shields.io/badge/Docs-EN%20%7C%20中文-black)](https://redtidev1918.github.io/UEAgentDevKit/en/)

[简体中文](https://github.com/redtidev1918/UEAgentDevKit/blob/main/README.md) · [Documentation](https://redtidev1918.github.io/UEAgentDevKit/en/) · [Quickstart](https://redtidev1918.github.io/UEAgentDevKit/en/QUICKSTART.html) · [CLI Reference](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/CLI.html) · [Support Matrix](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/COMPATIBILITY.html) · [PyPI](https://pypi.org/project/ueagentdevkit/)

Give AI agents a closed loop in real Unreal Engine projects: **identify the project → make the edit → verify in-game → hand off reproducible evidence**. Unreal Editor MCP exposes editor operations; UEAgentDevKit verifies the project and editor process around those operations, runs project-owned tests and playtest inputs, captures side-by-side recordings and diagnostics, and keeps the results ready for the next developer.

![A live Unreal Editor capture and a comparison of the same movement input before and after a Blueprint edit](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

> **Demo highlight**: Replaying the same `W` movement input in the test map moved the pawn **0 m before the Blueprint edit and 16 m afterward**. The clip combines a live editor capture with the before/after replay comparison. View the [comparison image](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png) · [run data](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json).

---

## Quickstart

**Windows prerequisites** are Windows x64, Python 3.11+, and an Unreal project that opens locally. C++ targets require a matching Visual Studio toolchain and Windows SDK.

The **Apple Silicon preview** covers the Python CLI, explicit project inspection, and `run --native`. The bundled TestHost passed native compilation and an Editor Automation / NullRHI test with UE 5.8.4 on Apple Silicon. See [macOS setup and verification](docs/en/Guides/ENVIRONMENT.md#macos-apple-silicon) for source installation, UE and Xcode setup, and the smoke test host.

The development branch tracks Mac screenshots, viewport video, master mix, and external windows as separate acceptance items.

See the [feature parity matrix](docs/en/Reference/FEATURE_PARITY.md) for upcoming Windows and macOS work and runtime evidence.

On the parity branch, OBS captured a real macOS Unreal window and two game audio cues. Independent ScreenCaptureKit window recording is experimental. Sustained delivery and duration passed on the TestHost. Moving-scene quality and full audio/video sync remain open. The parity branch also exercises the pinned UmgMcp 1.0.12 build and widget-tree persistence on Mac, and provides the ARM64 Shipping candidate and recording archive and guarded scratch release workflows. The Mac parity branch also verifies live fallback to Monolith, rendered PIE input and the Inspector schema snapshot. The pinned UAP smoke and Asset Registry commandlet also ran against real UE on Mac. The macOS viewport sampler keeps 30 fps deadlines on the capture clock. Actual source cadence and sync measurements are tracked in the matrix. The Mac window recorder keeps the target app active, with sustained capture verified on the TestHost. Managed Mac retirement has an open-file gate. Cross-volume migration verification passed with a real capture buffer.

### 1. Install and check your environment

Run the following in PowerShell from your project directory, replacing `MyGame.uproject` and the Skills directory for your agent client:

```powershell
# Install the core CLI (or use: uv tool install ueagentdevkit)
python -m pip install ueagentdevkit

# Inspect the project, engine path, and local dependencies
ueagent doctor --project .\MyGame.uproject

# Install the bundled Agent Skills for your client
ueagent setup --skills-dir "$env:USERPROFILE\.codex\skills"
```

Install optional extras when you need video capture/comparison or Windows window enumeration:

```powershell
python -m pip install "ueagentdevkit[media]"
python -m pip install "ueagentdevkit[windows]"
```

### 2. Run your first check

Reload your agent client and ask it to locate the map and gameplay class affected by your change, then run the smallest relevant check—or run a command directly:

```powershell
# Preview the editor MCP route for Blueprint read/write
ueagent connect .\MyGame.uproject --capability blueprint --dry-run

# Run one named native UE Automation test
ueagent run --native --project .\MyGame.uproject --test MyGame.Smoke
```

See the [First Session Guide](https://redtidev1918.github.io/UEAgentDevKit/en/QUICKSTART.html) for the full walkthrough.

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
