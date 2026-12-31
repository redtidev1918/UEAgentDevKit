# Windows 与 macOS 功能对等

UE 5.9.0 的[默认连接](WINDOWS_RUNTIME_REGRESSION.md)仅在 Win64 验证。下表中 macOS 的 UE 5.8.4 证据不能外推到 5.9。

这个专项同时面向 Windows x64 和 Apple Silicon。要查发行版支持范围，看兼容性矩阵；要查每项功能在两端实现了什么、验到了哪里，看下表。Windows 的结果只适用于该条记录的引擎、Provider 和场景。待验收的能力仍需在目标平台跑真实 UE 并留日志和报告。CI 和替身引擎用于检查回归与分发。

| Windows 基准和公开入口 | 平台依赖 | macOS 实现与验收 |
| --- | --- | --- |
| CLI、Skills 与离线手册，`setup --skills-dir` | Python wheel、sdist 和客户端 Skills 目录 | 已在 Apple Silicon 安装 GitHub wheel 与 PyPI 版本并校验报告。Skills 有 CI，待验证真实客户端加载。 |
| 引擎及工程识别，`doctor` 与 Profile | 注册表、Launcher、编辑器进程与 PowerShell | 已用 UE 5.8.4 验证指定工程和引擎。`doctor` 和 `connect --dry-run` 已通过 Unreal 安装登记自动找到 SSD 上的 UE 5.8.4。原生选择器实测选中同一个 TestHost。Launcher 清单路径有回归覆盖，本机清单没有 UE 5.8 的有效条目。 |
| 文件关联和桌面脚本，`association`、Connect、Test-Play | 注册表、Shell verb、junction、cmd、PowerShell | `association` 已通过 Launch Services 实查到 Epic UnrealEditorServices。`open` 启动了 Epic 的引擎选择对话框，其中列出 SSD 上的 UE 5.8。选择 5.8 后已核对实际启动的编辑器路径与 TestHost 工程参数。Finder 修复及桌面入口待验。 |
| 原生 UBT、`run --native`、`check-report` | UBT 入口、编辑器路径及进程组清理 | 真实 UE 5.8.4、Xcode 27.2 编译链接通过，NullRHI 执行 `DevKit.Observation.ActorLocation` 成功并导出 JSON，编辑器正常退出。 |
| Provider 发现和编辑器复用，`doctor --mcp`、`connect` | CIM、TCP 监听归属、参数身份、网关文件、Saved 日志 | v0.11.0 实机在 UE 5.8.4 上通过 Epic MCP 的工程参数、编辑器路径、回环监听 PID 和工具调用验证。其他 Provider 待验收。 |
| Provider 启用、安装与回退，`connect --auto-enable/--build-source/--no-install` | 平台白名单、Win64 目录、Build ID、RunUAT、回滚和路由 | Mac UE 5.8.4 已验证 UmgMcp 固定源码安装和 Epic 到 Monolith 的实机回退，其余覆盖见各 Provider。 |
| Provider 注册和传输 | Codex/Claude、HTTP、stdio、鉴权文件、动态端口 | 需验证客户端加载、工程归属与真实工具调用。覆盖 Epic MCP、Monolith、PinWright、BlueprintMCP、UmgMcp 和已登记可选 Provider。 |
| 编辑器控制与输入，`pie-lab`、`pie`、`scenario`、`uap-lab` | Editor MCP、UnrealAgentPlayer、Remote Control、启动与 PID 归属 | Apple Silicon UE 5.8.4 的 `pie` 经 Monolith 在渲染模式实测，W 输入移动默认 Pawn 839.47 cm，生成 14 帧并清理 PIE 世界。固定版本 UAP 的两个 Mac 模块已原生编译并加载，渲染 PIE 注入 W 后移动 1,166.32 cm，生成视频和独立 NullRHI 追踪。双人网络 PIE 已验证 Listen Server 与 Client 建连、两端 Pawn 可接收输入并退出会话。定向 W 输入将客户端本地 Pawn 移动 659.96 cm，服务端本地 Pawn 保持静止。随后在服务端移动 Pawn，客户端副本与服务器坐标相差 0.01 cm。两项断言通过，PIE 会话正常退出。独立打包多人待验。 |
| 蓝图、动画图、动画资产、运行时姿态与 `verify-animation` | Provider 读回、资产路径、Profile | 待按 Windows 证据对照连线、输出姿态和运行时断言。 |
| Niagara、UMG、材质、关卡、数据表和资产、Control Rig | UE 原生 Toolsets 和第三方能力门禁 | Apple Silicon UE 5.8.4 已在重启后读回指定 Niagara 与 UMG 改动，见下文。其他操作与资产类型仍需单独验证。 |
| 资产和 PCK 检查，`inspector`、`hygiene assets`、`pck` | 隔离 UE 命令行、进程保护、路径假设和离线解析 | Mac Asset Registry 命令行已在 SSD 宿主枚举保存的 UMG 资产及引用关系，PCK 分发回归单独验证。 |
| 编辑器内截图、视口视频与混音，`setup --capture-project`、`record`、`mux` | ViewportCapture C++ 插件、UE 渲染和音频、FFmpeg | 已在 Apple Silicon UE 5.8.4 渲染 PIE 编译运行共享插件，验证截图、H.264/AAC 解码和主混音静音区间。约 6 秒含 107 个不同源帧，平均 17.84 fps。编码片尾触发冻结检测，严格引擎帧连续性未通过，画面质量仍待复核。独立双事件标记实验测得音频落后解码画面 101.7 ms 与 28.4 ms。Mac 改用采集时钟调度后，同一标记测试由 19.74 提升到 29.83 源帧每秒，复测偏移为 144.4 ms 与 28.4 ms。同步容差和双平台验收待完成。 |
| 窗口枚举和采集，`windows`、`media windows/window/record` | Win32/WGC、macOS ScreenCaptureKit、OBS WebSocket | Apple Silicon UE 5.8.4 已核对可执行文件、PID 和窗口 ID。OBS 录出 6.2 秒、30 fps，含两次游戏音效与间隔静音，起始冻结待复核。录制器不切换前台后，ScreenCaptureKit 实测交付 181 个完整源帧、6.14 秒、29.5 fps，含两次游戏音效及静音。原生与成片帧数一致，时间戳单调。后续双事件测试在原生和转码成片各解出 180 帧，两次声音都在，但两份文件均只检出第一次画面标记。首事件音频落后成片画面约 83 ms。第二次标记与画面相似度告警重叠，持续运动和双事件同步验收仍开放。Windows WGC 仍属实验性。 |
| 时间线、视频对照、逐帧与视觉校验，`timeline`、`compare`、`media analyze/check-frames/compare-video` | FFmpeg/FFprobe、时间归一、清单和接触表 | Mac 已用真实 ScreenCaptureKit 原片和转码成片运行 `media compare` 与 `media compare-video`，输出三组指定时间的配对帧和 5.75 秒并排视频。两份输入音轨均成功解码。时间线已在同一实机运行中索引两个引擎帧事件和三组图像，未报输入警告。玩法事件画面对齐和视口严格引擎帧连续性仍待验。 |
| Cook、构建、Shipping 和 `hygiene package-*` | RunUAT、目标平台、包体验证、锁和接受流程 | Apple Silicon UE 5.8.4 原生编译、Cook 和分阶段打包通过。本地签名的 ARM64 TestHost 独立启动并渲染模板地图。候选包接受与失败候选拒绝已验证，已实测拒绝回收正在运行的候选包副本，退出后回收成功。分发签名待验。 |
| 磁盘策略、预检、卷预留、运行和缓存生命周期 | Windows 文件锁和句柄、UBA、移动盘、Zen/DDC | 已验收 SSD 预检、原生运行、显式 Zen 与文件系统 DDC 落盘。Mac 日志轮转和卷占用互斥已通过回归。`hygiene volumes` 实机识别出两个不同的 APFS 文件系统。已在两个 APFS 卷实测容量预留拒绝、跨进程互斥和释放后重新取得锁。 |
| 审计、LFS 保护、去重、迁移、归档、验证、释放和恢复 | Git/LFS、重解析点、文件排他访问和实际分配空间 | macOS 已在 SSD 对真实 UE 采集缓冲区完成计划、归档、验证与恢复，字节及 SHA-256 一致。Mac 手动释放已在 SSD 实测拒绝打开的文件，关闭后释放并还原相同字节。旧包安全回收已实测。把已恢复的真实 UE 缓冲区复制到独立 APFS 卷后，`hygiene migration` 通过。改动副本时报告不一致，重新复制后 SHA-256 一致。另把归档、已验证成片和归属记录复制到该独立卷，重定位计划后使用原生 restore 恢复相同字节，并确认拒绝覆盖不同内容。该验收采用迁移后同卷恢复。 |
| 诊断、多人、Insights、代码导航、渲染计时 | Gauntlet、clangd、Insights、D3D12/RenderDoc/ETW/PresentMon | Mac Unreal Insights 对真实 UAP NullRHI trace 无界面导出计时 CSV，含 4,676 条数据。首次冷启动在导出后超过 45 秒上限，复测约 2.61 秒正常退出并导出相同数量的记录。UBT 生成原生编译数据库，clangd 读到了实际命令并定位 UE 定义，宏内重构检查仍报 1 项。打包多人、Metal 帧诊断和等价的呈现帧计时待验。 |

