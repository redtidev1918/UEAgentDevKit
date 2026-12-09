# 工具副作用与验收契约

macOS 可用 `ueagent uap-lab --engine ENGINE --video --standalone-trace` 在 SSD 宿主运行固定版本 UnrealAgentPlayer。保留渲染 PIE 的结果与视频，并单独保留独立 NullRHI 追踪和日志。网络 PIE 要分别核对 Listen Server、Client 和各自 Pawn，并确认会话结束。

## 工作模式（默认 Development）

| 模式 | 适用场景 | 执行范围与停止条件 |
| --- | --- | --- |
| **Development（默认）** | 日常功能开发与常规修复 | 仅做必要增量构建（由 UBT 核对依赖）、定向 Automation、快速 PIE（`ueagent scenario --no-record --no-evidence`，复用 `--endpoint`）。目标检查通过即停止。 |
| **Diagnosis** | 复现或定位具体异常 | 仅在问题需要时开启录屏、音轨、`media compare`、`media check-frames`、骨骼轨迹或 Unreal Insights。定位或修复根因后停止。 |
| **Release** | 里程碑交付 | 集中做全量回归、有声录像、Shipping 打包、完整证据包与 Git/LFS 审计。不作为每次小改动的默认动作。 |

- 同一代码和资产版本下，直接复用已有的构建、测试与 Editor 连接结果，复用时标明版本（如 `git_sha`）和输入依据。
- 命令行默认输出简洁摘要，详细日志与诊断文件保存在运行目录按需读取（需要完整 JSON 时传 `--verbose`）。
- 自动化通过、录像生成、进程存活、打包成功各自只说明对应检查通过，真实玩法验收由人工试玩单独判定。

## 规模评估与覆盖错位检查

在给项目定性、规划演示分镜或编写对外说明前，先按源码目录做一次**系统普查**，不要把已有摘要或叙事文档当成项目全貌：

1. **先盘源码再下结论**：遍历 `Source/`、插件、`Config/`、`Content/`、测试与工具脚本，统计文件数、代码规模、已实现系统清单与第三方资产边界，再决定项目定位与展示重点。
2. **证据边界与系统规模分开**：证据边界（「实机验证到了哪一步」）必须收紧，不能把自动化或单机回放夸大成跨端实玩；系统规模（「真实实现了哪些模块」）应如实盘点，避免因为收紧措辞而连带低估工程体量。
3. **清单对照防覆盖错位**：维护一份系统全清单，对照对外说明、演示内容、验证记录与用户入口，定期筛查三类错位：① 对外写了但缺少可追溯依据或复现步骤；② 真实成规模的系统在说明、演示、测试中全缺；③ 代码存在但 UI/菜单入口不可达——**不可达代码不等同于缺陷**，判定前必须先查项目设计决策记录，在清单中明确区分为「真实可达」「已取消残留」「未实现」三类；属主动精简/取消的残留逻辑不得擅自恢复入口，也不得写入对外说明或演示分镜。
4. **成熟方案优先（选型纪律）**：动手自研工具或采集管线前，先列出成熟的官方功能或开源工具（如录制场景优先 OBS Studio + obs-websocket 或 UE Movie Render Queue），逐项说明为什么当前环境不可用或不适用，再考虑自研方案；严禁跳过选型直接把未压缩帧流直写磁盘。

| 操作 | 副作用与验收 |
| --- | --- |
| `doctor`、`check-report` | 读取本机和证据。核对 JSON 以及退出码 |
| `run --native` | 按 UBT 增量检查结果构建、启动 Editor 和写日志。要求正确工程、用例名、新报告、正常退出 |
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

## 从源数据排查动画

1. 用 Git 历史、生成清单和导入参数定位受影响的批次。记录源片段、目标包、骨架、生成器版本与配方。核对姿态更新 API 的返回值是否传到下一步，例如 Unreal Python 的 `set_bone_pose` 返回更新后的姿态。
2. 在同一关键帧或归一化相位比较源曲线的正向运动学、重定向后的预期姿态、`AnimSequence` 原始轨道和压缩求值。核对关键骨骼的平移与旋转、参考姿态、Additive 基准和根运动。静止轨道也要核对绝对姿势。
3. 只重生确认损坏的目标。重启编辑器并从磁盘回读，检查实际求值。烘焙回归至少覆盖一条应有运动的片段和一个合法静态姿态。源轨道和求值核对通过后，再检查 AnimGraph、Montage、IK 与运行时位移。
4. 用相同输入和机位复核可见行为。步法要一起看双脚的抬脚、着地与承重，以及骨盆、躯干、头部和双手。世界空间脚趾轨迹和地面距离能定位疑似滑步，承重判断需要结合整段动作。把结论、版本、采样帧号和复现输入写入记录，只保留能说明画面差异的证据。

## 玩家路径与证据分类纪律（2026-12-09）

先判断任务性质：技术验证还是公开玩家演示，再选工具。
- OBS 连续录制（NVENC、30 fps、带声、15 秒预检、一次启停、留原始文件/日志/SHA-256）：公开玩家演示首选，正常启动→真实菜单→正常输入→结算→退出。
- 固定步长离屏逐帧导出：技术验证/诊断证据，只证明画面与模拟结果，不证明实时帧率，禁止称实时 30 fps。
- FFrameGrabber 实时视口读回：技术采集手段（PIE/UMG 读回/诊断），不是玩家演示默认方案，禁止写成通用连续展示推荐。
- UE Automation/Scenario：自动化测试，证据标明性质，不能自动升级为玩家演示。
玩家路径：演示中每个动作须正常玩家可完成。禁止直接调用游戏函数改状态、Editor Python/Provider 改运行时、SetTouchLooking/AddTouchLookDelta 制造操作、脚本切无权摄像机、瞬移、改进度/资源/结果、绕过菜单、多场次拼接。无法玩家路径展示的镜头删除或标注技术演示。
预检：逐镜头核对入口、按键、菜单真实存在、默认视角可完成、摄像机权限、是否需内部函数、能否同一次 OBS 完成；15 秒样本由操作者在可见窗口执行正常操作，脚本只控录制。
FFmpeg 拼接仅普通混剪/对比/诊断/精华；一镜到底完整版禁拼接/替换/隐藏跳转，只许等待加速标注、字幕、封面；精华版只能从已验收完整版提取连续区间。
Probe/Fixture：Probe 是测试/观测辅助不等于玩家输入，--allow-project-probe 非只读保证；Fixture 改状态仅隔离测试；不得制造演示操作结果。
验收分级：Automation PASS ≠ Capture PASS ≠ Player Path PASS ≠ Showcase PASS。
选型纪律：先成熟方案（官方/原生/开源）后自研，自研须明确理由。
