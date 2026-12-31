# Editor connection & MCP

Begin with a read-only check: read the camera position in the target editor, move the camera, and read it again. You want to identify the editor and project that respond, not just show that a port is open.

- Only running native Automation or checking a report? Use [Quickstart](../QUICKSTART.md). No MCP needed.
- Only giving an agent working instructions? See [Agent and Skills](../Agent/GETTING_STARTED.md). You do not need an editor connection yet.
- Need the viewport, Blueprints, AnimGraphs, Niagara, UMG, or a rendered PIE path that needs editor control? Pick a provider for your engine and capability. [Read the camera](#viewport) before [reading a named Blueprint](#read-blueprint) or checking the asset capability you need.

## Overview: Epic MCP, Toolsets, and Providers

Unreal Engine 5.8.4 and 5.9.0 ship with an experimental built-in **Epic MCP (`ModelContextProtocol` plugin)**, which exposes capabilities through modular toolsets:

- **`EditorToolset`**: basic editor inspection such as level viewport camera coordinates.
- **`BlueprintToolsets`** (UE 5.9.0): readback of Blueprint graph structures (`EventGraph`, `UserConstructionScript`).
- **`NiagaraToolsets`** (UE 5.8.4): native Niagara system readback and editing.

Tested backends by engine version and task (full boundaries in the [Compatibility matrix](../Reference/COMPATIBILITY.md)):

| Goal | UE 5.9.0 (Win64) | UE 5.8.4 (Win64 / Mac) | UE 5.4.4 (Win64) |
| --- | --- | --- | --- |
| Viewport connectivity check | Epic MCP + `EditorToolset` | Epic MCP + `EditorToolset` | — |
| Blueprint readback / edit | Epic MCP + `BlueprintToolsets` (readback) | Monolith / Epic MCP | PinWright / BlueprintMCP |
| AnimGraph | Direct UE-MCP 1.4.16 (section below) | Monolith | — |
| Niagara | — | Epic MCP + `NiagaraToolsets` | — |
| UMG widgets | — | UmgMcp | — |

## First connection: read the viewport camera (connectivity & ownership check) {#viewport}

Why start by reading the camera location? It is a **read-only, read-only** smoke check that proves the CLI reached the exact Unreal Editor process owning your project (not a different open editor) and that the MCP server is actively answering requests.

### Prerequisites

1. In a Windows UE 5.8.4 or 5.9.0 project, enable **`ModelContextProtocol`** and **`EditorToolset`**, restart the editor if prompted, and open a level.
2. If the MCP server is not running yet, execute `ModelContextProtocol.StartServer` in the editor console.
3. Keep the editor open.

### 1. Optional: read-only route preview

Run a preview first if you only want to inspect plugin and routing eligibility without querying the live viewport:

```sh
ueagent connect MyGame.uproject --capability editor --provider epic-mcp --no-install --dry-run
```

Check that the `editor` role reports `eligible`. A dry run does not query camera coordinates.

### 2. Read live viewport camera coordinates

With the target editor running, open PowerShell in your project root and replace `MyGame.uproject` with the project filename. The flags skip plugin installation and agent registration; the command requests viewport readback:

```powershell
$view = ueagent connect MyGame.uproject --capability editor --provider epic-mcp --no-install --no-register --verbose | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or !$view.viewport.verified) { throw ($view | ConvertTo-Json -Depth 6) }
$view.viewport.transform.location
```

Move the camera in the level viewport and run the block again. Seeing `x`, `y`, or `z` change confirms connectivity and project ownership.

## Read an existing Blueprint {#read-blueprint}

Open the project and pick an existing Blueprint. On Windows UE 5.9.0, explicitly enable the engine's **`BlueprintToolsets`** plugin. Replace both names below (keep `--asset` even when using `--dry-run`):

```sh
ueagent connect MyGame.uproject --capability blueprint --asset /Game/Blueprints/BP_Player --no-install --no-register
```

Check the returned project path, PID, and provider. On UE 5.9, verify that `verified_capabilities` contains `blueprint` and each `graph.graphs[].refPath` matches the requested asset. A graph listing proves readback only; edits, compile, save, and runtime behavior are verified separately.

## Win64 UE 5.9 default connection & ownership isolation {#win64-ue-59-preview}

The default Codex client uses the engine’s Epic MCP. Enable `ModelContextProtocol`. Viewport reads use `EditorToolset`. Explicitly enable `BlueprintToolsets` in the project for graph reads. Registration follows verified readback. Use `--no-register` for a temporary connection.

```powershell
ueagent connect D:\Games\MyGame\MyGame.uproject
ueagent connect D:\Games\MyGame\MyGame.uproject --capability blueprint --asset /Game/Folder/BP_Name
```

The first command checks the viewport and may report `partial` for other unverified capabilities. Replace the second example with an existing Blueprint. Check for `blueprint` in `verified_capabilities` and exact asset references in `graph.graphs`. On cold launch, a listener may appear before the tools are ready. The CLI rechecks ownership before retrying read-only probes on the same endpoint. A handshake alone still fails verification.

**Registration evidence** · In a separate `CODEX_HOME`, the Codex CLI added or reused the endpoint and read its configuration back with `codex mcp get`. DevKit probes performed the viewport and graph calls. Tool calls through that registration in a fresh Codex session remain unverified.

### Reproduce in a disposable project

Local MCP probes connect directly to loopback. Pass a single project path to the editor. If the editor exits or the PID or requested port changes during startup, inspect the launch log before retrying.

Create a disposable TestHost with `scripts/new-ue59-testhost.ps1`. The fixture seeds `/Game/DevKitPreview/BP_PreviewPawn` on the first editor start. Use the source checkout CLI with its dependencies installed:

```powershell
$project = .\scripts\new-ue59-testhost.ps1 -Output C:\Temp\DevKit59
$engine = 'E:\Epic Games\UE_5.9'
python ueagent.py doctor --project $project --engine $engine
$run = @(python ueagent.py run --native --project $project --engine $engine --target AgentDevTestHostEditor --test DevKit.Observation.ActorLocation)[0]
python ueagent.py check-report (Join-Path $run 'Automation/index.json') --test DevKit.Observation.ActorLocation
python ueagent.py connect $project --engine $engine --capability blueprint --asset /Game/DevKitPreview/BP_PreviewPawn
```

For isolated diagnostics append `--provider epic-mcp --epic-preview` to the last command. This disables installation and registration and reports the result under `preview`. Verify editing, persistence and PIE separately.

### Two-editor checks and troubleshooting

Use disposable projects. Run 5.8.4 and 5.9.0 with Blueprints at the same path but with different parent classes. Match the project argument, engine executable and listener owner below. Cross-check each port against that editor’s Epic MCP log because the list includes other services.

```powershell
$editors = Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'"
$editors | Format-List ProcessId, ExecutablePath, CommandLine
Get-NetTCPConnection -State Listen | Where-Object { $_.OwningProcess -in $editors.ProcessId } |
    Format-Table OwningProcess, LocalAddress, LocalPort
$preview = @('connect', $project, '--engine', $engine, '--provider', 'epic-mcp',
    '--capability', 'blueprint', '--asset', '/Game/DevKitPreview/BP_PreviewPawn',
    '--epic-preview', '--verbose')
```

Replace the sample ports with the observed values. Check `$LASTEXITCODE` after each command. Before row three, run `ModelContextProtocol.StopServer` in the 5.9 editor console. Keep both editors open and verify that only 5.8 still serves MCP.

| State | PowerShell | Expected |
| --- | --- | --- |
| Both online, target 5.9 | `python ueagent.py @preview --mcp-port 19590` | 0, EventGraph and UserConstructionScript |
| Change only the port to 5.8 | `python ueagent.py @preview --mcp-port 19580` | 1, port mismatch |
| Only 5.8 serves MCP, omit the port | `python ueagent.py @preview` | 1, missing or ambiguous target endpoint |

Optional `--mcp-port` checks the running preview. It cannot redirect the request. On rejection, check for one Epic MCP loopback listener owned by the target PID and restore that TestHost’s service. Keep the other project’s port out of the retry. Both negative cases require evidence of no probe, connection or asset call. A parsing error or missing asset proves neither. See [runtime results](../Reference/WINDOWS_RUNTIME_REGRESSION.md) and [verification](../Agent/VERIFICATION.md).

With only 5.8 serving MCP, repeat the ordinary TestHost graph command above without preview flags. It must exit 1 without launching another editor or registering an endpoint.

## Regular connections and other providers

On macOS, use `ueagent connect PROJECT --capability blueprint --asset /Game/Folder/BP_Example` with a known UE 5.8 Blueprint. Epic provides the first graph-reference probe. Other compatible providers remain candidates if that readback fails. The report identifies which provider passed. See [platform evidence](../Reference/FEATURE_PARITY.md).

Preview routing with `ueagent connect MyGame.uproject --dry-run`. Select `--capability blueprint` or `--capability animgraph` for graph work. Connect can install compatible catalog packages after checking their hash and Build ID. Use `--build-source` to authorize a supported source build or `--no-install` to use existing plugins. Close the target editor before authorizing `--auto-enable`. Obtain commercial plugins from the vendor. [Installation and compatibility](../Reference/COMPATIBILITY.md)

If the startup log reports an invalid Zen data path, use `--local-ddc <existing writable directory>` to select a filesystem cache for that launch.

For UMG stdio, run `ueagent setup --umg-plugin "PluginDir\UmgMcp.uplugin"` once. Setup uses the installed plugin's lock file and registers its Python frontend in Codex. If the alias is occupied, specify the same new `--umg-alias` at setup and connection. Run `ueagent connect MyGame.uproject --capability umg --widget /Game/UI/WBP_Menu` with an existing widget path. Verify the returned root and a known child.

### Claude Code on UE 5.8

For Epic’s Unreal Engine Skills, enable `ModelContextProtocol` and `AllToolsets` for the editor target. Run the following only if you want to register the endpoint in the project’s `.mcp.json` under `unreal-mcp`.

```sh
ueagent connect MyGame.uproject --capability editor --provider epic-mcp --client claude --no-install
```

Check the project, PID and endpoint. Verify the client can actually call a tool before reporting client success. The Win64 UE 5.9 results above cover the default Codex route.

### Connection troubleshooting

If the listener owner differs from the project PID, check the exact project path and run the connection from the editor's Windows session. After registration, reload the client and read a graph edge, the Output Pose or a widget tree. A transport-only result still needs that asset check.

If startup times out, consult `startup.editor_log` and `startup.launch_log`. A nonzero `turnkey_sdk_exit_code` points to the AutomationTool log and the launching user's access to the shared Build.bat lock. If startup fails from a checkout-local virtual environment, retry with a separate installation using `uv tool install ueagentdevkit`.

v0.11.0 accepts `--build-source` for pinned Monolith and UmgMcp sources on UE 5.8 Mac. Use an explicit disposable project and engine root on the SSD. Build logs are retained under the project’s `Saved/ProviderBuilds`. Check the [feature parity matrix](../Reference/FEATURE_PARITY.md) for live verification.

## Edit an AnimGraph with UE-MCP and verify with DevKit {#upstream-animgraph}

Use an existing MCP client to edit the asset directly through [UE-MCP v1.4.16](https://github.com/db-lyon/ue-mcp/releases/tag/v1.4.16). DevKit native tests run independently of MCP. Neither step requires a new DevKit provider.

### Prepare a project copy

Use Win64 UE 5.9.0, Node.js 20 or later, C++ build tools and a disposable project with a native test. Download the matching Win64 bridge archive. Check its SHA-256 and engine Build ID against the release manifest. Extract it and point `$bridge` at the directory containing `UE_MCP_Bridge.uplugin`. Back up the asset and close the editor.

Run from the project copy’s root directory.

```powershell
$project = (Resolve-Path .\MyGame.uproject).Path
$bridge = (Resolve-Path ..\UE_MCP_Bridge).Path
npx -y ue-mcp@1.4.16 init --project $project --install both --binaries $bridge --clients codex-project --pin --no-agent-guides --yes --json
npx -y ue-mcp@1.4.16 status --json
```

The example uses a project-local Codex configuration. Other clients can launch `npx -y ue-mcp@1.4.16 <absolute-project.uproject>` over stdio. Use `both` to retain module sources. The binary-only archive lacked module definitions for UBT in the tested C++ project. Start the matching editor and check status again.

### Edit and verify

The default micro mode exposes one tool named `tools`. Read `guide`, then use `describe` for parameter details. A call looks like this.

```json
{"action":"call","category":"project","method":"get_status","args":{}}
```

1. Match `editorTarget.projectPath`, `answeringPid`, the loopback listener and the instance in the project's `Saved/UE_MCP_Bridge/port.json`. Stop on ambiguity or mismatch. Recheck after restart even if the port stays the same.
2. Get existing node GUIDs with `animation.read_anim_graph`, then confirm both ends with `blueprint.get_connections`. Record the expected change, sample a PIE baseline and stop PIE.
3. In `blueprint.disconnect_pins`, specify the node, pin and opposite `linkedNodeId` and `linkedPinName`. Check that exactly the intended link broke. Use `blueprint.set_node_property` for the input default. Pass `save=false` on both edits.
4. Check `blueprint.compile` and graph structure. Call `asset.save` with one explicit `assetPath`. Omitting paths can save all dirty assets. Confirm `stillDirty=false`. Reopen the project in a new editor process, then reread nodes and edges.
5. Request PIE with `editor.play_in_editor` and poll its actual state. Compare `animation.get_bone_transform` against the baseline using the PIE actor, bone and component space. Stop PIE and close the editor.

### Run an existing test

Substitute the project's existing target and test names. Preserve each exit code.

```powershell
$test = 'MyGame.Animation.Isolation'
$run = @(ueagent run --native --project $project --engine 'E:\Epic Games\UE_5.9' --target MyGameEditor --test $test --timeout 3600)[0]
if ($LASTEXITCODE -ne 0) { throw "Inspect $run" }
ueagent check-report (Join-Path $run 'Automation/index.json') --test $test
if ($LASTEXITCODE -ne 0) { throw "Report failed in $run" }
```

The test covers only its own assertions. Use `check-report` alone on an existing report. See the [operation record](../Reference/ACCEPTANCE_HISTORY.md#upstream-animgraph).

## Edit a Niagara system with Epic's toolset {#edit-a-niagara-system-with-epics-toolset}

Enable the bundled `ModelContextProtocol` and `NiagaraToolsets` for the Editor target in UE 5.8.4. Without `--asset`, the read-only probe uses the engine's DirectionalBurst template.

```powershell
ueagent connect $project --capability niagara --dry-run
ueagent connect $project --capability niagara --no-install --asset /Game/FX/NS_Example
```

Use the attached MCP client for this exercise in a blank project.

1. Call `list_toolsets` and `describe_toolset` for `NiagaraToolsets.NiagaraToolset_System`. Use the live schemas with `call_tool` and its `toolset_name`, `tool_name`, and `arguments` fields. An asset reference uses `{"refPath":"/Game/FX/NS_Example.NS_Example"}`.
2. Call `CreateNiagaraSystem` with `templateSystem` pointing to `/Niagara/DefaultAssets/Templates/Systems/DirectionalBurst.DirectionalBurst`. Use `GetSystemSummary` and `GetEmitterTopology` to inspect the stacks. `AddEmitter` accepts an emitter template.
3. Use `GetStackInputData` for DirectionalBurst → `EmitterUpdateScript` → `SpawnBurst_Instantaneous` → `Spawn Count`. Keep the returned `/Script/Niagara.NiagaraInt32` type, change 20 to 47 with `SetStackInputData`, and read it again. Renderer edits use `GetRendererData` with `rendererRef` and `SetRendererData` with `renderer`.
4. Check for `UpToDate` from `GetSystemCompileState` and save in Niagara Editor. Reopen the editor and verify 47 at the same path. Validate appearance or motion changes in the actual level.

`transport-only` means the endpoint matched but the asset probe did not pass. See `niagara.stage` for toolset discovery, tool schema, asset reads and response decoding. The CLI connects and verifies access. Epic supplies the editing calls, and asset saving uses the stock editor.

## Probe a known HTTP endpoint (including UE 5.4 PinWright)

On UE 5.4.4 PinWright issues a project-specific bearer token. Start the editor with `--auto-enable --no-register`. From the project root in PowerShell, set `$env:PINWRIGHT_TOKEN = (Get-Content .\Saved\PinWright\gateway-token -Raw).Trim()`, rerun `ueagent connect .\MyGame.uproject --capability blueprint`, and start Codex in that shell. Only the variable name is registered. Set `UEAGENT_PINWRIGHT_TOKEN_ENV` to use a separate variable per concurrent project. Reload the variable and restart the client when the editor rotates the token.

Start an HTTP MCP provider in Unreal and use its current port in the example.

```powershell
uv tool install 'ueagentdevkit[mcp]'
$endpoint = 'http://127.0.0.1:8765/mcp'
ueagent doctor --project .\MyGame.uproject --mcp-url $endpoint
```

`mcp_endpoint` reports the server name, first page of tool names and `more_tools`. It accepts HTTP loopback URLs with explicit ports. Use `connect` for project attribution and registration.
