---
name: ue-project-hygiene
description: Check the output volume, retained evidence and recoverability before a large UE build, recording, copy or cleanup.
---

# Protect project inputs and evidence

Estimate peak temporary space on the actual destination. For an existing output directory run `ueagent hygiene preflight . --peak-gib 4`, replacing 4 with the estimate. Honor the project's reserve and stop a large operation when the budget fails.

For aggressive cleanup, start with the largest reclaimable allocations. Check ownership, version control and active consumers before removing regenerable output in batches. Reuse an accepted clip's decode and digest record when thinning redundant test frames. Restore-test unique inputs before releasing their originals. For a superseded reproducible package, retain its revision, build configuration and acceptance record. Keep the current playable package and any explicitly retained baseline.

A pushed ref, downloadable LFS objects and a restored working copy are separate observations. Record the one actually checked. Finish when the budget and recovery requirements for the current operation are met.

Prefer build intermediates from retired targets over those used for active incremental builds. Before discarding a duplicate staged package, compare every relative file path and content hash with the retained copy. For media edits, keep the inputs named in the cut list and the instructions needed to recreate the export. Measure free space on the same volume before and after cleanup. If the gain falls short of the logical bytes removed, check for surviving hard links and leave sync queues to their owning client.

For ambiguous files, duplicate debug symbols or a restore workspace ready for retirement, follow the [cleanup and recovery guide](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/HYGIENE.html). The installed distribution also includes `share/ueagentdevkit/manual/Guides/HYGIENE.md`.
