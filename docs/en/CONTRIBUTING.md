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

For UE checks, follow [build resource planning](Guides/HYGIENE.md#build-resources) and record the candidate revision, engine version, test host, resource plan, run directory, exit code and verdict. Archived exceptions apply only to their named releases.

Keep test coverage and provenance separate. For a release that requires both, explicitly pass `--expect-tests expected.json --strict-identity` to `run` and [verify the original run](Agent/VERIFICATION.md#strict-automation) offline. Update older release scripts that relied on the manifest alone. A routine check can pass with `UNVERIFIED`. A confirmed conflict blocks acceptance in either mode. Never force a cold build just to improve an identity verdict.

## Historical 0.14.0 acceptance scope

The old release checklist is [archived in GitHub](https://github.com/redtidev1918/UEAgentDevKit/blob/dc29d808f00e03c8d84255cbc05df030ec8e713d/docs/en/CONTRIBUTING.md#L62-L77). For a new release, use the [current checks](#before-release).

## 0.14.1 acceptance fixes (2026-12-15) {#native-acceptance-0141}

<a id="implementation-and-evidence"></a>
<a id="strict-acceptance-in-0-14-1"></a>

The [original investigation and checklist](https://github.com/redtidev1918/UEAgentDevKit/blob/dc29d808f00e03c8d84255cbc05df030ec8e713d/docs/en/CONTRIBUTING.md#L78-L115) used the flags as they worked in 0.14.1. For current versions, see [strict Automation verification](Agent/VERIFICATION.md#strict-automation): use `--expect-tests` for required cases and `--strict-identity` for artifact identity.
