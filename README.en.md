# UEAgentDevKit

Connect Codex and other agents to Unreal Editor on Windows to edit Blueprints, run tests, and capture gameplay for review. The CLI also runs native tests and checks project storage on its own.

[简体中文](README.md) · [Docs](https://redtidev1918.github.io/UEAgentDevKit/en/) · [PyPI](https://pypi.org/project/ueagentdevkit/) · [Latest release](https://github.com/redtidev1918/UEAgentDevKit/releases/latest)

## Install and connect to a project

Requires Windows x64, Python 3.11+, and an Unreal Engine installation that matches your project.

```powershell
uv tool install ueagentdevkit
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
| Diagnostics and native tests | Use `doctor` to inspect the engine and build environment, `run --native` to run a named Automation test, and `check-report` to verify a report. |
| Reproduce gameplay | Use `pie` to drive scenario input and check game state. Use `compare` to measure behavior before and after a change with the same input. |
| Capture and analyze | With the media extra installed, use `record` to capture the PIE viewport and audio, or `media` to work with a configured OBS scene and local recordings. Use `timeline` to align events and screenshots. |
| Maintain a project | Use `hygiene` to check disk budgets, caches, and Git LFS and to archive and restore experiment artifacts. |

Install `ueagentdevkit[media,windows]` for recording and window diagnostics. [CLI reference](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/CLI.html) · [Behavior verification](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/VERIFICATION.html) · [Agent Skills](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/GETTING_STARTED.html)

## Compatibility

**Windows x64 · Python 3.11+ · MIT** · [Support matrix](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/COMPATIBILITY.html) · [License](LICENSE)
