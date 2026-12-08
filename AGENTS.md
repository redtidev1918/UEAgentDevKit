# UEAgentDevKit maintenance

Keep behavior, regression checks, README, Skills and the bilingual docsite in the same change. Label the scope of runtime evidence and keep project-specific inputs and assets with their game.

Reuse a disposable Unreal test host. Before a large build, copy or recording, check the actual output volume with `ueagent hygiene preflight`. Close an experiment and review its remaining disk use before starting another large experiment.

Retain final MP4/MKV clips, JSON/JSONL records, key logs, input configuration, reproduction scripts, and representative keyframes (first, middle, and last 3 frames per sequence). Once the final clip has been decoded and its SHA-256 verified, remove remaining disposable raw frames, raw framebuffers (`.bgra`), disposable traces (`.utrace`), and temporary staged build artifacts (`.pdb`/staged `.exe`/`.ucas`/`.utoc`/`.pak` under `Saved` or experiment artifact folders). Clean regenerable UE build and derived caches (`Intermediate` across projects/plugins and `DerivedDataCache`) at the same time after confirming no active editor or writer. Check running processes, Git, LFS, and unique assets before removing a host.

Use remote CI for distribution builds and the docsite. Build again locally only when a diagnosis or hardware-dependent UE check requires it.
