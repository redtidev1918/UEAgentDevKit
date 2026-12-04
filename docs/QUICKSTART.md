# 快速开始

第一次连接先读回一个蓝图。完成后可以[运行原生测试](Tutorials/FIRST_AUTOMATION.md)、[重放项目输入](Reference/PROJECT_PROFILE.md#scenario)，或[诊断一次实际运行](Guides/DIAGNOSTICS.md)。首次选择外部采集或 ETW 前，先查阅[实机验收与权限](Reference/COMPATIBILITY.md)。

准备一台 Windows x64 电脑、Python 3.11+，以及一个能用本机 Unreal Editor 正常打开的工程。完成下面三步，你就能让 Agent 读取一个已有蓝图，无需修改资产。

## 1. 安装 CLI

在 PowerShell 中运行下面两行。看到命令列表就说明工具已装好。

~~~powershell
python -m pip install ueagentdevkit
ueagent --help
~~~

如果已经安装 uv，可以用 `uv tool install ueagentdevkit` 代替 pip 安装。用 uv 安装后找不到 `ueagent` 时，运行 `uv tool update-shell` 并打开新的 PowerShell 窗口。用 pip 安装后找不到命令时，使用一个专用虚拟环境。

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install ueagentdevkit
.\.venv\Scripts\ueagent.exe --help
~~~

使用虚拟环境时，在同一目录里把下文的 `ueagent` 换成 `.\.venv\Scripts\ueagent.exe`。

## 2. 选择工程并预览连接

把 `$project` 改成你的 `.uproject` 的完整路径，保留引号。在同一个 PowerShell 窗口继续操作。

~~~powershell
$project = 'D:\Projects\MyGame\MyGame.uproject'
ueagent doctor --project $project --mcp
ueagent setup
ueagent connect $project --capability blueprint --dry-run
~~~

在诊断结果中确认 `project` 是目标工程、`engine` 指向预期引擎，并查看 `missing` 是否列出缺项。MCP 是 Agent 调用编辑器工具的接口。预览中的 `roles.blueprint` 会列出候选提供方和状态，此时还没有读取蓝图。

## 3. 连接并读回一个蓝图 {#read-blueprint}

从 UE 内容浏览器选一个事件图里有连线的蓝图，记下它的包路径。例如游戏内容目录对应 `/Game`，其中位于 `Blueprints` 文件夹的 `BP_Player` 对应 `/Game/Blueprints/BP_Player`。把下面的示例替换成你选中的蓝图。

也可以右键蓝图并选择「复制引用」。如果复制结果包含 `/Game/Blueprints/BP_Player.BP_Player`，取从 `/Game` 开始到点号前的部分。

~~~powershell
$asset = '/Game/Blueprints/BP_Player'
ueagent connect $project --capability blueprint --asset $asset
~~~

首次安装或启用插件前，先保存并关闭目标工程的编辑器。兼容的开源插件可以由工具安装。已装插件若显示 `disabled`，给同一条连接命令加上 `--auto-enable`。需要另外安装的插件和动画蓝图、UMG 的配置方式见[编辑器连接指南](./Guides/MCP.md)。也可以把 `.uproject` 拖到已安装的 `Connect-UE.cmd`。

连接结果中 `roles.blueprint.state` 为 `verified` 表示指定资产已读回。重新加载 Agent 客户端的 MCP 配置，然后把你的蓝图路径代入这句话发给 Agent。

> 请只读查看 `/Game/Blueprints/BP_Player` 的事件图，告诉我有哪些事件，并指出其中一个事件连到了哪个节点。

核对回答和编辑器里的连线。CLI 的内置登记默认针对 Codex，使用其他客户端时请参照[提供方指南](./Guides/MCP.md)配置可用连接。

UE 5.8.4 的 Niagara 工程可使用 `ueagent connect $project --capability niagara --no-install` 核对原生工具和模板读回。指定自己的系统时用 `--asset /Game/FX/NS_Example`。 [Niagara 编辑练习](./Guides/MCP.md#niagara-原生编辑练习)

## 遇到问题 {#troubleshooting}

| 看到的现象 | 先检查这里 |
| --- | --- |
| 找不到 `ueagent` | 重新打开 PowerShell。用 pip 安装的用户可以按第 1 步使用虚拟环境里的完整命令。 |
| 找不到工程或引擎 | 检查 `Test-Path $project` 是否返回 `True`，再核对 `doctor` 输出中的 `engine` 和 `missing`。 |
| 显示 `unavailable` 或 `transport-only` | 看 `roles.blueprint` 的状态，使用 `--verbose` 查看完整结果。根据[提供方指南](./Guides/MCP.md)检查插件、版本和监听端点。 |
| CLI 能读蓝图，Agent 找不到工具 | 重载或重开 Agent 客户端，确认它加载了这次登记的 MCP 连接。 |

## 下一步

- [运行第一次原生测试](./Tutorials/FIRST_AUTOMATION.md)，看看如何从 `PASS` 和 Automation 报告确认结果。
- [配置一个试玩 Scenario](./Reference/PROJECT_PROFILE.md#scenario)。Scenario 是工程自己的 JSON 文件，用来说明按哪些键、检查什么状态。第一次可以用 `ueagent scenario $project --profile .\playtest.json --no-record --no-evidence` 运行已配置的场景，查看运行目录中的 `result.json`。需要录像时，再按同页说明安装媒体依赖和准备采集插件。
- [对照两段录像](./Reference/CLI.md#ueagent-media-compare-help)，按相同时间点查看并排截图。

升级可以运行 `python -m pip install -U ueagentdevkit`。通过 uv 安装时，使用 `uv tool upgrade ueagentdevkit`。
