# 磁盘预算、缓存与 Git LFS

## 构建资源与异常恢复 {#build-resources}

从 0.16.0 起，操作系统管理内存，UnrealBuildTool（UBT）决定编译并发数。DevKit 调用构建工具、组织后续步骤、核验产物并记录诊断数据。常规构建无需配置资源策略。

直接编译一个目标时，使用 `ueagent resources build MyGame.uproject --target MyGame`。`run --native` 会先调用 UBT 检查增量构建。以下命令只读，不启动 UE。

```sh
ueagent resources plan MyGame.uproject --target MyGame
ueagent run --native --project MyGame.uproject --test MyGame.Smoke --dry-run
ueagent hygiene package-build MyGame.uproject --dry-run
ueagent resources status
ueagent resources history
```

### 如何看待资源告警

构建计划默认记录可用内存。看到一次低读数，不等于机器卡死。DevKit 不会因为 CPU 负载、内存压力、提交内存占用、其他程序的内存占用或采样缺失而拒绝启动、降并发、结束进程、加锁、重试或要求审批。冷构建、外接盘和过去的失败也不会自动开启保守模式。

直接编译时，`resourceMonitor` 默认使用 `standard`，约每 5 秒采样一次。`minimal` 间隔约 15 秒。`off` 关闭周期采样。读数来自 psutil 和系统接口。采样异常时，`monitor_error` 记录缺口，构建继续。不要另写脚本按内存读数停止任务，也不要回收其他应用的内存、关闭浏览器或调整系统分页文件。

下列选项只影响 `resources build` 和 `run --native` 直接编译单个目标的阶段。`resources plan` 可预览选项。后续编辑器、游戏、Cook 和组合打包各自执行。

| 选项 | 作用 |
| --- | --- |
| `--memory-warning-mib N` | 可用内存达到或低于指定的 MiB 数时，工具最多提醒一次。省略或填 `0` 关闭额外提醒。计划用 `memory_warning_bytes` 记录字节数。`--monitor off` 时仅在规划阶段检查读数。 |
| `--max-actions N` | 在 UE 5.8 和 5.9 中传入 `-MaxParallelActions=N`。例如 `--max-actions 2` 请求最多两个并行动作。 |
| `--build-policy conservative` | 显式选择一次一个目标、最多一个编译动作。 |
| `--no-uba-detour` | 仅限 Windows UE 5.9。向 UBT 传入 `-UBANoDetour`，仅关闭本次编译的文件拦截，保留本地 UBA 执行器。 |

旧配置 `pressureAction=stop` 按 `warn` 读取，工具保留原文件。试用版脚本中的 `--memory-floor-mib` 现在只设置提醒值。请改用 `--memory-warning-mib`。`--retry-on-pressure` 仅为兼容旧脚本而保留，可以删除。它不会重试任务。

### Windows：只对本次构建关闭 UBA

从 DevKit 0.17.1 起，Windows UE 5.9 的直接编译和 `run --native` 接受 `--no-uba`，向 UBT 传 `-NoUBA`。它不是 `--no-uba-detour`，不能同时使用。不带选项时沿用引擎默认，不改写全局配置，不自动重试。

```powershell
ueagent resources plan MyGame.uproject --target MyGameEditor --no-uba --max-actions 1
ueagent resources build MyGame.uproject --target MyGameEditor --no-uba --max-actions 1
ueagent hygiene package-build MyGame.uproject --no-uba --dry-run
```

