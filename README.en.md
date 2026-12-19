# UEAgentDevKit

[![PyPI](https://img.shields.io/pypi/v/ueagentdevkit)](https://pypi.org/project/ueagentdevkit/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://pypi.org/project/ueagentdevkit/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20x64%20%7C%20macOS%20arm64-blue)](docs/en/Reference/COMPATIBILITY.md)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

[简体中文](README.md) · [Documentation](https://redtidev1918.github.io/UEAgentDevKit/en/) · [Quickstart](docs/en/QUICKSTART.md) · [Compatibility](docs/en/Reference/COMPATIBILITY.md) · [Download](docs/en/download.md)

Let AI agents and automation scripts operate Unreal Engine, test games, and verify changes.

Connect to Unreal Editor from the command line, run native automation tests, replay player input, capture gameplay visuals, and generate verifiable test reports. Works standalone or alongside AI coding tools such as Codex and Claude Code.

## See what it can do

After editing a Blueprint, how do you verify gameplay behavior actually changed? Replay the exact same player input (`W` held for 0.7 s) on the same test map and compare character displacement before and after the change (`0 m` `FAIL` before → `16 m` `PASS` after; measured on UE 5.8.4 · Windows x64):

![Same W input before and after a Blueprint edit on the test map](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png)

[View full verification steps](docs/en/Agent/VERIFICATION.md#reproduce-blueprint) · [Inspect raw test report](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json) · [Editor and playtest GIF](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

## Capabilities

- **Automated testing & report verification (no MCP needed)** — Discover local engines and projects, run native UE Automation tests, and independently verify exported JSON reports.
- **Editor connection & asset operations (requires compatible MCP)** — Connect to the exact Unreal Editor owning your project via Epic MCP or compatible providers to inspect and edit Blueprints, AnimGraphs, Niagara, and UMG.
- **Gameplay replay & visual comparison** — Replay project-owned inputs with assertions in PIE, record video/audio, and compare frames side by side.
- **Project hygiene & diagnostics** — Audit and recover Git LFS assets, preflight disk space, manage staged builds and backups, and integrate clangd, Unreal Insights, RenderDoc, and Gauntlet.
- **Agent Skills** — Reusable workflows for Codex, Claude Code, and other AI coding agents covering development, editor connections, verification, and project hygiene.

## Installation

Use Python 3.11+ and [uv](https://docs.astral.sh/uv/) on Windows x64 or an Apple Silicon Mac. Run just the first line for the standalone CLI. The second installs four Agent Skills for your account and creates local notes if missing.

```sh
uv tool install ueagentdevkit
ueagent setup --global
```

You can also run `python -m pip install ueagentdevkit` in a Python virtual environment. Installing the package leaves agent settings untouched.

Clients that support `~/.agents/skills` can use these Skills across projects without changes to game files. Each client decides when to load them. To guide UE tasks in new Codex sessions, replace the second line with `ueagent setup --global --codex`. The default setup leaves client instructions untouched.

Agents can consult [local development notes](docs/en/Guides/HYGIENE.md#machine-experience) and update them when new evidence changes a finding. Build commands never read the notes. Missing notes never block work.

Run `ueagent setup --global-status` to check paths and status. After `uv tool upgrade ueagentdevkit`, run `ueagent setup --global` to refresh the integration. Use `ueagent setup --remove-global` to remove it and keep your notes, settings and task history. If you chose `--codex` or `--skills-dir`, repeat [the same option](docs/en/Agent/GETTING_STARTED.md) when checking, upgrading or removing the integration.

## Quickstart

### 1. Run your first native automation test (no MCP required)

Native tests can trigger compilation. UnrealBuildTool (UBT) schedules actions by default. The operating system manages memory. DevKit invokes tools, coordinates tests, verifies artifacts and records diagnostics. Low memory or a failed sample produces at most a warning. After a compiler or linker error, fix the problem and build again.

For a direct build, `--memory-warning-mib N` adds a memory warning and `--max-actions N` requests an action limit. Both options default to off. See [build options and incident recovery](docs/en/Guides/HYGIENE.md#build-resources).

Save and close the target editor (on macOS, close all Unreal Editor instances) and replace `MyGame.uproject` with your UE 5.8 or 5.9 project. If your project has no custom tests yet, run the built-in `System.Core.Serialization.CbField.None` test:

```sh
ueagent doctor --project MyGame.uproject
ueagent run --native --project MyGame.uproject --test System.Core.Serialization.CbField.None
```

After seeing `PASS`, verify the exported `Automation/index.json` independently:

```sh
ueagent check-report "REPORT" --test System.Core.Serialization.CbField.None
```

Before repeating a build or recording, use the [optional delivery evidence checklist](docs/en/Agent/VERIFICATION.md#delivery-evidence) to identify what existing results already answer.

Daily development uses incremental UBT builds. Add `--expect-tests expected.json` to `run` or `check-report` to require every listed test to run and pass. Missing build history can leave identity `UNVERIFIED` while the functional check passes. A confirmed module conflict fails both modes.

For [strict provenance](docs/en/Agent/VERIFICATION.md#strict-automation), add `--strict-identity` to both execution and review. Offline `--evidence RUN_FOLDER` also opts into strict verification. Scripts that previously relied on a required test list to enforce provenance must now pass `--strict-identity`.

Don't have a project handy? Follow [First automation test](docs/en/Tutorials/FIRST_AUTOMATION.md) with the two-file blank sample (includes both UE 5.8 and UE 5.9 notes).

### 2. Optional: connect to Unreal Editor via MCP

You only need MCP when reading viewports or inspecting/editing Blueprints, AnimGraphs, Niagara, or UMG inside a running editor. Preview eligible backends first:

```sh
ueagent connect MyGame.uproject --dry-run
```

See [Editor connection & MCP](docs/en/Guides/MCP.md) for Epic MCP / EditorToolset setup, camera-coordinate checks, Blueprint readback, and project ownership verification.

## Documentation

| What I want to do | Start here |
| --- | --- |
| Install from scratch and get a first result | [Quickstart](docs/en/QUICKSTART.md) |
| Configure an agent or install Skills separately | [Agent guide](docs/en/Agent/GETTING_STARTED.md) |
| Let AI operate Unreal Editor | [Editor connection & MCP](docs/en/Guides/MCP.md) |
| Build and run native tests automatically | [First automation test](docs/en/Tutorials/FIRST_AUTOMATION.md) |
| Verify gameplay behavior | [Profiles & Scenarios](docs/en/Reference/PROJECT_PROFILE.md#scenario) |
| Compare visuals before and after | [Recording & visual comparison](docs/en/Guides/MEDIA.md) · [Offscreen capture](docs/en/Guides/OFFSCREEN_CAPTURE.md) |
| Compare CPU events and waits within a frame using Unreal Insights CSV exports | [Offline analysis and comparison](docs/en/Guides/DIAGNOSTICS.md#performance-comparison) · `ueagent perf analyze` · `ueagent perf compare` |
| Diagnose performance & multiplayer | [Performance, rendering & multiplayer](docs/en/Guides/DIAGNOSTICS.md) |
| Protect project artifacts & disk space | [Storage, cache & Git hygiene](docs/en/Guides/HYGIENE.md) |
| Integrate into CI & inspect all CLI flags | [CLI reference](docs/en/Reference/CLI.md) |

## Compatibility

| Requirement | Supported or tested configurations |
| --- | --- |
| Operating system | Windows x64, macOS arm64 (Apple Silicon) |
| Python | 3.11+ |
| Unreal Engine | Tested on Windows with UE 5.4.4, 5.8.4, and 5.9.0; on macOS with UE 5.8.4 and 5.9.0 (feature coverage varies by version) |
| MCP backends | Native Automation requires no MCP; editor asset operations depend on engine version, OS, and verified provider coverage |

Audio and video capture on macOS remains experimental, and other UE versions or plugin combinations have not been comprehensively verified. See the [Compatibility matrix](docs/en/Reference/COMPATIBILITY.md) and [Windows runtime regression](docs/en/Reference/WINDOWS_RUNTIME_REGRESSION.md).

## Contributing

Issues and pull requests are welcome. See the [contributing guide](CONTRIBUTING.md) and [issue tracker](https://github.com/redtidev1918/UEAgentDevKit/issues).

[MIT License](LICENSE) · [Third-party dependencies](THIRD_PARTY.md)
