# 快速开始

准备 Windows、Python 3.11+ 和项目所需的 Unreal Engine。安装工具后，将示例中的工程路径替换为你的 .uproject 文件。

```powershell
uv tool install ueagentdevkit
ueagent --help
ueagent doctor --project .\MyGame.uproject
```

核对输出中的 `project`、`engine` 和 `missing`。使用 PyPI 工具可直接诊断自己的工程。

没有 uv 时可在虚拟环境安装。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install ueagentdevkit
.\.venv\Scripts\ueagent.exe --help
```

用 `uv tool upgrade ueagentdevkit` 升级，用 `uv tool uninstall ueagentdevkit` 卸载。使用虚拟环境时，以该环境的 Python 执行 `-m pip install -U ueagentdevkit` 或 `-m pip uninstall ueagentdevkit`。

接下来运行[第一次原生测试](/Tutorials/FIRST_AUTOMATION.md)。

## 连接编辑器

以下命令安装媒体与窗口诊断依赖。将工程路径换成与本机引擎版本匹配的 `.uproject`。

```powershell
uv tool install "ueagentdevkit[media,windows]"
ueagent setup
ueagent connect .\MyGame.uproject --dry-run
```

将工程拖入 `Connect-UE.cmd` 即可连接；双击可打开工程选择框。终端中的等价入口是 `ueagent connect .\MyGame.uproject`。检查 `project`、`editor_pids` 和各项 `roles`。首次启用已安装的插件时，先保存并退出目标编辑器，再对所需能力运行 `ueagent connect .\MyGame.uproject --capability blueprint --auto-enable`。

在 Agent 中重载 MCP 配置，指定一个已知蓝图，请它读出事件和连接的下一个节点。需要动画图或控件树时，按[提供方配置与读回](./Guides/MCP.md)选择插件。要重复输入并比较修改效果，请看[行为验收](./Agent/VERIFICATION.md)。

## 试玩与录制

使用 UEAgentDevKit 0.4.0 或更新版本。安装媒体依赖，按 [Scenario](./Reference/PROJECT_PROFILE.md#scenario) 准备 ViewportCapture，再用 `ueagent scenario .\MyGame.uproject --profile Tools/UEAgent/playtest.json` 启动 PIE、执行输入和断言。命令会输出录制与报告所在的目录。
