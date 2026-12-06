# Windows and macOS feature parity

Windows x64 and Apple Silicon are first-class targets for this development effort. The v0.10.0 release matrix describes current support. Each row below tracks implementation and acceptance independently. Windows evidence is scoped to the recorded engine, provider and scenario. A blank or pending macOS result is an open acceptance item. CI and fixtures verify regressions and packaging. Native UE features require a real run with logs and a report on each target.

| Windows baseline and public entry points | Platform seam or dependency | macOS implementation and acceptance |
| --- | --- | --- |
| CLI and Skills install, `setup --skills-dir`, packaged manuals | Python wheel, sdist and data files, client Skills directory | CLI and report validation verified on Apple Silicon with the published wheel and PyPI package. Skills exercised in CI. Verify fresh real client loading. |
| Engine and project identity, `doctor`, profiles | Registry, Launcher manifests, editor process probes, PowerShell | Explicit engine and project verified with UE 5.8.4. Launcher manifest discovery is implemented and regression-tested. This machine’s manifest contains neither the active UE 5.8.4 install nor a second mounted UE entry. GUI picker acceptance remains open. |
| File association and desktop entry scripts, `association`, Connect and Test-Play shortcuts | Registry, shell verbs, junctions, cmd and PowerShell | Open. Evaluate macOS Launch Services and native picker. Preserve existing Windows verbs and scripts. |
| Native UBT, `run --native`, `check-report` | UBT entry point, editor binary, process-group cleanup | Real UE 5.8.4 TestHost compiled and linked with Xcode 27.2. `DevKit.Observation.ActorLocation` passed under NullRHI with exported JSON and normal exit. |
| Provider discovery and editor reuse, `doctor --mcp`, `connect` | CIM and TCP owner mapping, PID and argument identity, gateway files, Saved logs | Development branch: verified Epic MCP on UE 5.8.4 with exact project arguments, executable, loopback listener PID, and real connection. Broader provider discovery remains open. |
| Provider activation, installation and fallback, `connect --auto-enable/--build-source/--no-install` | Platform allowlists, Win64 catalog, Build ID, RunUAT, rollback and routing | UmgMcp pinned source installation and Epic-to-Monolith runtime fallback passed on Mac UE 5.8.4. Coverage varies by Provider. |
| Provider registration and transport | Codex and Claude registration, streamable HTTP, stdio, auth files and dynamic ports | Shared protocol and config paths require real client acceptance, exact project attribution and a tool invocation. Cover Epic MCP, Monolith, PinWright, BlueprintMCP, UmgMcp and registered optional providers against their documented capabilities. |
| Editor control and gameplay input, `pie-lab`, `pie`, `scenario`, `uap-lab` | Editor MCP, UnrealAgentPlayer, loopback Remote Control, launch and PID ownership | Apple Silicon UE 5.8.4 ran `pie` through Monolith in rendered PIE. W input moved the default Pawn 839.47 cm, produced 14 frames and tore down the play world. The pinned UAP lab also built both Mac modules, injected W in rendered PIE (1,166.32 cm), and produced video plus a standalone NullRHI trace. A networked two-player rendered PIE run joined a Listen Server with one Client, returned both input-ready Pawns and ended the session. Targeted input and replication assertions remain open. |
| Blueprint, animation graph, animation assets and runtime pose | Provider readbacks, `verify-animation`, exact asset paths and profile data | Open. Compare graph connections, output pose and runtime assertions with Windows evidence. |
| Niagara, UMG, materials, level, data tables/assets, Control Rig | Native Toolsets and third-party provider capability gates | Open. Require real readback for each supported action. Retain per-provider limitations. |
| Asset Registry and Godot PCK inspection, `inspector`, `hygiene assets`, `pck` | Isolated UE commandlet, process guard, Windows path assumptions, offline parser | The Mac Asset Registry commandlet found the saved UMG asset and referencers in an SSD host. Packaged PCK regression remains separate. |
| In-editor screenshot, viewport video and master mix, `setup --capture-project`, `record`, `mux` | Shipped ViewportCapture C++ plugin, UE rendering and audio, FFmpeg | Shared ViewportCapture built and ran in rendered PIE on Apple Silicon UE 5.8.4. Screenshot, decoded H.264/AAC and master-submix silence verified. Source: 107 unique frames at 17.84 fps over about 6 s. Encoded tail triggered the freeze detector and strict engine-frame continuity failed; the movement quality gate remains open. A separate two-cue marker test measured audio 101.7 ms and 28.4 ms behind decoded video onsets. Mac capture-clock scheduling raised the same fixture from 19.74 to 29.83 source fps. The follow-up offsets were 144.4 ms and 28.4 ms. Sync tolerances and dual-platform acceptance remain open. |
| Window discovery and capture, `windows`, `media windows/window/record` | Win32/WGC, macOS ScreenCaptureKit, OBS WebSocket | On Apple Silicon UE 5.8.4, verified exact executable, PID and window ID. OBS delivered 6.2 s at 30 fps with both game sound cues and intervening silence. An opening freeze still needs review. With the recorder kept non-activating, ScreenCaptureKit delivered 181 complete frames, 6.14 s at 29.5 fps, both game sounds and silent intervals. Native and output frame counts matched with monotonic timestamps. Similarity-based freeze flags and external sync remain open. Windows WGC stays experimental. |
| Timeline, paired videos, frame selection, image checks, `timeline`, `compare`, `media analyze/check-frames/compare-video` | FFmpeg/FFprobe, timestamp normalization, evidence manifests and contact sheets | Shared code needs Mac package and real capture acceptance, including audio, ordering, decoded frames and event alignment. |
| Cook, build and Shipping staging, `hygiene package-*` | RunUAT, target platform, app validation, stage locks and atomic acceptance | Apple Silicon UE 5.8.4 compiled, cooked and staged the TestHost. The locally signed ARM64 app launched independently and rendered the template map. Package accept promoted the verified candidate and reject preserved the earlier failure. Retirement refused a running clone of the accepted stage and retired it after exit. Distribution signing remains open. |
| Storage policy, preflight, volume reservation, run and cache lifecycle | Windows handles/locks, UBA trace, cloud and removable volumes, Zen/DDC | SSD preflight and native run verified. Explicit Zen and filesystem DDC overrides verified on SSD. Mac log retention and volume contention have regression coverage. Cross-volume runtime behavior remains open. |
| Audit, LFS protection, dedup, migration, archive, verify, release and restore | Git/LFS, links/reparse points, exclusive file access and allocated size | macOS plan, archive, verify and restore reproduced a real UE capture buffer on SSD with byte and SHA-256 equality. On the SSD the Mac release gate refused an open file, released it after the reader exited and restored the exact frame bytes. Mac package retirement passed on a clone of the accepted app. Cross-volume recovery remains open. |
| Diagnostics and external workflows, multiplayer, Insights, code navigation, graphics timing | Gauntlet, clangd, Insights, D3D12/RenderDoc/ETW/PresentMon | Open. Replay supported cases using UE-native and macOS tools. Record capability-equivalent replacements and unavailable measurements separately. |

