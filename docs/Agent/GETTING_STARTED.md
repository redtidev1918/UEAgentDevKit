# Agent 指南

想让 Agent 按你的 UE 工程规则办事，用 Skills。想让它读运行中的编辑器，再配 [MCP](../Guides/MCP.md)。如果只是想知道 DevKit 能不能跑起来，先走[一次原生测试](../QUICKSTART.md)，不用先装全局指令。

开始任务时，让 Agent 先读工程规则和交接，报出目标 `.uproject` 与代码版本，再指出负责目标行为的地图或类。接下来定一个能检验结果的观察点，例如报告里哪条断言必须通过。还不清楚用的是哪个工程或引擎，先运行 `ueagent doctor --project MyGame.uproject`。

## 按任务选择 Skill

| 当前任务 | 加载的 Skill | 结束条件 |
| --- | --- | --- |
| 实施改动 | `ue-development-workflow` | 真实消费者表现出目标变化。 |
| 读取或编辑资产 | `ue-editor-connection` | 工程、PID、Provider 和指定读回一致。 |
| 测试或复现缺陷 | `ue-automation-evidence` | 具名测试报告或游戏状态回答了问题。 |
| 构建、录制或清理 | `ue-project-hygiene` | 输出卷预算与所需恢复检查通过。Windows 和 macOS 构建还须符合[构建护栏](../Guides/HYGIENE.md#build-resources)。 |

## 安装 Skills

### 为当前用户安装 {#global-setup}

首次安装用 [uv](https://docs.astral.sh/uv/) 执行第一行。只用 CLI 时到此即可。后两行演示通用安装和状态检查。需要 Codex 引导或其他目录时，按下表替换后两行。无需管理员权限或已打开的编辑器。

```sh
uv tool install ueagentdevkit
ueagent setup --global
ueagent setup --global-status
```

`--global` 默认安装到用户级 Skills 目录，仅在笔记缺失时创建 `EXPERIENCE.md`。安装器不会向游戏工程写入文件，也不会主动修改 IDE 或 Agent 指令。各客户端自行决定能否发现 Skills、何时调用和读取笔记。

| 选择 | 安装或修复 | 只读检查 | 移除 |
| --- | --- | --- | --- |
| 通用 | `ueagent setup --global` | `ueagent setup --global-status` | `ueagent setup --remove-global` |
| 同时启用 Codex 全局引导 | `ueagent setup --global --codex` | `ueagent setup --global-status --codex` | `ueagent setup --remove-global --codex` |
| 自选用户目录 | `ueagent setup --global --skills-dir "DIR"` | `ueagent setup --global-status --skills-dir "DIR"` | `ueagent setup --remove-global --skills-dir "DIR"` |

将 `DIR` 替换为客户端实际加载的用户目录绝对路径。`--codex` 使用默认 Skills 目录，不能与 `--skills-dir` 一起使用。三项操作沿用同一行的选项。状态中的 `version` 和 `installation` 标明实际工具版本与位置。`skills_dir`、`skills` 和 `experience` 分别列出安装目录、各 Skill 的状态和笔记路径。

| 默认位置 | Windows | macOS |
| --- | --- | --- |
| Codex 指令目录（仅 `--codex`） | `%USERPROFILE%\.codex` | `~/.codex` |
| 用户级 Skills | `%USERPROFILE%\.agents\skills` | `~/.agents/skills` |
| 本机笔记 | `%LOCALAPPDATA%\UEAgentDevKit\EXPERIENCE.md` | `~/.config/UEAgentDevKit/EXPERIENCE.md` |

### Codex 可选引导

选择 `--codex` 时，使用与 Codex 相同的系统账户。如设置了 `CODEX_HOME`，请使用与客户端相同的绝对路径。该变量只改变表中的指令目录。Codex 优先读取该目录下非空的 `AGENTS.override.md`，否则读取 `AGENTS.md`。安装器检查这两个文件。重新运行 `ueagent setup --global --codex` 时，安装器将完整的受管理区块移到 `instructions` 指向的生效文件。卸载时，安装器会从两处移除未修改的区块，保留用户的文字并报告冲突。

Codex 在启动时合并[全局和项目指令](https://learn.chatgpt.com/docs/agent-configuration/agents-md)，并从用户目录发现 [Skills](https://learn.chatgpt.com/docs/build-skills)。新开一次会话，即使新工程没有 `AGENTS.md`，也能使用相同工作流。引导要求 Agent 仅在 UE 或 DevKit 任务中参考本机笔记。

### 编辑本机笔记

要手动修订笔记，用文本编辑器打开状态中列出的 `EXPERIENCE.md`，核对最新内容，补上日期、适用条件和证据位置，把尚未验证的建议单独列出。每台电脑各存一份，详细规则见[本机开发经验](../Guides/HYGIENE.md#machine-experience)。笔记缺失或不可写时继续工作。历史建议不会调整编译并发、修改系统设置或增加审批。

### 升级和修复 {#global-upgrade}

`uv` 更新工具包后，用户目录中的文件需要单独同步。以下为通用安装示例。使用其他选项时，换成上表同一行的安装和检查命令。

```sh
uv tool upgrade ueagentdevkit
ueagent setup --global
ueagent setup --global-status
```

只需修复缺失的 Skill、笔记或可选引导区块时，跳过 `uv` 升级。重复执行不会叠加引导区块或重置已有笔记。遇到旧版 `~/.codex/skills` 或自定义内容时，先看[迁移与冲突处理](../Guides/DIAGNOSTICS.md#global-setup)。

### 移除集成 {#remove-global}

按上表选择与安装方式对应的移除命令，例如 `ueagent setup --remove-global --codex`。这条命令只移除受管理的 Skills 和对应的引导区块，保留其他指令、`EXPERIENCE.md`、`storage.json` 及 `Resources` 任务历史。CLI 仍可使用。若还要移除工具包，在检查移除结果后运行 `uv tool uninstall ueagentdevkit`。

### 仅复制 Skills {#manual-skills}

如需沿用旧版手动安装方式，只指定客户端的 Skills 目录。复制后重新加载客户端。

```sh
ueagent setup --skills-dir "<客户端的 Skills 目录>"
```

此命令只复制 Skills，不写入 Codex 全局指令或初始化笔记。遇到内容不同的文件会拒绝覆盖。升级时先安装到空的临时目录，备份旧文件，逐份比较 `SKILL.md` 并合并要保留的改动。这类手动副本由你维护。

## 查找随包附带的指南

原生接口够用时直接调用。低频步骤见[诊断](../Guides/DIAGNOSTICS.md)、[媒体](../Guides/MEDIA.md)、[编辑器](../Guides/MCP.md)和[工程治理](../Guides/HYGIENE.md)。

发行包的 `share/ueagentdevkit/manual` 附带所引用的英文操作指南。在安装该包的 Python 环境中执行以下命令即可定位文件：

```powershell
python -c "from importlib.metadata import distribution; d=distribution('ueagentdevkit'); print(*(d.locate_file(p) for p in d.files if '/manual/' in str(p)), sep='\n')"
```

使用 `uv tool` 安装时，Windows 解释器位于 `(uv tool dir)/ueagentdevkit/Scripts`，macOS 位于 `(uv tool dir)/ueagentdevkit/bin`。

## 验证深度与交接

按 Development、Diagnosis、Release 选择验证深度，详见[验证模式](VERIFICATION.md)。任务结束时，在游戏工程的交接文档中记录实测结论、证据位置、代码版本和下一个待解问题。

凡是决定让工作排队、冻结变更、采用绕行方案或暂缓任务，都要写明可核实的解除条件。交接时核对条件是否已经满足。一旦满足，主动重估并报告依据、最新结论和下一步，再决定是否延续原安排。
