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

UEAgentDevKit 首先是开发工具，其次才是工程知识库。写作与审校时明确区分五类知识，不把单次特定环境经历直接写成普遍规范：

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

## 0.14.0 发布计划与维护范围

本次直接以 `0.14.0` 正式版为目标，回退基线为 `0.13.2`。发布前请逐项记录候选提交、环境、结果及证据链接。

**仅限 0.14.0 的豁免**　本次免做 Windows x64 与 Apple Silicon macOS 的真实 UE 构建验收。两个平台在实际 UE 构建中的并发限制是否生效、系统负载表现如何，均未验证。公开发布说明须披露这些未验项。后续版本不继承此次豁免。

- [ ] Windows x64 与 Apple Silicon macOS 的自动化测试和 CI 均通过。
- [ ] 模拟异常中断并重新启动工具，确认不会自动重试高风险构建。另测普通编译失败与用户取消，无需复现整机冻结。
- [ ] 按[兼容性矩阵](Reference/COMPATIBILITY.md)回归 UE 5.8、5.9 已支持的 CLI、MCP、诊断和录制流程，记录差异与未测项。
- [ ] 核对中英文文档站、随包 Skill 和 CHANGELOG，区分操作建议、工具实际执行的限制及实机验证范围。
- [ ] 从候选版回退到 `0.13.2`，核对 CLI 版本并验证原有工作流可用。

发布说明只描述已验证的风险控制效果。Windows 整机冻结的根因尚未确认。

计划从 `0.14.x` 起以维护为主，优先处理 UE 版本兼容、MCP 集成、构建稳定性与资源管理、缺陷修复和安全更新，暂缓新增大型功能模块。
