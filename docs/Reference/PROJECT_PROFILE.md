# 工程配置与环境变量

`doctor` 和 `run` 的工程配置接受必填的 `project`，以及可选的 `engine` 和 `automation`。automation 支持 `target`、`test` 和 `editor_args`。编辑器参数使用单行字符串列表，命令行重复传入的 `--editor-arg` 依次追加。路径相对配置文件解析，CLI 参数优先。未知键或空字符串会报错。

```json
{
  "project": "MyGame.uproject",
  "automation": {
    "target": "MyGameEditor",
    "test": "MyGame.Smoke"
  }
}
```


| 环境变量 | 用途 |
| --- | --- |
| `UEAGENT_ARTIFACTS` | 覆盖运行结果与治理报告根目录 |
| `UEAGENT_RESERVE_GIB` | 最低保留空间阈值，默认 20 GiB |
| `UEAGENT_TARGET_GIB` | 目标余量，用于预检提醒 |

用 [CLI 参考](/Reference/CLI.md) 和 [Profile 源码](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/project_profile.py) 核对字段。

## 试玩 Scenario {#scenario}

原生用例告诉你这一个测试有没有通过。如果要重放一段指定输入再查游戏状态，例如按键后角色有没有移动，就用 Scenario。开发模式默认回放输入并跑断言。只有项目打开默认录制，或者 Scenario JSON 打开对应音视频轨时，开发模式才会录制。诊断和发版模式默认请求音视频和附加证据。Scenario JSON 和对应的跳过参数可以调整这些默认行为。只想检查 PIE 里的状态，不需要留视频和附加记录时，先用下面的快速断言命令。

- 快速 PIE 断言（无需 `ueagentdevkit[media]` 或 ViewportCapture）：`ueagent scenario MyGame.uproject --profile Tools/UEAgent/playtest.json --no-record --no-evidence`
- 复用已核对工程和进程的 Monolith 端点（跳过重复连接探测）：追加 `--endpoint http://127.0.0.1:<port>/mcp`
- 仅关闭某一项：`--no-video`（仅录音频）、`--no-audio`（仅录视频）、`--no-assertions`（仅回放输入/录制）、`--no-evidence`（不保留原始帧及额外清单，仍写入结果与生命周期记录，保留请求的媒体输出）
- 也可在 Scenario JSON 中声明可选布尔字段 `"video"`、`"audio"`、`"evidence"`，CLI 参数优先。

需要视频录制时，安装 `ueagentdevkit[media]`，首次采集前关闭目标编辑器并运行 `ueagent setup --capture-project MyGame.uproject`，然后构建工程的 Editor target。

```powershell
ueagent scenario MyGame.uproject --profile Tools/UEAgent/playtest.json --no-record --no-evidence
ueagent scenario MyGame.uproject --profile Tools/UEAgent/playtest.json
```

```json
{
  "version": 1,
  "map": "/Game/Maps/Playtest",
  "seconds": 8,
  "min_fps": 12,
  "steps": [
    {"op": "down", "key": "W"},
    {"op": "wait", "seconds": 1},
    {"op": "up", "key": "W"},
    {"op": "sample", "label": "walk"}
  ],
  "assertions": [
    {"sample": "walk", "field": "displacement_cm", "op": "gte", "value": 100}
  ]
}
```

省略 `map` 时使用当前关卡。已有 PIE 会阻止运行，关卡有未保存修改时拒绝切图。运行结束后关闭本轮启动的 PIE。若编辑器由本次运行冷启动，结束后按其 PID 请求正常退出，30 秒未退出再强制结束，结果写入 `editor` 字段；运行前已经打开的编辑器始终保留。需要保留冷启动的编辑器时传 `--keep-editor`。等待玩家 Pawn 默认 45 秒，可用 `ready_timeout` 调整。

如果 UE 在冷启动时报告 Zen 数据路径无效，可用 `--local-ddc <现有可写目录>` 让本次启动使用文件系统缓存。它只影响本次启动。

`steps` 支持 `down`、`up`、`wait`、`sample` 和 `axis`。轴值使用 `value`：普通模拟键范围为 -1 到 1；`MouseX`、`MouseY`、`MouseWheelAxis` 为每帧原始计数，范围为 -1000 到 1000。可选 `hold_seconds`（0–60）在这段时间内逐帧重发该值后归零，并计入总时长，用于持续拖动鼠标视角。每个按下键须配对释放。断言支持 `eq`、`gte`、`lte`，默认读取 `after`，也可引用 `before` 或命名采样。可检查角色类 `actor_class`、坐标 `cm`、相对起点位移 `displacement_cm`、游戏时间 `seconds` 等。工程可以指定同目录内的 `probe` 脚本并通过 `--allow-project-probe` 授权执行。脚本在编辑器中运行，输出最后一行为 JSON 对象，其键带 `probe.` 前缀供断言使用。

`--allow-project-probe` 允许通过编辑器 `run_python` 执行受信任的项目 Python 代码。脚本具有编辑器的执行权限，能够修改运行时状态。该开关未提供只读沙箱。改状态的夹具放在隔离测试工程中，自动化输入、Probe 和夹具的输出均作为技术验证证据。

退出码 0 要求所有断言和录制均通过。运行目录包含 `gameplay.mp4`、`game.wav`、`events.jsonl`、`result.json`、原始帧与 `artifacts.json`。静音工程可显式设置 `allow_silence: true`，结果仍记录音频 RMS。

test 可填完整用例名或按点分段的组名。例如 MyGame.Flight 会匹配 MyGame.Flight.Landing。result.json 的 cases 保留每条匹配用例的名字、原始状态和判定，counts 按判定计数。没有匹配会返回 NOT_RUN，跳过、重复或未结束的用例会阻止通过。
