# Compatibility matrix

> Look for a result that matches your OS, Unreal Engine version, and provider. This page only records what was tested. For a failure, see the [Diagnostics guide](../Guides/DIAGNOSTICS.md). For details of earlier runs, see [Historical runtime acceptance](ACCEPTANCE_HISTORY.md).

## At a glance: out of the box vs configured

Requires Python 3.11+. Once `ueagentdevkit` is installed, here is what each workflow needs:

| Category | Capabilities | MCP needed? | Additional prerequisites |
| --- | --- | --- | --- |
| **Out-of-the-box CLI** | Project & engine discovery (`doctor`), native Automation tests (`run --native`), report verification (`check-report`), disk preflight & project hygiene (`hygiene`) | **No** | Local UE project (matching compiler toolchain for C++ targets) |
| **Editor connection & assets** | Viewport readback and individual asset operations; check read and edit support separately | **Yes** | Compatible MCP backend for your engine version (see Engine & provider table below) |
| **Gameplay replay & visual diff** | PIE input replay & assertions (`scenario`), video analysis & comparison (`media`), OBS recording | Depends (rendered PIE uses an editor provider) | Project Scenario JSON; optional `ueagentdevkit[media]`, FFmpeg, or OBS |
| **Native diagnostic toolchains** | UBT compilation database + clangd, Unreal Insights, RenderDoc, Gauntlet | **No** | Upstream official tools |

## Engine and provider compatibility

