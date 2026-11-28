# UEAgentDevKit

Unreal Engine tooling for developers and AI agents. Confirm the project and engine, run a named test, verify its report and manage artifacts.

**Public Preview · Windows x64 · Python 3.11+ · MIT**

[Docs](https://redtidev1918.github.io/UEAgentDevKit/en/) · [Quick start](https://redtidev1918.github.io/UEAgentDevKit/en/QUICKSTART.html) · [PyPI](https://pypi.org/project/ueagentdevkit/) · [Releases](https://github.com/redtidev1918/UEAgentDevKit/releases) · [简体中文](README.md)

## Install and inspect a project

Run from an existing UE project directory. Replace `MyGame.uproject` with its filename.

```powershell
uv tool install ueagentdevkit
ueagent doctor --project .\MyGame.uproject
```

Check `project`, `engine` and `missing` in the JSON. [Your first native test](https://redtidev1918.github.io/UEAgentDevKit/en/Tutorials/FIRST_AUTOMATION.html) shows how to get the separate Blueprint fixture, run an engine test and verify its report.

| Capability | Use |
| --- | --- |
| Environment | Inspect the project, engine, toolchain and editor |
| Native tests | Run an exact, named UE Automation test |
| Evidence | Keep logs, exit status and Automation JSON for later verification |
| Hygiene | Check disk budgets, project storage and local Git LFS |

See [architecture and source guide](https://redtidev1918.github.io/UEAgentDevKit/en/Architecture/OVERVIEW.html) for the path from CLI to Unreal. [Unreal Editor MCP](https://redtidev1918.github.io/unreal-editor-mcp/en/) discovers editors, routes capabilities and verifies connections. For agents running tests or validating evidence, start with the [Agent guide](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/GETTING_STARTED.html).

## Verified on a workstation

The PyPI installation of `0.2.0` ran the blank Blueprint fixture on UE 5.8.4. The test and independent `check-report` both returned `PASS`, with editor exit code `0`. [Recorded result](https://redtidev1918.github.io/UEAgentDevKit/en/Tutorials/FIRST_AUTOMATION.html#recorded-result)

Real UE testing covers one Windows x64 workstation. NullRHI covers test assertions. See the [support matrix](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/COMPATIBILITY.html) for independent workstations, other engine versions, rendering, real input and audio.

[Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT](LICENSE) · [Third-party notices](THIRD_PARTY.md)
