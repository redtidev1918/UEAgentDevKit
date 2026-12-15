# 编辑器连接与 MCP

这一页说明如何让 `ueagent` 和 AI Agent（如 Codex、Claude Code）连接到正在运行的 Unreal Editor，读取视口、蓝图、动画图、Niagara 或 UMG 资产，并核验工程归属。

> **什么时候需要本页？**
>
> - 仅运行原生自动化测试（`ueagent run --native`）和报告核验（`ueagent check-report`）**不需要 MCP**，直接看[第一次自动化测试](../Tutorials/FIRST_AUTOMATION.md)。
> - 需要 CLI 或 AI Agent 操作运行中编辑器里的资产、查询视口或驱动 PIE 时，才需要按本页配置对应的 MCP 后端（Provider）。

## 先了解：Epic MCP、Toolset 与第三方 Provider

Unreal Engine 5.8.4 和 5.9.0 内置了实验性的 **Epic MCP（`ModelContextProtocol` 插件）**，并通过分模块 Toolset 暴露能力：

- **`EditorToolset`**：提供关卡视口、相机位置等基础编辑器查询。
- **`BlueprintToolsets`**（UE 5.9.0）：提供蓝图图结构（如 `EventGraph`、`UserConstructionScript`）读回。
- **`NiagaraToolsets`**（UE 5.8.4）：提供 Niagara 粒子系统读回与编辑。

不同引擎版本和资产类型对应的实测后端如下（完整边界见[兼容性矩阵](../Reference/COMPATIBILITY.md)）：

| 需求 | UE 5.9.0（Win64） | UE 5.8.4（Win64 / Mac） | UE 5.4.4（Win64） |
| --- | --- | --- | --- |
| 视口连通性检查 | Epic MCP + `EditorToolset` | Epic MCP + `EditorToolset` | — |
| 蓝图读回 / 编辑 | Epic MCP + `BlueprintToolsets`（读回） | Monolith / Epic MCP | PinWright / BlueprintMCP |
| AnimGraph | UE-MCP 1.4.16 直连（见下方专节） | Monolith | — |
| Niagara | — | Epic MCP + `NiagaraToolsets` | — |
| UMG 控件 | — | UmgMcp | — |

## 首次连接：读出视口相机坐标（连通性与归属验证） {#viewport}

为什么先读相机坐标？因为这是一次**只读、零破坏**的连通性测试：它能证明 CLI 真正连上了持有当前工程的 Unreal Editor 进程（而不是机器上打开的另一个编辑器），并且 MCP 服务端已经在响应请求。

### 前提准备

1. 在 Windows 的 UE 5.8.4 或 5.9.0 工程中，打开插件设置启用 **`ModelContextProtocol`** 和 **`EditorToolset`**，按提示重启编辑器并打开一个关卡。
2. 若 MCP 服务尚未自动启动，在编辑器底部控制台运行 `ModelContextProtocol.StartServer`。
3. 保持编辑器处于打开状态。

### 1. 可选：先做只读配置预检

只想检查插件与路由状态、不发起实际连接时运行：

```sh
ueagent connect MyGame.uproject --capability editor --provider epic-mcp --no-install --dry-run
```

检查 `editor` 一项是否为 `eligible`。预检不会查询相机，无需核对视口坐标。

### 2. 读回当前视口相机坐标

在工程根目录打开 PowerShell，将 `MyGame.uproject` 换成你的工程文件名（`--no-install --no-register` 表示本次仅做只读验证，不安装插件、不改动 AI 客户端配置）：

```powershell
$view = ueagent connect MyGame.uproject --capability editor --provider epic-mcp --no-install --no-register --verbose | ConvertFrom-Json
if ($LASTEXITCODE -ne 0 -or !$view.viewport.verified) { throw ($view | ConvertTo-Json -Depth 6) }
$view.viewport.transform.location
```

在关卡视口中拖动相机，再次运行整段命令，观察 `x`、`y`、`z` 数值变化，即可确认连接与目标编辑器归属正常。

