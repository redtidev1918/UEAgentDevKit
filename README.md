# UEAgentDevKit

Unreal Engine 开发、测试与工程管理工具。

[文档](https://redtidev1918.github.io/UEAgentDevKit/) · [PyPI](https://pypi.org/project/ueagentdevkit/) · [下载](https://github.com/redtidev1918/UEAgentDevKit/releases) · [English](https://github.com/redtidev1918/UEAgentDevKit/blob/main/README.en.md)

## 安装

```powershell
uv tool install ueagentdevkit
```

也可在 Python 虚拟环境中运行 `pip install ueagentdevkit`。

## 使用

```powershell
ueagent doctor --project .\MyGame.uproject
ueagent run --native --project .\MyGame.uproject --test MyGame.Smoke
ueagent hygiene audit .
```

将示例中的工程路径和测试名称换成实际值。[快速开始](https://redtidev1918.github.io/UEAgentDevKit/QUICKSTART.html)

## 功能

- 检查 UE 工程、引擎与编译环境
- 运行原生自动化测试和检查报告
- 诊断 `.uproject` 文件关联并探测本地 MCP 服务
- 检查磁盘预算、缓存和 Git LFS
- [为 Agent 安装 Skills](https://redtidev1918.github.io/UEAgentDevKit/Agent/GETTING_STARTED.html)

[Unreal Editor MCP](https://github.com/redtidev1918/unreal-editor-mcp)负责发现编辑器、选择提供方和连接工程。

## 兼容性

**Windows x64 · Python 3.11+ · MIT**

公开预览版已在单台工作站验证 UE 5.8.4。其他引擎版本和独立 UE 工作站仍待验证。[支持矩阵](https://redtidev1918.github.io/UEAgentDevKit/Reference/COMPATIBILITY.html) · [MIT 许可证](https://github.com/redtidev1918/UEAgentDevKit/blob/main/LICENSE)
