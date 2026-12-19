# Storage budgets, caches and Git LFS

## Build resources

Version 0.14.0 adds shared planning and incident records for Windows and macOS. Decide what evidence is needed before compiling. These read-only examples do not start UE.

```sh
ueagent resources status
ueagent resources plan MyGame.uproject --target MyGame --fresh --peak-gib 8
ueagent run --native --project MyGame.uproject --test MyGame.Smoke --dry-run
ueagent hygiene package-build MyGame.uproject --dry-run
ueagent resources history
```

### Protect available RAM during compilation

Use `resources plan` to preview these options. They apply to the direct UnrealBuildTool (UBT) step of a single-target `resources build` or `run --native`. They do not cover the subsequent editor session, gameplay, cooking or combined packaging. Check the installed command's `--help` for availability.

| Option | Behavior |
| --- | --- |
| `--memory-floor-mib N` | Choose the minimum available physical RAM for this host and workload in MiB. Omitting the option or passing `0` keeps the existing pressure checks alone. A positive integer adds a check about every 200 ms. Planning and launch require a reading above the floor. A reading at or below it during compilation stops the build even under the standard `warn` policy. Available memory can fall further between samples. |
| `--retry-on-pressure` | Allow one conditional retry within this invocation. The default is off. Both a positive floor and retry require monitoring. |
| `--no-uba-detour` | Windows UE 5.9 only. DevKit passes `-UBANoDetour` to UBT to disable file interception for this build. The local UBA executor and concurrency checks remain in use. User and engine configuration files stay unchanged. |

For example, a host that needs 2 GiB for other applications can preview `ueagent resources plan MyGame.uproject --target MyGame --memory-floor-mib 2048 --retry-on-pressure`. If the plan allows execution, change `plan` to `build`. The plan records the floor in bytes under `memory_floor_bytes` and the switches under `retry_on_pressure` and `no_uba_detour`.

### Decide whether a stop needs approval

DevKit uses UBT options to control compilation, psutil to sample memory and identify processes, and OS facilities to stop the managed build tree. An external script that kills `ueagent` can prevent the supervisor from recording the outcome.

