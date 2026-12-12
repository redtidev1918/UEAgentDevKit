# Historical runtime acceptance

Each section records its original scope and date. For current support, consult the [current matrix](COMPATIBILITY.md).

## 2026-12-12 · External UE-MCP edit of an existing AnimGraph {#upstream-animgraph}

Win64 UE 5.9.0 (Build ID 61469031), UE-MCP CLI and bridge 1.4.16, Node.js 26.14.0. A local MCP client called upstream directly over stdio on a backed-up C++ project copy. [Reproduction steps](../Guides/MCP.md#upstream-animgraph)

| Stage | Observed result |
| --- | --- |
| Connect | Verified project path, instance ID, editor process and loopback listener on both launches. The port stayed the same while the process and instance changed. |
| Read | Found 45 nodes in the existing AnimGraph. Identified the Yaw source and two pose links on Rotate Root Bone. |
| Write | Disconnected the single Yaw input and set its default to 25°. Both pose links remained. |
| Compile and save | Blueprint compiled with zero errors and warnings. Saving the individual asset cleared its dirty flag. |
| Reload | The same 45 node GUIDs were present. The target retained exactly the two expected links and Yaw was 25°. |
| PIE | In offscreen PIE, component-space root yaw changed from 0° to 25° on the target across repeated samples. The control stayed at 0°. |

DevKit `0cd7310` then ran one existing native animation test on the same copy. The binary-only install exited 1 at UBT because the `UE_MCP_BridgeStatus` module definition was missing. The retry used the same version with `--install both` and disabled adaptive unity builds in the copy.

- `run --native` built successfully and exited 0 with one successful Editor Automation test (NullRHI). That test checked pose and camera isolation. The 25° change was measured separately in PIE.
- On the same report, `check-report` returned `PASS` (0) for the actual name and `NOT_RUN` (1) for a missing child test. The caller still needs to supply the correct run’s report.

The offset served as a diagnostic. No manual graph edits were needed. Editor shutdown initially refused and succeeded after confirming exclusive use. New links, other node types, visual quality, concurrent editors and an independent Codex session remain untested.

## Runtime acceptance

Use six labels in handoffs: researched, Skill guidance, installed, interface exercised, verified on a real UE project, formally delivered. Mark delivery against a published version and its installation check.

| Scope | Highest observed evidence |
| --- | --- |
| External window | OBS 33.0.3 Game Capture recorded five seconds of a packaged D3D12 Development game at 960×540. The title-bound CLI waited for the muxer, decoded and hashed the clip. A separate Shipping process refused Game Capture. Explicit WGC returned no surface on that host. |
| PresentMon | Installed. The account lacked permission to start ETW. Have the operator grant Performance Log Users membership and start a new sign-in session, then retest the selected PID. Presented frame intervals remain unknown. |
| Real-time A/B | Same rendered match, input and settings, simulation frames 158–415. Adjacent engine samples had median/P95 wall intervals of 28.48/35.15 and 28.68/43.75 ms. Median game deltas were 28.38 and 28.90 ms. Median GPU queries were 3.25 and 3.07 ms. Headless Insights exported 1,297 and 1,264 GameThread Tick events across the whole processes, with medians of 16.70 and 20.91 ms. Background work varied between runs. |
| D3D12 capture | The native UE plugin captured a gameplay frame. At 50% screen percentage, RenderDoc 1.47 showed 16 viewport settings at 480×270 and one at 960×540. The 960×540 thumbnail shows softened ground detail and sharp HUD text. This controlled reproduction identifies reduced scene resolution as a contributor. |
| Native multiplayer | Packaged Development BootTest passed. The stock listen-server node started three processes. A game-owned probe verified two owners moving, authority samples and remote displacement before signalling completion. Both client assertions and Gauntlet exit passed. |
| C++ navigation | A complex gameplay class resolved its Tick definition across files, 63 references and its engine base class. StaticClass resolved to the UE macro, and a generated UHT wrapper resolved to its gameplay implementation. The editor target completed 160 UBT actions successfully despite clangd diagnostics. |
| Supply chain | Gitleaks 8.30.1 scanned the 59 commits reachable from the tested public main revision with zero findings. |


## First extension pass · 2026-12-04

Windows x64, UE 5.8.4. These are optional workflows. See [runtime diagnostics](../Guides/DIAGNOSTICS.md) for invocation and [third-party notices](https://github.com/redtidev1918/UEAgentDevKit/blob/main/THIRD_PARTY.md) for licenses.

| Implementation and entry | Observed result and scope |
| --- | --- |
| UE UBT/UHT and LLVM clangd | The editor target produced 702 compilation entries. clangd 19.1.5 built the module entry AST with zero errors. A second toolchain reported a builtin conflict and refactoring self-check errors on the game mode. |
| UE Insights trace and CSV export | 8,274 timer statistics rows exported from the D3D12 replay. Fixed-step capture does not measure player frame pacing. |
| Project multiplayer test and UE network emulation | One dedicated server process and two clients, 75 ms lag and 2% loss. The test checked authority, remote motion, corrections and disconnect with editor binaries and NullRHI. Gauntlet and packaged reconnection need separate acceptance. |
| Project packaged listen-server test | Development package with one host and two rendered D3D12 clients. Captured 110 and 105 source frames, 9.824 s overlap. Both local game mixes contained sound. The full paired video and a 6.79 s export aligned to client 2 audio decoded successfully. |
| Editor Python and Asset Registry | Returned 54 game skeletal meshes. Loaded one mesh and read its actual skeleton reference and material slots. |
| DevKit media and FFmpeg/FFprobe | Two viewport replays, 60 sampled frames each, encoded at 20 fps. Verified labels, clock, trim, concatenation, decode, contact sheets and digests. Both runs shared gameplay inputs and a starting simulation frame. |
| Win32 and FFmpeg gfxcapture | Resolved the exact packaged EXE, PID and HWND. Windows refused capture (0x80070005). Experimental. A screen-coordinate crop can collect other windows. |
| restic 0.20.0 | Local snapshot, full data check and separate restore produced matching SHA-256 for a test input. Remote backends need separate verification. |
| PresentMon and RenderDoc | PresentMon 1.8 stopped at the ETW permission check. RenderDoc is guidance for manual diagnosis. |

The development workflow skill is Markdown and installs with the CLI. Projects opt into Learning First, a local documentation site and multiplayer workflow as needed. The skill works without Node.js, VitePress or multiplayer. [Install and upgrade](../Agent/GETTING_STARTED.md)

| Environment | Verified |
| --- | --- |
| One Windows x64 workstation, UE 5.8.4, Python 3.14.7 | Named native Automation tests in four projects |
| GitHub Windows runner, Python 3.11 | Python checks and wheel/sdist, without UE |

## Niagara · Windows x64 / UE 5.8.4

Verified on the Epic endpoint: PID matching, system and emitter readback, system creation from a template, emitter add and remove, stack inputs and user parameter links, and a Sprite Renderer edit. The isolated system's Spawn Count changed from 20 to 47 and returned 47 after compile, save and restart. A missing asset keeps the attributed endpoint and reports `asset-read` without passing the Niagara capability probe. [Editing exercise](../Guides/MCP.md#edit-a-niagara-system-with-epics-toolset)

## v0.3.0 feature parity

The two public repositories own the reusable implementation. The game owns its scenarios, asset paths and assertions. ReleaseGraph checks the [acceptance record](/Reference/parity-evidence.json) before building the next release or repairing its PyPI publication. The [source comparison](../../Reference/COMPATIBILITY.md) identifies the private implementation, public entry point and verification method for each capability.

| Surface | Runtime evidence on UE 5.8.4 |
| --- | --- |
| Editor connection | Cold-started a generated project, read the Epic camera, an ordinary Blueprint and an AnimGraph. Registered HTTP endpoints and a separately installed stdio bridge in an isolated Codex configuration. |
| Asset edits | Created and connected a Blueprint event, compiled and saved it, then read back the edge. Added a state machine and Slot, changed a Blend Space axis and read back the changes. Codex created a widget tree and read the edited text after compiling and saving. |
| Play and Automation | A public fixture passed native Automation. The same rendered input produced 0 cm before the Blueprint edit and 1600 cm after it. |
| Real project and media | Codex read a real game widget tree. A new 10.005 s recording yielded 265 frames and a 48 kHz stereo mix, with 1.00017 game seconds per wall-clock second. The installed CLI extracted a frame and the audio. The encoder separately reconstructed a 10.496 s archived clip. A separate portable OBS instance recorded 3.80 s from a named fixture scene, with a decodable frame and audio. |
| Hygiene and diagnostics | Verified archive, approved release and byte-identical restore on Windows. Queried the target editor's native window and Epic toolsets through MCP Inspector. |

On UE 5.4.4 the adapter enabled PinWright and cold-started the project. An authenticated SDK client created and saved a Blueprint. A separate Codex app-server used its registered bearer variable to read back BeginPlay and ConstructionScript. The wheel and Windows file picker were exercised in an isolated tool installation on the same workstation. Fresh Windows acceptance is pending. Commercial editor plugins are installed separately.

### Downstream migration

The v0.3.0 wheel and sdist matched the published GitHub and PyPI SHA-256 digests. A new tool directory on the same workstation was populated from PyPI. Setup found all four dependencies, and the installed CLI verified a passing native Automation report. [Release run](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/46179692927)

The private CLI, launcher and game recording scenario call the public CLI. The private MCP submodule pins public commit `1e1f19a`. RingCraft uses the public disk preflight. RingCraft and HexKingdom own their timeline profiles under `Tools/UEAgent`. The installed CLI indexed 71 frames and seven screenshots for the first project and seven event-labelled screenshots for the second, whose source contains no frame numbers. Private DevKit `8b2fd94` retired duplicate helpers, capture plugin and generic tests. Private MCP `9485796` forwards its historical entry points to public MCP. A fresh private checkout initialized both public dependencies and ran disk preflight. A new isolated real-game run produced 334 frames over 10.496 s with 48 kHz stereo audio and passed six project assertions. An independent Windows installation with only UE remains unverified. The maintainer removed that specific v0.3.0 release gate.
## MCP provider installation and readback

The source audit compared DevKit `2088079`, private DevKit `c60ed06`, Editor MCP `cc38be1` and private Editor MCP `9485796`, including the routing matrix, launcher and activation scripts, animation acceptance criteria and recording evidence.

| Provider | License and upstream | Install path |
| --- | --- | --- |
| PinWright | [MIT](https://github.com/PinWright/pinwright-ue/blob/v1.0.0/LICENSE) | Pinned Win64 1.0.0 for UE 5.4. Package hash and Build ID checked. |
| Monolith | [MIT](https://github.com/tumourlove/monolith/blob/v0.25.0/LICENSE) | Pinned [0.25.0](https://github.com/tumourlove/monolith/releases/tag/v0.25.0). Automated install, activation and readback exercised on UE 5.8.4. UE 5.7 has an upstream package and awaits local runtime verification. |
| BlueprintMCP | [MIT, pinned revision](https://github.com/Hal-cell/unreal-blueprint-mcp/tree/84ed184e8db3116e167dc6c3d2b1e9a1a52ddcd9) | Opt-in UAT source build for UE 5.4 with locked uv stdio dependencies. Verified loopback connection and 122 K2 nodes. |
| UmgMcp | [MIT](https://github.com/winyunq/UnrealMotionGraphicsMCP) | Pinned Win64 1.0.12 for UE 5.8. Package hash and Build ID checked. |
| Epic MCP | Unreal Engine terms | Discover and enable the bundled module. Confirm editor capability with a viewport query. |
| Nwiro Integration Kit | [Paid vendor distribution](https://nwiro.ai/integration-kit) | Detect the user's install, check compatibility and connect to its running endpoint. |
| GeneralBlueprintMCP | [Source visible](https://github.com/cc8887/GeneralBlueprint), redistribution permission unverified | Use the local install and its Epic toolset. Historical AnimLang evidence covers a subset of cases. |

On IronVolley with UE 5.8.4, Monolith returned 8 nodes from an engine Blueprint and 42 EventGraph nodes plus 6 connected AnimGraph nodes from the project's animation Blueprint. A direct request to verify AnimGraph through Epic MCP alone exited with code 1 and retained the base editor connection evidence. See the [CLI reference](CLI.md) and the [full animation acceptance checklist](../../Reference/COMPATIBILITY.md).

Historical UE 5.8.4 / Monolith tests covered three Layered Blend weights, the forward state transition, Cached Pose references, Apply Additive evaluation, and readback after restarting the editor. Runtime Blend Space sampling at two points still awaits verification.

### PIE animation rechecks

Windows, UE 5.8.4 and Monolith 0.25.0. In a separate IronVolley copy, the test built an AnimBP from the engine's tutorial skeleton and clips. It compiled without errors, was saved, and was sampled in PIE through Monolith. All three checks used the new fixture AnimBP.

| Check | Observed result |
| --- | --- |
| Layered Blend Per Bone | At weights `0 → 0.5 → 1`, the right hand moved `0 / 4.26 / 8.68 cm` from baseline. The pelvis and left foot each stayed within `0 cm` of baseline. |
| Bidirectional state transition | Sampled `Idle → Move → Move → Idle`. Clearing the forward condition kept Move active. Triggering the return condition restored Idle. |
| Montage playback and recovery | A 1.833-second asset played through `DefaultSlot` with 0.18-second blend-in and 0.20-second blend-out settings. Ten active samples showed up to 15.99 cm of right-hand displacement. After natural completion, the montage cleared and all three sampled bones returned to baseline with 0 cm maximum error. |

Monolith's `create_montage_from_sections` produced a zero-duration asset on the initial run. The passing test used UE's native `AnimMontageFactory` to create the asset and Monolith to configure the blend timings and sample runtime state.

Historical UE 5.4.4 / PinWright tests covered BPIR incremental edits and rollback, AGIR round trips, UMG event binding, DataTable changes and level readback after restart. The UMG binding reached compile and save. A runtime click awaits verification.

## Project scenarios and recording

The [Scenario command](./PROJECT_PROFILE.md#scenario) was exercised in a separate copy of IronVolley at `ea0544f` on Windows with UE 5.8.4 and Monolith 0.25.0. It launched battlefield PIE in the initialized editor, injected W through PlayerController, and stopped its PIE session afterward. See the [run evidence](/Reference/scenario-evidence.json).

| Check | Observed result |
| --- | --- |
| Pawn and input | The pawn class matched, idle displacement was 0 cm, and holding W moved it 263.55 cm. All three assertions passed. |
| Recording and audio | 8.00 seconds, 184 source frames, 23.05 source FPS, and 1.019 game seconds per wall-clock second. Both MP4 and 48 kHz stereo WAV were generated. The battlefield sample had an audio RMS of 0. |
| Artifacts and failure reporting | The run collected raw frames, assertions, events, video, and audio with an artifact manifest. A background recording at roughly 3 FPS failed the scenario's 8 FPS gate. |
