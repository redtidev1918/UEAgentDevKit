# UEAgentDevKit

**An Unreal Engine development and verification toolkit for AI agents.**

[![PyPI](https://img.shields.io/pypi/v/ueagentdevkit?color=blue)](https://pypi.org/project/ueagentdevkit/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)](https://pypi.org/project/ueagentdevkit/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20x64%20%7C%20macOS%20arm64-0078D6)](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/COMPATIBILITY.html)
[![License](https://img.shields.io/badge/License-MIT-green)](https://github.com/redtidev1918/UEAgentDevKit/blob/main/LICENSE)
[![Docs](https://img.shields.io/badge/Docs-EN%20%7C%20中文-black)](https://redtidev1918.github.io/UEAgentDevKit/en/)

[简体中文](https://github.com/redtidev1918/UEAgentDevKit/blob/main/README.md) · [Documentation](https://redtidev1918.github.io/UEAgentDevKit/en/) · [Quickstart](https://redtidev1918.github.io/UEAgentDevKit/en/QUICKSTART.html) · [CLI Reference](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/CLI.html) · [Support Matrix](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/COMPATIBILITY.html) · [PyPI](https://pypi.org/project/ueagentdevkit/)

Use UEAgentDevKit to identify an Unreal project, run its Automation tests, and replay player input in Play In Editor (PIE). Connect an Unreal Editor MCP provider to edit assets, then use reports and recordings to check the result.

![A live Unreal Editor capture and a comparison of the same movement input before and after a Blueprint edit](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

In the same test map, replaying the same `W` input moved the pawn 0 m before the Blueprint edit and 16 m afterward.

[comparison image](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png) · [run data](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json).

## Quickstart

Windows x64 and macOS Apple Silicon both use Python 3.11+. Replace the project path and test name with values from a project that opens locally. Check the `doctor` output and close the editor before running native Automation. On macOS, close all Unreal Editor instances.

### Windows · PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install ueagentdevkit==0.11.0
ueagent doctor --project .\MyGame.uproject
ueagent setup --skills-dir "$env:USERPROFILE\.codex\skills"
ueagent run --native --project .\MyGame.uproject --test MyGame.Smoke
```

### macOS · zsh / Bash

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install ueagentdevkit==0.11.0
ueagent doctor --project ./MyGame.uproject
ueagent setup --skills-dir "$HOME/.codex/skills"
ueagent run --native --project ./MyGame.uproject --test MyGame.Smoke
```

For v0.11.0, selected workflows passed real UE 5.8.4 tests on Apple Silicon. Capture on macOS is experimental. Windows passed CI for this release. The compatibility matrix lists historical Windows results and engine and provider coverage.

[First session](docs/en/QUICKSTART.md) · [Git LFS checks and recovery](docs/en/Guides/ENVIRONMENT.md#git-lfs) · [Compatibility and runtime evidence](docs/en/Reference/COMPATIBILITY.md)

## Commands by task

| Task | Command | Guide |
| --- | --- | --- |
| Understand & edit assets | `ueagent connect` | [Editor Connection](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/MCP.html) |
| Native tests & playtesting | `ueagent run --native`<br>`ueagent scenario` | [First Native Test](https://redtidev1918.github.io/UEAgentDevKit/en/Tutorials/FIRST_AUTOMATION.html) · [Scenario Format](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/PROJECT_PROFILE.html#scenario) |
| Diagnose & compare | `ueagent media compare-video`<br>`ueagent timeline` | [Diagnostics](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/DIAGNOSTICS.html) · [Media](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/MEDIA.html) |
| Hygiene & handoff | `ueagent hygiene preflight`<br>`ueagent hygiene audit` | [Project Hygiene](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/HYGIENE.html) |

## Agent Skills

`ueagent setup --skills-dir <dir>` installs four Skills for the development workflow, editor connections, test evidence, and project hygiene.

[Agent guide](docs/en/Agent/GETTING_STARTED.md) · [Verification modes](docs/en/Agent/VERIFICATION.md) · [Architecture](docs/en/Architecture/OVERVIEW.md) · [Third-party notices](THIRD_PARTY.md)

## Community & License

[Documentation](https://redtidev1918.github.io/UEAgentDevKit/en/) · [Contributing](https://github.com/redtidev1918/UEAgentDevKit/blob/main/CONTRIBUTING.md) · [Issues](https://github.com/redtidev1918/UEAgentDevKit/issues) · [Latest Release](https://github.com/redtidev1918/UEAgentDevKit/releases/latest) · [MIT License](https://github.com/redtidev1918/UEAgentDevKit/blob/main/LICENSE)
