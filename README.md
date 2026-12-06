# UEAgentDevKit

**面向 AI Agent 的 Unreal Engine 开发与验证工具包。**

[![PyPI](https://img.shields.io/pypi/v/ueagentdevkit?color=blue)](https://pypi.org/project/ueagentdevkit/)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB)](https://pypi.org/project/ueagentdevkit/)
[![Platform](https://img.shields.io/badge/Platform-Windows%20x64%20%7C%20macOS%20arm64-0078D6)](https://redtidev1918.github.io/UEAgentDevKit/Reference/COMPATIBILITY.html)
[![License](https://img.shields.io/badge/License-MIT-green)](https://github.com/redtidev1918/UEAgentDevKit/blob/main/LICENSE)
[![Docs](https://img.shields.io/badge/Docs-中文%20%7C%20EN-black)](https://redtidev1918.github.io/UEAgentDevKit/)

[English](https://github.com/redtidev1918/UEAgentDevKit/blob/main/README.en.md) · [中文文档](https://redtidev1918.github.io/UEAgentDevKit/) · [快速开始](https://redtidev1918.github.io/UEAgentDevKit/QUICKSTART.html) · [CLI 参考](https://redtidev1918.github.io/UEAgentDevKit/Reference/CLI.html) · [支持矩阵](https://redtidev1918.github.io/UEAgentDevKit/Reference/COMPATIBILITY.html) · [PyPI](https://pypi.org/project/ueagentdevkit/)

用 UEAgentDevKit 识别 Unreal 工程、运行工程自带的 Automation 测试，并在编辑器内试玩（PIE）时重放玩家输入。通过 Unreal Editor MCP 编辑资产，再用测试报告和录像检查改动。

![真实 Unreal Editor 录制，以及修改蓝图前后重放相同移动输入的对照](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

在同一张测试地图重放同一段 `W` 键输入，角色在蓝图修改前移动了 0 米，修改后移动了 16 米。

[静态对照图](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png) · [实测运行数据](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json)。

## 快速开始

Windows x64 与 macOS Apple Silicon 均使用 Python 3.11+。将示例路径和测试名换成本机可打开的工程路径及已有的完整测试名。先检查 `doctor` 输出，再关闭编辑器运行原生测试。macOS 需关闭所有 Unreal Editor 实例。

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

v0.11.0 在 Apple Silicon 上用 UE 5.8.4 实测了部分工作流，macOS 媒体采集仍属实验性。Windows 本轮通过 CI。历史 Windows 实机结果及各引擎和 Provider 的验收范围见兼容性矩阵。

[首次运行](docs/QUICKSTART.md) · [Git LFS 检测与恢复](docs/Guides/ENVIRONMENT.md#git-lfs) · [兼容性与实机证据](docs/Reference/COMPATIBILITY.md)

## 按任务查找命令

| 任务 | 命令 | 指南 |
| --- | --- | --- |
| 理解与编辑资产 | `ueagent connect` | [编辑器连接](https://redtidev1918.github.io/UEAgentDevKit/Guides/MCP.html) |
| 原生测试与试玩 | `ueagent run --native`<br>`ueagent scenario` | [第一个原生测试](https://redtidev1918.github.io/UEAgentDevKit/Tutorials/FIRST_AUTOMATION.html) · [Scenario 格式](https://redtidev1918.github.io/UEAgentDevKit/Reference/PROJECT_PROFILE.html#scenario) |
| 诊断与画面对照 | `ueagent media compare-video`<br>`ueagent timeline` | [诊断指南](https://redtidev1918.github.io/UEAgentDevKit/Guides/DIAGNOSTICS.html) · [媒体操作](https://redtidev1918.github.io/UEAgentDevKit/Guides/MEDIA.html) |
| 工程治理与交接 | `ueagent hygiene preflight`<br>`ueagent hygiene audit` | [工程治理](https://redtidev1918.github.io/UEAgentDevKit/Guides/HYGIENE.html) |

## Agent Skills

`ueagent setup --skills-dir <目录>` 安装四个 Skill，分别说明开发流程、编辑器连接、测试证据和工程治理。

[Agent 指南](docs/Agent/GETTING_STARTED.md) · [验证模式](docs/Agent/VERIFICATION.md) · [架构说明](docs/Architecture/OVERVIEW.md) · [第三方依赖](THIRD_PARTY.md)

## 社区与许可

[在线文档](https://redtidev1918.github.io/UEAgentDevKit/) · [参与贡献](https://github.com/redtidev1918/UEAgentDevKit/blob/main/CONTRIBUTING.md) · [问题反馈](https://github.com/redtidev1918/UEAgentDevKit/issues) · [最新发布](https://github.com/redtidev1918/UEAgentDevKit/releases/latest) · [MIT License](https://github.com/redtidev1918/UEAgentDevKit/blob/main/LICENSE)
