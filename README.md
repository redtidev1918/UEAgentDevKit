# UEAgentDevKit

在 Windows 上把 Codex 等 Agent 接入 Unreal Editor，读写蓝图、运行测试，并录下可复查的试玩结果。命令行工具也能独立运行原生测试和检查工程存储。

[English](README.en.md) · [文档](https://redtidev1918.github.io/UEAgentDevKit/) · [PyPI](https://pypi.org/project/ueagentdevkit/) · [最新版本](https://github.com/redtidev1918/UEAgentDevKit/releases/latest)

## 安装并连接工程

需要 Windows x64、Python 3.11+ 和与工程匹配的 Unreal Engine。

```powershell
uv tool install ueagentdevkit
ueagent setup
ueagent connect .\MyGame.uproject --dry-run
ueagent connect .\MyGame.uproject
```

把示例路径换成你的 `.uproject`。先用 `--dry-run` 查看路由。连接后重载 Agent 的 MCP 配置，让它读取一个已知蓝图事件及其下一个节点，核对连线是否正确。也可以把工程文件拖到随包安装的 `Connect-UE.cmd`，或双击启动器选择工程。

普通蓝图、动画蓝图和 UMG 支持的操作取决于已安装的 MCP 提供方。首次配置、UMG 登记及插件启用方式见[提供方指南](https://redtidev1918.github.io/UEAgentDevKit/Guides/MCP.html)。使用 pip 或升级已有安装时，见[快速开始](https://redtidev1918.github.io/UEAgentDevKit/QUICKSTART.html)。

## 常用工作流

| 任务 | 入口 |
| --- | --- |
| 编辑器自动化 | 用 `connect` 连接提供方，在 Agent 中读取、修改、编译并保存蓝图。动画图和 UMG 按相应提供方连接。 |
| 工程诊断与原生测试 | 用 `doctor` 检查引擎和构建环境，用 `run --native` 执行指定的 Automation 用例，用 `check-report` 复核报告。 |
| 重现游戏行为 | 用 `pie` 按场景注入输入并检查游戏状态，用 `compare` 比较相同输入下修改前后的行为。 |
| 采集与分析 | 安装媒体依赖后用 `record` 采集 PIE 画面和声音，或用 `media` 操作已配置的 OBS 场景和本地录像。用 `timeline` 对齐事件与截图。 |
| 工程维护 | 用 `hygiene` 检查磁盘预算、缓存和 Git LFS，归档与恢复实验产物。 |

使用录制和窗口诊断时，安装 `ueagentdevkit[media,windows]`。更多示例见 [CLI 参考](https://redtidev1918.github.io/UEAgentDevKit/Reference/CLI.html) · [行为验收指南](https://redtidev1918.github.io/UEAgentDevKit/Agent/VERIFICATION.html) · [Agent Skills](https://redtidev1918.github.io/UEAgentDevKit/Agent/GETTING_STARTED.html)。

## 兼容性

**Windows x64 · Python 3.11+ · MIT** · [支持矩阵](https://redtidev1918.github.io/UEAgentDevKit/Reference/COMPATIBILITY.html) · [许可证](LICENSE)
