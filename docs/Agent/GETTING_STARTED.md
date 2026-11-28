# Agent 接入与 Skills

在候选包中运行 `ueagent setup --skills-dir "客户端的 Skills 目录"`，然后重载客户端。可安装编辑器连接、自动化证据和工程治理三个技能。使用已发布的 0.2.0 时，可以从[源码](https://github.com/redtidev1918/UEAgentDevKit/tree/main/Skills)复制所需目录。

`ue-automation-evidence` 适合运行已知用例与复核报告。先确认工程绝对路径、目标、测试名和退出条件，运行 `doctor` 后使用 [原生测试流程](/Tutorials/FIRST_AUTOMATION.md)。`ue-project-hygiene` 适合预检空间和只读审计。遇到 Blueprint、UMG 等编辑操作时，先用 [MCP 文档](https://redtidev1918.github.io/unreal-editor-mcp/)识别并核对提供方。
