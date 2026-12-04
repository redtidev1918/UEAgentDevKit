# 运行调用链与源码导读

Skills 帮助 Agent 选择检查；CLI 管理工程上下文与证据。Development 运行受改动影响的最小检查，Diagnosis 在可复现问题上采集有针对性的证据，Release 才按交付范围验证打包、联机和恢复。私有仓库通过子模块固定公开实现；游戏持有输入、资产和业务断言。外部工具直接读写其原生格式。只有缺少工程身份或证据关联时才增加 DevKit 代码。

OBS 负责采集与编码。指定目标时，CLI 检查 OBS 源、窗口所属进程和返回的影片。Insights、RenderDoc、clangd 和 Gauntlet 直接读取 UE 原生产物，项目专用探针留在游戏仓库。

```mermaid
flowchart TD
  Agent --> Skills
  Skills --> CLI[ueagent CLI]
  CLI --> Connect[connect / project and PID]
  Connect --> Editor[Editor provider]
  CLI --> Automation[run / UBT and native Automation]
  CLI --> Scenario[scenario / rendered PIE]
  Scenario --> Capture[record and mux]
  Capture --> Media[media / FFmpeg]
  Automation --> Reports[run reports and logs]
  Scenario --> Reports
  Media --> Reports
  CLI --> Hygiene[hygiene / preflight and recovery]
```


```text
ueagent.py → Project Profile → disk budget → engine / project inspection
  → optional Win64 Development Editor build → UnrealEditor / NullRHI
  → Automation/index.json + logs + exit status → result.json
```


1. 从 [`ueagent.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/ueagent.py) 的 `main` 和 `execute` 入手。[`Tools/project_profile.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/project_profile.py) 的 `apply_project_defaults` 合并参数。
2. [`Tools/environment.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/environment.py) 的 `inspect` 检查引擎、模块与运行中的编辑器。预算后按需走 Build.bat，再在独立进程运行指定测试。
3. [`Tools/report.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/report.py) 的 `verdict` 读取精确用例名及状态。对照 [`Tests/test_report_states.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tests/test_report_states.py) 和 [`Tests/test_project_profile.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tests/test_project_profile.py) 阅读正常、缺失和失败情形。

DevKit 负责运行与证据。编辑器的发现和能力路由由 [Unreal Editor MCP](https://redtidev1918.github.io/unreal-editor-mcp/) 负责，真正的工具由 Editor 和已安装的提供方实现。扩展到新游戏时，先在游戏保存 Automation 用例和 Profile。

`connect` 从安装包内的 `Tools/provider` 载入公开路由。HTTP 连接检查工程、进程与端口，stdio 连接按工程路径和 PID 选择 UMG 实例。`Tools/scenario.py` 管理 PIE 的启动和关闭，从项目场景读取输入及断言，并复用 `record` 和 `mux` 收集视口帧与主混音。`Tools/animation_runtime_verify.py` 使用独立工程验证动画求值。运行结果见[功能矩阵](../Reference/COMPATIBILITY.md)。
