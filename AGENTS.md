# UEAgentDevKit maintenance

Keep behavior, regression checks, README, Skills and the bilingual docsite in the same change. Label the scope of runtime evidence and keep project-specific inputs and assets with their game.

## 成熟方案优先

动手实现前先盘点官方 UE 功能、平台原生 API 和成熟开源工具。按画面范围、音频、实时性、可复现性、维护成本与证据需求比较，并记录不采用现成方案的原因。优先使用能满足验收条件的成熟方案；只有验证现有方案确实不满足需求后，才自研采集或编排链路。先做短时端到端样本，验证帧率、音画同步、错误处理和输出解码，再扩展成长录制。不要把“能快速写出来”当作选型理由。

Reuse a disposable Unreal test host. Before a large build, copy or recording, check the actual output volume with `ueagent hygiene preflight`. Close an experiment and review its remaining disk use before starting another large experiment.

Retain final MP4/MKV clips, JSON/JSONL records, key logs, scripts, input/configuration, acceptance evidence and a cleanup manifest. For each continuous frame sequence, keep beginning, middle and ending representative frames plus every event frame needed to explain or reproduce the finding. Remove redundant raw frames only after the final clip fully decodes, its SHA-256 matches the recorded digest, retained evidence is checked, and no investigation or automation still consumes the source frames.

Do not delete BGRA, UTrace, PDB, EXE, PAK, UCAS or UTOC solely by extension: they may be unique capture data, Unreal Insights evidence, build-specific symbols or part of the current playable package. Review Saved and Artifacts item by item. Intermediate and DerivedDataCache are generally regenerable only after Editor, UBT, UAT, Automation and other writers stop; keep plugin Binaries and dependencies that cannot be rebuilt. Remove sync-client staging data only after its queue and cloud completion or an independent backup are verified. Record logical bytes removed separately from measured free-space gain.

Use remote CI for distribution builds and the docsite. Build again locally only when a diagnosis or hardware-dependent UE check requires it.
