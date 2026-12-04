# UEAgentDevKit

**面向 AI Agent 的 Unreal Engine 开发工具包。**

让 Agent 找到正确的工程，实施改动，再用游戏本身回答「改动生效了吗」。Unreal Editor MCP 提供编辑器操作。DevKit 负责核对工程与进程、运行项目定义的测试和试玩输入，并把结果留给下一位开发者。

[English](https://github.com/redtidev1918/UEAgentDevKit/blob/main/README.en.md) · [中文文档](https://redtidev1918.github.io/UEAgentDevKit/) · [PyPI](https://pypi.org/project/ueagentdevkit/)

![真实 Unreal Editor 录制，以及修改蓝图前后重放相同移动输入的对照](https://redtidev1918.github.io/UEAgentDevKit/demo/editor-demo.gif)

在演示地图中，同一段 W 键输入让角色从**修改前移动 0 米**变为**修改后移动 16 米**。短片组合了实录的编辑器画面与重放对照。[对照图](https://redtidev1918.github.io/UEAgentDevKit/demo/blueprint-before-after.png) · [运行数据](https://redtidev1918.github.io/UEAgentDevKit/Reference/parity-run.json)

## 在自己的工程开始

准备 Windows x64、Python 3.11+ 和能在本机打开的 Unreal 工程。在工程目录运行下列命令，把工程文件名与 Skills 目录替换为实际值。

```powershell
python -m pip install ueagentdevkit
ueagent doctor --project .\MyGame.uproject
ueagent setup --skills-dir "$env:USERPROFILE\.codex\skills"
```

重新加载 Agent 客户端。可以先请它找出本次改动影响的地图和 Gameplay 类，再运行覆盖该路径的最小检查。四个 Skill 分别负责开发、编辑器连接、验证和工程治理。[首次使用](https://redtidev1918.github.io/UEAgentDevKit/QUICKSTART.html)

## 按开发任务选择入口

| 任务 | 做法 |
| --- | --- |
| 理解与修改 | 沿实际使用的类或资产定位入口，连接对应编辑器，用支持该能力的 Provider 读回改动。 |
| 试玩与验证 | 运行一个具名原生 Automation 用例，或用 Scenario 重放项目输入并执行断言。 |
| 诊断与对照 | 按时间线对齐观测。卡顿看 Trace，绘制异常看 GPU 帧，行为变化看同输入录像。 |
| 交接与发布 | 一起保存构建身份、输入、断言和相关产物。大任务前检查磁盘预算与恢复路径。 |

日常改动用 **Development** 做定向验证，可复现缺陷用 **Diagnosis**，约定的交付物用 **Release**。构建、编辑器及测试运行时由 UE 提供，Provider 和媒体工具按需安装。地图、资产与通过条件归游戏工程所有。[架构说明](https://redtidev1918.github.io/UEAgentDevKit/Architecture/OVERVIEW.html) · [支持矩阵](https://redtidev1918.github.io/UEAgentDevKit/Reference/COMPATIBILITY.html)

[参与贡献](https://github.com/redtidev1918/UEAgentDevKit/blob/main/CONTRIBUTING.md) · [MIT License](https://github.com/redtidev1918/UEAgentDevKit/blob/main/LICENSE)
