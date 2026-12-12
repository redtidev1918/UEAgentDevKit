# Contributing to UEAgentDevKit

UEAgentDevKit is a general-purpose Unreal Engine development toolkit for people, CI and different agents. Make changes on a branch. Reuse the existing CLI, four Skills, provider router, VitePress site and release workflow.

## Choose reuse before implementation

Start by composing working tools. For example, an upstream MCP can edit an asset, while DevKit runs an existing project test and checks its report. If two documented commands complete the task, stop there. Add a shared entry point or adapter only when a recurring problem costs users time or causes errors, and when the small integration actually fixes it. Reuse the existing tests, scripts and evidence; don't rebuild a working layer just to make every layer look the same.

1. Define the task, engine version, platform, required outputs and current baseline. Inventory official facilities, maintained upstream tools and existing DevKit implementations.
2. Try the upstream solution directly at a pinned version. Keep the smallest useful path: document direct use if it is enough; add a thin adapter only for a demonstrated gap in discovery, selection, configuration or result handling; implement locally only when those options cannot meet the requirement. Do not reimplement upstream operations, wrap every command, or copy upstream code just to offer a single entry point.
3. Compare the candidate and current workflow on the same task. Preserve supported entry points and output contracts, legacy engine behavior, project tests, evidence and documentation. Test only the gates relevant to the task: editor read/write, save and reopen, runtime verification, or build and report validation as appropriate. Distinguish upstream claims, isolated tests and real UE evidence. Do not silently downgrade an operation or fall back to a different project.
4. Keep working implementations until a replacement has passed the comparison. Then maintain one implementation where possible. Record what was reused, what remains in DevKit, any gap, and the maintenance cost or manual step removed. If no code is needed, document the supported path and stop.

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
