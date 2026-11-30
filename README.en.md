# UEAgentDevKit

UEAgentDevKit is an Unreal Engine toolkit for working with coding agents. Connect to the editor, inspect and edit Blueprints, run native UE tests, and record gameplay with scripted inputs. Audit project caches and Git LFS from the same CLI.

[简体中文](README.md) · [Quick start](https://redtidev1918.github.io/UEAgentDevKit/en/QUICKSTART.html) · [Latest release](https://github.com/redtidev1918/UEAgentDevKit/releases/latest) · [PyPI](https://pypi.org/project/ueagentdevkit/) · [MIT](LICENSE)

## Install and connect to the editor

Use Windows x64, Python 3.11+, and an Unreal Engine installation that matches your project. Replace the sample path with your `.uproject` in PowerShell.

~~~powershell
pip install ueagentdevkit
ueagent setup
ueagent doctor --project .\MyGame.uproject --mcp
ueagent connect .\MyGame.uproject --capability blueprint --dry-run
ueagent connect .\MyGame.uproject --capability blueprint
~~~

You can also install with `uv tool install ueagentdevkit` or drop your project file onto the installed `Connect-UE.cmd` launcher. After connecting, reload your agent's MCP configuration and read back a known Blueprint node and its connections to confirm the target project.

`connect` routes by requested capability and can verify and install compatible open-source plugins. To enable plugins on first use, save and close the target editor before adding `--auto-enable` to the connect command. Request `--capability animgraph` for animation graphs. UMG setup varies by provider. Install closed-source plugins separately so the DevKit can detect and connect to them. [MCP installation and connection](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/MCP.html)

## Playtest, record, and compare

Routine work defaults to **Development** mode: run only the incremental build (or `--skip-build` when source is unchanged), targeted tests, and fast PIE checks. Enable video/audio recording, per-frame checks, and A/B comparisons only for defect diagnosis or milestone release.

Keep the input sequence, state assertions, and capture settings in your project's Scenario JSON. Input playback, assertions, video capture, audio capture, and evidence export are decoupled via `--no-record`, `--no-video`, `--no-audio`, `--no-assertions`, and `--no-evidence`, and `--endpoint` reuses an existing verified editor connection. Video recording requires `ueagentdevkit[media]`; before your first recording, close the target editor, run `ueagent setup --capture-project .\MyGame.uproject`, and build the Editor target.

~~~powershell
ueagent scenario .\MyGame.uproject --profile .\playtest.json --no-record --no-evidence
ueagent scenario .\MyGame.uproject --profile .\playtest.json
ueagent media compare .\before.mp4 .\after.mp4 --seconds 1 2 3 --run .
ueagent media check-frames .\events.jsonl --first 120 --last 179 --fixed-fps 60
~~~

CLI commands print concise summaries by default while keeping full logs and JSON on disk (or pass `--verbose`). [Modes and verification](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/VERIFICATION.html) · [Scenario configuration](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/PROJECT_PROFILE.html#scenario) · [CLI reference](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/CLI.html)

## Other workflows

| Task | Command |
| --- | --- |
| Project diagnostics and MCP discovery | `ueagent doctor --mcp` |
| Native Automation tests and report verification | `ueagent run --native`, `ueagent check-report` |
| Runtime animation checks | `ueagent verify-animation` |
| Behavior comparison, timelines, and window diagnostics | `ueagent compare`, `ueagent timeline`, `ueagent windows` |
| Disk usage, rebuildable caches, and Git LFS audits | `ueagent hygiene audit`, `ueagent hygiene cache-review`, `ueagent hygiene lfs-audit` |

[Support matrix](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/COMPATIBILITY.html) · [Agent Skills](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/GETTING_STARTED.html) · [Report an issue](https://github.com/redtidev1918/UEAgentDevKit/issues)
