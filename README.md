# UEAgentDevKit

**让 AI 编程助手在真实 Unreal Engine 工程中开发、测试和验证游戏。**

[![PyPI](https://img.shields.io/pypi/v/ueagentdevkit)](https://pypi.org/project/ueagentdevkit/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://pypi.org/project/ueagentdevkit/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20x64%20%7C%20macOS%20arm64-blue)](docs/Reference/COMPATIBILITY.md)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

[English](README.en.md) · [文档](https://redtidev1918.github.io/UEAgentDevKit/) · [快速开始](docs/QUICKSTART.md) · [下载](docs/download.md)

UEAgentDevKit 是面向 Unreal Engine 开发的开源 CLI 和 Agent Skills 工具包。它让 Codex 等 AI 编程助手不仅能修改代码，还能连接编辑器、运行测试、重放玩家操作，并检查改动在游戏中是否真正生效。

![Unreal Editor 实录：蓝图修改前后的移动对比](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

同一地图、同一段 W 键输入：修改蓝图前移动 0 米，修改后移动 16 米。[对比截图](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png) · [运行记录](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json)

## 功能

- **编辑器集成** — 通过兼容的 MCP 插件读取和修改 Blueprint、AnimBP、Niagara 和 UMG。
- **自动化测试与试玩** — 运行 UE Automation 测试，在 PIE 中重放输入、检查游戏状态和多人行为。
- **视觉对比与诊断** — 采集画面和音视频，对比修改前后的表现，辅助性能与渲染问题排查。
- **工程管理** — 识别引擎、检测和恢复 Git LFS 资产、检查磁盘空间、管理构建产物与备份。
- **Agent Skills** — 为 AI 助手提供可复用的 UE 开发、编辑器连接、测试与工程维护工作流。

## 安装

需要 Python 3.11+、Windows x64 或 Apple Silicon Mac，以及本机的 Unreal Engine 工程。

推荐使用 [uv](https://docs.astral.sh/uv/) 隔离安装：

```sh
uv tool install ueagentdevkit
```

也可以在 Python 虚拟环境中使用 `python -m pip install ueagentdevkit`。

## 快速开始

在游戏工程目录下执行（将文件名替换为自己的工程）：

```sh
ueagent doctor --project MyGame.uproject
ueagent connect MyGame.uproject --capability blueprint --dry-run
```

使用 Codex？安装内置 Skills：

**macOS（zsh / Bash）**

```sh
ueagent setup --skills-dir "$HOME/.codex/skills"
```

**Windows（PowerShell）**

```powershell
ueagent setup --skills-dir "$env:USERPROFILE\.codex\skills"
```

重新加载 Agent 客户端后，便可让它检查工程并选择适合的开发与验证流程。其他客户端配置、插件安装和首次测试见[快速开始](docs/QUICKSTART.md)及 [Agent 指南](docs/Agent/GETTING_STARTED.md)。

## 文档

| | |
| --- | --- |
| [编辑器连接](docs/Guides/MCP.md) | MCP 插件与资产操作 |
| [自动化测试](docs/Tutorials/FIRST_AUTOMATION.md) | 运行第一个 UE 测试 |
| [媒体与画面对比](docs/Guides/MEDIA.md) | 录制、抽帧与对照 |
| [工程管理](docs/Guides/HYGIENE.md) | Git LFS、磁盘与恢复 |
| [CLI 手册](docs/Reference/CLI.md) | 完整命令与参数 |

## 兼容性

支持 Windows x64 和 Apple Silicon macOS。Mac 已在 UE 5.8.4 验证指定工作流，媒体采集仍属实验性；Windows 本版通过 CI，真实 UE 验收沿用历史记录。编辑器操作取决于所安装的 MCP 插件及引擎版本。详见[兼容性矩阵](docs/Reference/COMPATIBILITY.md)。

## 参与贡献

欢迎提交 [Issue](https://github.com/redtidev1918/UEAgentDevKit/issues) 或 Pull Request。请阅读[贡献指南](CONTRIBUTING.md)。

[MIT License](LICENSE) · [第三方依赖](THIRD_PARTY.md)
