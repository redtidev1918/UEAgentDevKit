# UEAgentDevKit maintenance

Keep behavior, regression checks, README, Skills and the bilingual docsite in the same change. Label the scope of runtime evidence and keep project-specific inputs and assets with their game.

Before a Windows or macOS build, including native verification, packaging, or generated scripts, check `ueagent resources status` and follow [build resource planning and recovery](docs/en/Guides/HYGIENE.md#build-resources). Use the same checks before invoking Build.bat, Build.sh, RunUAT or UnrealBuildTool directly. A freeze or missing completion record takes precedence over retries. Never bypass a blocked plan with a native command. Preserve evidence and wait for explicit user approval.

Check `approval_required` for holds and `conservative_next` for replanning. A confirmed `pressure_stopped` needs no acknowledgement. Do not kill the supervisor or wrap it in a retry loop. For a direct build, choose `--memory-floor-mib N` per workload if needed. `--retry-on-pressure` permits one checked retry, except for a cold `--expect-tests` build. Preserve each attempt. A stop cannot certify a build or establish a new module binding.

## Mature-solution-first selection

Before implementing, inventory official UE facilities, native platform APIs and mature open-source tools. Compare them against the required viewport coverage, audio, real-time cadence, reproducibility, maintenance cost and evidence scope; record why an existing option does not fit. Prefer a mature solution when it meets acceptance criteria. Build a custom capture or orchestration path only after validating that existing options are insufficient. Run a short end-to-end sample first and verify frame cadence, audio sync, failure handling and full output decoding before scaling to a long recording. Do not treat “quick to code” as a selection criterion.

Reuse a disposable Unreal test host. Before a large build, copy or recording, check the actual output volume with `ueagent hygiene preflight`. Close an experiment and review its remaining disk use before starting another large experiment.

Retain final MP4/MKV clips, JSON/JSONL records, key logs, scripts, input/configuration, acceptance evidence and a cleanup manifest. For each continuous frame sequence, keep beginning, middle and ending representative frames plus every event frame needed to explain or reproduce the finding. Remove redundant raw frames only after the final clip fully decodes, its SHA-256 matches the recorded digest, retained evidence is checked, and no investigation or automation still consumes the source frames.

Do not delete BGRA, UTrace, PDB, EXE, PAK, UCAS or UTOC solely by extension: they may be unique capture data, Unreal Insights evidence, build-specific symbols or part of the current playable package. Review Saved and Artifacts item by item. Intermediate and DerivedDataCache are generally regenerable only after Editor, UBT, UAT, Automation and other writers stop; keep plugin Binaries and dependencies that cannot be rebuilt. Remove sync-client staging data only after its queue and cloud completion or an independent backup are verified. Record logical bytes removed separately from measured free-space gain.

Use remote CI for distribution builds and the docsite. Build again locally only when a diagnosis or hardware-dependent UE check requires it.

## Player showcases and technical evidence

Use [OBS Studio and the real player path](docs/en/Guides/MEDIA.md) for public showcases. Follow the actual game's menus, inputs and camera permissions. Use isolated tests and [diagnostic capture](docs/en/Guides/OFFSCREEN_CAPTURE.md) for automation, probes and viewport analysis. Report each [acceptance level](docs/en/Agent/VERIFICATION.md) separately.


## 证据分类单一清单
1. OBS 连续录制=公开玩家演示首选。2. 固定步长离屏逐帧=技术证据，不证明实时帧率。3. FFrameGrabber 视口读回=技术采集，非演示默认。4. Automation/Scenario=自动化测试证据。玩家路径、预检、四级验收见 MEDIA/VERIFICATION 双语文档。

## 0.14.1 validation record · 2026-12-15

The [0.14.1 platform results](docs/en/Reference/COMPATIBILITY.md#strict-0141) ([中文](docs/Reference/COMPATIBILITY.md#strict-0141)) cover required test completeness and native artifact identity at `1f43c24`. Windows CI and a Windows UE 5.9 native TestHost passed. Hosted capacity prevented macOS CI from starting for that candidate. Unreal Engine on Apple Silicon was unverified. Both exceptions expire with 0.14.1. Check the project handoff and live resource status for any current hold.
