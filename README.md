# UEAgentDevKit

UEAgentDevKit 是面向 Unreal Engine 开发者的 Agent 工具链。用它连接编辑器、检查和编辑蓝图、运行 UE 原生测试，用固定输入复现玩法并录制结果，也能审计工程缓存和 Git LFS。

[English](README.en.md) · [快速开始](https://redtidev1918.github.io/UEAgentDevKit/QUICKSTART.html) · [最新发布](https://github.com/redtidev1918/UEAgentDevKit/releases/latest) · [PyPI](https://pypi.org/project/ueagentdevkit/) · [MIT](LICENSE)

## 安装并连接编辑器

需要 Windows x64、Python 3.11+，以及与工程匹配的 Unreal Engine。在 PowerShell 中将示例路径换成你的 `.uproject`。

~~~powershell
pip install ueagentdevkit==0.4.0
ueagent setup
ueagent doctor --project .\MyGame.uproject --mcp
ueagent connect .\MyGame.uproject --capability blueprint --dry-run
ueagent connect .\MyGame.uproject --capability blueprint
~~~

也可以用 `uv tool install ueagentdevkit==0.4.0` 安装，或把工程文件拖到已安装的 `Connect-UE.cmd`。连接后重新加载 Agent 的 MCP 配置，读回一个已知蓝图节点和它的连线，确认连的是目标工程。

`connect` 会按所需能力选择提供方，并可校验、安装兼容的开源插件。首次启用插件时先保存并退出目标编辑器，再为连接命令加 `--auto-enable`。动画图用 `--capability animgraph`，UMG 的连接方式取决于提供方。闭源插件由用户安装，DevKit 检测后可连接。[MCP 安装与连接](https://redtidev1918.github.io/UEAgentDevKit/Guides/MCP.html)

## v0.4.0 · 试玩、录制与对照

把输入序列、状态断言和采集参数写入工程自己的 Scenario JSON。一条命令连接 Monolith、启动 PIE、执行输入，并收集录像和结果。使用 pip 安装时，首次录制前运行 `pip install "ueagentdevkit[media]==0.4.0"`，关闭目标编辑器，运行 `ueagent setup --capture-project .\MyGame.uproject`，再构建工程的 Editor target。

~~~powershell
ueagent scenario .\MyGame.uproject --profile .\playtest.json
ueagent media compare .\before.mp4 .\after.mp4 --seconds 1 2 3 --run .
~~~

Scenario 输出断言、采集结果和产物清单。双视频对照可以为每段录像设置时间偏移，输出并排 PNG 和 HTML 索引。[Scenario 配置](https://redtidev1918.github.io/UEAgentDevKit/Reference/PROJECT_PROFILE.html#scenario) · [CLI 参考](https://redtidev1918.github.io/UEAgentDevKit/Reference/CLI.html)

## 其他常用操作

| 任务 | 命令 |
| --- | --- |
| 工程诊断、MCP 服务探测 | `ueagent doctor --mcp` |
| 原生 Automation 测试、已有报告复核 | `ueagent run --native`、`ueagent check-report` |
| 运行时动画验证 | `ueagent verify-animation` |
| 行为对比、时间线与窗口诊断 | `ueagent compare`、`ueagent timeline`、`ueagent windows` |
| 工程体积、可重建缓存和 Git LFS 审计 | `ueagent hygiene audit`、`ueagent hygiene cache-review`、`ueagent hygiene lfs-audit` |

## 实测范围

IronVolley 已实测 Scenario 输入、位移断言和 23 FPS 画面采集。该录像生成了 WAV，采集到的场景音轨为静音。独立动画夹具验证了 Layered Blend 三档权重、状态机双向转换和 Montage 结束恢复。[支持矩阵与证据](https://redtidev1918.github.io/UEAgentDevKit/Reference/COMPATIBILITY.html)

[Agent Skills](https://redtidev1918.github.io/UEAgentDevKit/Agent/GETTING_STARTED.html) · [问题反馈](https://github.com/redtidev1918/UEAgentDevKit/issues)
