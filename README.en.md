# UEAgentDevKit

UEAgentDevKit is an Unreal Engine toolkit for working with coding agents. Connect to the editor, inspect and edit Blueprints, run native UE tests, and record gameplay with scripted inputs. Audit project caches and Git LFS from the same CLI.

[简体中文](README.md) · [Quick start](https://redtidev1918.github.io/UEAgentDevKit/en/QUICKSTART.html) · [Latest release](https://github.com/redtidev1918/UEAgentDevKit/releases/latest) · [PyPI](https://pypi.org/project/ueagentdevkit/) · [MIT](LICENSE)

## Install and connect to the editor

Use Windows x64, Python 3.11+, and an Unreal Engine installation that matches your project. Replace the sample path with your `.uproject` in PowerShell.

~~~powershell
pip install ueagentdevkit==0.4.0
ueagent setup
ueagent doctor --project .\MyGame.uproject --mcp
ueagent connect .\MyGame.uproject --capability blueprint --dry-run
ueagent connect .\MyGame.uproject --capability blueprint
~~~

You can also install with `uv tool install ueagentdevkit==0.4.0` or drop your project file onto the installed `Connect-UE.cmd` launcher. After connecting, reload your agent's MCP configuration and read back a known Blueprint node and its connections to confirm the target project.

`connect` routes by requested capability and can verify and install compatible open-source plugins. To enable plugins on first use, save and close the target editor before adding `--auto-enable` to the connect command. Request `--capability animgraph` for animation graphs. UMG setup varies by provider. Install closed-source plugins separately so the DevKit can detect and connect to them. [MCP installation and connection](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/MCP.html)

## v0.4.0 · Playtest, record, and compare

Keep the input sequence, state assertions, and capture settings in your project's Scenario JSON. One command connects to Monolith, starts PIE, replays inputs, and collects the recording and results. Before your first recording, run `pip install "ueagentdevkit[media]==0.4.0"` if you installed with pip, close the target editor, run `ueagent setup --capture-project .\MyGame.uproject`, and build the project's Editor target.

~~~powershell
ueagent scenario .\MyGame.uproject --profile .\playtest.json
ueagent media compare .\before.mp4 .\after.mp4 --seconds 1 2 3 --run .
~~~

Scenario writes assertion and capture results and an artifact manifest. Video comparison supports per-clip time offsets and produces side-by-side PNGs and an HTML index. [Scenario configuration](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/PROJECT_PROFILE.html#scenario) · [CLI reference](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/CLI.html)

## Other workflows

| Task | Command |
| --- | --- |
| Project diagnostics and MCP discovery | `ueagent doctor --mcp` |
| Native Automation tests and report verification | `ueagent run --native`, `ueagent check-report` |
| Runtime animation checks | `ueagent verify-animation` |
| Behavior comparison, timelines, and window diagnostics | `ueagent compare`, `ueagent timeline`, `ueagent windows` |
| Disk usage, rebuildable caches, and Git LFS audits | `ueagent hygiene audit`, `ueagent hygiene cache-review`, `ueagent hygiene lfs-audit` |

## Runtime evidence

IronVolley passed scripted Scenario input and movement assertions with capture at 23 FPS. The run produced a WAV file with a silent audio track. A separate animation fixture verified three Layered Blend weights, state transitions in both directions, and recovery after a Montage ended. [Support matrix and evidence](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/COMPATIBILITY.html)

[Agent Skills](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/GETTING_STARTED.html) · [Report an issue](https://github.com/redtidev1918/UEAgentDevKit/issues)
