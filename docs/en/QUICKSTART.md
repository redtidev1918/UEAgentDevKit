# Quick start

UEAgentDevKit makes project diagnosis, native testing and report validation repeatable. Use Windows, Python 3.11+ and the UE version your project expects. Replace the example filename with the path to your existing `.uproject`.

```powershell
uv tool install ueagentdevkit
ueagent --help
ueagent doctor --project .\MyGame.uproject
```

Check the result’s `project`, `engine` and `missing` fields. The PyPI tool can diagnose your existing project directly.

If you use pip, install in a virtual environment.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install ueagentdevkit
.\.venv\Scripts\ueagent.exe --help
```

Use `uv tool upgrade ueagentdevkit` to upgrade and `uv tool uninstall ueagentdevkit` to remove it. For a pip installation, use that environment's Python with `-m pip install -U ueagentdevkit` or `-m pip uninstall ueagentdevkit`.

Next, run [your first native test](/en/Tutorials/FIRST_AUTOMATION.md).
