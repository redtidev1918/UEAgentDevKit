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
