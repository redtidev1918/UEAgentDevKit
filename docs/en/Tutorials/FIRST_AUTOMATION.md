# First native test

Use UE 5.8 and keep the two [BlankBlueprint](https://github.com/redtidev1918/UEAgentDevKit/tree/v0.2.0/Examples/BlankBlueprint) files together. They are also included in the sdist. A PyPI wheel installation needs a separate copy of the fixture. Close the editor for the project, then run from the directory containing Examples.

```powershell
$profile = '.\Examples\BlankBlueprint\profile.json'
ueagent doctor --profile $profile
$run = ueagent run --native --profile $profile
$run
ueagent check-report (Join-Path $run[0] 'Automation/index.json') --test System.Core.Serialization.CbField.None
```

The fixture runs a built-in engine test. When a command fails, check `$LASTEXITCODE` and the run logs. The first line is the run directory and the final JSON includes `status`. See [CLI and reports](/en/Reference/CLI.md).

## Bring your own project

Use the actual project, target and test names. A Blueprint-only project can use native mode without an explicit target. C++ modules require the matching Visual Studio toolchain and Windows SDK.

```powershell
ueagent run --native --project .\MyGame.uproject --test MyGame.Smoke --target MyGameEditor --timeout 600
```

## Record and compare playtests

Prepare capture and project inputs as described in [Scenario](../Reference/PROJECT_PROFILE.md#scenario). Record the same scenario before and after a change, then compare matching timestamps.

```powershell
ueagent media compare before.mp4 after.mp4 --seconds 1 2 3 --run .
```

Open `index.html` to review the paired frames. `media.json` records the source times.

## Recorded result

The fixture was run on UE 5.8.4 with PyPI package 0.2.0. This excerpt comes from result.json. The independent check-report command also returned PASS.

```json
{
  "status": "PASS",
  "test": "System.Core.Serialization.CbField.None",
  "scope": "Editor Automation / NullRHI",
  "editor_exit": 0
}
```
