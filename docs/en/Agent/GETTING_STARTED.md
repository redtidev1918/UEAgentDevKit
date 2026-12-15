# Agent guide

Before starting a task, read the project's instructions and last handoff. Identify its `.uproject`, revision, the map or class that owns the target behavior, and the observation that will prove success. Run `ueagent doctor --project MyGame.uproject` if project or engine identity is unknown.

## Choose a Skill by task

| When the task needs… | Load this Skill | Stop when… |
| --- | --- | --- |
| Implementing a change | `ue-development-workflow` | The real consumer exhibits the expected change. |
| An editor asset read or edit | `ue-editor-connection` | Project, PID, provider, and requested readback match. |
| A test or reproduction | `ue-automation-evidence` | The named report or observed game state answers the question. |
| A build, recording, or cleanup | `ue-project-hygiene` | The destination budget and required recovery checks pass. Windows and macOS builds also meet the [build guardrails](../Guides/HYGIENE.md#build-resources). |

## Install Skills

Install the bundled Skills into your client's Skills directory and reload the client:

```sh
ueagent setup --skills-dir "<YOUR_CLIENT_SKILLS_DIRECTORY>"
```

To upgrade, install Skills into a fresh staging directory with the new CLI and compare each `SKILL.md` with the same release in the repository by content or SHA-256. The installer refuses files that differ. Keep custom edits, back up the installed version, and replace a Skill only after reviewing and incorporating changes. For verified copies of the old stock Skills, move those directories aside and rerun setup.

Existing custom Skills are preserved. On conflict, install to a temporary directory, compare the differing files, and merge intentional local changes.

## Locate bundled manuals

Use a native tool when it already exposes the required interface. The [diagnostics](../Guides/DIAGNOSTICS.md), [media](../Guides/MEDIA.md), [editor](../Guides/MCP.md), and [hygiene](../Guides/HYGIENE.md) guides cover low-frequency procedures.

Selected guides also ship under `share/ueagentdevkit/manual` in the distribution. Run this command with the package's Python interpreter to locate installed copies:

```powershell
python -c "from importlib.metadata import distribution; d=distribution('ueagentdevkit'); print(*(d.locate_file(p) for p in d.files if '/manual/' in str(p)), sep='\n')"
```

For a `uv tool` installation, the Python executable lives under `(uv tool dir)/ueagentdevkit/Scripts` on Windows and `(uv tool dir)/ueagentdevkit/bin` on macOS.

## Verification depth and handoff

Choose verification depth across Development, Diagnosis, and Release — see [Verification modes](VERIFICATION.md). Record the actual result, evidence location, revision, and next unresolved question in the game's handoff.

When you queue work, freeze changes, adopt a workaround, or defer a task, record the observable condition that ends that decision. At handoff, check whether the release condition has been met. Once the release condition is met, proactively reassess the decision and report the evidence, updated conclusion, and next action before carrying the old decision forward.
