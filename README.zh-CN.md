# UEAgentDevKit

面向开发者与 Agent 的 Windows UE 工具链。用它识别 UE 工程和引擎，运行指定的原生自动化测试，核对运行证据，或只读查看工程占用。

[English README](README.md)

使用 Windows、Python 3.11 或更新版本及已安装的 UE 编辑器。C++ 工程还需匹配引擎的编译工具链。在虚拟环境安装已审核的源码后，使用以下命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install .
$agent = '.\.venv\Scripts\ueagent.exe'
& $agent doctor --profile Examples/BlankBlueprint/profile.json
& $agent run --native --profile Examples/BlankBlueprint/profile.json
& $agent hygiene audit Examples/BlankBlueprint
```

示例以 UE 5.8 的空白 Blueprint 工程运行一个引擎自带断言。接入自己的游戏时传入 `--project` 和完整的 `--test`，也可以在工程里维护 JSON Profile。配置路径相对配置文件，命令行参数优先。指定 Editor target 会触发编译，也适用于需要编译原生插件的 Blueprint 工程。

测试通过须匹配完整用例名称、报告结果及编辑器正常退出。日志和 Automation JSON 在 CLI 打印的运行目录内。NullRHI 的结果覆盖断言，画面、原声和真实输入需各自验收。

源码目录可双击 `Manage-Projects.cmd` 使用治理菜单。`ueagent association` 只读诊断文件关联。接入已经启动的 MCP 服务时安装 `mcp` 可选依赖，再给 `doctor` 传入明确的回环地址 `--mcp-url`。该探测只列出工具，进行编辑器操作前另行核实进程和工程身份。

使用新候选版本覆装即可升级。用虚拟环境的 `python -m pip uninstall ueagentdevkit` 卸载 CLI。通过 `UEAGENT_ARTIFACTS` 选择输出目录，通过 `UEAGENT_RESERVE_GIB`、`UEAGENT_TARGET_GIB` 设定磁盘策略。首版验证目标是 Windows x64 和 UE 5.8，专项录制及编辑器提供方适配在此候选范围之外。

## 公开预览版支持矩阵

| 环境 | 已验证范围 |
| --- | --- |
| 单台 Windows x64 工作站，UE 5.8.4，Python 3.14.7 | 四个工程的 UE Automation 指定用例 |
| Windows 托管 CI，Python 3.11，未安装 Unreal Engine | Python 检查和分发包检查 |

尚未验证渲染、PIE、音频、录制、其他引擎版本或独立 UE 工作站。
