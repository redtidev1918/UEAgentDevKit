# UEAgentDevKit

Tools for Unreal Engine developers working with AI agents. Diagnose projects, discover MCP services, run native Automation tests, manage caches, and audit Git LFS. Connect an agent to the editor to edit Blueprints, drive scripted playtests, and record gameplay.

[简体中文](README.md) · [Docs](https://redtidev1918.github.io/UEAgentDevKit/en/) · [PyPI](https://pypi.org/project/ueagentdevkit/) · [Latest release](https://github.com/redtidev1918/UEAgentDevKit/releases/latest)

## Install and diagnose a project

Requires Windows x64, Python 3.11+, and an Unreal Engine installation that matches your project.

```powershell
pip install ueagentdevkit
ueagent doctor --project .\MyGame.uproject --mcp
```

You can also use `uv tool install ueagentdevkit`. Replace the sample path with your `.uproject`. The report includes the engine, build environment, MCP plugins, and listening services.

## Connect to the editor

```powershell
ueagent setup
ueagent connect .\MyGame.uproject --dry-run
ueagent connect .\MyGame.uproject
```

Replace the sample path with your `.uproject`. Use `--dry-run` to preview provider routing. After connecting, reload the agent's MCP configuration and ask it to read a known Blueprint event and the next node connected to it. You can also drop the project file onto the installed `Connect-UE.cmd` launcher or double-click it to choose a project.

Blueprint, Animation Blueprint, and UMG operations depend on the installed MCP provider. See the [provider guide](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/MCP.html) for setup, UMG registration, and plugin activation. See [Quick start](https://redtidev1918.github.io/UEAgentDevKit/en/QUICKSTART.html) for pip installation and upgrades.

## Common workflows

| Task | Entry point |
| --- | --- |
| Editor automation | Use `connect` to attach a provider, then have your agent read, edit, compile, and save Blueprints. Connect to the appropriate provider for AnimGraph or UMG. |
| Project diagnostics and MCP discovery | Use `doctor` to inspect the engine and build environment. Add `--mcp` to list plugins and listening services, or use `--mcp-url` to probe a specific local endpoint. |
| Native Automation tests | Use `run --native` to run a named UE Automation test and `check-report` to verify its report. |
| Reproduce gameplay | Use `pie` to drive scenario input and check game state. Use `compare` to measure behavior before and after a change with the same input. |
| Playtest and capture | Use `scenario` to start PIE, replay project-defined inputs and assertions, and collect the recording and report. Use `media` for OBS and local recordings and `timeline` to align events with screenshots. |
| Cache management and Git LFS audits | Use `hygiene audit` to inspect disk usage, `hygiene cache-review` to find rebuildable caches, and `hygiene lfs-audit` to audit LFS pointers and objects. |

Install `ueagentdevkit[media,windows]` for recording and window diagnostics. [CLI reference](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/CLI.html) · [Behavior verification](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/VERIFICATION.html) · [Agent Skills](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/GETTING_STARTED.html)

Use `ueagent connect` to install supported open-source MCP providers and verify a requested capability. Use `ueagent media compare` for side-by-side frames from two clips at matching timestamps.

## Compatibility

**Windows x64 · Python 3.11+ · MIT** · [Support matrix](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/COMPATIBILITY.html) · [License](LICENSE)

Report problems or share suggestions through [GitHub Issues](https://github.com/redtidev1918/UEAgentDevKit/issues).