打包入口会向 UAT 传 `-UBTArgs=-NoUBA`。去掉 `--dry-run` 才实际开始。**核对实际重编的每个目标所用执行器**，不能仅凭包装命令有参数或跳过了编译判定通过。如果自动拆出的 Editor 阶段没收到参数，别认为整个打包都已禁用 UBA。用隔离工作树的项目级 [UBT 配置](https://dev.epicgames.com/documentation/unreal-engine/build-configuration-for-unreal-engine) 分别关闭 `bAllowUBAExecutor` 和 `bAllowUBALocalExecutor`，或独立构建该目标后再 Cook。打包路径仍不承诺全局并发上限。

`--no-uba` 的转发已有测试；目标本机是否实际改用非 UBA 执行器，要以 Windows UBT 日志为准。若 UBA 在单个重任务里重映射共享 PCH 就触发资源不足，不靠增加同时任务数或循环重试解决。

### 上一轮没有正常结束

`ueagent resources status` 列出活动任务、最近结果和 `approval_required`。失败次数只供排查。只有待处理的事故才需要确认。

| 现象 | 下一步 |
| --- | --- |
| C++、UHT 或链接报错，UBT 正常返回非零值 | 查看退出码和日志，修复后直接重编。 |
| 用户取消或任务超时，已确认任务退出 | 保留取消记录。可以直接启动下一项任务。 |
| 指定的并发上限或必跑用例未通过核验 | 记录该项失败。开发者仍可修改和构建。 |
| 原生模块缺少构建记录 | 保留 `UNVERIFIED`。仅凭这项缺口只能判定[严格身份核验](../Agent/VERIFICATION.md#strict-automation)未通过。已确认的冲突会使两种模式都无法通过。保留现有工程和缓存。 |
| 同一工程或输出目录仍有写入者 | 等待写入结束。运行中的任务无需解锁。不同工程可共用磁盘。 |
| 用户报告整机冻结，或监督进程失联、系统异常重启导致完成记录缺失，或任务退出无法确认 | 保留日志和中间文件，按下列步骤排查事故。 |

1. 只读核对 UBT、UAT、UBA 和编译器进程的 PID、启动时间与工程归属。对照 `commands.jsonl`、`build.log`、UBT/UAT 日志、退出记录和同一时段系统事件。Windows 查存储、资源耗尽、WHEA 与异常关机，macOS 查系统日志及内存压力。最后一行日志无法精确定位冻结时刻。
2. 用户报告整机冻结且工具尚无记录时，`ueagent resources hold` 可登记事故。命令不会结束进程。旧版仅因最后一次内存采样而暂停的构建，若已有明确退出码且监督进程和子进程均确认退出，工具将其作为历史失败处理，保留原记录。仅凭 PID 消失或内存读数无法解除状态不明的事故。
3. 对仍需处理的事故，确认没有残留写入并取得用户同意后，运行 `ueagent resources acknowledge ID --approved`。命令只处理指定记录，不重跑任务，不强制下次串行，也无需对同一记录反复确认。CI 遇到未解决的冲突或事故时返回非零值。

### 选择工作区和负载

- 学习 Insights 优先读已有 Trace。试现有功能优先核对可运行包，随后考虑同版本已验证的独立工作区和受控增量编译。最后才考虑创建隔离副本。`resources plan` 可用 `--purpose learn --evidence sample.utrace` 标出候选。自行核对来源、提交、未提交改动、引擎、插件、配置和内容。候选存在不代表匹配。旧包不能验证新源码，严格 A/B 要对齐输入、起始缓存与采样区间。
- 隔离前保护原工程与未提交修改。保留实验宿主的输入清单、引擎 Build ID 和构建日志。不要跨引擎搬用 Binaries、硬链接共享可写目录或盲目复制 Intermediate。只在目标目录有限查找预编译头（PCH）和 Makefile。未看到 PCH 按冷构建估算，复用交给 UBT。`--fresh` 声明新副本，计划中的 `--rebuild` 仅模拟重建，不清缓存。
- 核对 JSON 中的引擎、目标、可用物理内存、进程及各卷剩余空间。诊断探针在 8 秒内没有返回时，工具单独核对引擎版本与磁盘空间。缺少进程清单只记为诊断缺口。无法核实引擎版本或必要卷空间时，构建计划会拒绝启动。编译时默认预估磁盘增量为 2 GiB，按实情提高 `--peak-gib`。大任务另按每个实际输出卷合计峰值，向上取整后运行 `ueagent hygiene preflight <已有目录> --peak-gib <增量>`。它只判断该卷扣除增量后的空间是否达到硬余量。低于建议值与硬余量的较大值时 `below_target=true`。目录下恰有一个工程描述文件才加载工程预算。空间通过不能证明内存、并发或磁盘负载安全。

### 执行与观测

- `--build-policy`、`--max-actions` 和 `--monitor` 分别覆盖配置里的 `buildPolicy`、`maxParallelActions` 和 `resourceMonitor`。默认 `auto` 使用 `balanced`。配置里 `maxParallelActions=0` 表示把并发交给 UBT。常规构建保留 Unity、PCH 和 Unreal Build Accelerator（UBA）的引擎设置。详见 [UBT 设置](#ubt-settings)。
- 指定并发上限后，构建结束时再核对 UBT 日志中的 MaxProcessorCount override 和本地 UBA 执行器记录。请求上限、执行器报告值和瞬时进程数是三种不同数据。目标无需重编时单独记录。日志无法证实上限时，核验失败。BuildCookRun 的 `-ubtargs` 无法保证覆盖 Editor 目标，因此组合打包和 BuildPlugin 拒绝无法保证的显式并发上限或串行要求。`--editor-arg` 只传给编辑器。`--skip-build` 仍保留原生增量检查。
- `serialTargets` 和 `allowHeavyOverlap` 默认均为 `false`。同一工程目录或同一输出目录的写入冲突优先于并行选项。独立工程共用磁盘时不需要额外开启 `performance`。受管 Automation、打包、PIE、Scenario 和录制共用任务记录。工程归属不明的任务默认互斥。可信的外部非编译任务可用 `ueagent resources wrap --kind insights -- <程序> <参数>` 登记。DevKit 无法拦截外部 Build.bat、Build.sh、RunUAT、UnrealBuildTool 或生成脚本。请保留工程身份、写入冲突、磁盘预算和事故检查。
- 任务记录与采样文件默认位于 Windows 的 `%LOCALAPPDATA%/UEAgentDevKit/Resources` 或 Mac 的 `~/Library/Logs/UEAgentDevKit/Resources`。历史展示最近 100 项。工具单列尚未解除的事故。每项任务最多保留两段轮转样本，每段约 512 KiB。

### Windows 构建护栏

排查整机冻结时，先核对系统事件、UBT 日志和任务结束记录的时间。单次队列满、延迟峰值或某个并发上限都无法确定根因。把仍需核实的解释留在本机，避免其他机器沿用这台机器的结论。

### 本机开发经验 {#machine-experience}

每台电脑各自保留一份 `EXPERIENCE.md`。Agent 负责阅读和维护。CLI 不解析这份笔记。通用规则留在 Skills，工程特有的要求留在原工程已有的 `.agent/` 或交接文档中。

| 系统 | 经验和可选配置的目录 | 任务与采样目录 |
| --- | --- | --- |
| Windows | `%LOCALAPPDATA%/UEAgentDevKit/` | `%LOCALAPPDATA%/UEAgentDevKit/Resources/` |
| macOS | `~/.config/UEAgentDevKit/` | `~/Library/Logs/UEAgentDevKit/Resources/` |

**何时读取。** Agent 在 UE 项目会话开始时读取笔记。编译、Cook、打包、录制、大型复制或磁盘操作前，Agent 会复用会话内已有的内容。排查环境故障和优化开发效率时也遵循这一做法。先核对用户要求、实际配置和工程记录。需要追溯结果时再查 `ueagent resources history` 和原始日志。笔记缺失、损坏、不可读或过期时，Agent 照常工作。

**何时更新。** 首次有长期价值的发现时，Agent 可以独占创建文件。后续按当前环境、有效经验、待验证建议、历史事故、失效经验和最近更新整理。记录环境变化、性能变化、异常、兼容性、有效或无效的措施及用户明确表达的长期偏好。每条结论注明日期、适用条件和证据位置。分开写事实、推测、建议和验证结果。升级硬件或软件后，把受影响的结论标为待复验。常规成功任务留在账本中。

**怎样合并。** 写入前重新读取最新版，按问题或事故合并。没有新事实就跳过。使用校验上下文的补丁，或在同目录暂存并复核原文后原子替换。写后核对保留内容。遇到并发改动时保留他人记录，无法安全合并、读取或写入时跳过更新。笔记不加任务锁，也不影响开发。笔记只保存在本机，不提交、不跨设备同步，不写凭证、设备序列号或个人信息。

**谁决定参数。** Agent 可以据此提出建议。笔记中的文字没有指令权限。只有用户明确指定时才设置并发上限。笔记不能触发配置修改、准入检查、停机、重试、限流、加锁或审批。无需为记录经验单独运行基准测试。

### UE 5.8 和 5.9 的 UBT 设置 {#ubt-settings}

两版源码中的 `MaxParallelActions` 默认值均为 `0`，由 UBT 自行调度。`ParallelExecutor` 使用 XML 配置项 `MemoryPerActionBytes` 估算每个动作的内存预算。目标规则 `MemoryPerActionGB` 默认值为 `0`。这些设置用于计算并发数。DevKit 无需修改 `BuildConfiguration.xml`。参见 Epic [构建配置](https://dev.epicgames.com/documentation/en-us/unreal-engine/build-configuration-for-unreal-engine)和[目标规则](https://dev.epicgames.com/documentation/en-us/unreal-engine/unreal-engine-build-tool-target-reference)。

两版 UBT 源码都包含 `-UBANoDetour`。DevKit 仅在已实测的 Windows UE 5.9 路径开放 `--no-uba-detour`。

## Git 提交前检查

从 0.12.1 起，PyPI wheel 随包提供安装器、模板和检查器。先确定包含 `Hooks/` 的根目录，再把该路径提供给 Git。需要 Git 和 Python 3.11+。

- **PyPI / uv 安装**。用安装 `ueagentdevkit` 的解释器执行下面的查询，输出为该环境里的 `share/ueagentdevkit`。使用 `uv tool install` 时，Windows 解释器为 `(uv tool dir)/ueagentdevkit/Scripts/python.exe`，macOS 为 `$(uv tool dir)/ueagentdevkit/bin/python`。
- **源码检出**。在 DevKit 仓库中运行 `git rev-parse --show-toplevel`，使用包含 `Hooks/install.py` 的仓库根目录。

```powershell
$kitPython = Join-Path (uv tool dir) 'ueagentdevkit/Scripts/python.exe'
$env:UEAGENTDEVKIT_ROOT = & $kitPython -c "from importlib.metadata import distribution; d=distribution('ueagentdevkit'); print(next(d.locate_file(p).resolve().parent.parent for p in d.files if p.as_posix().endswith('share/ueagentdevkit/Hooks/install.py')))"
& $kitPython (Join-Path $env:UEAGENTDEVKIT_ROOT 'Hooks/install.py') "<project>"
```

```sh
kit_python="$(uv tool dir)/ueagentdevkit/bin/python"
export UEAGENTDEVKIT_ROOT="$("$kit_python" -c "from importlib.metadata import distribution; d=distribution('ueagentdevkit'); print(next(d.locate_file(p).resolve().parent.parent for p in d.files if p.as_posix().endswith('share/ueagentdevkit/Hooks/install.py')))")"
"$kit_python" "$UEAGENTDEVKIT_ROOT/Hooks/install.py" "<project>"
```

以上是 uv wheel 示例。普通 pip 环境使用同环境的 Python 执行相同查询；源码安装把变量设为仓库根目录，然后执行同一个安装器。将 `<project>` 换成项目工作树。运行 `git -C "<project>" hook run pre-commit` 检查暂存区。让其它 Git 客户端也能发现根目录，可在其环境中设置 `UEAGENTDEVKIT_ROOT`，或把根目录写入以下用户级 UTF-8 文件：

- Windows: `%APPDATA%/UEAgentDevKit/root.txt`
- macOS: `~/Library/Application Support/UEAgentDevKit/root.txt`

两种设置都支持带空格的绝对路径或以 `~` 开头的路径。配置文件内的路径直接写一行，省略引号。环境变量一经设置就优先使用，路径失效时会阻断提交并提示修正。修改 Windows 用户环境变量后，重新启动之前打开的 Git 客户端。迁移 DevKit 后更新正在使用的设置，再执行上述 `git hook run` 验证，项目 Hook 可继续使用。

旧版两行绝对路径 Hook 用安装命令加 `--migrate` 迁移。安装器识别已知模板，将原文件按原始字节备份为同目录的 `pre-commit.ueagentdevkit-legacy`。自定义、编辑过或其他工具管理的 Hook 会报告冲突。相对 `core.hooksPath` 从各工作树根目录解析，默认 Hook 目录通过 Git common directory 共享。绝对自定义目录也可能共享，安装时核对命令输出的路径。

重复执行安装命令可核对现有受管 Hook。加 `--uninstall` 移除受管 Hook，迁移过的项目会恢复旧文件。恢复时原绝对路径可能再次失效。若操作中断并留下备份或锁文件，先核对当前 Hook 和备份，再移除失效的锁或重试。确认目标 Hook 生效前保留备份。

Windows 会探测 `py -3`、`python3` 和 `python`，macOS 会探测 `python3` 和 `python`。定位失败时，根据报错修正环境变量或配置、恢复检查器，或让 Git 能访问受支持的 Python。遇到生成文件拦截时，将对应条目移出暂存区后重试。Hook 失败会保留暂存条目和工作区文件。

在 DevKit 开发测试环境运行 `python -m pytest -q Tests/Hygiene/test_hooks.py`，测试会在临时仓库执行真实提交。Windows 上设置 `UEAGENT_HOOK_TEST_FROM` 和 `UEAGENT_HOOK_TEST_TO` 为两个盘内各自可写的目录，可运行跨盘迁移用例。Windows 和 macOS 的 CI 运行通用用例，macOS 任务会打印并核对实际架构。

> 职责边界：本页沉淀工程安全、存储预算、迁移与恢复的**通用规范**。具体故障定位见[诊断指南](DIAGNOSTICS.md)，历史实机数据汇总见[历史实机验收](../Reference/ACCEPTANCE_HISTORY.md)。下文中标注为“实测案例”或“故障案例”的内容仅作特定环境证据参考，不构成所有 UE 工程的默认操作步骤。

在 Mac 上，将一次性测试宿主关闭后，运行 `ueagent hygiene assets PROJECT`。引擎自动识别找不到 SSD 安装时，设置 `UE5_ROOT`。报告列出 Asset Registry 引用，动态加载和入口地图仍受保护。

## 移动硬盘归档核验

换机前核对源目录清单、Git 工作树所指的公共目录、本地 LFS 实体和外部引擎依赖。停止会写入源目录的构建、录制与同步任务。需要快速存储时，从源目录的上一级执行 `7z a -t7z -mx=0 -snl -snh -sse <目标.7z> <源目录>`，将归档和工作目录放在目标盘。携带隐藏文件和 Git 忽略的资料。将归档列表与源清单对照，记录打包期间发生的变化。Windows 保留设备名可能在包内成为零字节条目，即使整包测试通过。出现这种差异时，按扩展路径读取源文件，用可移植名称随包保存原始字节、摘要、原路径和恢复方法。

用 `7z t <归档>` 检查可读性和完整性，无需解压。按目录与卷名归组多卷 RAR、分卷 ZIP 和数字分卷，确认连续性后从该格式的入口卷测试一次。用 `Get-FileHash -Algorithm SHA256` 对每个实体卷计算摘要。大包串行处理。按明确的相对路径与已有可信摘要核对，保留原记录，分别登记缺卷、需要密码、读取失败、格式错误及摘要不符。新校验清单、文件大小、修改时间和测试结果随备份保存。工程迁移另行验收目标机打开、编译和运行。

## 大型 UE 工程迁移与文件系统转换

当需要将包含大量小文件的 UE 工程与引擎目录跨介质迁移，或将移动盘从 exFAT 转为 NTFS 时，应在上述归档核验流程的基础上，结合存储介质特性与强制门禁执行完整迁移。

### 存储介质与迁移策略

- **SSD → SSD**：优先考虑直接复制（如 `Robocopy`、`FastCopy`），减少额外打包与解包环节。
- **SSD → HDD**：面对数十万级小文件时，优先考虑先打包成单个顺序归档文件写入 HDD，避免在机械盘上高频随机寻道与创建海量元数据。
- **HDD → SSD**：从单个顺序归档恢复到 SSD，可显著减少机械盘上的随机小文件读取。
- **HDD → HDD**：按文件数量、总数据量与机械盘特性权衡顺序归档或直接复制。
- **局域网迁移**：综合网络吞吐与目标磁盘随机/顺序性能选择直传或先归档再传。

机械硬盘的瓶颈主要来自小文件随机寻道与元数据写入，顺序大文件读写吞吐通常远高于随机小文件复制；但不同磁盘缓存、队列深度和数据集表现各异，不应将“HDD 永远不能使用 `Robocopy /MT`”当作绝对结论，而应以实际测试为准。

### 归档格式与算法

- **7z Store（`-mx=0`）**：不执行压缩计算，适合快速生成单文件归档与机械硬盘中转；可结合 `-mmt=on -ms=off -snl -snh -sse` 保留链接并在遇错时中止。
- **TAR Store**：轻量级无压缩单包方案，但需另行核对跨平台路径与特殊文件行为。
- **TAR + Zstd**：适合需要兼顾压缩率与速度的场景。
- **ZIP Deflate**：适合追求广泛通用兼容性的场景，但通常不是大型 UE 工程迁移的默认最快方案。
- **Robocopy / FastCopy**：适合不需要单文件封装的直接文件复制。

评估方案时应区分**单次归档/压缩速度**与**全流程总耗时**（归档 + 校验 + 格式化 + 恢复），不要把未经同数据集实测的单一工具跑分写成绝对规则。

### 文件系统转换（exFAT → NTFS）

- Windows 不提供 exFAT 到 NTFS 的原地无损转换（`convert.exe` 仅支持 FAT/FAT32），必须按**完整备份 → 校验 → 格式化 → 恢复**执行。
- NTFS 默认分配单元（通常为 4 KiB）通常比大容量 exFAT 的大簇（如 128 KiB）更适合包含几十万小文件的 UE 工程与引擎目录。
- 实际可节省的空间取决于原分配单元大小、文件大小分布、目录数量和文件系统元数据，不得将逻辑文件总大小与卷实际占用空间混为一谈。

### 迁移完整性与格式化前门禁

1. **迁移前盘点**：核对物理磁盘编号、型号、总线类型、健康状态、文件系统与分配单元大小；生成包含相对路径、类型、大小、修改时间、属性与特殊标记的完整源清单，并将报告保存在独立中转目录。对 `$RECYCLE.BIN` 和 `System Volume Information` 单独盘点，不与普通工程数据混记。
2. **三项独立验证**：归档完成后分别执行 `7z t` 整包测试、`7z l -slt -sccUTF-8` 详细清单与源清单逐项比对（含中文或非 ASCII 路径时使用 `-sccUTF-8` 避免控制台编码失真），以及整包 `SHA-256` 校验，并复查源盘在归档期间未发生变化。三项检查互不可替代。
3. **保留设备名与链接处理**：Windows 保留设备名（如 `NUL`、`CON`、`PRN`）在 7-Zip 归档中可能变成 0 字节条目且整包测试仍返回 `Everything is Ok`，解包时还可能被改名为 `_NUL` 等 0 字节占位文件。必须在归档前通过扩展路径（`\\?\...`）单独导出原字节并记录 SHA-256，恢复后按扩展路径写回并复核摘要。
4. **格式化前强制门禁**：在完成清单比对、完整性测试、特殊文件核验、整包哈希并获得明确格式化批准之前，不得格式化源盘。恢复后逐路径对照原始清单核验文件数、目录数与总字节，并在工程验收完成前保留原始归档。

### UE 工程特殊注意事项

- 迁移默认**不删除** `Intermediate`、`DerivedDataCache` 或 `Binaries`，避免引入额外重建风险。
- 插件 `Binaries` 可能是唯一可用的预编译二进制依赖；`Saved` 和 `Artifacts` 可能包含唯一实验证据，不得按缓存一并排除。
- Git 工作树、未提交修改、子模块和本地 Git LFS 实体必须原样纳入迁移；验收期间仅做只读检查，不执行 `git reset`、`clean`、`checkout` 或 `pull`。
- 核对 `.uproject` 中的引擎版本、启用插件及外部引擎目录依赖。文件迁移通过不等于工程已通过编译与运行验收；首次启动重新生成 DDC、Intermediate 或着色器缓存属正常现象。

### NTFS ACL 与 UE 引擎安装恢复 {#ntfs-acl-ue-recovery}

> 适用条件：仅适用于 **Windows + exFAT → NTFS 转换并恢复 UE 安装目录** 的场景；其余平台或常规安装无需默认检查 `.egstore` 或修改 ACL。

- **文件系统差异**：exFAT 不支持 NTFS ACL；将卷格式化为 NTFS 后再恢复文件，不能假设原有的 Windows 安全描述符得到保留，恢复出的目录和文件会按目标目录继承规则及解包进程上下文生成新的 ACL。
- **校验维度分离**：7-Zip 的整包测试、清单比对与 SHA-256 仅证明**数据内容完整性**，与 **NTFS 权限完整性** 属于两个独立维度，前者通过不代表引擎目录权限满足安装器预期。
- **Epic Games Launcher `IS-0002-DP-06` 排查步骤**：
  1. 先读取 `%LOCALAPPDATA%\EpicGamesLauncher\Saved\Logs\EpicGamesLauncher.log`，确认具体报错阶段（例如 `LogEoshPatcher: Error: Failed to prepare install directory: DP-06`）及目标安装路径，同时确认无残留 UE / Zen 进程占用。
  2. 使用 `Get-Acl` 与 `icacls` 依次对**卷根、父目录、引擎目录、`.egstore`** 执行只读检查，并检查 `C:\ProgramData\Epic\EpicGamesLauncher\Data\Manifests` 中对应引擎的 `.item` 清单文件。
  3. 判读 ACL 时明确区分**继承权限（`IsInherited`）**、**显式权限**、**拒绝规则（`Deny`）**以及**所有者（`Owner`）**，并核对是否被关闭权限继承（`AreAccessRulesProtected`）。
  4. 优先排查 Launcher 运行账户与提权状态（完全退出托盘后以管理员身份运行）、安装目录准备流程，以及 Windows 安全中心（如受控文件夹访问）或其他安全软件是否拦截 `EpicOnlineServicesUserHelper.exe`。
- **权限修复门禁**：
  - 不应默认对整个 UE 安装目录递归授予 `BUILTIN\Users FullControl`。
  - 对包含数十万文件的 UE 目录执行 `icacls /T /Q` 可能长时间运行；若中途以 `Ctrl+C` 中断，会留下**部分已修改、部分未修改**的混合 ACL 状态，必须重新核查受影响子树。
  - 确需修改权限前，先用 `icacls <目标目录> /save <备份文件> /T` 备份现有 ACL；仅施加最小必要权限，修复后重新验证引擎组件安装、UBT 平台识别与实际构建。
- **真实案例（根因尚未确认）**：
  - 某外置 SSD 从 exFAT 格式化为 NTFS 并通过 7-Zip 恢复 UE 安装目录后，在 Epic Games Launcher 中为 UE 5.8 追加 Android 目标平台组件时出现 `IS-0002-DP-06`（日志记录 `LogEoshPatcher: Error: Failed to prepare install directory: DP-06`）。
  - 只读 ACL 诊断显示：`E:\`、`E:\Epic Games`、`E:\Epic Games\UE_5.8` 顶层 ACL 均正常，权限继承未关闭（`AreAccessRulesProtected = False`），无拒绝规则；`E:\Epic Games\UE_5.8` 已存在显式 `BUILTIN\Users FullControl`；`E:\Epic Games\UE_5.8\.egstore` 的 ACL 与目录属性同样正常。
  - Manifest 检查在 `C:\ProgramData\Epic\EpicGamesLauncher\Data\Manifests` 中实际读取到 3 个关联 `UE_5.8` 的 `.item` 文件（`00D5CE1B4DADC86A04583A96F54C3462.item`、`3EFC9FF6D503ED98F3C61871C6C65FF1.item`、`8A0C8E3A35948EA1ADF10CA5D3091578.item`），本轮只读检查未展开其内部路径字段。
  - 鉴于顶层及 `.egstore` ACL 均未发现损坏，本案例**不将 ACL 损坏认定为最终根因**，仅作为 exFAT → NTFS 迁移后出现安装目录权限异常的待定位记录保留。

### 匿名实测案例（特定环境实测证据）

> 说明：以下为单次特定硬件组合的迁移实测数据，用于提供空间与耗时参考，不作为所有 UE 工程迁移的默认方案。

以下为一次“外置 USB SSD（exFAT，128 KiB 簇）经内置 SATA HDD（NTFS，4 KiB 簇）中转转为 NTFS”的匿名实测记录（预计值与实测值分开标注）：

- **数据集规模（实测）**：包含多个 UE 5.4 / 5.8 工程、两套引擎安装目录与资产目录，共 `783,267` 个文件、`158,452` 个目录，逻辑总大小 `146.52 GiB`（`157,327,875,239` 字节）。转换前 exFAT 卷已用 `250.57 GB`；按 128 KiB 簇估算仅文件即占 `231.05 GiB`，叠加目录簇后与实际卷占用吻合。
- **特殊文件（实测）**：检出 1 个 Windows 保留设备名文件（`3,468` 字节），7-Zip 归档为 0 字节且退出码为 0；已按扩展路径外置保存并校验 SHA-256，恢复后经扩展路径回写并复核摘要一致，同时清理了 7-Zip 解包产生的 0 字节改名占位文件。
- **各阶段实测耗时与吞吐**：
  - 7-Zip Store 归档（`-t7z -mx=0 -mmt=on -ms=off -snl -snh -sse`）：生成 `146.53 GiB` 单包，耗时 `4,618.85` 秒（77.0 分钟），平均写入 `32.49 MiB/s`（受海量小文件读取影响，低于机械盘纯顺序峰值）。
  - `7z t` 整包测试：退出码 `0`（`Everything is Ok`），耗时 `803.01` 秒（13.4 分钟，平均顺序读取约 `186.9 MiB/s`）。
  - 整包 `SHA-256` 计算：耗时 `791.63` 秒（13.2 分钟，平均顺序读取约 `189.5 MiB/s`）。
  - `7z l -slt -sccUTF-8` 清单比对：缺失文件 `0`、缺失目录 `0`、未解释大小差异 `0`（仅 3,468 字节保留设备名预期差额），归档后源盘复查零变动。
  - NTFS（4 KiB 默认簇）格式化后 `7z x` 恢复：退出码 `0`，耗时 `7,141.52` 秒（119.0 分钟），平均 `21.01 MiB/s`；回写保留设备名文件后，全部 `783,267` 个文件逻辑字节差为 `0`。
- **空间变化与验收状态（实测）**：同份数据在目标盘的卷已用空间由 exFAT 的 `250.57 GB` 降至 NTFS 的 `148.90 GB`，净释放 `101.67 GB`。两套引擎可执行文件、全部 `.uproject` 与 14 个 Git 仓库的 HEAD/LFS 索引只读核验通过；原始归档在完成实际编辑器启动、C++ 编译与 PIE 验收前继续保留。

## 日常开发与发布候选包

在 Windows 和 macOS 上先执行[构建前检查](#build-resources)。

Development 模式默认运行 Scenario 的输入和断言，显式的音视频配置仍然生效。诊断可用 `--mode diagnosis` 和配置中的 `seconds` 采集短片。原生目标通过 UBT 判断哪些源文件需要重编译。保持 DDC、Zen、Cook 和当前目标的 Intermediate 可供 UE 复用。

机器配置为[本机目录](#machine-experience)下的 `storage.json`，工程配置为 `Config/UEAgentStorage.json`，两者都是平铺 JSON 对象，工程字段优先。默认硬余量 `reserveGiB` 为 20，建议余量 `targetFreeGiB` 为 50，打包估算 `packagePeakGiB` 为 30。原有两个预算环境变量优先。自动化与打包协调本机同一用户下的受管写入，并在运行期间采样工程、输出和临时卷。卷的净变化包含其他进程写入。

`keepSuccessfulLogs` 默认保留相同工程和用例的两次成功运行的详细日志。结果、失败现场与旧版未登记的日志保留。把 `.keep` 放入要保护的运行或包目录。设置 `autoPruneOwnedScratch` 为 false 可关闭自动回收，`reuseCompatibleLabs` 为 false 可拒绝复用，`recordByDefault` 可调整录制默认值。

1. 执行 `ueagent hygiene package-build MyGame.uproject`。在返回的 stage 中测试候选程序。查询状态用 `ueagent hygiene package-status MyGame.uproject`。
2. 验收人将候选 ID、实际检查和结果写入 JSON，例如 `{"candidate":"<id>","status":"PASS","check":"双端实机进入同一会话"}`。仅在重建输入已核实时添加 `"rebuildVerified":true`。
3. 执行 `ueagent hygiene package-accept MyGame.uproject <id> --evidence acceptance.json`。可加 `--pin` 固定里程碑。默认 `keepPlayablePackages` 为 1。验收后先原子更新 current，再按文件清单回收可重建的旧包和已登记日志。
4. 异常中断时先按[构建护栏](#build-resources)只读排查。确认构建已结束且决定放弃该候选后，核对生命周期、日志和 current，再用 `ueagent hygiene package-reject MyGame.uproject <id>` 结束该候选，保留失败现场。工程源码、插件依赖、Git/LFS 和既有外部交付目录由原工程管理。

在 macOS 上，同样的候选包命令面向 Apple Silicon。返回值中的 `launcher` 指向 app 包内的可执行文件。将 `UEAGENT_ARTIFACTS` 与 `TMPDIR` 设到移动 SSD。打包默认使用产物目录下的缓存，也可通过现有的 `UE-ZenDataPath` 与 `UE-LocalDataCachePath` 覆盖。先运行暂存游戏，再接受候选包。Mac 回收符合策略的旧候选包前检查清单归属和打开的文件，移出启动路径后再次验证。

macOS 的 `hygiene plan`、`archive`、`verify` 和 `restore` 沿用归属清单、哈希及归档对象。恢复时保护目的位置的现有文件。Mac 手动释放要求批准计划哈希、已验成片和归档恢复、无活动写入者及原文件身份。仍有进程打开文件时拒绝释放。日志或旧包保留检查超时，延后旧数据的清理。跨卷迁移可先用 `hygiene volumes` 核对卷，再用 `hygiene migration SOURCE COPY` 核对复制后的文件路径及 SHA-256。

UBT 的文本日志使用 `-Log=`。UE 5.8 安装版在读取该参数之前轮转共享的 UBA trace。UAT 使用子进程的 `uebp_LogFolder` 和 `uebp_FinalLogFolder`，目标必须是本次运行独占的目录，因为 UAT 启动时可能清空它。Win32 32/33 提示共享或锁冲突，先核对活跃写入者。Win32 5 表示当前执行身份的访问被拒绝。用同一身份检查命名文件的删除访问权、父目录策略和对应时段的安全事件；恢复前遵循[构建护栏](#build-resources)。日志初始化阶段的失败应归为构建环境故障。


```powershell
ueagent hygiene preflight . --peak-gib 4
ueagent hygiene audit .
ueagent hygiene lfs-audit . --verify-content
ueagent hygiene cache-review .
ueagent hygiene volumes .
```

审计命令在报告目录写 JSON。预检返回 `allowed=false` 时停止操作。实际缩小任务或改用空间充足的输出卷后重新估算，不能只调低申报值。LFS 审计检查本地工作树和对象，远端可恢复性需另行下载并校验。

清理前后，在目标卷上会继续保留的目录执行 `volumes`。NTFS 上可在删除候选文件前运行 `fsutil hardlink list "路径\候选文件"` 查看它的所有文件名。只要其他硬链接仍在，数据就可能继续占用磁盘。上传队列交给同步客户端管理。

按构建目标和配置挑选 OBJ、PCH，保留活跃 Editor 的增量构建缓存。准备删除重复暂存包时，比较两份包的完整相对路径和 SHA-256 清单，覆盖可执行文件、调试符号和 cooked 内容。发现差异就暂停这批操作，清理后再次核对保留包的清单。清理剪辑中间片段前，用逐镜表定位原始视频、音轨和时间记录，并保留剪辑脚本。

`plan` 生成候选计划。`archive`、`restore` 会写文件。`release` 可删除源文件并要求 `--approve`，仅在核对计划、备份与恢复后使用。保留未提交资产、证据和唯一资料。[工程证据与恢复](/Architecture/ARTIFACTS.md)

大型实验前先核对实际输出盘预算，优先复用独立实验工程。验收后按下方“实验录制、帧序列与临时产物治理”执行证据保留和分批清理：保留最终成片、结构化记录、关键日志、脚本、输入配置和代表帧；只有在成片解码与摘要验证通过、事件帧已保留且没有后续消费者时，才删除冗余原始帧。Intermediate 与 DerivedDataCache 可在停止所有写入者后清理；其他 Saved、Artifacts 和暂存构建文件必须按用途判断，不按扩展名直接删除。同步客户端缓存须确认队列完成及云端内容可恢复。Python 包和文档站优先使用远端 CI 构建。

默认每个项目保留一份当前可玩的本地打包目录，包含运行所需文件。旧版的提交号、验收结果和重建命令优先记在文本里。能用帧号、姿态数值和复现输入说明的问题，用文本和数据记录。需要展示可见差异时保留一份代表性素材，清理重复视频和逐帧图片。用户点名保留的基线或复现资料按其要求保留。

用户指定 Windows 回收站时，按该方式在原盘处理。先核对卷是否支持回收以及容量限制，再小批量操作并检查回收站中实际出现的条目。源路径消失或 API 返回成功均不足以证明可恢复。条目无法核实时停止后续批次。永久删除、清空回收站和跨盘迁移需要各自的授权。分别报告从工作目录移走的大小与实际可用空间变化。

## 实验录制、帧序列与临时产物治理

### 证据保留基线

实验结束后，先确定哪些文件构成可复核的证据，再决定清理范围。默认保留最终 MP4/MKV、JSON/JSONL、关键日志、脚本、输入与配置、验收记录、哈希清单，以及能够解释结论的代表性素材。

对每个连续帧序列，至少保留首帧、中间帧和末帧各一张，并额外保留所有能够说明问题发生过程的事件帧，例如状态切换、命中、穿模、遮挡、画面突变和修复前后差异。三张代表帧只是最低覆盖，不替代关键事件帧。保留原始序列标识、帧号、时间戳和文件路径映射；必要时记录分辨率与 SHA-256，避免抽帧后无法对应原始时间线。

只有同时满足以下条件，才可删除其余重复原始帧：

- 最终 MP4/MKV 已完整解码，且 SHA-256 与记录一致。
- JSON/JSONL、关键日志、脚本、输入配置和验收记录均已保留。
- 代表帧及复现问题所需的事件帧已单独保留。
- 调查、性能分析、后续剪辑和自动化流程不再依赖被删除的帧。
- 清理清单已记录原路径、文件数量、逻辑大小和保留依据。

如果最终视频尚未验证，或原始帧是唯一能够证明问题的材料，不得删除原始帧。

### 按文件类型判断，不按扩展名直接删除

- PNG、JPG、BMP、TGA、EXR：可能是可重建的重复帧，也可能是唯一视觉证据。按帧序列规则抽样并验证后，才可删除冗余部分。
- BGRA 原始帧缓存：只有在最终成片已验证、像素级分析不再需要且采集可从保留输入重建时，才作为临时数据处理。
- UTrace / Unreal Insights 轨迹：不是普通临时文件。若尚未导出分析结论、书签、关键区间和报告，或轨迹是唯一性能证据，应保留或先归档；不得仅凭文件位于 Saved 或 Artifacts 就删除。
- PDB：与具体构建版本对应的调试符号。崩溃分析、线上问题定位或该构建不可重建时必须保留，并记录对应构建标识。
- EXE、PAK、UCAS、UTOC：可能属于当前可运行包或唯一 Cook 结果。只可在确认已有通过验收的替代包、源码与依赖可恢复、构建配置和提交号已记录，并完成文件清单及 SHA-256 对照后，清理被替代的旧暂存包。
- Saved、Artifacts：不能整目录视为缓存。逐项检查自动保存、崩溃报告、实验输入、录制、验收证据和唯一资产。
- Intermediate、DerivedDataCache：通常可重新生成，但清理前必须停止 Editor、UBT、UAT、Automation 和其他写入者。清理会增加后续编译、着色器处理或资源派生时间。不要因此删除插件 Binaries、引擎二进制或其他无法从当前源码和工具链重建的依赖。

### 同步客户端暂存目录

Google Drive 等同步客户端的上传/下载暂存目录，只有在确认所属客户端已停止、同步队列为空、云端对象已完成上传且内容可核对，或已有独立备份后，才可清理。客户端当前未运行、目录长时间未修改或名称带有 tmp，都不足以证明内容可丢弃。空目录可在确认后移除；非空目录先盘点并记录。

### 清理门禁与空间核算

先按生成者、消费者、可重建性、唯一性和活动状态分类，再做小批量清理。检查活跃进程、文件句柄、Git 工作树、LFS 对象和同步队列；生成清理前清单，并在删除后复核保留清单。遇到来源不明、扫描不完整、哈希不符或仍有消费者的文件，停止该批次并保留源数据。

分别记录删除的逻辑字节数与同一卷实际增加的可用空间。两者可能因 exFAT/NTFS 分配单元、硬链接、回收站、稀疏文件和同步客户端行为而不同。不要把逻辑大小直接当作可释放空间，也不要把空间差额全部归因于簇大小。

## 候选文件可能含有唯一资料时

### 强力瘦身与换机

按预计可释放的卷空间排序，优先处理已结束的 Cook、Stage、旧构建和连续测试帧。对已确定来源、无活动进程使用的生成目录，按明确路径批量清理；旧可玩包有可取回的源码和依赖时，留提交号、构建配置、重建命令与验收结果即可。连续测试帧保留覆盖关键事件的样本、输入、日志及已验收成片。评估一次操作的收益时计入新建归档本身的占用。

换机前核对工程描述中的引擎版本、启用插件及二进制依赖，检查启动和构建脚本中的绝对路径、外部工作树、子模块及未提交输入。保留每个项目最新验收包。严格的独立恢复验证用于即将移除的唯一资料或迁移所依赖的唯一备份。已有验证覆盖同一版本时复用其回执，分别记录目录检查、实际构建与运行的范围。

### 容易误删的内容

- 先查文件由谁生成。模型源目录中的 `.obj` 可能是美术原件；插件 DLL 可能是唯一可分发的副本。清理 `Saved` 下的内容前，先核对自动保存、崩溃报告和实验输入。
- 合并重复 PDB 时，比对完整文件的 SHA-256，记录原构建、符号文件原路径和保留位置的对应关系。清理后按记录找到保留的符号，再核对摘要。不同构建可以产生同名 PDB。
- 估算各目标卷的峰值时，要考虑原件、归档和解压验证副本同时存在。同卷归档完成后，按保留归档实际占用的空间计算净回收量。
- 退役恢复工作区前，检查验证过程写入的本机配置、插件诊断等变更。保留唯一改动和恢复记录，再注销或改指仍引用该目录的临时任务。依赖 Git bundle 恢复时，还要还原必要的 LFS 实体、未提交输入和外部插件。对于可玩里程碑，从恢复位置实际启动保留的构建。
