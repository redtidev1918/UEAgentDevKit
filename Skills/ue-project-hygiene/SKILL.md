---
name: ue-project-hygiene
description: Audit an Unreal Engine project's storage and Git/LFS status on Windows.
---

Run `ueagent hygiene audit <project-directory>` and `ueagent hygiene lfs-audit <project-directory>` for local evidence. Run `ueagent hygiene volumes <path>` before and after a storage operation. Use `ueagent hygiene preflight <output-directory> --peak-gib <size>` to estimate space. Account for the source, intermediate output, archive and restoration copies that can exist simultaneously.

Protect tracked data, unique source assets, evidence and active experiments. Verify restoration on a separate path before requesting approval to remove an original. Treat a local Git/LFS result separately from remote availability and recovery.
