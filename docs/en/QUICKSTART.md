# First session

> **Win64 UE 5.9.0** If installed with `uv`, run `uv tool upgrade ueagentdevkit`. Follow the [connection guide](Guides/MCP.md#win64-ue-59-preview) to enable the engine tools and verify the viewport or a known Blueprint.

Use Python 3.11+ and an Unreal project that opens locally. Windows C++ targets need matching Visual Studio and Windows SDK versions. On Apple Silicon, use arm64 Python, UE for Mac, and a matching Xcode and Metal Toolchain.

If your project does not have an Automation test yet, start with the sample in [Your first native test](Tutorials/FIRST_AUTOMATION.md).

## Recommended installation (uv)

On both Windows and macOS, installing in an isolated environment with [uv](https://docs.astral.sh/uv/) is recommended so you do not have to manage a virtual environment inside your game project:

```sh
uv tool install ueagentdevkit
```

## Read your viewport camera {#viewport}

On Windows with UE 5.8.4 or 5.9.0, enable ModelContextProtocol and EditorToolset in the project. Restart the editor if prompted. Open a level, run `ModelContextProtocol.StartServer` in the editor console if MCP is stopped, and keep the editor open. Run PowerShell from the project directory and substitute the project filename.

```powershell
$view = ueagent connect MyGame.uproject --capability editor --provider epic-mcp --no-install --no-register --verbose | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or !$view.viewport.verified) { throw ($view | ConvertTo-Json -Depth 6) }
$view.viewport.transform.location
```

Move the camera in the level viewport and repeat the block. Check which of the x, y and z coordinates changed. This read skips installation and registration.

### Optional route preview

Run the preview separately if you only want to check configuration. Look for `eligible` in the editor role. A preview does not query the camera.

```sh
ueagent connect MyGame.uproject --capability editor --provider epic-mcp --no-install --dry-run
```

## Read an existing Blueprint {#read-blueprint}

Open the project and choose an existing Blueprint. On Windows UE 5.9.0 enable the engine’s BlueprintToolsets in the project. Replace both names below, including the asset path when using `--dry-run`.

```sh
ueagent connect MyGame.uproject --capability blueprint --asset /Game/Blueprints/BP_Player --no-install --no-register
```

Check the project, PID and provider. On 5.9 look for `blueprint` in `verified_capabilities` and the requested asset in each `graph.graphs[].refPath`. A graph listing confirms a read. For other engines and setup details see the [connection guide](Guides/MCP.md).

## Run a project test

Replace the example project path and `MyGame.Smoke` with your `.uproject` path and an existing test name or dot-separated group. Stop after `doctor` and check the engine path, `missing`, and `lfs.unresolved_assets`. If the engine is missing, add `--engine` to both `doctor` and `run` and pass the folder that contains `Engine/`. [Recover any Git LFS assets](Guides/ENVIRONMENT.md#git-lfs) before running the test.

Save your work and close the target editor before `run --native`. On macOS, close all Unreal Editor instances.

## Windows · PowerShell

```powershell
$project = 'D:\Projects\MyGame\MyGame.uproject'
ueagent doctor --project $project
ueagent run --native --project $project --test MyGame.Smoke
```

If you prefer `pip` in a dedicated virtual environment:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U ueagentdevkit
```

## macOS · zsh / Bash

```sh
project="/Volumes/ExternalSSD/MyGame/MyGame.uproject"
ueagent doctor --project "$project"
ueagent run --native --project "$project" --test MyGame.Smoke
```

If you prefer `pip` in a dedicated virtual environment:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U ueagentdevkit
```

## Check the test result {#check-result}

`ueagent run` prints the report directory on its first line. Check that `result.json` reports `PASS`. Replace `REPORT` with the path to the exported `Automation/index.json` and run:

```sh
ueagent check-report "REPORT" --test MyGame.Smoke
```

Use the same test name as in `run`. The CLI works independently. To install optional Skills, follow the [agent guide](Agent/GETTING_STARTED.md).

[First native test](Tutorials/FIRST_AUTOMATION.md) · [Replay player input](Reference/PROJECT_PROFILE.md#scenario)

## Troubleshooting {#troubleshooting}

For engine associations or a missing editor, use the [environment guide](Guides/ENVIRONMENT.md). For capture, use the [media guide](Guides/MEDIA.md). Check the [current matrix](Reference/COMPATIBILITY.md) before selecting a provider or graphics API.
