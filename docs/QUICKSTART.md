# 首次使用

使用 Python 3.11+ 及能在本机打开的 UE 工程。Windows C++ 目标需要匹配的 Visual Studio 与 Windows SDK。Apple Silicon 使用 arm64 Python、Mac 版 UE 及匹配的 Xcode 和 Metal Toolchain。

## Windows · PowerShell

```powershell
$project = 'D:\Projects\MyGame\MyGame.uproject'
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install ueagentdevkit==0.11.0
ueagent doctor --project $project
ueagent setup --skills-dir "$env:USERPROFILE\.codex\skills"
ueagent run --native --project $project --test MyGame.Smoke
```

## macOS · zsh / Bash

```sh
project="/Volumes/ExternalSSD/MyGame/MyGame.uproject"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install ueagentdevkit==0.11.0
ueagent doctor --project "$project"
ueagent setup --skills-dir "$HOME/.codex/skills"
ueagent run --native --project "$project" --test MyGame.Smoke
```

替换工程路径和测试名。先运行到 `doctor`，核对引擎路径、`missing` 和 `lfs.unresolved_assets`。识别不到引擎时，给 `doctor` 和 `run` 加上 `--engine`，传入包含 `Engine/` 的根目录。若有未恢复的资产，先完成 [Git LFS 恢复](Guides/ENVIRONMENT.md#git-lfs)。

原生运行前保存并关闭所需编辑器。macOS 要关闭所有 Unreal Editor 实例。运行后第一行给出报告目录。核对 `result.json` 为 `PASS`，再用 `ueagent check-report REPORT --test MyGame.Smoke` 验证，其中 `REPORT` 是 `Automation/index.json` 的路径。按客户端实际路径安装 Skills 后重新加载客户端。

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

macOS 使用同样的命令，将 `$project` 写成 `"$project"`。

把资产路径替换为工程里实际存在的蓝图。核对工程、编辑器 PID、Provider 与蓝图读回。如果预览缺少匹配的 Provider，按[编辑器连接指南](Guides/MCP.md)配置。预览仅给出连接路线。

## 排查问题 {#troubleshooting}

引擎关联或编辑器缺失见[环境指南](Guides/ENVIRONMENT.md)，录制见[媒体操作](Guides/MEDIA.md)。选择 Provider 或图形 API 前可查阅[当前矩阵](Reference/COMPATIBILITY.md)。
