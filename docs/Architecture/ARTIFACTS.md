# 自动化证据与恢复

`execute` 为每轮分配新目录，写 invocation、环境、命令及日志。独立运行目录避免误读上次结果。NullRHI 会运行断言，因此适合验证明确状态。画面、真实输入、响应节奏与声音需要实际运行证据。

治理侧先区分正式源码、资产、唯一证据与可再生成数据。LFS 指针记录预期对象标识，远端恢复需验证实际对象内容。归档、校验、恢复和释放是独立步骤，可参考 [`Tools/Hygiene/recovery.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/Hygiene/recovery.py) 与 [`Tools/Hygiene/lifecycle.py`](https://github.com/redtidev1918/UEAgentDevKit/blob/main/Tools/Hygiene/lifecycle.py)。失败或扫描不完整时保留源数据并定位原因。