共享路由、插件计划、协议和报告。平台层负责可执行文件与模块路径、进程和监听归属、文件句柄、原生采集与打包。Provider 验收需确认 PID、工程、引擎和实际工具结果。

按 Provider、编辑器与资产、视觉证据、Cook 与生命周期、性能和全量回归的次序推进。沿用两端 CI，留存真实日志、配置、JSON 和采集物。局部受阻时在对应行记录原因、替代方案和剩余工作。

见[当前兼容性矩阵](COMPATIBILITY.md)与[历史 Windows 实机验收](ACCEPTANCE_HISTORY.md)。

Windows 终验执行 [实机回归脚本与清单](WINDOWS_RUNTIME_REGRESSION.md)。

## v0.11.0 里程碑

| 里程碑 | 范围 |
| --- | --- |
| M0 | 审计 Windows 工作流、依赖、测试及证据。 |
| M1 | 平台适配、Provider 发现、启用、安装和回退。 |
| M2 | 编辑器控制、蓝图、AnimBP 和 Niagara。 |
| M3 | 截图、录制、音频和视觉分析。 |
| M4 | Cook、Shipping、工程清理、备份和恢复。 |
| M5 | 双平台实机回归、文档、性能与发布。 |

优先使用 UE 原生能力，其次复用成熟开源实现，确有需要时编写原生平台后端。发现真实平台耦合时再提取共享边界。未来新增正式能力需同时考虑两端。

