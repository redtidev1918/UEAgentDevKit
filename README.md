# UEAgentDevKit

**面向 AI Agent 的 Unreal Engine 开发与验证工具包。**

[![PyPI](https://img.shields.io/pypi/v/ueagentdevkit?color=blue)](https://pypi.org/project/ueagentdevkit/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)](https://pypi.org/project/ueagentdevkit/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20x64%20%7C%20macOS%20arm64-0078D6)](https://redtidev1918.github.io/UEAgentDevKit/Reference/COMPATIBILITY.html)
[![License](https://img.shields.io/badge/License-MIT-green)](https://github.com/redtidev1918/UEAgentDevKit/blob/main/LICENSE)
[![Docs](https://img.shields.io/badge/Docs-中文%20%7C%20EN-black)](https://redtidev1918.github.io/UEAgentDevKit/)

[English](https://github.com/redtidev1918/UEAgentDevKit/blob/main/README.en.md) · [中文文档](https://redtidev1918.github.io/UEAgentDevKit/) · [快速开始](https://redtidev1918.github.io/UEAgentDevKit/QUICKSTART.html) · [CLI 参考](https://redtidev1918.github.io/UEAgentDevKit/Reference/CLI.html) · [支持矩阵](https://redtidev1918.github.io/UEAgentDevKit/Reference/COMPATIBILITY.html) · [PyPI](https://pypi.org/project/ueagentdevkit/)

让 AI Agent 在真实的 Unreal 工程里完成**定位工程 → 实施改动 → 进游戏验证 → 留存证据**的完整闭环。Unreal Editor MCP 负责编辑器内的读写操作，UEAgentDevKit 负责核对工程与编辑器进程、执行项目自有测试与试玩输入、采集对照录像与诊断产物，把可复现的结果交接给下一位开发者。

![真实 Unreal Editor 录制，以及修改蓝图前后重放相同移动输入的对照](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

> **演示说明**：在同一测试地图中重放同一段 `W` 键输入，修改蓝图后角色位移从 **0 米**变为 **16 米**。短片组合了实录编辑器画面与前后重放对照。查看 [静态对照图](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png) · [实测运行数据](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json)。

---

## 快速开始

Windows x64 与 macOS Apple Silicon 均使用 Python 3.11+。从可在本机打开的 UE 工程开始，使用工程中已有的完整测试名。

### Windows · PowerShell

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install ueagentdevkit==0.11.0
ueagent doctor --project .\MyGame.uproject
ueagent setup --skills-dir "$env:USERPROFILE\.codex\skills"
ueagent run --native --project .\MyGame.uproject --test MyGame.Smoke
```

### macOS · zsh / Bash

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install ueagentdevkit==0.11.0
ueagent doctor --project ./MyGame.uproject
ueagent setup --skills-dir "$HOME/.codex/skills"
ueagent run --native --project ./MyGame.uproject --test MyGame.Smoke
```

v0.11.0 的 Mac 实机覆盖 UE 5.8.4 的指定工作流，媒体采集仍属实验性。本轮 Windows 通过 CI，真实 UE 结果沿用历史记录。

[首次运行](docs/QUICKSTART.md) · [Git LFS 检测与恢复](docs/Guides/ENVIRONMENT.md#git-lfs) · [兼容性与实机证据](docs/Reference/COMPATIBILITY.md)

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
