---
name: ue-editor-connection
description: Connect an installed Unreal Editor provider and verify Blueprint, AnimGraph and UMG operations.
---

Run `ueagent setup`, then `ueagent connect PROJECT.uproject --dry-run`. Select the required capability and inspect the candidate attempts before using `--auto-enable`. The connection command can install a pinned open-source package from its supported catalog, or try another compatible provider when the preferred one is unavailable. Use `--no-install` to require locally installed providers. Connect from the intended Agent client. Match the project path, editor PID and listener owner. For UMG, install the licensed plugin and configure its matching frontend with `ueagent setup --umg-plugin PATH`. Pass `--widget /Game/Path/WBP_Name` to read an existing widget tree.

Inspect the selected provider's live schema. For a Blueprint, read an event and its outgoing edge. For an AnimGraph, read the Output Pose source, state machine and connected pins. For UMG, read the root and a named child. Test changes in a disposable project, compile and save the asset, then reopen and check the edited property or edge. Record client calls, independent SDK results and runtime assertions separately.
