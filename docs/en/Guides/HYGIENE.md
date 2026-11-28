# Storage budgets, caches and Git LFS


```powershell
ueagent hygiene preflight . --peak-gib 4
ueagent hygiene audit .
ueagent hygiene lfs-audit . --verify-content
ueagent hygiene cache-review .
```

The audit commands write JSON reports. If preflight returns `allowed: false`, reduce the peak budget or change the output location. LFS auditing checks local state. Remote recoverability requires a separate download and verification.

`plan` creates a candidate plan. `archive` and `restore` write files. `release` can delete source files and requires `--approve`. Use it after checking the plan, backup and restore. Keep uncommitted assets, evidence and unique files. [Evidence and recovery](/en/Architecture/ARTIFACTS.md)