## 读回指定蓝图 {#read-blueprint}

打开工程并选择一个已有的蓝图。Windows UE 5.9.0 需在工程中显式启用引擎自带的 **`BlueprintToolsets`**。将工程文件名和资产路径替换为你的实际值（即使加上 `--dry-run` 也要保留资产路径）：

```sh
ueagent connect MyGame.uproject --capability blueprint --asset /Game/Blueprints/BP_Player --no-install --no-register
```

核对返回结果中的工程路径、PID 和 Provider。在 UE 5.9 上确认 `verified_capabilities` 包含 `blueprint`，并逐项检查 `graph.graphs[].refPath` 是否指向指定资产。图列表只能证明读回成功；写入、编译、保存与运行验证需单独核对。

## Win64 UE 5.9 默认连接与工程归属校验 {#win64-ue-59-隔离预览}

默认 Codex 客户端通过引擎自带的 Epic MCP 连接。工程需启用 `ModelContextProtocol`。视口读取使用 `EditorToolset`，蓝图读取需在工程中显式启用 `BlueprintToolsets`。普通连接不需要预览参数。只在成功读回后注册端点，临时诊断可加 `--no-register`。

```powershell
ueagent connect D:\Games\MyGame\MyGame.uproject
ueagent connect D:\Games\MyGame\MyGame.uproject --capability blueprint --asset /Game/Folder/BP_Name
```

第一条验证视口，其他能力未验证时允许出现 `partial`。第二条将示例替换为现有蓝图，核对 `verified_capabilities` 中的 `blueprint` 和 `graph.graphs` 中的完整资产引用。冷启动时工具可能晚于监听就绪，CLI 在原端点重试只读探针，每次重试前复查归属。握手成功但未读回时仍会失败。

**注册验收范围** · 在独立 `CODEX_HOME` 内用 Codex CLI 添加或复用端点，再用 `codex mcp get` 核对配置。视口和蓝图调用由 DevKit 探针完成。尚未在新的 Codex 会话内通过该注册项调用工具。

### 在临时工程复现

本地 MCP 探测直连回环地址。只给编辑器传一个工程路径。冷启动期间编辑器退出、PID 或指定端口变化时，先检查启动日志再重试。

在新的本地目录生成 TestHost。首次启动编辑器会生成已知蓝图 `/Game/DevKitPreview/BP_PreviewPawn`。从安装好依赖的 DevKit 源码目录运行：

```powershell
$project = .\scripts\new-ue59-testhost.ps1 -Output C:\Temp\DevKit59
$engine = 'E:\Epic Games\UE_5.9'
python ueagent.py doctor --project $project --engine $engine
$run = @(python ueagent.py run --native --project $project --engine $engine --target AgentDevTestHostEditor --test DevKit.Observation.ActorLocation)[0]
python ueagent.py check-report (Join-Path $run 'Automation/index.json') --test DevKit.Observation.ActorLocation
python ueagent.py connect $project --engine $engine --capability blueprint --asset /Game/DevKitPreview/BP_PreviewPawn
```

隔离预览仍可用。在上面最后一条命令追加 `--provider epic-mcp --epic-preview`，禁用安装与注册，结果单列在 `preview`。写入、持久化和 PIE 观察分别签收。

### 双编辑器复验与排障

仅在隔离工程中操作。让 5.8.4 和 5.9.0 同时运行，在两边准备同路径、不同父类的蓝图。用下面的命令核对工程参数、引擎路径和监听归属。列表包含其他服务，须与各自编辑器的 Epic MCP 日志交叉确认。

```powershell
$editors = Get-CimInstance Win32_Process -Filter "Name='UnrealEditor.exe'"
$editors | Format-List ProcessId, ExecutablePath, CommandLine
Get-NetTCPConnection -State Listen | Where-Object { $_.OwningProcess -in $editors.ProcessId } |
    Format-Table OwningProcess, LocalAddress, LocalPort
$preview = @('connect', $project, '--engine', $engine, '--provider', 'epic-mcp',
    '--capability', 'blueprint', '--asset', '/Game/DevKitPreview/BP_PreviewPawn',
    '--epic-preview', '--verbose')
```

