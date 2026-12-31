# 参与贡献

参阅仓库根目录的[贡献说明](https://github.com/redtidev1918/UEAgentDevKit/blob/main/CONTRIBUTING.md)、[安全政策](https://github.com/redtidev1918/UEAgentDevKit/blob/main/SECURITY.md)和 [MIT 许可证](https://github.com/redtidev1918/UEAgentDevKit/blob/main/LICENSE)。

## 开发与测试

- 在源码目录使用 `uv sync --locked` 建立独立环境，执行 `uv run pytest -q` 运行回归测试。
- 行为改动需同步更新回归测试、README、Skills 与中英双语文档站。

## 文档与 CLI 参考

- 每个中文站内页面需保持对应的英文版本（`docs/en/`）。
- 修改页名或侧栏后，使用 [docsite](https://github.com/redtidev1918/docsite) 运行 `update`、`check`、`navcheck` 和 `build`。
- 新增或修改 CLI 参数后，重新生成 CLI 帮助参考文档。

## 文档知识边界与收录原则

先写清工具怎么用，再补工程经验。写一条经验之前，先确认它是通用做法、特定版本的适配，还是只有一次运行能证明。按下面五类收录，不把一次实测写成默认规则。

1. **通用原则**（长期稳定，不绑定某块磁盘、引擎小版本或单一游戏）
2. **标准工作流程**（可复用，写清输入、步骤、输出与验收条件）
3. **平台与版本适配**（必须标注适用操作系统、引擎版本与前置条件）
4. **故障案例**（记录现象、环境、排查与结果；根因未知时明确标注，不反向决定通用规范）
5. **实测证据**（保留原始数据与日期环境，不将单次测量包装成普遍规律）

| 核心文档 | 职责边界 |
| --- | --- |
| `README.md` / `QUICKSTART.md` | 产品定位、安装入口与最短可用流程 |
| `Guides/HYGIENE.md` | 工程安全、磁盘预算、存储迁移与恢复的通用规范 |
| `Guides/ENVIRONMENT.md` | 系统环境、工具链、文件关联与平台配置 |
| `Guides/DIAGNOSTICS.md` | 出现具体故障时的定位方法与排障路由 |
| `Reference/COMPATIBILITY.md` | 实际测试过的系统、引擎与 Provider 能力边界 |
| `Reference/ACCEPTANCE_HISTORY.md` | 历史实测数据与实机验收记录 |

收录新经验前依次确认：这是普遍规律还是单项目特例？是否有跨环境证据？适用条件是否明确？能否形成可重复步骤？应保留为案例还是抽象为工具能力？

## 性能工具的职责 {#performance-tooling}

从 0.15.0 起，UE 负责采集 Trace，Unreal Insights 负责导出事件。汇总统计表丢失了事件发生的先后关系。`ueagent perf` 直接读取带起止时间的 CSV，定位目标帧、合并重叠的等待区间，并检查[前后对照](Guides/DIAGNOSTICS.md#performance-comparison)的条件。这个过程可以离线重复，也无需另写 Trace 解析器。

贡献者用小型合成数据测试跨边界等待、缺失事件、重复样本和不同实验条件。各项目保留原始 Trace、导出文件、失败样本、场景、玩法断言和回归阈值。只有采集反复阻碍复现时才考虑封装采集。扩展到 GPU 前，先验证对应轨道、时钟和区间在不同项目里的含义。

## 构建调度与诊断的职责 {#build-monitoring}

操作系统管理内存，UBT 调度编译。DevKit 默认沿用引擎配置。只有用户明确指定的并发限制才会改变传给 UBT 的上限。DevKit 检查工程身份、写入冲突和磁盘空间，单独核验用例与实际加载的产物。内存监测只提供诊断。代码、脚本和 Skill 都不得根据内存读数拒绝任务、强停、加锁、重试或要求审批。

修改这条路径时，测试应向真实子进程的监测器提供模拟读数，覆盖内存骤降、持续压力、旧配置和探针故障。核对原始退出码和下一次启动。普通编译错误、已确认退出的取消和验收失败均无需解锁。另测失联与整机冻结报告。Windows 实测优先复用增量目标。不要人为耗尽内存、清缓存或干预其他应用。

## 发布前逐项核对

**共用的 UE 执行流程以 Windows 实测为准。** 维护者在 Windows 上验证受影响的操作，有条件时再用 Mac 补测。缺少 Mac 实测不阻塞这类改动的开发、合并或发版，也无需逐版申请豁免。

维护者先比较上一稳定版和候选提交，再按功能选择测试。一项改动涉及多类功能时，维护者要合并检查项。Mac 专属功能和新增的 Mac 兼容性声明仍按下表单独验证。

| 改动 | 发布前要验证什么 | 哪些平台需要实机 |
| --- | --- | --- |
| 只改文档或翻译 | 核对中英文内容、链接和站点构建，检查已触发的 CI | 无需启动 UE |
| 离线工具、CLI 帮助、版本输出 | 使用代表性输入和失败样本测试结果与退出码。例如，修改 `perf compare` 时要检查条件不一致的 CSV 会被拒绝 | 无需启动 UE |
| 单个平台的功能 | 在受影响的平台复现操作并检查结果。例如，修改 Windows 窗口采集就检查 Windows 录制，修改 Mac 音频采集就检查 Mac 音轨 | 只测受影响的平台和功能，无需为录制重编 UE |
| 两端共用的 UE 执行流程 | 修改构建调度就验证实际构建和资源计划。修改编辑器启动、自动化或模块身份判断就验证相应的运行结果和失败分支 | Windows 实机必测，Mac 有条件时补测 |
| 新增或扩大兼容性声明 | 按拟支持的系统、引擎版本和功能复现用户操作 | 每项新声明都需要对应环境的实测证据 |

代码发布仍保留 [Windows CI](https://github.com/redtidev1918/UEAgentDevKit/blob/main/.github/workflows/ci.yml) 和 [macOS CI](https://github.com/redtidev1918/UEAgentDevKit/blob/main/.github/workflows/macos.yml)。Apple Silicon 运行器检查安装、CLI 和 Python 测试。它没有启动 UE。维护者还要核对版本号、锁文件、变更记录、CLI 帮助、双语站点、随包 Skills 和参考文件。沿用远端发布流程检查 wheel、sdist、校验和及回退到上一稳定版的步骤。

发布说明要分平台写清改动、已测范围和缺口。例如，共用的编辑器启动流程只在 Windows 上通过时，维护者可以照常发版，并注明「Windows 已验证，Mac 未实测」。Windows 结果和 macOS CI 都不能证明 Mac 上的 UE 行为。与改动无关的检查标为「不适用」。已知失败要保留失败结果，单独评估影响。

涉及 UE 时，维护者遵守[构建资源检查](Guides/HYGIENE.md#build-resources)，记录候选提交、引擎版本、测试宿主、资源计划、运行目录、退出码和判定结果。归档中的历史豁免只适用于各自版本。

分别核对用例完整性和产物来源。发布流程明确要求两项时，给 `run` 和[离线复核](Agent/VERIFICATION.md#strict-automation)都加上 `--expect-tests expected.json --strict-identity`。旧发布脚本如果只传入清单，必须补上严格核验选项。日常功能检查允许来源为 `UNVERIFIED`。已确认的产物冲突在两种模式下都不能通过。不要为改变身份判定而强制冷构建。

## 0.14.0 历史验收范围

旧版发版清单已[归档到 GitHub](https://github.com/redtidev1918/UEAgentDevKit/blob/dc29d808f00e03c8d84255cbc05df030ec8e713d/docs/CONTRIBUTING.md#L71-L86)。发新版本请用[当前检查表](#before-release)。

## 0.14.1 验收误报修复（2026-12-15） {#native-acceptance-0141}

<a id="实现与证据"></a>
<a id="_0-14-1-严格验收"></a>

[原排查记录和验收表](https://github.com/redtidev1918/UEAgentDevKit/blob/dc29d808f00e03c8d84255cbc05df030ec8e713d/docs/CONTRIBUTING.md#L87-L124) 使用的是 0.14.1 当时的参数语义。当前版本请看[严格 Automation 验收](Agent/VERIFICATION.md#strict-automation)：`--expect-tests` 检查必跑用例，`--strict-identity` 核对产物来源。
