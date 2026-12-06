# UEAgentDevKit

**Give AI coding agents a way to develop, test, and verify games in real Unreal Engine projects.**

[![PyPI](https://img.shields.io/pypi/v/ueagentdevkit)](https://pypi.org/project/ueagentdevkit/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://pypi.org/project/ueagentdevkit/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20x64%20%7C%20macOS%20arm64-blue)](docs/en/Reference/COMPATIBILITY.md)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

[简体中文](README.md) · [Documentation](https://redtidev1918.github.io/UEAgentDevKit/en/) · [Quickstart](docs/en/QUICKSTART.md) · [Download](docs/en/download.md)

UEAgentDevKit is an open-source CLI and collection of Agent Skills for Unreal Engine development. It helps AI coding agents such as Codex go beyond editing code: connect to the editor, run tests, replay player input, and check whether changes actually work in-game.

![Live Unreal Editor capture comparing movement before and after a Blueprint edit](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

Same map, same W key input: 0 m of movement before the Blueprint edit, 16 m afterward. [Comparison image](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png) · [Run data](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json)

## Features

- **Editor integration** — Read and edit Blueprints, AnimBPs, Niagara and UMG through compatible MCP plugins.
- **Automated testing and playtesting** — Run UE Automation tests, replay input in PIE, and check game state and multiplayer behavior.
- **Visual comparison and diagnostics** — Capture screenshots and audiovisual recordings, compare behavior before and after edits, and assist performance and rendering investigations.
- **Project management** — Discover engine installations, detect and recover Git LFS assets, check disk space, and manage build artifacts and backups.
- **Agent Skills** — Reusable workflows for UE development, editor connections, testing, and project maintenance.

## Installation

Requires Python 3.11+, Windows x64 or an Apple Silicon Mac, and a local Unreal Engine project.

Install in an isolated environment with [uv](https://docs.astral.sh/uv/):

```sh
uv tool install ueagentdevkit
```

Alternatively, use `python -m pip install ueagentdevkit` in a Python virtual environment.

## Quickstart

From your game project directory, replacing the project filename as needed:

```sh
ueagent doctor --project MyGame.uproject
ueagent connect MyGame.uproject --capability blueprint --dry-run
```

Using Codex? Install the bundled Skills:

**macOS (zsh / Bash)**

```sh
ueagent setup --skills-dir "$HOME/.codex/skills"
```

**Windows (PowerShell)**

```powershell
ueagent setup --skills-dir "$env:USERPROFILE\.codex\skills"
```

Reload your agent client and ask it to inspect the project and select the appropriate development and verification workflow. For other clients, plugin setup and your first test, see the [Quickstart](docs/en/QUICKSTART.md) and [Agent guide](docs/en/Agent/GETTING_STARTED.md).

## Documentation

| | |
| --- | --- |
| [Editor integration](docs/en/Guides/MCP.md) | MCP plugins and asset operations |
| [Automation](docs/en/Tutorials/FIRST_AUTOMATION.md) | Run your first UE test |
| [Media and visual comparison](docs/en/Guides/MEDIA.md) | Capture, extract frames and compare |
| [Project management](docs/en/Guides/HYGIENE.md) | Git LFS, storage and recovery |
| [CLI reference](docs/en/Reference/CLI.md) | Commands and arguments |

## Compatibility

Supports Windows x64 and Apple Silicon macOS. Selected Mac workflows were verified on UE 5.8.4; media capture remains experimental. Windows passed CI for this release, with real-engine evidence from earlier runs. Editor operations depend on the installed MCP plugin and engine version. See the [compatibility matrix](docs/en/Reference/COMPATIBILITY.md).

## Contributing

Issues and pull requests are welcome. See the [contributing guide](CONTRIBUTING.md) and [issue tracker](https://github.com/redtidev1918/UEAgentDevKit/issues).

[MIT License](LICENSE) · [Third-party dependencies](THIRD_PARTY.md)
