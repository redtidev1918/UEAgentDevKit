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

For Win64 UE 5.9 TestHost trials, use `--provider epic-mcp --capability blueprint --asset <known-asset> --epic-preview`. Record the graph readback, editor write, save/reopen and PIE observation independently. Consult the preview evidence before making any support claim. For a running preview, append `--mcp-port PORT` to require the discovered endpoint to match. A mismatch stops before handshake. Check the target editor before retrying. For the second negative control, leave both editors open, stop only the target TestHost MCP service, omit the port and keep the preview flag. Require exit 1 with no probe or outbound connection. Preserve PID and listener ownership before and after. A parsing failure or missing asset cannot establish isolation. Keep default routing, automatic installation and registration outside this preview claim.

[Provider-specific readbacks](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/MCP.html). The installed distribution also includes `share/ueagentdevkit/manual/Guides/MCP.md`.

For Mac UE 5.8 UmgMcp, use the pinned source build on a disposable SSD host. Verify the project and PID via stdio and require `connect --capability umg --widget` to return the expected root. Use the same alias for setup and readback. A transport-only result leaves widget capability unverified.

For Mac HTTP fallback, keep the attempted-provider report and the exact live owner. Use `ueagent inspector` with the verified connect report to snapshot a Provider schema.

Check `ueagent doctor --project PROJECT` before first launch from a new checkout. Resolve reported Git LFS asset pointers through the project hygiene skill before connecting. Keep installation, global initialization and content recovery explicit.
