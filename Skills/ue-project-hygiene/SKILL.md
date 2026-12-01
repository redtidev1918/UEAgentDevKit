---
name: ue-project-hygiene
description: Guard disk space, Git/LFS integrity, and cleanup before large UE builds, copies, or recordings.
---

## When to run

- Skip full hygiene audits during small incremental edits when free space is healthy.
- Run `ueagent hygiene preflight <output-directory> --peak-gib <size>` before large builds, copies, recordings, or packaging.
- Run `ueagent hygiene audit <project-directory>` and `ueagent hygiene lfs-audit <project-directory>` at milestones, before cleanup, or when disk/LFS anomalies appear.
- Run `ueagent hygiene volumes <path>` before and after large storage operations.

## Protections (never bypass)

- Protect tracked data, unique source assets, kept evidence, and active experiments.
- Verify restoration on a separate path before requesting approval to remove an original.
- Treat local Git/LFS checks separately from remote availability and recovery.
- Default to one playable local package per project. Record old versions and diagnosis findings in text and keep representative media where visual evidence matters.
- Honor the requested disposal method. Verify Windows Recycle Bin entries in small batches and stop if recovery cannot be confirmed. Report free-space change separately.
