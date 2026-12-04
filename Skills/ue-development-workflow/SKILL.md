---
name: ue-development-workflow
description: Deliver Unreal Engine gameplay and systems changes through live project consumers, with optional module replacement or editor learning exercises.
---

# Unreal Engine development workflow

Read the project's AGENTS.md and current handoff. Follow their product goals, acceptance criteria and authorization boundaries. Use incremental development by default. Enable module replacement or Learning First when the user or project calls for it. Use Multiplayer First only for an explicitly multiplayer project.

## Deliver the next working change

- Pick the next feature or defect within the agreed scope. Identify the player-facing behavior, its real entry point and the smallest check that can prove the change.
- Trace the current consumer and record a runnable baseline before changing its behavior. Implement through the normal map, defaults, assets or gameplay entry point. A fixture can isolate a defect, but acceptance of the shipped feature needs the real consumer.
- Verify the result in the smallest relevant build, Automation or PIE run. For an asset change, confirm the formal reference, editability where intended, save and readback, and the resulting behavior. Profile or compare equivalent inputs when performance or presentation is at risk. Check Cook, migration or network behavior when the change crosses those boundaries.
- Save completed work, its evidence and any limits. Continue to the next independent item inside the agreed scope. Audits, plans and documentation support delivery. Their volume does not establish feature completion.
- If blocked, make a small number of attempts with different evidence-based hypotheses. Stop repeating unchanged failures. Record the cause or remaining question, the protected work and a resume step, then switch to an independent item. Keep local implementation and validation moving during an unrelated LFS, network, documentation build or publishing failure. Record local commits, remote branch state and remote asset recovery separately.

## Source First for ports with accessible upstream source

- Before implementing or changing a ported feature, read the upstream code, configuration and assets for that feature at the reference revision. Observe the feature in the running original. Use descriptions and screenshots to direct the investigation, and base implementation on the actual design, data and behavior.
- Choose Unreal-native mechanisms that preserve the observed intent. In the existing porting notes, record upstream paths and key behavior, the Unreal classes and assets, the reasons for material differences, and the actual side-by-side checks. Use comparable inputs or viewpoints and record any verification limits. Apply this to the feature being changed.

## Choose a diagnostic

Generate UE C++ compile commands with UBT `-Mode=GenerateClangDatabase` for the actual target. Resolve a gameplay definition across files, its references, engine base type and a UHT-generated call site. Confirm the selected compile command and compare diagnostics with a real editor-target build. For external footage, use the exact-title OBS source on a dedicated scene and inspect the final decoded contact sheet. For frame timing, export a bounded Unreal Insights trace. For multiplayer, reuse the project's existing role assertions or Gauntlet node. Keep build SHA, project, role, scenario input and event times alongside each result. [Commands and evidence](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/DIAGNOSTICS.html)

## Choose one implementation and one data owner

- Start with the smallest appropriate Unreal feature. Use Gameplay Framework classes, components or Subsystems for ownership and lifecycle. Prefer Blueprint and AnimGraph for editable orchestration, Enhanced Input for bindings, UMG for UI, and Material, Niagara or MetaSounds for presentation. Keep core algorithms, lifecycle, authority and demonstrated performance hotspots in C++ where appropriate.
- Put designer-tunable values in the closest existing editable owner. Use defaults, a Curve, Data Asset or Data Table when that matches how the values are used. Keep mathematical constants, units and protocol rules next to the algorithms that depend on them. Avoid extra assets or abstraction when a property is sufficient.
- Give each value one authoritative source. Identify who owns it, when it loads, what consumes it, and how soft references are cooked. Separate authored defaults, runtime state and local preferences. For multiplayer, keep decisions on the authority, verify prediction and replication where affected, and define how shared settings reach the clients.
- With explicit module replacement authorization, migrate a real consumer at a time. Establish a rollback point and compare runtime behavior, performance, network correctness and data recovery as applicable. After the new path is wired, saved and verified, retire the replaced entry point, duplicate defaults and compensating logic. Keep a custom extension when the native alternative falls short of a required result and record the reason.

## Learning First when enabled

- Document the real class, asset and launch path. Link from the lesson to the implementation and from an important source entry back to the lesson. Use the project's teaching language for explanatory comments, Blueprint comment boxes for graph intent, and useful categories, tooltips, units and validation on exposed properties.
- Build an exercise around a real consumer. In the editor, record the current value of one property on a referenced asset, change it, predict the result, run the actual game entry and restore the value. Then trace the reader in Blueprint or C++ and inspect the value at runtime. For example, move an existing UI control in Designer, verify it in PIE, then trace the code supplying its displayed state.
- Keep the lesson usable as Markdown. A local documentation site is an opt-in view of the same files. Node.js and VitePress are optional project tools.

Record the revision and inputs, observed result, evidence location and the next runnable step in the existing handoff. Put configuration in its owner and design rationale in the project's decision records. Use the editor connection, automation evidence and project hygiene skills for their respective procedures.
