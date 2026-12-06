# UEAgentDevKit

**面向 AI Agent 的 Unreal Engine 开发与验证工具包。**

[![PyPI](https://img.shields.io/pypi/v/ueagentdevkit?color=blue)](https://pypi.org/project/ueagentdevkit/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)](https://pypi.org/project/ueagentdevkit/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20x64%20%7C%20macOS%20arm64%20preview-0078D6)](https://redtidev1918.github.io/UEAgentDevKit/Reference/COMPATIBILITY.html)
[![License](https://img.shields.io/badge/License-MIT-green)](https://github.com/redtidev1918/UEAgentDevKit/blob/main/LICENSE)
[![Docs](https://img.shields.io/badge/Docs-中文%20%7C%20EN-black)](https://redtidev1918.github.io/UEAgentDevKit/)

[English](https://github.com/redtidev1918/UEAgentDevKit/blob/main/README.en.md) · [中文文档](https://redtidev1918.github.io/UEAgentDevKit/) · [快速开始](https://redtidev1918.github.io/UEAgentDevKit/QUICKSTART.html) · [CLI 参考](https://redtidev1918.github.io/UEAgentDevKit/Reference/CLI.html) · [支持矩阵](https://redtidev1918.github.io/UEAgentDevKit/Reference/COMPATIBILITY.html) · [PyPI](https://pypi.org/project/ueagentdevkit/)

让 AI Agent 在真实的 Unreal 工程里完成**定位工程 → 实施改动 → 进游戏验证 → 留存证据**的完整闭环。Unreal Editor MCP 负责编辑器内的读写操作，UEAgentDevKit 负责核对工程与编辑器进程、执行项目自有测试与试玩输入、采集对照录像与诊断产物，把可复现的结果交接给下一位开发者。

![真实 Unreal Editor 录制，以及修改蓝图前后重放相同移动输入的对照](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

> **演示说明**：在同一测试地图中重放同一段 `W` 键输入，修改蓝图后角色位移从 **0 米**变为 **16 米**。短片组合了实录编辑器画面与前后重放对照。查看 [静态对照图](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png) · [实测运行数据](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json)。

---

## 快速开始

**Windows 环境要求**为 Windows x64、Python 3.11+ 和本机可正常打开的 Unreal 工程。编译 C++ 目标需要对应的 Visual Studio 与 Windows SDK。

**Apple Silicon 预览**覆盖 Python CLI、指定工程识别和 `run --native`。随附的 TestHost 已在 Apple Silicon 的 UE 5.8.4 上通过原生编译及一项 Editor Automation / NullRHI 测试。从源码安装、配置 UE 与 Xcode、运行测试宿主的步骤见 [macOS 环境与验收](docs/Guides/ENVIRONMENT.md#macos-apple-silicon)。

开发分支中的 Mac 媒体验收按截图、视口视频、主混音和外部窗口分别记录。

Windows / macOS 的后续开发与验收见 [功能对等矩阵](docs/Reference/FEATURE_PARITY.md)。

对等开发分支上的 OBS 已录到真实 macOS UE 窗口和两次游戏音效。独立 ScreenCaptureKit 录制仍属实验性，已通过持续出帧与时长验证，画面冻结与完整音画同步仍待验。 对等开发分支也已在 Mac 实测固定源码 UmgMcp 1.0.12 与控件树持久化，并提供 ARM64 Shipping 候选包及录制归档与受保护的暂存文件释放流程。 实机还覆盖回退到 Monolith、渲染 PIE 输入和 Inspector 工具清单。 固定版本 UAP 冒烟测试与 Asset Registry 命令行也已在 Mac 使用真实 UE 验证。 Mac 视口采样按采集时钟调度，实际源帧率与音画偏移见矩阵。 Mac 窗口录制保留目标应用的前台状态，TestHost 已实测持续出帧。旧包回收设有打开文件门禁。真实采集缓冲区已通过跨卷迁移校验。

### 1. 安装与环境检查

在游戏工程目录打开 PowerShell，将 `MyGame.uproject` 和 Skills 目录替换为本机实际路径：

```powershell
# 安装核心 CLI（也可使用 uv tool install ueagentdevkit）
python -m pip install ueagentdevkit

# 识别工程、引擎路径与本地依赖
ueagent doctor --project .\MyGame.uproject

# 安装内置 Agent Skills（按你使用的 Agent 客户端替换为对应目录）
ueagent setup --skills-dir "$env:USERPROFILE\.codex\skills"
```

需要录屏、视频抽帧与前后画面对照时，安装媒体扩展；需要枚举窗口清单时，安装 Windows 扩展：

```powershell
python -m pip install "ueagentdevkit[media]"
python -m pip install "ueagentdevkit[windows]"
```

### 2. 完成首次验证

重新加载 Agent 客户端，可以直接让它定位本次改动影响的地图与 Gameplay 类并跑最小检查，也可以先手动跑一条验证命令：

```powershell
# 预览蓝图读写所需的编辑器 MCP 路由
ueagent connect .\MyGame.uproject --capability blueprint --dry-run

# 运行一条工程内已有的原生 UE Automation 测试
ueagent run --native --project .\MyGame.uproject --test MyGame.Smoke
```

完整上手步骤见 [首次使用指南](https://redtidev1918.github.io/UEAgentDevKit/QUICKSTART.html)。

---

## 核心能力与命令入口

按开发阶段选择对应的 `ueagent` 入口：

| 开发任务 | 核心做法 | 常用命令 | 详细文档 |
| --- | --- | --- | --- |
| **理解与编辑资产** | 核对目标工程与编辑器 PID，路由到支持的 MCP Provider 读写蓝图、AnimGraph、UMG 或 Niagara，改动后读回确认。 | `ueagent connect` | [编辑器连接](https://redtidev1918.github.io/UEAgentDevKit/Guides/MCP.html) |
| **原生测试与试玩** | 运行具名原生 UE Automation 测试，或在渲染 PIE 中按项目配置重放玩家输入并执行业务断言。 | `ueagent run --native`<br>`ueagent scenario` | [第一个原生测试](https://redtidev1918.github.io/UEAgentDevKit/Tutorials/FIRST_AUTOMATION.html) · [Scenario 格式](https://redtidev1918.github.io/UEAgentDevKit/Reference/PROJECT_PROFILE.html#scenario) |
| **诊断与画面对照** | 按时间线对齐观测结果：性能卡顿看 Unreal Insights，绘制异常看 RenderDoc，行为变化用同输入录像并排对照。 | `ueagent media compare-video`<br>`ueagent timeline` | [诊断指南](https://redtidev1918.github.io/UEAgentDevKit/Guides/DIAGNOSTICS.html) · [媒体操作](https://redtidev1918.github.io/UEAgentDevKit/Guides/MEDIA.html) |
| **工程治理与交接** | 构建前检查磁盘预算，按验收结果轮换 Shipping 候选包，清理前核对 Git LFS 与恢复路径。 | `ueagent hygiene preflight`<br>`ueagent hygiene audit` | [工程治理](https://redtidev1918.github.io/UEAgentDevKit/Guides/HYGIENE.html) |

---

## 内置 Agent Skills

执行 `ueagent setup --skills-dir <目录>` 会安装 4 个职责分明的 Skill，让 Agent 自动按场景切换策略：

- **`ue-development-workflow`**：从实际生效的地图与 Gameplay 类切入，先复现再修改，验证通过后整理交接记录。
- **`ue-editor-connection`**：校验工程路径、编辑器 PID 与 Provider 能力，确保每次读写和保存后都做读回核对。
- **`ue-automation-evidence`**：根据任务选择验证级别——日常改动用 **Development** 做定向检查，可复现缺陷用 **Diagnosis** 采集定向证据，交付验收用 **Release** 核对打包与恢复路径。
- **`ue-project-hygiene`**：大型构建、录制或清理前检查目标卷磁盘预算、运行中进程、Git LFS 与可恢复性。

详见 [Agent 使用指南](https://redtidev1918.github.io/UEAgentDevKit/Agent/GETTING_STARTED.html) 与 [验证模式说明](https://redtidev1918.github.io/UEAgentDevKit/Agent/VERIFICATION.html)。

---

## 引擎支持与职责边界

- **引擎与 Provider**：已在 **UE 5.8.4**（Epic Niagara Toolsets、Monolith、UmgMcp）与 **UE 5.4.4**（PinWright、BlueprintMCP）实测通过；其他引擎版本可自动探测本机兼容 Provider 并以实际读回为准。
- **职责划分**：
  - **Unreal Engine**：提供构建系统、编辑器与测试运行时。
  - **UEAgentDevKit**：提供工程/进程识别、MCP 路由、原生测试与 PIE Scenario 编排、录像对照和工程治理。
  - **游戏工程本身**：拥有地图、资产、试玩输入与通过条件，工具包不包含任何特定游戏硬编码。

查看 [架构说明](https://redtidev1918.github.io/UEAgentDevKit/Architecture/OVERVIEW.html)、[当前支持矩阵](https://redtidev1918.github.io/UEAgentDevKit/Reference/COMPATIBILITY.html) 与 [第三方依赖说明](https://github.com/redtidev1918/UEAgentDevKit/blob/main/THIRD_PARTY.md)。

---

## 社区与许可

[在线文档](https://redtidev1918.github.io/UEAgentDevKit/) · [参与贡献](https://github.com/redtidev1918/UEAgentDevKit/blob/main/CONTRIBUTING.md) · [问题反馈](https://github.com/redtidev1918/UEAgentDevKit/issues) · [最新发布](https://github.com/redtidev1918/UEAgentDevKit/releases/latest) · [MIT License](https://github.com/redtidev1918/UEAgentDevKit/blob/main/LICENSE)
