# Storage budgets, caches and Git LFS


```powershell
ueagent hygiene preflight . --peak-gib 4
ueagent hygiene audit .
ueagent hygiene lfs-audit . --verify-content
ueagent hygiene cache-review .
```

The audit commands write JSON reports. If preflight returns `allowed: false`, reduce the peak budget or change the output location. LFS auditing checks local state. Remote recoverability requires a separate download and verification.

`plan` creates a candidate plan. `archive` and `restore` write files. `release` can delete source files and requires `--approve`. Use it after checking the plan, backup and restore. Keep uncommitted assets, evidence and unique files. [Evidence and recovery](/en/Architecture/ARTIFACTS.md)

Check the output volume before large experiments and reuse a disposable host. Keep the final clip, key JSON and logs, and reproduction code. After decoding the clip and checking its hash, remove raw frames that are no longer needed, inactive caches, and reproducible build output. Use remote CI to build Python packages and the docsite when possible.

Default to one current playable local package per project, including its runtime files. Record earlier build SHAs, verification outcomes, and rebuild commands in text. Use frame numbers, pose measurements, and replay inputs when they capture the finding. Keep one representative media artifact when the visible difference matters, and clear duplicate video and raw frame sequences. Retain baselines and reproduction inputs the user explicitly wants.

When the user specifies the Windows Recycle Bin, use it on the original volume. Check volume support and capacity first, then work in small batches and verify that the entries actually appear in the bin. An absent source path or successful API return alone cannot establish recoverability. Stop subsequent batches if entries cannot be verified. Permanent deletion, emptying the bin, and cross-volume moves each require authorization. Report bytes removed from working folders and the measured free-space change separately.
