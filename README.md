# UEAgentDevKit

[![PyPI](https://img.shields.io/pypi/v/ueagentdevkit)](https://pypi.org/project/ueagentdevkit/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://pypi.org/project/ueagentdevkit/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20x64%20%7C%20macOS%20arm64-blue)](docs/Reference/COMPATIBILITY.md)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

[English](README.en.md) · [文档站](https://redtidev1918.github.io/UEAgentDevKit/) · [快速开始](docs/QUICKSTART.md) · [功能与兼容性](docs/Reference/COMPATIBILITY.md) · [下载](docs/download.md)

让 AI Agent 和自动化脚本操作 Unreal Engine、测试游戏、验证修改结果。

通过命令行连接 UE 编辑器，运行自动化测试，重放玩家输入，采集游戏画面，并生成可核对的测试报告。支持独立使用，也可以配合 Codex、Claude Code 等 AI 编程工具使用。

## 看看它能做什么

修改蓝图后，如何确认游戏行为真的发生了变化？在同一张测试地图中重放相同的玩家输入（按住 W 键 0.7 秒），对比修改前后的角色位移（修改前移动 0 米 `FAIL`，修改后移动 16 米 `PASS`，实测环境：UE 5.8.4 · Windows x64）：

![同一测试地图、同一段 W 输入，蓝图修改前后的实际画面对照](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png)

[查看完整验证过程](docs/Agent/VERIFICATION.md#reproduce-blueprint) · [查看原始测试报告](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json) · [编辑器与试玩动态演示](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

## 核心能力

- **自动化测试与报告核验（无需 MCP）** — 识别引擎与工程环境，运行原生 UE Automation 测试，并独立核对导出的 JSON 报告。
- **编辑器连接与资产操作（需兼容 MCP 后端）** — 通过 Epic MCP 或兼容 Provider 连接持有当前工程的编辑器，读取和修改 Blueprint、AnimGraph、Niagara 和 UMG。
- **玩法重放与视觉对比** — 在 PIE 中重放项目定义的玩家输入并执行断言，录制音视频并对比修改前后的画面表现。
- **工程治理与诊断** — 检测和恢复 Git LFS 资产、检查输出盘空间、管理构建产物与备份，并串联 clangd、Unreal Insights、RenderDoc 与 Gauntlet 诊断流程。
- **Agent Skills** — 为 Codex、Claude Code 等 AI 编程工具提供可复用的 UE 开发、连接、验证与治理工作流。

## 安装

使用 Python 3.11+ 和 [uv](https://docs.astral.sh/uv/) 在 Windows x64 或 Apple Silicon Mac 上安装。只用 CLI 时，执行第一行即可。第二行为当前用户安装四个通用 Agent Skills，并在缺失时创建本机笔记。

```sh
uv tool install ueagentdevkit
ueagent setup --global
```

另可在 Python 虚拟环境中使用 `python -m pip install ueagentdevkit`。安装包本身不会改动 Agent 配置。

支持 `~/.agents/skills` 的客户端可跨工程使用这些 Skills，无需改动游戏工程。客户端决定何时加载 Skill。若要在 Codex 新会话中自动引导 UE 任务，把第二行换成 `ueagent setup --global --codex`。默认安装不修改任何客户端的指令。

Agent 可参考[本机开发经验](docs/Guides/HYGIENE.md#machine-experience)，并在新证据改变结论时更新笔记。构建命令不读取笔记，笔记缺失也不影响开发。

用 `ueagent setup --global-status` 查看路径和状态。运行 `uv tool upgrade ueagentdevkit` 后，再运行 `ueagent setup --global` 同步集成。`ueagent setup --remove-global` 移除集成，保留笔记、配置和任务历史。如果安装时指定了 `--codex` 或 `--skills-dir`，检查、升级和移除时都要沿用[同一选项](docs/Agent/GETTING_STARTED.md)。

## 快速开始

### 1. 运行第一次原生自动化测试（无需 MCP）

原生测试可能触发编译。默认由 UnrealBuildTool（UBT）决定并发数，操作系统管理内存。DevKit 调用工具、组织测试、核验产物并记录诊断数据。内存不足或采样失败只会留下记录或提醒。普通编译或链接失败后，修复错误即可重新构建。

直接编译时，`--memory-warning-mib N` 可增加一次内存提醒，`--max-actions N` 可指定并发上限。两者默认都不启用。详见[构建选项和异常恢复](docs/Guides/HYGIENE.md#build-resources)。

保存并关闭目标编辑器（macOS 关闭所有 Unreal Editor），将 `MyGame.uproject` 换成你的 UE 5.8 或 5.9 工程路径。如果工程尚未编写自定义测试，可直接运行引擎自带的 `System.Core.Serialization.CbField.None`：

```sh
ueagent doctor --project MyGame.uproject
ueagent run --native --project MyGame.uproject --test System.Core.Serialization.CbField.None
```

看到 `PASS` 后，用导出的 `Automation/index.json` 路径独立核对报告：

```sh
ueagent check-report "REPORT" --test System.Core.Serialization.CbField.None
```

需要重新构建或录制吗？先用[可选的交付证据清单](docs/Agent/VERIFICATION.md#delivery-evidence)核对已有结果，只补未回答的问题。

日常开发沿用 UBT 增量构建。给 `run` 或 `check-report` 加 `--expect-tests expected.json`，要求清单中的每项用例都运行并通过。缺少历史绑定时，功能可以通过，产物来源仍为 `UNVERIFIED`。明确的模块冲突会使两种模式都失败。

需要[严格来源验收](docs/Agent/VERIFICATION.md#strict-automation)时，在运行和复核时都加 `--strict-identity`。离线指定 `--evidence RUN_FOLDER` 也会启用严格核验。依赖旧版清单隐式核验来源的脚本，升级时请显式加上 `--strict-identity`。

没有现成工程？按[第一次自动化测试](docs/Tutorials/FIRST_AUTOMATION.md)使用两文件空白示例（含 UE 5.8 与 UE 5.9 说明）。

### 2. 需要 AI 操作编辑器时：连接 UE 编辑器

只有需要读取视口或读写蓝图、AnimGraph、Niagara、UMG 资产时才需要配置 MCP。先运行只读预览查看可用后端：

```sh
ueagent connect MyGame.uproject --dry-run
```

完整的 Epic MCP / EditorToolset 启用步骤、相机坐标连通性检查、蓝图读回与工程归属校验见[编辑器连接与 MCP 指南](docs/Guides/MCP.md)。

## 文档导航

| 我想做什么 | 从这里开始 |
| --- | --- |
| 从零安装并跑通第一次操作 | [快速开始](docs/QUICKSTART.md) |
| 配置 Agent 或单独安装 Skills | [Agent 指南](docs/Agent/GETTING_STARTED.md) |
| 让 AI 操作 UE 编辑器 | [编辑器连接与 MCP](docs/Guides/MCP.md) |
| 自动编译、运行原生测试 | [第一次自动化测试](docs/Tutorials/FIRST_AUTOMATION.md) |
| 验证游戏玩法是否正常 | [输入重放与 Scenario](docs/Reference/PROJECT_PROFILE.md#scenario) |
| 对比修改前后的画面 | [录制与视觉对比](docs/Guides/MEDIA.md) · [离屏逐帧录制](docs/Guides/OFFSCREEN_CAPTURE.md) |
| 用 Unreal Insights 导出的 CSV 比较 CPU 事件与帧内等待 | [离线分析与对照](docs/Guides/DIAGNOSTICS.md#performance-comparison) · `ueagent perf analyze` · `ueagent perf compare` |
| 排查性能和联机问题 | [性能、渲染与联机诊断](docs/Guides/DIAGNOSTICS.md) |
| 保护工程与磁盘空间 | [磁盘、缓存与 Git 保护](docs/Guides/HYGIENE.md) |
| 接入持续集成与查阅完整参数 | [CLI 命令参考](docs/Reference/CLI.md) |

## 兼容性

| 项目 | 支持范围 |
| --- | --- |
| 操作系统 | Windows x64、macOS arm64（Apple Silicon） |
| Python | 3.11+ |
| Unreal Engine | Windows 已实测 UE 5.4.4、5.8.4、5.9.0；macOS 已实测 UE 5.8.4、5.9.0（具体功能因版本而异） |
| MCP 后端 | 原生自动化测试无需 MCP；编辑器资产操作按引擎版本、系统与实测能力选择 |

macOS 音视频采集仍为实验性功能；其他 UE 版本及插件组合尚未全面验证。完整实测边界见[功能与兼容性矩阵](docs/Reference/COMPATIBILITY.md)与 [Windows 实机回归](docs/Reference/WINDOWS_RUNTIME_REGRESSION.md)。

## 参与贡献

欢迎提交 [Issue](https://github.com/redtidev1918/UEAgentDevKit/issues) 或 Pull Request。请阅读[贡献指南](CONTRIBUTING.md)。

[MIT License](LICENSE) · [第三方依赖](THIRD_PARTY.md)
