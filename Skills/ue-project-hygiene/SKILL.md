---
name: ue-project-hygiene
description: Check the output volume, retained evidence and recoverability before a large UE build, recording, copy or cleanup.
---

# Protect project inputs and evidence

Use the same named PIE lab for matching inputs. For a release use `ueagent hygiene package-build MyGame.uproject` and test the returned candidate stage. Promote its ID only after checking the actual executable. Pin irreplaceable builds. A Win32 5 trace preflight failure needs a check of that file's effective delete access. A sharing violation needs a check of active writers.

Estimate peak temporary space on the actual destination. For an existing output directory run `ueagent hygiene preflight . --peak-gib 4`, replacing 4 with the estimate. Honor the project's reserve and stop a large operation when the budget fails.

For aggressive cleanup, start with the largest reclaimable allocations. Check ownership, version control and active consumers before removing regenerable output in batches. Reuse an accepted clip's decode and digest record when thinning redundant test frames: retain all final `MP4`/`MKV` clips, `JSON`/`JSONL` records, key logs, scripts, and 3 representative keyframes (first, middle, last) per frame sequence, then remove the remaining raw frames (`.png`/`.jpg`/`.bmp`/`.tga`/`.exr`), raw framebuffers (`.bgra`), disposable `.utrace` captures, and temporary staged build outputs (`.pdb`, staged `.exe`/`.ucas`/`.utoc`/`.pak` under `Saved` or experiment artifact folders). Remove regenerable UE build and derived caches (`Intermediate` across projects and plugins, `DerivedDataCache`) once editors and builders are stopped, and clear orphaned sync-client staging caches only when the owning client is not running. Restore-test unique inputs before releasing their originals. For a superseded reproducible package, retain its revision, build configuration and acceptance record. Keep the current playable package and any explicitly retained baseline.

A pushed ref, downloadable LFS objects and a restored working copy are separate observations. Record the one actually checked. Finish when the budget and recovery requirements for the current operation are met.

For a removable-drive handoff, stop source writers, check destination capacity against logical input bytes, and write a Store archive directly to the destination when speed takes priority. Test a split set once from its first volume and hash every physical file. Compare existing digests and retain discrepancies. Use the installed cleanup and recovery guide for the verification record.

Prefer build intermediates from retired targets over those used for active incremental builds. Before discarding a duplicate staged package, compare every relative file path and content hash with the retained copy. For media edits, keep the inputs named in the cut list and the instructions needed to recreate the export. Measure free space on the same volume before and after cleanup. If the gain falls short of the logical bytes removed, check for surviving hard links and leave sync queues to their owning client.

For ambiguous files, duplicate debug symbols or a restore workspace ready for retirement, follow the [cleanup and recovery guide](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/HYGIENE.html). The installed distribution also includes `share/ueagentdevkit/manual/Guides/HYGIENE.md`.

On macOS, use the same package candidate commands and test the staged `launcher`. Keep the project, temporary directory, caches and output on the SSD. Verify a restored capture buffer against its archive digest. For Mac scratch release require the approved plan hash and revalidate the archived bytes, file identity and open handles. For Mac package retirement verify the manifest and exclude running bundle processes and open stage files. Use `hygiene volumes` and `hygiene migration SOURCE COPY` to verify a cross-volume copy. Record archive restore and project startup as separate checks.

Use the Mac Asset Registry scan in a closed disposable lab and keep the JSON report and commandlet log together on the SSD.

Use `ueagent hygiene lfs-audit PROJECT --current` before working in a new checkout. It reports pending paths, missing objects and download bytes through official Git LFS. Obtain authorization before `--recover`, which pulls from origin after checking the checkout and cache volumes, then runs read-only integrity verification. Preserve configured authentication and the existing object cache.
