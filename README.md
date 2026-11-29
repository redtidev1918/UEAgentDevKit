# UEAgentDevKit

面向使用 AI Agent 辅助开发的 Unreal Engine 开发者。支持工程诊断、MCP 服务探测、原生自动化测试、缓存管理和 Git LFS 审计。Agent 连接编辑器后，还可读写蓝图、执行自动试玩并采集录像。

[English](README.en.md) · [文档](https://redtidev1918.github.io/UEAgentDevKit/) · [PyPI](https://pypi.org/project/ueagentdevkit/) · [最新版本](https://github.com/redtidev1918/UEAgentDevKit/releases/latest)

## 安装与快速诊断

需要 Windows x64、Python 3.11+ 和与工程匹配的 Unreal Engine。

```powershell
pip install ueagentdevkit
ueagent doctor --project .\MyGame.uproject --mcp
```

也可用 `uv tool install ueagentdevkit` 安装。把示例路径换成你的 `.uproject`。诊断结果包含引擎、构建环境、MCP 插件和监听服务。

## 连接编辑器

```powershell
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
| 工程诊断与 MCP 探测 | 用 `doctor` 检查引擎和构建环境，加 `--mcp` 查看插件和监听服务，或用 `--mcp-url` 探测指定的本地端点。 |
| 原生自动化测试 | 用 `run --native` 执行指定的 UE Automation 用例，用 `check-report` 复核报告。 |
| 重现游戏行为 | 用 `pie` 按场景注入输入并检查游戏状态，用 `compare` 比较相同输入下修改前后的行为。 |
| 试玩与采集 | 用 `scenario` 启动 PIE，执行项目定义的输入和断言，并收集录像与报告。用 `media` 操作 OBS 和本地录像，用 `timeline` 对齐事件与截图。 |
| 缓存管理与 Git LFS 审计 | 用 `hygiene audit` 检查工程占用，用 `hygiene cache-review` 查找可重建缓存，用 `hygiene lfs-audit` 审计 LFS 指针和对象。 |

使用录制和窗口诊断时，安装 `ueagentdevkit[media,windows]`。更多示例见 [CLI 参考](https://redtidev1918.github.io/UEAgentDevKit/Reference/CLI.html) · [行为验收指南](https://redtidev1918.github.io/UEAgentDevKit/Agent/VERIFICATION.html) · [Agent Skills](https://redtidev1918.github.io/UEAgentDevKit/Agent/GETTING_STARTED.html)。

`ueagent connect` 可校验并安装受支持的开源 MCP。指定 `--capability animgraph` 时，以实际图读回作为验收。两段录像可用 `ueagent media compare` 按同一组时间点并排抽帧。

## 兼容性

**Windows x64 · Python 3.11+ · MIT** · [支持矩阵](https://redtidev1918.github.io/UEAgentDevKit/Reference/COMPATIBILITY.html) · [许可证](LICENSE)

欢迎通过 [GitHub Issues](https://github.com/redtidev1918/UEAgentDevKit/issues) 反馈使用问题或提出建议。
