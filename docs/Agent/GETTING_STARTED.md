# Agent 接入与 Skills

先确定当前工程、目标构建和要验证的行为。索引 C++、分析卡顿、检查联机、资产或录像时，按问题选择[运行诊断](../Guides/DIAGNOSTICS.md)中的一条路径。在切换任务前留下观察结果与复现命令。

运行 `ueagent setup --skills-dir "客户端的 Skills 目录"`，然后重载客户端。源码、wheel 和源码发行包均提供以下四个技能。

升级 DevKit 后再次运行安装命令即可补齐缺失项。已有同名文件内容不同时，先安装到临时目录，比较差异并合并项目自定义内容，再重载客户端。

日常开发默认使用 **Development** 模式，只跑与当前改动直接相关的构建、定向测试和轻量 PIE 验证，不把全部工具当成必做清单。

- `ue-development-workflow` 用于选择正式功能、验证真实入口并留下开发断点。优先使用合适的 UE 原生能力与唯一的配置来源。项目 `AGENTS.md` 决定具体门禁；模块替换和 Learning First 按需启用，Multiplayer First 只适用于明确的多人项目。
- `ue-automation-evidence`：按 Development / Diagnosis / Release 模式选择定向测试、解耦 Scenario 或按需录像，详见 [工作模式与验收](/Agent/VERIFICATION.md) 和 [原生测试流程](/Tutorials/FIRST_AUTOMATION.md)。
- `ue-editor-connection`：目标环境未变化时直接复用已有 Editor 连接和 `--endpoint`，按需指定 `--capability` 与 `--no-install`，详见 [MCP 文档](https://redtidev1918.github.io/unreal-editor-mcp/)。
- `ue-project-hygiene`：在大体积构建、复制、录像前执行空间预检，在清理或里程碑节点执行只读审计。
