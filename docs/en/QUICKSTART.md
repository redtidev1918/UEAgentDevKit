# Quickstart

Install `ueagent` from scratch and get your first concrete, verifiable result in a few minutes.

**Key thing to know first**: inspecting your environment, running native UE Automation tests, and verifying reports require **no MCP plugins**. You only need an editor MCP backend when you want the CLI or an AI agent to read or edit Blueprints, AnimGraphs, Niagara, or UMG inside a running Unreal Editor.

## Prerequisites

- **OS**: Windows x64 or macOS Apple Silicon (arm64)
- **Python**: 3.11+
- **For native tests**, a local UE project that opens on your machine (see the [Compatibility matrix](Reference/COMPATIBILITY.md) for tested versions)
- **For C++ projects**: matching Visual Studio and Windows SDK on Windows; arm64 Python, UE for Mac, and matching Xcode and Metal Toolchain on Apple Silicon

## 1. Install the CLI and optionally set up an agent

Install with [uv](https://docs.astral.sh/uv/) in an isolated environment. Run the first line alone for the CLI. The second installs four user Skills and creates `EXPERIENCE.md` if missing.

```sh
uv tool install ueagentdevkit
ueagent setup --global
```

The default setup uses `~/.agents/skills` and leaves client instructions untouched. Clients that support this directory can reuse Skills across projects. Each client decides when to load Skills and consult local notes. You can also [select a user directory with `--skills-dir`](Agent/GETTING_STARTED.md#global-setup).

For global Codex guidance, replace the second line with `ueagent setup --global --codex`. In a fresh session, global guidance and user Skills apply to new and existing UE projects. Project instructions still apply. No project files need to change.

Run `ueagent setup --global-status` to check the version, paths and installation status. If you chose `--codex`, run `ueagent setup --global-status --codex` to check the active instructions as well.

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

## 5. Upgrade, repair and remove

Update the CLI first, then refresh the user directory. For the standalone CLI, skip the second line. If you selected `--codex` or `--skills-dir` at installation, repeat that option on every subsequent `setup` command.

```sh
uv tool upgrade ueagentdevkit
ueagent setup --global
```

Rerun the second line to restore missing files. Setup preserves existing notes. Open `%LOCALAPPDATA%\UEAgentDevKit\EXPERIENCE.md` on Windows or `~/.config/UEAgentDevKit/EXPERIENCE.md` on macOS in a text editor. Add dates, conditions and evidence. [Local notes](Guides/HYGIENE.md#machine-experience) guide the agent. They never change build parameters or block work.

Run `ueagent setup --remove-global` to remove the integration and keep notes, settings and task history. See the [Agent guide](Agent/GETTING_STARTED.md) for migration and manual Skills installation.

## Next steps & troubleshooting {#troubleshooting}

| What to do next | Guide |
| --- | --- |
| Resolve missing global guidance or Skill conflicts | [Troubleshoot agent setup](Guides/DIAGNOSTICS.md#global-setup) |
| Walk through the two-file sample (with UE 5.8 and UE 5.9 notes) | [First automation test](Tutorials/FIRST_AUTOMATION.md) |
| Enable Epic MCP, read camera coordinates or Blueprints, verify ownership | [Editor connection & MCP](Guides/MCP.md) |
| Replay player input in PIE and assert game state | [Profiles & Scenarios](Reference/PROJECT_PROFILE.md#scenario) |
| Record gameplay and compare visuals before and after edits | [Recording & visual comparison](Guides/MEDIA.md) |
| Check tested OS, engine, and provider coverage | [Compatibility matrix](Reference/COMPATIBILITY.md) |
| Fix engine discovery, file associations, or Git LFS pointers | [Environment & associations](Guides/ENVIRONMENT.md) |