## 各 Provider 状态

| Provider | macOS 路线与证据 |
| --- | --- |
| Epic MCP | 引擎内置实验插件，Mac 已实测相机读回与 Niagara 模板概要。 |
| Monolith | 保留 Win64 制品。Mac 源码 BuildPlugin 和空白宿主的 CLI 自动源码安装均通过，安装后真实 MCP 调用成功。Monolith 读到教程 AnimBP 的根、BlendSpace 节点与输出连线。渲染 PIE 的分层混合、状态切换和 Montage 姿态通过。已验证编辑器能力实机回退到 Monolith。已验证执行连线、编译、保存与重启读回。 |
| PinWright | UE 5.4.4 Win64 制品、动态网关、Bearer，Mac 构建与鉴权待验。本机仅有 UE 5.8.4，缺少匹配的 5.4.4 验收引擎。 |
| BlueprintMCP | 固定 UE 5.4 源码与 stdio 桥，Mac UAT 构建和 TCP 桥待验。本机缺少 UE 5.4 验收引擎。 |
| UmgMcp | 保留 Win64 制品。Apple Silicon UE 5.8.4 已实测固定源码 1.0.12 构建、安装、加载和隔离 Codex 配置登记。真实 stdio 工具创建 VerticalBox 和 TextBlock，写入并读回文本并保存 Widget Blueprint。重启 UE 后，DevKit CLI 在新 PID 下读回已保存的控件树。 |
| Nwiro | 商业分发，需确认厂商 Mac 支持或等价方案。 |
| GeneralBlueprint | 用户自装，分发权利与 Mac 实机能力未核实。 |

