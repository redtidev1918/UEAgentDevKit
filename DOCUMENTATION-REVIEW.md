# UEAgentDevKit 双语文档站校阅

基线 `c7eab166a32ccc58d1e2d7a2cf3b2c658fcc3107`。覆盖 42 个发布 Markdown 页面和 2 份导航源。CLI 帮助的大段生成输出在中英文相同。历史实测仅核对既有记录和结论边界。

未重跑 Unreal、Android、OBS 或插件实机。没有应用代码、发布包或部署配置改动。

| 文件 | 核对内容 | 依据 | 处理 |
| --- | --- | --- | --- |
| `docs/Agent/GETTING_STARTED.md` | Skills 安装、配置、升级及卸载 | Tools/setup.py、Skills、pyproject.toml | 保留；保留技能与编辑器连接分工 |
| `docs/Agent/VERIFICATION.md` | 用例完整、严格来源、实测边界 | Tools/report.py、Tools/artifact_identity.py、实机记录 | 保留；不扩大验证声明 |
| `docs/Architecture/ARTIFACTS.md` | 产物、生命周期与可恢复性 | Tools/Hygiene/lifecycle.py、Tools/artifact_identity.py | 保留；保留不同证据层 |
| `docs/Architecture/OVERVIEW.md` | CLI、连接、运行与报告分层 | ueagent.py、Tools/connect_editor.py | 保留；保留分层 |
| `docs/CONTRIBUTING.md` | 贡献方法、CI、平台及历史豁免 | .github/workflows、Tests、历史记录 | 保留；豁免仍限于旧版本 |
| `docs/Guides/DIAGNOSTICS.md` | Trace 对照、诊断手段、Android 入口 | Tools/perf.py、Tools/optional_diagnostics.py、环境指南 | 已涵盖该措辞或入口，保留。 |
| `docs/Guides/ENVIRONMENT.md` | Win/Mac、Git LFS、Android | Tools/environment.py、Tools/Hygiene、既有平台记录 | 已改：区分 Android 实测与通用要求，补英译 |
| `docs/Guides/HYGIENE.md` | 构建/空间、迁移、Hook、删除门槛 | Tools/Hygiene、Hooks、Tests/Hygiene、迁移案例 | 保留；保留原有门槛和案例，不重跑迁移 |
| `docs/Guides/MCP.md` | 安装、注册、资产操作与连接身份 | Tools/connect_editor.py、Tools/provider、Tools/provider_install.py | 已涵盖该措辞或入口，保留。 |
| `docs/Guides/MEDIA.md` | 录屏、采集、平台与音频 | pyproject.toml、Tools/media.py、Tools/mac_capture.py、兼容性记录 | 已改：移除 macOS 旧版安装钉死；录制参数标为示例 |
| `docs/Guides/OFFSCREEN_CAPTURE.md` | 定步长与实时、证据及音频 | Tools/record.py、Tools/media.py、Capture | 保留；保留条件 |
| `docs/QUICKSTART.md` | 安装、doctor、原生用例和报告 | CLI、Tools/report.py | 已改：清除重复的 doctor 判读 |
| `docs/README.md` | 项目定位、安装入口、平台、许可 | pyproject.toml、平台矩阵 | 保留；保留首页，不塞教程 |
| `docs/Reference/ACCEPTANCE_HISTORY.md` | 旧版验收的条件及结论 | 页内提交、CI 和操作记录、FEATURE_PARITY | 保留；原始验收记录不改 |
| `docs/Reference/CLI.md` | 入口、帮助、退出码和报告 | 生成器、ueagent.py、Tools/report.py | 保留；保留生成段；双语生成正文相同 |
| `docs/Reference/COMPATIBILITY.md` | 当前能力、引擎和历史豁免 | 两平台实机记录、FEATURE_PARITY、pyproject.toml | 已改：当前矩阵在先，原锚点保留 |
| `docs/Reference/FEATURE_PARITY.md` | Windows/Mac 操作与平台证据 | 本页重启读回和插件版本证据 | 已改：更正 Niagara/UMG 摘要，不引申其他能力 |
| `docs/Reference/PROJECT_PROFILE.md` | 分模式默认采集、PIE、配置及保留磁盘 | Tools/scenario.py、Tools/project_profile.py、Tools/Hygiene/storage.py | 已改：订正媒体默认和 20 GiB 阈值 |
| `docs/Reference/WINDOWS_RUNTIME_REGRESSION.md` | Win64 实际测试、范围和限制 | 本页版本、工作流与操作记录 | 保留；不外推 macOS 或其他版本 |
| `docs/Tutorials/FIRST_AUTOMATION.md` | 示例工程、原生用例、报告验收 | Examples/BlankBlueprint、Tools/report.py | 保留；保留命令和报告边界 |
| `docs/_sidebar.md` | 双语目录和公开路径 | VitePress、docsite navcheck | 保留；保留次序 |
| `docs/download.md` | 版本、下载、平台 | 下载生成器、版本元数据 | 保留；保留生成页 |
| `docs/en/Agent/GETTING_STARTED.md` | Skills 安装、配置、升级及卸载 | Tools/setup.py、Skills、pyproject.toml | 保留；保留技能与编辑器连接分工 |
| `docs/en/Agent/VERIFICATION.md` | 用例完整、严格来源、实测边界 | Tools/report.py、Tools/artifact_identity.py、实机记录 | 保留；不扩大验证声明 |
| `docs/en/Architecture/ARTIFACTS.md` | 产物、生命周期与可恢复性 | Tools/Hygiene/lifecycle.py、Tools/artifact_identity.py | 保留；保留不同证据层 |
| `docs/en/Architecture/OVERVIEW.md` | CLI、连接、运行与报告分层 | ueagent.py、Tools/connect_editor.py | 保留；保留分层 |
| `docs/en/CONTRIBUTING.md` | 贡献方法、CI、平台及历史豁免 | .github/workflows、Tests、历史记录 | 保留；豁免仍限于旧版本 |
| `docs/en/Guides/DIAGNOSTICS.md` | Trace 对照、诊断手段、Android 入口 | Tools/perf.py、Tools/optional_diagnostics.py、环境指南 | 已改：补英文 Android 入口 |
| `docs/en/Guides/ENVIRONMENT.md` | Win/Mac、Git LFS、Android | Tools/environment.py、Tools/Hygiene、既有平台记录 | 已改：区分 Android 实测与通用要求，补英译 |
| `docs/en/Guides/HYGIENE.md` | 构建/空间、迁移、Hook、删除门槛 | Tools/Hygiene、Hooks、Tests/Hygiene、迁移案例 | 保留；保留原有门槛和案例，不重跑迁移 |
| `docs/en/Guides/MCP.md` | 安装、注册、资产操作与连接身份 | Tools/connect_editor.py、Tools/provider、Tools/provider_install.py | 已改：英文明确只跳过安装和注册，中文保留 |
| `docs/en/Guides/MEDIA.md` | 录屏、采集、平台与音频 | pyproject.toml、Tools/media.py、Tools/mac_capture.py、兼容性记录 | 已改：移除 macOS 旧版安装钉死；录制参数标为示例 |
| `docs/en/Guides/OFFSCREEN_CAPTURE.md` | 定步长与实时、证据及音频 | Tools/record.py、Tools/media.py、Capture | 保留；保留条件 |
| `docs/en/QUICKSTART.md` | 安装、doctor、原生用例和报告 | CLI、Tools/report.py | 已改：清除重复的 doctor 判读 |
| `docs/en/README.md` | 项目定位、安装入口、平台、许可 | pyproject.toml、平台矩阵 | 保留；保留首页，不塞教程 |
| `docs/en/Reference/ACCEPTANCE_HISTORY.md` | 旧版验收的条件及结论 | 页内提交、CI 和操作记录、FEATURE_PARITY | 保留；原始验收记录不改 |
| `docs/en/Reference/CLI.md` | 入口、帮助、退出码和报告 | 生成器、ueagent.py、Tools/report.py | 保留；保留生成段；双语生成正文相同 |
| `docs/en/Reference/COMPATIBILITY.md` | 当前能力、引擎和历史豁免 | 两平台实机记录、FEATURE_PARITY、pyproject.toml | 已改：当前矩阵在先，原锚点保留 |
| `docs/en/Reference/FEATURE_PARITY.md` | Windows/Mac 操作与平台证据 | 本页重启读回和插件版本证据 | 已改：更正 Niagara/UMG 摘要，不引申其他能力 |
| `docs/en/Reference/PROJECT_PROFILE.md` | 分模式默认采集、PIE、配置及保留磁盘 | Tools/scenario.py、Tools/project_profile.py、Tools/Hygiene/storage.py | 已改：订正媒体默认和 20 GiB 阈值 |
| `docs/en/Reference/WINDOWS_RUNTIME_REGRESSION.md` | Win64 实际测试、范围和限制 | 本页版本、工作流与操作记录 | 保留；不外推 macOS 或其他版本 |
| `docs/en/Tutorials/FIRST_AUTOMATION.md` | 示例工程、原生用例、报告验收 | Examples/BlankBlueprint、Tools/report.py | 保留；保留命令和报告边界 |
| `docs/en/_sidebar.md` | 双语目录和公开路径 | VitePress、docsite navcheck | 保留；保留次序 |
| `docs/en/download.md` | 版本、下载、平台 | 下载生成器、版本元数据 | 保留；保留生成页 |
