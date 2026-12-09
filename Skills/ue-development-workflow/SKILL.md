---
name: ue-development-workflow
description: Choose the next implementation and acceptance check when changing gameplay, assets or project code in Unreal Engine.
---

# Deliver a gameplay change

Read the game's handoff and find the actual .uproject, map and consumer. On first use, run `ueagent doctor --project MyGame.uproject` and compare the resolved project and engine with the intended build. Reuse that identity until the environment changes.

For Apple Silicon, select the Mac UE root with `--engine` or `UE5_ROOT`, then use `ueagent run --native` for focused validation. Check `missing` before building and use the platform table to choose supported workflows. The Apple Silicon acceptance scope is the bundled TestHost with UE 5.8.4 using Editor Automation / NullRHI.

Start with the failing behavior. Before custom implementation, compare official UE facilities, platform APIs and mature open-source tools against the acceptance requirements; record why existing options do not fit. Prefer a mature solution when it meets the requirement. Use source and UBT for C++, an attributed editor provider for authored assets, and the game's own input and assertions for behavior. Validate a short end-to-end sample before scaling up. Compare a known failing case with the same case after the change. A build alone verifies compilation.

Stop when the affected consumer passes the project's acceptance check. Save the revision, input, report, remaining uncertainty and one resume step. For a port or learning project, follow its existing upstream provenance and editable-asset requirements.

[Repeat a project diagnosis](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/DIAGNOSTICS.html). The installed distribution also includes `share/ueagentdevkit/manual/Guides/DIAGNOSTICS.md`.

For Mac viewport capture work, keep the rendered host, final MP4 and detection logs on the SSD. Record the source frame rate, game-audio evidence and freeze detections separately from the mux result. For macOS external recording, verify the OBS window ID, PID and executable, ensure global audio inputs are disabled, and verify game audio cues and silent intervals. Independent ScreenCaptureKit is experimental. Compare the native and encoded frames and timestamps around each freeze flag. Measure audio alignment with matching visual and game sound cues. Mark a missing cue as incomplete evidence.

For Mac rendered input evidence, pass the SSD engine with `ueagent pie --engine` when needed. Keep `result.json`, `events.jsonl`, selected frames and the teardown event.

For the pinned Mac UAP smoke, keep rendered PIE movement and standalone NullRHI trace results individually scoped.

On macOS, `ueagent association` reports the Launch Services handler. Confirm the project actually opens separately. `ueagent connect --dry-run --engine ENGINE` opens the native picker when no project is supplied.

On Mac, distinguish capture-clock frame cadence from the CFR output rate and from measured audio/visual cue offsets.

For a Metal SM6 shader compiler assertion, rerun the affected shader with `r.DumpShaderDebugInfo=1` and keep the rewritten HLSL and DXIL on the external drive. Inspect the exact type, entry point and permutation. Check that each SRV, UAV and sampler appears as expected in the rewritten binding code. A comma-separated texture declaration can leave conventional SRVs in an otherwise bindless shader. Give each resource its own declaration, match its RDG parameter, and verify the next Metal PIE run with the same DDC.

## 玩家路径与证据分类纪律（2026-12-09）

先判断任务性质：技术验证还是公开玩家演示，再选工具。
- OBS 连续录制（NVENC、30 fps、带声、15 秒预检、一次启停、留原始文件/日志/SHA-256）：公开玩家演示首选，正常启动→真实菜单→正常输入→结算→退出。
- 固定步长离屏逐帧导出：技术验证/诊断证据，只证明画面与模拟结果，不证明实时帧率，禁止称实时 30 fps。
- FFrameGrabber 实时视口读回：技术采集手段（PIE/UMG 读回/诊断），不是玩家演示默认方案，禁止写成通用连续展示推荐。
- UE Automation/Scenario：自动化测试，证据标明性质，不能自动升级为玩家演示。
玩家路径：演示中每个动作须正常玩家可完成。禁止直接调用游戏函数改状态、Editor Python/Provider 改运行时、SetTouchLooking/AddTouchLookDelta 制造操作、脚本切无权摄像机、瞬移、改进度/资源/结果、绕过菜单、多场次拼接。无法玩家路径展示的镜头删除或标注技术演示。
预检：逐镜头核对入口、按键、菜单真实存在、默认视角可完成、摄像机权限、是否需内部函数、能否同一次 OBS 完成；15 秒样本由操作者在可见窗口执行正常操作，脚本只控录制。
FFmpeg 拼接仅普通混剪/对比/诊断/精华；一镜到底完整版禁拼接/替换/隐藏跳转，只许等待加速标注、字幕、封面；精华版只能从已验收完整版提取连续区间。
Probe/Fixture：Probe 是测试/观测辅助不等于玩家输入，--allow-project-probe 非只读保证；Fixture 改状态仅隔离测试；不得制造演示操作结果。
验收分级：Automation PASS ≠ Capture PASS ≠ Player Path PASS ≠ Showcase PASS。
选型纪律：先成熟方案（官方/原生/开源）后自研，自研须明确理由。
