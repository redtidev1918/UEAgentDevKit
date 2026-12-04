# Execution and source guide

Skills guide tool selection. The CLI owns project context and evidence. Development checks cover the current change, Diagnosis adds observations for a reproducible problem, and Release checks packaging, network behavior and recovery as needed for delivery. The private wrapper pins the public implementation. Games own inputs, assets and assertions. External tools use their native formats. Extend the CLI where project identity or evidence linkage needs code.

OBS owns capture and encoding. In target-bound mode the CLI checks the configured source, window owner and returned clip. Insights, RenderDoc, clangd and Gauntlet operate directly on engine artifacts. Keep project-specific probes in the game repository.

```mermaid
flowchart TD
  Agent --> Skills
  Skills --> CLI[ueagent CLI]
  CLI --> Connect[connect / project and PID]
  Connect --> Editor[Editor provider]
  CLI --> Automation[run / UBT and native Automation]
  CLI --> Scenario[scenario / rendered PIE]
  Scenario --> Capture[record and mux]
  Capture --> Media[media / FFmpeg]
  Automation --> Reports[run reports and logs]
  Scenario --> Reports
  Media --> Reports
  CLI --> Hygiene[hygiene / preflight and recovery]
```


```text
ueagent.py → Project Profile → disk budget → engine / project inspection
  → optional Win64 Development Editor build → UnrealEditor / NullRHI
  → Automation/index.json + logs + exit status → result.json
```


1. Read `main` and `execute` in [`ueagent.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/ueagent.py). `apply_project_defaults` in [`Tools/project_profile.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/project_profile.py) merges configuration.
2. `inspect` in [`Tools/environment.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/environment.py) checks the engine, native modules and live editors. Once the budget is checked, the run optionally builds with Build.bat and launches the exact test in a separate process.
3. `verdict` in [`Tools/report.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/report.py) checks the exact test path and result states. Read [`Tests/test_report_states.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tests/test_report_states.py) and [`Tests/test_project_profile.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tests/test_project_profile.py) for success, missing and failure cases.

DevKit runs and validates evidence. [Unreal Editor MCP](https://redtidev1918.github.io/unreal-editor-mcp/en/) handles discovery and routing. The editor and its installed providers implement the tools. Put each new game’s test and Profile in that game’s repository.

`connect` loads the public router from the installed `Tools/provider` directory. HTTP connections check the project, process and listener. The stdio bridge selects a UMG instance by project and PID. `Tools/scenario.py` owns the PIE lifecycle, replays project inputs and assertions, and reuses `record` and `mux` to collect the viewport and master mix. `Tools/animation_runtime_verify.py` checks animation evaluation in a disposable project. See the [feature matrix](../Reference/COMPATIBILITY.md).