## Epic MCP 的 macOS 实机覆盖

环境为 Apple Silicon、Epic UE 5.8.4（CL 58902052）及可清理 TestHost。证据按操作计。

| 能力 | Windows 对照 | Mac 证据与待验项 |
| --- | --- | --- |
| 传输与工程归属 | Epic HTTP 发现、目标客户端连接 | 已核对工程参数、编辑器路径和监听 PID，完成协议初始化并列出三个元工具。 |
| 视口相机 | Epic EditorAppToolset 相机读回 | NullRHI 和渲染编辑器会话均实际返回位置、旋转和缩放。 |
| 编辑器状态、日志、对象、Actor、场景 | Epic 与其他 Provider 各有能力 | 已列出工具集，待逐项验证读写和 PIE 操作。 |
| 蓝图 | Monolith 和兼容 Provider 提供图读回 | Epic BlueprintTools 已创建 Actor 蓝图、函数图和 ParityCount 变量，编译并保存成功。重新启动编辑器后读回同一函数图与变量。执行连线与玩法待验。 |
| AnimBP | Monolith 提供节点级图和运行时动画读回 | Epic 已列出引擎内 TutorialTPP AnimBP 的 AnimGraph 和 EventGraph，但图 DSL 返回空。Monolith 已验证根输出连线和两个图节点，渲染 PIE 的分层混合、状态机和 Montage 验收均通过。 |
| Niagara | Windows 已验收特定原生 Niagara Toolset 工作流 | 引擎内含 NiagaraToolsets，已通过自动启用、冷启动和 GetSystemSummary，读回 DirectionalBurst 的两个发射器。已创建工程内系统、读取发射器拓扑、将 Spawn Count 从 20 改为 47，确认 UpToDate 并保存。重启编辑器读回 47。 |
| UMG | UmgMcp 提供控件树读写 | 已用 macOS UmgMcp 在一次性测试工程中实测 Widget Blueprint，见 Provider 行。 |
| 数据表、资产、材质、骨骼和静态网格、曲线、纹理、字符串 | 按 Provider 能力目录 | Epic 已列出对应工具集，真实结果和编辑待验。 |
| Provider 安装、回退、客户端注册 | 固定 Windows 目录和能力门禁 | Apple Silicon 已验 UmgMcp 固定源码安装、工程内 stdio 和 Codex CLI 登记。实机验证了 Epic 端点不可用时回退到 Monolith、读回蓝图图并登记 Codex CLI，通过登记的 URL 调用了工具。Codex Agent 会话内调用待验，本机账号拒绝了两次测试所用的模型。 |

## 候选版本剩余验收

下表记录候选审查时的验收范围。证据路径相对于 SSD 上的 `UEAgentDevKit-mac-verify.0AMwih`。下表记录后续验收项。v0.11.0 发布范围见兼容性矩阵。

