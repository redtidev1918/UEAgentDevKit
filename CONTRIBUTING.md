# Contributing to UEAgentDevKit

UEAgentDevKit is an Unreal Engine development toolkit for AI agents. Make changes on a branch. Reuse the existing CLI, four Skills, provider router, VitePress site and release workflow.

## Where a fact belongs

| Reader's question | Authoritative source |
| --- | --- |
| What does the toolkit do? How do I start? | The two READMEs introduce the product, one public demonstration and the shortest install path. Keep release numbers, experiments and developer diaries elsewhere. |
| What should an agent do next? | A Skill contains its trigger, one working entry point, a decision and a stopping condition. Put low-frequency procedures in a task guide. Ship necessary references with the distribution and check them in both wheel and sdist. |
| How do I perform this task? | The bilingual quick start, tutorials and guides own runnable procedures. Generate CLI syntax from the live parser. |
| Is this capability supported? | The current support matrix describes scope, integration type and limitations. Archive dated observations in the historical acceptance record and link to them. |
| How is it implemented? What changed? | Architecture pages map owners and data flow to source. Release notes and CHANGELOG own version history. Game repositories own their assets, inputs, assertions and handoffs. |

## Verify a contribution

Run `python -m pytest -q` with the development dependencies installed. For UE behavior changes, record the actual engine version, fixture, named test, exit code and sanitized result. Changes to cleanup or lifecycle require a regression covering the affected boundary. Verify public distribution rights before adding media. Keep project-specific paths, credentials, raw captures and research inputs outside the public tree.

Update matching Chinese and English pages together. Edit the two sidebar sources and regenerate with the docsite revision pinned in CI. Regenerate CLI help using `.github/scripts/generate_cli_reference.py`. The existing documentation check validates navigation, page parity, generated help and the VitePress build. For packaged Skills, inspect the actual release artifacts and compare installed references with their canonical guide sources. Freeze a completed documentation stage. Extend the toolkit when a real development task demonstrates a gap.
