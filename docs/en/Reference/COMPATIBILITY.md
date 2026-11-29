# Support matrix

| Environment | Verified |
| --- | --- |
| One Windows x64 workstation, UE 5.8.4, Python 3.14.7 | Named native Automation tests in four projects |
| GitHub Windows runner, Python 3.11 | Python checks and wheel/sdist, without UE |

## v0.3.0 feature parity

The two public repositories own the reusable implementation. The game owns its scenarios, asset paths and assertions. ReleaseGraph checks the [acceptance record](../../Reference/parity-evidence.json) before building the next release or repairing its PyPI publication. The [source comparison](../../Reference/COMPATIBILITY.md) identifies the private implementation, public entry point and verification method for each capability.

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

Historical UE 5.8.4 / Monolith tests sampled Layered Blend weights of 0, 0.5 and 1 in PIE. The sampled lower-body bones stayed fixed while the upper limb interpolated. They also verified Cached Pose references, Apply Additive evaluation and cold readback after graph edits. Reverse transitions, two-point runtime Blend Space sampling and Montage recovery still need dedicated checks.

Historical UE 5.4.4 / PinWright tests covered BPIR incremental edits and rollback, AGIR round trips, UMG event binding, DataTable changes and level readback after restart. The UMG binding reached compile and save. A runtime click awaits verification.
