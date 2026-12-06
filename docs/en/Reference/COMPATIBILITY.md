# Current support matrix

Use Python 3.11+. The existing workflows and runtime evidence in the table below apply to Windows x64. The [historical acceptance record](ACCEPTANCE_HISTORY.md) preserves the engine versions, inputs, measurements and exceptions.

## Apple Silicon preview

| Capability | Support and evidence |
| --- | --- |
| CLI install, explicit project and engine inspection, disk preflight | Covered by macOS CI. The real TestHost acceptance procedure also checks project identity and tool paths. |
| Native Editor Automation and report validation | Verified on Apple Silicon with Epic UE 5.8.4 and Xcode 27.2. The native TestHost compiled, `DevKit.Observation.ActorLocation` returned `Success` with zero errors or warnings, and the CLI validated the exported report. Scope is Editor Automation / NullRHI. macOS CI uses a fixture for Python orchestration. See the [acceptance procedure](../Guides/ENVIRONMENT.md#macos-apple-silicon). |
| Automatic MCP discovery and installation, window capture, Windows file associations and Shipping packaging | Use the existing Windows workflows. |

## Windows x64

| Capability | Delivery and evidence | Boundary |
| --- | --- | --- |
| Project discovery, profiles, native Automation, report validation | Built-in CLI | Use a named test available in the selected project and build. |
| Editor operations | Optional MCP providers | Verify the requested capability on the editor that owns the project. See the provider table below. |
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

## Engine and provider compatibility

| Environment | Exercised route |
| --- | --- |
| UE 5.8.4 | Epic MCP and Niagara toolsets for native Niagara readback and edits. Monolith for supported Blueprint, AnimGraph and runtime animation queries. UmgMcp for project-bound widget operations. |
| UE 5.4.4 | PinWright local HTTP route and Blueprint readback. The optional BlueprintMCP stdio bridge has separate installation and coverage. |
| Other engine builds or commercial integrations | Detect an installed compatible provider. Read back the actual requested asset or graph before accepting support. |

The [editor guide](../Guides/MCP.md) covers provider selection. The [diagnostics guide](../Guides/DIAGNOSTICS.md) covers permissions and recovery. The [dependency notices](https://github.com/redtidev1918/UEAgentDevKit/blob/main/THIRD_PARTY.md) identify separate installations and licenses.
