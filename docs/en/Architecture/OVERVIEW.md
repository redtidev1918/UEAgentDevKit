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

The candidate loads the public router from the installed `Tools/provider` directory. HTTP connections check the project, process and listener; the stdio bridge selects a UMG instance by project and PID. `pie` drives input and state sampling from the scenario. `record` supplies timestamped viewport frames and a master mix to `mux`. Game repositories own the scenario and assertions and consume the run directory. See the [feature matrix](../Reference/COMPATIBILITY.md).
