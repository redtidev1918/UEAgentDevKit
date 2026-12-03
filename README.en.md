# UEAgentDevKit

UEAgentDevKit connects AI agents to Unreal Editor. Start by reading a Blueprint, then run native UE tests or use your project's inputs and assertions to replay, record, and compare gameplay.

[简体中文](README.md) · [Quick start](https://redtidev1918.github.io/UEAgentDevKit/en/QUICKSTART.html) · [Latest release](https://github.com/redtidev1918/UEAgentDevKit/releases/latest) · [PyPI](https://pypi.org/project/ueagentdevkit/) · [MIT](LICENSE)

## Get started

You'll need Windows x64, Python 3.11+, and the Unreal Engine version your project uses. Open PowerShell and replace the example path with the full path to your `.uproject` file.

~~~powershell
python -m pip install ueagentdevkit
$project = 'D:\Projects\MyGame\MyGame.uproject'
ueagent setup
ueagent connect $project --capability blueprint --dry-run
~~~

The last command previews the Blueprint connection. Follow the [quick start](https://redtidev1918.github.io/UEAgentDevKit/en/QUICKSTART.html#read-blueprint) to connect and have your agent read an event and its wiring from an existing Blueprint. You can also install with `uv tool install ueagentdevkit`.

## What to try next

| What you want to do | Where to start |
| --- | --- |
| Read and edit Blueprints, Animation Blueprints, or UMG widgets | `ueagent connect` · [Editor connection guide](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/MCP.html) |
| Run a built-in Unreal test | `ueagent run --native` · [First native test](https://redtidev1918.github.io/UEAgentDevKit/en/Tutorials/FIRST_AUTOMATION.html) |
| Replay a set of inputs and check game state | `ueagent scenario` · [Scenario configuration](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/PROJECT_PROFILE.html#scenario) |
| Record a playtest and compare two versions side by side | `ueagent media compare` · [Media commands](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/CLI.html#ueagent-media-compare-help) |
| Check the engine, build tools, and MCP connections | `ueagent doctor --mcp` · [Troubleshooting](https://redtidev1918.github.io/UEAgentDevKit/en/QUICKSTART.html#troubleshooting) |
| Check disk use and Git LFS | `ueagent hygiene` · [Project hygiene](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/HYGIENE.html) |

Agent Skills cover the development workflow, editor connections, verification, and project hygiene. [Install Agent Skills](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/GETTING_STARTED.html)

[Support matrix](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/COMPATIBILITY.html) · [CLI reference](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/CLI.html) · [Report an issue](https://github.com/redtidev1918/UEAgentDevKit/issues)
