# UEAgentDevKit

Unreal Engine tools for development, testing, and project maintenance.

[Docs](https://redtidev1918.github.io/UEAgentDevKit/en/) · [PyPI](https://pypi.org/project/ueagentdevkit/) · [Downloads](https://github.com/redtidev1918/UEAgentDevKit/releases) · [简体中文](README.md)

## Install

```powershell
uv tool install ueagentdevkit
```

You can also run `pip install ueagentdevkit` in a Python virtual environment.

## Usage

```powershell
ueagent doctor --project .\MyGame.uproject
ueagent run --native --project .\MyGame.uproject --test MyGame.Smoke
ueagent hygiene audit .
```

Replace the project path and test name with your own. [Quick start](https://redtidev1918.github.io/UEAgentDevKit/en/QUICKSTART.html)

## Features

- Inspect Unreal projects, engines, and toolchains
- Run native Automation tests and check reports
- Diagnose `.uproject` file associations and probe local MCP services
- Check disk budgets, caches, and Git LFS
- [Install Skills for your agent](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/GETTING_STARTED.html)

On the v0.3.0 feature parity branch, run `uv run ueagent setup`, then drop the project onto `Connect-UE.cmd` or run `uv run ueagent connect MyGame.uproject`. Install the editor plugins needed for your Blueprint, AnimGraph and UMG work. [Acceptance matrix](docs/en/Reference/COMPATIBILITY.md)

## Compatibility

**Windows x64 · Python 3.11+ · MIT**

The public preview was tested on one workstation running UE 5.8.4. Other engine versions and independent UE workstations are still unverified. [Support matrix](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/COMPATIBILITY.html) · [MIT license](LICENSE)
