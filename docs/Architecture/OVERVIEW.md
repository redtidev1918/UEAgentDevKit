# 一次开发改动如何运行

wheel 提供 `ueagent` 命令、四个 Skill、Provider 路由代码和可选视口插件源码。Agent 根据 Skill 选择命令，然后由 CLI 执行。命令要操作哪个 .uproject、哪张地图或哪个类，以及怎样算通过，仍由工程提供。

![从 Agent 操作到证据的运行链路](/diagrams/execution-zh.svg)

<details><summary>Mermaid 源码</summary>

```mermaid
flowchart TD
  A["Agent 与 Skills"] --> C["ueagent CLI"]
  A --> N["UBT / clangd / Insights / RenderDoc / Gauntlet"]
  C --> P["工程配置与环境识别"]
  P --> B["UBT 与原生 Automation"]
  C --> R["connect 与编辑器 MCP 路由"]
  R --> E["目标编辑器与已装 Provider"]
  C --> S["Scenario 项目输入与断言"]
  S --> E
  E --> V["可选视口与游戏混音"]
  V --> M["媒体编码、解码与对照"]
  B --> H["报告与运行产物"]
  S --> H
  M --> H
```

</details>

## 组件、接口与归属

[构建与诊断](../Guides/HYGIENE.md#build-resources)沿用 UE 的构建工具。操作系统管理内存，UBT 默认决定编译并发数。`Tools/Hygiene/build_policy.py` 生成计划，`jobs.py` 用本机 SQLite 事务协调写入任务。同一工程的构建目录不能由两个任务同时写入。两个独立工程可以共用磁盘。

`host.py` 读取主机指标。`build_watch.py` 记录样本，并在构建结束后核对显式并发上限。采样失败只留下诊断缺口。执行器日志不能证实指定上限时，工具报告核验失败，开发者可以直接重新构建。磁盘预算、测试完整性和产物来源各自核验。

| 组件 | 输入与输出 | 源码入口 |
| --- | --- | --- |
| Project Profile / 环境 | 相对工程路径、引擎路径及 Automation 默认值解析为目标；显式 CLI 参数优先。 | `Tools/project_profile.py`、`Tools/environment.py` |
| Automation | 输入完整测试名或按点分段的组名，按需构建，启动独立 NullRHI 进程，生成 UE 报告、日志与结论。`run --native` 直接使用引擎。 | `ueagent.py`、`Tools/report.py` |
| 连接 / Scenario | 公开 Unreal Editor MCP 路由选择已装 Provider。Scenario 启动 PIE、注入游戏定义的步骤、读取断言，最后停止自己启动的会话。 | `Tools/provider`、`Tools/scenario.py` |
| Timeline / Media | 项目映射将观测关联到模拟帧或事件。Media 按视频时间戳解码并对照。机位、输入和对齐时间均需注明。 | `Tools/timeline.py`、`Tools/media.py` |
| Evidence / Hygiene | 运行目录保存身份、命令、报告和选定媒体。预检检查目标卷，通过归档验证和恢复保全输入。 | `Tools/Hygiene`、[产物布局](ARTIFACTS.md) |

编辑器操作由 Provider 或 UE 插件实现。Epic 提供引擎 toolsets，Monolith 支持特定的蓝图和动画操作，UmgMcp 提供控件操作。可用性取决于引擎构建与实际读回。OBS 管理源和编码，DevKit 核对目标与输出。clangd、Insights、RenderDoc 与 Gauntlet 由 Agent 直接调用原生接口。[支持矩阵](../Reference/COMPATIBILITY.md)

Windows 和 macOS 共用报告、Provider 路由和存储检查。引擎启动分别使用平台 UBT 入口，窗口采集按平台选择后端。Git LFS 恢复调用官方 Git LFS，并验证工作树内容。详见[环境指南](../Guides/ENVIRONMENT.md#git-lfs)。

## 从本地改动到发行

Development 在受影响行为的定向检查通过后结束。Diagnosis 围绕可复现问题补充 Trace、录制或同输入对照。Release 按约定验证交付物和恢复。私有包装层固定公开实现和锁文件，游戏的输入、资产及业务断言由各自工程维护。

![从项目输入到正式交付的流程](/diagrams/delivery-zh.svg)

<details><summary>Mermaid 源码</summary>

```mermaid
flowchart LR
  I["项目输入与预期结果"] --> T["改动与定向测试"]
  T --> O["检查报告或游戏状态"]
  O -->|异常| D["诊断"]
  D --> T
  O -->|通过| G["提交与对应证据"]
  G --> CI["CI 与发布 PR"]
  CI --> PKG["GitHub / PyPI"]
  PKG --> PIN["安装 wheel 或固定公开提交"]
```

</details>
