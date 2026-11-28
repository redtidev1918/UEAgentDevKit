# 支持矩阵

| 环境 | 已验证 |
| --- | --- |
| 单台 Windows x64，UE 5.8.4，Python 3.14.7 | 四个工程的指定原生 Automation 用例 |
| GitHub Windows runner，Python 3.11 | Python 检查与 wheel/sdist，无 UE |

## v0.3.0 功能对齐验收

公开 DevKit 和公开 unreal-editor-mcp 维护通用实现。下游负责自己的场景、输入、断言和资产。ReleaseGraph 的构建及 PyPI 修复流程检查同一份[逐项实测记录](./parity-evidence.json)。仍有待验项时，候选版本不能发布。

[本轮运行数据](./parity-run.json)包含提供方返回的编译状态、重启后的图连线、相同输入的位移、实际帧率、录音参数和独立运行轨迹大小。公开录像用测试工程生成。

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