以下端口仅为实测示例。每次执行后立即检查 `$LASTEXITCODE`。第三步在 5.9 编辑器控制台执行 `ModelContextProtocol.StopServer`，保持编辑器打开，确认只有 5.8 仍提供 MCP。

| 条件 | PowerShell | 预期 |
| --- | --- | --- |
| 两端在线，指定 5.9 | `python ueagent.py @preview --mcp-port 19590` | 0，返回 EventGraph 与 UserConstructionScript |
| 只将端口换为 5.8 | `python ueagent.py @preview --mcp-port 19580` | 1，端口与目标不匹配 |
| 仅 5.8 提供服务，省略端口 | `python ueagent.py @preview` | 1，目标端点缺失或不唯一 |

`--mcp-port` 是运行中预览的可选校验参数，不负责指定连接目的地。遇到拒绝，核对目标 PID 是否有唯一的 Epic MCP 回环服务，再恢复该 TestHost 的服务。不要改用另一个工程的端口。两条负例都要检查未启动探针、未建立连接、未调用资产工具。参数解析失败或资产不存在均不能证明目标隔离。见[运行记录](../Reference/WINDOWS_RUNTIME_REGRESSION.md)与[验收方法](../Agent/VERIFICATION.md)。

仅 5.8 提供服务时，再运行上方不带预览参数的 TestHost 读图命令。普通连接也必须退出 1，不能启动其他编辑器或注册端点。

## 常规连接与其他 Provider

在 macOS 上，可对 UE 5.8 的已知蓝图运行 `ueagent connect PROJECT --capability blueprint --asset /Game/Folder/BP_Example`。先用 Epic 读回图引用，读回失败时仍可尝试其他兼容 Provider。以报告中的实际 Provider 为准。见[平台实机证据](../Reference/FEATURE_PARITY.md)。

先运行 `ueagent connect MyGame.uproject --dry-run` 查看连接方案。普通蓝图选 `--capability blueprint`，动画图选 `--capability animgraph`。连接可自动安装目录中兼容的开源包，校验哈希和 Build ID。使用 `--build-source` 授权编译受支持的源码版，`--no-install` 仅使用已装插件。关闭目标编辑器后可授权 `--auto-enable` 启用插件。商业插件由厂商提供。[安装与兼容性](../Reference/COMPATIBILITY.md)

使用 UMG 的 stdio 提供方时，首次配置运行 `ueagent setup --umg-plugin "插件目录\UmgMcp.uplugin"`。它使用插件自带锁文件安装 Python 前端依赖，并将启动命令登记到 Codex。别名冲突时可在 setup 和 connect 两处使用相同的 `--umg-alias`。再运行 `ueagent connect MyGame.uproject --capability umg --widget /Game/UI/WBP_Menu`，把路径换成已有控件蓝图。读回结果应包含已知根控件与子控件。

### UE 5.8 使用 Claude Code

使用 Epic 的 Unreal Engine Skills 时，在编辑器目标启用 `ModelContextProtocol` 和 `AllToolsets`。需要把端点以 `unreal-mcp` 名称注册到工程的 `.mcp.json` 时，执行以下命令。

```sh
ueagent connect MyGame.uproject --capability editor --provider epic-mcp --client claude --no-install
```

核对工程、PID 和端点。需要确认客户端可用时，再从客户端实际调用一次工具。前文的 Win64 UE 5.9 实测范围限于默认 Codex 路由。

### 连接排障

