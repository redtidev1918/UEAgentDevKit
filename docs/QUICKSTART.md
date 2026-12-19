# 快速开始

这一页带你从零安装 `ueagent`，并在几分钟内完成第一次有明确结果的操作。

**先记住一件事**：运行环境检测、原生自动化测试与报告核验**不需要任何 MCP 插件**。只有当你希望 CLI 或 AI Agent 读取、修改运行中编辑器里的蓝图、动画图、Niagara 或 UMG 资产时，才需要配置编辑器 MCP。

## 环境要求

- **操作系统**：Windows x64 或 macOS Apple Silicon（arm64）
- **Python**：3.11 或更高版本
- **运行原生测试时**需要本机可打开的 UE 工程（已实测范围见[功能与兼容性矩阵](Reference/COMPATIBILITY.md)）
- **C++ 工程额外要求**：Windows 需匹配的 Visual Studio 与 Windows SDK；Apple Silicon 需 arm64 Python、Mac 版 UE 及匹配的 Xcode 与 Metal Toolchain

## 1. 安装 CLI，按需接入 Agent

推荐用 [uv](https://docs.astral.sh/uv/) 隔离安装。只用 CLI 时执行第一行。第二行安装四个用户级 Skills，并在本机笔记缺失时创建 `EXPERIENCE.md`。

```sh
uv tool install ueagentdevkit
ueagent setup --global
```

默认安装到 `~/.agents/skills`，不修改任何客户端的指令。支持这个目录的客户端可跨工程使用 Skills，何时加载和读取笔记由客户端决定。也可用 [`--skills-dir` 指定用户目录](Agent/GETTING_STARTED.md#global-setup)。

需要 Codex 全局引导时，把第二行换成 `ueagent setup --global --codex`。新开会话后，全局引导和用户级 Skills 对新旧 UE 工程都适用。原有工程约定仍生效，无需添加项目文件。

运行 `ueagent setup --global-status` 查看实际版本、路径和安装状态。若选了 `--codex`，用 `ueagent setup --global-status --codex` 一并核对生效的指令文件。

<details>
<summary>使用 pip 在独立虚拟环境中安装（备选）</summary>

Windows（PowerShell）：

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U ueagentdevkit
```

macOS（zsh / Bash）：

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U ueagentdevkit
```

</details>

## 2. 运行第一次原生测试（无需 MCP，推荐从这里开始）

下面用你的现有 UE 工程（UE 5.8 / 5.9 均适用）完成「识别引擎 → 运行自动化测试 → 独立核对报告」完整闭环。

> 还没有现成测试，或手边没有合适工程？可直接按[第一次自动化测试](Tutorials/FIRST_AUTOMATION.md)运行两文件空白示例（包含 UE 5.8 与 UE 5.9 适配说明）。

执行 `run --native` 前，请先保存工程并**关闭目标编辑器**（macOS 需关闭所有 Unreal Editor 实例）。

### Windows · PowerShell

将 `$project` 换成你的 `.uproject` 路径。若工程里已有自定义测试，将测试名替换成你的用例全名或组名（如 `MyGame.Smoke`）；若工程尚未编写测试，直接保留引擎自带的 `System.Core.Serialization.CbField.None` 即可验证流程：

```powershell
$project = 'D:\Projects\MyGame\MyGame.uproject'

# 1. 检查引擎路径、缺失工具与 Git LFS 状态
ueagent doctor --project $project

# 2. 运行一次原生自动化测试（NullRHI）
ueagent run --native --project $project --test System.Core.Serialization.CbField.None
```

### macOS · zsh / Bash

```sh
project="/Volumes/ExternalSSD/MyGame/MyGame.uproject"

# 1. 检查引擎路径、缺失工具与 Git LFS 状态
ueagent doctor --project "$project"

# 2. 运行一次原生自动化测试（NullRHI）
ueagent run --native --project "$project" --test System.Core.Serialization.CbField.None
```

执行 `doctor` 后先确认三项：

- `engine` 指向了预期的 UE 安装目录；若未自动识别，给 `doctor` 和 `run` 同时追加 `--engine "<包含 Engine/ 的目录>"`。
- `missing` 为空。
- `lfs.unresolved_assets` 为空；若存在未检出的 LFS 指针，请先按[恢复 Git LFS 资产](Guides/ENVIRONMENT.md#git-lfs)处理。

## 3. 核对测试结果 {#check-result}

`ueagent run` 会在第一行打印本次运行的输出目录。看到 `result.json` 返回 `PASS` 后，用独立命令复核 UE 导出的原始报告（将 `REPORT` 替换为运行目录下的 `Automation/index.json`）：

```sh
ueagent check-report "REPORT" --test System.Core.Serialization.CbField.None
```

测试名需与 `run` 保持一致。返回 `"status": "PASS"` 且退出码为 `0`，即表示你已经跑通了 UEAgentDevKit 的自动化测试与报告核验闭环。

## 4. 需要 AI 操作编辑器时：连接 UE 编辑器 {#viewport}

当你希望 CLI 或 AI Agent 读取视口、检查蓝图节点或修改编辑器资产时，再配置 MCP 连接。

1. 先执行只读路由预览，查看当前工程与引擎对应的可用后端：

```sh
ueagent connect MyGame.uproject --dry-run
```

2. 按[编辑器连接与 MCP 指南](Guides/MCP.md#viewport)启用 Epic MCP 与对应 Toolset，完成视口相机读回、蓝图图结构读回与工程归属校验。

## 5. 升级、修复和移除

升级时先更新 CLI，再同步用户目录。仅使用 CLI 时跳过第二行。安装时若指定了 `--codex` 或 `--skills-dir`，后续各条 `setup` 命令都要带上相同选项。

```sh
uv tool upgrade ueagentdevkit
ueagent setup --global
```

重复运行第二行可补回缺失文件，已有笔记会保留。用文本编辑器打开 Windows 的 `%LOCALAPPDATA%\UEAgentDevKit\EXPERIENCE.md` 或 macOS 的 `~/.config/UEAgentDevKit/EXPERIENCE.md`，按日期补充适用条件和证据。[本机经验](Guides/HYGIENE.md#machine-experience)只供 Agent 参考，不会改变构建参数或阻塞工作。

运行 `ueagent setup --remove-global` 可移除集成，保留笔记、配置和任务历史。手动安装 Skills 或从旧版本迁移时，参阅 [Agent 指南](Agent/GETTING_STARTED.md)。

## 下一步与排障 {#troubleshooting}

| 我接下来想做什么 | 查看文档 |
| --- | --- |
| 排查全局引导未生效或 Skills 冲突 | [Agent 集成排障](Guides/DIAGNOSTICS.md#global-setup) |
| 用两文件示例完整跑一遍原生测试（含 UE 5.8 / 5.9 说明） | [第一次自动化测试](Tutorials/FIRST_AUTOMATION.md) |
| 配置 Epic MCP、读回相机坐标或指定蓝图、校验工程归属 | [编辑器连接与 MCP](Guides/MCP.md) |
| 在 PIE 中重放玩家输入并断言游戏状态 | [输入重放与 Scenario](Reference/PROJECT_PROFILE.md#scenario) |
| 录制游戏画面、做修改前后视觉对比 | [录制与视觉对比](Guides/MEDIA.md) |
| 查看不同系统、UE 版本和 Provider 的实测支持范围 | [功能与兼容性矩阵](Reference/COMPATIBILITY.md) |
| 解决引擎识别失败、文件关联或 Git LFS 问题 | [环境配置与文件关联](Guides/ENVIRONMENT.md) |
