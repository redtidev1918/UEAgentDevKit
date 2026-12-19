---
name: ue-development-workflow
description: Choose the next implementation and acceptance check when changing gameplay, assets or project code in Unreal Engine.
---

# Deliver a gameplay change

Start the handoff with the deliverable, fixed candidate revision and artifact, required checks and explicit exclusions. Work on one agreed check this round. Log new findings for later. Fix a finding now only if it fails an agreed requirement. Only the user can expand the scope.

Before compiling, cooking, installing a package or recording, consult the [optional delivery evidence checklist](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/VERIFICATION.html#delivery-evidence) in `share/ueagentdevkit/manual/Agent/VERIFICATION.md`. Name the open question and how the result could change the verdict. Reuse matching evidence, including failures. Fill only the gap that matters.

Before any Windows or Mac compilation, including generated scripts and direct UBT/UAT calls, check `ueagent resources status` and the [resource guide](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/HYGIENE.html#build-resources) in `share/ueagentdevkit/manual/Guides/HYGIENE.md`. Prefer a matching artifact. Preview with `ueagent resources plan PROJECT --target TARGET`. Never bypass a block. After a freeze or missing completion, inspect read-only and wait for explicit user approval.

Check `approval_required` for holds and `conservative_next` for replanning. A confirmed `pressure_stopped` needs no acknowledgement. Do not kill the supervisor or wrap it in a retry loop. For a direct build, choose `--memory-floor-mib N` per workload if needed. `--retry-on-pressure` permits one checked retry, except for a cold `--expect-tests` build.

After an install or upgrade, run `ueagent --version` in the shell you will use. If the version is unexpected, check which executable the shell resolves before changing the project.

Read the game's handoff and find the actual .uproject, map and consumer. On first use, run `ueagent doctor --project MyGame.uproject` and compare the resolved project and engine with the intended build. Reuse that identity until the environment changes.

For Apple Silicon, select the Mac UE root with `--engine` or `UE5_ROOT`, then use `ueagent run --native` for focused validation. Check `missing` before building and use the platform table to choose supported workflows. The Apple Silicon acceptance scope is the bundled TestHost with UE 5.8.4 using Editor Automation / NullRHI.

Start with the failing behavior. Before custom implementation, compare official UE facilities, platform APIs and mature open-source tools against the acceptance requirements; record why existing options do not fit. Prefer a mature solution when it meets the requirement. Use source and UBT for C++, an attributed editor provider for authored assets, and the game's own input and assertions for behavior. Validate a short end-to-end sample before scaling up. Compare a known failing case with the same case after the change. A build alone verifies compilation.

## Handoff

For native acceptance of a fixed suite, agree on exact test paths up front. Use `--expect-tests` with the [automation evidence workflow](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/VERIFICATION.html#strict-automation). Keep the run directory and disclose gaps in test coverage or module identity. A successful incremental build by itself cannot establish which module the editor loaded.

Stop when the selected check is answered. Hand off the scoped result with the revision, input and evidence path. If blocked, cite the evidence, the condition for resuming and the smallest next action. Leave unrelated work for later. For a port or learning project, follow its existing upstream provenance and editable-asset requirements.

When you queue work, freeze changes, adopt a workaround, or defer a task, record the observable condition that ends that decision. At handoff, check whether the release condition has been met. Once the release condition is met, proactively reassess the decision and report the evidence, updated conclusion, and next action before carrying the old decision forward.

[Repeat a project diagnosis](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/DIAGNOSTICS.html). The installed distribution also includes `share/ueagentdevkit/manual/Guides/DIAGNOSTICS.md`.

For Mac viewport capture work, keep the rendered host, final MP4 and detection logs on the SSD. Record the source frame rate, game-audio evidence and freeze detections separately from the mux result. For macOS external recording, verify the OBS window ID, PID and executable, ensure global audio inputs are disabled, and verify game audio cues and silent intervals. Independent ScreenCaptureKit is experimental. Compare the native and encoded frames and timestamps around each freeze flag. Measure audio alignment with matching visual and game sound cues. Mark a missing cue as incomplete evidence.

For Mac rendered input evidence, pass the SSD engine with `ueagent pie --engine` when needed. Keep `result.json`, `events.jsonl`, selected frames and the teardown event.

For the pinned Mac UAP smoke, keep rendered PIE movement and standalone NullRHI trace results individually scoped.

On macOS, `ueagent association` reports the Launch Services handler. Confirm the project actually opens separately. `ueagent connect --dry-run --engine ENGINE` opens the native picker when no project is supplied.

On Mac, distinguish capture-clock frame cadence from the CFR output rate and from measured audio/visual cue offsets.

For a Metal SM6 shader compiler assertion, rerun the affected shader with `r.DumpShaderDebugInfo=1` and keep the rewritten HLSL and DXIL on the external drive. Inspect the exact type, entry point and permutation. Check that each SRV, UAV and sampler appears as expected in the rewritten binding code. A comma-separated texture declaration can leave conventional SRVs in an otherwise bindless shader. Give each resource its own declaration, match its RDG parameter, and verify the next Metal PIE run with the same DDC.

## Verify the real consumer and player path

Exercise the feature through its actual consumer on the identified build. For a public player showcase, use OBS on the visible game, start in the real menu, and complete the objective with supported input and camera permissions. Keep one continuous take. Remove shots that depend on debug features, fixture state or inaccessible menus. Follow the [recording workflow](https://redtidev1918.github.io/UEAgentDevKit/en/Guides/MEDIA.html) and [acceptance levels](https://redtidev1918.github.io/UEAgentDevKit/en/Agent/VERIFICATION.html). The installed manual includes `share/ueagentdevkit/manual/Guides/MEDIA.md` and `share/ueagentdevkit/manual/Agent/VERIFICATION.md`.
