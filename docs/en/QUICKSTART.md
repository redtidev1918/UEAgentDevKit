# First session

Use Python 3.11+ and an Unreal project that opens locally. Windows C++ targets need matching Visual Studio and Windows SDK versions. On Apple Silicon, use arm64 Python, UE for Mac, and a matching Xcode and Metal Toolchain.

## Windows · PowerShell

```powershell
$project = 'D:\Projects\MyGame\MyGame.uproject'
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install ueagentdevkit==0.11.0
ueagent doctor --project $project
ueagent setup --skills-dir "$env:USERPROFILE\.codex\skills"
ueagent run --native --project $project --test MyGame.Smoke
```

## macOS · zsh / Bash

```sh
project="/Volumes/ExternalSSD/MyGame/MyGame.uproject"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install ueagentdevkit==0.11.0
ueagent doctor --project "$project"
ueagent setup --skills-dir "$HOME/.codex/skills"
ueagent run --native --project "$project" --test MyGame.Smoke
```

Replace the project path and exact test name. Run through `doctor` first and review the engine path, `missing`, and `lfs.unresolved_assets`. If engine discovery fails, pass `--engine` with the directory containing `Engine/` to both `doctor` and `run`. Resolve any reported asset pointers with [Git LFS recovery](Guides/ENVIRONMENT.md#git-lfs).

Save and close the editor before running the test. macOS requires all Unreal Editor instances to be closed. The first output line gives the report directory. Check `result.json` for `PASS`, then run `ueagent check-report REPORT --test MyGame.Smoke` with `REPORT` set to the exported `Automation/index.json` path. Set the Skills directory for your client and reload the client after installation.

| Your first task | Action and success condition |
| --- | --- |
| Understand a gameplay change | Find the class or asset selected by the map and inspect its real consumer. [Agent guide](Agent/GETTING_STARTED.md) |
| Verify C++ behavior | Run `ueagent run --native --project $project --test MyGame.Smoke` using an existing exact test name. Check the named test in the resulting report. [First native test](Tutorials/FIRST_AUTOMATION.md) |
| Read an editor asset | Preview the provider, connect and verify a specific property as shown below. |
| Replay user input | Select a game-owned Scenario and check its assertions. [Scenario format](Reference/PROJECT_PROFILE.md#scenario) |

## Read an existing Blueprint {#read-blueprint}

~~~powershell
ueagent connect $project --capability blueprint --dry-run
ueagent connect $project --capability blueprint --no-install --asset /Game/Blueprints/BP_Player
~~~

On macOS, use the same commands with `"$project"` quoted.

Replace the asset with a Blueprint that exists in the project. Check project identity, editor PID, provider and readback. If the preview finds no matching provider, follow the [editor setup guide](Guides/MCP.md). A dry run alone establishes the proposed route.

## Troubleshooting {#troubleshooting}

For engine associations or a missing editor, use the [environment guide](Guides/ENVIRONMENT.md). For capture, use the [media guide](Guides/MEDIA.md). Check the [current matrix](Reference/COMPATIBILITY.md) before selecting a provider or graphics API.
