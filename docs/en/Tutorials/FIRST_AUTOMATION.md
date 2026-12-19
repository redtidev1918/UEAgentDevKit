# First automation test

Run a built-in Unreal Engine Automation test (`System.Core.Serialization.CbField.None`) with **no MCP plugins and no custom test code**, verifying the complete loop from environment discovery to headless test execution and independent report validation.

> **Important note for UE 5.8 and UE 5.9 users**
>
> The sample `BlankBlueprint.uproject` defaults to `"EngineAssociation": "5.8"` (runtime-verified on Windows UE 5.8.4).
>
> - **If you have UE 5.9 (or another 5.x version) installed**:
>   - **Option A (recommended)**: jump straight to [Run on your own project](#own-project) below, point `--project` at your existing UE 5.9 `.uproject`, and run the built-in `System.Core.Serialization.CbField.None` test or your own test name.
>   - **Option B**: if you want to try the two-file blank sample, open the downloaded `BlankBlueprint.uproject` and change `"EngineAssociation": "5.8"` to `"5.9"` (the CLI checks that `EngineAssociation` matches the engine's major.minor version, so `--engine` alone cannot override a version mismatch). If multiple engines are installed, also pass `--engine "E:\Epic Games\UE_5.9"` to both `doctor` and `run`.
> - **Verified scope**: `BlankBlueprint` + `System.Core.Serialization.CbField.None` is runtime-verified on Win64 UE 5.8.4. Native Automation on Win64 UE 5.9.0 and macOS Apple Silicon UE 5.8.4 / 5.9.0 is verified with the C++ TestHost running `DevKit.Observation.ActorLocation` (see the [Compatibility matrix](../Reference/COMPATIBILITY.md)).

## 1. Get the two-file sample (Windows PowerShell)

After installing the CLI (`uv tool install ueagentdevkit`), download `BlankBlueprint.uproject` and `profile.json` from [Examples/BlankBlueprint](https://github.com/redtidev1918/UEAgentDevKit/tree/main/Examples/BlankBlueprint) into the same folder. If you already have the repository checked out, use `Examples\BlankBlueprint`.

If you are using UE 5.9, update `"EngineAssociation"` in `BlankBlueprint.uproject` to `"5.9"` as noted above.

Open PowerShell in the folder containing both files and make sure the editor for this project is closed.

## 2. Inspect the environment and run the test

First verify engine discovery and tool paths:

~~~powershell
$profile = '.\profile.json'
ueagent doctor --profile $profile
~~~

Confirm that `engine` points to your intended UE installation (such as `UE_5.8` or `UE_5.9`) and `missing` is empty. If auto-discovery cannot locate the engine, pass `--engine "E:\Epic Games\UE_5.9"` (using your actual engine root) to both `doctor` and `run`.

Next, run the native test. `profile.json` already specifies the built-in test `System.Core.Serialization.CbField.None`:

~~~powershell
$output = @(ueagent run --native --profile $profile)
$output
~~~

## 3. Independently verify the test report

The first line of output is the run directory. After the run reports `PASS`, verify the exported UE JSON report with a separate command:

~~~powershell
$runDir = $output[0]
$report = Join-Path $runDir 'Automation\index.json'
ueagent check-report $report --test System.Core.Serialization.CbField.None
~~~

Expect `"status": "PASS"` and exit code `0`:

- If you see `NOT_RUN`, check that the report contains the selected test name or a descendant of the selected group.
- If the run fails, inspect `result.json` and `editor.log` in the run directory (see [CLI reference](../Reference/CLI.md) for verdict definitions).

## 4. Run on your own project (UE 5.8 and UE 5.9) {#own-project}

You can skip the blank sample and run directly against your own UE 5.8 or UE 5.9 project.

Start with the built-in test if your project does not have custom tests yet, then substitute your project's full test name or dot-separated group (for example `MyGame.Smoke`). Blueprint-only projects can usually omit `--target`; C++ projects need the matching Visual Studio toolchain and Windows SDK, and UBT automatically schedules only the incremental compile actions needed:

~~~powershell
# Option 1: verify the pipeline with a built-in engine test
ueagent run --native --project .\MyGame.uproject --test System.Core.Serialization.CbField.None

# Option 2: run your project's own test (pass --target for C++ projects if needed)
ueagent run --native --project .\MyGame.uproject --test MyGame.Smoke --target MyGameEditor --timeout 600
~~~

After the run, use `ueagent check-report` on `Automation/index.json`. A group selector alone cannot tell you which cases were required. Add `--expect-tests expected.json` when every named case must run. You can check a matching existing report without starting the editor again.

Routine checks can pass even when an incremental build lacks a historical binding. Only add `--strict-identity` if you need to establish native module provenance. A confirmed module conflict prevents either mode from passing. See [the two checks and their results](../Agent/VERIFICATION.md#strict-automation).

## macOS Apple Silicon notes {#macos}

Native Automation on Apple Silicon is runtime-verified on UE 5.8.4 and UE 5.9.0 using the C++ TestHost (`DevKit.Observation.ActorLocation`). Close all Unreal Editor instances before an isolated native run and follow the [macOS environment guide](../Guides/ENVIRONMENT.md#macos-apple-silicon) for engine paths, SSD artifact folders, and executable-permission checks.

## Next steps

- Ready to replay gameplay inputs and assert runtime behavior in PIE? Continue to [Profiles & Scenarios](../Reference/PROJECT_PROFILE.md#scenario).
- Want an AI agent to connect to a live editor and inspect or edit Blueprints? Read [Editor connection & MCP](../Guides/MCP.md).
- Check tested OS and engine coverage in the [Compatibility matrix](../Reference/COMPATIBILITY.md).
