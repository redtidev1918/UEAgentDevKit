# Contributing

Start with [contributing](https://github.com/redtidev1918/UEAgentDevKit/blob/main/CONTRIBUTING.md), [security](https://github.com/redtidev1918/UEAgentDevKit/blob/main/SECURITY.md), and the [MIT license](https://github.com/redtidev1918/UEAgentDevKit/blob/main/LICENSE).

## Development and testing

- In a source checkout, run `uv sync --locked` to create an isolated environment, then run `uv run pytest -q`.
- Keep behavior, regression checks, README, Skills, and the bilingual docsite updated in the same change.

## Documentation and CLI reference

- Keep Chinese (`docs/`) and English (`docs/en/`) pages in sync.
- After changing page names or sidebar entries, run `update`, `check`, `navcheck`, and `build` with [docsite](https://github.com/redtidev1918/docsite).
- Refresh the generated CLI help reference whenever CLI flags change.

## Documentation boundaries and inclusion criteria

Explain how to use the toolkit before adding project lessons. Use the five categories below to tell reusable instructions from version-specific notes and results observed in one run.

1. **General principles** (stable across drives, UE patch versions, and projects)
2. **Standard workflows** (reproducible inputs, steps, outputs, and acceptance criteria)
3. **Platform and version notes** (always state OS, engine version, and applicability)
4. **Incident cases** (symptoms, environment, checks, and outcome; mark unconfirmed root causes explicitly)
5. **Measured evidence** (raw observations kept as historical proof, not universal defaults)

Core page boundaries: `Guides/HYGIENE.md` covers safe storage/migration/recovery rules; `Guides/ENVIRONMENT.md` covers OS toolchains and associations; `Guides/DIAGNOSTICS.md` covers troubleshooting workflows; `Reference/COMPATIBILITY.md` covers verified support matrices; `Reference/ACCEPTANCE_HISTORY.md` stores historical runtime evidence.

## Scope of performance tooling {#performance-tooling}

UE captures traces and Unreal Insights exports events. Aggregate timer statistics lose event order. Starting in 0.15.0, `ueagent perf` uses timestamped CSV exports to locate the target frame, merge overlapping waits and check [comparison conditions](Guides/DIAGNOSTICS.md#performance-comparison). This keeps analysis reproducible offline without a separate trace parser.

Use small synthetic fixtures to test waits across boundaries, missing events, duplicate samples and mismatched conditions. Keep raw traces, exports, failing runs, scenarios, gameplay assertions and regression thresholds in the project. Consider automating capture only if it repeatedly blocks reproduction. Before adding GPU support, verify the meaning of tracks, clocks and intervals across projects.

## Build scheduling and diagnostics {#build-monitoring}

The OS manages memory and UBT schedules compilation. DevKit keeps engine defaults unless the user explicitly requests an action limit. It checks project identity, write conflicts and disk space. It verifies test coverage and loaded artifacts separately. Treat memory samples as diagnostics in code, scripts and Skills. Never use them to block, cancel, lock, retry or require approval.

When changing these paths, feed synthetic readings to a monitor supervising a real child process. Cover sudden drops, sustained pressure, legacy settings and failed probes. Check the original exit code and the next launch. Compiler errors, confirmed cancellations and failed verification must not require an unlock. Test lost supervision and reported freezes separately. Prefer an incremental target on Windows. Avoid memory exhaustion, cache clearing and interference with other applications.

## Before release

**Use Windows as the primary UE test platform for shared workflows.** Exercise the affected operations on Windows and repeat them on a Mac when available. Missing Mac runtime evidence for these changes does not block development, merging or release. No per-release waiver is needed.

Compare the candidate with the previous stable release. Select checks by affected behavior and combine all applicable rows. Mac-specific features and new Mac compatibility claims still need their own checks as described below.

| Change | What to verify | Where to run it |
| --- | --- | --- |
| Documentation or translation only | Review both languages, links, site build and the CI jobs that ran | No UE session required |
| Offline tools, CLI help or version output | Check results and exit codes with representative inputs and failure cases. For example, verify that `perf compare` rejects CSV samples with incompatible conditions | No UE session required |
| Platform-specific behavior | Exercise the changed path. Check Windows recordings after a Windows window capture change, or the audio track on Mac after a Mac audio capture change | Test only the affected feature on its platform. Capture checks need no unrelated UE rebuild |
| Shared UE execution paths | Exercise real builds and resource planning for scheduling changes. Check the relevant runtime results and failure paths for changes to editor startup, automation or module identity | Run UE on Windows. Repeat on Mac when available |
| New or expanded compatibility claims | Reproduce the user operation on the proposed OS and engine version | Each new claim needs evidence from that environment |

Keep [Windows CI](https://github.com/redtidev1918/UEAgentDevKit/blob/main/.github/workflows/ci.yml) and [macOS CI](https://github.com/redtidev1918/UEAgentDevKit/blob/main/.github/workflows/macos.yml) for code releases. The Apple Silicon runner checks installation, the CLI and Python tests. It does not launch UE. Check the version, lockfile, changelog, CLI help, bilingual site, packaged Skills and references. Use the remote release workflow to check the wheel, sdist and checksums. Verify the steps to roll back to the previous stable release.

In release notes, list changes, checks and gaps per platform. For example, a shared editor startup change tested only on Windows can ship with the note “Verified on Windows. UE on Mac was not tested.” Neither Windows results nor macOS CI establishes how UE behaves on Mac. Mark unrelated checks as inapplicable. Record known failures as failures and assess their impact separately.

For UE checks, follow [build resource planning](Guides/HYGIENE.md#build-resources) and record the candidate revision, engine version, test host, resource plan, run directory, exit code and verdict. Historical exceptions below apply only to their named releases.

Keep test coverage and provenance separate. For a release that requires both, explicitly pass `--expect-tests expected.json --strict-identity` to `run` and [verify the original run](Agent/VERIFICATION.md#strict-automation) offline. Update older release scripts that relied on the manifest alone. A routine check can pass with `UNVERIFIED`. A confirmed conflict blocks acceptance in either mode. Never force a cold build just to improve an identity verdict.

## Historical 0.14.0 acceptance scope

The target is `0.14.0` stable, with `0.13.2` as the rollback baseline. Record the candidate commit, environment, results and evidence links before publishing.

**Exception for 0.14.0 only.** Real UE builds on Windows x64 and Apple Silicon macOS are waived. The effective compiler concurrency limit and system behavior under real UE builds remain unverified on both platforms. Disclose this in the public release notes. The exception does not carry over to later releases.

- [ ] Pass automated tests and CI on Windows x64 and Apple Silicon macOS.
- [ ] Simulate an interruption and restart the tool. Verify that it does not retry a high-risk build automatically. Test ordinary compiler errors and user cancellation separately. A host freeze need not be reproduced.
- [ ] Check supported UE 5.8 and 5.9 CLI, MCP, diagnostics and recording workflows against the [compatibility matrix](Reference/COMPATIBILITY.md). Record differences and gaps in coverage.
- [ ] Reconcile both documentation sites, packaged Skills and the CHANGELOG. Distinguish guidance, enforced limits and behavior verified on hardware.
- [ ] Roll back from the candidate to `0.13.2`, confirm the CLI version and verify that existing workflows still run.

Limit release claims to verified risk controls. The cause of the Windows host freezes remains unknown.

The plan for `0.14.x` prioritizes UE compatibility, MCP integration, build stability and resource management, bug fixes and security updates. Defer major new modules during maintenance.

## 0.14.1 acceptance fixes (2026-12-15) {#native-acceptance-0141}

Validation used `1f43c24`. The local Windows suite had 233 passes and 14 skips. Windows CI passed. On the first run the editor generated `Config/DefaultInput.ini` after the build, so the changed inputs produced `UNVERIFIED`. A fresh test host with that file prepared before compilation passed the native UE 5.9 test and matched the loaded module to the build. See [platform results](Reference/COMPATIBILITY.md#strict-0141). Hosted runner capacity prevented macOS CI from starting on the candidate. Real UE on Apple Silicon remains unverified. The exception covers these two checks for 0.14.1 only.

**Original reproduction.** The baseline is `main@6696469abf00d2b8da2566e08724ff5a0624a8da`. Tag `v0.14.0` points to `3b83530`. The initial investigation used the minimal Python example below with shortened names and no game assets or UE process.

```python
from Tools.report import summarize

expected = ["Water.Spray", "Water.HistoricalVortex"]
report = {"tests": [{"fullTestPath": expected[0], "state": "Success"}]}
print(summarize(report, "Water"))
```

The observed verdict was `PASS` with one case. The selector alone gives the evaluator no way to know that the second case was required.

### Implementation and evidence

- In `ueagent.py`, `execute` and `_execute` plan resources, build incrementally when needed, launch the editor, read the run's `Automation/index.json` and write `result.json` and `report.md`. Run directories include a timestamp and random identifier. Missing reports usually yield `ERROR`, or `NOT_RUN` if the log explicitly reports no matches.
- In `Tools/report.py`, `summarize` records per-case outcomes, completeness and artifact identity separately. Offline `check-report` retains the original `verdict` semantics when no list is supplied.
- `Tools/artifact_identity.py` records build inputs, outputs and observed module loads in the same run directory. It covers native modules declared by the Windows or Mac project. Missing provenance or unavailable load observations leave the artifact `UNVERIFIED`.

### Strict acceptance in 0.14.1

In 0.14.1, `--expect-tests` also enabled strict identity checks. Offline review used `--evidence` with the original run directory. The list required exact, terminal cases from that invocation. Discovery, prefix matches, similar log messages, skipped and unfinished cases could not establish completion.

Cover the project and worktree, target and configuration, engine, input digests bound at build time, products, launched executable and relevant loaded modules. Identify coverage, reasons and evidence paths. Never manufacture provenance by pairing current sources with existing DLL hashes after an incremental build. A matching commit, successful UBT exit, timestamp, path or file existence alone cannot prove identity.

| Regression scenario | Strict requirement |
| --- | --- |
| Only Spray completed | List HistoricalVortex as missing and mark completeness `INCOMPLETE` |
| Both passed but a known old module loaded | Preserve raw success and mark the artifact `STALE` |
| Same SHA with uncompiled local changes | `STALE` for a proven digest mismatch, `UNVERIFIED` without a reliable binding |
| Correct worktree with a DLL loaded from a proven wrong directory | `STALE` |
| Unknown cache origin, expired record or unobservable module load | `UNVERIFIED` with a nonzero strict exit |
| Both completed and passed with full provenance | Require `VERIFIED` and normal execution for final `PASS` |

Also test zero target executions (`NOT_RUN`), invalid manifests, skips, unfinished cases, old reports, legacy calls and simultaneous faults. Preserve actual `FAIL` and all additional reasons. Only final strict success may return 0.
