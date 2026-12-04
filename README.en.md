# UEAgentDevKit

**An Unreal Engine development toolkit for AI agents.**

Give an agent a project, a change to make and a way to tell whether it worked. Unreal Editor MCP exposes editor operations. DevKit adds the project and process checks around those operations, runs game-owned tests and inputs, and keeps the results for the next developer.

[简体中文](https://github.com/redtidev1918/UEAgentDevKit/blob/main/README.md) · [Documentation](https://redtidev1918.github.io/UEAgentDevKit/en/) · [PyPI](https://pypi.org/project/ueagentdevkit/)

![A live Unreal Editor capture and a comparison of the same movement input before and after a Blueprint edit](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

In this test map the same W input moved the pawn **0 m before the edit and 16 m afterward**. The clip combines a real editor capture with the replay comparison. [Comparison image](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png) · [Run data](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json)

## Start in your project

On Windows x64 with Python 3.11+ and a working Unreal project, run these commands from its directory. Replace the project filename and use your agent client's Skills directory.

```powershell
python -m pip install ueagentdevkit
ueagent doctor --project .\MyGame.uproject
ueagent setup --skills-dir "$env:USERPROFILE\.codex\skills"
```

Reload the agent client. Ask it to identify the map and gameplay class affected by your change, then run the smallest test that exercises them. The four Skills cover development, editor connection, verification and project hygiene. [First session](https://redtidev1918.github.io/UEAgentDevKit/en/QUICKSTART.html)

## Choose a workflow

| Task | How it works |
| --- | --- |
| Understand and edit | Follow the active class or asset. Connect the matching editor and read back the change through a provider that supports it. |
| Play and verify | Run one named native Automation test, or replay a Scenario with project inputs and assertions. |
| Diagnose and compare | Align observations on a timeline. Inspect a trace for a hitch, a GPU frame for a rendering defect, or two recordings for a behavior change. |
| Hand off or release | Keep the build identity, input, assertion and relevant artifacts together. Check disk budget and recovery before large runs. |

Use **Development** for a focused check, **Diagnosis** for a reproducible fault, and **Release** for the agreed distributable. Unreal owns the build, editor and test runtime. Optional providers and media tools install separately. Projects own maps, assets and pass conditions. [Architecture](https://redtidev1918.github.io/UEAgentDevKit/en/Architecture/OVERVIEW.html) · [Support matrix](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/COMPATIBILITY.html)

[Contributing](https://github.com/redtidev1918/UEAgentDevKit/blob/main/CONTRIBUTING.md) · [MIT License](https://github.com/redtidev1918/UEAgentDevKit/blob/main/LICENSE)
