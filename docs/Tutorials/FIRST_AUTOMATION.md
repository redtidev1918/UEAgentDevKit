# 第一次自动化测试

本教程带你运行一个 Unreal Engine 自带的 Automation 用例（`System.Core.Serialization.CbField.None`），**不需要 MCP 插件，也不需要编写任何测试代码**，即可验证「环境识别 → 无头运行测试 → 独立核对报告」的完整流程。

> **关于 UE 5.8 与 UE 5.9 的重要说明**
>
> 示例工程 `BlankBlueprint.uproject` 默认配置 `"EngineAssociation": "5.8"`（其完整实测基线为 Windows UE 5.8.4）。
>
> - **如果你本机安装的是 UE 5.9（或其他 5.x 版本）**：
>   - **方式 A（推荐）**：直接跳到下方[在自己的工程中运行](#own-project)，指向你现有的 UE 5.9 `.uproject`，直接运行引擎自带的 `System.Core.Serialization.CbField.None` 或你自己的测试名。
>   - **方式 B**：如果你希望使用下方的两文件空白示例，下载后请先用文本编辑器打开 `BlankBlueprint.uproject`，将 `"EngineAssociation": "5.8"` 改为 `"5.9"`（CLI 会校验工程声明的主次版本与实际引擎一致，无法仅用 `--engine` 跨主次版本覆盖）；若本机安装了多个引擎，再给 `doctor` 和 `run` 追加 `--engine "E:\Epic Games\UE_5.9"`。
> - **实测范围**：`BlankBlueprint` 示例已在 Win64 UE 5.8.4 实测通过；Win64 UE 5.9.0 与 macOS Apple Silicon UE 5.8.4 / 5.9.0 的原生 Automation 均已在 C++ TestHost 上通过 `DevKit.Observation.ActorLocation` 实测（详见[兼容性矩阵](../Reference/COMPATIBILITY.md)）。

## 1. 准备两文件示例（Windows PowerShell）

安装 CLI（`uv tool install ueagentdevkit`）后，从 [Examples/BlankBlueprint](https://github.com/redtidev1918/UEAgentDevKit/tree/main/Examples/BlankBlueprint) 下载 `BlankBlueprint.uproject` 和 `profile.json` 并放到同一目录。已检出本仓库时，直接使用 `Examples\BlankBlueprint`。

如果本机安装的是 UE 5.9，请先按上方提示把 `BlankBlueprint.uproject` 中的 `"EngineAssociation"` 改为 `"5.9"`。

在 PowerShell 中进入这两个文件所在的目录，确保该工程的编辑器已关闭。

## 2. 检查环境并运行测试

先检查引擎和工具路径：

~~~powershell
$profile = '.\profile.json'
ueagent doctor --profile $profile
~~~

确认输出的 `engine` 指向你期望的 UE 安装目录（如 `UE_5.8` 或 `UE_5.9`），且 `missing` 为空。若未自动发现引擎，在 `doctor` 和 `run` 命令中同时追加 `--engine "E:\Epic Games\UE_5.9"`（替换为你的引擎根目录）。

确认无误后执行原生测试。`profile.json` 已预先填好要执行的内置用例全名 `System.Core.Serialization.CbField.None`：

~~~powershell
$output = @(ueagent run --native --profile $profile)
$output
~~~

## 3. 独立核对测试报告

输出的第一行是此次运行的产物目录。看到 `PASS` 后，用 `check-report` 独立核对 UE 导出的原始 JSON 报告：

~~~powershell
$runDir = $output[0]
$report = Join-Path $runDir 'Automation\index.json'
ueagent check-report $report --test System.Core.Serialization.CbField.None
~~~

预期返回 `"status": "PASS"` 且退出码为 `0`：

- 遇到 `NOT_RUN` 时，核对报告中是否包含该完整测试名或所选组的子用例。
- 若运行失败，先打开运行目录中的 `result.json` 和 `editor.log` 定位原因（状态定义见 [CLI 参考](../Reference/CLI.md)）。

## 4. 在自己的工程中运行（UE 5.8 / 5.9 通用） {#own-project}

你可以跳过空白示例，直接对自己的 UE 5.8 或 5.9 工程运行自动化测试。

先用引擎自带用例确认工程环境可正常跑通，再把测试名替换为工程已有的用例全名或按点分段的组名（如 `MyGame.Smoke`）。纯蓝图工程通常可以省略 `--target`；C++ 工程需要匹配的 Visual Studio 工具链与 Windows SDK，UBT 会自动核对已有产物并按需增量编译：

~~~powershell
# 方式 1：工程尚未编写自定义测试时，先用引擎自带用例验证链路
ueagent run --native --project .\MyGame.uproject --test System.Core.Serialization.CbField.None

# 方式 2：运行工程自己的测试（C++ 工程按需指定 --target）
ueagent run --native --project .\MyGame.uproject --test MyGame.Smoke --target MyGameEditor --timeout 600
~~~

运行后可以用 `ueagent check-report` 复核 `Automation/index.json`。组名只能选出报告里已有的用例。要确认指定用例全部执行，给命令加 `--expect-tests expected.json`。已有匹配的报告时，可以直接复核，无需再启动编辑器。

增量构建缺少历史绑定时，日常功能检查仍可通过。只有需要证明原生模块来源时才加 `--strict-identity`。已经确认模块冲突时，两种模式都不能通过。示例和判读方法见[用例与产物核验](../Agent/VERIFICATION.md#strict-automation)。

## macOS Apple Silicon 说明 {#macos}

macOS Apple Silicon 上的原生 Automation 已在 UE 5.8.4 和 UE 5.9.0 实机验证（使用 C++ TestHost 运行 `DevKit.Observation.ActorLocation` 并核对报告）。在 Mac 上执行隔离原生测试前，请关闭所有 Unreal Editor 实例，并按[macOS 环境指南](../Guides/ENVIRONMENT.md#macos-apple-silicon)配置引擎路径、SSD 产物目录与可执行权限检查。

## 下一步

- 想在 PIE 中自动重放玩家按键并断言游戏状态？继续阅读[输入重放与 Scenario](../Reference/PROJECT_PROFILE.md#scenario)。
- 想让 AI Agent 连接运行中的编辑器读取或修改蓝图？阅读[编辑器连接与 MCP](../Guides/MCP.md)。
- 查看各系统与引擎版本的实测范围：[功能与兼容性矩阵](../Reference/COMPATIBILITY.md)。
