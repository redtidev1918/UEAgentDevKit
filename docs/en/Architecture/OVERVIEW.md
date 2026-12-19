# How the toolkit runs a change

The wheel installs the `ueagent` entry point, four Skills, the provider router and sources for the optional viewport plugin. The agent reads a Skill to choose its next action. The CLI executes only the command selected. The project supplies the .uproject, maps, classes and acceptance criteria.

![Execution paths from agent actions to evidence](/diagrams/execution-en.svg)

<details><summary>Mermaid source</summary>

```mermaid
flowchart TD
  A["Agent + Skills"] --> C["ueagent CLI"]
  A --> N["UBT / clangd / Insights / RenderDoc / Gauntlet"]
  C --> P["Project Profile + environment"]
  P --> B["UBT + native Automation"]
  C --> R["connect: Unreal Editor MCP router"]
  R --> E["Project editor + installed provider"]
  C --> S["Scenario: game input + assertions"]
  S --> E
  E --> V["Optional viewport + master mix"]
  V --> M["Media: encode / decode / compare"]
  B --> H["Reports + run artifacts"]
  S --> H
  M --> H
```

</details>

## Ownership and interfaces

[Build planning and diagnostics](../Guides/HYGIENE.md#build-resources) rely on UE’s build tools. The OS manages memory. UBT schedules compiler actions by default. In `Tools/Hygiene`, `build_policy.py` prepares the plan and `jobs.py` uses local SQLite transactions to coordinate writers. Writers cannot share a build directory. Independent projects can share a disk.

`host.py` reads host metrics. `build_watch.py` records samples and checks any requested action limit after compilation. Failed probes leave gaps in diagnostics. Missing evidence of a requested limit fails verification. Developers can build again immediately. Disk budgets, test completeness and artifact identity have separate checks.

| Component | Input → output | Owning source |
| --- | --- | --- |
| Project Profile / environment | Relative project and engine paths plus optional Automation defaults → resolved target. Explicit CLI arguments take precedence. | `Tools/project_profile.py`, `Tools/environment.py` |
| Automation | A test name or dot-separated group → optional editor build, isolated NullRHI process, UE report, logs and verdict. `run --native` uses the engine directly. | `ueagent.py`, `Tools/report.py` |
| Connection / Scenario | The public Unreal Editor MCP router selects an installed provider. Scenario opens PIE, injects project steps, reads assertions and stops the session it started. | `Tools/provider`, `Tools/scenario.py` |
| Timeline / Media | Project mappings associate observations with simulated frames or events. Media works on recorded timestamps, decodes and compares files. Camera, input and time alignment are explicit. | `Tools/timeline.py`, `Tools/media.py` |
| Evidence / Hygiene | Run directories retain identity, commands, reports and selected media. Preflight checks the destination volume. Archive verification and restoration protect retained inputs. | `Tools/Hygiene`, [artifact layout](ARTIFACTS.md) |

Editor tools live in the provider or UE plugin. Epic exposes engine toolsets, Monolith supports specific Blueprint and animation operations, and UmgMcp supplies widget operations. Availability depends on engine build and readback. OBS owns its source and encoder. DevKit checks the selected target and output. clangd, Insights, RenderDoc and Gauntlet use their native interfaces, directed by the agent. [Support matrix](../Reference/COMPATIBILITY.md)

Windows and macOS share reports, provider routing, and storage checks. Build and launch use the platform’s UE entry points. Window capture selects the platform backend. Git LFS recovery invokes official Git LFS and verifies the worktree contents. See the [environment guide](../Guides/ENVIRONMENT.md#git-lfs).

## From local change to release

Development stops after the affected behavior passes a focused check. Diagnosis adds a trace, recording or matched comparison for a reproducible question. Release validates the agreed deliverable and its recovery. The private wrapper pins the public implementation and lockfile. Game inputs, assets and business assertions stay with their owners.

![Workflow from project input to delivery](/diagrams/delivery-en.svg)

<details><summary>Mermaid source</summary>

```mermaid
flowchart LR
  I["Project input + expected result"] --> T["Edit + targeted test"]
  T --> O["Read report or observed state"]
  O -->|Mismatch| D["Diagnosis"]
  D --> T
  O -->|Pass| G["Commit + scoped evidence"]
  G --> CI["CI + release PR"]
  CI --> PKG["GitHub / PyPI"]
  PKG --> PIN["Install wheel / pin public revision"]
```

</details>
