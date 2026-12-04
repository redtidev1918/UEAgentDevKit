# 首次使用

准备 Windows x64、Python 3.11+ 和能用对应 Unreal Editor 正常打开的工程。C++ 目标还需要匹配的编译器和 Windows SDK。工程识别可以在编辑器关闭时执行。

~~~powershell
python -m pip install ueagentdevkit
$project = 'D:\Projects\MyGame\MyGame.uproject'
ueagent doctor --project $project
~~~

核对返回的工程、引擎路径及缺失依赖。使用 uv 时可执行 `uv tool install ueagentdevkit` 做隔离安装。机器上存在多个版本时，用 `Get-Command ueagent -All` 确认实际入口。

## 给 Agent 安装工具

~~~powershell
ueagent setup --skills-dir "$env:USERPROFILE\.codex\skills"
~~~

重新加载 Agent 客户端，然后按要观察的结果选择下一步。

| 首次任务 | 操作与成功条件 |
| --- | --- |
| 理解 Gameplay 改动 | 从地图实际选用的类或资产找到消费者。[Agent 指南](Agent/GETTING_STARTED.md) |
| 验证 C++ 行为 | 把 `ueagent run --native --project $project --test MyGame.Smoke` 中的测试名替换为工程已有的完整名称，核对报告中的该项结果。[第一个原生测试](Tutorials/FIRST_AUTOMATION.md) |
| 读取编辑器资产 | 按下例预览 Provider，连接后核对一个具体属性。 |
| 重放玩家输入 | 选择游戏维护的 Scenario 并检查其断言。[Scenario 格式](Reference/PROJECT_PROFILE.md#scenario) |

## 读回已有蓝图 {#read-blueprint}

~~~powershell
ueagent connect $project --capability blueprint --dry-run
ueagent connect $project --capability blueprint --no-install --asset /Game/Blueprints/BP_Player
~~~

把资产路径替换为工程里实际存在的蓝图。核对工程、编辑器 PID、Provider 与蓝图读回。如果预览缺少匹配的 Provider，按[编辑器连接指南](Guides/MCP.md)配置。预览仅给出连接路线。

## 排查问题 {#troubleshooting}

引擎关联或编辑器缺失见[环境指南](Guides/ENVIRONMENT.md)，录制见[媒体操作](Guides/MEDIA.md)。选择 Provider 或图形 API 前可查阅[当前矩阵](Reference/COMPATIBILITY.md)。
