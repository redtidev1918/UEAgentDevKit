# Agent 接入与 Skills

用 [公开源码](https://github.com/redtidev1918/UEAgentDevKit/tree/main/Skills) 中的两个目录作为 Skill 来源。把所需目录完整复制到你的 Agent 客户端支持的 Skills 目录后重载。也可以直接把 `SKILL.md` 提供给当前会话。wheel 安装 CLI，Skill 需要单独取得。

`ue-automation-evidence` 适合运行已知用例与复核报告。先确认工程绝对路径、目标、测试名和退出条件，运行 `doctor` 后使用 [原生测试流程](/Tutorials/FIRST_AUTOMATION.md)。`ue-project-hygiene` 适合预检空间和只读审计。遇到 Blueprint、UMG 等编辑操作时，先用 [MCP 文档](https://redtidev1918.github.io/unreal-editor-mcp/)识别并核对提供方。