| 报告或现象 | 怎么处理 |
| --- | --- |
| `disabled` | 保存并退出该工程，用指定能力及 `--auto-enable` 重连 |
| `endpoint-missing` 或 PID 不符 | 核对完整工程路径与编辑器进程；从运行编辑器的同一 Windows 会话重试 |
| 等待监听超时 | 查看 `startup.editor_log` 和 `startup.launch_log`。如有非零 `turnkey_sdk_exit_code`，先检查 AutomationTool 日志及当前用户能否写共享 `Build.bat` 锁。在仓库的虚拟环境中启动失败时，可用 `uv tool install ueagentdevkit` 独立安装后再试。 |
| Zen 数据路径无效 | 查看日志中的缓存目录。用 `--local-ddc <现有可写目录>` 为本次冷启动选择文件系统缓存。 |
| `transport-only` | 在已登记的客户端读取具体资产，核对事件连线、Output Pose 或控件树 |
| 配置已登记，当前 Agent 仍无工具 | 重载客户端配置，用该客户端实际发起查询 |

v0.11.0 支持通过 `--build-source` 构建固定版本的 Monolith 与 UmgMcp 源码。请指定 SSD 上的可清理工程和 UE 5.8 Mac 引擎。构建日志保存在工程的 `Saved/ProviderBuilds`，实机结果见[双平台功能对等](../Reference/FEATURE_PARITY.md)。

## 用 UE-MCP 修改 AnimGraph，再用 DevKit 验证 {#upstream-animgraph}

