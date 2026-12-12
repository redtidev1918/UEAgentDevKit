# 首次使用

> **试用 Win64 UE 5.9.0** 请从包含 [#60](https://github.com/redtidev1918/UEAgentDevKit/pull/60) 的源码按[隔离预览指南](Guides/MCP.md#win64-ue-59-隔离预览)创建临时工程。下文的常规安装与连接步骤沿用原有路由。

使用 Python 3.11+ 及能在本机打开的 UE 工程。Windows C++ 目标需要匹配的 Visual Studio 与 Windows SDK。Apple Silicon 使用 arm64 Python、Mac 版 UE 及匹配的 Xcode 和 Metal Toolchain。

工程还没有 Automation 测试？先按[第一个原生测试](Tutorials/FIRST_AUTOMATION.md)用示例跑一次。

将示例路径和 `MyGame.Smoke` 换成实际的 `.uproject` 路径和工程里已有的完整测试名或按点分段的组名。先执行到 `doctor`，检查引擎路径、`missing` 和 `lfs.unresolved_assets`。找不到引擎时，给 `doctor` 和 `run` 都加上 `--engine`，传入包含 `Engine/` 的目录。测试前先[恢复缺失的 Git LFS 资产](Guides/ENVIRONMENT.md#git-lfs)。

执行 `run --native` 前保存工程并关闭目标编辑器。macOS 需关闭所有 Unreal Editor 实例。

## 推荐安装（uv）

在 Windows 与 macOS 上均推荐使用 [uv](https://docs.astral.sh/uv/) 独立安装，无需在游戏工程目录下手动维护虚拟环境：

```sh
uv tool install ueagentdevkit
```

## Windows · PowerShell

```powershell
$project = 'D:\Projects\MyGame\MyGame.uproject'
ueagent doctor --project $project
ueagent setup --skills-dir "$env:USERPROFILE\.codex\skills"
ueagent run --native --project $project --test MyGame.Smoke
```

如不使用 `uv`，也可在独立虚拟环境中通过 `pip` 安装：

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U ueagentdevkit
```

## macOS · zsh / Bash

```sh
project="/Volumes/ExternalSSD/MyGame/MyGame.uproject"
ueagent doctor --project "$project"
ueagent setup --skills-dir "$HOME/.codex/skills"
ueagent run --native --project "$project" --test MyGame.Smoke
```

如不使用 `uv`，也可在独立虚拟环境中通过 `pip` 安装：

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U ueagentdevkit
```

## 核对测试结果 {#check-result}

`ueagent run` 在第一行打印报告目录。确认 `result.json` 的结果为 `PASS`，将 `REPORT` 换成导出的 `Automation/index.json` 路径后运行以下命令。

```sh
ueagent check-report "REPORT" --test MyGame.Smoke
```

测试名与 `run` 使用的名称一致。将 Skills 安装到客户端的 Skills 目录后，重新加载客户端。

[第一个原生测试](Tutorials/FIRST_AUTOMATION.md) · [重放玩家输入](Reference/PROJECT_PROFILE.md#scenario) · [Agent 指南](Agent/GETTING_STARTED.md)

## 读回已有蓝图 {#read-blueprint}

先用 Unreal Editor 打开工程，再将资产路径换成已有的蓝图。

~~~powershell
ueagent connect $project --capability blueprint --dry-run
ueagent connect $project --capability blueprint --no-install --asset /Game/Blueprints/BP_Player
~~~

macOS 使用同样的命令，变量写成 `"$project"`。

`--dry-run` 会预览可用的 Provider。连接后核对工程、编辑器 PID、Provider 和读回的蓝图属性。若预览找不到匹配项，见[编辑器连接指南](Guides/MCP.md)。

## 排查问题 {#troubleshooting}

引擎关联或编辑器缺失见[环境指南](Guides/ENVIRONMENT.md)，录制见[媒体操作](Guides/MEDIA.md)。选择 Provider 或图形 API 前可查阅[当前矩阵](Reference/COMPATIBILITY.md)。
