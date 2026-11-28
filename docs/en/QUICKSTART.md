# Quick start

Install the CLI on Windows with Python 3.11+ and the Unreal Engine version your project uses. Replace the example path with your own .uproject.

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

## Connect from the v0.3.0 candidate

The PyPI command above installs the published release. To try the candidate, open a terminal in its source directory and run:

```powershell
uv tool install ".[media,windows]"
ueagent setup
ueagent connect .\MyGame.uproject --dry-run
```

Drop the project onto `Connect-UE.cmd`, double-click to choose a project, or run `ueagent connect .\MyGame.uproject`. Check the project, editor PID and role results. To activate an installed Blueprint provider, save and close the target editor, then run `ueagent connect .\MyGame.uproject --capability blueprint --auto-enable`.

Reload the MCP configuration in your Agent. Ask it to read a known Blueprint event and its next connected node. Continue with [provider configuration](./Guides/MCP.md) or [input and behavior verification](./Agent/VERIFICATION.md).
