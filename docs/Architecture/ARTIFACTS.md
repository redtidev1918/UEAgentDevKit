# 自动化证据与恢复

每次调用 `execute` 都会生成新目录，把调用记录、环境、命令和日志放在一起。核对时打开本次目录，避免读到上一次报告。NullRHI 可以跑断言，适合查状态值；要判断画面、实际输入、响应时机或声音，还得看对应的运行证据。

## 原生模块的证据保留 {#native-identity}

日常运行保留 `result.json` 和 `Automation/index.json`。前者记录执行阶段和一次模块路径快照，后者列出 UE 报告的用例。排查冲突时，比较 `artifact.module_paths` 和 `artifact.loaded_paths`。快照可能漏掉稍后加载的模块。这只会留下 `UNVERIFIED`，不影响已通过的功能用例。日常运行不计算 DLL 哈希，也不写入严格身份凭据。

选择[严格身份核验](../Agent/VERIFICATION.md#strict-automation)后，保留原运行目录和首次建立绑定的运行目录。`artifact.json` 的 `source_run` 指向这份原始证据。`NativeBindings` 只负责查找记录。单独复制索引或报告无法恢复完整的构建与加载证据。

## 媒体证据与帧序列

最终视频、结构化记录和原始采集材料承担不同职责。保留最终 MP4/MKV、JSON/JSONL、关键日志、脚本、输入配置和验收记录。每个连续帧序列至少保留首、中、尾代表帧，并补充所有解释问题发生过程所需的事件帧；记录样本与原始帧号、时间戳及路径的对应关系。只有最终成片完整解码且摘要核对通过、事件证据已保留、后续分析不再依赖原始帧时，才可删除冗余帧。

不要按扩展名直接认定临时产物可删除。UTrace 可能是唯一的 Insights 性能证据，BGRA 可能是唯一原始采集，PDB 对应特定构建，EXE/PAK/UCAS/UTOC 可能属于当前可运行包。Intermediate 与 DDC 通常可重建，但清理前要停止写入者；插件二进制、唯一实验输入和 Saved 中的自动保存、崩溃报告应单独判断。清理记录应区分逻辑删除量与卷上实际释放空间。

治理侧先区分正式源码、资产、唯一证据与可再生成数据。LFS 指针记录预期对象标识，远端恢复需验证实际对象内容。归档、校验、恢复和释放是独立步骤，可参考 [`Tools/Hygiene/recovery.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/Hygiene/recovery.py) 与 [`Tools/Hygiene/lifecycle.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/Hygiene/lifecycle.py)。失败或扫描不完整时保留源数据并定位原因。
