# 自动化证据与恢复

`execute` 为每轮分配新目录，写 invocation、环境、命令及日志。独立运行目录避免误读上次结果。NullRHI 会运行断言，因此适合验证明确状态。画面、真实输入、响应节奏与声音需要实际运行证据。

## 媒体证据与帧序列

最终视频、结构化记录和原始采集材料承担不同职责。保留最终 MP4/MKV、JSON/JSONL、关键日志、脚本、输入配置和验收记录。每个连续帧序列至少保留首、中、尾代表帧，并补充所有解释问题发生过程所需的事件帧；记录样本与原始帧号、时间戳及路径的对应关系。只有最终成片完整解码且摘要核对通过、事件证据已保留、后续分析不再依赖原始帧时，才可删除冗余帧。

不要按扩展名直接认定临时产物可删除。UTrace 可能是唯一的 Insights 性能证据，BGRA 可能是唯一原始采集，PDB 对应特定构建，EXE/PAK/UCAS/UTOC 可能属于当前可运行包。Intermediate 与 DDC 通常可重建，但清理前要停止写入者；插件二进制、唯一实验输入和 Saved 中的自动保存、崩溃报告应单独判断。清理记录应区分逻辑删除量与卷上实际释放空间。

治理侧先区分正式源码、资产、唯一证据与可再生成数据。LFS 指针记录预期对象标识，远端恢复需验证实际对象内容。归档、校验、恢复和释放是独立步骤，可参考 [`Tools/Hygiene/recovery.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/Hygiene/recovery.py) 与 [`Tools/Hygiene/lifecycle.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/Hygiene/lifecycle.py)。失败或扫描不完整时保留源数据并定位原因。
