---
name: ue-editor-connection
description: Connect to an Unreal Editor MCP provider and reuse live editor sessions for Blueprint, AnimGraph, or UMG work.
---

## Reuse first, probe only when needed

- If the target project's Editor is already connected on a verified loopback endpoint and has not restarted, reuse that connection directly (pass `--endpoint URL` to `ueagent scenario`). Do not re-run `ueagent setup`, `ueagent doctor --mcp`, or full provider installation checks when the target environment has not changed.
- Request only the capability you need (`--capability blueprint`, `animgraph`, `editor`, or `umg`) and pass `--no-install` in routine work so local providers are reused without catalog scans.
- Run `ueagent setup` and `ueagent connect PROJECT.uproject --dry-run` only on first setup, after an engine/plugin change, or when connection fails.

## Connection and verification

- Match the project path, editor PID, and listener owner before editing. Close the target editor before `--auto-enable` or plugin installation.
- For UMG, configure the local plugin with `ueagent setup --umg-plugin PATH` once, then pass `--widget /Game/Path/WBP_Name` when reading a widget tree.
- After editing a Blueprint, AnimGraph, or UMG asset, compile and save, then read back the changed property or edge. Stop once the targeted readback confirms the edit; pass `--verbose` only when diagnosing a connection failure.
