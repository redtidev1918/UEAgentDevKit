# 快速开始

先用一个已有的 UE 工程跑通测试。不用写代码，也不用开 MCP。完成后，你手里应该有自己的运行目录，以及一份能指出哪个测试通过的报告。没有工程的话，先去[用两文件示例跑测试](Tutorials/FIRST_AUTOMATION.md)。

## 环境要求

需要 Windows x64 或 Apple Silicon Mac、Python 3.11+，以及一个能在本机打开的 UE 工程。C++ 工程还需要匹配的编译工具链：Windows 用 Visual Studio 和 Windows SDK；Mac 用 arm64 Python、Mac 版 UE、匹配的 Xcode 和 Metal Toolchain。已测过的组合见[兼容性矩阵](Reference/COMPATIBILITY.md)。

## 1. 安装命令行工具 {#_1-安装-cli-按需接入-agent}

用 [uv](https://docs.astral.sh/uv/) 安装：

```sh
uv tool install ueagentdevkit
```

第一次测试只需安装命令行工具。四个用户级 Skills、全局引导和编辑器连接都可以等到后面再装。

<details>
<summary>使用 pip 在独立虚拟环境中安装（备选）</summary>

Windows（PowerShell）：

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U ueagentdevkit
```

macOS（zsh / Bash）：

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U ueagentdevkit
```

</details>

<a id="_2-运行第一次原生测试-无需-mcp-推荐从这里开始"></a>

## 2. 在现有工程跑一个测试 {#run-native-test}

把下面的路径换成自己的 `.uproject`。先运行 `doctor`，检查这三项，再运行第二条命令：

- `engine` 是你预期的 UE 安装目录。没找到时，在 `doctor` 和 `run` 后都加 `--engine "<包含 Engine/ 的目录>"`。
- `missing` 为空；有缺项就先补工具链。
- `lfs.unresolved_assets` 为空；发现未检出的指针时，先[取回 Git LFS 资产](Guides/ENVIRONMENT.md#git-lfs)。

启动 `run --native` 前保存工程并关闭目标编辑器；macOS 上要关闭所有 Unreal Editor 实例。示例选用引擎自带的 `System.Core.Serialization.CbField.None`，不会验证你写的玩法。

### Windows · PowerShell

将 `$project` 换成你的 `.uproject` 路径。若工程里已有自定义测试，将测试名替换成你的用例全名或组名（如 `MyGame.Smoke`）；若工程尚未编写测试，直接保留引擎自带的 `System.Core.Serialization.CbField.None` 即可验证流程：

```powershell
$project = 'D:\Projects\MyGame\MyGame.uproject'

# 1. 检查引擎路径、缺失工具与 Git LFS 状态
ueagent doctor --project $project

# 2. 运行一次原生自动化测试（NullRHI）
ueagent run --native --project $project --test System.Core.Serialization.CbField.None
```

### macOS · zsh / Bash

```sh
project="/Volumes/ExternalSSD/MyGame/MyGame.uproject"

# 1. 检查引擎路径、缺失工具与 Git LFS 状态
ueagent doctor --project "$project"

# 2. 运行一次原生自动化测试（NullRHI）
ueagent run --native --project "$project" --test System.Core.Serialization.CbField.None
```

执行 `doctor` 后先确认三项：

- `engine` 指向了预期的 UE 安装目录；若未自动识别，给 `doctor` 和 `run` 同时追加 `--engine "<包含 Engine/ 的目录>"`。
- `missing` 为空。
- `lfs.unresolved_assets` 为空；若存在未检出的 LFS 指针，请先按[恢复 Git LFS 资产](Guides/ENVIRONMENT.md#git-lfs)处理。

## 3. 核对测试结果 {#check-result}

`ueagent run` 的第一行是这一次的产物目录。先打开目录里的 `result.json`：它记录这次运行的结论。如果运行失败，先看同一目录的日志，不要拿上一次留下的报告验收。

把下方的 `REPORT` 换成**这次目录**中 `Automation/index.json` 的路径。测试名必须与上一步一致：

```sh
ueagent check-report "REPORT" --test System.Core.Serialization.CbField.None
```

返回 `"status": "PASS"` 且退出码为 `0`，说明这份报告里的指定用例通过。返回 `NOT_RUN` 时，先核对完整测试名。报告存在不等于编辑器正常退出，测试通过也不证明画面或声音。[怎样验收一次运行](Agent/VERIFICATION.md#read-a-run)说明还要查什么。

## 4. 需要 AI 操作编辑器时：连接 UE 编辑器 {#viewport}

只有需要读视口、操作编辑器资产或走相应的 PIE 控制路径时，再按[编辑器连接与 MCP](Guides/MCP.md#viewport)检查当前工程和引擎能用的后端。只给 Agent 安装工作指引时，走[Skills 安装](Agent/GETTING_STARTED.md#global-setup)，不等于已经连接编辑器。

## 5. 升级、修复和移除

通过 uv 安装的 CLI 可用 `uv tool upgrade ueagentdevkit` 更新。已装过用户级 Skills 或 Codex 引导的，再按[原安装选项升级或移除](Agent/GETTING_STARTED.md#global-upgrade)，不必动游戏工程或重建。

## 下一步与排障 {#troubleshooting}

- 想跑自己的用例或者没有现成工程：[第一次自动化测试](Tutorials/FIRST_AUTOMATION.md)。
- 想验证某段游戏行为：[输入重放与 Scenario](Reference/PROJECT_PROFILE.md#scenario)。
- 原生测试、录制和发布验收有什么区别：[怎样验收一次运行](Agent/VERIFICATION.md#read-a-run)。
- 引擎定位或 LFS 有问题：[环境配置](Guides/ENVIRONMENT.md)。已经跑起来但结果不对：[诊断指南](Guides/DIAGNOSTICS.md)。
