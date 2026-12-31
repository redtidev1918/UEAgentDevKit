# Quickstart

This guide covers CLI installation, native automation tests, and report verification. The example uses a built-in engine test and requires neither custom test code nor MCP. If you do not have a project, use the [sample project](Tutorials/FIRST_AUTOMATION.md).

## Prerequisites

Use Windows x64 or an Apple Silicon Mac, Python 3.11 or later, and a UE project that opens locally. C++ projects also need a compatible toolchain: Visual Studio and the Windows SDK on Windows; arm64 Python, UE for Mac, and matching Xcode and Metal Toolchain on Mac. See the [compatibility matrix](Reference/COMPATIBILITY.md) for tested combinations.

## 1. Install the CLI {#_1-install-the-cli-and-optionally-set-up-an-agent}

Install with [uv](https://docs.astral.sh/uv/):

```sh
uv tool install ueagentdevkit
```

Native automation tests require the CLI but do not require Agent Skills, global setup, or an editor connection.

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

<a id="_2-run-your-first-native-test-no-mcp-required"></a>

## 2. Run a test in your project {#run-native-test}

Replace the path below with your own `.uproject`. Run `doctor` first and check these three fields before running the test:

- `engine` is the intended UE root. If discovery cannot find it, append `--engine "<folder containing Engine/>"` to both `doctor` and `run`.
- `missing` is empty. Install any missing tools before continuing.
- `lfs.unresolved_assets` is empty. If you see unresolved pointers, [retrieve the Git LFS assets](Guides/ENVIRONMENT.md#git-lfs) first.

Save the project and close its editor before running `run --native`. On macOS, close all Unreal Editor instances. The built-in `System.Core.Serialization.CbField.None` test checks the test path, not your gameplay.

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

The first line from `ueagent run` gives this run's output directory. Open its `result.json` first. If the run failed, check the log in that directory rather than accepting a report from an earlier run.

Replace `REPORT` with the path to `Automation/index.json` in this run's directory. Use the same test name:

```sh
ueagent check-report "REPORT" --test System.Core.Serialization.CbField.None
```

A `"status": "PASS"` and exit code `0` confirm that the named case passed in that report. If you get `NOT_RUN`, check the full test name first. The existence of a report does not prove that the editor exited normally, and a test pass does not prove visuals or audio. See [how to accept a run](Agent/VERIFICATION.md#read-a-run).

## 4. Connect to Unreal Editor (optional, for AI asset operations) {#viewport}

If you want to read a viewport, work with editor assets, or use a PIE path that needs editor control, follow the [MCP connection guide](Guides/MCP.md#viewport) for your project and engine. If you only need working instructions for an agent, [install the Skills](Agent/GETTING_STARTED.md#global-setup). The Skills do not connect an editor on their own.

## 5. Upgrade, repair, or uninstall {#_5-upgrade-repair-and-remove}

If you used uv to install the CLI, update it with `uv tool upgrade ueagentdevkit`. If you also installed user Skills or Codex guidance, [update or remove them using your original options](Agent/GETTING_STARTED.md#global-upgrade). You do not need to change or rebuild the game project.

## Next steps and troubleshooting {#troubleshooting}

- To run a project-specific test or use a blank project: [First automation test](Tutorials/FIRST_AUTOMATION.md).
- To verify gameplay on a named map with specific inputs: [Playtest Scenarios](Reference/PROJECT_PROFILE.md#scenario).
- To distinguish a test pass from capture or release acceptance: [How to accept a run](Agent/VERIFICATION.md#read-a-run).
- For discovery or LFS problems: [Environment setup](Guides/ENVIRONMENT.md). If the run starts but the result is wrong, use the [diagnostics guide](Guides/DIAGNOSTICS.md).
