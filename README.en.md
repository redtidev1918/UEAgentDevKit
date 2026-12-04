# UEAgentDevKit

UEAgentDevKit helps AI agents develop and verify changes in a running Unreal project. It identifies the editor that owns the project, replays the game's inputs and keeps assertions, footage and build records together for the next developer.

Start with the Blueprint readback below. For a hitch, rendering defect or replication mismatch, follow the Insights comparison, RenderDoc D3D12 capture or packaged Gauntlet workflow. OBS Game Capture recorded a five-second packaged game clip. The support matrix records the remaining WGC permission limit. [Diagnostics](docs/en/Guides/DIAGNOSTICS.md) · [Runtime acceptance](docs/en/Reference/COMPATIBILITY.md)

[简体中文](README.md) · [Quick start](https://redtidev1918.github.io/UEAgentDevKit/en/QUICKSTART.html) · [Latest release](https://github.com/redtidev1918/UEAgentDevKit/releases/latest) · [PyPI](https://pypi.org/project/ueagentdevkit/) · [MIT](LICENSE)

![18-second Unreal demo showing a Blueprint before-and-after comparison and a live editor capture](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

## Get started

You'll need Windows x64, Python 3.11+, and the Unreal Engine version your project uses. Open PowerShell and replace the example path with the full path to your `.uproject` file.

~~~powershell
python -m pip install ueagentdevkit
$project = 'D:\Projects\MyGame\MyGame.uproject'
ueagent setup
ueagent connect $project --capability blueprint --dry-run
~~~

The last command previews the Blueprint connection. Follow the [quick start](https://redtidev1918.github.io/UEAgentDevKit/en/QUICKSTART.html#read-blueprint) to connect and have your agent read an event and its wiring from an existing Blueprint. You can also install with `uv tool install ueagentdevkit`.

On UE 5.8.4, `--capability niagara` attaches to Epic Niagara Toolsets and reads a real system and its emitters. [Niagara editing exercise](docs/en/Guides/MCP.md#edit-a-niagara-system-with-epics-toolset)

## Edit, replay, compare

Same test map, same W input. The character moved **0 m** before the Blueprint edit and **16 m** afterward. [Run data](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json)

![Side-by-side gameplay frames from Unreal Editor, with 0 m of movement before the edit and 16 m afterward](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png)

```mermaid
flowchart LR
    A["Agent"] -->|"Connect"| B["Unreal Editor · MCP"]
    B -->|"Save edit"| C["Replay the same input"]
    C --> D["Check assertions · Compare captures"]
```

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