| Environment | Exercised route |
| --- | --- |
| UE 5.9.0 · Win64 · Codex | [Default Epic MCP](../Guides/MCP.md#win64-ue-59-preview) verified the viewport, named Blueprint graphs and Codex CLI registration. Native `DevKit.Observation.ActorLocation` has separate TestHost evidence. This route does not edit AnimGraphs. See [runtime evidence](WINDOWS_RUNTIME_REGRESSION.md). |
| UE 5.9.0 · Win64 · external tool | [Direct UE-MCP 1.4.16](../Guides/MCP.md#upstream-animgraph) verified an existing AnimGraph read, targeted disconnection, pin default change, compile, save, restart readback and PIE root bone change through a local MCP client. See [operation evidence](ACCEPTANCE_HISTORY.md#upstream-animgraph). A separate Codex session, other nodes, UMG, Niagara and macOS remain unverified. |
| UE 5.8.4 · Win64 / macOS | Epic MCP and Niagara toolsets for native Niagara readback and edits. Monolith for supported Blueprint, AnimGraph and runtime animation queries. UmgMcp for project-bound widget operations. |
| UE 5.4.4 · Win64 (historical) | PinWright local HTTP route and Blueprint readback. The optional BlueprintMCP stdio bridge has separate installation and coverage. |
| Other engine builds or commercial integrations | Detect an installed compatible provider. Read back the actual requested asset or graph before accepting support. |

## Windows x64

Win64 UE 5.8.4 and 5.9.0 TestHosts passed viewport reads and native Automation. For 5.9.0 the default Codex route also returned graph references for a named Blueprint. See [Windows release checks](WINDOWS_RUNTIME_REGRESSION.md) for the exact scope. Other rows retain their recorded engine and provider versions.

| Capability | Delivery and evidence | Boundary |
| --- | --- | --- |
| Project discovery, profiles, native Automation, report validation | Built-in CLI | Use a full test name or a dot-separated test group available in the selected project and build. |
| Editor operations | Optional MCP providers | Verify the requested capability on the editor that owns the project. See the provider table above. |
| Input replay, assertions and timeline | Built-in Scenario and evidence tools | Games provide maps, inputs, timeline mappings and pass conditions. Rendered Scenario requires its supported editor provider. |
| Internal viewport and master mix | Optional UE capture plugin and media extra, verified in PIE | Install the plugin in the target and build it before recording. |
| External game window | Optional OBS integration, verified on a packaged D3D12 Development game with exact-title Game Capture in 0.8.1 | Use an exclusive scene. Another Shipping process denied access. Explicit Windows Graphics Capture is experimental and was blocked on the test account. |
| Media analysis and comparison | Built-in commands with optional FFmpeg and FFprobe | Decode, hash and align footage to an observed event. |
| clangd, Insights and RenderDoc | Verified external workflows | UBT compilation database and cross-file gameplay navigation, headless CPU timer export, and a real D3D12 capture. No DevKit language server or GPU debugger is required. |
| Native Gauntlet | Verified external workflow on a packaged listen server and two clients | The game supplied ownership, movement and completion assertions. |
| PresentMon | Blocked on tested account | ETW session permission required. Presented intervals remain unmeasured. |
| Disk budget, archive and restore | Built-in Hygiene commands | Inspect the destination volume and verify recovery before cleanup. |
| restic and Gitleaks | Verified external workflows | Local restore and scoped Git history scan respectively. Remote restore needs independent evidence. |
| Blender headless, porting research and additional supply-chain checks | Documentation guidance | Select an upstream tool when an actual asset, source or distribution question requires it. |

Git LFS readiness and explicit recovery are available on Windows and macOS. This release verified recovery on a Windborne checkout on Apple Silicon, with Windows coverage from CI. See the [environment guide](../Guides/ENVIRONMENT.md#git-lfs).

## macOS Apple Silicon

| Status | Capability and evidence |
| --- | --- |
| UE 5.9.0 · Apple M4 | ARM64 build, native NullRHI Automation and Epic MCP viewport readback passed on 2026-12-13. A separate game project passed two-player Metal SM6 PIE with client steering observed. The PIE check covers networking and controls only. Rendering issues remain open. Named Blueprint reads, packaging and audio quality remain unverified. |
| Supported | CLI, project picker, registered engine discovery, native Automation and report validation. Real Apple Silicon TestHost used Epic UE 5.8.4 and Xcode 27.2. |
| Supported within recorded scope | Epic MCP, Monolith 0.25.0 and UmgMcp 1.0.12 workflows on UE 5.8.4, rendered network PIE, local ARM64 Shipping staging and launch, and guarded storage recovery. See the [evidence matrix](FEATURE_PARITY.md). |
| Experimental | Viewport and game audio capture, OBS and independent ScreenCaptureKit. Individual cases recorded real audio and video. Consistent moving-scene quality and timing remain open. |
| Pending | Packaged multiplayer, distribution signing, unverified provider features and older engines. |

The [editor guide](../Guides/MCP.md) covers provider selection. The [diagnostics guide](../Guides/DIAGNOSTICS.md) covers permissions and recovery. The [dependency notices](https://github.com/redtidev1918/UEAgentDevKit/blob/main/THIRD_PARTY.md) identify separate installations and licenses.

## Historical release checks

### Build resource controls in 0.16.0 {#build-0160}

An earlier candidate stopped a build on a 16 GiB machine with 1.46 GiB available. We removed that cancellation path in 0.16.0. UBT handles normal scheduling. DevKit records memory readings and reports warnings. See [build options and recovery](../Guides/HYGIENE.md#build-resources) for legacy settings.

The Windows UE 5.9.0 checks requested `--memory-warning-mib 20000`. The first run also passed `--max-actions 1` and `--no-uba-detour`. The second run used the revised supervisor and left scheduling to UBT. UBT selected a limit of three parallel actions. In both runs DevKit warned once, UBT found the Editor target up to date, ran zero actions and returned 0. Three module hashes were unchanged. No recovery was pending.

Tests supplied synthetic readings of 1.46 GiB and 340 MiB to the monitor while real subprocesses ran. The supervisor preserved exit codes 0 and 7 without cancellation, retries or recovery holds. We did not induce a system freeze or verify a packaged build. macOS coverage is limited to code CI. We did not run Unreal Engine on Mac.

### Offline CPU analysis in 0.15.0 {#perf-0150}

On Windows, Unreal Insights 5.9.0 exported timestamped CPU and frame events from UE 5.8.4 and 5.9.0 traces. [`ueagent perf`](../Guides/DIAGNOSTICS.md#performance-comparison) reproduced independently calculated timings. It rejected a comparison with mismatched cache conditions.

The [feature change](https://github.com/redtidev1918/UEAgentDevKit/commit/2d5e0ab6a5924df01a9616169a59768326aed794) passed [Windows CI](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/50460894868) and [macOS CI](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/50460894842). For this offline CLI release only, the maintainer waived native UE builds and Editor Automation on Windows x64 and Apple Silicon. This evidence does not establish GPU timing, game binary provenance or a performance improvement.

### Strict acceptance in 0.14.1 {#strict-0141}

This update covers required test completeness and native artifact identity. Release preparation after [candidate 1f43c24](https://github.com/redtidev1918/UEAgentDevKit/commit/1f43c24526d535bdf2b6187dbf9b37563d2d0175) only changed documentation and release records.

| Check | Evidence and scope |
| --- | --- |
| [Windows CI](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/49528805870) | Passed tests, package checks and separate installations of the wheel and source distribution. |
| Windows x64 with UE 5.9.0 | The native C++ AgentDevTestHost ran `DevKit.Observation.ActorLocation` under Editor Automation with NullRHI. The live and offline verdicts were `PASS`, with a `COMPLETE` list and `VERIFIED` artifact identity. Rendering was outside this test. |
| [macOS CI](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/49528805881) | Both attempts for the candidate ended in the queue because hosted runners were unavailable. No test steps ran. |
| [macOS CI on documentation commit b12f030](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/49542442432) | The subsequent automated run passed installed CLI checks and regression tests. It did not run UE. |
| Unreal Engine on Apple Silicon | Unverified. No native build or Editor Automation result was collected on this platform. |

**Both macOS checks were waived for 0.14.1 only.** For later releases, use the [release checklist](../CONTRIBUTING.md#before-release) to select affected platforms and features. [Strict acceptance](../Agent/VERIFICATION.md#strict-automation) still checks required tests and artifact identity.

### Build governance in 0.14.0

| Platform | Measurements and fallback | Evidence limits |
|---|---|---|
| Windows x64 | psutil memory, CPU and processes, GetPerformanceInfo commit, PDH pages and storage counters, volume bus hints | Mock hosts, temporary directories, subprocess and executor log tests. Real UE 5.8/5.9 builds, effective action limits and pressure cancellation remain unverified. |
| Apple Silicon macOS | Available unified memory, OS pressure, swap and diskutil volume attributes. No Windows commit estimate | Mock and fixture CLI coverage. Real UE builds, sampling accuracy and pressure cancellation remain unverified. |

The maintainer waived real UE build acceptance on both platforms for 0.14.0 only. Windows and macOS CI remain required. Older engine and provider results cannot validate these changes. This release aims to reduce high-load risk. It does not establish a fix for system freezes. Do not induce a freeze to test it. See [planning and recovery](../Guides/HYGIENE.md#build-resources).

For rollback, pin `ueagentdevkit==0.13.2` with the original extras in a separate environment. Back up and remove new configuration keys first and restore matching Skills. Honor outstanding holds manually because older clients cannot read this ledger. Maintenance for 0.14.x prioritizes UE and MCP compatibility, build stability, bug fixes and security updates. Reconsider larger modules when a concrete need and maintenance capacity are identified.
