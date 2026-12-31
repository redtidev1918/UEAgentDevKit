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

涉及 UE 时，维护者遵守[构建资源检查](Guides/HYGIENE.md#build-resources)，记录候选提交、引擎版本、测试宿主、资源计划、运行目录、退出码和判定结果。下文的历史豁免只适用于各自版本。

分别核对用例完整性和产物来源。发布流程明确要求两项时，给 `run` 和[离线复核](Agent/VERIFICATION.md#strict-automation)都加上 `--expect-tests expected.json --strict-identity`。旧发布脚本如果只传入清单，必须补上严格核验选项。日常功能检查允许来源为 `UNVERIFIED`。已确认的产物冲突在两种模式下都不能通过。不要为改变身份判定而强制冷构建。

## 0.14.0 历史验收范围

本次直接以 `0.14.0` 正式版为目标，回退基线为 `0.13.2`。发布前请逐项记录候选提交、环境、结果及证据链接。

**仅限 0.14.0 的豁免**　本次免做 Windows x64 与 Apple Silicon macOS 的真实 UE 构建验收。两个平台在实际 UE 构建中的并发限制是否生效、系统负载表现如何，均未验证。公开发布说明须披露这些未验项。后续版本不继承此次豁免。

- [ ] Windows x64 与 Apple Silicon macOS 的自动化测试和 CI 均通过。
- [ ] 模拟异常中断并重新启动工具，确认不会自动重试高风险构建。另测普通编译失败与用户取消，无需复现整机冻结。
- [ ] 按[兼容性矩阵](Reference/COMPATIBILITY.md)回归 UE 5.8、5.9 已支持的 CLI、MCP、诊断和录制流程，记录差异与未测项。
- [ ] 核对中英文文档站、随包 Skill 和 CHANGELOG，区分操作建议、工具实际执行的限制及实机验证范围。
- [ ] 从候选版回退到 `0.13.2`，核对 CLI 版本并验证原有工作流可用。

发布说明只描述已验证的风险控制效果。Windows 整机冻结的根因尚未确认。

计划从 `0.14.x` 起以维护为主，优先处理 UE 版本兼容、MCP 集成、构建稳定性与资源管理、缺陷修复和安全更新，暂缓新增大型功能模块。

## 0.14.1 验收误报修复（2026-12-15） {#native-acceptance-0141}

本次采用 `1f43c24` 的验收结果。Windows 本地全量测试 233 项通过、14 项跳过，Windows CI 通过。首次启动编辑器生成了 `Config/DefaultInput.ini`，构建输入发生变化，严格判定为 `UNVERIFIED`。在新测试工程构建前准备该文件后，UE 5.9 的原生用例通过，实际加载模块与构建产物一致。详见[分平台记录](Reference/COMPATIBILITY.md#strict-0141)。该候选的 macOS CI 因运行器容量不足未执行，Apple Silicon 真实 UE 未验证。仅 0.14.1 豁免这两项。

**历史复现。** 基线为 `main@6696469abf00d2b8da2566e08724ff5a0624a8da`，发布标签 `v0.14.0` 指向 `3b83530`。最初只运行了下面的 Python 最小示例，未启动 UE。用例名是缩短后的示例，未使用游戏资产。

```python
from Tools.report import summarize

expected = ["Water.Spray", "Water.HistoricalVortex"]
report = {"tests": [{"fullTestPath": expected[0], "state": "Success"}]}
print(summarize(report, "Water"))
```

实际输出为 `PASS`，计数为 1。旧接口只知道选择器，不知道第二项应当执行。单项通过无法证明完整性。

### 实现与证据

- `ueagent.py` 的 `execute` 和 `_execute` 依次执行资源规划、按需增量构建、启动编辑器、读取本轮 `Automation/index.json`，再写入 `result.json` 和 `report.md`。现有运行目录带时间及随机标识。缺报告通常为 `ERROR`，日志明确无匹配时为 `NOT_RUN`。
- `Tools/report.py` 的 `summarize` 分别记录逐项结果、清单完整性和产物身份。不带清单的离线 `check-report` 保留 `verdict` 的原有语义。
- `Tools/artifact_identity.py` 在同一运行目录记录构建输入、产物和 Editor 实载模块。检查 Windows 与 Mac 工程声明的原生模块。没有可靠凭据或无法观察加载时保留 `UNVERIFIED`。

### 0.14.1 严格验收

0.14.1 的 `--expect-tests` 同时启用了严格身份核验。离线核对时用 `--evidence` 指向原运行目录。清单只计本轮报告内全名相符且已结束的用例。发现列表、前缀、相似日志、跳过或未结束均不能补足清单。

产物证据应覆盖工程与工作树、目标与配置、引擎、构建时绑定的输入摘要、产物、本轮实际程序和相关模块。列明覆盖范围、原因及证据路径。禁止在增量构建后用当前源码和现存 DLL 的摘要补造绑定。Git SHA、UBT 成功、时间戳、路径或文件存在均不能单独证明身份。

| 回归场景 | 严格判定要求 |
| --- | --- |
| 只完成 Spray | 列出缺失的 HistoricalVortex，完整性为 `INCOMPLETE` |
| 两项通过，实际加载已确认的旧模块 | 保留原始通过，产物为 `STALE` |
| SHA 相同，源码有未编译本地改动 | 可靠绑定证明摘要不符时为 `STALE`，无证据时为 `UNVERIFIED` |
| 工作树正确，加载路径证实 DLL 来自错误目录 | `STALE` |
| 缓存来源未知、记录过期或无法观察实际加载 | `UNVERIFIED`，严格调用非零退出 |
| 本轮两项完成且通过，产物证据完整 | 产物为 `VERIFIED`，运行正常才允许最终 `PASS` |

还要覆盖零目标执行（`NOT_RUN`）、无效清单、跳过、未结束、旧报告、旧调用兼容和多重问题。实际失败始终保留 `FAIL`，同时记录其他原因。严格模式只有最终通过才返回 0。
