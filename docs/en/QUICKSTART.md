# First session

> **Trying Win64 UE 5.9.0?** Use a checkout containing [#60](https://github.com/redtidev1918/UEAgentDevKit/pull/60) and follow the [TestHost guide](Guides/MCP.md#win64-ue-59-preview). The regular installation and connection steps below use the existing routes.

Use Python 3.11+ and an Unreal project that opens locally. Windows C++ targets need matching Visual Studio and Windows SDK versions. On Apple Silicon, use arm64 Python, UE for Mac, and a matching Xcode and Metal Toolchain.

If your project does not have an Automation test yet, start with the sample in [Your first native test](Tutorials/FIRST_AUTOMATION.md).

Replace the example project path and `MyGame.Smoke` with your `.uproject` path and an existing test name or dot-separated group. Stop after `doctor` and check the engine path, `missing`, and `lfs.unresolved_assets`. If the engine is missing, add `--engine` to both `doctor` and `run` and pass the folder that contains `Engine/`. [Recover any Git LFS assets](Guides/ENVIRONMENT.md#git-lfs) before running the test.

Save your work and close the target editor before `run --native`. On macOS, close all Unreal Editor instances.

## Recommended installation (uv)

On both Windows and macOS, installing in an isolated environment with [uv](https://docs.astral.sh/uv/) is recommended so you do not have to manage a virtual environment inside your game project:

```sh
uv tool install ueagentdevkit
```

## Windows · PowerShell

```powershell
$project = 'D:\Projects\MyGame\MyGame.uproject'
ueagent doctor --project $project
ueagent setup --skills-dir "$env:USERPROFILE\.codex\skills"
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
ueagent setup --skills-dir "$HOME/.codex/skills"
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

Use the same test name as in `run`. If you installed Skills into your client’s Skills directory, reload that client.

[First native test](Tutorials/FIRST_AUTOMATION.md) · [Replay player input](Reference/PROJECT_PROFILE.md#scenario) · [Agent guide](Agent/GETTING_STARTED.md)

## Read an existing Blueprint {#read-blueprint}

Open the project in Unreal Editor first. Replace the asset path with an existing Blueprint.

~~~powershell
ueagent connect $project --capability blueprint --dry-run
ueagent connect $project --capability blueprint --no-install --asset /Game/Blueprints/BP_Player
~~~

Use the same commands on macOS, using `"$project"`.

`--dry-run` shows which provider would handle the request. After connecting, verify the project, editor PID, provider, and a Blueprint property in the readback. If the preview finds no provider, see the [editor connection guide](Guides/MCP.md).

## Troubleshooting {#troubleshooting}

For engine associations or a missing editor, use the [environment guide](Guides/ENVIRONMENT.md). For capture, use the [media guide](Guides/MEDIA.md). Check the [current matrix](Reference/COMPATIBILITY.md) before selecting a provider or graphics API.
