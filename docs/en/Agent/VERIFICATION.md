# Tool side effects and verification

Before Windows or macOS verification, use the [build resource checks](../Guides/HYGIENE.md#build-resources) to decide whether compilation is needed. Treat CPU load and memory pressure as advisory. Report unavailable samples as gaps. Compiler errors, confirmed cancellations and failed verification require no unlock. Follow incident review for a reported freeze, lost supervision or unconfirmed exit.


## How to accept a run {#read-a-run}

Start with the question you need the run to answer. For a native case, open this run's directory and compare `result.json` with `Automation/index.json`. The first records the tool's execution stages and verdict. The second is Unreal's exported case report. Confirm the run exited normally before checking that the named case actually ran.

| What you see | What to check first |
| --- | --- |
| `PASS` | The selected case passed in this report. If each case in a required set must run, check the list with [`--expect-tests`](#strict-automation). A group name alone does not guarantee coverage. |
| `NOT_RUN` | No case matched. Check the full test or group name. Nothing ran under that selection, so there is no passing result. |
| `FAIL` or `ERROR` | Read the case and logs in this run's directory. Distinguish a failed assertion from startup, execution, or report errors. |

A test pass leaves other questions open. For player input, visuals, or sound, keep evidence from the relevant run. For release acceptance, verify the package that was actually installed. Use [strict identity verification](#strict-automation) when you need to establish where the loaded module came from; do not rerun functionally valid checks just to improve an identity label. If you have not run a test yet, return to [Quickstart](../QUICKSTART.md#check-result).

## Optional delivery evidence checklist {#delivery-evidence}

Record the deliverable and the exact revision and artifact in the handoff. List what must pass and what is out of scope. Work through one required check per round and use the project's agreed criterion to judge the result. The checklist does not change commands, exit codes, or build safeguards.

Log new findings for later. Start a fix only when evidence shows that a finding fails an agreed requirement for this round. Only the user can expand the scope. After a fix, identify the new candidate and preserve the original failure evidence.

| Record per question | What to check |
| --- | --- |
| Criterion and scenario | Identify platform, device, map, input, camera, flags and first or repeat run. Name the one variable changed in a comparison. |
| Candidate and scope | Identify the project, commit and artifact actually used. Compare installed bytes with the candidate digest, including separate data files where applicable. A shared commit cannot establish package identity. |
| Evidence and source | List required evidence types, report paths, digests and observations. Check contents and provenance. Logs can explain texture residency. Visual findings require matching footage and human review. |
| Handoff | Separate evidence sufficiency, project verdict, artifact identity and next action. Cite reasons and evidence paths. If the item stays open, name the gap, verifiable blocker, condition for resuming and smallest next step. |

**Before compiling, cooking, installing a package or recording**, ask “What evidence is missing, and how could this operation change the verdict?” Check existing reports and clips first. Reuse what answers the question. Fill only gaps that could change the decision. If blocked, preserve the evidence and skip unrelated work.

- **REUSE** — Existing evidence answers this question. Both passes and failures can be reused.
- **GAP** — The candidate is known and evidence can be obtained. After cold readback and a main map check, compare the full candidate LFS pointer list against independent remote readbacks by path, size and SHA-256. Check only the difference. An empty difference supports reuse of that recovery result. Present availability is a separate question.
- **BLOCKED** — Candidate identity is unknown or a required device or permission is unavailable. Record the blocker and stop the affected action. A device need not remain online when existing evidence suffices.

`evidence_status` records whether evidence suffices. The project assigns `acceptance_status`. Use `next_action` only for the next step. Use `PENDING` for unanswered questions and keep a confirmed `FAIL` even if another task is blocked. A pass covers one item. Integration requires all agreed conditions on the same candidate.

Check reported outcomes and coverage separately from [artifact identity](#strict-automation). A functional check can pass while provenance remains `UNVERIFIED`. Require proof of origin only when strict verification was requested. A confirmed conflict prevents acceptance in either mode. Editor module identity cannot establish which package ran on a phone.

| Anonymized examples, one question per row | `evidence_status` | `acceptance_status` | `next_action` |
| --- | --- | --- | --- |
| [Rider](/Reference/delivery-rider.json) used one package and device, starting a new process per mode. Only the control showed sustained blur on first landing. | `REUSE` | `PASS` | `retain` |
| When pose continuity is required, human review of the same clips shows a silhouette jump at the switch. | `REUSE` | `FAIL` | `fix` |
| [World](/Reference/delivery-world.json) confirmed 163 placements after reopening. Only the main map has a readback among 26 delivery objects. | `GAP` | `PENDING` | `verify_missing_objects` |
| Independent remote readback matched all 26 objects for that candidate. | `REUSE` | `PASS` | `retain` |
| The installed integration package has no digest tying it to the tested package. | `BLOCKED` | `PENDING` | `identify_candidate` |

**Two clips from the same APK.** If this round covers only first-landing texture blur, close that item without reinstalling or recording again. Keep the pose jump as a failed follow-up. The table's `fix` applies when pose continuity is an agreed requirement. Start with the transition frames in the retained clips.

**Remote map bytes.** Compare `pointers` and `main_map_only.readbacks` by path, byte count and SHA-256. The map matches. At that point, only the 25 objects in `missing_paths` need checking. Skip reimport and recompilation. For the delivery covered by the later `completed_review`, reuse all 26 matches without fetching again. Keep the earlier snapshot intact. Neither hashes nor cold readback prove flight collision behavior. If collision becomes a required check, look for observations from the same candidate and route, then verify only the missing segment.

To inspect build conditions, check `ueagent resources status` and `ueagent resources plan` under the [resource guide](../Guides/HYGIENE.md#build-resources). Reuse decisions grant no permission to run, schedule, judge visuals or merge. Leave a reviewable commit or an evidenced blocker before continuing with the next independent question.

## Two-editor target isolation

Follow the [reproduction steps](../Guides/MCP.md#win64-ue-59-preview). Record absolute project paths, executables, PIDs, listener addresses, Blueprint parents and exit codes. Compare ownership before and after. The positive control must capture graph references for the requested asset and show that tracing detects the target port. For rejections, check `probe.py` child processes, socket events and Windows asyncio IOCP connections to rule out handshakes, asset calls and fallback ports. Confirm the control service still responds with a 5.8 viewport read.

Keep [runtime evidence](../Reference/WINDOWS_RUNTIME_REGRESSION.md) separate from Python tests. To reproduce default 5.9 routing, retain a clean TestHost, graph readback without preview flags, before/after plugin inventories and a 5.8.4 control.

On macOS, run the pinned UnrealAgentPlayer in a disposable SSD host with `ueagent uap-lab --engine ENGINE --video --standalone-trace`. Keep the rendered PIE result and video together with the separate standalone NullRHI trace and log. For a networked PIE check, count the Listen Server and Client separately, verify each Pawn and confirm playback ends.

## Operating modes (Development by default)

| Mode | When to use | Scope and stop condition |
| --- | --- | --- |
| **Development (default)** | Routine feature work and bug fixes | Incremental dependency check through UBT, targeted Automation, and fast PIE (`ueagent scenario --no-record --no-evidence`, reusing `--endpoint`). Stop once the target check passes. |
| **Diagnosis** | Reproducing or isolating a specific defect | Enable video/audio capture, `media compare`, `media check-frames`, bone traces, or Unreal Insights only when needed. Stop once the root cause is found or fixed. |
| **Release** | Milestone delivery | Full regression, recorded gameplay with audio, Shipping packaging, full evidence bundle, and Git/LFS audit. Never the default for routine edits. |

- Commands print concise summaries by default; read full logs and evidence on disk only when needed (or pass `--verbose`).
- Passing Automation, generated video, a live process, or a successful package build only proves that check; real gameplay acceptance requires human playtest.

Default to background `ueagent run --native` (NullRHI) for numerical and logic checks. On Windows, run alongside foreground PIE when the instances are independent and ownership is clear. For the same game, reuse a separate matching checkout or run sequentially. On macOS, follow the isolated-run editor requirements.

If a writer owns the same build directory, wait for it to finish before launching that build. Independent projects can share a disk. Investigate disk-space failures separately. A memory warning never triggers a retry or changes the test result or artifact identity.

## Verify required tests and loaded modules {#strict-automation}

### Everyday functional checks {#daily-automation}

If you changed launch behavior, run the launch case. UBT schedules any necessary incremental work. The editor still runs the test when UBT reports that the target is up to date.

```sh
ueagent run --native --project MyGame.uproject --test MyGame.Flight.Launch
```

Suppose both launch and landing must pass. A group check can return `PASS` when only launch appears in the report. Before starting, save a nonempty list of required names in a UTF-8 file called `expected.json`. Each entry must be a unique, case-sensitive `fullTestPath` equal to the selector or within its dotted group. Wildcards are invalid.

```json
["MyGame.Flight.Launch", "MyGame.Flight.Land"]
```

```sh
ueagent run --native --project MyGame.uproject --test MyGame.Flight --expect-tests expected.json
ueagent check-report RUN/Automation/index.json --test MyGame.Flight --expect-tests expected.json
```

Use actual project test names. If a matching report already exists, run only the second command and replace `RUN` with the original run folder. `--expect-tests` requests a completeness check only. A standalone report cannot establish build success, normal editor exit or module identity. An offline check preserves a confirmed artifact conflict recorded in the corresponding `result.json`.

A routine run keeps the [project and resource checks](../Guides/HYGIENE.md#build-resources). DevKit checks available UBT receipts and module manifests, then takes one snapshot of module paths for the editor PID. In `result.json`, compare expected paths in `artifact.module_paths` with observed paths in `artifact.loaded_paths`. A module may load after the snapshot. A missing observation leaves identity `UNVERIFIED`. Matching paths alone cannot establish provenance.

The routine identity check skips repeated polling, build input scans, cold build bindings and strict hashes, including DLL and editor hashes. It writes no strict artifact files. Project, engine, LFS, disk and write-conflict checks still apply.

### When to require strict identity

Use `--strict-identity` when a delivery or controlled experiment explicitly requires native module provenance. You can use this option on its own. This example requires both coverage and provenance.

```sh
ueagent run --native --project MyGame.uproject --test MyGame.Flight --expect-tests expected.json --strict-identity
ueagent check-report RUN/Automation/index.json --test MyGame.Flight --expect-tests expected.json --strict-identity
```

An offline strict check infers the original folder `RUN` from `RUN/Automation/index.json`. Existing scripts that pass `--evidence RUN` still request strict verification. Scripts that previously relied on `--expect-tests` alone for strict acceptance must now add `--strict-identity` to the run and offline check. Reuse the original selector and the same list. If the run omitted the list, omit it during verification too.

Read `result.json` for the original build and editor exits. Both `run` and `check-report` separate the selected cases from the full report. Check `failures` for all reported failures.

| Field | Interpretation |
| --- | --- |
| `build_exit`, `editor_exit` | Check each stage that ran. A build failure or abnormal editor exit prevents a successful run. |
| `selected_status`, `cases` | Read the results for the cases selected by `--test`. |
| `report_status` | Check the whole report, including failures outside the selection. |
| `raw_status` | Read the combined outcome before applying the required list or identity policy. |
| `completeness` | With an expected list, `COMPLETE` requires exactly one success or failure per required test. Inspect `missing`, `duplicates`, `skipped` and `unfinished`. Partial coverage yields `INCOMPLETE`. If every required path is absent, check for `NOT_RUN`. |
| `artifact.status` | `VERIFIED` establishes strict provenance. `UNVERIFIED` leaves provenance unproven. A confirmed conflict yields `STALE` and prevents success in both modes. Examples include a different loaded path or a digest mismatch established by a strict check. |
| `strict_identity`, `status` | The first field indicates whether the command requires strict identity. The second determines the exit code. `PASS` returns 0. Other outcomes return nonzero. Inspect the individual results even when the command fails. |

Suppose launch passes but landing fails in the same report. Selecting only launch gives `selected_status=PASS`. Both `report_status` and `raw_status` remain `FAIL`. Narrowing the selector cannot turn that report into a pass.

If both tests pass, UBT and the editor exit normally and the observed DLL path matches the expected path, a missing first build record still leaves provenance `UNVERIFIED`. A routine check can pass. A strict check cannot. Normal work and functional merges can proceed. Never copy a project, delete caches, force a rebuild, rerun passing cases or seek a waiver solely to fill that gap.

Strict verification uses the same build workflow. A new binding requires a clean starting state without reusable project build products and evidence of compilation and linking. An incremental run can reuse a valid binding for the same inputs and products. Both paths require observations of the loaded modules. Retain the full run folder. Strict runs store pre-build, post-build and runtime evidence in `artifact-input.json`, `artifact-build.json` and `artifact.json`. Offline strict verification rechecks inputs and modules at their original paths. Pairing today's sources with existing DLLs cannot establish a past binding.

These checks cover Editor Automation / NullRHI on Windows or Mac and native modules declared in the project descriptor. Blueprint-only projects can use regular functional tests. Third-party plugins, packaged games, rendered output and multiplayer sessions require their own evidence.

## Scale census and coverage-gap audit

Before positioning a project, designing showcase storyboards, or drafting external claims, run a **source-level system census** instead of relying on existing summary narratives:

1. **Audit source before concluding**: traverse `Source/`, plugins, `Config/`, `Content/`, tests, and tooling to record file counts, implemented subsystems, and third-party asset boundaries before choosing scope or labels.
2. **Separate evidence boundaries from system scale**: keep evidence claims tight (never overstate automation or single-host replay as live cross-device acceptance), while reporting implemented subsystems accurately so tight verification language does not understate engineering scope.
3. **Cross-check with a system inventory**: maintain a single-source system inventory against external descriptions, demos, verification records, and user-facing entry points to surface three recurring gaps: (a) claimed externally without traceable backing, (b) substantial implemented systems missing from all docs/demos/tests, and (c) implemented code with no reachable UI/menu entry — **unreachable code is not automatically a defect**; check project design decisions first and classify entries as *reachable*, *cancelled remnant*, or *unimplemented*, never restoring cancelled entries or claiming them externally without explicit approval.
4. **Choose mature tools first**. Compare existing tools by the required evidence. Use OBS for player recordings. For technical work, review available native capture or offline rendering before proposing custom tooling. [Capture selection](../Guides/OFFSCREEN_CAPTURE.md)

| Operation | Side effects and acceptance |
| --- | --- |
| `doctor`, `check-report` | Read environment or evidence. Inspect both JSON and exit status |
| `run --native` | Checks native targets with incremental UBT, start the editor and write reports. Check the project, selected cases, fresh report and editor exit |
| `hygiene audit` | Reads the project and writes a report. Surface scan errors |
| `hygiene release`, association wizard | May delete files or alter system settings. Confirm authorization and recovery first |

Record failures and untested paths separately from passes. Use an explicit input and reproducible scene for visible behavior. If MCP evidence only covers the endpoint, verify the editor project and PID before relying on tool output.

## Reproduce a Blueprint behavior change {#reproduce-blueprint}

On UE 5.8.4 with Monolith installed, run `ueagent pie-lab --monolith "PluginDir\Monolith.uplugin" --movement-fixture`. Set `$project` to the printed project path.

```powershell
ueagent pie --project $project --fixture-bindings off
ueagent pie --project $project --fixture-bindings on
ueagent compare "first run directory" "second run directory"
```

Each run saves the fixture Pawn, injects the same W input and samples its world position. Expect a completed FAIL at 0 cm followed by PASS above 5 cm. Inspect `events.jsonl`, `capture.json` and the frame images. Store game-specific maps and input sequences in the game's scenario JSON and pass it with `--profile`.

## Record gameplay

- Use `ueagent uap-lab --audio --standalone-trace` for the disposable host. Install the C++ toolchain, Git and media extra. The first run fetches and builds the pinned UnrealAgentPlayer.
- To capture your own game, run `ueagent setup --capture-project MyGame.uproject` with the editor closed. Build its Editor target, start audible PIE, then run `ueagent record MyGame.uproject --seconds 10`. This uses Monolith's editor Python interface. Inspect the MP4, WAV and the game-time and wall-clock fields in `capture.json`.
- With an idle, preconfigured OBS scene, use `ueagent media record --scene "scene name" --seconds 10 --run "existing run directory"`. The scene selects the audio sources. Use `ueagent media extract video.mp4 --seconds 1 --audio --run "run directory"` to extract a frame and audio track.

For a silent WAV, check the scene's audio source and the editor's background audio setting. Disable background CPU throttling if only a few frames per second are captured. Pass `--min-fps 20` to fail below a required source rate. Inspect `source_fps` and `max_frame_gap` separately from the MP4's encoded 30 fps.

Use a [Scenario](../Reference/PROJECT_PROFILE.md#scenario) to play and record in one run. Compare clips with `ueagent media compare before.mp4 after.mp4 --start 0 --end 4 --interval 0.5 --run .` to export side-by-side frames and their timestamps.

For raw viewport capture, `ueagent media check-frames frames.csv` checks consecutive engine frame IDs and reports capture-clock intervals. A minimal CSV has `time,engine_frame` as the header and two records such as `0,100` and `0.017,101`. For a fixed-step project replay, run `ueagent media check-frames events.jsonl --first 120 --last 179 --fixed-fps 60`. JSONL sample rows use `type: "sample"`, `frame`, `engine_frame`, and `game_delta_s`. The bounds are inclusive. Missing endpoints, repeated frames, and mismatched steps produce errors. Check video decode and audio separately. Capture-clock intervals and simulation steps each measure a different part of the pipeline from presentation timing.

Place a disposable project under `UEAGENT_ARTIFACTS/Labs` and run `ueagent verify-animation <project.uproject>`. The command creates a fixture from engine tutorial assets and records Layered Blend, state-machine, and Montage PIE samples in `calls.jsonl` and `result.json`.

## Diagnose animation from source data

1. Use Git history, generation manifests, and import settings to scope the affected batch. Record the source clip, target package, skeleton, generator version, and recipe. Check that callers propagate returned poses. For example, Unreal Python's `set_bone_pose` returns the updated pose.
2. At matching keys or normalized phases, compare source forward kinematics, the expected retargeted pose, raw `AnimSequence` tracks, and compressed evaluation. Check key-bone translation and rotation, the reference pose, the additive base, and root motion. Compare the absolute pose of stationary tracks as well.
3. Rebuild confirmed damaged targets. Restart the Editor, reload from disk, and verify the evaluated poses. Cover an expected moving clip and a valid static pose in baker regression checks. Once upstream tracks and evaluation are verified, diagnose the AnimGraph, Montage, IK, and runtime displacement.
4. Replay the same inputs and camera positions to evaluate the visible result. For footwork, inspect lift, landing, and weight transfer together with feet, pelvis, torso, head, and hands. World-space toe trajectories and ground clearance can locate suspected sliding. Inspect the complete action to judge support. Record findings, versions, sample frame numbers, and replay inputs, and keep media that demonstrates the visible difference.

## Acceptance levels

| Level | Pass condition |
| --- | --- |
| Automation PASS | All specified automated tests and assertions produce the expected results on the identified build. |
| Capture PASS | The recording fully decodes. Game audio, sync, duration and frame rate meet the delivery specification, and the capture logs and SHA-256 match the source file. |
| Player Path PASS | A player completes the target actions through the actual menus, supported inputs and available camera permissions in the identified build. |
| Showcase PASS | All three checks above pass and the full OBS take meets the [single-take and delivery requirements](../Guides/MEDIA.md). |

Record these results separately. A working file establishes capture quality. A test result establishes the asserted behavior under its test conditions. A successful player path establishes reachability. Require all three for a public player showcase.

Scenario, Probe and fixture results are technical evidence. Run project Probe code only in a trusted test environment. State-changing fixtures belong in an isolated test project. See the [Scenario profile](../Reference/PROJECT_PROFILE.md#scenario) for execution and permissions.
