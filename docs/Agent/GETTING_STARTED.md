# Agent 指南

先读取工程规则与上次交接，定位 .uproject、版本、决定行为的地图或类，并确定哪一项观测能证明成功。工程或引擎身份不清时运行 `ueagent doctor --project MyGame.uproject`。

| 当前任务 | 加载的 Skill | 结束条件 |
| --- | --- | --- |
| 实施改动 | ue-development-workflow | 真实消费者表现出目标变化。 |
| 读取或编辑资产 | ue-editor-connection | 工程、PID、Provider 和指定读回一致。 |
| 测试或复现缺陷 | ue-automation-evidence | 具名测试报告或游戏状态回答了问题。 |
| 大构建、录制或清理 | ue-project-hygiene | 目标卷预算与所需恢复检查通过。 |

执行 `ueagent setup --skills-dir "客户端的 Skills 目录"` 并重载客户端。安装器保留现有自定义 Skill。遇到冲突时先安装到临时目录，比较差异并合并有意的本地修改。

原生接口够用时直接调用。低频步骤见[诊断](../Guides/DIAGNOSTICS.md)、[媒体](../Guides/MEDIA.md)、[编辑器](../Guides/MCP.md)和[工程治理](../Guides/HYGIENE.md)。发行包的 `share/ueagentdevkit/manual` 附带所引用的英文操作指南。在安装该包的 Python 环境中执行下列命令即可找到文件。

~~~powershell
python -c "from importlib.metadata import distribution; d=distribution('ueagentdevkit'); print(*(d.locate_file(p) for p in d.files if '/manual/' in str(p)), sep='\n')"
~~~

使用 uv tool 时，解释器位于 `(uv tool dir)/ueagentdevkit/Scripts`。按 Development、Diagnosis、Release 选择验证深度。在游戏交接中记录实测结论、证据位置、版本和下一个待解问题。[验证模式](VERIFICATION.md)
