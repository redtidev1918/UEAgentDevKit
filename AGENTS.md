# UEAgentDevKit maintenance

Keep behavior, regression checks, README, Skills and the bilingual docsite in the same change. Label the scope of runtime evidence and keep project-specific inputs and assets with their game.

## Mature-solution-first selection

Before implementing, inventory official UE facilities, native platform APIs and mature open-source tools. Compare them against the required viewport coverage, audio, real-time cadence, reproducibility, maintenance cost and evidence scope; record why an existing option does not fit. Prefer a mature solution when it meets acceptance criteria. Build a custom capture or orchestration path only after validating that existing options are insufficient. Run a short end-to-end sample first and verify frame cadence, audio sync, failure handling and full output decoding before scaling to a long recording. Do not treat “quick to code” as a selection criterion.

Reuse a disposable Unreal test host. Before a large build, copy or recording, check the actual output volume with `ueagent hygiene preflight`. Close an experiment and review its remaining disk use before starting another large experiment.

Retain final MP4/MKV clips, JSON/JSONL records, key logs, scripts, input/configuration, acceptance evidence and a cleanup manifest. For each continuous frame sequence, keep beginning, middle and ending representative frames plus every event frame needed to explain or reproduce the finding. Remove redundant raw frames only after the final clip fully decodes, its SHA-256 matches the recorded digest, retained evidence is checked, and no investigation or automation still consumes the source frames.

Do not delete BGRA, UTrace, PDB, EXE, PAK, UCAS or UTOC solely by extension: they may be unique capture data, Unreal Insights evidence, build-specific symbols or part of the current playable package. Review Saved and Artifacts item by item. Intermediate and DerivedDataCache are generally regenerable only after Editor, UBT, UAT, Automation and other writers stop; keep plugin Binaries and dependencies that cannot be rebuilt. Remove sync-client staging data only after its queue and cloud completion or an independent backup are verified. Record logical bytes removed separately from measured free-space gain.

Use remote CI for distribution builds and the docsite. Build again locally only when a diagnosis or hardware-dependent UE check requires it.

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
