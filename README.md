# UEAgentDevKit

UEAgentDevKit 帮你把 AI Agent 接入 Unreal Editor。可以从读一个蓝图开始，再运行 UE 原生测试，或用项目自己的输入和规则自动试玩、录制并对比结果。

[English](README.en.md) · [快速开始](https://redtidev1918.github.io/UEAgentDevKit/QUICKSTART.html) · [最新发布](https://github.com/redtidev1918/UEAgentDevKit/releases/latest) · [PyPI](https://pypi.org/project/ueagentdevkit/) · [MIT](LICENSE)

![18 秒 UE 实测演示，先对照蓝图修改前后的同输入结果，再播放编辑器实录](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

## 第一次使用

准备 Windows x64、Python 3.11+ 和工程所需的 Unreal Engine。打开 PowerShell，把下面的路径换成你电脑上实际的 `.uproject` 文件。

~~~powershell
python -m pip install ueagentdevkit
$project = 'D:\Projects\MyGame\MyGame.uproject'
ueagent setup
ueagent connect $project --capability blueprint --dry-run
~~~

最后一条命令会预览蓝图工具的连接方案。打开[快速开始](https://redtidev1918.github.io/UEAgentDevKit/QUICKSTART.html#read-blueprint)完成连接，再请 Agent 读出一个已有蓝图的事件和连线。也可以用 `uv tool install ueagentdevkit` 安装。

UE 5.8.4 可通过 `--capability niagara` 连接 Epic Niagara Toolsets，读取真实系统与发射器。 [Niagara 编辑练习](docs/Guides/MCP.md#niagara-原生编辑练习)

## 修改、重放、对照

同一测试地图、同一段 W 键输入。修改蓝图后，角色位移从 **0 米**变为 **16 米**。 [实测数据](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json)

![两次 Unreal Editor 实测的游戏画面，左侧修改前 0 米，右侧修改后 16 米](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png)

```mermaid
flowchart LR
    A["Agent"] -->|"连接"| B["Unreal Editor · MCP"]
    B -->|"保存改动"| C["用相同输入试玩"]
    C --> D["核对断言 · 对照画面"]
```

## 接下来可以做什么

| 你想做的事 | 从这里开始 |
| --- | --- |
| 读写蓝图、动画蓝图或 UMG 界面 | `ueagent connect` · [编辑器连接指南](https://redtidev1918.github.io/UEAgentDevKit/Guides/MCP.html) |
| 跑一次 Unreal 自带的测试 | `ueagent run --native` · [第一次原生测试](https://redtidev1918.github.io/UEAgentDevKit/Tutorials/FIRST_AUTOMATION.html) |
| 重复一套试玩操作，检查游戏状态 | `ueagent scenario` · [Scenario 配置](https://redtidev1918.github.io/UEAgentDevKit/Reference/PROJECT_PROFILE.html#scenario) |
| 录制试玩并排对照两个版本 | `ueagent media compare` · [媒体命令](https://redtidev1918.github.io/UEAgentDevKit/Reference/CLI.html#ueagent-media-compare-help) |
| 检查引擎、构建环境和 MCP 连接 | `ueagent doctor --mcp` · [环境诊断](https://redtidev1918.github.io/UEAgentDevKit/QUICKSTART.html#troubleshooting) |
| 检查磁盘和 Git LFS | `ueagent hygiene` · [工程治理](https://redtidev1918.github.io/UEAgentDevKit/Guides/HYGIENE.html) |

Agent Skills 覆盖开发工作流、编辑器连接、测试验收和工程治理。 [安装 Agent Skills](https://redtidev1918.github.io/UEAgentDevKit/Agent/GETTING_STARTED.html)

[支持矩阵](https://redtidev1918.github.io/UEAgentDevKit/Reference/COMPATIBILITY.html) · [CLI 参考](https://redtidev1918.github.io/UEAgentDevKit/Reference/CLI.html) · [问题反馈](https://github.com/redtidev1918/UEAgentDevKit/issues)
