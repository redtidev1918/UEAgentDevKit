# UEAgentDevKit maintenance

Keep behavior, regression checks, README, Skills and the bilingual docsite in the same change. Label the scope of runtime evidence and keep project-specific inputs and assets with their game.

Reuse a disposable Unreal test host. Before a large build, copy or recording, check the actual output volume with `ueagent hygiene preflight`. Close an experiment and review its remaining disk use before starting another large experiment.

Retain the final MP4, relevant JSON, key logs, selected frames, input configuration and reproduction code. Once the final clip has been decoded and its SHA-256 verified, remove disposable raw frames if the investigation no longer needs them. Clean inactive derived data and reproducible build output at the same time. Check running processes, Git, LFS, and unique assets before removing a host.

Use remote CI for distribution builds and the docsite. Build again locally only when a diagnosis or hardware-dependent UE check requires it.
