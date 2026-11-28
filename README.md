# UEAgentDevKit

Windows tools for Unreal Engine developers and agents. Inspect an installed engine and a project, run a named UE Automation test, read the resulting report, and audit project storage.

[中文说明](README.zh-CN.md)

## Install and run

Use Windows, Python 3.11 or newer, and an installed Unreal Editor. C++ projects need the toolchain configured for their engine. Install the reviewed source into a virtual environment.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install .
$agent = '.\.venv\Scripts\ueagent.exe'
& $agent doctor --profile Examples/BlankBlueprint/profile.json
& $agent run --native --profile Examples/BlankBlueprint/profile.json
& $agent hygiene audit Examples/BlankBlueprint
```

The included Blueprint-only fixture runs a built-in engine Automation test on UE 5.8. For your own game, pass `--project` and the exact dotted `--test`, or supply a JSON profile. A profile names the project and optionally its engine root, Editor target and test. Paths are relative to the file. CLI options take precedence. An explicit Editor target requests a build, including when a Blueprint project needs native plugins compiled.

Read the printed run directory for the editor log and Automation report. A PASS requires an exact matching test and a successful editor exit. NullRHI validates test assertions. Rendering, real input and audio need a separate test.

Use `Manage-Projects.cmd` from the source checkout for the storage menu. Use `ueagent association` for read-only Windows association diagnosis. For an already running MCP provider, install the `mcp` extra and pass `doctor --project Game.uproject --mcp-url http://127.0.0.1:PORT/mcp`. Endpoint discovery lists tools and records its identity scope. The owner of the editor process and the active project must be established before issuing editor operations.

Upgrade by installing a new reviewed build in the virtual environment. Uninstall with `python -m pip uninstall ueagentdevkit` from that environment. Project files and generated reports have their own lifecycle. `UEAGENT_ARTIFACTS` overrides the report directory. Installed builds default to local application data. Set `UEAGENT_RESERVE_GIB` and `UEAGENT_TARGET_GIB` to configure storage thresholds.

## Preview scope

Windows x64 and UE 5.8 are the initial validation target. The preview focuses on diagnostics, UE Automation, report validation, association diagnosis, and read-only project auditing. Provider-specific editor operations and the legacy game capture workflows remain experimental and are outside this source candidate. See [contributing](CONTRIBUTING.md), [security](SECURITY.md), and [third-party notices](THIRD_PARTY.md).

## Public Preview support matrix

| Environment | Verified scope |
| --- | --- |
| One Windows x64 workstation, UE 5.8.4, Python 3.14.7 | UE Automation named tests in four projects |
| Hosted Windows CI, Python 3.11, without Unreal Engine | Python checks and Python wheel and source distribution checks |

Rendering, PIE, audio, capture, other engine versions, and independent UE workstations have not been validated.
