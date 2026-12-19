# 功能与兼容性矩阵

> 职责边界：本页仅记录**实际测试过的系统、引擎与 Provider 能力边界**。具体排障方法见[诊断指南](../Guides/DIAGNOSTICS.md)，历史实机细节见[历史实机验收](ACCEPTANCE_HISTORY.md)。

## 0.16.0 构建与资源保护 {#build-0160}

Windows 实测使用了 [0.16.0 的功能代码](https://github.com/redtidev1918/UEAgentDevKit/commit/4fe28a60598d918ae5081a271c988eabf0eb6c39) 和 UE 5.9.0。候选 CLI 给 UBT 传入了 `-MaxParallelActions=1` 和 `-UBANoDetour`。UBT 确认编辑器目标无需重新编译。编辑器在 NullRHI 下完成了预期用例。DevKit 把加载的模块追溯到先前的干净构建，严格核验通过。独立的 Windows 子进程测试检查了受控停机。测试没有制造整机冻结。

[Windows CI](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/50477260504)、[macOS CI](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/50477260541) 和[文档检查](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/50477260506)均通过。Mac 上的 UE 未实测。[构建选项](../Guides/HYGIENE.md#build-resources)只影响直接编译阶段。开发者按机器和任务选择内存下限。

## 0.15.0 离线 CPU 分析 {#perf-0150}

Windows 上的复核使用了 UE 5.8.4 和 5.9.0 的 CPU 与帧记录。Unreal Insights 5.9.0 导出了带起止时间的 CSV。[`ueagent perf`](../Guides/DIAGNOSTICS.md#performance-comparison) 的结果与独立计算一致。两份样本的缓存条件不同，对照命令拒绝了这组输入。

[功能提交](https://github.com/redtidev1918/UEAgentDevKit/commit/2d5e0ab6a5924df01a9616169a59768326aed794)通过了 [Windows CI](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/50460894868) 和 [macOS CI](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/50460894842)。本版只增加离线分析能力。维护者仅为 0.15.0 豁免了 Windows x64 和 Apple Silicon 上的 UE 实机构建和编辑器自动化。现有记录不覆盖 GPU 耗时、游戏运行包身份或性能收益。

## 0.14.1 严格验收范围 {#strict-0141}

本次只调整必跑用例完整性和原生构建产物身份判定。[候选 1f43c24](https://github.com/redtidev1918/UEAgentDevKit/commit/1f43c24526d535bdf2b6187dbf9b37563d2d0175)之后的发布整理仅涉及文档和发布记录。

| 检查项 | 证据和范围 |
| --- | --- |
| [Windows CI](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/49528805870) | 通过，包括自动化测试、制品校验、wheel 与源码包分别安装。 |
| Windows x64 · UE 5.9.0 | 原生 C++ 小工程 AgentDevTestHost 运行 `DevKit.Observation.ActorLocation`。Editor Automation 使用 NullRHI，严格验收和离线复核均为 `PASS`，清单 `COMPLETE`，产物 `VERIFIED`。未测试渲染画面。 |
| [macOS CI](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/49528805881) | 候选的两次排队均因托管运行器容量不足而结束，测试步骤未执行。 |
| [文档提交 b12f030 的 macOS CI](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/49542442432) | 后续自动触发的 CLI 安装检查和回归测试通过，未运行 UE。 |
| Apple Silicon 真实 UE | 未验证。本次没有在该平台运行原生构建和 Editor Automation。 |

**两项 macOS 豁免仅适用于 0.14.1。** 后续版本按[发布前检查](../CONTRIBUTING.md#发布前逐项核对)选择受影响的平台和功能。严格验收仍需核对[必跑清单与产物身份](../Agent/VERIFICATION.md#strict-automation)。

## 一览：哪些开箱即用，哪些需要配置

Python 需要 3.11+。安装 `ueagentdevkit` 后，各项能力的前置条件如下：

| 类别 | 包含能力 | 是否需要 MCP | 额外前提 |
| --- | --- | --- | --- |
| **CLI 开箱即用** | 工程与引擎发现（`doctor`）、原生 Automation 测试（`run --native`）、报告核验（`check-report`）、磁盘预检与工程治理（`hygiene`） | **不需要** | 本机 UE 工程（C++ 目标需匹配编译器） |
| **编辑器连接与资产操作** | 视口读回、Blueprint / AnimGraph / Niagara / UMG 读写 | **需要** | 对应引擎版本的兼容 MCP 后端（见下方「引擎与 Provider」） |
| **玩法重放与视觉对比** | PIE 输入重放与断言（`scenario`）、视频分析与画面对比（`media`）、OBS 录制 | 按需（渲染 PIE 依赖编辑器后端） | 游戏侧 Scenario 配置、按需安装 `ueagentdevkit[media]` / FFmpeg / OBS |
| **原生诊断工具链** | UBT 编译数据库 + clangd、Unreal Insights、RenderDoc、Gauntlet | **不需要** | 直接调用上游官方工具 |

## 引擎与 Provider 实测路线

| 环境 | 实测路线 |
| --- | --- |
| UE 5.9.0 · Win64 · Codex | [默认 Epic MCP](../Guides/MCP.md#win64-ue-59-隔离预览) 已验证视口、指定蓝图图引用和 Codex CLI 注册。原生 `DevKit.Observation.ActorLocation` 另有 TestHost 证据。此路由不提供 AnimGraph 写入。见[实机记录](WINDOWS_RUNTIME_REGRESSION.md)。 |
| UE 5.9.0 · Win64 · 外部工具 | [UE-MCP 1.4.16 直连](../Guides/MCP.md#upstream-animgraph)经本地 MCP 客户端验证现有 AnimGraph 读图、断开指定连线、改引脚默认值、编译保存、重启读回及 PIE 根骨骼变化。见[分项证据](ACCEPTANCE_HISTORY.md#upstream-animgraph)。独立 Codex 会话、其他节点、UMG、Niagara 和 macOS 未验。 |
| UE 5.8.4 · Win64 / macOS | Epic MCP 与 Niagara toolsets 读写 Niagara。Monolith 用于支持的蓝图、AnimGraph 和运行时动画查询。UmgMcp 用于按工程绑定的控件操作。 |
| UE 5.4.4 · Win64（历史实机） | PinWright 本地 HTTP 与蓝图读回。可选 BlueprintMCP stdio 桥有独立的安装步骤及验证范围。 |
| 其他引擎版本或商业集成 | 探测本地已装的兼容 Provider，实际读回所需资产或图后再确认能力。 |

## Windows x64

Win64 的 UE 5.8.4 和 5.9.0 TestHost 均通过视口读取和原生 Automation。5.9.0 的默认 Codex 路由还读回了指定蓝图的图引用。见 [Windows 发版实测](WINDOWS_RUNTIME_REGRESSION.md)。其他条目以各自记录的引擎和插件版本为准。

| 能力 | 交付方式与证据 | 边界 |
| --- | --- | --- |
| 工程识别、Profile、原生 Automation、报告判定 | 内置 CLI | 使用目标工程和构建中存在的完整测试名或按点分段的组名。 |
| 编辑器操作 | 可选 MCP Provider | 对持有工程的编辑器验证所需能力，见上表。 |
| 输入重放、断言与时间线 | 内置 Scenario 与证据工具 | 游戏维护地图、输入、时间映射和业务断言，渲染 Scenario 依赖其支持的编辑器 Provider。 |
| 内部视口与游戏混音 | 可选 UE 采集插件和媒体依赖，已在 PIE 实测 | 首次录制前在目标项目安装并编译插件。 |
| 外部游戏窗口 | 可选 OBS 集成，0.8.1 的精确标题 Game Capture 已在打包 D3D12 Development 游戏实测 | 使用独占场景。另一个 Shipping 进程拒绝访问。显式 Windows Graphics Capture 仍属实验性，在测试账号受阻。 |
| 视频分析与对照 | 内置命令，按需使用 FFmpeg 与 FFprobe | 解码、计算哈希，并按已观测事件对齐影像。 |
| clangd、Insights、RenderDoc | 已实测的外部工作流 | UBT 编译数据库与真实 Gameplay 跨文件导航、CPU 计时器无界面导出及 D3D12 抓帧。直接调用上游工具。 |
| 原生 Gauntlet | 已在打包监听服务器与两个客户端实测 | 所有权、位移及退出条件由游戏提供。 |
| PresentMon | 测试账号受阻 | 创建 ETW 会话需要权限，实际呈现帧间隔仍缺测。 |
| 磁盘预算、归档与恢复 | 内置 Hygiene 命令 | 检查目标卷，清理前验证恢复。 |
| restic 与 Gitleaks | 已实测的外部工作流 | 分别验证本地恢复和限定 Git 历史扫描。远端恢复需另有实证。 |
| Blender 无界面检查、跨引擎研究及额外供应链检查 | 仅文档指导 | 出现具体资产、源码或分发问题时选择上游工具。 |

Git LFS 检测和显式恢复适用于 Windows 与 macOS。本轮实机恢复使用 Apple Silicon 上的 Windborne 检出，Windows 覆盖为 CI。详见[环境指南](../Guides/ENVIRONMENT.md#git-lfs)。

## macOS Apple Silicon

| 状态 | 能力与证据 |
| --- | --- |
| UE 5.9.0 · Apple M4 | 2026-12-13 实测 ARM64 编译、NullRHI 原生 Automation、Epic MCP 视口读回。游戏工程另通过 Metal SM6 双人 PIE，实测启动和客户端转向。该次测试仅覆盖联机和操控，画面仍有异常。指定蓝图读取、打包和音频质量待验。 |
| 正式支持 | CLI、原生工程选择器、已登记引擎发现、原生 Automation 和报告校验。真实 TestHost 使用 Apple Silicon、Epic UE 5.8.4 与 Xcode 27.2。 |
| 限定范围正式支持 | UE 5.8.4 上已实测的 Epic MCP、Monolith 0.25.0 和 UmgMcp 1.0.12 工作流、渲染联机 PIE、本地 ARM64 Shipping 暂存与启动、带保护的存储恢复。见[实机矩阵](FEATURE_PARITY.md)。 |
| 实验性 | 视口与游戏音频采集、OBS 和独立 ScreenCaptureKit。已有真实音视频样本，持续运动质量和时序仍需验收。 |
| 待验 | 打包多人、分发签名、尚未验证的 Provider 能力及旧版引擎。 |

路由见[编辑器指南](../Guides/MCP.md)，权限和恢复见[诊断指南](../Guides/DIAGNOSTICS.md)，独立安装的依赖及许可见[第三方说明](https://github.com/redtidev1918/UEAgentDevKit/blob/main/THIRD_PARTY.md)。

## 0.14.0 构建资源治理

| 平台 | 采样与降级 | 证据边界 |
|---|---|---|
| Windows x64 | psutil 物理内存、CPU 与进程，GetPerformanceInfo 提交量，PDH 读页和磁盘计数器，卷总线提示 | 模拟主机、临时目录、子进程及执行器日志测试。真实 UE 5.8/5.9 构建、限流效果和压力取消待验。 |
| Apple Silicon macOS | 统一内存可用量、系统压力、Swap、diskutil 卷属性。无 Windows 提交量推算 | Mock 与 CLI 夹具验证。真实 UE 构建、采样精度及压力取消待验。 |

0.14.0 经维护者明确同意，仅本次豁免双平台真实 UE 构建门槛。仍要求 Windows 与 macOS CI 通过。既有引擎和 Provider 实测不替代本版验收。本版旨在降低高负载风险，未证明解决整机冻结。无需制造冻结验证。详见[构建计划与恢复](../Guides/HYGIENE.md#build-resources)。

如需回退，在独立环境固定 `ueagentdevkit==0.13.2`，保留原有 extras。先备份并移除本版新增配置字段，恢复匹配版本的 Skills。旧 CLI 不识别新任务账本，未解除的暂停仍须遵守。0.14.x 以引擎和 MCP 兼容性、构建稳定性、缺陷与安全维护为主。大型新模块暂缓，待新的实际需求和维护预算明确后重评。
