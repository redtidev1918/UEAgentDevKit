---
name: ue-editor-connection
description: Connect to an Unreal Editor MCP provider and reuse live editor sessions for Blueprint, AnimGraph, UMG, or Niagara work.
---

## Reuse first, probe only when needed

- If the target project's Editor is already connected on a verified loopback endpoint and has not restarted, reuse that connection directly (pass `--endpoint URL` to `ueagent scenario`). Do not re-run `ueagent setup`, `ueagent doctor --mcp`, or full provider installation checks when the target environment has not changed.
- Request only the capability you need (`--capability blueprint`, `animgraph`, `editor`, `umg`, or `niagara`) and pass `--no-install` in routine work so local providers are reused without catalog scans.
- Run `ueagent setup` and `ueagent connect PROJECT.uproject --dry-run` only on first setup, after an engine/plugin change, or when connection fails.

## Connection and verification

- Match the project path, editor PID, and listener owner before editing. Close the target editor before `--auto-enable` or plugin installation.
- For UMG, configure the local plugin with `ueagent setup --umg-plugin PATH` once, then pass `--widget /Game/Path/WBP_Name` when reading a widget tree.
- For Niagara on UE 5.8.4, request `--capability niagara --no-install --asset /Game/FX/NS_Example`. Confirm `niagara.verified` and the matching PID. Use Epic's live `describe_toolset` for `NiagaraToolsets.NiagaraToolset_System` before editing. Save in the stock editor, restart and read the changed stack and renderer again.
- After editing a Blueprint, AnimGraph, or UMG asset, compile and save, then read back the changed property or edge. Confirm the asset can be opened and edited in the intended Unreal editor and that the real map, defaults or runtime loader references it. For generated assets, preserve intentional manual overrides.
- Readback confirms that the edit persisted. For behavior changes, run the actual consumer in the appropriate PIE, Standalone or packaged path and verify that the edit takes effect. Check soft references and Cook when the delivery relies on them. Use `--verbose` when investigating connection failures.
