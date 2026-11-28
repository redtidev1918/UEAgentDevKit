# UEAgentDevKit

面向开发者和 AI Agent 的虚幻引擎工具链。先确认工程和引擎，再运行明确的测试、核对报告和管理产物。

**公开预览版 · Windows x64 · Python 3.11+ · MIT**

[文档](https://redtidev1918.github.io/UEAgentDevKit/) · [快速开始](https://redtidev1918.github.io/UEAgentDevKit/QUICKSTART.html) · [PyPI](https://pypi.org/project/ueagentdevkit/) · [Release](https://github.com/redtidev1918/UEAgentDevKit/releases) · [English](https://github.com/redtidev1918/UEAgentDevKit/blob/main/README.en.md)

## 安装并诊断工程

在已有 UE 工程目录运行下面的命令。将 `MyGame.uproject` 换成实际文件名。

```powershell
uv tool install ueagentdevkit
ueagent doctor --project .\MyGame.uproject
```

核对 JSON 中的 `project`、`engine` 和 `missing`。[第一次原生测试](https://redtidev1918.github.io/UEAgentDevKit/Tutorials/FIRST_AUTOMATION.html)介绍如何另取空白蓝图示例、运行引擎用例和验证报告。

| 能力 | 用途 |
| --- | --- |
| 环境诊断 | 识别工程、引擎、编译工具及 Editor |
| 原生测试 | 执行完整名称匹配的 UE Automation 测试 |
| 证据 | 保存日志、退出码和 Automation JSON，可独立复核 |
| 工程治理 | 检查磁盘预算、工程占用及本地 Git LFS |

[架构与源码导读](https://redtidev1918.github.io/UEAgentDevKit/Architecture/OVERVIEW.html)解释了从 CLI 到 UE 的调用链。[Unreal Editor MCP](https://redtidev1918.github.io/unreal-editor-mcp/)另行负责发现 Editor、路由能力与验证连接。需要让 Agent 运行测试或处理证据时，从 [Agent 指南](https://redtidev1918.github.io/UEAgentDevKit/Agent/GETTING_STARTED.html)开始。

## 实际验证

用 PyPI 安装的 `0.2.0` 运行空白蓝图示例，UE 5.8.4 返回 `PASS`，Editor 退出码为 `0`。随后 `check-report` 读回同一用例并确认 `PASS`。[脱敏实测结果](https://redtidev1918.github.io/UEAgentDevKit/Tutorials/FIRST_AUTOMATION.html#实测结果)

真实 UE 验证在一台 Windows x64 工作站完成。NullRHI 覆盖测试断言。独立工作站、其他引擎版本、渲染、真实输入和音频另见[支持矩阵](https://redtidev1918.github.io/UEAgentDevKit/Reference/COMPATIBILITY.html)。

[参与贡献](https://github.com/redtidev1918/UEAgentDevKit/blob/main/CONTRIBUTING.md) · [安全](https://github.com/redtidev1918/UEAgentDevKit/blob/main/SECURITY.md) · [MIT](https://github.com/redtidev1918/UEAgentDevKit/blob/main/LICENSE) · [第三方声明](https://github.com/redtidev1918/UEAgentDevKit/blob/main/THIRD_PARTY.md)
