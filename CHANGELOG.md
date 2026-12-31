# Changelog

## [0.17.2](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.17.1...v0.17.2) (2026-12-31)


### Documentation

* audit UEAgentDevKit documentation page by page ([#91](https://github.com/redtidev1918/UEAgentDevKit/issues/91)) ([dc29d80](https://github.com/redtidev1918/UEAgentDevKit/commit/dc29d808f00e03c8d84255cbc05df030ec8e713d))
* clarify the UEAgentDevKit guides ([#88](https://github.com/redtidev1918/UEAgentDevKit/issues/88)) ([1064411](https://github.com/redtidev1918/UEAgentDevKit/commit/10644116f41875e7a0e246a620d833d1c1242fc3))
* explain no-UBA use and per-target log verification ([2862e84](https://github.com/redtidev1918/UEAgentDevKit/commit/2862e8488d0baa94d52b724dd271c3a1ecc035da))
* refresh download page (v0.17.1) ([8f634e5](https://github.com/redtidev1918/UEAgentDevKit/commit/8f634e598a6707ff7cb988af33ed6b92d1171410))
* restore a project-first UEAgentDevKit homepage ([#90](https://github.com/redtidev1918/UEAgentDevKit/issues/90)) ([c7eab16](https://github.com/redtidev1918/UEAgentDevKit/commit/c7eab166a32ccc58d1e2d7a2cf3b2c658fcc3107))
* start with one test and its report ([#89](https://github.com/redtidev1918/UEAgentDevKit/issues/89)) ([11c2835](https://github.com/redtidev1918/UEAgentDevKit/commit/11c28352c05366ab46df57a64113a017c087e54e))

## [0.17.1](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.17.0...v0.17.1) (2026-12-26)

### Build controls

* Add an opt-in `--no-uba` switch for Windows UE 5.9: direct builds pass `-NoUBA`; managed packaging passes `-UBTArgs=-NoUBA` to UAT. Defaults, global configuration, and `--no-uba-detour` are unchanged. Argument routing is covered by tests; confirm the active executor in your UnrealBuildTool log on the target environment.

### Documentation

* refresh download page (v0.17.0) ([70e8461](https://github.com/redtidev1918/UEAgentDevKit/commit/70e8461b542d67a36373bf49c11eddf8fc96fd76))

## [0.17.0](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.16.0...v0.17.0) (2026-12-19)

### User-level Skills and local notes

* Run `ueagent setup --global` to install the four Skills in `~/.agents/skills` and create `EXPERIENCE.md` in the DevKit user data directory only if missing. Use `--skills-dir DIR` with global setup to select another client’s Skills directory. CLI-only installs need no setup.
* Add `--codex` for optional global Codex guidance. Setup checks both user instruction files, moves intact guidance to the active file on reinstall, and preserves edited blocks and custom Skills. Run `ueagent setup --global-status --codex` to inspect the installation.
* After upgrading, repeat the original setup command. Agents consult and maintain the notes for UE tasks. The CLI never uses notes to control a build, limit parallelism or request approval.

### Automation and migration

* **CI migration.** `--expect-tests` now checks required cases independently of artifact provenance. Add `--strict-identity` to `run` and `check-report` in pipelines that require `VERIFIED`. An explicit `check-report --evidence RUN` still requests strict verification.
* Routine Automation takes a single path snapshot and skips strict input hashing, module polling and provenance receipts. Missing cold-build history can leave a successful functional check `UNVERIFIED`. A confirmed `STALE` conflict fails both modes. No automatic clean or rebuild occurs.
* Reports separate selected tests, the whole report, completeness, execution errors and artifact identity. A passing subset cannot hide other failed tests.

### Validation and rollback

* Windows validation covered isolated setup, four new Agent sessions, simulated native processes and offline checks of an existing UE 5.9 Automation report. Windows and Apple Silicon CI cover the CLI and regression tests. No new UE build, gameplay session or Mac UE run was performed.
* To roll back, first run `ueagent setup --remove-global` with the same integration options used at install time. This preserves local notes, storage settings and task history. Reinstall `ueagentdevkit==0.16.0` with your previous extras, restore any legacy Skills from their backups and remove the new CLI options. In 0.16.0, `--expect-tests` also requests strict identity.

## [0.16.0](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.15.0...v0.16.0) (2026-12-19)

### Build scheduling and memory

* UBT schedules normal builds. Low available RAM, high commit, OS memory pressure and missing memory samples never make DevKit reject, throttle, stop, lock or retry a build. Legacy `pressureAction: stop` settings now produce warnings only.
* `--memory-warning-mib N` adds an optional warning for one direct build. The default is off. `--no-uba-detour` disables file detours for one Windows UE 5.9 build. [Build options and recovery](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/HYGIENE.html#build-resources)
* DevKit retains recovery checks for a reported freeze or a lost job. It preserves build failures and exit codes.
* The build supervisor checks explicit action limits after UBT exits. A broken probe, a failed telemetry write or a closed warning stream cannot cancel the process. Independent projects can share a volume. Writes to the same project or output directory remain mutually exclusive.
* The pre-release flag `--memory-floor-mib` now sets a warning only. DevKit accepts `--retry-on-pressure` for compatibility and never performs the retry.

**Windows validation.** An earlier candidate interrupted a build at 1.46 GiB available on a 16 GiB machine. We removed that policy. The final Windows UE 5.9 check emitted a warning and completed an up-to-date Editor target with no compile actions. Real subprocess tests replayed low-memory readings and preserved exit codes 0 and 7. We did not force a freeze or validate a full package.

**macOS validation.** CI only. We did not run Unreal Engine on Mac for this release.

**Rollback.** Reinstall `ueagentdevkit==0.15.0` with the same extras and omit the new options. That version uses the old pressure policy.

### Documentation

* refresh download page (v0.15.0) ([3dd0e46](https://github.com/redtidev1918/UEAgentDevKit/commit/3dd0e46981f69dbaab760a78a90d654acafa0ed7))
* scope native UE release checks to affected platforms and workflows ([cbc3ee8](https://github.com/redtidev1918/UEAgentDevKit/commit/cbc3ee8654fb52f169b8cac5397fa75f04c3d4d5))
* use Windows for shared UE release checks and follow up on Mac when available ([91289e0](https://github.com/redtidev1918/UEAgentDevKit/commit/91289e0df106ec56301ecb0876a85e95a2769af9))

## [0.15.0](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.14.2...v0.15.0) (2026-12-19)

* `ueagent perf analyze` measures an event, its enclosing CPU frame and overlapping waits from Unreal Insights timing exports. `ueagent perf compare` checks supplied conditions and compares sample medians. [Examples and limits](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/DIAGNOSTICS.html#performance-comparison).
* `ueagent perf analyze` 按 CPU 事件定位游戏帧，分段计算等待时间。`ueagent perf compare` 核对实验条件并比较两组样本的中位数。工具不启动 UE，也不替项目判定优化成功。[导出与复算步骤](https://redtidev1918.github.io/UEAgentDevKit/Guides/DIAGNOSTICS.html#performance-comparison)。

**Validation scope for 0.15.0 only.** The maintainer waived native UE builds and Editor Automation on Windows x64 and Apple Silicon for this offline CLI release. Real timing exports from UE 5.8.4 and 5.9.0 were checked on Windows. No new UE runtime or GPU coverage is claimed.

**Rollback** — Reinstall `ueagentdevkit==0.14.2` with the same extras and verify with `ueagent --version`.

### Features

* analyze Unreal Insights CPU events and compare compatible samples offline ([#79](https://github.com/redtidev1918/UEAgentDevKit/issues/79)) ([2d5e0ab](https://github.com/redtidev1918/UEAgentDevKit/commit/2d5e0ab6a5924df01a9616169a59768326aed794))


### Documentation

* check performance comparability before planning new tooling ([#78](https://github.com/redtidev1918/UEAgentDevKit/issues/78)) ([96b6c63](https://github.com/redtidev1918/UEAgentDevKit/commit/96b6c63829b4de7c7941995f66089aa6429460ee))
* keep delivery checks scoped to one agreed requirement ([#77](https://github.com/redtidev1918/UEAgentDevKit/issues/77)) ([a73bbd0](https://github.com/redtidev1918/UEAgentDevKit/commit/a73bbd041816410c5140e485d80d9f06e057a01b))
* refresh download page (v0.14.2) ([3433815](https://github.com/redtidev1918/UEAgentDevKit/commit/343381519a780533ddcce41f4f29688ab24c1ff5))

## [0.14.2](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.14.1...v0.14.2) (2026-12-16)

* **CLI** — `ueagent --version` prints `ueagent 0.14.2` and exits with code 0. The installed command reads package metadata. A source checkout reads its own project version. Running the CLI without a command still exits with code 2.
* **版本查询** — 安装或升级后可直接运行 `ueagent --version`，无需打开 UE 工程。详见 [#75](https://github.com/redtidev1918/UEAgentDevKit/pull/75)。
* **Agent guide** — The optional delivery evidence checklist separates evidence reuse from the project verdict. The Rider and World examples show when to reuse evidence of a failure and how to identify missing objects. See [#73](https://github.com/redtidev1918/UEAgentDevKit/pull/73).

**Validation scope for 0.14.2 only.** Windows and macOS CLI checks and package installation checks are required. Unreal Engine builds and Editor Automation on Windows x64 and Apple Silicon were waived for this CLI patch only. No new engine compatibility is claimed.

**Rollback** — For a standard uv installation, run `uv tool install "ueagentdevkit==0.14.1"` with the same extras as before. Use `uv tool list` to confirm the previous version.

## [0.14.1](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.14.0...v0.14.1) (2026-12-15)

* **Automation.** `run` and `check-report` accept a required list of exact test paths via `--expect-tests`. Strict results separate reported outcomes, completeness and native project module identity. Offline verification uses `--evidence` with the original run directory. Existing selector-only calls retain their original scope.
* **自动化验收。** 只有部分用例出现在报告中时，严格模式会列出缺项。编辑器实际加载的工程模块也要与构建记录匹配。缺少可靠凭据时保留原始结果并将产物标为 `UNVERIFIED`。
* **Strict verdict.** Every listed case must finish and pass in this run and the artifact must be `VERIFIED`. A missing case, a proven mismatch (`STALE`) or insufficient evidence (`UNVERIFIED`) prevents a strict pass. A reported failure remains `FAIL`.

**Validation for 0.14.1 only.** [Windows CI](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/49528805870) passed on [1f43c24](https://github.com/redtidev1918/UEAgentDevKit/commit/1f43c24526d535bdf2b6187dbf9b37563d2d0175). On Windows x64, the UE 5.9 native C++ TestHost ran `DevKit.Observation.ActorLocation` in Editor Automation with NullRHI. Strict acceptance and offline review returned `PASS` with artifact identity `VERIFIED`. The candidate's [macOS CI](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/49528805881) never started because hosted runners were unavailable. Real Unreal Engine execution on Apple Silicon remains unverified. Both macOS gates were waived for 0.14.1 only. Subsequent releases retain the normal requirements.

**本版验收范围。** 候选 `1f43c24` 的 Windows CI 通过。Windows UE 5.9 原生 C++ 测试工程严格验收与离线复核均为 `PASS`，产物身份为 `VERIFIED`。该候选的 macOS CI 因托管运行器容量不足未执行，Apple Silicon 真实 UE 未验证。两项豁免仅限 0.14.1，后续版本恢复常规门槛。

**Later CI on the documentation commit.** The [macOS job on b12f030](https://github.com/redtidev1918/UEAgentDevKit/actions/runs/49542442432) ran the installed CLI and regression tests successfully. It did not run Unreal Engine.

**后续记录。** 文档提交 `b12f030` 触发的 macOS CI 已通过 CLI 与回归测试，未运行 UE。自 `1f43c24` 起，发版整理仅涉及文档和发布记录。

## [0.14.0](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.13.2...v0.14.0) (2026-12-15)

**0.14.0 validation scope.** Real Unreal Engine builds on Windows x64 and Apple Silicon macOS are waived for this release only. The effective compiler concurrency limit and host behavior under a real UE build remain unverified on both platforms. The cause of the Windows freezes is unresolved. Both CI platforms must pass before publication. See the [release checklist](docs/en/CONTRIBUTING.md) ([中文](docs/CONTRIBUTING.md)).

**本次验收范围** 仅 0.14.0 豁免 Windows 与 Apple Silicon macOS 的真实 UE 构建验收。UE 5.8/5.9 的实机并发上限、压力响应和完整工作流尚未验证。整机冻结根因未定。详见[构建资源与异常恢复](docs/Guides/HYGIENE.md#build-resources)。

### Features

* **resources:** coordinate builds and require explicit recovery after interruptions ([#70](https://github.com/redtidev1918/UEAgentDevKit/issues/70)) ([7c0840a](https://github.com/redtidev1918/UEAgentDevKit/commit/7c0840a1bb7aabb8a550f0ce12a89d01914f06df))


### Documentation

* redesign bilingual docsite for newcomer onboarding ([ce5d708](https://github.com/redtidev1918/UEAgentDevKit/commit/ce5d708ea8c43c9fcbf278aef397f3f7e1908654))
* refresh download page (v0.13.2) ([eeefbd2](https://github.com/redtidev1918/UEAgentDevKit/commit/eeefbd2af21b698cc7373c81696a727196e56666))
* separate Metal PIE controls from rendering acceptance ([#69](https://github.com/redtidev1918/UEAgentDevKit/issues/69)) ([a5b2e8f](https://github.com/redtidev1918/UEAgentDevKit/commit/a5b2e8f80c4faa74f78a580f8df4f1994f09661d))

## [0.13.2](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.13.1...v0.13.2) (2026-12-13)


### Bug Fixes

* **mac:** detect Epic Launcher v2 installs and connect to UE 5.9 editor ([90e70ab](https://github.com/redtidev1918/UEAgentDevKit/commit/90e70ab5dc1d7df82a8e067433c2d28931bd0f44))


### Documentation

* refresh download page (v0.13.1) ([346fe74](https://github.com/redtidev1918/UEAgentDevKit/commit/346fe74d4cd1f9d5318a99ecd2132ac6077411d6))

## [0.13.1](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.13.0...v0.13.1) (2026-12-12)


### Bug Fixes

* **skills:** correct editor and Blueprint connection examples ([#65](https://github.com/redtidev1918/UEAgentDevKit/issues/65)) ([49023cf](https://github.com/redtidev1918/UEAgentDevKit/commit/49023cf8bc28fecef509c388dbfda1bc83eb1401))


### Documentation

* Run native tests without installing client Skills. Keep the viewport check separate from a dry run and select the Claude client explicitly on UE 5.8. See the [quick start](https://redtidev1918.github.io/UEAgentDevKit/en/QUICKSTART.html) and [connection guide](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/MCP.html).

## [0.13.0](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.12.2...v0.13.0) (2026-12-12)


### Features

* **connect:** add isolated Win64 UE 5.9 Epic Blueprint preview ([#60](https://github.com/redtidev1918/UEAgentDevKit/issues/60)) ([1d94ffb](https://github.com/redtidev1918/UEAgentDevKit/commit/1d94ffbc47d383c8dac5fe11da1da3ca33a9de92))
* **connect:** verify Win64 UE 5.9 viewport and named Blueprint reads via Epic MCP ([#61](https://github.com/redtidev1918/UEAgentDevKit/issues/61)) ([c708f5b](https://github.com/redtidev1918/UEAgentDevKit/commit/c708f5b6255f3f10bca031f770a72687cc612dd1))


### Bug Fixes

* **connect:** keep Epic preview probes on the original local editor and port ([c95ff99](https://github.com/redtidev1918/UEAgentDevKit/commit/c95ff99757ea7086a24566cb2bf02407878a90f4))
* **connect:** surface Win64 UE 5.9 endpoint failures and document release checks ([8c5a462](https://github.com/redtidev1918/UEAgentDevKit/commit/8c5a462026b05de4c0b95ebda849ac961eaaecc0))


### Documentation

* refresh download page (v0.12.2) ([455675a](https://github.com/redtidev1918/UEAgentDevKit/commit/455675a6e6433e05c86e9a077dc20f2ff5817c1c))

## [0.12.2](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.12.1...v0.12.2) (2026-12-10)


### Documentation

* locate published hooks and explain native group reports ([#58](https://github.com/redtidev1918/UEAgentDevKit/issues/58)) ([0feab65](https://github.com/redtidev1918/UEAgentDevKit/commit/0feab65bf1be7ccaba7ed6511134c5452ade2415))
* record when temporary handoff decisions expire ([9bf6c5c](https://github.com/redtidev1918/UEAgentDevKit/commit/9bf6c5c52df0641c71708d6d614b9d51c7f7ffc4))
* refresh download page (v0.12.1) ([8e11fdd](https://github.com/redtidev1918/UEAgentDevKit/commit/8e11fdd9106bedb5bad917d1c017c4cb6b6dd27e))
* run independent native checks alongside foreground PIE ([649d477](https://github.com/redtidev1918/UEAgentDevKit/commit/649d477e61623482663a216f5440fe659d68f353))

## [0.12.1](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.12.0...v0.12.1) (2026-12-10)


### Bug Fixes

* **automation:** evaluate native test groups and ship the portable hook installer ([71ca2a4](https://github.com/redtidev1918/UEAgentDevKit/commit/71ca2a4625adf0a9c54e709bac78e073bd9ac40b))
* **hooks:** discover DevKit at commit time ([ae78828](https://github.com/redtidev1918/UEAgentDevKit/commit/ae788284d4fc94cc5d01a390dab8399726b3f9ba))


### Documentation

* document UE cold-start capture readiness lessons ([d516e76](https://github.com/redtidev1918/UEAgentDevKit/commit/d516e76c480dc01eb212f94bc31adc39a4b7561b))
* document UE cold-start capture readiness lessons (English) ([d9171f0](https://github.com/redtidev1918/UEAgentDevKit/commit/d9171f0e188fca6a79f57fba8fa0e2abe05559b7))
* **media:** document runtime tiers with Packaged Development recommended for Windows showcases ([6a549fd](https://github.com/redtidev1918/UEAgentDevKit/commit/6a549fd6cc888fc430100c718cd8cf75303af793))
* refresh download page (v0.12.0) ([02eb2cb](https://github.com/redtidev1918/UEAgentDevKit/commit/02eb2cbe8d272cd60e612d78c8fb8a0af6716092))

## [0.12.0](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.11.1...v0.12.0) (2026-12-10)


### Features

* **media:** add interactive OBS recording mode with Windows hotkey and status controls ([51c7d21](https://github.com/redtidev1918/UEAgentDevKit/commit/51c7d21ccd9b5a3b38088e16f555646b7c9ac802))


### Documentation

* describe planned assisted player recording workflow ([48261ef](https://github.com/redtidev1918/UEAgentDevKit/commit/48261efbfccb4a093867fd2ec2ed976c65a0a5d1))
* refresh download page (v0.11.1) ([d52733e](https://github.com/redtidev1918/UEAgentDevKit/commit/d52733eff9200522de3e5d5bf6c684b88e4fb8a3))

## [0.11.1](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.11.0...v0.11.1) (2026-12-09)


### Bug Fixes

* **package:** ship corrected agent skills and offline manuals ([d47876c](https://github.com/redtidev1918/UEAgentDevKit/commit/d47876c10068364653d384e2e6587b130fc31440))


### Documentation

* add continuous capture acceptance criteria to evidence skill ([da76331](https://github.com/redtidev1918/UEAgentDevKit/commit/da76331d00e19db7acd2b059b59c7b5d81d74b1b))
* add large UE project migration and exFAT-to-NTFS conversion guide ([#53](https://github.com/redtidev1918/UEAgentDevKit/issues/53)) ([cc05e92](https://github.com/redtidev1918/UEAgentDevKit/commit/cc05e92ef69a2f4716ca90ff895e6cb4a8e27332))
* add mature-solution-first selection discipline ([0ebd574](https://github.com/redtidev1918/UEAgentDevKit/commit/0ebd574863a2af15bbf3ebe0c54d69e7f489fc95))
* add mature-solution-first selection discipline (OBS/MRQ first) ([08f5bc6](https://github.com/redtidev1918/UEAgentDevKit/commit/08f5bc6f44adb28b04a6cd01a6f54c0bb352fff3))
* add NTFS ACL and UE engine recovery guidance to HYGIENE and ENVIRONMENT ([0d6ac11](https://github.com/redtidev1918/UEAgentDevKit/commit/0d6ac11be89aac6d75b358ef43e79f6f4f9f7fde))
* add NVENC pipe guidance and unreachable-code triage discipline ([6832748](https://github.com/redtidev1918/UEAgentDevKit/commit/6832748ffb4e02404cd90f6f78649aa2ff7f4baa))
* add scale census, coverage-gap audit, and single-take FrameGrabber capture guidance ([2289315](https://github.com/redtidev1918/UEAgentDevKit/commit/2289315445abbd737bd241b09766e3e241da3368))
* add Windows Android toolchain, Gradle drive, and ZenStore Cook guidance ([e9d0c63](https://github.com/redtidev1918/UEAgentDevKit/commit/e9d0c63307ffaa785654b8781930f2b90c003df3))
* align cross-platform onboarding with v0.11.0 ([2f49eb9](https://github.com/redtidev1918/UEAgentDevKit/commit/2f49eb99eacc63eed563382f004c04f332e18f8e))
* align solution-selection guidance in English ([ec3d08b](https://github.com/redtidev1918/UEAgentDevKit/commit/ec3d08bc413c3d5b9c25c4e3863ef95d658038d8))
* align solution-selection guidance in English ([4bb4793](https://github.com/redtidev1918/UEAgentDevKit/commit/4bb479304980a380854e679ce04048730ab7cfd5))
* align uv install flow and structure bilingual guides ([efa21fe](https://github.com/redtidev1918/UEAgentDevKit/commit/efa21fe2a62b71780ee3dfadf180b4472af18517))
* audit v0.11.0 cross-platform release documentation ([4824668](https://github.com/redtidev1918/UEAgentDevKit/commit/48246686079f0cbe5587ae2c3baa5c698207c22f))
* bound real-time capture queues and define failure criteria ([4685705](https://github.com/redtidev1918/UEAgentDevKit/commit/46857059902e9dabd586d53a686f6e282a90a6c3))
* clarify knowledge boundaries, inclusion criteria, and guide responsibilities ([43107ce](https://github.com/redtidev1918/UEAgentDevKit/commit/43107ce02ebb0635c9049147c4514137061ceb8a))
* clarify platform and Unreal Engine compatibility ([c066a5f](https://github.com/redtidev1918/UEAgentDevKit/commit/c066a5f5997c795fc900a8f8b2edfaa536423bfa))
* compare mature capture options before custom pipelines ([b530be0](https://github.com/redtidev1918/UEAgentDevKit/commit/b530be07576c1c0fb8a51d97d3d42d256d12b01b))
* document bounded capture queues and encoder preflight ([f3d5fc5](https://github.com/redtidev1918/UEAgentDevKit/commit/f3d5fc520c3644c987bb6d6847f8f6a32bc0ce4e))
* document raw-frame pruning and regenerable UE cache cleanup ([e728449](https://github.com/redtidev1918/UEAgentDevKit/commit/e7284498e9b57d015293329b529fa3f91844e83f))
* document UE 5.8 MakeApk single-APK default StagedBuilds path behavior ([9a0075a](https://github.com/redtidev1918/UEAgentDevKit/commit/9a0075a1d1542fbb937954e6bbdc0bac28d8768f))
* fix capture guide step numbering ([50265f4](https://github.com/redtidev1918/UEAgentDevKit/commit/50265f4086701633cea8d638e49bb86ad98c2fbf))
* fix capture guide step numbering ([975d50c](https://github.com/redtidev1918/UEAgentDevKit/commit/975d50cb1a2b8c0fc3f6194c301117ce074b16cd))
* fix the historical Niagara exercise link ([ee02ef5](https://github.com/redtidev1918/UEAgentDevKit/commit/ee02ef5ebce694214afa6c3de4ce3e60eeda0c72))
* give new Unreal users a clear starting point ([#48](https://github.com/redtidev1918/UEAgentDevKit/issues/48)) ([be44ae3](https://github.com/redtidev1918/UEAgentDevKit/commit/be44ae39d7fd8cd321d896f10f0e687d25b0baf1))
* harden UE artifact retention and cleanup guidance ([#52](https://github.com/redtidev1918/UEAgentDevKit/issues/52)) ([ce48002](https://github.com/redtidev1918/UEAgentDevKit/commit/ce48002bbe825a40d905222ae35fe13838e6ec29))
* link media workflow to continuous viewport capture guidance ([5405b87](https://github.com/redtidev1918/UEAgentDevKit/commit/5405b872f562e3716c1d1f4b49d3690ca0ff944d))
* link media workflow to continuous viewport capture guidance ([2cbe41c](https://github.com/redtidev1918/UEAgentDevKit/commit/2cbe41c6bcb881eb69cf576b0093b2fe87d3dcb6))
* mention mature tool selection in Agent Skills ([1aca4aa](https://github.com/redtidev1918/UEAgentDevKit/commit/1aca4aa6b065891c96e2dae48213e25932e3b658))
* mention mature tool selection in Agent Skills ([12d19a2](https://github.com/redtidev1918/UEAgentDevKit/commit/12d19a2c6c4e60af4e0681711a00f737c36f447a))
* player-path and evidence classification discipline ([630585b](https://github.com/redtidev1918/UEAgentDevKit/commit/630585b3f48ad815dc47e1b6f9bd4ff5fbba7b86))
* refine bilingual project README ([f5f2a33](https://github.com/redtidev1918/UEAgentDevKit/commit/f5f2a33ae627f4a0aea1fd4cbc2c404a388f7b10))
* refresh download page (v0.11.0) ([39f3c65](https://github.com/redtidev1918/UEAgentDevKit/commit/39f3c65f8d571ce0fdfb2805ff0a74ce823538ea))
* regenerate VitePress sidebar from bilingual sources ([b076906](https://github.com/redtidev1918/UEAgentDevKit/commit/b0769068099c5e544d7d32eb03fe1d4e001a6b25))
* remove SPSC showcase guidance, automation vs player boundary ([208b27f](https://github.com/redtidev1918/UEAgentDevKit/commit/208b27f56af78e04e1c40d1681d48d44c3b69a19))
* require mature-solution review before custom UE work ([60b78bb](https://github.com/redtidev1918/UEAgentDevKit/commit/60b78bb188a38b396ffa36e40ab88cc297a2eff5))
* restore concat prohibition, unify Scenario wording ([5a54ec6](https://github.com/redtidev1918/UEAgentDevKit/commit/5a54ec643e8fd6765b6718617a7fe22599f7a979))
* rewrite bilingual README as an open-source project homepage ([#49](https://github.com/redtidev1918/UEAgentDevKit/issues/49)) ([52a6a62](https://github.com/redtidev1918/UEAgentDevKit/commit/52a6a6210a77dfd9e79128526b5f7d052ccf264f))
* scope offscreen capture to diagnosis/evidence, demos use OBS player input ([cfb4e7e](https://github.com/redtidev1918/UEAgentDevKit/commit/cfb4e7ea7e93ef2b9b7522b8002fde8ba650f54c))
* single evidence-classification list and README pointers ([39194c9](https://github.com/redtidev1918/UEAgentDevKit/commit/39194c965748faf6cb9dd3728c63dbea69d33cba))
* surface continuous capture guide in README ([766a1d9](https://github.com/redtidev1918/UEAgentDevKit/commit/766a1d9ca0301c156a22e7e7ee3021265087823c))
* surface continuous capture guide in README ([8b671c2](https://github.com/redtidev1918/UEAgentDevKit/commit/8b671c2ad3486090826383730fa1765b35d55cf3))

## [0.11.0](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.10.0...v0.11.0) (2026-12-06)

### Cross-Platform Support

- Expand Apple Silicon support to native project selection, registered engine discovery, selected UE 5.8.4 MCP workflows, managed ARM64 Shipping staging, and guarded storage operations.
- Add Git LFS readiness checks, an Unreal asset pointer gate and explicit, volume-preflighted recovery with checksum verification.
- Verify a real two-player rendered PIE scenario, scoped Blueprint execution wiring, and native Insights export on Mac. Keep viewport and external recording experimental while quality gates remain open.
- Keep Windows workflows and provider routes. This release reran Windows CI. Prior Windows runtime evidence and the real-engine regression checklist remain available.
- See the compatibility matrix for engine, provider and workflow boundaries.

- Add Lean Scenario defaults, incremental UBT checks, volume reservations and sampled disk use. Stage and accept Win64 Shipping candidates under Hygiene. Reuse verified PIE lab inputs and rotate registered logs of repeated successful Automation checks.

- Add event-aligned MP4 comparisons, contact sheets, decode verification and experimental HWND capture. Document native C++ indexing, Insights exports and multiplayer evidence.

## [0.10.0](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.9.0...v0.10.0) (2026-12-06)

### Apple Silicon Preview

- Add an Apple Silicon preview for CLI installation, explicit UE project inspection, disk preflight, native Editor Automation, and report validation. Keep Windows workflows and Windows-only integration paths.

- Verify native C++ compilation and `DevKit.Observation.ActorLocation` with the bundled TestHost on Epic UE 5.8.4 and Xcode 27.2 (Editor Automation / NullRHI).

## [0.9.0](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.8.2...v0.9.0) (2026-12-04)


### Features

* manage incremental build storage and accepted Shipping stages ([29b75c4](https://github.com/redtidev1918/UEAgentDevKit/commit/29b75c4c0600a55bd99fe934ef99afb253e4c523))


### Documentation

* improve bilingual README structure and quickstart ([ed49632](https://github.com/redtidev1918/UEAgentDevKit/commit/ed496327e4dc7d293abc77b9b534de6b01f1bcdf))
* refresh download page (v0.8.2) ([9f885a9](https://github.com/redtidev1918/UEAgentDevKit/commit/9f885a9a38eb24fdec36e1b74f0ba110a56efd69))

## [0.8.2](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.8.1...v0.8.2) (2026-12-04)


### Documentation

* link archived evidence to published JSON assets ([bfc7bbf](https://github.com/redtidev1918/UEAgentDevKit/commit/bfc7bbf846ec646ad2166f35db21b0c171bb8148))
* refresh download page (v0.8.1) ([d043b97](https://github.com/redtidev1918/UEAgentDevKit/commit/d043b97bd3e1b60bbdb97a1de24ef254ea5ac531))
* reorganize the toolkit around agent development tasks ([5450297](https://github.com/redtidev1918/UEAgentDevKit/commit/5450297a7bf80a2163819efddfaf888be3c20e09))
* reorganize UEAgentDevKit for AI-assisted Unreal development ([5f81bb5](https://github.com/redtidev1918/UEAgentDevKit/commit/5f81bb5143e08a7f925e5d9ae19f8e9729fc2519))
* reproduce native diagnostics and measure a gameplay fix ([8a453e1](https://github.com/redtidev1918/UEAgentDevKit/commit/8a453e109f76d404f3027392b9f71d5e34436980))
* reproduce native diagnostics and measure a gameplay fix ([95ba36a](https://github.com/redtidev1918/UEAgentDevKit/commit/95ba36a02637044caee46bcc0600e994bfdbcda4))

## [0.8.1](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.8.0...v0.8.1) (2026-12-04)


### Bug Fixes

* **media:** enforce exact OBS title matching and wait for the muxer ([f64f6ba](https://github.com/redtidev1918/UEAgentDevKit/commit/f64f6baa151a32a8d29e975cf2e64f0f076d0b89))
* **media:** enforce title matching and finalize OBS output ([e73c255](https://github.com/redtidev1918/UEAgentDevKit/commit/e73c2555c76346c2c4b44e1d46e209e4798ded42))


### Documentation

* refresh download page (v0.8.0) ([271b980](https://github.com/redtidev1918/UEAgentDevKit/commit/271b980b3ec572397793e3223f514ca0a6bb0c47))
* reproduce the D3D12 viewport diagnosis ([125e92f](https://github.com/redtidev1918/UEAgentDevKit/commit/125e92fd53ccc45b3a012a68d8c3b01c9365543b))

## [0.8.0](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.7.0...v0.8.0) (2026-12-04)


### Features

* **media:** validate OBS game windows and document runtime diagnostics ([3bc2cea](https://github.com/redtidev1918/UEAgentDevKit/commit/3bc2ceaedd1b8d954af78376b8bcbfc184735bee))
* **media:** validate the selected OBS game window and document real UE diagnostics ([41e7add](https://github.com/redtidev1918/UEAgentDevKit/commit/41e7add748e6608b8e99d5581ce2048f67de36df))
* verify and compare gameplay footage with project diagnostics ([5716575](https://github.com/redtidev1918/UEAgentDevKit/commit/5716575181d100ebf080e46093274583002f5591))


### Documentation

* apply Source First to projects porting accessible upstream code ([#28](https://github.com/redtidev1918/UEAgentDevKit/issues/28)) ([e22a92c](https://github.com/redtidev1918/UEAgentDevKit/commit/e22a92cb303471746e19ba0c399b0c7bdeb4afd4))
* refresh download page (v0.7.0) ([3ede360](https://github.com/redtidev1918/UEAgentDevKit/commit/3ede360587ad42caea6fd777bc79ef6fa98396fc))
* show the editor workflow as readable Markdown ([#25](https://github.com/redtidev1918/UEAgentDevKit/issues/25)) ([8cdfb50](https://github.com/redtidev1918/UEAgentDevKit/commit/8cdfb50fa8e21ee57abfc646a70ec17c9d97c8a3))
* validate presentation jitter with variable frame intervals ([#26](https://github.com/redtidev1918/UEAgentDevKit/issues/26)) ([2c2b4db](https://github.com/redtidev1918/UEAgentDevKit/commit/2c2b4db0a23f0d63c9bd7263f75d96a8fbda2be6))

## [0.7.0](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.6.1...v0.7.0) (2026-12-03)


### Features

* connect to Epic Niagara Toolsets ([#23](https://github.com/redtidev1918/UEAgentDevKit/issues/23)) ([3da3184](https://github.com/redtidev1918/UEAgentDevKit/commit/3da3184aeccef90cb2521296fc8f8b1cec879527))


### Documentation

* refresh download page (v0.6.1) ([93e5d51](https://github.com/redtidev1918/UEAgentDevKit/commit/93e5d51c3ccda90248ce7dc3f5a2e61cc5dd79e3))
* show real Unreal runs in the README ([#22](https://github.com/redtidev1918/UEAgentDevKit/issues/22)) ([85e9b4c](https://github.com/redtidev1918/UEAgentDevKit/commit/85e9b4cb1e5d2d638794e65a5aa988c9d10f3405))

## [0.6.1](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.6.0...v0.6.1) (2026-12-03)


### Bug Fixes

* locate packaged skills in uv isolated environments ([#20](https://github.com/redtidev1918/UEAgentDevKit/issues/20)) ([11f3635](https://github.com/redtidev1918/UEAgentDevKit/commit/11f3635f929406a77cd3477acd05b8b6b4d70f5a))


### Documentation

* refresh download page (v0.6.0) ([d6f7829](https://github.com/redtidev1918/UEAgentDevKit/commit/d6f78293beb083fd234fb42dd57ca0eeb07c60eb))

## [0.6.0](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.5.2...v0.6.0) (2026-12-03)


### Features

* ship an Unreal development workflow skill ([#18](https://github.com/redtidev1918/UEAgentDevKit/issues/18)) ([2b8f92b](https://github.com/redtidev1918/UEAgentDevKit/commit/2b8f92b7fbad877888b2bb33d56b34ce0abf26d9))


### Documentation

* refresh download page (v0.5.2) ([300135b](https://github.com/redtidev1918/UEAgentDevKit/commit/300135b3772e95932fa6b9d5f7ea843bef22f63d))

## [0.5.2](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.5.1...v0.5.2) (2026-12-01)


### Bug Fixes

* scenario mouse axis, cold-start cleanup, unreal-mcp naming, and run editor_args ([#16](https://github.com/redtidev1918/UEAgentDevKit/issues/16)) ([d96eb73](https://github.com/redtidev1918/UEAgentDevKit/commit/d96eb73af4c2fd4510495e720c3e58ab91f70036))


### Documentation

* refresh download page (v0.5.1) ([20f6640](https://github.com/redtidev1918/UEAgentDevKit/commit/20f664092499f70da7eb97d208756d9ff27b16b9))

## [0.5.1](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.5.0...v0.5.1) (2026-12-01)


### Bug Fixes

* verify animation sources and recoverable cleanup ([821381f](https://github.com/redtidev1918/UEAgentDevKit/commit/821381f40500555ddfae94e68f5c37343076e392))


### Documentation

* refresh download page (v0.5.0) ([ba4d7bd](https://github.com/redtidev1918/UEAgentDevKit/commit/ba4d7bd3bea0a19a660bd960854ec815b654b5d7))

## [0.5.0](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.4.0...v0.5.0) (2026-11-30)


### Features

* decouple scenario stages, add skip-build and concise CLI summaries ([049dcc0](https://github.com/redtidev1918/UEAgentDevKit/commit/049dcc03b2f7566e37f4814c2e9a0e35ac9c0b84))


### Documentation

* align bilingual homepages with the README ([#11](https://github.com/redtidev1918/UEAgentDevKit/issues/11)) ([4d4e897](https://github.com/redtidev1918/UEAgentDevKit/commit/4d4e89700e5c38e0ec08e819773be13ff3982506))
* refresh download page (v0.4.0) ([1249734](https://github.com/redtidev1918/UEAgentDevKit/commit/1249734e6998b1e1681e1acbdb63477fa1d357bd))

## [0.4.0](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.3.1...v0.4.0) (2026-11-29)


### Features

* run project scenarios and verify animation in PIE ([#5](https://github.com/redtidev1918/UEAgentDevKit/issues/5)) ([96092fd](https://github.com/redtidev1918/UEAgentDevKit/commit/96092fdfda90163d184d710da6c047a7be02f984))


### Documentation

* refresh download page (v0.3.1) ([a34fc9e](https://github.com/redtidev1918/UEAgentDevKit/commit/a34fc9e42881a6bbdbc89d37580d81a6d3c96e62))
* state the minimum release for Scenario ([#6](https://github.com/redtidev1918/UEAgentDevKit/issues/6)) ([718e13e](https://github.com/redtidev1918/UEAgentDevKit/commit/718e13e47ac30b5b35bef7970c4ad2e451a91204))

## [0.3.1](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.3.0...v0.3.1) (2026-11-28)

### Bug Fixes

* Report editor log paths and the Turnkey SDK exit code when MCP startup times out ([a2b011f](https://github.com/redtidev1918/UEAgentDevKit/commit/a2b011f77dd1ab66c0b9283515793da1e9a94e35)).

### Documentation

* Highlight project diagnostics, MCP discovery, and project maintenance ([00703b8](https://github.com/redtidev1918/UEAgentDevKit/commit/00703b8316f583a4d5af1fd3b1aa4a728d914ce5)).
* keep release notes concise and retain the latest public release ([7a00393](https://github.com/redtidev1918/UEAgentDevKit/commit/7a003934459cac941d0013b3fcf004eb49e15035))
* put editor connection first in both READMEs ([4eeae08](https://github.com/redtidev1918/UEAgentDevKit/commit/4eeae0846315a43219ab854de8fcb80d5ad4e549))
* record published 0.3.0 package and downstream verification ([ef81385](https://github.com/redtidev1918/UEAgentDevKit/commit/ef813850e6e8ff9dc53ec0dfad6222b222b5aa61))
* refresh download page (v0.3.0) ([eb45205](https://github.com/redtidev1918/UEAgentDevKit/commit/eb452053805b970e044e61d14076351286957ec1))

## [0.3.0](https://github.com/redtidev1918/UEAgentDevKit/compare/v0.2.0...v0.3.0) (2026-11-28)


### Features

* restore UE editor and capture feature parity ([558e58b](https://github.com/redtidev1918/UEAgentDevKit/commit/558e58b0409155a0948feb8d1c551af9f15e39d8))
* verify public toolchain consumers and ship feature parity ([b7ea0a8](https://github.com/redtidev1918/UEAgentDevKit/commit/b7ea0a8a09e6120978ee84e43151a7e3d97d7857))


### Documentation

* link download previews to the validation scope ([419044c](https://github.com/redtidev1918/UEAgentDevKit/commit/419044ce68dcf15d6a41153b7c173f8445ba1089))
* make README links work outside the checkout ([16f12ef](https://github.com/redtidev1918/UEAgentDevKit/commit/16f12ef170f23f02e50cdeb2a4a32030d33b93a2))
* **package:** add PyPI description and project links ([8abd1db](https://github.com/redtidev1918/UEAgentDevKit/commit/8abd1db5b5d9e0e0056b21b07f1f5278e49b537b))
* publish bilingual docsite documentation ([831ba66](https://github.com/redtidev1918/UEAgentDevKit/commit/831ba66828a10af89be7f3903545a2233c35ebe0))
* refresh download page (v0.2.0) ([9867f1d](https://github.com/redtidev1918/UEAgentDevKit/commit/9867f1d1c0d844b0cba59f7057fad33715a4ccdd))
* simplify product pages and add a terminal-led home ([6324207](https://github.com/redtidev1918/UEAgentDevKit/commit/6324207a32c50ec4c9598d60b054ca3d0e19270a))

## 0.2.0

- Added an installable `ueagent` CLI, explicit JSON project profiles and a native Automation mode independent of installed MCP providers.
- Made disk reserve and warning thresholds configurable across volumes.
- Added an explicit loopback MCP tool-list probe and a blank Blueprint Automation example.
- Kept private workflows, experimental game capture and recorded project evidence outside the reviewed release source.
