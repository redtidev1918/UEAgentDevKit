# Quickstart

Install `ueagent` from scratch and get your first concrete, verifiable result in a few minutes.

**Key thing to know first**: inspecting your environment, running native UE Automation tests, and verifying reports require **no MCP plugins**. You only need an editor MCP backend when you want the CLI or an AI agent to read or edit Blueprints, AnimGraphs, Niagara, or UMG inside a running Unreal Editor.

## Prerequisites

- **OS**: Windows x64 or macOS Apple Silicon (arm64)
- **Python**: 3.11+
- **Unreal Engine**: a local UE project that opens on your machine (see the [Compatibility matrix](Reference/COMPATIBILITY.md) for tested versions)
- **For C++ projects**: matching Visual Studio and Windows SDK on Windows; arm64 Python, UE for Mac, and matching Xcode and Metal Toolchain on Apple Silicon

## 1. Install the CLI

On both Windows and macOS, installing in an isolated environment with [uv](https://docs.astral.sh/uv/) is recommended so you do not need to manage a virtual environment inside your game project:

```sh
uv tool install ueagentdevkit
```

To update an existing installation, run `uv tool upgrade ueagentdevkit`.

<details>
<summary>Alternative: install with pip in a virtual environment</summary>

Windows (PowerShell):

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U ueagentdevkit
```

macOS (zsh / Bash):

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U ueagentdevkit
```

</details>

## 2. Run your first native test (no MCP required)

Use an existing UE project (works on both UE 5.8 and UE 5.9) to complete the full loop: detect the engine → run a native Automation test → verify the exported report.

> Don't have a project or custom test handy? Follow [First automation test](Tutorials/FIRST_AUTOMATION.md) with the two-file blank sample (includes both UE 5.8 and UE 5.9 instructions).

Save your work and **close the target editor** before running `run --native` (on macOS, close all Unreal Editor instances).

### Windows · PowerShell

Replace `$project` with your `.uproject` path. Replace the test name with your own test or dot-separated group (such as `MyGame.Smoke`), or keep the engine's built-in `System.Core.Serialization.CbField.None` if your project does not have custom tests yet:

```powershell
$project = 'D:\Projects\MyGame\MyGame.uproject'

# 1. Inspect the engine path, missing tools, and Git LFS readiness
ueagent doctor --project $project

# 2. Run a native Automation test (NullRHI)
ueagent run --native --project $project --test System.Core.Serialization.CbField.None
```

### macOS · zsh / Bash

```sh
project="/Volumes/ExternalSSD/MyGame/MyGame.uproject"

# 1. Inspect the engine path, missing tools, and Git LFS readiness
ueagent doctor --project "$project"

# 2. Run a native Automation test (NullRHI)
ueagent run --native --project "$project" --test System.Core.Serialization.CbField.None
```

After `doctor`, verify three fields before running:

- `engine` points to the intended UE root; if auto-discovery cannot find it, pass `--engine "<folder containing Engine/>"` to both `doctor` and `run`.
- `missing` is empty.
- `lfs.unresolved_assets` is empty; if unresolved pointers appear, [recover Git LFS assets](Guides/ENVIRONMENT.md#git-lfs) first.

## 3. Verify the test result {#check-result}

`ueagent run` prints the run directory on its first line. Once `result.json` reports `PASS`, verify the exported UE report independently by replacing `REPORT` with `<run-dir>/Automation/index.json`:

```sh
ueagent check-report "REPORT" --test System.Core.Serialization.CbField.None
```

Use the same test name passed to `run`. Receiving `"status": "PASS"` with exit code `0` confirms your end-to-end automation and report-verification pipeline works.

## 4. Connect to Unreal Editor (optional, for AI asset operations) {#viewport}

Configure an editor MCP connection when you want the CLI or an AI agent to inspect the viewport, read Blueprint graphs, or edit assets in a running Unreal Editor.

1. Start with a read-only route preview to see which providers match your project and engine:

```sh
ueagent connect MyGame.uproject --dry-run
```

2. Follow the [Editor connection & MCP guide](Guides/MCP.md#viewport) to enable Epic MCP and its toolsets, run a camera-coordinate smoke check, read back a named Blueprint, and verify project ownership.

## 5. Optional: install bundled Skills for Codex or Claude Code

The CLI works standalone. If you also use Codex, Claude Code, or another compatible AI coding tool, install the four bundled UE workflow Skills into your client's Skills directory:

```sh
ueagent setup --skills-dir "<YOUR_CLIENT_SKILLS_DIRECTORY>"
```

Reload your client to activate them. See [Agent & Skills setup](Agent/GETTING_STARTED.md) for details.

## Next steps & troubleshooting {#troubleshooting}

| What to do next | Guide |
| --- | --- |
| Walk through the two-file sample (with UE 5.8 and UE 5.9 notes) | [First automation test](Tutorials/FIRST_AUTOMATION.md) |
| Enable Epic MCP, read camera coordinates or Blueprints, verify ownership | [Editor connection & MCP](Guides/MCP.md) |
| Replay player input in PIE and assert game state | [Profiles & Scenarios](Reference/PROJECT_PROFILE.md#scenario) |
| Record gameplay and compare visuals before and after edits | [Recording & visual comparison](Guides/MEDIA.md) |
| Check tested OS, engine, and provider coverage | [Compatibility matrix](Reference/COMPATIBILITY.md) |
| Fix engine discovery, file associations, or Git LFS pointers | [Environment & associations](Guides/ENVIRONMENT.md) |