| 分类 | 条目 | 复现、通过条件与已有证据 |
| --- | --- | --- |
| 本机已关闭 | 双人 PIE、选择器、安装发现 | 在现有 UAP 宿主运行 `multiplayer-targeted-20261206T123004Z/multiplayer.py`，要求定向 W 只驱动客户端，服务端位移复制给客户端，最后退出 PIE。已通过。运行 `ueagent connect --dry-run` 选择 SSD TestHost，再运行 `ueagent doctor --project PROJECT`。选择器和安装登记均已通过，见 `picker-evidence/selection.json` 和 `association-evidence/registered-engine.json`。 |
| 本机已关闭 | 两个 APFS 卷的预留、竞争、迁移与恢复 | 重新挂载测试映像，对 SSD 目录和映像卷运行 `hygiene volumes`、`cross-volume-budget.py` 与 `hygiene migration SOURCE COPY`。低容量卷必须拒绝预留，进程在两个卷上均需互斥并可重新取得锁。重新定位的归档需恢复同一 SHA-256 且拒绝覆盖异内容。证据见 `recovery-cross-volume-20261206T122113Z` 下的 `volume-budget.json`、`portable-restore.json` 和 `refused-overwrite.log`。 |
| 本机仍开放 | 窗口与视口媒体质量 | 按 `Artifacts/Runs/sck-sync-20261206T121843Z/run-editor.sh` 启动现有宿主，用两个都在可视区的标记触发游戏音效。对同一会话批量运行 `ueagent media window`、OBS 的 `ueagent media record` 及视口录制。要求两次标记和音效均可解码、核对各自偏移，并保留严格 `media check-frames` 验收。已有 `sync-result.json` 与 `freeze-frame-evidence.json`。修正标记位置后，原片和成片都检出两组事件，成片偏移 +30.2 ms 和 −7.1 ms。相似度告警仍有出现。视口负载运行的 39 个引擎帧严格连续，但实际帧率低，且两组同步偏移为 368.4 ms 和 208.4 ms。 |
| 本机仍开放 | macOS 桌面入口、M2 剩余工具 | 用 `ueagent association` 与 `open PROJECT` 验证实际启动已通过，见 `association-evidence/official-editor-process.txt`。Finder 修复与对应桌面流程仍需验收。通过 `ueagent connect PROJECT --capability ROLE --provider PROVIDER --verbose` 与 `ueagent inspector --project PROJECT --report CONNECT_JSON --snapshot SCHEMA_JSON` 逐项验剩余编辑器工具、Blueprint 执行连线及资产操作，写入后编译并重启读回。空白一次性宿主用 `ueagent connect PROJECT --provider monolith --capability editor --build-source` 验证从安装到真实调用。该自动安装及真实工具调用已通过。Blueprint 执行连线已写入、编译、保存并在新 PID 中读回。其余工具逐项验收。 |
| 本机仍开放 | 诊断与独立打包多人 | 使用产物目录的 `export.rsp` 和 `UnrealInsights.app/Contents/MacOS/UnrealInsights -OpenTraceFile=TRACE -NoUI -AutoQuit -ExecOnAnalysisCompleteCmd=@=RSP`。无界面 CSV 导出和正常退出已通过定向回归，见 `diagnostics-parity/repeat-result.json`。实际 ARM64 Shipping 进程的 Metal System Trace 导出 211 个呈现回调，间隔中位数 33.314 ms，P95 49.992 ms。GPU 表已导出，逐进程 GPU 耗时的归因仍待核对。独立打包多人由项目 Gauntlet 节点验证多个角色、权威状态、客户端状态及断开，参见诊断指南。已有 `diagnostics-parity` 与双人 PIE 证据。 |
| 环境阻塞 | 后续 Windows 实机、Codex/Claude 客户端与 Skills、旧引擎及分发签名 | Windows 环境恢复后执行已有实机脚本。Mac 使用可用客户端账号在隔离配置运行真实 MCP 工具并确认 Skills 加载，已有 `codex-agent-parity*/codex.jsonl` 的模型拒绝记录。UE 5.4/5.4.4 与 5.7 等验收沿用匹配引擎，当前 Mac 只保留 5.8.4。`hygiene package-status PROJECT` 核对现有包，分发签名与公证需可用凭据及 Gatekeeper 验收。本地签名 Shipping 证据已通过。 |
| 第三方阻塞 | 可选 Provider 与外部平台工具 | PinWright 需要兼容的 Mac 构建与动态 Bearer 网关验收，BlueprintMCP 需要 5.4 Mac UAT 制品及 stdio/TCP 读回。Nwiro 需厂商支持与授权制品，GeneralBlueprint 需能合法使用的 Mac 制品。逐项用 `ueagent connect PROJECT --provider PROVIDER --capability ROLE` 验证真实工具及工程归属，替代 Provider 只继承已逐项验证的能力。D3D12、RenderDoc、ETW 与 PresentMon 的 Windows 路径仍按原门禁运行，Mac 替代证据见诊断行。 |
