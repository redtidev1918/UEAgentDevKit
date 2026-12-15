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
