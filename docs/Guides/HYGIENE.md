# 磁盘预算、缓存与 Git LFS


```powershell
ueagent hygiene preflight . --peak-gib 4
ueagent hygiene audit .
ueagent hygiene lfs-audit . --verify-content
ueagent hygiene cache-review .
```

审计命令在报告目录写 JSON。预检的 `allowed` 为 false 时应调低预算或换输出位置。LFS 审计检查本地工作树和对象，远端可恢复性需另行下载并校验。

`plan` 生成候选计划。`archive`、`restore` 会写文件。`release` 可删除源文件并要求 `--approve`，仅在核对计划、备份与恢复后使用。保留未提交资产、证据和唯一资料。[工程证据与恢复](/Architecture/ARTIFACTS.md)

大型实验前先核对实际输出盘预算，优先复用独立实验工程。验收后保留成片、关键 JSON、日志和复现脚本。确认成片可解码且哈希一致，再清理用不到的原始帧、停用缓存和可重建产物。Python 包和文档站优先使用远端 CI 构建。
