---
name: ue-editor-connection
description: Identify or reuse the Unreal Editor instance and provider for a Blueprint, AnimGraph, UMG or Niagara edit.
---

# Connect to the intended editor

For a UE session, follow the [local experience instructions](../ue-project-hygiene/SKILL.md) for `EXPERIENCE.md`. Reuse verified facts about this host’s editor installations, connection routes and compatibility. Revisit previous failures when the version or provider changes. Treat notes as optional advice only.

Let UBT schedule compilation and the OS manage memory. Follow the [resource guide](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/HYGIENE.html#build-resources) in `share/ueagentdevkit/manual/Guides/HYGIENE.md` for managed builds, native commands and generated scripts. Preview a target with `ueagent resources plan PROJECT --target TARGET` when needed. Apply only user-requested action limits. Preserve disk, project identity and write-conflict checks. Never bypass a real conflict.

Treat memory readings, other applications’ CPU load and missing samples as diagnostics. Never use them to block, stop, lock, throttle, retry or require approval. Do not reclaim another application's memory or change global UBT or OS settings. A direct build can request `--memory-warning-mib N`.

After compiler errors or confirmed cancellation, build again without unlocking. A failed verification limits acceptance only. For a reported freeze, lost supervision or uncertain process exit, preserve the logs and inspect `ueagent resources status`. Check `approval_required` and confirm that writers have stopped. Obtain explicit approval before acknowledging the specific incident. Do not repeat an approval after acknowledgement.

On macOS, run `ueagent doctor` before launching a newly installed engine. Resolve any `Not executable` error for UnrealEditor or ShaderCompileWorker before troubleshooting MCP. Verify the named file and volume permissions first.

For a temporary viewport read on Windows UE 5.8.4 or 5.9.0, or Apple Silicon UE 5.9.0, with Epic MCP and EditorToolset enabled, run `ueagent connect MyGame.uproject --capability editor --provider epic-mcp --no-install --no-register --verbose`. Confirm the project, PID, listener and `viewport.verified` before using `viewport.transform`.

For a Blueprint task, select the requested asset directly. On UE 5.9 with Codex, include `--capability blueprint --asset /Game/Folder/BP_Name` even when planning with `--dry-run`. Substitute an existing asset. A dry run only describes the route. Recheck ownership on restart and before writing.

Use `--no-install` to select an existing provider. A reachable endpoint only establishes transport. Read a known property, graph edge or widget from the requested asset. After editing, compile, save and read back the same value. If behavior changed, exercise its actual game consumer.

For an explicitly authorized Mac source build of a pinned provider, plan with `--build-source --dry-run` and use a disposable project on the SSD. Check the build log and live tool result separately.

Use the development [platform parity matrix](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/FEATURE_PARITY.html) to check which individual operations have real evidence. A camera readback covers that operation.

Stop probing when identity and capability are established. If readback fails, retain the provider and error stage and use its diagnostic instructions.

On Win64 UE 5.9 with the default Codex route, enable the engine’s BlueprintToolsets for graph reads. Check `verified_capabilities` and exact graph references in `graph.graphs`. Report CLI registration separately from a real tool call in a fresh Codex session. Registration requires verified readback and can be suppressed with --no-register. Do not install 5.8 plugins or infer support for other toolsets.

Keep `--provider epic-mcp --epic-preview` for isolated Blueprint diagnostics without installation or registration. Only that mode accepts --mcp-port as an assertion on a running target. Check the owning PID before and after. Test the ordinary route separately with only the foreign listener active. Require exit 1 and no probe, socket connection or fallback. Keep readback, editing, save/reopen and PIE evidence separate.

[Provider-specific readbacks](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/MCP.html). The installed distribution also includes `share/ueagentdevkit/manual/Guides/MCP.md`.

For Mac UE 5.8 UmgMcp, use the pinned source build on a disposable SSD host. Verify the project and PID via stdio and require `connect --capability umg --widget` to return the expected root. Use the same alias for setup and readback. A transport-only result leaves widget capability unverified.

For Mac HTTP fallback, keep the attempted-provider report and the exact live owner. Use `ueagent inspector` with the verified connect report to snapshot a Provider schema.

Check `ueagent doctor --project PROJECT` before first launch from a new checkout. Resolve reported Git LFS asset pointers through the project hygiene skill before connecting. Keep installation, global initialization and content recovery explicit.

On Apple Silicon UE 5.9, treat Epic MCP as experimental. Check the completed engine with `doctor` first. Use `--no-install --no-register` for the first read and verify the matching PID, loopback listener and requested viewport or graph.
