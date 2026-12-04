# 磁盘预算、缓存与 Git LFS

## 日常开发与发布候选包

Development 模式默认运行 Scenario 的输入和断言，显式的音视频配置仍然生效。诊断可用 `--mode diagnosis` 和配置中的 `seconds` 采集短片。原生目标通过 UBT 判断哪些源文件需要重编译。保持 DDC、Zen、Cook 和当前目标的 Intermediate 可供 UE 复用。

机器配置为 `%LOCALAPPDATA%/UEAgentDevKit/storage.json`，工程配置为 `Config/UEAgentStorage.json`，两者都是平铺 JSON 对象，工程字段优先。默认硬余量 `reserveGiB` 为 20，建议余量 `targetFreeGiB` 为 50，打包估算 `packagePeakGiB` 为 30。原有两个预算环境变量优先。自动化与打包协调本机同一用户下的受管写入，并在运行期间采样工程、输出和临时卷。卷的净变化包含其他进程写入。

`keepSuccessfulLogs` 默认保留相同工程和用例的两次成功运行的详细日志。结果、失败现场与旧版未登记的日志保留。把 `.keep` 放入要保护的运行或包目录。设置 `autoPruneOwnedScratch` 为 false 可关闭自动回收，`reuseCompatibleLabs` 为 false 可拒绝复用，`recordByDefault` 可调整录制默认值。

1. 执行 `ueagent hygiene package-build MyGame.uproject`。在返回的 stage 中测试候选程序。查询状态用 `ueagent hygiene package-status MyGame.uproject`。
2. 验收人将候选 ID、实际检查和结果写入 JSON，例如 `{"candidate":"<id>","status":"PASS","check":"双端实机进入同一会话"}`。仅在重建输入已核实时添加 `"rebuildVerified":true`。
3. 执行 `ueagent hygiene package-accept MyGame.uproject <id> --evidence acceptance.json`。可加 `--pin` 固定里程碑。默认 `keepPlayablePackages` 为 1。验收后先原子更新 current，再按文件清单回收可重建的旧包和已登记日志。
4. 构建失败或中断后查看同一候选的生命周期、日志和 current。用 `ueagent hygiene package-reject MyGame.uproject <id>` 结束该候选，保留失败现场。工程源码、插件依赖、Git/LFS 和既有外部交付目录由原工程管理。

UBT 的文本日志使用 `-Log=`。UE 5.8 安装版在读取该参数之前轮转共享的 UBA trace。UAT 使用子进程的 `uebp_LogFolder` 和 `uebp_FinalLogFolder`，目标必须是本次运行独占的目录，因为 UAT 启动时可能清空它。Win32 32/33 提示共享或锁冲突，先核对活跃写入者。Win32 5 表示当前执行身份的访问被拒绝。用同一身份检查命名文件的删除访问权、父目录策略和对应时段的安全事件；在具有正常工程构建权限的开发会话复跑同一命令。日志初始化阶段的失败应归为构建环境故障。


```powershell
ueagent hygiene preflight . --peak-gib 4
ueagent hygiene audit .
ueagent hygiene lfs-audit . --verify-content
ueagent hygiene cache-review .
ueagent hygiene volumes .
```

审计命令在报告目录写 JSON。预检的 `allowed` 为 false 时应调低预算或换输出位置。LFS 审计检查本地工作树和对象，远端可恢复性需另行下载并校验。

清理前后，在目标卷上会继续保留的目录执行 `volumes`。NTFS 上可在删除候选文件前运行 `fsutil hardlink list "路径\候选文件"` 查看它的所有文件名。只要其他硬链接仍在，数据就可能继续占用磁盘。上传队列交给同步客户端管理。

按构建目标和配置挑选 OBJ、PCH，保留活跃 Editor 的增量构建缓存。准备删除重复暂存包时，比较两份包的完整相对路径和 SHA-256 清单，覆盖可执行文件、调试符号和 cooked 内容。发现差异就暂停这批操作，清理后再次核对保留包的清单。清理剪辑中间片段前，用逐镜表定位原始视频、音轨和时间记录，并保留剪辑脚本。

`plan` 生成候选计划。`archive`、`restore` 会写文件。`release` 可删除源文件并要求 `--approve`，仅在核对计划、备份与恢复后使用。保留未提交资产、证据和唯一资料。[工程证据与恢复](/Architecture/ARTIFACTS.md)

大型实验前先核对实际输出盘预算，优先复用独立实验工程。验收后保留成片、关键 JSON、日志和复现脚本。确认成片可解码且哈希一致，再清理用不到的原始帧、停用缓存和可重建产物。Python 包和文档站优先使用远端 CI 构建。

默认每个项目保留一份当前可玩的本地打包目录，包含运行所需文件。旧版的提交号、验收结果和重建命令优先记在文本里。能用帧号、姿态数值和复现输入说明的问题，用文本和数据记录。需要展示可见差异时保留一份代表性素材，清理重复视频和逐帧图片。用户点名保留的基线或复现资料按其要求保留。

用户指定 Windows 回收站时，按该方式在原盘处理。先核对卷是否支持回收以及容量限制，再小批量操作并检查回收站中实际出现的条目。源路径消失或 API 返回成功均不足以证明可恢复。条目无法核实时停止后续批次。永久删除、清空回收站和跨盘迁移需要各自的授权。分别报告从工作目录移走的大小与实际可用空间变化。

## 候选文件可能含有唯一资料时

### 强力瘦身与换机

按预计可释放的卷空间排序，优先处理已结束的 Cook、Stage、旧构建和连续测试帧。对已确定来源、无活动进程使用的生成目录，按明确路径批量清理；旧可玩包有可取回的源码和依赖时，留提交号、构建配置、重建命令与验收结果即可。连续测试帧保留覆盖关键事件的样本、输入、日志及已验收成片。评估一次操作的收益时计入新建归档本身的占用。

换机前核对工程描述中的引擎版本、启用插件及二进制依赖，检查启动和构建脚本中的绝对路径、外部工作树、子模块及未提交输入。保留每个项目最新验收包。严格的独立恢复验证用于即将移除的唯一资料或迁移所依赖的唯一备份。已有验证覆盖同一版本时复用其回执，分别记录目录检查、实际构建与运行的范围。

### 容易误删的内容

- 先查文件由谁生成。模型源目录中的 `.obj` 可能是美术原件；插件 DLL 可能是唯一可分发的副本。清理 `Saved` 下的内容前，先核对自动保存、崩溃报告和实验输入。
- 合并重复 PDB 时，比对完整文件的 SHA-256，记录原构建、符号文件原路径和保留位置的对应关系。清理后按记录找到保留的符号，再核对摘要。不同构建可以产生同名 PDB。
- 估算各目标卷的峰值时，要考虑原件、归档和解压验证副本同时存在。同卷归档完成后，按保留归档实际占用的空间计算净回收量。
- 退役恢复工作区前，检查验证过程写入的本机配置、插件诊断等变更。保留唯一改动和恢复记录，再注销或改指仍引用该目录的临时任务。依赖 Git bundle 恢复时，还要还原必要的 LFS 实体、未提交输入和外部插件。对于可玩里程碑，从恢复位置实际启动保留的构建。
