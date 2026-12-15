# Agent 指南

开始任务前，先读取工程规则与上次交接，确认 `.uproject`、代码版本、负责目标行为的地图或类，以及能证明成功的观测手段。工程或引擎身份不清时，先运行 `ueagent doctor --project MyGame.uproject`。

## 按任务选择 Skill

| 当前任务 | 加载的 Skill | 结束条件 |
| --- | --- | --- |
| 实施改动 | `ue-development-workflow` | 真实消费者表现出目标变化。 |
| 读取或编辑资产 | `ue-editor-connection` | 工程、PID、Provider 和指定读回一致。 |
| 测试或复现缺陷 | `ue-automation-evidence` | 具名测试报告或游戏状态回答了问题。 |
| 构建、录制或清理 | `ue-project-hygiene` | 输出卷预算与所需恢复检查通过。Windows 和 macOS 构建还须符合[构建护栏](../Guides/HYGIENE.md#build-resources)。 |

## 安装 Skills

将内置 Skills 安装到客户端的 Skills 目录后，重新加载客户端：

```sh
ueagent setup --skills-dir "<客户端的 Skills 目录>"
```

升级时，用新版 CLI 将 Skills 安装到空的暂存目录，按内容或 SHA-256 与仓库同版本的 `SKILL.md` 核对。安装器会拒绝覆盖内容不同的文件。保留自定义修改，备份已安装版本，审阅并合入改动后再替换。确认是未定制的旧版 Skill 后，可先移走对应目录，再重新运行 setup。

安装器会保留现有自定义 Skill。遇到冲突时先安装到临时目录，比较差异并合并有意的本地修改。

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
