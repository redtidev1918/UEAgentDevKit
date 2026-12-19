# 工具副作用与验收契约

Windows 和 macOS 验证前先按[构建资源检查](../Guides/HYGIENE.md#build-resources)判断是否需要编译。上轮异常中断或用户报告整机冻结时，先只读排查，等待用户明确同意恢复。DevKit 确认编译进程树因资源压力停止后，会单独记录 `pressure_stopped`。该记录不要求解锁，也不能证明自动化用例运行过。

## 交付证据清单（可选） {#delivery-evidence}

**先约定本轮交付范围。** 在项目交接记录里写明交付物、固定候选（提交与产物标识）、必过项和明确不做的事。每轮只推进其中一项，按项目约定的判据作答。这份人工清单不改变命令、退出码或构建保护。

新发现默认记入后续。只有证据表明它让本轮已约定的必过项失败，才转入修复。扩大范围由用户明确决定。修复后另记新候选，保留原候选的失败证据。

| 每个问题记录什么 | 核对方法 |
| --- | --- |
| 判据与场景 | 写明平台、设备、关卡、输入、机位、参数、首次或重复运行。对照时列出唯一要改变的条件。 |
| 候选与范围 | 记录工程、提交和实际运行的产物标识。包要核对安装文件与候选的摘要，分包还要核对配套数据。相同提交不足以认定同包。 |
| 证据与出处 | 列出必需的证据类型、报告路径、文件摘要及观察结果。核对文件内容和来源。日志可解释纹理驻留，画面结论需要对应镜头和人工复核。 |
| 本轮交接 | 分开记录证据是否够用、项目验收结果、产物身份和下一步动作，附原因及证据路径。无法结案时写明缺什么、可复核的阻塞依据、解除条件和最小下一步。 |

**编译、Cook、装包或录制前**，先问「还缺哪条证据？这次操作的结果会怎样改变当前判定？」先查已有报告与片段，证据够用就复用，只补会改变结论的缺口。受阻时保留现场，不用无关重任务代替。

- **REUSE**　现有证据已回答这个问题。通过或失败都可以复用。
- **GAP**　候选明确，可以补齐缺失的证据。若已核对场景冷读和主地图，先用候选提交的 LFS 指针全集减去已验证路径、大小和 SHA-256 一致的远端回读项。只核对差集。若差集为空，可复用该次远端恢复结论。新时点的可下载性另验。
- **BLOCKED**　无法确认目标产物，或补证所需设备、权限等不可用。记录阻塞依据并停止相关动作。已有证据足够时，无需设备再次在线。

`evidence_status` 表示证据是否够用，`acceptance_status` 表示项目判定，`next_action` 只说明接下来做什么。未能判定时填 `PENDING`，已确认的 `FAIL` 即使另有阻塞也要保留。单项通过只覆盖该项，集成通过需要同一候选满足全部约定条件。

产物身份另看候选摘要或[严格核验](#strict-automation)的 `artifact`。例如原生用例 `raw_status=PASS`、`completeness.status=COMPLETE`，但 `artifact.status=UNVERIFIED`，严格结果仍是 `UNVERIFIED`。先核对原运行目录的身份凭据。编辑器模块身份不能证明手机上安装了哪个包。

| 脱敏示例，每行一个问题 | `evidence_status` | `acceptance_status` | `next_action` |
| --- | --- | --- | --- |
| [Rider](/Reference/delivery-rider.json) 同包、同设备、两组分别新启进程。默认组首次着陆未见对照组的持续模糊 | `REUSE` | `PASS` | `retain` |
| 若姿态连续性是必过项，人工复核同两段录像发现切换时轮廓仍跳变 | `REUSE` | `FAIL` | `fix` |
| [World](/Reference/delivery-world.json) 已冷读 163 个实例，26 项交付清单只有主地图回读可核对 | `GAP` | `PENDING` | `verify_missing_objects` |
| 同一候选的独立远端回读已逐项匹配全部 26 项 | `REUSE` | `PASS` | `retain` |
| 集成包缺安装摘要，无法确认与受测包一致 | `BLOCKED` | `PENDING` | `identify_candidate` |

**同一 APK 的两段录像。** 若本轮只验首次着陆的贴图模糊，该项可结案，无需重新装包或录制。姿态跳变保留 `FAIL` 并记入后续。轮到修复时，直接用原片定位切换帧。

**地图的远端回读。** 按路径、字节数和 SHA-256 比较 `pointers` 与 `main_map_only.readbacks`，主地图字节已核对，差集正好是 `missing_paths` 的 25 项。当时只需查这 25 项，无需重导或重编。若复核的是后续 `completed_review` 已确认的同一次交付，26 项均匹配，无需再拉取。两次记录分开保留。哈希和冷读都不能证明飞行碰撞。若碰撞另列为必过项，先找同一候选、同一路线的碰撞记录，缺失时只补该段验证。

仅当缺项确实需要构建时，按[资源指南](../Guides/HYGIENE.md#build-resources)核对 `ueagent resources status` 和 `ueagent resources plan`。资源计划描述能否安全构建。复用判断不授权开跑，不自动判画面、调度或合并。每轮交付可评审的提交或有证据的阻塞结论，再处理下一个独立问题。

## 双编辑器目标隔离

按[复验步骤](../Guides/MCP.md#win64-ue-59-隔离预览)保留两端的工程绝对路径、引擎程序、PID、监听地址、蓝图父类及退出码。对比调用前后的监听归属。正例须记录指定资产的图引用，并证明连接记录能捕获目标端口。负例同时检查 `probe.py` 子进程、socket 和 Windows asyncio IOCP 连接记录，排除握手、资产调用和其他端口回退。最后用 5.8 编辑器视口读回确认对照服务仍可用。

[实机记录](../Reference/WINDOWS_RUNTIME_REGRESSION.md)与 Python 回归分开归档。复验普通 5.9 路由时保留干净 TestHost、无预览参数的读图结果、安装前后的插件清单及 5.8.4 对照。

macOS 可用 `ueagent uap-lab --engine ENGINE --video --standalone-trace` 在 SSD 宿主运行固定版本 UnrealAgentPlayer。保留渲染 PIE 的结果与视频，并单独保留独立 NullRHI 追踪和日志。网络 PIE 要分别核对 Listen Server、Client 和各自 Pawn，并确认会话结束。

## 工作模式（默认 Development）

| 模式 | 适用场景 | 执行范围与停止条件 |
| --- | --- | --- |
| **Development（默认）** | 日常功能开发与常规修复 | 仅做必要增量构建（由 UBT 核对依赖）、定向 Automation、快速 PIE（`ueagent scenario --no-record --no-evidence`，复用 `--endpoint`）。目标检查通过即停止。 |
| **Diagnosis** | 复现或定位具体异常 | 仅在问题需要时开启录屏、音轨、`media compare`、`media check-frames`、骨骼轨迹或 Unreal Insights。定位或修复根因后停止。 |
| **Release** | 里程碑交付 | 集中做全量回归、有声录像、Shipping 打包、完整证据包与 Git/LFS 审计。不作为每次小改动的默认动作。 |

- 命令行默认输出简洁摘要，详细日志与诊断文件保存在运行目录按需读取（需要完整 JSON 时传 `--verbose`）。
- 自动化通过、录像生成、进程存活、打包成功各自只说明对应检查通过，真实玩法验收由人工试玩单独判定。

数值和逻辑验证默认用 `ueagent run --native`（NullRHI）在后台运行。Windows 资源允许且实例独立、归属明确时，可与前台 PIE 并行，大编译错开。同一游戏优先复用同版本的现有独立检出，否则串行。macOS 遵循隔离运行的编辑器关闭要求。

构建前若仅发生卷锁冲突，先核对上述条件，等锁释放后重试并记录结果。其他卷预留错误单独排查。编译中的资源停机遵守[单次重试条件](../Guides/HYGIENE.md#build-resources)。带 `--expect-tests` 的冷构建中途停止后，即使开启 `--retry-on-pressure`，DevKit 也不会自动重试。

## 验收指定用例与实际加载的模块 {#strict-automation}

假设本次需要验证起飞和着陆。若报告中只有起飞通过，按组名检查仍可能得到 `PASS`。在运行前把两项完整名称写进 UTF-8 文件 `expected.json`，用自己工程的真实用例替换示例。

```json
["MyGame.Flight.Launch", "MyGame.Flight.Land"]
```

按[资源检查](../Guides/HYGIENE.md#build-resources)确认允许构建后，在 Windows 或 macOS 用已有的原生 Editor Automation 入口运行。第二条命令里的两处 `RUN` 都要换成第一条打印的同一个运行目录。

```sh
ueagent run --native --project MyGame.uproject --test MyGame.Flight --expect-tests expected.json
ueagent check-report RUN/Automation/index.json --test MyGame.Flight --expect-tests expected.json --evidence RUN
```

清单必须是非空 JSON 数组。每个名称唯一，大小写与 `fullTestPath` 一致，属于 `--test` 指定的组或等于该选择器。不要用通配符或根据结果反推必跑项。`--evidence` 仅用于带清单的离线复核。保留整个运行目录和清单，单独的报告不能证明模块身份。

| 查看字段 | 如何判断 |
| --- | --- |
| `raw_status`、`cases`、`failures` | 先查原始结果和失败详情。失败用例已经结束，但最终仍为 `FAIL`。 |
| `completeness` | 每项都恰好出现一次且已成功或失败才为 `COMPLETE`。检查 `missing`、`duplicates`、`skipped`、`unfinished`。部分缺项为 `INCOMPLETE`，所有必跑项都缺失时检查 `NOT_RUN`。 |
| `artifact` | `VERIFIED` 表示构建输入、产物和本轮编辑器实载模块可以相互核对。能证明有冲突时为 `STALE`。缺少可信记录或无法观察加载时为 `UNVERIFIED`。 |
| `status` | 严格模式只有完整、原始通过、身份已核实且运行正常才能通过。实际失败优先，其他问题仍保留在各字段中。 |

核验范围是 Windows 和 Mac 原生编辑器进程及工程描述中声明的模块。构建前没有该工程的编译产物且本轮确实编译并链接，或已有相同输入和产物的有效记录，才有依据关联二者。两种情况都要观察实际加载。Git 提交号、文件时间或 UBT 返回成功都无法单独建立这种关联。新选项沿用已有构建流程，不会为了补证据再编译一次。遇到来源不明的缓存，保留现场，不要自动清理或重试。

运行目录下的 `artifact-input.json`、`artifact-build.json` 和 `artifact.json` 分别记录构建前、构建后及编辑器运行时的证据。离线核验会重读原路径的输入和模块。移动报告、替换文件或切换工作树后，旧报告可能无法再证明当前构建。没有工程原生模块的纯内容项目仍可使用普通检查。

这里检查的是 Editor Automation / NullRHI。第三方插件、游戏包、画面和实际多人游玩仍需相应的独立验证。

## 规模评估与覆盖错位检查

在给项目定性、规划演示分镜或编写对外说明前，先按源码目录做一次**系统普查**，不要把已有摘要或叙事文档当成项目全貌：

1. **先盘源码再下结论**：遍历 `Source/`、插件、`Config/`、`Content/`、测试与工具脚本，统计文件数、代码规模、已实现系统清单与第三方资产边界，再决定项目定位与展示重点。
2. **证据边界与系统规模分开**：证据边界（「实机验证到了哪一步」）必须收紧，不能把自动化或单机回放夸大成跨端实玩；系统规模（「真实实现了哪些模块」）应如实盘点，避免因为收紧措辞而连带低估工程体量。
3. **清单对照防覆盖错位**：维护一份系统全清单，对照对外说明、演示内容、验证记录与用户入口，定期筛查三类错位：① 对外写了但缺少可追溯依据或复现步骤；② 真实成规模的系统在说明、演示、测试中全缺；③ 代码存在但 UI/菜单入口不可达——**不可达代码不等同于缺陷**，判定前必须先查项目设计决策记录，在清单中明确区分为「真实可达」「已取消残留」「未实现」三类；属主动精简/取消的残留逻辑不得擅自恢复入口，也不得写入对外说明或演示分镜。
4. **优先选成熟工具**。按所需证据比较现有工具。玩家录制用 OBS。技术验证先查原生采集或离线渲染能否满足要求，再考虑自研。[采集方法](../Guides/OFFSCREEN_CAPTURE.md)

| 操作 | 副作用与验收 |
| --- | --- |
| `doctor`、`check-report` | 读取本机和证据。核对 JSON 以及退出码 |
| `run --native` | 按 UBT 增量检查结果构建、启动 Editor 和写日志。核对工程、匹配的用例、新报告和编辑器退出状态 |
| `hygiene audit` | 读取工程并生成报告。指出扫描错误 |
| `hygiene release`、关联修复向导 | 可删除文件或修改系统设置。先确认用户授权和恢复条件 |

把失败现场和未测项与实际通过项分开。对可见行为，明确输入并复用固定场景验证。MCP 报告若只表示端点可读，应先核实项目与 PID 再判断其工具输出。

## 复现蓝图修改前后的行为 {#reproduce-blueprint}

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

技术验证可用 [Scenario](../Reference/PROJECT_PROFILE.md#scenario) 同时运行自动化输入、断言与录制。两段成片可用 `ueagent media compare before.mp4 after.mp4 --start 0 --end 4 --interval 0.5 --run .` 导出并排画面和对应时间。

使用 `ueagent media check-frames frames.csv` 检查视口采集的引擎帧是否连续，并查看采集时钟的相邻帧间隔。最小 CSV 使用 `time,engine_frame` 表头及 `0,100`、`0.017,101` 两行。固定步长回放使用 `ueagent media check-frames events.jsonl --first 120 --last 179 --fixed-fps 60`。JSONL 采样包含 `type: "sample"`、`frame`、`engine_frame` 和 `game_delta_s`，范围包含首尾。缺帧、重帧与步长不符会报错。另行检查视频解码与声音，并分别报告采集时钟、模拟步长与实际呈现间隔。

将专用测试工程放在 `UEAGENT_ARTIFACTS/Labs` 下，运行 `ueagent verify-animation <工程.uproject>`。该命令在副本中生成引擎教程动画夹具，记录 Layered Blend、状态机和 Montage 的 PIE 采样到 `calls.jsonl` 和 `result.json`。

## 从源数据排查动画

1. 用 Git 历史、生成清单和导入参数定位受影响的批次。记录源片段、目标包、骨架、生成器版本与配方。核对姿态更新 API 的返回值是否传到下一步，例如 Unreal Python 的 `set_bone_pose` 返回更新后的姿态。
2. 在同一关键帧或归一化相位比较源曲线的正向运动学、重定向后的预期姿态、`AnimSequence` 原始轨道和压缩求值。核对关键骨骼的平移与旋转、参考姿态、Additive 基准和根运动。静止轨道也要核对绝对姿势。
3. 只重生确认损坏的目标。重启编辑器并从磁盘回读，检查实际求值。烘焙回归至少覆盖一条应有运动的片段和一个合法静态姿态。源轨道和求值核对通过后，再检查 AnimGraph、Montage、IK 与运行时位移。
4. 用相同输入和机位复核可见行为。步法要一起看双脚的抬脚、着地与承重，以及骨盆、躯干、头部和双手。世界空间脚趾轨迹和地面距离能定位疑似滑步，承重判断需要结合整段动作。把结论、版本、采样帧号和复现输入写入记录，只保留能说明画面差异的证据。

## 四级验收

| 等级 | 通过条件 |
| --- | --- |
| Automation PASS | 指定构建中的自动化测试、断言和预期结果全部通过。 |
| Capture PASS | 录制完整解码，游戏声、音画同步、时长和帧率符合交付要求，采集日志和 SHA-256 与原始文件对应。 |
| Player Path PASS | 玩家在指定构建中通过实际菜单、正常输入和可用视角权限完成目标操作。 |
| Showcase PASS | 前三项均通过，且 OBS 完整版符合[一镜到底与交付要求](../Guides/MEDIA.md)。 |

分别记录结果。完整解码及音画检查说明采集质量，自动化通过说明指定条件下断言成立，玩家操作完成说明游戏入口可达。公开玩家演示须具备这三项证据。

Scenario、Probe 和夹具的结果属于技术验证。只在受信任的测试环境中执行项目 Probe，改状态的夹具放在隔离测试工程中。[Scenario 执行与权限](../Reference/PROJECT_PROFILE.md#scenario)
