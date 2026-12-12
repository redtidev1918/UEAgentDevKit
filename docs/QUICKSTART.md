# 首次使用

> **Win64 UE 5.9.0** 使用 `uv` 安装的用户可先运行 `uv tool upgrade ueagentdevkit`。按[连接指南](Guides/MCP.md#win64-ue-59-隔离预览)启用引擎工具并验证视口或指定蓝图。

使用 Python 3.11+ 及能在本机打开的 UE 工程。Windows C++ 目标需要匹配的 Visual Studio 与 Windows SDK。Apple Silicon 使用 arm64 Python、Mac 版 UE 及匹配的 Xcode 和 Metal Toolchain。

工程还没有 Automation 测试？先按[第一个原生测试](Tutorials/FIRST_AUTOMATION.md)用示例跑一次。

## 推荐安装（uv）

在 Windows 与 macOS 上均推荐使用 [uv](https://docs.astral.sh/uv/) 独立安装，无需在游戏工程目录下手动维护虚拟环境：

```sh
uv tool install ueagentdevkit
```

## 读出视口相机坐标 {#viewport}

在 Windows 的 UE 5.8.4 或 5.9.0 工程中启用 ModelContextProtocol 和 EditorToolset，按提示重启编辑器并打开关卡。若 MCP 尚未启动，在编辑器控制台运行 `ModelContextProtocol.StartServer`。保持编辑器打开，在工程目录打开 PowerShell，把工程文件名替换成自己的。

```powershell
$view = ueagent connect MyGame.uproject --capability editor --provider epic-mcp --no-install --no-register --verbose | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or !$view.viewport.verified) { throw ($view | ConvertTo-Json -Depth 6) }
$view.viewport.transform.location
```

在关卡视口中移动相机，重新执行整段命令，看看 x、y、z 中哪些值变了。这次读取跳过安装和注册。

### 可选的配置预检

只想看配置时，单独运行下面的命令。检查 editor 一项是否为 `eligible`。预检不会查询相机，无需检查视口坐标。

```sh
ueagent connect MyGame.uproject --capability editor --provider epic-mcp --no-install --dry-run
```

## 读回已有蓝图 {#read-blueprint}

打开工程，选择一个已有的蓝图。Windows UE 5.9.0 需在工程中启用引擎自带的 BlueprintToolsets。把工程文件名和资产路径都换成自己的。即使加上 `--dry-run` 也要保留资产路径。

```sh
ueagent connect MyGame.uproject --capability blueprint --asset /Game/Blueprints/BP_Player --no-install --no-register
```

核对工程、PID 和 Provider。在 5.9 上确认 `verified_capabilities` 包含 `blueprint`，逐项检查 `graph.graphs[].refPath` 是否指向指定资产。图列表只能证明读回成功。其他版本与配置见[连接指南](Guides/MCP.md)。

## 运行工程测试

将示例路径和 `MyGame.Smoke` 换成实际的 `.uproject` 路径和工程里已有的完整测试名或按点分段的组名。先执行到 `doctor`，检查引擎路径、`missing` 和 `lfs.unresolved_assets`。找不到引擎时，给 `doctor` 和 `run` 都加上 `--engine`，传入包含 `Engine/` 的目录。测试前先[恢复缺失的 Git LFS 资产](Guides/ENVIRONMENT.md#git-lfs)。

执行 `run --native` 前保存工程并关闭目标编辑器。macOS 需关闭所有 Unreal Editor 实例。

## Windows · PowerShell

```powershell
$project = 'D:\Projects\MyGame\MyGame.uproject'
ueagent doctor --project $project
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

测试名与 `run` 使用的名称一致。CLI 可独立使用。需要安装 Skills 时再按 [Agent 指南](Agent/GETTING_STARTED.md)配置客户端。

[第一个原生测试](Tutorials/FIRST_AUTOMATION.md) · [重放玩家输入](Reference/PROJECT_PROFILE.md#scenario)

## 排查问题 {#troubleshooting}

引擎关联或编辑器缺失见[环境指南](Guides/ENVIRONMENT.md)，录制见[媒体操作](Guides/MEDIA.md)。选择 Provider 或图形 API 前可查阅[当前矩阵](Reference/COMPATIBILITY.md)。
