# UEAgentDevKit

[![PyPI](https://img.shields.io/pypi/v/ueagentdevkit)](https://pypi.org/project/ueagentdevkit/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://pypi.org/project/ueagentdevkit/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20x64%20%7C%20macOS%20arm64-blue)](docs/Reference/COMPATIBILITY.md)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

[English](README.en.md) · [文档](https://redtidev1918.github.io/UEAgentDevKit/) · [快速开始](docs/QUICKSTART.md) · [下载](docs/download.md)

UEAgentDevKit 是一套面向 Unreal Engine 的开源开发工具，提供命令行接口（CLI）、MCP 集成和 Agent Skills，支持 Windows 与 macOS。开发者和 AI Agent 可以使用同一套工具连接编辑器、操作资产、运行自动化测试、验证游戏行为及管理工程。

## 功能

- **编辑器集成** — 通过兼容的 MCP 插件读取和修改 Blueprint、AnimBP、Niagara 和 UMG。
- **自动化测试与试玩** — 运行 UE Automation 测试，在 PIE 中重放输入、检查游戏状态和多人行为。
- **视觉对比与诊断** — 采集画面和音视频，对比修改前后的表现，辅助性能与渲染问题排查。
- **工程管理** — 识别引擎、检测和恢复 Git LFS 资产、检查磁盘空间、管理构建产物与备份。
- **Agent Skills** — 为 AI 助手提供可复用的 UE 开发、编辑器连接、测试与工程维护工作流，优先复用官方功能和成熟工具，再决定是否自研。

## 演示

![Unreal Engine 编辑器操作与自动化试玩演示](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

[蓝图修改前后对比](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png) · [测试数据](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json)

## 安装

需要 Python 3.11+、Windows x64 或 Apple Silicon Mac，以及本机的 Unreal Engine 工程。

推荐使用 [uv](https://docs.astral.sh/uv/) 隔离安装：

```sh
uv tool install ueagentdevkit
```

也可以在 Python 虚拟环境中使用 `python -m pip install ueagentdevkit`。

## 快速开始

### 读出编辑器里的相机坐标

在 Windows 的 UE 5.8.4 或 5.9.0 中打开关卡，启动[带 EditorToolset 的 Epic MCP](docs/QUICKSTART.md#viewport)。在工程目录执行下列命令，把 `MyGame.uproject` 换成自己的工程文件名。这次读取跳过插件安装和客户端注册。

```sh
ueagent connect MyGame.uproject --capability editor --provider epic-mcp --no-install --no-register --verbose
```

确认 `viewport.verified` 为 `true`。在关卡视口里移动相机，再运行一次。对比两次的 `viewport.transform.location`，可以看到坐标变化。

**还没配置 MCP？** 用两个示例文件[运行 UE 5.8 自带测试](docs/Tutorials/FIRST_AUTOMATION.md)。看到 `PASS` 后，打开本次运行目录中的 `Automation/index.json` 查看结果。

### 可选的 Agent 配置

视口读取和原生测试都可以单独运行。需要安装内置 Skills 时，将路径换成客户端实际加载的目录。

```sh
ueagent setup --skills-dir "<skills-directory>"
```

重新加载客户端即可开始使用。具体客户端配置、插件安装和首次测试见 [Agent 指南](docs/Agent/GETTING_STARTED.md)与[快速开始](docs/QUICKSTART.md)。

## 文档

| | |
| --- | --- |
| [编辑器连接](docs/Guides/MCP.md) | MCP 插件与资产操作 |
| [自动化测试](docs/Tutorials/FIRST_AUTOMATION.md) | 运行第一个 UE 测试 |
| [媒体与画面对比](docs/Guides/MEDIA.md) | 录制、抽帧与对照；[连续录屏](docs/Guides/OFFSCREEN_CAPTURE.md) |
| [工程管理](docs/Guides/HYGIENE.md) | Git 提交检查、Git LFS、磁盘与恢复 |
| [CLI 手册](docs/Reference/CLI.md) | 完整命令与参数 |

## 兼容性

| 项目 | 支持范围 |
| --- | --- |
| 操作系统 | Windows x64、macOS arm64（Apple Silicon） |
| Python | 3.11+ |
| Unreal Engine | Windows 已测试 UE 5.4.4、5.8.4、5.9.0；macOS 已测试 UE 5.8.4（具体功能因版本而异） |
| MCP 插件 | 按引擎版本、操作系统和插件能力选择 |

macOS 音视频采集仍为实验性功能。其他 UE 版本及插件组合尚未全面验证。详见[兼容性矩阵](docs/Reference/COMPATIBILITY.md)。

Apple Silicon 开发分支可识别新版 Epic Launcher 已完成的安装。用 `ueagent doctor` 检查编辑器和 ShaderCompileWorker 的执行权限。UE 5.9 编辑器和蓝图读取处于实验阶段。[Mac 环境配置](docs/Guides/ENVIRONMENT.md#macos-apple-silicon)

**Win64 UE 5.9.0** · 用 `ueagent connect PROJECT` 读取编辑器视口，追加 `--capability blueprint --asset /Game/Folder/BP_Name` 读取指定蓝图。默认选择 Epic MCP。见[配置与隔离诊断](docs/Guides/MCP.md#win64-ue-59-隔离预览)和[实机验收](docs/Reference/WINDOWS_RUNTIME_REGRESSION.md)。

## 参与贡献

欢迎提交 [Issue](https://github.com/redtidev1918/UEAgentDevKit/issues) 或 Pull Request。请阅读[贡献指南](CONTRIBUTING.md)。

[MIT License](LICENSE) · [第三方依赖](THIRD_PARTY.md)