已有可用的 MCP 客户端时，可以直接调用 [UE-MCP v1.4.16](https://github.com/db-lyon/ue-mcp/releases/tag/v1.4.16) 编辑资产。DevKit 的原生测试无需连接 MCP。两步各自可用，不需要在 DevKit 注册新的 Provider。

### 准备工程副本

以下示例使用 Win64 UE 5.9.0、Node.js 20 以上、C++ 构建工具和有原生测试的工程副本。下载匹配的 Win64 桥接压缩包，对照发行清单核对 SHA-256 和引擎 Build ID。解压后将 `$bridge` 指向含 `UE_MCP_Bridge.uplugin` 的目录。在副本中先备份资产，关闭编辑器。

从工程副本根目录运行。

```powershell
$project = (Resolve-Path .\MyGame.uproject).Path
$bridge = (Resolve-Path ..\UE_MCP_Bridge).Path
npx -y ue-mcp@1.4.16 init --project $project --install both --binaries $bridge --clients codex-project --pin --no-agent-guides --yes --json
npx -y ue-mcp@1.4.16 status --json
```

这里的 `codex-project` 只生成项目级示例配置。其他客户端可将 `npx -y ue-mcp@1.4.16 <工程绝对路径.uproject>` 作为 stdio 服务。示例用 `both` 保留模块源码，纯二进制包在本次 C++ 工程的 UBT 检查中缺少模块定义。启动匹配的编辑器，再检查状态。

### 修改和复查

默认 micro 模式对外显示一个 `tools` 工具。先读 `guide`，用 `describe` 查看参数。以下格式用于实际调用。

```json
{"action":"call","category":"project","method":"get_status","args":{}}
```

1. 核对 `editorTarget.projectPath`、`answeringPid`、回环端口和工程下 `Saved/UE_MCP_Bridge/port.json` 的实例信息。归属不符或不唯一时停止。重启后重新核对，即使端口未变。
2. 用 `animation.read_anim_graph` 获取现有节点 GUID。用 `blueprint.get_connections` 确认连线两端，记录预期变化。先在 PIE 读取基准，再停止 PIE。
3. 在 `blueprint.disconnect_pins` 指定节点、引脚及另一端的 `linkedNodeId` 和 `linkedPinName`，确认只断开目标连线。用 `blueprint.set_node_property` 修改该输入默认值。两次写入都传 `save=false`。
4. 用 `blueprint.compile` 检查编译结果，确认图结构后调用 `asset.save`，必须提供单个 `assetPath`，省略路径可能保存全部脏资产。确认 `stillDirty=false`。关闭并重开工程，重读图与连线。
5. 用 `editor.play_in_editor` 请求 PIE 并轮询实际状态。用 `animation.get_bone_transform` 指定 PIE Actor、骨骼与组件空间，对照基准。退出 PIE 并关闭编辑器。

### 运行已有测试

把目标名和测试名换成工程已有值。保留每一步的退出码。

```powershell
$test = 'MyGame.Animation.Isolation'
$run = @(ueagent run --native --project $project --engine 'E:\Epic Games\UE_5.9' --target MyGameEditor --test $test --timeout 3600)[0]
if ($LASTEXITCODE -ne 0) { throw "Inspect $run" }
ueagent check-report (Join-Path $run 'Automation/index.json') --test $test
if ($LASTEXITCODE -ne 0) { throw "Report failed in $run" }
```

测试只证明项目断言覆盖的行为。核验已有报告时可单独用 `check-report`。见[本次分项记录](../Reference/ACCEPTANCE_HISTORY.md#upstream-animgraph)。

## Niagara 原生编辑练习

UE 5.8.4 在编辑器目标启用引擎自带的 `ModelContextProtocol` 和 `NiagaraToolsets`。省略 `--asset` 时，连接会用引擎的 DirectionalBurst 模板做只读探针。

```powershell
ueagent connect $project --capability niagara --dry-run
ueagent connect $project --capability niagara --no-install --asset /Game/FX/NS_Example
```

在空白测试项目中，通过已连接的 MCP 客户端完成一次编辑。

1. 调用 `list_toolsets`，用 `describe_toolset` 读取 `NiagaraToolsets.NiagaraToolset_System` 的实际参数。通过 `call_tool` 指定 `toolset_name`、`tool_name` 和 `arguments`。资源引用用 `{"refPath":"/Game/FX/NS_Example.NS_Example"}`。
2. 使用 `CreateNiagaraSystem`，将 `templateSystem` 指向 `/Niagara/DefaultAssets/Templates/Systems/DirectionalBurst.DirectionalBurst`。使用 `GetSystemSummary` 与 `GetEmitterTopology` 阅读发射器和堆栈。也可通过 `AddEmitter` 从已知模板添加发射器。
3. 用 `GetStackInputData` 读取 DirectionalBurst 发射器的 `EmitterUpdateScript` → `SpawnBurst_Instantaneous` → `Spawn Count`。保留返回的 `/Script/Niagara.NiagaraInt32` 类型，通过 `SetStackInputData` 把 20 改为 47，再读回。Renderer 用 `GetRendererData` 和 `SetRendererData`，引用参数分别为 `rendererRef` 和 `renderer`。
4. 等待 `GetSystemCompileState` 返回 `UpToDate`，在 Niagara Editor 中保存。重开编辑器，用同一路径读回 47。材质和粒子运动改动应在实际关卡验证。

`transport-only` 表示端点已匹配，资产读回尚未通过。查看 `niagara.stage` 区分 Toolset 注册、工具定义、资源读取与返回值错误。CLI 负责连接和只读验证，Epic Toolset 提供实际编辑调用。保存使用编辑器的标准资产保存。

## 检查已知 HTTP 端点（含 UE 5.4 PinWright）

UE 5.4.4 上的 PinWright 使用工程自己的 bearer token。首次启用时先用 `--auto-enable --no-register` 启动编辑器。在同一 PowerShell 窗口设置 `$env:PINWRIGHT_TOKEN = (Get-Content .\Saved\PinWright\gateway-token -Raw).Trim()`（从工程根目录执行），再运行 `ueagent connect .\MyGame.uproject --capability blueprint` 并从该窗口启动 Codex。登记项仅保存环境变量名称。多个工程同时运行时，可用 `UEAGENT_PINWRIGHT_TOKEN_ENV` 指定不同变量名。编辑器重新签发令牌后，重新载入并启动客户端。

准备由 UE 提供方启动的本地 HTTP MCP 服务，再把示例端口替换为实时端口。

```powershell
uv tool install 'ueagentdevkit[mcp]'
$endpoint = 'http://127.0.0.1:8765/mcp'
ueagent doctor --project .\MyGame.uproject --mcp-url $endpoint
```

`mcp_endpoint` 提供服务器名、首页工具名称和 `more_tools`。该入口接受带显式端口的 HTTP 回环地址。连接工程和登记客户端使用上面的 `connect`。
