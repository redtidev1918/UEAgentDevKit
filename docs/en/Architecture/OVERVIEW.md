# Execution and source guide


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
