# 历史实机验收

各节保留当时的验证范围与日期。选择当前入口请查阅[当前能力矩阵](COMPATIBILITY.md)。

## 2026-12-12 · 外部 UE-MCP 修改现有 AnimGraph {#upstream-animgraph}

Win64 UE 5.9.0（Build ID 61469031），UE-MCP CLI 和桥接均为 1.4.16，Node.js 26.14.0。本地 MCP 客户端通过 stdio 直接调用上游，在备份后的 C++ 工程副本上操作。[复现步骤](../Guides/MCP.md#upstream-animgraph)

| 阶段 | 实测结果 |
| --- | --- |
| 连接 | 首次与重启后均核对工程路径、实例标识、编辑器进程和回环监听。端口复用，进程与实例已更换。 |
| 读取 | 现有 AnimGraph 共 45 个节点。确认 Rotate Root Bone 的 Yaw 输入来源及两条姿势连线。 |
| 写入 | 断开这一条 Yaw 输入，将默认值改为 25°。两条姿势连线保留。 |
| 编译保存 | 蓝图编译零错误、零警告。单资产保存后脏标记已清除。 |
| 重启读回 | 45 个节点的 GUID 集合一致，目标节点仅剩两条预期连线，Yaw 为 25°。 |
| PIE | 离屏 PIE 中目标角色的组件空间根骨骼偏航从 0° 变为 25°，重复采样一致。对照角色保持 0°。 |

同一副本随后使用 DevKit `0cd7310` 运行一条现有的原生动画测试。纯二进制安装在 UBT 阶段因缺少 `UE_MCP_BridgeStatus` 模块定义退出 1。用同版本 `--install both` 补齐源码，副本关闭自适应 Unity 构建后复跑。

- `run --native` 构建成功，Editor Automation（NullRHI）报告 1 项成功，退出 0。该测试检查姿势与镜头隔离，25° 的变化另由 PIE 验证。
- 对同一份报告执行 `check-report`，实际测试名得到 `PASS`（0），未运行的子测试名得到 `NOT_RUN`（1）。核验时仍需选对本轮报告。

这是诊断用偏移量。没有手工改图。首次关闭编辑器被拒，确认独占会话后重试成功。未验证新增连线、其他节点类型、画面观感、双开隔离或独立 Codex 会话。

## 实机验收

交接使用六种状态：已调研、仅 Skill 指导、已安装、接口可用、真实 UE 工程验证通过、正式交付。正式交付需注明发布版本与安装验证结果。

| 范围 | 本轮实证 |
| --- | --- |
| 外部窗口 | OBS 33.0.3 Game Capture 已在打包 Development 游戏录下 5 秒 960×540 的 D3D12 画面。CLI 核对标题和窗口身份，等待封装完成，解码并计算哈希。另一个 Shipping 进程拒绝 Game Capture，该宿主的显式 WGC 没有返回画面。 |
| PresentMon | 已安装。当前账号无法创建 ETW 会话。由操作者授予 Performance Log Users 成员资格，重新登录后对指定 PID 复验。实际呈现帧间隔未知。 |
| 实时性能 A/B | 相同对局、配置和输入，取模拟帧 158–415。相邻引擎帧的采样墙钟间隔中位数/P95 分别是 28.48/35.15 和 28.68/43.75 ms。游戏时间步中位数为 28.38 和 28.90 ms，GPU 查询中位数为 3.25 和 3.07 ms。Insights 无界面导出整段进程的 1,297 和 1,264 次 GameThread Tick，中位数为 16.70 和 20.91 ms。两轮后台负载有变化。 |
| D3D12 抓帧 | UE 原生插件抓到实际游玩帧。场景分辨率设为 50% 时，RenderDoc 1.47 读出 16 次 480×270 和一次 960×540 视口设置。960×540 缩略图里地面细节模糊、HUD 清晰。受控复现表明较低的场景分辨率是原因之一。 |
| 原生多人测试 | 打包 Development 的 BootTest 通过。原生监听服务器节点启动三个进程。游戏自有探针观测到两个独立所有者移动、权威采样与远端位移后才发出退出信号。项目断言与 Gauntlet 退出码均通过。 |
| C++ 语义 | 复杂 Gameplay 类的 Tick 跨文件定义、63 个引用和引擎基类可定位，StaticClass 定位至引擎宏，UHT 生成的调用包装函数也能跳转到游戏的 C++ 实现。clangd 报诊断的同时，真实编辑器目标完成全部 160 项 UBT 构建动作。 |
| 发布输入检查 | Gitleaks 8.30.1 扫描该次公开 main 可达的 59 个提交，报告零发现。 |


## 首轮扩展记录 · 2026-12-04

Windows x64，UE 5.8.4。以下均为可选工作流。安装、调用和停止条件见[运行诊断](../Guides/DIAGNOSTICS.md)，许可证见[第三方说明](https://github.com/redtidev1918/UEAgentDevKit/blob/main/THIRD_PARTY.md)。

| 实现来源与入口 | 现场验收与边界 |
| --- | --- |
| UE 的 UBT/UHT、LLVM clangd | 游戏编辑器目标编译数据库有 702 条命令。clangd 19.1.5 在模块入口建 AST，0 项错误。另一工具链检查游戏模式时出现内建函数冲突和重构自检错误。 |
| UE Insights，命令行 Trace 与 CSV 导出 | 同一 D3D12 回放导出 8,274 条计时器统计；这次固定步长录制不衡量玩家帧率。 |
| 项目联机用例、UE 网络模拟 | 专用服务端进程和两个客户端，75 ms 延迟、2% 丢包，检查权威、远端位置、更正和离开。使用编辑器二进制和 NullRHI。Gauntlet、打包版重连另需验收。 |
| 项目打包版 Listen Server 用例 | Development 包运行一个主机和两个 D3D12 客户端。两路实际采样 110 与 105 帧，重叠 9.824 秒。两路游戏主混音均有声；完整并排片和按客户端 2 音频对齐的 6.79 秒成片均通过解码。 |
| Editor Python、Asset Registry | 枚举到 54 个游戏骨骼网格，从一个实际载入的网格读回骨架引用和材质槽。 |
| DevKit media、FFmpeg/FFprobe | 两次实机视口回放各 60 张，20 帧/秒导出。标签与时间叠加、裁剪、拼接、解码、缩略图及哈希均实测。两次回放共用输入和起始模拟帧。 |
| Win32 与 FFmpeg gfxcapture | 打包游戏精确 EXE、PID、HWND 枚举成功。Windows 拒绝采集（0x80070005）。此入口为实验性；禁止改为截取屏幕坐标。 |
| restic 0.20.0 | 测试输入经本地快照、全量读取检查及异目录恢复，SHA-256 一致。远端后端须另测。 |
| PresentMon、RenderDoc | PresentMon 1.8 在 ETW 权限检查处停止；RenderDoc 为按需人工诊断指南。 |

开发工作流 Skill 是 Markdown，可随 CLI 安装。Learning First、本地文档站和多人开发规则由项目按需启用。Node.js、VitePress 和多人模式均不是 Skill 的安装或运行依赖。 [安装与升级](../Agent/GETTING_STARTED.md)

| 环境 | 已验证 |
| --- | --- |
| 单台 Windows x64，UE 5.8.4，Python 3.14.7 | 四个工程的指定原生 Automation 用例 |
| GitHub Windows runner，Python 3.11 | Python 检查与 wheel/sdist，无 UE |

## Niagara · Windows x64 / UE 5.8.4

Epic 原生端点已验证 PID 匹配、系统与发射器读回、基于模板创建系统、发射器增删、模块输入和 User Parameter 绑定、Sprite Renderer 修改。隔离工程的 Spawn Count 由 20 改为 47，编译并保存后重启，读回仍为 47。对于不存在的资产，CLI 保留已匹配的端点，并报告 `asset-read`，不会判定 Niagara 可用。 [操作练习](../Guides/MCP.md#niagara-原生编辑练习)

## v0.3.0 功能对齐验收

公开 DevKit 和公开 unreal-editor-mcp 维护通用实现。下游负责自己的场景、输入、断言和资产。ReleaseGraph 的构建及 PyPI 修复流程检查同一份[逐项实测记录](/Reference/parity-evidence.json)。仍有待验项时，候选版本不能发布。

[本轮运行数据](/Reference/parity-run.json)包含提供方返回的编译状态、重启后的图连线、相同输入的位移、实际帧率、录音参数和独立运行轨迹大小。公开录像用测试工程生成。

对照基线为公开 DevKit `6324207`、私有 DevKit `11cdec1`、公开 MCP `2e46a5d` 和私有 MCP `b5af5fb`。私有 DevKit 当时实际固定的 MCP 为 `9aa6d3e`。私有 MCP 后续仅改 README。公开 MCP 保留路由、握手、登记、激活和测试，删去了本机案例路径与证据文件。

| 功能 | 私有实现及历史证据 | 公开对应实现 | 本轮运行与差距 |
| --- | --- | --- | --- |
| 初始化、拖入工程 | Setup.ps1 固定私有子模块，Connect-UE.cmd/ps1 选择工程 | 安装包包含 Connect-UE.cmd、setup、connect 和公开 MIT 路由 | 已隔离安装 wheel，验证启动器接收工程路径、Windows 选择框选定工程、独立 Codex 配置。干净 Windows 环境待验 |
| MCP 管理 | connect_editor.py、MCP 的 discover、routing、launch_editor、enable_plugins、register_client；M2/reconnect | Tools/connect_editor.py 和 Tools/provider；商业插件在用户本机加载 | 实际启动 ParityLab 并读取四个提供方；对已占用且进程身份不明确的端点拒绝冷启动 |
| 普通蓝图 | Nwiro 图读回、私有 5.4 PinWright BPIR 实验 | Nwiro 读取探针，提供方公开工具协议，Monolith 图写入 | 5.8.4 新建 Actor 蓝图、加入事件与函数调用、连线、编译、保存和重新读取执行边。5.4.4 启用 PinWright、冷启动、新建蓝图并读回含四个入口的 BPIR |
| 动画图与资产 | Monolith AnimGraph、PinWright AGIR，历史记录区分结构和运行时采样 | 按引擎版本选择 provider；读取 AnimGraph 节点和连接 | 实测状态机入口、Blend Space 轴修改、Slot 输入与输出接线、编译、保存和读回。运行时蒙太奇及骨骼姿势未由该实验验证 |
| UMG、Agent 客户端 | umg_readback.py 原探针列出普通资产；历史桌面重连记录 | setup --umg-plugin 按供应商锁文件装 stdio 前端，connect --widget 按工程和 PID 核对控件树 | Codex 桌面实际编辑公开实验工程；读回真实游戏的 Border 与子控件。三个 HTTP 登记结果单独记录 |
| 编译与 Automation | ueagent.py、TestHost/Source、report.py，UAP/build.log | run、run --native、check-report、TestHost 源码 | BlankBlueprint 指定用例通过；同期 IronVolley 构建与 Automation 报告可核对 |
| 自动试玩与对比 | pie_behavior.py、MovementFixture.py、compare_behavior.py，M2/bindings-off、bindings-on | pie-lab、pie、compare；按 profile 注入按键、轴、等待、标记 | 同一输入，修改默认绑定前后 0 → 1600 cm，分别得到有效 FAIL 和 PASS |
| Standalone 与开放玩家插件 | uap_lab.py、固定 UAP 修订、UAPSmoke.py、UAP/final-run 和 standalone.utrace | uap-lab --standalone-trace；插件按固定提交单独获取并保留许可证 | 编译、独立运行、轨迹和退出状态见实测记录 |
| 截图、音画与录像 | RingPlayFrames.cpp、ringcraft_drive.py、ringcraft_video.py，RingCraftRecording/frames.csv 和 audio-check | Tools/Capture、record、mux、media、uap-lab --audio；菜单、拳击和命中规则留在游戏侧 | 新录制 10.005 秒、265 帧、48 kHz 双声道，游戏时间与墙钟之比 1.00017；已提取第 1 秒关键帧和音轨。真实历史输入另行重编码为 10.496 秒成片。独立 OBS 场景录得 3.80 秒，可解码音轨和关键帧 |
| 时间线与逐帧索引 | timeline.py，M2/ring-timeline、hex-timeline | timeline 读取用户的帧键、事件字段、截图命名与时钟配置 | 保留源行号、截图哈希、缺失/重复诊断。画面写盘时间与呈现帧分别记录 |
| 窗口、Inspector、其他检查 | optional_diagnostics.py、media.py、AssetInspector/godot_pck.py | windows、inspector、media、pck | 实际读窗及 Inspector schema。PCK 仅附通用解析器与合成测试数据，研究包留在下游 |
| 治理、LFS、归档与恢复 | Hygiene、Hooks、Association Doctor，Hygiene/recovery | Hygiene、Hooks、原 MIT Association Doctor，恢复校验接回已完成录像 | 临时 Git 工作树实际归档、校验、释放、还原，验证指针、锁、链接和批准摘要 |
| Skills 与分发 | 两个私有 Skills、MCP Skill、本机路径和实验手册 | 三个可安装 Skills，保留 wheel、sdist、docsite、ReleaseGraph、release-control | 已试装技能。PyPI 的 0.2.0 仍使用其原有接口 |

商业插件的二进制及源码从供应商合法安装。公开测试资产由工程运行时创建，使用引擎自带教程素材。私有录制原片、游戏资产、研究数据及客户端凭据留在各自仓库。

v0.3.0 的 wheel 和源码包已核对 GitHub 与 PyPI 的 SHA-256。在原工作站的空工具目录从 PyPI 安装后，`setup` 检出了全部四项依赖，`check-report` 读回了原生 Automation 报告的 PASS。[发布记录](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/46179692927)

### 下游迁移

私有 DevKit 的命令行、连接启动器和录像场景已改为调用公开 CLI，MCP 子模块固定到公开提交 `1e1f19a`。RingCraft 使用公开工具执行磁盘预检。RingCraft 与 HexKingdom 在各自的 `Tools/UEAgent` 中维护时间线配置，同一安装包分别索引了 71 帧、7 张截图和 7 张按事件标注的截图。后者的源记录没有帧号。私有 DevKit `8b2fd94` 已退役重复实现、采集插件和通用测试；私有 MCP `9485796` 的旧入口转发到公开实现。新检出的私有仓库完成依赖初始化和磁盘预检。真实游戏副本新录得 10.496 秒、334 帧、48 kHz 双声道，6 项项目断言通过。仅预装 UE 的干净 Windows 环境尚未实测；维护者已将此项移出 v0.3.0 发布门禁。
## MCP 提供方安装与连接

本轮核对的远端基线为 DevKit `2088079`、私有 DevKit `c60ed06`、Editor MCP `cc38be1`、私有 Editor MCP `9485796`。比较了路由矩阵、启动和启用脚本、动画验收规范及媒体证据。

| 提供方 | 许可证与上游 | 安装与验证 |
| --- | --- | --- |
| PinWright | [MIT](https://github.com/PinWright/pinwright-ue/blob/v1.0.0/LICENSE) | Win64 / UE 5.4 固定 1.0.0。已核对发行包和 Build ID。 |
| Monolith | [MIT](https://github.com/tumourlove/monolith/blob/v0.25.0/LICENSE) | 固定 [0.25.0](https://github.com/tumourlove/monolith/releases/tag/v0.25.0)。UE 5.8.4 实测自动安装、启用、回环连接与读图。UE 5.7 提供上游包，未进行本机验收。 |
| BlueprintMCP | [MIT，固定源提交](https://github.com/Hal-cell/unreal-blueprint-mcp/tree/84ed184e8db3116e167dc6c3d2b1e9a1a52ddcd9) | UE 5.4 的 `--build-source` 通过 UAT 编译，使用 uv 锁定 stdio 依赖。实测回环连接与 122 个 K2 节点读回。 |
| UmgMcp | [MIT](https://github.com/winyunq/UnrealMotionGraphicsMCP) | UE 5.8 固定 Win64 1.0.12，已核对发行包和 Build ID。客户端桥接根据完整项目路径和 PID 匹配。 |
| Epic MCP | 随 Unreal Engine 的授权条款 | 发现并启用引擎自带模块。实际读取视口可验收基础编辑器能力。 |
| Nwiro Integration Kit | [厂商有偿发行](https://nwiro.ai/integration-kit) | 本机检测、兼容检查、授权启用、握手和图读回。 |
| GeneralBlueprintMCP | [源码可见](https://github.com/cc8887/GeneralBlueprint)，未核实可分发许可证 | 使用已安装模块及 Epic 端点。既有 AnimLang 导出证据仅覆盖部分场景。 |

IronVolley（UE 5.8.4）经 Monolith SDK 读回引擎普通蓝图的 8 个节点、项目动画蓝图 EventGraph 的 42 个节点与 AnimGraph 的 6 个节点。AnimGraph 含已连线的 Output Pose、状态机、Cached Pose、Slot 和 Control Rig。Monolith 与同机其他工程各自使用独立回环端口。显式请求 Epic MCP 的 AnimGraph 验收返回退出码 1，报告保留基础编辑器连接的证据。详细命令见 [CLI](CLI.md)。

### 动画复验条件

| ID | 需要验证的行为 |
| --- | --- |
| A00–A02 | 核对 Agent、工程和工具 schema。创建指定父类与骨架的 AnimBP，并读取节点、引脚和连线。 |
| A03–A05 | Sequence Player 接入 Output Pose。验证双向状态切换、转换条件和两个 Blend Space 采样点。 |
| A06–A08 | 对比 Layered Blend 权重 0 / 0.5 / 1 下的上下半身姿势。验证 Slot、Additive、Cached Pose、Montage 恢复与 Rig/IK 启停。 |
| A09–A10 | 对副本做增量编辑与 BPIR/AGIR 往返，编译、保存、重启后逐项读回。 |
| A11–A13 | 从 PIE 采集真实骨骼姿态与状态，验证构建、故障回滚、Socket 与重定向。 |

这些条件来自私有版的技术验收规范。IronVolley 和 RingCraft 均读回了实际图结构，RingCraft 通过 Agent 的 Monolith 连接读到 16 个节点，包括已连线的 Layered Blend 和 Blend Space 节点。图结构读回和运行时复验分别记录。

私有历史验证记录了 Layered Blend 三档权重、状态机正向转换、Cached Pose 的保存与引用、Apply Additive 求值，以及增量图编辑后的重启读回。Blend Space 的两个运行时采样点仍需补验。

### PIE 动画复验

Windows、UE 5.8.4、Monolith 0.25.0。在 IronVolley 独立副本用引擎自带教程骨架和动画生成测试 AnimBP，零错误编译、保存后通过 Monolith 采样 PIE。三个测试使用同一个新建 AnimBP，角色的原有动画资产不参与实验。

| 操作 | 实测结果 |
| --- | --- |
| Layered Blend Per Bone | 权重 `0 → 0.5 → 1` 时，右手相对基准依次偏移 `0 / 4.26 / 8.68 cm`，骨盆与左脚最大偏移均为 `0 cm`。 |
| 状态机双向转换 | 采到 `Idle → Move → Move → Idle`。正向条件关闭时保持 Move，触发返回条件后返回 Idle。 |
| Montage 播放与结束恢复 | 经 `DefaultSlot` 播放 1.833 秒资产，配置 0.18 秒混入和 0.20 秒混出。采到 10 个活动样本，右手最大偏移 15.99 cm，自然结束后 Montage 清除，三个采样骨骼回到基准，最大误差 0 cm。 |

Monolith 的 `create_montage_from_sections` 在本次首轮生成了时长为 0 的资产。成功复验使用 UE 原生 `AnimMontageFactory` 生成资产，由 Monolith 配置混合时间并采样运行时状态。

UE 5.4.4 / PinWright 1.0.0 的私有历史验证覆盖 BPIR 增量编辑与非法输入回滚、AGIR 往返、UMG 事件绑定、DataTable 和关卡重启读回。该次 UMG 验证到编译与保存。运行时点击仍需复验。

## 通用试玩与录制

在 Windows、UE 5.8.4 和 Monolith 0.25.0 下，用 IronVolley `ea0544f` 的独立副本验证 [Scenario](./PROJECT_PROFILE.md#scenario)。使用已完成初始化的编辑器启动战场 PIE，W 键由 PlayerController 注入，运行后关闭本轮 PIE。查看[本轮实测数据](/Reference/scenario-evidence.json)。

| 项目 | 实测结果 |
| --- | --- |
| 角色与输入 | 玩家角色类型匹配，静止位移 0 cm，按 W 移动 263.55 cm，三条断言均通过。 |
| 录像与音轨 | 8.00 秒、184 个源帧、23.05 源 FPS，每秒墙钟推进 1.019 游戏秒。MP4 和 48 kHz 双声道 WAV 均生成，战场样本的音频 RMS 为 0。 |
| 产物与失败判定 | 列出原始帧、断言、事件、录像和音轨，保存清单。后台录制约 3 FPS，低于场景配置的 8 FPS 门槛并返回失败。 |