## Acceptance and implementation order

Use shared routing, plugin planning, protocol and evidence logic. Give the platform boundary ownership of process identity, executable and module paths, listener ownership, file handles, capture and packaging. A successful protocol handshake only proves the endpoint. Require PID, project, engine and a real tool result before accepting a provider route.

Proceed through provider discovery and installation, editor and asset tools, rendered evidence, Cook and lifecycle operations, then regression and performance. Use the existing macOS and Windows jobs. Retain build and editor logs, report JSON, input configuration and captured evidence on the appropriate test volume. A platform-specific blocker stays in its row with the equivalent candidate and remaining work.

See the [current support matrix](COMPATIBILITY.md) and [historical Windows runtime acceptance](ACCEPTANCE_HISTORY.md).

Use the [Windows runtime regression driver and checklist](WINDOWS_RUNTIME_REGRESSION.md) for final Windows acceptance.

## v0.11.0 milestones

| Milestone | Scope |
| --- | --- |
| M0 | Inventory Windows workflows, dependencies, tests and evidence. |
| M1 | Platform adapters, provider discovery, activation, installation and fallback. |
| M2 | Editor control, Blueprint, AnimBP and Niagara. |
| M3 | Screenshots, recording, audio and visual analysis. |
| M4 | Cook, Shipping, project hygiene, backup and recovery. |
| M5 | Dual-platform real regression, documentation, performance and release. |

