---
name: ue-editor-connection
description: Identify or reuse the Unreal Editor instance and provider for a Blueprint, AnimGraph, UMG or Niagara edit.
---

# Connect to the intended editor

Reuse a verified endpoint while the project and PID still match. On first connection or after restart, preview the route with `ueagent connect MyGame.uproject --capability blueprint --dry-run`. Substitute the required capability. Match project path, PID and listener before writing.

Use `--no-install` to select an existing provider. A reachable endpoint only establishes transport. Read a known property, graph edge or widget from the requested asset. After editing, compile, save and read back the same value. If behavior changed, exercise its actual game consumer.

For an explicitly authorized Mac source build of a pinned provider, plan with `--build-source --dry-run` and use a disposable project on the SSD. Check the build log and live tool result separately.

Use the development [platform parity matrix](https://redtidev1918.github.io/UEAgentDevKit/en/Reference/FEATURE_PARITY.html) to check which individual operations have real evidence. A camera readback covers that operation.

Stop probing when identity and capability are established. If readback fails, retain the provider and error stage and use its diagnostic instructions.

On Win64 UE 5.9 with Codex, use ordinary `ueagent connect PROJECT` for an Epic viewport read. Use `ueagent connect PROJECT --capability blueprint --asset /Game/Folder/BP_Name` for a known Blueprint with engine BlueprintToolsets enabled. Check verified_capabilities and exact graph references. Report CLI registration separately from a real tool call in a fresh Codex session. Registration requires verified readback and can be suppressed with --no-register. Do not install 5.8 plugins or infer support for other toolsets.

Keep `--provider epic-mcp --epic-preview` for isolated Blueprint diagnostics without installation or registration. Only that mode accepts --mcp-port as an assertion on a running target. Check the owning PID before and after. Test the ordinary route separately with only the foreign listener active. Require exit 1 and no probe, socket connection or fallback. Keep readback, editing, save/reopen and PIE evidence separate.

[Provider-specific readbacks](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/MCP.html). The installed distribution also includes `share/ueagentdevkit/manual/Guides/MCP.md`.

For Mac UE 5.8 UmgMcp, use the pinned source build on a disposable SSD host. Verify the project and PID via stdio and require `connect --capability umg --widget` to return the expected root. Use the same alias for setup and readback. A transport-only result leaves widget capability unverified.

For Mac HTTP fallback, keep the attempted-provider report and the exact live owner. Use `ueagent inspector` with the verified connect report to snapshot a Provider schema.

Check `ueagent doctor --project PROJECT` before first launch from a new checkout. Resolve reported Git LFS asset pointers through the project hygiene skill before connecting. Keep installation, global initialization and content recovery explicit.
