# 诊断运行中的游戏

> 职责边界：本页用于**出现具体问题时的定位方法与排障路由**。系统环境与工具链配置见[环境指南](ENVIRONMENT.md)，工程存储与迁移规范见[工程管理](HYGIENE.md)，已验证支持矩阵见[兼容性矩阵](../Reference/COMPATIBILITY.md)。

在 macOS（Apple Silicon UE 5.8.4）上，用 `ueagent inspector --project PROJECT --report CONNECT_JSON --snapshot SCHEMA_JSON` 保存实际 Provider 工具清单（历史实测读到 31 个 Monolith 工具；可选 Inspector 包可能提示 Node 版本建议）。

在 Windows 和 macOS 上先按[构建资源检查](HYGIENE.md#build-resources)选择已有 Trace、可运行包或必要的编译目标。用户报告整机冻结、监督失联或任务退出状态不明时，先按该节只读排查。

## 排查 Agent 全局集成 {#global-setup}

使用安装时的账户运行 `ueagent setup --global-status`，带上原先选择的 `--codex` 或 `--skills-dir "DIR"`。检查 `complete` 和 `conflicts`。状态命令成功退出表示完成了查询。`complete` 为 `true` 表示所选目标的文件已就位。要确认实际加载情况，请在客户端新会话中核对指令和 Skills 来源。两项检查均无需启动 UE。

| 现象 | 如何处理 |
| --- | --- |
| 找不到全局选项 | 对照 `ueagent --version` 和 `uv tool list`。Windows 用 `Get-Command ueagent`，macOS 用 `command -v ueagent` 确认调用路径。按[升级步骤](../Agent/GETTING_STARTED.md#global-upgrade)更新正在使用的安装。 |
| 客户端未发现 Skills | 核对客户端是否支持 `~/.agents/skills`。若使用其他目录，可按[安装选项](../Agent/GETTING_STARTED.md#global-setup)指定该客户端的用户目录。只复制 Skills 不保证客户端每次会话都调用。 |
| 新 Codex 会话未收到引导 | 默认安装不会添加引导。运行 `ueagent setup --global-status --codex` 核对 `codex_home` 和 `instructions`。需要补装时用 `ueagent setup --global --codex`。非空 `AGENTS.override.md` 优先。同一目录内更换生效文件后，重新安装即可迁移未修改的引导。卸载会检查两个文件。切换 `CODEX_HOME` 前，请在原环境执行 `ueagent setup --remove-global --codex` 移除原引导和受管理的 Skills。 |
| Skills 缺失、重复或仍是旧版 | 对照 `skills_dir`、`skills` 和 `conflicts`。核对客户端是否禁用了目标 Skill，项目目录中是否另有同名副本。无冲突时用原安装选项重跑 `ueagent setup --global` 再查状态。若仍未显示，重新启动客户端。 |
| `experience_present` 为 `false`，或笔记无法更新 | 按 `experience` 核对实际位置和当前账户的读写权限。笔记遗失时可从备份恢复，或重新初始化空白模板。已有文件不会被重置。照常开发，待可写时再合并[本机经验](HYGIENE.md#machine-experience)。 |

### 迁移与冲突处理

`--global --codex` 会检查 Codex 主目录下旧的 `skills` 目录（默认 `~/.codex/skills`）。仅当[四个指定 Skills](../Agent/GETTING_STARTED.md) 的 `SKILL.md` 与已知发行内容一致时，才会自动迁移对应文件。比较时允许 LF 和 CRLF 差异。原文件修改前会在同目录保留 `.ueagent-*.bak` 备份。

`conflicts` 指出本地修改时，先备份对应文件。再按冲突类型处理。

- **Skill 文件**　用 `ueagent setup --skills-dir "<空的临时目录>"` 提取随包副本，比对正文。全局安装的 `SKILL.md` 末尾另有管理标记。要保留定制版，可单独维护它。要恢复自动更新，先把定制文件移到加载目录之外，再用原安装选项运行 `ueagent setup --global`。
- **Codex 引导**　将个人规则移到标记之外。若备份有完整引导，可只还原这段内容。否则核对后只移除受损的 DevKit 区块，保留其余指令。用 `--codex` 选项重试安装或移除。

## 按问题选择诊断方法

| 要回答的问题 | 第一步 | 要保留的证据 |
| --- | --- | --- |
| 哪段 C++ 在实际运行？ | 让 UBT 为编辑器目标生成编译数据库，用 Agent 的 clangd 查定义和引用，再沿地图与类默认值找到实际消费者。 | 引擎、目标、源文件、诊断 |
| 用例通过后，为什么产物来源仍未核验？ | 先看[核验模式和各项结果](../Agent/VERIFICATION.md#strict-automation)。一次快照可能漏掉稍后加载的模块。只缺历史证据时无需重编。遇到 `STALE` 时，核对实际目标、引擎和模块路径。严格运行留下了摘要时再核对摘要。 | 原运行的 `result.json`、UBT 日志、编辑器日志和已有的产物记录 |
| 卡在了哪条线程？ | 先看覆盖该动作的已有 Insights Trace，缺少所需区间时再采集。可无界面导出计时器。显示帧间隔用 PresentMon；需要定位某次绘制时再打开 RenderDoc。 | Trace、事件边界和筛选后的 CSV |
| 另一名玩家看到了变化吗？ | 运行游戏已有联机用例或 Gauntlet 节点，启动服务端和两个客户端，断言各自拥有的 Pawn、权威与远端状态，再断开一人。 | 各角色日志、构建、地图、传输方式、输入与断言 |
| 游戏用了哪个资产？ | 在 Editor Python 查询 Asset Registry，载入指定资产，读骨架和材质槽，再从正式地图或 Pawn 确认引用。修改后重启读回。 | 对象路径、重启读回值 |
| 能恢复这份输入吗？ | 做 Hygiene 空间预检与归档验证。使用独立 restic 仓库时执行 `restic check --read-data`，恢复到新目录，比较两份文件的 SHA-256。 | 快照 ID、恢复路径和哈希 |
| Windows 迁移后 Launcher 安装报 `IS-0002-DP-06`？ | 先查 `EpicGamesLauncher.log`、确认无残留 UE 进程，再按 [NTFS ACL 与 UE 引擎安装恢复](HYGIENE.md#ntfs-acl-ue-recovery) 对卷根、引擎目录与 `.egstore` 做只读 ACL 检查，并排查提权与安全软件拦截。 | Launcher 日志片段、只读 ACL 输出 |

### 索引 UE 模块，导出性能统计

PowerShell 中将 `$engine` 设为引擎根目录，`$project` 设为工程文件绝对路径，`$run` 设为新证据目录。将编辑器目标名和 `$source` 替换为项目实际值。UBT 提供 UHT 生成头和 UE 宏的编译参数。检查 clangd 日志是否命中了该文件的编译命令。

~~~powershell
& "$engine/Engine/Build/BatchFiles/Build.bat" -Mode=GenerateClangDatabase MyGameEditor Win64 Development "-Project=$project" "-OutputDir=$run"
clangd "--compile-commands-dir=$run" "--check=$source"
~~~

在执行测试的进程添加 `-trace=frame,cpu,gpu -tracefile=...`，用绝对路径执行下例，打开 CSV 核对计数和时间单位。比较前后两次性能时应固定输入、地图、构建配置、分辨率和预热区间。固定步长与截图读回会影响帧时间。

~~~powershell
"TimingInsights.ExportTimerStatistics `"$run/timers.csv`"" | Set-Content "$run/export.rsp" -Encoding ascii
& "$engine/Engine/Binaries/Win64/UnrealInsights.exe" "-OpenTraceFile=$run/game.utrace" -NoUI -AutoQuit "-ExecOnAnalysisCompleteCmd=@=$run/export.rsp"
~~~

PresentMon 2.x 可用 `--process_id PID --timed 15 --terminate_after_timed --output_file frames.csv`；引擎附带的 1.8 使用单横杠选项。选择同一交换链、同一游戏阶段内大于零的帧间隔，按毫秒排序，用最近秩计算 P95、P99。报告中写明 1% Low 的算法，例如用 1000 除以最慢 1% 帧间隔的均值。本次账号启动 ETW 会话时被拒绝。需要检查具体 Draw Call 或渲染目标时，用 RenderDoc 手动检查事件和管线状态。[PresentMon CLI](https://github.com/GameTechDev/PresentMon/blob/main/README-ConsoleApplication.md) · [Insights 导出](https://dev.epicgames.com/community/learning/knowledge-base/lwx6/unreal-engine-unreal-insights-automated-trace-analysis-and-csv-export) · [Gauntlet](https://dev.epicgames.com/documentation/en-us/unreal-engine/running-gauntlet-tests-in-unreal-engine)

### 判断优化前后能否比较 {#performance-comparison}

先找两次运行中同一段操作的 Trace 和导出数据，按[交付证据清单](../Agent/VERIFICATION.md#delivery-evidence)核对缺口。DevKit 0.15.0 的 `ueagent perf` 可以离线分析 Unreal Insights 导出的 CPU 事件。游戏无需再次启动。`ueagent compare` 仍用于比较位移，构建资源监控记录编译负载。

分别记录三项结论。

| 问题 | 需要保留的依据 |
| --- | --- |
| 实际跑了什么？ | 分别记录基线和候选的提交、引擎版本、构建配置、实际运行的程序和配套数据摘要。 |
| 两次能比吗？ | 写明预期改变的因素。核对硬件、分辨率、画质、地图、种子、输入、预热和缓存状态。按相同事件截取区间，分开记录无录屏实时运行和诊断采集。 |
| 性能变了吗？ | 对可比区间写明样本数、单位和统计口径。可报告帧时间 P50、P95、P99，分列游戏线程、渲染线程和 GPU 耗时。按事先约定的项目阈值判断改善、持平或退步，单列玩法断言结果。 |

例如，基线测的是冷启动，候选测的是预热后运行，即便平均帧率从 60 升到 80，也只能记录观测值。将优化结论留为证据不足，先找同样冷启动的候选数据，确实缺失时只补这一段。

#### 从一次地图重建查到整帧等待

玩家打开地图时，游戏线程可能先等待资源，再重建场景。你可以查三段时间。游戏线程在重建之前等了多久？重建内部有多少时间在等？重建结束后，这一帧还有多少等待？

**1. 导出同一份 Trace 的两条轨道。** 上面的 `timers.csv` 只含汇总值。另存以下两行到 `D:/run/events.rsp`。每次运行使用独立目录。把示例路径替换成实际的绝对路径。

~~~text
TimingInsights.ExportTimingEvents "D:/run/frames.csv" -columns=ThreadName,ThreadId,TimerId,TimerName,StartTime,EndTime,Depth -threads=*Frames
TimingInsights.ExportTimingEvents "D:/run/game-thread.csv" -columns=ThreadName,ThreadId,TimerId,TimerName,StartTime,EndTime,Depth -threads=GameThread
~~~

~~~powershell
& "$engine/Engine/Binaries/Win64/UnrealInsights.exe" "-OpenTraceFile=D:/run/game.utrace" -NoUI -AutoQuit "-ExecOnAnalysisCompleteCmd=@=D:/run/events.rsp"
~~~

**2. 按事件选帧。** 进入导出目录。把 `RebuildScene` 和 `BeginMap` 换成项目在同一线程上记录的计时器名称。只看一帧时可省略 `--start-event BeginMap`。

~~~sh
ueagent perf analyze --frames frames.csv --events game-thread.csv --event RebuildScene --start-event BeginMap
~~~

默认设置选择 `GameThread` 上第一次出现的目标事件，并在 `Game Frames` 里查找完整包含它的唯一帧。`--occurrence 2` 选择第二次。其他轨道需要在导出时选择对应线程，再用 `--thread` 和 `--frame-track` 指定名称。

工具把 `MainThreadWaitingOnAsyncLoadingThread` 的等待区间裁剪到所选帧内，再合并重叠部分。结果以毫秒表示。假设事件持续 12 毫秒，整帧等待 8 毫秒，其中 3 毫秒落在事件内。两者合计覆盖 17 毫秒。直接相加会多算 3 毫秒。

| `metrics` 字段 | 统计区间 |
| --- | --- |
| `frame_ms`、`event_ms` | 整帧耗时、目标事件耗时 |
| `wait_frame_ms` | 整帧内的等待 |
| `wait_before_ms`、`wait_during_ms`、`wait_after_ms` | 帧内目标事件之前、之中、之后的等待 |
| `start_to_event_end_ms`、`wait_start_to_event_end_ms` | 从指定起点开始到目标事件结束的总耗时及其中的等待 |

最后一行需要传入 `--start-event`。工具选取开始时间不晚于目标事件的最近一次起点事件。这个区间可以跨帧。你可以用它检查等待是否转移到了更早的帧。

所选线程缺少等待计时器时，先检查通道和过滤条件。你可以用 `--wait` 指定另一个计时器，也可以用 `--no-wait` 省略所有等待字段。缺少记录不能证明等待为零。

**3. 比较独立采样。** 为每次采样准备一份 `context.json`。把下列示例值全部替换为当时的记录。用 `artifact` 标识实际运行的程序和配套数据。你仍需核实这些文件的来源。

~~~json
{
  "artifact": "build-A",
  "conditions": {
    "hardware": "workstation-1",
    "engine": "UE 5.9.0",
    "configuration": "Win64 Development D3D12 High",
    "resolution": "1920x1080",
    "map": "Main",
    "input": "open map once, seed 42",
    "warmup": "one unmeasured launch",
    "cache": "warm",
    "capture": "CPU + frame trace, no recording"
  }
}
~~~

每个字段都要填写非空字符串。你可以在 `conditions` 中加入帧率上限等额外字段。两组必须使用相同的字段和值。每组内的 `artifact` 必须一致。两组可以使用不同产物。若在同一份程序里切换功能开关，请另存命令行，说明两组唯一改变的因素。

~~~sh
ueagent perf analyze --frames frames.csv --events game-thread.csv --event RebuildScene --start-event BeginMap --context context.json --output a1.json
~~~

两个命令默认把 JSON 写到标准输出。`--output` 只创建新文件。对其他三份独立采样重复这一步，分别保存为 `a2.json`、`b1.json`、`b2.json`。把四份结果放在同一目录，再运行以下命令。

~~~sh
ueagent perf compare --before a1.json a2.json --after b1.json b2.json --output comparison.json
~~~

命令报告两组中位数。`delta_ms` 等于修改后减去修改前。缺少条件、条件不同或统计口径不同都会让比较返回非零退出码。工具会核对报告中的 SHA-256 摘要。任意两份报告重复使用帧文件或事件文件都会导致比较失败。工具无法从两个摘要判断这两个文件是否来自同一份 Trace。请保留原始记录和导出命令。

每组只有一个样本时，差值只供观察。命令成功只说明工具完成了比较。项目仍需检查采样条件、实际产物、玩法和画面。CPU 事件耗时无法说明 GPU 耗时或玩家看到的帧率。

### 在自己的工程复做诊断

- **Gameplay C++。** 在 clangd 客户端指定 UBT 生成的编译数据库。从真实类头文件跳到一个重写方法的定义，从第二个源文件查引用，再用类型层次打开引擎基类。在 `Intermediate/Build/.../Inc/<Module>/UHT/*.gen.cpp` 中找到反射包装调用并跳回游戏函数，记录文件和行号。导航失败时先用 UBT/UHT 构建目标，再判断是否需要改源码。
- **帧耗时。** 用同一构建、输入和实时模式运行两次，保留两份事件文件与 Trace。在上面的响应文件中写入 `TimingInsights.ExportTimingEvents "D:/run/ticks.csv" -threads=GameThread -timers=FEngineLoop::Tick -columns=StartTime,EndTime`。Windows 下引号内的路径使用正斜杠。按动作区间选择连续引擎帧，计算墙钟间隔，分别报告 GPU 查询和整段 Trace 的 Tick 分布。两个区间对齐后即可结束，缺失的时钟单独注明。
- **打包联机。** 先执行 `RunUAT.bat RunUnreal -project=GAME.uproject -build=STAGED_DIRECTORY -platform=Win64 -configuration=Development -test=UE.BootTest`。再替换为 `-test=UE.NetworkAutomation.ListenServer -map=/Game/Maps/YOUR_MAP -clientip=127.0.0.1`。保留各角色日志。工程负责提供测试输入，断言两个不同所有者、权威和远端位移，并在断言完成后显式退出。两人加入后节点超时只证明建立了连接。项目已有打包测试提供同类断言和退出机制时，可直接使用。
- **开发效率取证。** 修复前后用 `ueagent run --project GAME.uproject --native --test Full.Test.Name` 运行同一用例。用可重复的 `--editor-arg` 与项目测试脚本的插件配置对齐。原生目标每轮由 UBT 核对增量依赖。从每次运行的 `commands.jsonl` 统计构建和测试，保留失败与通过的 UE 报告，并写明实际读到的界面、游戏状态或工作量。帧率或开发效率收益需要单独的可比基线。

### 复现低分辨率场景

在一次性 D3D12 游戏宿主中启用 UE 的 RenderDoc 插件，将插件的二进制路径指向官方工具安装目录，以 `-AttachRenderDoc` 启动并等待游戏 HUD 出现。本例在 960×540 窗口设置 `r.ScreenPercentage 50` 后执行 `renderdoc.CaptureFrame`。保存 Saved/RenderDocCaptures 中的 RDC 和 SHA-256。缩略图保留画面症状，XML 保留真实 D3D12 命令。

~~~powershell
renderdoccmd thumb -o frame.png $capture
renderdoccmd convert -f $capture -o frame.xml -c xml
Get-FileHash -Algorithm SHA256 $capture
~~~

在 `RSSetViewports` 中读取 Width 与 Height，或在 RenderDoc 事件浏览器选中绘制调用并检查光栅器视口。保留抓帧和测量结果。本例的 XML 约 0.8 GB，可从 RDC 再生成。

### 检查实际交付目录

使用项目现有的 RunUAT BuildCookRun 或 BuildGraph 脚本和既定地图清单、构建配置。启动打包目录内的可执行文件，记录哈希，从正式入口验收。Gauntlet 使用项目节点名运行 `RunUAT RunUnreal -project=... -build=... -test=...`，节点负责指定角色和游戏通过条件。每个客户端单独保留日志。复制问题可启用 Network Insights，只有引擎事件不足以解释传输现象时再按需用 TShark。

发布时可以对指定源码或交付目录执行上游工具。`gitleaks git . --redact` 检查历史中的凭据，`syft dir:STAGE -o spdx-json=sbom.json` 生成交付目录软件清单，`osv-scanner scan source -r STAGE` 检查支持的依赖清单。报告保存在本地，许可证结果与上游声明逐项核对。这些命令属于操作指南。[Gitleaks](https://github.com/gitleaks/gitleaks) · [Syft](https://github.com/anchore/syft) · [OSV-Scanner](https://google.github.io/osv-scanner/usage/scan-source)

### 检查资产与移植依据

先看工程源码、导入设置和引用数据。Editor Python 中用 `unreal.AssetRegistryHelpers.get_asset_registry()` 按类枚举资产，载入指定网格，用 `mesh.get_editor_property("skeleton")` 和 `mesh.get_editor_property("materials")` 读取骨架与材质。动画变更要核对源曲线、重定向、压缩求值和实际 Pawn 上的姿态。外部交换文件输出到新目录。需要 Blender 时可用 `blender --background --factory-startup --python inspect_asset.py -- input.fbx` 执行工程自己的检查脚本；此项仅提供操作指导。

移植研究记录原版修订、许可证、源码函数或资源路径、实测输入与行为。游戏资产与研究结果保存在获授权的工程。已有 PCK Inspector 可读取其支持的包。只有源码或元数据无法回答具体问题时才选格式专用工具。本次已验证工作流没有使用动态插桩或二进制反编译。

指定窗口录制、录像对齐与 FFmpeg 操作见[视觉与媒体](MEDIA.md)。
