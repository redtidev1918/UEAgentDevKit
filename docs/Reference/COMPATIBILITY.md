# 当前能力与兼容性

Python 需要 3.11+。下表中的既有工作流与实机证据适用于 Windows x64。引擎小版本、具体输入、测量和例外保存在[历史实机验收](ACCEPTANCE_HISTORY.md)。

## Apple Silicon 预览

| 能力 | 支持范围与证据 |
| --- | --- |
| CLI 安装、指定工程与引擎识别、磁盘预检 | macOS CI 覆盖。真实 TestHost 验收还会检查工程身份和工具路径。 |
| 原生 Editor Automation 与报告判定 | 已在 Apple Silicon、Epic UE 5.8.4 和 Xcode 27.2 上实测。TestHost 原生编译成功，`DevKit.Observation.ActorLocation` 为 `Success`，零错误、零警告，导出的报告通过 CLI 校验。范围为 Editor Automation / NullRHI。macOS CI 使用替身引擎覆盖 Python 调用流程。见 [实机验收步骤](../Guides/ENVIRONMENT.md#macos-apple-silicon)。 |
| 自动 MCP 发现与安装、窗口采集、Windows 文件关联和 Shipping 打包 | 使用既有 Windows 工作流。 |

## Windows x64

| 能力 | 交付方式与证据 | 边界 |
| --- | --- | --- |
| 工程识别、Profile、原生 Automation、报告判定 | 内置 CLI | 使用目标工程和构建中存在的完整测试名。 |
| 编辑器操作 | 可选 MCP Provider | 对持有工程的编辑器验证所需能力，见下表。 |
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

## 引擎与 Provider

| 环境 | 实测路线 |
| --- | --- |
| UE 5.8.4 | Epic MCP 与 Niagara toolsets 读写 Niagara。Monolith 用于支持的蓝图、AnimGraph 和运行时动画查询。UmgMcp 用于按工程绑定的控件操作。 |
| UE 5.4.4 | PinWright 本地 HTTP 与蓝图读回。可选 BlueprintMCP stdio 桥有独立的安装步骤及验证范围。 |
| 其他引擎版本或商业集成 | 探测本地已装的兼容 Provider，实际读回所需资产或图后再确认能力。 |

路由见[编辑器指南](../Guides/MCP.md)，权限和恢复见[诊断指南](../Guides/DIAGNOSTICS.md)，独立安装的依赖及许可见[第三方说明](https://github.com/redtidev1918/UEAgentDevKit/blob/main/THIRD_PARTY.md)。
