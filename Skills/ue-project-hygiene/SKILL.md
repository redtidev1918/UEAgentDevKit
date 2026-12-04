---
name: ue-project-hygiene
description: Check the output volume, retained evidence and recoverability before a large UE build, recording, copy or cleanup.
---

# Protect project inputs and evidence

Estimate peak temporary space on the actual destination. For an existing output directory run `ueagent hygiene preflight . --peak-gib 4`, replacing 4 with the estimate. Honor the project's reserve and stop a large operation when the budget fails.

Before cleanup, identify running processes, tracked files, LFS objects, unique assets and retained evidence. Decode the final clip and verify its digest before releasing raw frames. Verify recovery to a separate location before removing an original.

A pushed ref, downloadable LFS objects and a restored working copy are separate observations. Record the one actually checked. Finish when the budget and recovery requirements for the current operation are met.

[Archive, restore and retention](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/HYGIENE.html). The installed distribution also includes `share/ueagentdevkit/manual/Guides/HYGIENE.md`.
