# UEAgentDevKit

[简体中文](README.md) · [Documentation](https://redtidev1918.github.io/UEAgentDevKit/en/) · [Download](docs/en/download.md)

UEAgentDevKit is a command-line tool for Unreal Engine projects. Run it in your terminal or ask an AI assistant such as Codex to run it. It can find the engine your project uses, run existing tests, and replay player input to compare how the game behaves before and after a change.

Say you edit a movement Blueprint and want to see if holding W moves the character. Replay the same input before and after the edit, then compare the recordings. In the demo below, the same input on the same map moved the character 0 m before the edit and 16 m afterward.

![Holding W leaves the character still before the Blueprint edit and moves it forward afterward](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

[Comparison image](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png) · [Run data](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json)

## Start by checking your project

You need Python 3.11 or later and an Unreal project that opens on your computer. Open a terminal in the folder containing your `.uproject` file. Replace `MyGame.uproject` with your filename.

### Windows (PowerShell)

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install ueagentdevkit==0.11.0
.\.venv\Scripts\ueagent.exe doctor --project ".\MyGame.uproject"
```

### macOS (Terminal)

```sh
python3 -m venv .venv
./.venv/bin/python -m pip install ueagentdevkit==0.11.0
./.venv/bin/ueagent doctor --project "./MyGame.uproject"
```

This check works with the editor closed and requires no editor plugin. If `engine` points to the Unreal installation you want and `missing` is an empty list, the tool found the engine and its required tools. If `lfs.unresolved_assets` is above zero, [restore the Git LFS assets](docs/en/Guides/ENVIRONMENT.md#git-lfs) first. If the engine path is wrong, follow the [Quickstart](docs/en/QUICKSTART.md) to set it explicitly.

## What can I do next?

- **Run a test.** Follow [Your first native test](docs/en/Tutorials/FIRST_AUTOMATION.md) to try the sample test host. If your project already has an Automation test, use its full name in the [Quickstart](docs/en/QUICKSTART.md). Look for `PASS` in the report.
- **Read or change a Blueprint with an AI assistant.** Open your project, then use the [editor connection guide](docs/en/Guides/MCP.md) to connect a plugin that supports the operation. Read an existing Blueprint property first to confirm the connection is using the right project. [AI assistant setup and Skills](docs/en/Agent/GETTING_STARTED.md)
- **Replay input and compare recordings.** Use the [playtest scenario guide](docs/en/Reference/PROJECT_PROFILE.md#scenario) to choose a map, inputs, and what counts as a pass. Then follow the [media guide](docs/en/Guides/MEDIA.md) to compare the recordings.

## Platform support

v0.11.0 supports Windows x64 and Apple Silicon Macs. Selected workflows were tested on Apple Silicon with UE 5.8.4. Capture on macOS is experimental. Windows passed CI for this release, with real-engine results from earlier runs. [Engine and plugin coverage and runtime evidence](docs/en/Reference/COMPATIBILITY.md)

[Command reference](docs/en/Reference/CLI.md) · [Project cleanup and backup](docs/en/Guides/HYGIENE.md) · [Contributing](CONTRIBUTING.md) · [Issues](https://github.com/redtidev1918/UEAgentDevKit/issues) · [MIT License](LICENSE)
