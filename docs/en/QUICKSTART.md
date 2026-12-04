# Quick start

Start by reading a Blueprint. After that, run a [native test](Tutorials/FIRST_AUTOMATION.md), [replay project inputs](Reference/PROJECT_PROFILE.md#scenario), or [inspect an actual run](Guides/DIAGNOSTICS.md). Check [runtime acceptance and permissions](Reference/COMPATIBILITY.md) before choosing external capture or ETW.

You'll need Windows x64, Python 3.11+, and a project that already opens in Unreal Editor on this computer. In three steps, you'll have an agent read an existing Blueprint without editing it.

## 1. Install the CLI

Run both lines in PowerShell. The second line should show a list of commands.

~~~powershell
python -m pip install ueagentdevkit
ueagent --help
~~~

If you already use uv, you can install with `uv tool install ueagentdevkit`. If PowerShell still can't find `ueagent` after installing with uv, run `uv tool update-shell` and open a new window. If you installed with pip and the command is missing, use a dedicated virtual environment.

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install ueagentdevkit
.\.venv\Scripts\ueagent.exe --help
~~~

With a virtual environment, stay in the same directory and replace `ueagent` in the examples below with `.\.venv\Scripts\ueagent.exe`.

## 2. Choose a project and preview the connection

Set `$project` to the full path to your `.uproject` file. Keep the quotes and use the same PowerShell window for the rest of the steps.

~~~powershell
$project = 'D:\Projects\MyGame\MyGame.uproject'
ueagent doctor --project $project --mcp
ueagent setup
ueagent connect $project --capability blueprint --dry-run
~~~

Check that `project` and `engine` point to the expected locations and look for anything listed under `missing`. MCP is how the agent calls editor tools. In the preview, `roles.blueprint` shows the candidate provider and its status. The preview has yet to read a Blueprint.

## 3. Connect and read a Blueprint {#read-blueprint}

Pick a Blueprint with at least one connection in its Event Graph and note its package path in the UE Content Browser. For example, `BP_Player` in the project's `Blueprints` folder has the path `/Game/Blueprints/BP_Player`. Substitute the asset you picked.

You can also right-click the Blueprint and choose **Copy Reference**. If the reference contains `/Game/Blueprints/BP_Player.BP_Player`, use the part that starts with `/Game` and ends before the dot.

~~~powershell
$asset = '/Game/Blueprints/BP_Player'
ueagent connect $project --capability blueprint --asset $asset
~~~

Save and close the editor for this project before installing or enabling a plugin. The tool can install compatible open-source plugins. If an installed plugin shows `disabled`, append `--auto-enable` to the connection command. For separately installed plugins, Animation Blueprints, or UMG, see the [editor connection guide](./Guides/MCP.md). You can also drop a `.uproject` onto the installed `Connect-UE.cmd` launcher.

`roles.blueprint.state` should show `verified` when the CLI has read the selected asset. Reload the MCP configuration in your agent client, then send it this prompt with your own Blueprint path.

> Read the Event Graph in `/Game/Blueprints/BP_Player`. List its events and tell me which node one of those events connects to. Keep the asset read-only.

Compare the answer with the graph in Unreal Editor. The CLI registers Codex by default. For another client, use the available connection described in the [provider guide](./Guides/MCP.md).

On UE 5.8.4, use `ueagent connect $project --capability niagara --no-install` to verify the native Niagara toolset and read its template. Pass `--asset /Game/FX/NS_Example` to read your own system. [Niagara editing exercise](./Guides/MCP.md#edit-a-niagara-system-with-epics-toolset)

## Troubleshooting {#troubleshooting}

| What you see | What to check |
| --- | --- |
| PowerShell can't find `ueagent` | Open a new PowerShell window. With pip, you can use the full virtual-environment command from step 1. |
| The project or engine isn't found | Check that `Test-Path $project` returns `True`, then check `engine` and `missing` in the diagnostic output. |
| `unavailable` or `transport-only` | Check the state under `roles.blueprint` and add `--verbose` for the full connection report. Check the plugin, version, and endpoint in the [provider guide](./Guides/MCP.md). |
| The CLI can read the Blueprint, but the agent has no tools | Reload or restart the agent client and check that it loaded the registered MCP connection. |

## Next steps

- [Run your first native test](./Tutorials/FIRST_AUTOMATION.md) and check the `PASS` result against the Automation report.
- [Configure a playtest Scenario](./Reference/PROJECT_PROFILE.md#scenario). A Scenario is a project JSON file that lists inputs and state checks. Try a configured scenario with `ueagent scenario $project --profile .\playtest.json --no-record --no-evidence` and open `result.json` in the run directory. For video, follow the same guide to install the media extra and prepare the capture plugin.
- [Compare two recordings](./Reference/CLI.md#ueagent-media-compare-help) to view frames from matching timestamps side by side.

Upgrade with `python -m pip install -U ueagentdevkit`. If you installed with uv, use `uv tool upgrade ueagentdevkit`.
