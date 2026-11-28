---
name: ue-automation-evidence
description: Run an exact Unreal Engine Automation test and verify its evidence on Windows.
---

Run `ueagent doctor --project <uproject>` first. Then run `ueagent run --native --project <uproject> --test <exact-test-name>`. For a stored configuration, pass `--profile <profile.json>` instead. Preserve the engine version, exact test name, editor exit code and the generated Automation index. Verify an existing index with `ueagent check-report <index.json> --test <exact-test-name>`.

Use an isolated test project or close the target editor before a native run. For engine-supported temporary-world tests, prefer the engine's test world wrapper. Keep business assertions in the project and verify teardown with repeated runs in the same process. Record visual, audio and real-input behavior separately from NullRHI results.