Prefer native UE facilities, then mature open source, then a native platform backend when required. Extract a shared boundary when an actual coupling requires it. Account for both platforms when adding future formal capabilities.

## Provider-specific status

| Provider | macOS route and evidence |
| --- | --- |
| Epic MCP | Engine-bundled experimental plugin; Mac editor camera readback verified. Niagara template summary verified on Mac. |
| Monolith | Win64 archive remains in the catalog. The development branch plans a pinned Mac source build. Mac source BuildPlugin succeeded, and the result loaded in an isolated lab. Monolith read the tutorial AnimBP root, blend-space node and output link. Layered blend, state transitions and montage pose probes passed in rendered PIE. Live editor fallback to Monolith passed. Automatic Monolith source installation remains open. |
| PinWright | UE 5.4.4 Win64 archive, dynamic gateway and bearer token; Mac build and authentication open. |
| BlueprintMCP | Pinned UE 5.4 source and stdio bridge; Mac UAT build and TCP bridge acceptance open. |
| UmgMcp | Win64 archive remains in the catalog. On Apple Silicon UE 5.8.4, the pinned 1.0.12 source installed, loaded and registered through an isolated Codex configuration. A real stdio tool session created a VerticalBox and TextBlock, wrote and read Text, and saved the Widget Blueprint. The DevKit CLI read the saved tree after restarting UE with a new PID. |
| Nwiro | Commercial distribution; Mac vendor availability or equivalent route needs verification. |
| GeneralBlueprint | User-installed provider; distribution rights and Mac runtime unverified. |

## Epic MCP runtime coverage on macOS

Engine is Epic UE 5.8.4 (CL 58902052), Apple Silicon, disposable TestHost. Coverage is per operation.

| Capability | Windows comparison | Mac evidence and next acceptance |
| --- | --- | --- |
| Transport and project ownership | Epic HTTP discovery and targeted client attachment | Live editor argument, executable, listener PID, protocol initialization and three meta-tools verified. |
| Viewport camera | Epic EditorAppToolset camera readback | Real GetCameraTransform returned location, rotation and scale in NullRHI and rendered editor sessions. |
| Editor state, logs, object, actor and scene | Epic and other providers cover different operations | Toolsets advertised. Verify each needed read/write and PIE operation on real project state. |
| Blueprint | Monolith and compatibility providers cover graph readback | Epic BlueprintTools created an Actor Blueprint and a function graph, added the ParityCount variable, compiled and saved the asset. A new editor process read the same graph and variable. Connected execution edges and gameplay remain open. |
| AnimBP | Monolith supplies node-level graph and runtime animation queries | Epic listed AnimGraph and EventGraph on the installed TutorialTPP AnimBP; its graph DSL read returned empty. Monolith then verified the root output link and both graph nodes. The layered blend, state machine and montage acceptance scenarios each passed in rendered PIE. |
| Niagara | Windows has a scoped native Niagara Toolset workflow | Engine ships NiagaraToolsets. Cold launch with automatic plugin activation and GetSystemSummary verified on the DirectionalBurst template (two emitters). Created a project-owned system, read its emitter topology, changed Spawn Count from 20 to 47, confirmed UpToDate and saved. A new editor process read back 47. |
| UMG | UmgMcp widget-tree reads and writes | UmgMcp macOS verified on a disposable Widget Blueprint. See the provider row. |
| Data tables, assets, materials, skeletal and static meshes, curves, textures, strings | Per-provider capability catalog | Epic toolsets advertised in this host. Actual results and edits pending. |
| Provider install, fallback and client registration | Pinned Windows catalog and capability gates | Apple Silicon verified UmgMcp source install and live editor fallback from an unavailable Epic endpoint to Monolith. The fallback read back a graph, registered in an isolated Codex configuration and responded to a tool call through the registered URL. Invocation from a Codex agent session remains open. |
