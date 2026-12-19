# Windows real UE release regression

## Win64 installed package · 0.13.0 (2026-12-12)

The PyPI wheel read the viewport on separate 5.8.4 and 5.9.0 hosts and returned EventGraph and UserConstructionScript for a named 5.9.0 Blueprint. The [camera example](../Guides/MCP.md#viewport) also ran from the checkout. After moving the 5.9 camera by 100 units on X, the CLI read 75201.91 then 75301.91. Y and Z stayed fixed. The camera was restored.

Without MCP, the [BlankBlueprint sample](../Tutorials/FIRST_AUTOMATION.md) ran `System.Core.Serialization.CbField.None` on 5.8.4. Native Automation and independent report verification both exited 0. The installed CLI also verified that report. This built-in serialization test covers the test pipeline only.

## Win64 pre-release checks (2026-12-12)

Separate TestHosts and an isolated `CODEX_HOME` on UE 5.8.4 CL 58902052 and 5.9.0 CL 61469031. [Reproduction commands](../Guides/MCP.md#win64-ue-59-preview)

- Both builds ran `DevKit.Observation.ActorLocation`. Both `run --native` and `check-report` exited 0 on each engine.
- Both editors held different Blueprints at the same asset path. UE 5.8.4 served port 19580 and 5.9.0 served 8623. Each default connection read its own viewport and exited 0 with `partial` and only editor verified. A named 5.9 cold read returned EventGraph and UserConstructionScript. With a temporary HTTP proxy setting the probe still reached 8623 directly.
- Explicit preview on 19580 exited 1. With only 5.8 serving MCP, both the default 5.9 connection and the named Blueprint read exited 1. Python auditing recorded no probe process, socket or IOCP connection for these rejections. Descriptor hashes stayed unchanged and no project plugin was added to 5.9.
- Separate simulated regressions cover a changed launch PID or port, multiple project arguments, shadowing in an additional plugin directory and a playtest preset without MCP. No tool call inside an independent Codex session was tested.

## Win64 UE 5.9.0 default connection (2026-12-12)

Follow-up to `23a82c0` using 5.9.0 CL 61469031 and an isolated CODEX_HOME. [Commands and prerequisites](../Guides/MCP.md#win64-ue-59-preview)

| Operation | Result |
| --- | --- |
| Ordinary connect | After adapting schema discovery and transform fields, PID 19048 on 10675 verified the viewport, exit 0. Only editor verified. |
| Cold Blueprint read | Initial handshake preceded tool readiness and yielded transport-only. After adding bounded retries, retained compiled modules and moved Saved, Config and the generated Blueprint aside. The CLI launched PID 10568 on 11709, returned EventGraph and UserConstructionScript and verified Codex registration. The first probe succeeded on this run. Python tests separately cover retries and owner changes. |
| Concurrent editors | 5.8.4 PID 16396 served a different Blueprint at the same path. Ordinary 5.9 graph readback used only MCP port 11709. Default 5.8.4 editor readback used only 19580. Both exited 0. |
| Isolation | Explicit preview with 19580 and ordinary discovery after stopping 5.9 MCP on PID 10188 both exited 1 without a probe, socket or IOCP connection. |
| Installation | The 5.9 project descriptor hash remained unchanged, with zero project plugin descriptors and an empty installation list. |

**Registration evidence** · In a separate `CODEX_HOME`, the Codex CLI added or reused the endpoint and read its configuration back with `codex mcp get`. DevKit probes performed the viewport and graph calls. Tool calls through that registration in a fresh Codex session remain unverified.

The 30-second retry window starts at the first readback. Only the original cold-start endpoint is retried. The probe budget is recalculated after checking project, engine path, PID, loopback binding and port owner. Expiry or an owner change stops retries. Launch, initial probe and registration have separate timeouts.

Coverage is limited to these operations. The earlier preview runs follow.

## UE 5.9 preview evidence (2026-12-12)

Win64 UE 5.9.0 CL 61469031, the DevKit 0.12.2 preview branch, and a disposable TestHost. [Reproduction entry](../Guides/MCP.md#win64-ue-59-preview)

The table records the initial run. Follow-up endpoint checks covered running editors only. Commit `3caeba2` introduced the explicit port check and `7ab3f3a` added the discovery regression. The Windows Python suite passed 114 tests and skipped 13.

| Operation | Observed result |
| --- | --- |
| Native Automation | UE 5.9.0 and UE 5.8.4 both built and passed `DevKit.Observation.ActorLocation` under NullRHI. `check-report` independently verified each exported report. |
| Concurrent editor identity | Separate TestHosts ran concurrently with distinct project paths, engine executables, PIDs and loopback ports. The respective probes read the 5.8.4 viewport camera and the 5.9 Blueprint. |
| Blueprint read | `BlueprintToolsets.BlueprintToolset.ListGraphs` returned `EventGraph` and `UserConstructionScript` for `BP_PreviewPawn`. The existing MCP SDK completed a JSON call without a progress token and an SSE call with one. |
| Save and reopen | `AddVariable` added integer `PreviewSpeed=37`. Compilation and save succeeded. The restarted editor read 37 from the Blueprint's default object. |
| PIE | An instance of the Blueprint placed in an isolated level reported 37 in the in-process PIE world. |

The read-only preview CLI exposes graph references. The write and PIE checks were separate TestHost observations. Track Mac, third-party providers, and release workflows independently.

### PR #60 concurrent editor port check

At `1cee327`, discovery read the graphs but both explicit ports failed argument parsing (exit 2). With the preview-only `--mcp-port` check, H58 (5.8.4, PID 1048, 127.0.0.1:19580) and H59 (5.9.0, PID 1912, 127.0.0.1:19590) both hosted `/Game/DevKitPreview/BP_PreviewPawn`, derived from Actor and DefaultPawn respectively. Process paths, listener owners and asset hashes stayed unchanged across the negative case.

- H59 with 19590 returned EventGraph and UserConstructionScript and exited 0. Windows asyncio IOCP connections targeted only 19590.
- Changing only the port to 19580 returned a target endpoint mismatch and exited 1. Python auditing recorded no probe.py child or socket.connect event. Neither handshake nor asset operations started.
- H58 with `--capability editor --no-register --no-install` auto-selected Epic, verified the viewport camera and exited 0. This check did not repeat native Automation, save/reopen or PIE.

Discovery check (`6260bf2`): keep both TestHosts running, execute `ModelContextProtocol.StopServer` on H59 and verify only H58 (PID 2600) serves Epic MCP at 127.0.0.1:19580. H59 (PID 16144) retained the same asset path. Omitting `--mcp-port` while keeping `--epic-preview` produced a missing or ambiguous target endpoint and exit 1. Listener ownership stayed unchanged. No probe, handshake or fallback connection occurred. The H58 viewport control succeeded afterwards. Coverage is limited to running editors and excludes cold launch and default UE 5.9 routing.

## UE 5.8.4 release checks

Run on Windows x64 with UE 5.8.4, the configured UE C++ toolchain, the release-candidate CLI with the media and Windows extras, and FFprobe. Keep the exact Git SHA, package hash, UE Build ID, Provider versions, project revision, project input profile and artifacts. Run against disposable hosts and project-owned fixtures. For the published release, repeat installation and package identity checks from the actual distribution channels.

From the checkout, run the [PowerShell driver](https://github.com/redtidev1918/UEAgentDevKit/blob/main/scripts/windows-real-ue-regression.ps1). Supply an existing disposable native TestHost. Run the editor batch with the intended project and its fixtures. Use a distinct, closed project for Shipping. Run media batches against the prepared game window after launch.

```powershell
$common = @{
    Engine = 'E:\Epic Games\UE_5.8'
    TestHost = 'E:\Labs\Native\AgentDevTestHost.uproject'
    Artifacts = 'E:\UEAgentDevKit\Artifacts'
}
$driver = '.\scripts\windows-real-ue-regression.ps1'
& $driver @common -Batch native
& $driver @common -Batch editor -Project $parityProject -Scenario $scenarioProfile `
    -Blueprint $blueprint -AnimBP $animBP -Niagara $niagara -Widget $widget
& $driver @common -Batch package -ShippingProject $shippingProject
& $driver @common -Batch obs -WindowExe $exe -WindowPID $gamePid -WindowID $hwnd -ObsScene $scene
& $driver @common -Batch wgc -WindowExe $exe -WindowPID $gamePid -WindowID $hwnd
```

Run each batch in a fresh PowerShell process when an automation caller must collect its exit code. Supply the OBS password through the existing `OBS_PASSWORD` environment variable. Keep profile credentials out of the evidence. `COMMAND_OK` indicates a zero return code. Mark each row below with its own result, evidence path and reason for any failure or missing host.

| Gate | Required evidence |
| --- | --- |
| Install, identity and native Automation | Package hash and installed CLI identity. Load the installed Skills in the intended client. Verify exact engine, project and architecture, native build and normal editor exit. Confirm the named ActorLocation result in both Automation JSON and DevKit report. Exercise project picker and existing Windows shell entries. |
| MCP install, discovery, registration and fallback | Exercise each supported Provider and UE version in the parity matrix against its appropriate project. Record pinned archive/hash, Build ID, correct owner PID and listener, actual tool result, client registration readback and an invocation from a fresh client. Verify preferred Provider absence triggers the expected fallback. Verify wrong project, wrong listener and unsupported tools fail. Use a controlled project when installing or enabling plugins. |
| Editor and assets | With project-owned fixtures, edit an actor or asset, connect Blueprint execution pins, compile, save and restart. Read the same graph, AnimBP nodes/links/pose, Niagara topology/value and UMG tree/property. Retain tool inputs, outputs and asset digests. Record the remaining asset types listed in the matrix individually. |
| Gameplay and multiplayer | Keep input profile and project-owned assertions. Validate PIE teardown, input routing to the intended player, server authority and remote displacement or replication. Where supported, run the packaged Gauntlet scenario and keep both client reports and the test exit status. Verify UAP input and standalone trace on the intended host. |
| Internal and OBS media | Keep a moving scene with two game audio and visual cues and silent intervals. Measure source FPS/gaps, MP4 PTS, freeze and black intervals, actual audio track and cue offsets against the project's tolerance. Verify exact OBS owner, permission and duration, fully decode and hash the clip, then check timeline, comparison and selected frames. |
| Experimental WGC | Verify exact executable, PID and HWND. Log consent, captured surface and decode results. Label the observed scope and preserve failures, including blank or denied captures. |
| Cook and Shipping | Launch the staged program independently. Verify map/gameplay, build configuration and manifest. Use `hygiene package-accept` only with real launch evidence. Exercise reject with a separate disposable failed candidate and confirm current is preserved. |
| Disk and recovery | Prepare a verified disposable recording. Perform plan, archive and verify. Check hash and active writer refusals. Release only the approved plan, restore and compare bytes. Verify Git/LFS protection, run retention, volume budgets and package rollover on test data. |
| Diagnostics | Retain the Inspector schema and runtime Asset Registry output. Check the platform tools and paths in the matrix. For performance and graphics use the same input and record driver, renderer, trace scope and frame statistics. |

This UE 5.8.4 checklist originally required runtime reports from both platforms. For subsequent releases, follow the [release checklist](../CONTRIBUTING.md#before-release). Test shared UE workflows on Windows and repeat them on Mac when available. Missing Mac runtime evidence for these workflows does not block release. Record CI results separately from runtime coverage on each platform.
