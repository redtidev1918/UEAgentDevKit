# 工具副作用与验收契约

## 工作模式（默认 Development）

| 模式 | 适用场景 | 执行范围与停止条件 |
| --- | --- | --- |
| **Development（默认）** | 日常功能开发与常规修复 | 仅做必要增量构建（源码未变用 `--skip-build`）、定向 Automation、快速 PIE（`ueagent scenario --no-record --no-evidence`，复用 `--endpoint`）。目标检查通过即停止。 |
| **Diagnosis** | 复现或定位具体异常 | 仅在问题需要时开启录屏、音轨、`media compare`、`media check-frames`、骨骼轨迹或 Unreal Insights。定位或修复根因后停止。 |
| **Release** | 里程碑交付 | 集中做全量回归、有声录像、Shipping 打包、完整证据包与 Git/LFS 审计。不作为每次小改动的默认动作。 |

- 同一代码和资产版本下，直接复用已有的构建、测试与 Editor 连接结果，复用时标明版本（如 `git_sha`）和输入依据。
- 命令行默认输出简洁摘要，详细日志与诊断文件保存在运行目录按需读取（需要完整 JSON 时传 `--verbose`）。
- 自动化通过、录像生成、进程存活、打包成功各自只说明对应检查通过，真实玩法验收由人工试玩单独判定。

| 操作 | 副作用与验收 |
| --- | --- |
| `doctor`、`check-report` | 读取本机和证据。核对 JSON 以及退出码 |
| `run --native` | 可构建（可用 `--skip-build` 跳过重复编译）、启动 Editor 和写日志。要求正确工程、用例名、新报告、正常退出 |
| `hygiene audit` | 读取工程并生成报告。指出扫描错误 |
| `hygiene release`、关联修复向导 | 可删除文件或修改系统设置。先确认用户授权和恢复条件 |

把失败现场和未测项与实际通过项分开。对可见行为，明确输入并复用固定场景验证。MCP 报告若只表示端点可读，应先核实项目与 PID 再判断其工具输出。

## 复现蓝图修改前后的行为

在安装了 Monolith 的 UE 5.8.4 环境中，`ueagent pie-lab --monolith "插件目录\Monolith.uplugin" --movement-fixture` 会创建一次性实验工程，并输出其路径。以下命令中的 `$project` 为这个文件的绝对路径。

```powershell
ueagent pie --project $project --fixture-bindings off
ueagent pie --project $project --fixture-bindings on
ueagent compare "第一次输出的运行目录" "第二次输出的运行目录"
```

两次运行会分别编译并保存测试 Pawn，注入相同的 W 键并采样世界坐标。第一次应得到位移 0 和 FAIL，第二次应超过 5 cm 并得到 PASS。查看 `events.jsonl`、`capture.json` 与 `frames` 可对照按键、时间和画面。自己的游戏把地图及输入保存在场景 JSON 中，以 `--profile` 指定；`--fixture-bindings` 仅用于生成的实验工程。

## 采集画面与声音

- 测试宿主可运行 `ueagent uap-lab --audio --standalone-trace`。需要可用的 C++ 工具链、Git 和 media 依赖，首次会获取并编译固定版本的 UnrealAgentPlayer。
- 在自己的项目使用 `ueagent setup --capture-project MyGame.uproject` 安装公开的采集模块，构建 Editor target 后启动有声 PIE。使用 `ueagent record MyGame.uproject --seconds 10` 采集当前玩法视口与主混音。此入口使用 Monolith 的编辑器脚本接口。检查 MP4、WAV、`capture.json` 中的游戏时间与墙钟时间，再结合游戏自己的业务断言。
- 已配好 OBS 场景时，可用 `ueagent media record --scene "场景名" --seconds 10 --run "已有运行目录"`。OBS 应位于这个场景且空闲，音源由场景配置决定。用 `ueagent media extract 视频文件 --seconds 1 --audio --run 运行目录` 取回指定时间的帧和音轨。

若 WAV 全为静音，先确认场景有音源，并打开编辑器的后台音频。若画面每秒仅几帧，关闭编辑器的后台 CPU 限速。用 `--min-fps 20` 可让录制在实际采集帧率不足时返回 FAIL。结果中的 `source_fps` 是视口采集率，`max_frame_gap` 是相邻帧的最大秒数；成片编码率为 30 fps。

用 [Scenario](../Reference/PROJECT_PROFILE.md#scenario) 一次执行试玩和录制。两段成片可用 `ueagent media compare before.mp4 after.mp4 --start 0 --end 4 --interval 0.5 --run .` 导出并排画面和对应时间。

使用 `ueagent media check-frames frames.csv` 检查视口采集的引擎帧是否连续，并查看采集时钟的相邻帧间隔。最小 CSV 使用 `time,engine_frame` 表头及 `0,100`、`0.017,101` 两行。固定步长回放使用 `ueagent media check-frames events.jsonl --first 120 --last 179 --fixed-fps 60`。JSONL 采样包含 `type: "sample"`、`frame`、`engine_frame` 和 `game_delta_s`，范围包含首尾。缺帧、重帧与步长不符会报错。另行检查视频解码与声音，并分别报告采集时钟、模拟步长与实际呈现间隔。

将专用测试工程放在 `UEAGENT_ARTIFACTS/Labs` 下，运行 `ueagent verify-animation <工程.uproject>`。该命令在副本中生成引擎教程动画夹具，记录 Layered Blend、状态机和 Montage 的 PIE 采样到 `calls.jsonl` 和 `result.json`。