- **Confirmed pressure stop.** DevKit records `pressure_stopped` only after a pressure trigger and confirmed exit of the managed build tree. This stop needs no acknowledgement. The build remains unsuccessful unless a later attempt succeeds. Preserve the logs and check `resources status` for other active jobs or holds.
- **Retry conditions.** When enabled, DevKit waits up to 120 seconds. Available RAM must recover to at least its initial planning level and exceed the configured floor. Probes must show ten consecutive seconds with sufficient RAM, no pressure flags and no other compiler activity. Other active jobs or holds block the retry immediately. DevKit then replans in conservative mode with one action at a time. Each attempt keeps separate evidence. The new plan links to the prior job through `retry_of`. A timeout, refused plan or second stop ends this invocation.
- **Strict verification.** An interrupted cold build with `--expect-tests` gets no automatic retry. Keep that workspace. If a new binding is needed, complete the build and [strict checks](../Agent/VERIFICATION.md#strict-automation) in a separate clean checkout. Leftover incremental outputs cannot establish the original inputs.
- **Manual recovery.** Check `approval_required` for pending holds and `conservative_next` for conservative replanning. The historical interruption flag `recovery_pending` can stay true after acknowledgement. Follow the next section after a freeze, lost supervisor, uncertain child termination or failed concurrency checks. A retry never clears an existing hold.

### Review an unfinished build

Check `active`, `latest`, `consecutive_failures` and the last stage. Never retry automatically after a started build lacks a completion record or a user reports a freeze. Rebooting and passing a disk check do not lift the hold.

1. Inspect UBT, UAT, UBA and compiler PIDs, creation times and project ownership without changing them. Compare `commands.jsonl`, `build.log`, UBT/UAT logs, exit records and system events for the same interval. Review Windows storage, exhaustion, WHEA and shutdown events or Mac system logs and memory pressure. The last log line cannot pinpoint a freeze.
2. SQLite transactions coordinate workspaces for the same user. Check for a lost owner, PID reuse or a changed boot time. A live child prevents clearance. Treat unverifiable identity as unknown. Compiler errors, cancellation and timeout have separate records. Wait and retry a managed volume lock only when it demonstrably blocked startup and neither incident condition applies. Investigate ambiguous starts first.
3. For an untracked native freeze, `ueagent resources hold` writes a hold without killing processes. Summarize evidence, unknowns and one proposed change. For example, change concurrency alone with matching targets and cache state. After explicit user approval and confirmation that writers have stopped, run `ueagent resources acknowledge ID --approved` for that record. It never replays a command. Reassess before a single-target build. CI returns nonzero on refusal without prompting or self-approval.
4. Preserve logs, caches and intermediates. Never automatically kill user processes, edit global UBT settings, disable UBA, move the page file or change drivers or firmware. Repeated compiler errors alone do not establish system failure.

### Workspace and load

- Prefer a suitable trace for an Insights lesson. Try a matching package for an existing feature, then a verified isolated workspace, incremental compilation and finally a fresh copy. Use `resources plan` with `--purpose learn --evidence sample.utrace` to identify a candidate. Check provenance, revision, local edits, engine, plugins, configuration and content. Existence alone cannot establish a match. Older packages cannot validate newer source. Match inputs, cache state and capture intervals for strict A/B work.
- Protect the original project and uncommitted work. Keep the lab input manifest, engine Build ID and logs. Avoid cross-version binaries, hard-linked writable trees and blind Intermediate copies. Bounded target directory checks look for precompiled headers (PCHs) and Makefiles. Plan for a cold build if no matching PCH is seen. UBT decides reuse. Mark new labs with `--fresh`. Planning with `--rebuild` models cold work without cleaning.
- Check engine, targets, available RAM, processes and free space by volume in the JSON. The host probe has an eight-second timeout. Unavailable metrics are `unknown`. Missing critical memory, process, engine or disk-space evidence blocks execution. The default compilation estimate is 2 GiB. Adjust `--peak-gib` as needed. For large work, also total peak growth on each output volume, round up and run `ueagent hygiene preflight <existing-directory> --peak-gib <estimate>`. It checks free space minus that estimate against the reserve on the supplied volume only. Below the greater of target and reserve it reports `below_target=true`. Project overrides load only when that directory directly contains exactly one project descriptor. Passing says nothing about memory, concurrency or I/O safety.

### Execution and monitoring

Once approved, `ueagent resources build MyGame.uproject --target MyGame --build-policy conservative --max-actions 1` compiles one target. Verify the actual command and logs. Apply the same planning and recovery rules to Build.bat, Build.sh, RunUAT, UnrealBuildTool and generated scripts. The CLI cannot intercept arbitrary native commands. Never bypass a blocked plan.

- The storage files below accept `buildPolicy`, `maxParallelActions`, `serialTargets`, `allowHeavyOverlap`, `resourceMonitor` and `pressureAction`. Per-command `--build-policy`, `--max-actions` and `--monitor` take priority. Remove overrides to restore defaults. Default `auto` considers headroom, cold work, storage, target count, competing compilers and interruptions. Balanced mode normally delegates to UBT. A stored limit of 0 means automatic. Conservative mode uses one target and one action at a time. Performance mode requires explicit selection. Both jobs must opt in to overlap. Risk limits and volume locks still apply. Both Boolean settings default to false.
- Direct UE 5.8 and 5.9 builds support `-MaxParallelActions=N`. Check the MaxProcessorCount override and local UBA executor messages. A requested cap and an executor-reported limit are distinct from instantaneous process counts. No work is recorded separately. Missing or conflicting cap evidence blocks later stages. BuildCookRun's `-ubtargs` cannot guarantee coverage of the Editor target. Combined packaging and BuildPlugin refuse policies requiring serialization or an explicit cap. Only the editor receives `--editor-arg`. Native UBT checks still apply with `--skip-build`. Keep the Unity, PCH and UBA defaults for routine builds. Local UBA execution, Detour file interception and complete UBA disablement differ. In the inspected versions `-NoUBA` can retain the local executor.
- Managed Automation, packaging, PIE, Scenario and recording share job records. Coordinate trusted external non-build programs with `ueagent resources wrap --kind insights -- <executable> <args>`. Other kinds include shader, cook, gauntlet, pie, obs and render. This wrapper coordinates occupancy only. It does not limit internal threads or replace a build plan.
- The ledger and rotating samples live under `%LOCALAPPDATA%/UEAgentDevKit/Resources` on Windows or `~/Library/Logs/UEAgentDevKit/Resources` on Mac. History shows the latest 100 jobs. Outstanding holds remain visible separately. Full resource samples run every 5 seconds by default, every 15 with `minimal`. High-risk plans refuse `off`. Each job keeps two segments of about 512 KiB each. Review trends and sustained pressure over at least three observations spanning ten seconds. Default `stop` attempts to cancel the managed process tree and withholds later stages. High risk overrides `warn`. No protection code can be guaranteed to run once the OS freezes.

### Windows build guardrails

In one anonymized case, a 16 GB Windows host used an external USB SSD for the engine, project and output, with a page file on a hard drive. Two UE 5.9 dual-target builds froze the machine during compilation with 183 and 170 actions and limits of 5 and 6. A successful run reused Game PCHs and also saw a full storage queue. Parallel PCH generation, file access and paging pressure remain hypotheses. No specific engine, executor, paging or hardware fault was established.

For that workload start with Game alone and one action, recheck resources before Editor and decide separately whether to cook. Separate packaging, recording and Insights. Do not raise concurrency automatically. This example does not permanently limit all 16 GB machines.

## Git pre-commit check

Since 0.12.1, the PyPI wheel ships the installer, template and checker. Choose the root containing `Hooks/` and make that root available to Git. Git and Python 3.11+ are required.

- **PyPI / uv installation**. Run the query below with the Python interpreter that owns the installed distribution. It prints the package’s `share/ueagentdevkit` directory. For `uv tool install`, the interpreter is `(uv tool dir)/ueagentdevkit/Scripts/python.exe` on Windows or `$(uv tool dir)/ueagentdevkit/bin/python` on macOS.
- **Source checkout**. Run `git rev-parse --show-toplevel` inside the DevKit repository. Use the repository root containing `Hooks/install.py`.

```powershell
$kitPython = Join-Path (uv tool dir) 'ueagentdevkit/Scripts/python.exe'
$env:UEAGENTDEVKIT_ROOT = & $kitPython -c "from importlib.metadata import distribution; d=distribution('ueagentdevkit'); print(next(d.locate_file(p).resolve().parent.parent for p in d.files if p.as_posix().endswith('share/ueagentdevkit/Hooks/install.py')))"
& $kitPython (Join-Path $env:UEAGENTDEVKIT_ROOT 'Hooks/install.py') "<project>"
```

```sh
kit_python="$(uv tool dir)/ueagentdevkit/bin/python"
export UEAGENTDEVKIT_ROOT="$("$kit_python" -c "from importlib.metadata import distribution; d=distribution('ueagentdevkit'); print(next(d.locate_file(p).resolve().parent.parent for p in d.files if p.as_posix().endswith('share/ueagentdevkit/Hooks/install.py')))")"
"$kit_python" "$UEAGENTDEVKIT_ROOT/Hooks/install.py" "<project>"
```

The examples use a uv-installed wheel. For pip, use the same query with that environment’s Python. For a checkout, set the variable to the repository root and invoke the same installer. Replace `<project>` with the project working tree. Verify the staged check with `git -C "<project>" hook run pre-commit`. To persist discovery for other Git clients, set `UEAGENTDEVKIT_ROOT` in their environment or write the root to the per-user UTF-8 file:

- Windows: `%APPDATA%/UEAgentDevKit/root.txt`
- macOS: `~/Library/Application Support/UEAgentDevKit/root.txt`

Both settings accept an absolute path or a path starting with `~`, including spaces. Write the path without surrounding quotes in the config file. When `UEAGENTDEVKIT_ROOT` is set, it takes precedence even if its value is invalid. Restart a Git GUI opened before a Windows user environment change. After moving DevKit, update the active setting and repeat the check in the `git hook run` check. The project Hook can stay installed.

Use `--migrate` with the install command for an installed two-line legacy hook. The installer recognizes the old absolute-path command and saves its original bytes as `pre-commit.ueagentdevkit-legacy` beside the active hook. It reports a conflict for custom, edited, or unrelated hooks. Relative `core.hooksPath` resolves from each working tree root. The default location in the Git common directory is shared by linked worktrees. An absolute custom location may also be shared. Confirm the printed path when installing in a linked worktree.

Repeat the install command to check the installed version. Run it with `--uninstall` to remove this managed hook or restore the saved legacy file. A restored absolute path can fail again if DevKit has moved. If an operation was interrupted and a backup or a lock remains, inspect both the active hook and backup before removing a stale lock or retrying. Keep the backup until the desired hook is verified.

The hook probes Windows `py -3` and then `python3` and `python` as available. On macOS it probes `python3` and `python`. If discovery fails, repair the environment or config path, restore the checker, or make a supported interpreter visible to Git, as indicated by the error. If generated paths are staged, remove those paths from the index and retry. Hook failures leave staged entries and files in place.

Run `python -m pytest -q Tests/Hygiene/test_hooks.py` with the DevKit development test environment. The suite uses real Git commits in temporary repositories. On Windows, set `UEAGENT_HOOK_TEST_FROM` and `UEAGENT_HOOK_TEST_TO` to writable directories on different drives to exercise drive-letter migration. The Windows and macOS workflows run the portable cases. The macOS job prints and checks the runner architecture.

On Mac, run `ueagent hygiene assets PROJECT` in a closed disposable lab. Set `UE5_ROOT` if automatic engine discovery cannot find the SSD installation. The report lists Asset Registry references. Dynamic loads and entry maps remain protected.

## Verifying removable-drive archives

Check the source inventory, linked Git directories, local LFS objects and external engine dependencies before handoff. Stop build, capture and sync writers affecting the source. For a Store backup, run `7z a -t7z -mx=0 -snl -snh -sse <destination.7z> <source-folder>` from the source parent. Put the archive and any working directory on the destination. Include hidden and ignored files. Check the source inventory against the archive listing and record any changes during the copy. A Windows device name can become a zero-byte entry in a structurally valid archive. For that mismatch, read the source through its extended path and keep the original bytes under a portable name with the digest, original path and restore instructions.

Run `7z t <archive>` without extraction. Group multipart RAR, split ZIP and numbered volumes by directory and set name. Use the format's entry volume and check for gaps. Hash each physical volume with `Get-FileHash -Algorithm SHA256`. Process large sets serially. Compare existing trusted digests by unambiguous relative path, keep the earlier records, and report missing parts, password requirements, read errors, format errors or checksum mismatches individually. Keep the new checksums, byte sizes, timestamps and test results beside the backup. Opening, compiling and running the restored project are separate migration checks.

## Large UE project migration and filesystem conversion

When migrating large Unreal Engine projects and engine trees across different storage media, or converting an exFAT drive to NTFS, extend the archive verification workflow above with media-aware staging and a mandatory pre-format gate.

### Storage media and transfer strategy

- **SSD → SSD**: Prefer direct file copy (`Robocopy` or `FastCopy`) to avoid redundant pack and unpack passes.
- **SSD → HDD**: For hundreds of thousands of small files, consider packing into a single sequential archive file on the HDD to avoid heavy random seek and per-file metadata overhead.
- **HDD → SSD**: Restoring from a single sequential archive reduces random small-file reads on the HDD.
- **HDD → HDD**: Choose between sequential archiving and direct copy based on file count, dataset size, and drive behavior.
- **LAN transfer**: Choose direct copy or archive-then-transfer based on network throughput and destination disk performance.

HDD bottlenecks stem primarily from random seeks and metadata writes on small files, whereas sequential I/O is typically much faster. Because cache behavior, queue depth, and datasets vary, do not state as an absolute rule that an HDD can never use `Robocopy /MT`; test on the actual media.

### Archive formats and algorithms

- **7z Store (`-mx=0`)**: Avoids compression CPU overhead and fits fast single-file staging to an HDD; combine with `-mmt=on -ms=off -snl -snh -sse` to preserve links and stop on errors.
- **TAR Store**: A lightweight uncompressed container option, though cross-platform paths and special files still require explicit checks.
- **TAR + Zstd**: Suited when balancing compression ratio against speed.
- **ZIP Deflate**: Useful for universal compatibility, but rarely the default fastest choice for large UE migrations.
- **Robocopy / FastCopy**: Suited for direct file-to-file transfers when a single-file container is unnecessary.

Distinguish single-pass compression speed from end-to-end migration time (archive + verify + format + restore), and do not generalize unmeasured tool benchmarks into universal rules.

### Filesystem conversion (exFAT to NTFS)

- Windows provides no in-place lossless conversion from exFAT to NTFS (`convert.exe` only supports FAT/FAT32); always follow **full backup → verify → format → restore**.
- NTFS with its default allocation unit (typically 4 KiB) is generally much better suited to UE workspaces containing hundreds of thousands of small files than large exFAT clusters (such as 128 KiB).
- Actual space reclaimed depends on the original allocation unit size, file size distribution, directory count, and filesystem metadata. Never equate logical file bytes with allocated volume space.

### Migration integrity and pre-format gate

1. **Pre-migration inventory**: Record physical disk numbers, models, bus types, health status, filesystems, and allocation unit sizes. Generate a complete source inventory (relative path, type, size, modification time, attributes, and special flags) in a separate report folder on the staging drive. Audit `$RECYCLE.BIN` and `System Volume Information` independently rather than treating them as project data.
2. **Three distinct verification checks**: Run `7z t` for archive integrity, cross-check `7z l -slt -sccUTF-8` against the source inventory (use `-sccUTF-8` so non-ASCII paths are not mangled by the console codepage), compute a whole-archive `SHA-256`, and re-check the source volume to confirm nothing changed during archiving. None of these checks replaces the others.
3. **Reserved device names and links**: A Windows reserved device name (such as `NUL`, `CON`, or `PRN`) can be archived by 7-Zip as a 0-byte entry while exiting 0 (`Everything is Ok`), and extraction can leave a renamed 0-byte stub (such as `_NUL`). Read the original bytes via its extended path (`\\?\...`) before archiving, store a portable copy with its SHA-256, and restore and re-verify via the extended path afterward.
4. **Mandatory pre-format stop**: Never format the source volume until inventory comparison, CRC testing, special-file verification, whole-archive hashing, and explicit user approval are all complete. After restore, verify every relative path, count, and byte total against the source inventory, and retain the archive until UE project acceptance is complete.

### UE project-specific precautions

- Do not delete `Intermediate`, `DerivedDataCache`, or `Binaries` by default during migration.
- Plugin `Binaries` may be the only usable precompiled dependency; `Saved` and `Artifacts` may hold unique experiment data and must not be excluded as generic caches.
- Include Git worktrees, uncommitted changes, submodules, and local Git LFS objects verbatim. Use read-only Git checks during acceptance; do not run `git reset`, `clean`, `checkout`, or `pull`.
- Verify `.uproject` engine associations, enabled plugins, and external engine dependencies. Passing file restoration does not equal passing compilation and runtime acceptance; rebuilding DDC, Intermediate, or shader caches on first launch is normal.

### Anonymized measured case study

The following anonymized record summarizes an exFAT-to-NTFS conversion of a portable USB SSD (128 KiB exFAT cluster) staged through an internal SATA HDD (4 KiB NTFS cluster), separating estimates from measured results:

- **Dataset (measured)**: Multiple UE 5.4 / 5.8 projects, two engine installations, and asset folders totaling `783,267` files and `158,452` directories (`146.52 GiB` / `157,327,875,239` logical bytes). Before conversion, the exFAT volume used `250.57 GB`; a 128 KiB cluster estimate for files alone was `231.05 GiB`, which together with directory clusters matched the observed volume allocation.
- **Special file (measured)**: One Windows reserved-name file (`3,468` bytes) was archived by 7-Zip as 0 bytes with exit code 0. Its raw bytes were backed up via extended path with SHA-256, restored via extended path after extraction with a verified SHA-256 match, and the 0-byte renamed extraction stub was removed.
- **Measured timings and throughput**:
  - 7-Zip Store archive (`-t7z -mx=0 -mmt=on -ms=off -snl -snh -sse`): `146.53 GiB` single archive in `4,618.85` s (77.0 min), average `32.49 MiB/s` (bounded by small-file traversal rather than peak sequential HDD speed).
  - `7z t` integrity test: exit `0` (`Everything is Ok`) in `803.01` s (13.4 min, ~`186.9 MiB/s` sequential read).
  - Whole-archive `SHA-256`: `791.63` s (13.2 min, ~`189.5 MiB/s` sequential read).
  - `7z l -slt -sccUTF-8` inventory diff: `0` missing files, `0` missing directories, `0` unexpected size mismatches (only the documented `3,468`-byte reserved-name delta), and `0` source changes during archiving.
  - Post-format NTFS (4 KiB default cluster) `7z x` restore: exit `0` in `7,141.52` s (119.0 min), average `21.01 MiB/s`; `0`-byte logical delta across all `783,267` files after restoring the reserved-name file.
- **Volume result and acceptance scope (measured)**: Allocated space on the SSD dropped from `250.57 GB` (exFAT, 128 KiB cluster) to `148.90 GB` (NTFS, 4 KiB cluster), reclaiming `101.67 GB` with zero data loss. Both engine executables, all `.uproject` descriptors, and read-only HEAD/LFS indices across 14 Git repositories verified intact; the staging archive remains retained pending interactive Editor launch, native C++ build, and PIE acceptance.

## Development runs and release candidates

On Windows and macOS, apply the [build guardrails](#build-resources) first.

Development scenarios run inputs and assertions by default. Explicit audio and video settings still apply. Select `--mode diagnosis` and specify `seconds` for a short capture. UBT checks dependencies on every native target run. Keep DDC, Zen, Cook and active-target intermediates available to UE.

Use a flat JSON object in `%LOCALAPPDATA%/UEAgentDevKit/storage.json` for machine defaults and `Config/UEAgentStorage.json` for project overrides. Defaults are 20 GiB for `reserveGiB`, 50 for the advisory `targetFreeGiB` and 30 for `packagePeakGiB`. The existing budget environment variables take precedence. Automation and packaging coordinate managed writers for the same user and sample project, output and temporary volumes. Volume deltas include unrelated activity.

`keepSuccessfulLogs` retains verbose logs for the two latest passing runs of each project/test by default. Results, failure evidence and unregistered legacy logs remain available. Place `.keep` in a run or package directory to protect it. Set `autoPruneOwnedScratch` to false to disable retirement, `reuseCompatibleLabs` to false to refuse lab reuse, or change `recordByDefault` to request capture.

1. Run `ueagent hygiene package-build MyGame.uproject` and test the executable in the returned stage. Inspect `ueagent hygiene package-status MyGame.uproject` for the candidate and current IDs.
2. Record the candidate ID and the actual acceptance check in JSON, for example `{"candidate":"<id>","status":"PASS","check":"Both clients entered the same session"}`. Add `"rebuildVerified":true` only after checking rebuild inputs.
3. Run `ueagent hygiene package-accept MyGame.uproject <id> --evidence acceptance.json`. Use `--pin` for a milestone. The default `keepPlayablePackages` is one. Promotion commits the current pointer before retiring registered files and logs of reproducible older stages.
4. After an interruption, follow the [build guardrails](#build-resources) for read-only investigation. Once the build has ended and you decide to dismiss the candidate, inspect its lifecycle, logs and current ID. Run `ueagent hygiene package-reject MyGame.uproject <id>` to dismiss the candidate and retain the incident. Source, plugin dependencies, Git/LFS and external deliveries stay under project ownership.

On macOS, the same candidate commands target Apple Silicon and use the returned `launcher` inside the staged app. Set `UEAGENT_ARTIFACTS` and `TMPDIR` to SSD directories. Mac packaging uses SSD cache folders below the artifact directory by default. The existing `UE-ZenDataPath` and `UE-LocalDataCachePath` environment values override those locations. Test the staged game before promotion. Mac retirement checks manifest ownership and open files before moving the old stage out of its launch path and validating it again.

On macOS, `hygiene plan`, `archive`, `verify` and `restore` use the same owned-run hashes and archive objects. Restore publishes without replacing an existing file. Mac scratch release requires the approved plan digest, a decoded and hash-verified run, a verified archive restore, an idle writer check and the original file identity. An open reader or writer blocks release. A retention check timeout defers cleanup. For cross-volume migrations, check volume identity with `hygiene volumes` and verify the copied tree and SHA-256 with `hygiene migration SOURCE COPY`.

UBT text logs accept `-Log=`. Installed UE 5.8 rotates its shared UBA trace before parsing that argument. UAT accepts child environment variables `uebp_LogFolder` and `uebp_FinalLogFolder`. Use a fresh run-owned directory because UAT can clear its log folder at startup. Win32 32/33 indicates a sharing or lock conflict. Identify active writers. For Win32 5, inspect effective delete access on the named file, parent directory policy and security events at the time of failure. Follow the [build guardrails](#build-resources) before resuming. Record a log initialization failure as a build environment failure.


```powershell
ueagent hygiene preflight . --peak-gib 4
ueagent hygiene audit .
ueagent hygiene lfs-audit . --verify-content
ueagent hygiene cache-review .
ueagent hygiene volumes .
```

The audit commands write JSON reports. Stop if preflight returns `allowed: false`. Reduce the actual workload or choose a volume with sufficient space, then estimate again. Never lower the estimate just to pass. LFS auditing checks local state. Remote recoverability requires a separate download and verification.

For a cleanup, run `volumes` before and after on a directory that will remain on the target volume. On NTFS, `fsutil hardlink list "path\to\candidate"` shows the names of an existing file. Check before unlinking it. Its storage can remain allocated while another name exists. Leave upload queues to the sync client.

Select OBJ and PCH files by build target and configuration so the active Editor can reuse its incremental build. For a duplicate staged build, compare complete relative-path and SHA-256 manifests, including executables, symbols and cooked content. Stop on any difference and verify the retained manifest after cleanup. For disposable edit segments, first resolve the cut list against the original video, audio and timing records and retain the edit script.

`plan` creates a candidate plan. `archive` and `restore` write files. `release` can delete source files and requires `--approve`. Use it after checking the plan, backup and restore. Keep uncommitted assets, evidence and unique files. [Evidence and recovery](/en/Architecture/ARTIFACTS.md)

Check the output volume before large experiments and reuse a disposable host. After acceptance, use the evidence-retention and batch-cleanup rules below: keep final clips, structured records, key logs, scripts, input configuration and representative frames. Remove redundant raw frames only after the final clip decodes and its digest verifies, event frames are retained, and no later consumer needs the source. Intermediate and DerivedDataCache can be removed after all writers stop; review other Saved, Artifacts and staged build files by role rather than extension. Clear sync-client staging data only after its queue is complete and cloud content is recoverable. Use remote CI to build Python packages and the docsite when possible.

Default to one current playable local package per project, including its runtime files. Record earlier build SHAs, verification outcomes, and rebuild commands in text. Use frame numbers, pose measurements, and replay inputs when they capture the finding. Keep one representative media artifact when the visible difference matters, and clear duplicate video and raw frame sequences. Retain baselines and reproduction inputs the user explicitly wants.

When the user specifies the Windows Recycle Bin, use it on the original volume. Check volume support and capacity first, then work in small batches and verify that the entries actually appear in the bin. An absent source path or successful API return alone cannot establish recoverability. Stop subsequent batches if entries cannot be verified. Permanent deletion, emptying the bin, and cross-volume moves each require authorization. Report bytes removed from working folders and the measured free-space change separately.

## Experiment captures, frame sequences and temporary artifacts

### Evidence retention baseline

After an experiment, identify the evidence needed to review its conclusions before choosing cleanup candidates. Retain final MP4/MKV clips, JSON/JSONL records, key logs, scripts, input and configuration files, acceptance records, hash manifests, and representative media that explains the result.

For each continuous frame sequence, keep at least one frame from the beginning, middle and end. Also keep every event frame needed to explain or reproduce the finding, such as a state transition, hit, clipping event, occlusion, visual discontinuity or before/after difference. Three representative frames are a minimum sample, not a substitute for event frames. Preserve the mapping to the original sequence, frame indices, timestamps and paths. Record dimensions and SHA-256 where needed so the samples remain traceable to the original timeline.

Remove the remaining redundant raw frames only when all of the following are true:

- The final MP4/MKV decodes completely and its SHA-256 matches the recorded digest.
- The JSON/JSONL records, key logs, scripts, input configuration and acceptance record are retained.
- Representative frames and all event frames needed to reproduce the finding are retained separately.
- No investigation, performance analysis, later edit or automation still consumes the frames being removed.
- A cleanup manifest records original paths, file counts, logical bytes and the reason for retention or removal.

If the final clip has not been verified, or raw frames are the only evidence of a finding, keep the raw frames.

### Classify by role, not by extension

- PNG, JPG, BMP, TGA and EXR may be redundant generated frames or unique visual evidence. Thin a sequence using the sampling rules above and verify the retained evidence before deleting its redundant frames.
- BGRA raw frame buffers are disposable only when the final clip is verified, pixel-level analysis no longer needs them, and the capture can be regenerated from retained inputs.
- UTrace / Unreal Insights traces are not generic temporary files. Keep or archive a trace while its analysis conclusions, bookmarks, important intervals and report have not been exported, or while it remains the only performance evidence. Do not delete it merely because it is under Saved or Artifacts.
- PDB files are debug symbols for a particular build. Retain them when crash analysis, production diagnosis or an unreproducible build may depend on them, and record the matching build identity.
- EXE, PAK, UCAS and UTOC files may belong to the current playable package or be the only available Cook output. Retire a superseded staged package only after an accepted replacement exists, source and dependencies are recoverable, its revision and build configuration are recorded, and complete path and SHA-256 manifests have been compared.
- Saved and Artifacts are not cache directories by definition. Inspect autosaves, crash reports, experiment inputs, captures, acceptance evidence and unique assets individually.
- Intermediate and DerivedDataCache are generally regenerable, but stop Editor, UBT, UAT, Automation and other writers before removing them. Cleanup can increase subsequent compile, shader processing and asset derivation time. Do not infer that plugin Binaries, engine binaries or dependencies that cannot be rebuilt from the available source and toolchain are disposable.

### Sync-client staging directories

Remove upload/download staging data for Google Drive or another sync client only after confirming that the owning client is stopped, its queue is empty, cloud objects have finished uploading and can be checked, or an independent backup exists. An inactive client, an old modification time or a directory name containing “tmp” does not prove that the data is disposable. Inventory non-empty staging directories before cleanup.

### Cleanup gates and space accounting

Classify candidates by producer, consumer, rebuildability, uniqueness and active use. Clean in small batches. Check running processes, open handles, Git worktrees, LFS objects and sync queues. Create a pre-cleanup manifest and verify the retained manifest afterward. Stop the batch and preserve source data when ownership is unknown, the scan is incomplete, hashes differ or a consumer remains active.

Report logical bytes removed separately from the measured increase in free space on the same volume. They can differ because of exFAT/NTFS allocation units, hard links, the Recycle Bin, sparse files and sync-client behavior. Do not treat logical size as guaranteed reclaimable space or attribute the entire difference to cluster size.

## When a cleanup candidate may contain unique data

### Aggressive cleanup before moving to another computer

Rank candidates by expected free-space gain. Start with completed cook and staging output, superseded builds and long test frame sequences. Batch-remove identified generated paths after checking ownership and active consumers. When the source and dependencies of an old build remain recoverable, retain its revision, build configuration, rebuild command and acceptance result. Keep representative frames covering key events, the inputs, logs and accepted film. Include any new archive in the net storage cost.

For migration, check the project descriptor's engine version, enabled plugins and binary dependencies. Inspect launch and build scripts for absolute paths, external worktrees, submodules and uncommitted inputs. Keep the latest accepted playable package per project. Use an independent restore test when releasing unique data or relying on a sole backup. Reuse receipts for the same version and record which checks covered inventory, compilation and execution.

### Files that need individual review

- Check what produced the file. A `.obj` in a model source directory can be an authored mesh. A plugin DLL may be the only distributable copy. Inspect autosaves, crash reports and experiment inputs before selecting anything under `Saved`.
- When consolidating PDBs, match the complete file by SHA-256. Keep a mapping from the original build and symbol path to the retained file. After cleanup, use the mapping to locate the symbols and verify their digest. Different builds can produce different PDBs with the same name.
- Budget for the archive and the extracted verification copy while the original still exists. Estimate the peak on each destination volume. For a same-volume archive, include the space consumed by the retained archive when reporting the net gain.
- Before retiring a restore workspace, check for changes made by the verification run, including local configuration and plugin diagnostics. Preserve unique changes and the restore record, then remove or repoint temporary jobs that still reference the workspace. When relying on a Git bundle, also restore any required LFS payloads, uncommitted inputs and external plugins. For a playable milestone, launch the retained build from the restored location.
