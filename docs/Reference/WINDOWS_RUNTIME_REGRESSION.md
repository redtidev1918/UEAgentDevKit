# Windows 真实 UE 发版回归

## Win64 安装包实测 · 0.13.0（2026-12-12）

从 PyPI 安装的 wheel 读回了 5.8.4 和 5.9.0 两个独立宿主的视口，也读回了 5.9.0 指定蓝图的 EventGraph 和 UserConstructionScript。另用源码运行[相机示例](../Guides/MCP.md#viewport)，沿 X 轴移动 5.9 相机 100 个单位，CLI 两次读数分别为 75201.91 和 75301.91。Y、Z 不变，验证后恢复了相机位置。

未使用 MCP 的[空白蓝图示例](../Tutorials/FIRST_AUTOMATION.md)在 5.8.4 上执行 `System.Core.Serialization.CbField.None`，原生测试和独立核验均退出 0。安装后的 CLI 也通过了同一份报告的核验。此内置序列化测试只验证测试流程。

## Win64 发布前复验（2026-12-12）

独立 TestHost 与独立 `CODEX_HOME`，使用 UE 5.8.4 CL 58902052 和 5.9.0 CL 61469031。[复现命令](../Guides/MCP.md#win64-ue-59-隔离预览)

- 两版分别构建并运行 `DevKit.Observation.ActorLocation`，`run --native` 和 `check-report` 均退出 0。
- 双开同路径、内容不同的蓝图。5.8.4 在 19580、5.9.0 在 8623。两版普通连接均读回自己的视口，退出 0，状态为 `partial`，仅验证 editor。5.9 冷启动按资产名读回 EventGraph 和 UserConstructionScript。临时设置 HTTP 代理后，探针仍直连 8623。
- 显式预览使用 19580 时退出 1。仅保留 5.8 MCP 时，5.9 普通连接和指定蓝图读取均退出 1。Python 审计没有记录到探针进程、socket 或 IOCP 连接。工程描述文件摘要未变，5.9 工程内没有新增插件。
- 回归测试另行模拟启动 PID 或端口变化、多个工程参数、额外插件目录同名覆盖，以及仅发现试玩预设的情况。未执行真实 Codex 会话内的工具调用。

## Win64 UE 5.9.0 默认连接（2026-12-12）

基于 `23a82c0` 的后续分支，使用 5.9.0 CL 61469031 和独立 CODEX_HOME。[命令与前提](../Guides/MCP.md#win64-ue-59-隔离预览)

| 操作 | 结果 |
| --- | --- |
| 普通 connect | 修正 5.9 的批量工具描述和相机字段后，PID 19048 在 10675 读回视口，退出 0。仅 editor 验证通过。 |
| 冷启动指定蓝图 | 首次握手早于工具就绪，返回 transport-only。增加原端点限时重试后，保留已编译模块，移出 Saved、Config 和生成的蓝图，再由 CLI 冷启动 PID 10568。11709 返回 EventGraph 与 UserConstructionScript，Codex 注册读回成功。该轮首次探针即通过，重试和归属变化另有 Python 回归。 |
| 双编辑器 | 5.8.4 PID 16396 在 19580 提供同路径、不同内容的蓝图。5.9 普通读图只命中 11709，5.8.4 默认 editor 只命中 19580，均退出 0。 |
| 拒绝跨工程 | 显式预览传 19580，另一次用 PID 10188 停止 5.9 MCP 后运行普通读图。均退出 1，无探针、socket 或 IOCP 连接。 |
| 安装检查 | 5.9 工程描述 SHA-256 前后一致，工程插件描述文件始终为零，安装列表为空。 |

**注册验收范围** · 在独立 `CODEX_HOME` 内用 Codex CLI 添加或复用端点，再用 `codex mcp get` 核对配置。视口和蓝图调用由 DevKit 探针完成。尚未在新的 Codex 会话内通过该注册项调用工具。

从首次读回开始计算 30 秒重试窗口。只重试本次冷启动的原端点，复查工程、引擎路径、PID、回环监听和端口归属后重新计算剩余时间。超时或归属变化时不再发出探针。首次探针、启动和注册各有独立超时。

仅签收上列操作。下文为此前显式预览记录。

## UE 5.9 隔离预览证据（2026-12-12）

使用 Win64 UE 5.9.0 CL 61469031、DevKit 0.12.2 预览分支和独立 TestHost。[复现入口](../Guides/MCP.md#win64-ue-59-隔离预览)

下表来自首轮验证。后续端口复验仅覆盖运行中的编辑器。显式端口检查由 `3caeba2` 引入，`7ab3f3a` 补充自动发现回归。Windows Python 套件通过 114 项，跳过 13 项。

| 操作 | 实测结果 |
| --- | --- |
| 原生自动化 | UE 5.9.0 与 5.8.4 的 `DevKit.Observation.ActorLocation` 均由 UBT 构建和 NullRHI 执行通过。两份 `Automation/index.json` 经 `check-report` 独立核对。 |
| 并行编辑器归属 | 5.8.4 与 5.9.0 同时打开各自 TestHost。分别核对工程、引擎可执行文件、PID 和不同回环监听端口。5.8.4 读取视口相机，5.9.0 读取下述蓝图。 |
| 蓝图读回 | `BlueprintToolsets.BlueprintToolset.ListGraphs` 返回 `BP_PreviewPawn` 的 `EventGraph` 与 `UserConstructionScript`。无进度 token 返回 JSON，带 token 返回 SSE，现有 MCP SDK 均收到结果。 |
| 保存与重启 | 在该蓝图调用 `AddVariable` 添加整型 `PreviewSpeed=37`，然后编译并保存。关闭并重开编辑器后，默认对象仍读出 37。 |
| PIE | 在隔离关卡放置该蓝图并进入进程内 PIE，观察到 PIE 世界中的实例属性为 37。 |

写入与 PIE 是独立 TestHost 观察，预览 CLI 只提供指定蓝图的图读取。Mac、第三方 Provider 和发布链各自验收。

### PR #60 双编辑器端口复验

原始 `1cee327` 自动发现能读图，但两个显式端口都报未知参数（退出码 2）。加入预览专用的 `--mcp-port` 后，分别启动 H58（5.8.4，PID 1048，127.0.0.1:19580）和 H59（5.9.0，PID 1912，127.0.0.1:19590）。两边 `/Game/DevKitPreview/BP_PreviewPawn` 分别继承 Actor 和 DefaultPawn。系统进程路径、监听归属和资产哈希在负例前后一致。

- H59 指定 19590，退出 0，读到 EventGraph 和 UserConstructionScript。Windows asyncio IOCP 连接记录仅出现 19590。
- 只改为 19580，退出 1，提示与目标编辑器的唯一 Epic MCP 端口不匹配。Python 审计无 probe.py 子进程、无 socket.connect，未进入握手或资产操作。
- H58 用 `--capability editor --no-register --no-install`，自动选择 Epic 并验证视口相机，退出 0。未复验上表的原生自动化、保存重启或 PIE。

补验自动发现（`6260bf2`）：保持两个 TestHost 同时运行，在 H59 执行 `ModelContextProtocol.StopServer`，确认只有 H58（PID 2600）提供 Epic MCP 服务（127.0.0.1:19580）。H59（PID 16144）仍有同路径蓝图。省略 `--mcp-port`、保留 `--epic-preview` 时，H59 报目标端点缺失或不唯一，退出 1。负例前后监听归属一致，未启动探针、握手或连接其他端口。随后 H58 视口读回成功。此项验证正在运行的编辑器，不覆盖冷启动或 5.9 默认路由。

## UE 5.8.4 发版回归

在 Windows x64、UE 5.8.4、已配置的 UE C++ 工具链、带 media 和 windows 扩展的候选版 CLI，以及 FFprobe 环境中执行。保留 Git SHA、安装制品哈希、引擎 Build ID、Provider 版本、工程版本、工程输入配置和产物。使用一次性宿主及工程自有测试资产。正式发布后，从实际分发渠道复验安装与制品身份。

在检出目录运行 [PowerShell 驱动脚本](https://github.com/redtidev1918/UEAgentDevKit/blob/main/scripts/windows-real-ue-regression.ps1)。传入现有的一次性原生 TestHost。编辑器批次使用实际目标工程和自带测试资产。Shipping 使用独立且已关闭的工程。游戏启动后，再对指定窗口运行媒体批次。

```powershell
$common = @{
    Engine = 'E:\Epic Games\UE_5.8'
    TestHost = 'E:\Labs\Native\AgentDevTestHost.uproject'
    Artifacts = 'E:\UEAgentDevKit\Artifacts'
}
$driver = '.\scripts\windows-real-ue-regression.ps1'
& $driver @common -Batch native
& $driver @common -Batch editor -Project $parityProject -Scenario $scenarioProfile `
    -Blueprint $blueprint -AnimBP $animBP -Niagara $niagara -Widget $widget
& $driver @common -Batch package -ShippingProject $shippingProject
& $driver @common -Batch obs -WindowExe $exe -WindowPID $gamePid -WindowID $hwnd -ObsScene $scene
& $driver @common -Batch wgc -WindowExe $exe -WindowPID $gamePid -WindowID $hwnd
```

自动化调用方需要收集退出码时，每批用独立 PowerShell 进程启动。OBS 密码使用现有 `OBS_PASSWORD` 环境变量。证据不得包含配置凭据。`COMMAND_OK` 表示命令退出码为零。下表逐项记录结论、证据路径及失败或缺少实机的原因。

| 门禁 | 验收证据 |
| --- | --- |
| 安装、识别和原生 Automation | 校验安装包哈希与 CLI 身份，在实际客户端加载 Skills。核对引擎、工程、架构、原生构建和编辑器正常退出。Automation JSON 与 DevKit 报告均需命中 ActorLocation。验收工程选择器及现有 Windows 桌面入口。 |
| MCP 安装、发现、注册与回退 | 按对等矩阵逐个验收支持范围内的 Provider 和 UE 版本，保留固定制品及哈希、Build ID、PID 和监听归属、工具实际结果、客户端注册读回及新客户端调用。首选服务不可用时验证回退，错误工程、端点和不支持工具应拒绝。仅在受控工程安装或启用插件。 |
| 编辑器与资产 | 用工程自有测试资产修改 actor 或资产、连接 Blueprint 执行针脚、编译保存并重启。读回同一图、AnimBP 节点连线和姿态、Niagara 拓扑参数、UMG 树与属性。保留工具入参、结果与资产哈希。矩阵中的其他资产类型逐项记录。 |
| PIE 与多人 | 保留输入配置与工程断言。验收 PIE 退出、目标玩家输入路由、服务器权威与远端位移或复制。支持时跑打包版 Gauntlet 场景，保留两个客户端报告及测试退出码。核对 UAP 输入和独立 trace。 |
| 内部采集与 OBS | 使用具有持续动作、两次音画标记和静音间隔的真实场景。核对源帧率、间隔、成片 PTS、黑屏、冻结、实际音轨与偏移是否符合工程容差。检查 OBS 窗口归属、权限和时长，完整解码并校验哈希，再验时间线、对照与选帧。 |
| 实验性 WGC | 核对可执行文件、PID 与 HWND。记录同意、捕获表面及解码结果，明确适用范围并保留拒绝或空画面的失败证据。 |
| Cook 与 Shipping | 独立启动暂存游戏，核对地图、玩法、构建配置及清单。仅凭真实启动证据执行 `hygiene package-accept`。用独立失败候选验拒绝，核对 current 保留。 |
| 磁盘与恢复 | 使用已校验的一次性录制，执行 plan、archive 和 verify。验证哈希错误及活动写入者时的拒绝。仅按批准计划释放，恢复后按字节对比。对测试数据验证 Git/LFS 保护、日志留存、卷预算和候选包轮换。 |
| 诊断 | 保留 Inspector 工具清单与实际 Asset Registry 输出。核对矩阵所列平台工具及路径。性能和画面诊断采用同一输入，记录驱动、渲染器、trace 范围与帧统计。 |

UE 5.8.4 的这套回归清单曾要求两端提供实机报告。后续发布按[发布前检查](../CONTRIBUTING.md#发布前逐项核对)选择测试。共用的 UE 执行流程以 Windows 实测为准。Mac 有条件时补测，缺少 Mac 实测不阻塞发版。维护者分别记录 CI 结果与各平台的实测范围。
