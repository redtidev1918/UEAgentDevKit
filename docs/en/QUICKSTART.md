# First session

Start with a Windows x64 machine, Python 3.11+ and a project that already opens in its Unreal Editor version. A C++ target needs its matching compiler and Windows SDK. You can inspect the project before opening the editor.

~~~powershell
python -m pip install ueagentdevkit
$project = 'D:\Projects\MyGame\MyGame.uproject'
ueagent doctor --project $project
~~~

Check the returned project and engine paths and any missing dependencies. If you use uv, `uv tool install ueagentdevkit` provides an isolated CLI. Use `Get-Command ueagent -All` when multiple installations exist.

## Give the agent its tools

~~~powershell
ueagent setup --skills-dir "$env:USERPROFILE\.codex\skills"
~~~

Reload the agent client. Choose the next step by what you need to observe.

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

Replace the asset with a Blueprint that exists in the project. Check project identity, editor PID, provider and readback. If the preview finds no matching provider, follow the [editor setup guide](Guides/MCP.md). A dry run alone establishes the proposed route.

## Troubleshooting {#troubleshooting}

For engine associations or a missing editor, use the [environment guide](Guides/ENVIRONMENT.md). For capture, use the [media guide](Guides/MEDIA.md). Check the [current matrix](Reference/COMPATIBILITY.md) before selecting a provider or graphics API.
