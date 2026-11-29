# 工程配置与环境变量

`doctor` 和 `run` 的工程配置接受必填的 `project`，以及可选的 `engine` 和 `automation`。后者只接受 `target` 与 `test`。路径相对配置文件解析，CLI 参数优先。未知键或空字符串会报错。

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
| `UEAGENT_RESERVE_GIB` | 最低保留空间阈值，默认 2 GiB |
| `UEAGENT_TARGET_GIB` | 目标余量，用于预检提醒 |

用 [CLI 参考](/Reference/CLI.md) 和 [Profile 源码](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/project_profile.py) 核对字段。

## 试玩 Scenario {#scenario}

Scenario 需要 UEAgentDevKit 0.4.0 或更新版本。在 Windows 上安装 `ueagentdevkit[media]`。首次在工程中采集时，关闭目标编辑器并运行 `ueagent setup --capture-project MyGame.uproject`，然后构建工程的 Editor target。每次试玩只需一条命令，DevKit 会连接 Monolith、启动渲染 PIE、执行输入、核对断言并收集录像。

```powershell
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

省略 `map` 时使用当前关卡。已有 PIE 会阻止运行，关卡有未保存修改时拒绝切图。运行结束后关闭本轮启动的 PIE，编辑器保留打开。等待玩家 Pawn 默认 45 秒，可用 `ready_timeout` 调整。

如果 UE 在冷启动时报告 Zen 数据路径无效，可用 `--local-ddc <现有可写目录>` 让本次启动使用文件系统缓存。它只影响本次启动。

`steps` 支持 `down`、`up`、`wait`、`sample` 和 `axis`。轴值使用 `value`，范围为 -1 到 1。每个按下键须配对释放。断言支持 `eq`、`gte`、`lte`，默认读取 `after`，也可引用 `before` 或命名采样。可检查角色类 `actor_class`、坐标 `cm`、相对起点位移 `displacement_cm`、游戏时间 `seconds` 等。工程可以指定同目录内的 `probe` 脚本并通过 `--allow-project-probe` 授权执行。脚本在编辑器中运行，输出最后一行为 JSON 对象，其键带 `probe.` 前缀供断言使用。

退出码 0 要求所有断言和录制均通过。运行目录包含 `gameplay.mp4`、`game.wav`、`events.jsonl`、`result.json`、原始帧与 `artifacts.json`。静音工程可显式设置 `allow_silence: true`，结果仍记录音频 RMS。
