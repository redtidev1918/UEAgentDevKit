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

UEAgentDevKit is a developer toolkit first and a knowledge base second. Distinguish five knowledge layers and never promote a single environment incident into a universal rule:

1. **General principles** (stable across drives, UE patch versions, and projects)
2. **Standard workflows** (reproducible inputs, steps, outputs, and acceptance criteria)
3. **Platform and version notes** (always state OS, engine version, and applicability)
4. **Incident cases** (symptoms, environment, checks, and outcome; mark unconfirmed root causes explicitly)
5. **Measured evidence** (raw observations kept as historical proof, not universal defaults)

Core page boundaries: `Guides/HYGIENE.md` covers safe storage/migration/recovery rules; `Guides/ENVIRONMENT.md` covers OS toolchains and associations; `Guides/DIAGNOSTICS.md` covers troubleshooting workflows; `Reference/COMPATIBILITY.md` covers verified support matrices; `Reference/ACCEPTANCE_HISTORY.md` stores historical runtime evidence.

## 0.14.0 release plan and maintenance scope

The target is `0.14.0` stable, with `0.13.2` as the rollback baseline. Record the candidate commit, environment, results and evidence links before publishing.

**Exception for 0.14.0 only.** Real UE builds on Windows x64 and Apple Silicon macOS are waived. The effective compiler concurrency limit and system behavior under real UE builds remain unverified on both platforms. Disclose this in the public release notes. The exception does not carry over to later releases.

- [ ] Pass automated tests and CI on Windows x64 and Apple Silicon macOS.
- [ ] Simulate an interruption and restart the tool. Verify that it does not retry a high-risk build automatically. Test ordinary compiler errors and user cancellation separately. A host freeze need not be reproduced.
- [ ] Check supported UE 5.8 and 5.9 CLI, MCP, diagnostics and recording workflows against the [compatibility matrix](Reference/COMPATIBILITY.md). Record differences and gaps in coverage.
- [ ] Reconcile both documentation sites, packaged Skills and the CHANGELOG. Distinguish guidance, enforced limits and behavior verified on hardware.
- [ ] Roll back from the candidate to `0.13.2`, confirm the CLI version and verify that existing workflows still run.

Limit release claims to verified risk controls. The cause of the Windows host freezes remains unknown.

The plan for `0.14.x` prioritizes UE compatibility, MCP integration, build stability and resource management, bug fixes and security updates. Defer major new modules during maintenance.

## 0.14.1 acceptance investigation (2026-12-15) {#native-acceptance-0141}

**Reproduced, fix pending.** The baseline is `main@6696469abf00d2b8da2566e08724ff5a0624a8da`. Tag `v0.14.0` points to `3b83530`. Only the minimal Python example below ran. It uses shortened names and no game assets or UE process.

```python
from Tools.report import summarize

expected = ["Water.Spray", "Water.HistoricalVortex"]
report = {"tests": [{"fullTestPath": expected[0], "state": "Success"}]}
print(summarize(report, "Water"))
```

The observed verdict was `PASS` with one case. The selector alone gives the evaluator no way to know that the second case was required.

### Where to resume

- In `ueagent.py`, `execute` and `_execute` plan resources, build incrementally when needed, launch the editor, read the run's `Automation/index.json` and write `result.json` and `report.md`. Run directories include a timestamp and random identifier. Missing reports usually yield `ERROR`, or `NOT_RUN` if the log explicitly reports no matches.
- In `Tools/report.py`, `summarize` selects exact names or dot-separated descendants. Offline `check-report` calls `verdict`. Both normally return 0 for `PASS` and 1 otherwise. The runner also checks editor exit and other runtime conditions. An offline report alone cannot establish launch or module identity.
- `begin` in `Tools/Hygiene/lifecycle.py` records Git state, the project descriptor digest and engine information. `build_watch.py` records execution and resource evidence. Connecting build inputs to products and then to modules actually loaded in this invocation remains open. Reuse the existing runner and records.

### Proposed strict acceptance

Keep legacy calls and label their raw results. An explicit option (working name `--expect-tests`) would enable strict mode. Preserve individual results, diagnostics and report locations alongside separate completeness and artifact verdicts. Reject empty or invalid manifests. Count only exact, terminal cases from this invocation. Discovery, prefix matches, similar log messages, skipped and unfinished cases cannot establish completion. Reject historical reports.

Cover the project and worktree, target and configuration, engine, input digests bound at build time, products, launched executable and relevant loaded modules. Identify coverage, reasons and evidence paths. Never manufacture provenance by pairing current sources with existing DLL hashes after an incremental build. A matching commit, successful UBT exit, timestamp, path or file existence alone cannot prove identity.

| Pending regression | Strict requirement |
| --- | --- |
| Only Spray completed | List HistoricalVortex as missing and mark completeness `INCOMPLETE` |
| Both passed but a known old module loaded | Preserve raw success and mark the artifact `STALE` |
| Same SHA with uncompiled local changes | `STALE` for a proven digest mismatch, `UNVERIFIED` without a reliable binding |
| Correct worktree with a DLL loaded from a proven wrong directory | `STALE` |
| Unknown cache origin, expired record or unobservable module load | `UNVERIFIED` with a nonzero strict exit |
| Both completed and passed with full provenance | Require `VERIFIED` and normal execution for final `PASS` |

Also test zero target executions (`NOT_RUN`), invalid manifests, skips, unfinished cases, old reports, legacy calls and simultaneous faults. Preserve actual `FAIL` and all additional reasons. Only final strict success may return 0. Run targeted tests before the full suite and documentation checks. Update the bilingual CLI generator, guides, READMEs, Skills and changelog when implemented. The 0.14.0 real-build waiver has expired.
