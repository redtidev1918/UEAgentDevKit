# 运行调用链与源码导读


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
