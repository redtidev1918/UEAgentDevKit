# UEAgentDevKit

[![PyPI](https://img.shields.io/pypi/v/ueagentdevkit)](https://pypi.org/project/ueagentdevkit/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://pypi.org/project/ueagentdevkit/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20x64%20%7C%20macOS%20arm64-blue)](docs/en/Reference/COMPATIBILITY.md)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

[简体中文](README.md) · [Documentation](https://redtidev1918.github.io/UEAgentDevKit/en/) · [Quickstart](docs/en/QUICKSTART.md) · [Download](docs/en/download.md)

UEAgentDevKit is an open-source development toolkit for Unreal Engine, combining a CLI, MCP integrations, and Agent Skills on Windows and macOS. Developers and AI agents can use the same tools to connect to the editor, work with assets, run automated tests, verify gameplay, and manage projects.

## Features

- **Editor integration** — Read and edit Blueprints, AnimBPs, Niagara and UMG through compatible MCP plugins.
- **Automated testing and playtesting** — Run UE Automation tests, replay input in PIE, and check game state and multiplayer behavior.
- **Visual comparison and diagnostics** — Capture screenshots and audiovisual recordings, compare behavior before and after edits, and assist performance and rendering investigations.
- **Project management** — Discover engine installations, detect and recover Git LFS assets, check disk space, and manage build artifacts and backups.
- **Agent Skills** — Reusable workflows for UE development, editor connections, testing, and project maintenance, with a mature-solution-first approach before custom implementation.

## Demo

![Unreal Engine editor operations and automated playtesting](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

[Blueprint before/after comparison](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png) · [Test data](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json)

## Installation

Requires Python 3.11+, Windows x64 or an Apple Silicon Mac, and a local Unreal Engine project.

Install in an isolated environment with [uv](https://docs.astral.sh/uv/):

```sh
uv tool install ueagentdevkit
```

Alternatively, use `python -m pip install ueagentdevkit` in a Python virtual environment.

## Quickstart

### Read your viewport camera

On Windows with UE 5.8.4 or 5.9.0, open your level and start [Epic MCP with EditorToolset](docs/en/QUICKSTART.md#viewport). From the project directory, replace `MyGame.uproject` with your project file. This read skips plugin installation and client registration.

```sh
ueagent connect MyGame.uproject --capability editor --provider epic-mcp --no-install --no-register --verbose
```

Check `viewport.verified` for `true`. Move the camera in the level viewport and run the command again. The coordinates in `viewport.transform.location` should change.

**No MCP yet?** [Run a built-in UE 5.8 test](docs/en/Tutorials/FIRST_AUTOMATION.md) with the two-file sample. Check for `PASS` and inspect `Automation/index.json` in the run directory.

### Optional agent setup

The viewport and test examples work without installing Skills. To use the bundled Skills, substitute the directory your agent loads.

```sh
ueagent setup --skills-dir "<skills-directory>"
```

Reload your client to get started. For client-specific configuration, plugin setup and your first test, see the [Agent guide](docs/en/Agent/GETTING_STARTED.md) and [Quickstart](docs/en/QUICKSTART.md).

## Documentation

| | |
| --- | --- |
| [Editor integration](docs/en/Guides/MCP.md) | MCP plugins and asset operations |
| [Automation](docs/en/Tutorials/FIRST_AUTOMATION.md) | Run your first UE test |
| [Media and visual comparison](docs/en/Guides/MEDIA.md) | Capture, extract frames and compare; [continuous capture](docs/en/Guides/OFFSCREEN_CAPTURE.md) |
| [Project management](docs/en/Guides/HYGIENE.md) | Git pre-commit checks, LFS, storage and recovery |
| [CLI reference](docs/en/Reference/CLI.md) | Commands and arguments |

## Compatibility

| Requirement | Supported or tested configurations |
| --- | --- |
| Operating system | Windows x64, macOS arm64 (Apple Silicon) |
| Python | 3.11+ |
| Unreal Engine | Tested on Windows with UE 5.4.4, 5.8.4 and 5.9.0, and on macOS with UE 5.8.4 (feature coverage varies by version) |
| MCP plugins | Selected according to engine version, operating system, and plugin capabilities |

Audio and video capture on macOS remains experimental. Other UE versions and plugin combinations have not been comprehensively tested. See the [compatibility matrix](docs/en/Reference/COMPATIBILITY.md).

On Apple Silicon, the development branch recognizes completed Epic Launcher v2 installs. Run `ueagent doctor` to check execute permissions on the editor and ShaderCompileWorker. UE 5.9 editor and Blueprint reads are experimental. [Mac setup](docs/en/Guides/ENVIRONMENT.md#macos-apple-silicon)

**Win64 UE 5.9.0** · `ueagent connect PROJECT` reads the viewport through Epic MCP. Add `--capability blueprint --asset /Game/Folder/BP_Name` for graph readback. See [setup and diagnostics](docs/en/Guides/MCP.md#win64-ue-59-preview) and [runtime evidence](docs/en/Reference/WINDOWS_RUNTIME_REGRESSION.md).

## Contributing

Issues and pull requests are welcome. See the [contributing guide](CONTRIBUTING.md) and [issue tracker](https://github.com/redtidev1918/UEAgentDevKit/issues).

[MIT License](LICENSE) · [Third-party dependencies](THIRD_PARTY.md)
