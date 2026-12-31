# Agent guide

Use Skills to give an agent your UE workflow. Set up [MCP](../Guides/MCP.md) only when it needs to talk to a running editor. To find out whether DevKit works on your machine, [run one native test](../QUICKSTART.md) before adding global guidance.

Start a task by asking the agent to read the project rules and handoff, identify the `.uproject` and revision, and find the map or class that owns the behavior. Then choose an observation that would settle the result, such as a specific assertion that must pass. If you are unsure which engine or project you are using, run `ueagent doctor --project MyGame.uproject`.

## Choose a Skill by task

| When the task needs… | Load this Skill | Stop when… |
| --- | --- | --- |
| Implementing a change | `ue-development-workflow` | The real consumer exhibits the expected change. |
| An editor asset read or edit | `ue-editor-connection` | Project, PID, provider, and requested readback match. |
| A test or reproduction | `ue-automation-evidence` | The named report or observed game state answers the question. |
| A build, recording, or cleanup | `ue-project-hygiene` | The destination budget and required recovery checks pass. Windows and macOS builds also meet the [build guardrails](../Guides/HYGIENE.md#build-resources). |

## Install Skills

### Install for your account {#global-setup}

On first install, run the first line with [uv](https://docs.astral.sh/uv/). Stop there for the standalone CLI. The last two lines show the general setup and read-only status check. For Codex guidance or a custom directory, substitute the corresponding commands from the table. You need neither administrator privileges nor a running editor.

```sh
uv tool install ueagentdevkit
ueagent setup --global
ueagent setup --global-status
```

By default, `--global` installs into the user Skills directory and creates `EXPERIENCE.md` only if missing. It leaves game projects, IDE settings and agent instructions untouched. Each client determines whether it can discover Skills and when it invokes them or reads local notes.

| Choice | Install or repair | Read-only check | Remove |
| --- | --- | --- | --- |
| General | `ueagent setup --global` | `ueagent setup --global-status` | `ueagent setup --remove-global` |
| Include global Codex guidance | `ueagent setup --global --codex` | `ueagent setup --global-status --codex` | `ueagent setup --remove-global --codex` |
| Custom user directory | `ueagent setup --global --skills-dir "DIR"` | `ueagent setup --global-status --skills-dir "DIR"` | `ueagent setup --remove-global --skills-dir "DIR"` |

Replace `DIR` with the absolute path of the user directory your client loads. `--codex` uses the default Skills directory and cannot be combined with `--skills-dir`. Stay on the same row across operations. The status fields `version` and `installation` identify the active tool. `skills_dir`, `skills` and `experience` show the target directory, individual Skill status and notes path.

| Default location | Windows | macOS |
| --- | --- | --- |
| Codex instructions (`--codex` only) | `%USERPROFILE%\.codex` | `~/.codex` |
| User Skills | `%USERPROFILE%\.agents\skills` | `~/.agents/skills` |
| Local notes | `%LOCALAPPDATA%\UEAgentDevKit\EXPERIENCE.md` | `~/.config/UEAgentDevKit/EXPERIENCE.md` |

### Optional Codex guidance

Use `--codex` under the same account as Codex. If you set `CODEX_HOME`, use the same absolute path as the client. This changes only the instructions directory in the table. Codex uses a nonempty `AGENTS.override.md` there, falling back to `AGENTS.md`. Setup checks both files. Run `ueagent setup --global --codex` again to move an intact managed section to the active file shown in `instructions`. Removal checks both files, deletes only intact managed sections and reports any edited blocks it preserved.

At startup Codex combines [global and project guidance](https://learn.chatgpt.com/docs/agent-configuration/agents-md) and discovers [Skills](https://learn.chatgpt.com/docs/build-skills) in the user directory. Start a fresh session to use the workflows even in a new project without `AGENTS.md`. The guidance asks the agent to consult local notes for UE or DevKit work only.

### Edit local notes

To edit the notes, open the reported `EXPERIENCE.md` in a text editor, review the latest entries, and add dates, conditions and evidence locations. Keep untested suggestions separate. Each computer has its own [local notes](../Guides/HYGIENE.md#machine-experience). Work continues if the notes are missing or unwritable. Past suggestions never change build concurrency, system settings or approval requirements.

### Upgrade and repair {#global-upgrade}

After `uv` updates the package, refresh the files in your user directory. This example uses the general setup. If you selected other options, substitute both commands from the same row above.

```sh
uv tool upgrade ueagentdevkit
ueagent setup --global
ueagent setup --global-status
```

Skip the `uv` upgrade for repairs to missing Skills, notes or optional guidance. Repeating setup keeps one guidance block and preserves existing notes. For legacy copies in `~/.codex/skills` or local edits, see [Migration and conflicts](../Guides/DIAGNOSTICS.md#global-setup).

### Remove the integration {#remove-global}

Use the removal command in your installation row above, for example `ueagent setup --remove-global --codex`. This removes only the managed Skills and guidance block. Other instructions, `EXPERIENCE.md`, `storage.json` and task history in `Resources` stay in place. The CLI still works. To remove the package as well, check the result first, then run `uv tool uninstall ueagentdevkit`.

### Copy Skills only {#manual-skills}

To keep using the earlier manual installation method, specify only the client’s Skills directory. Reload the client after copying.

```sh
ueagent setup --skills-dir "<YOUR_CLIENT_SKILLS_DIRECTORY>"
```

This command only copies Skills. It skips global instructions and notes and refuses to overwrite differing files. To upgrade, install into an empty temporary directory, back up the old copies, compare each `SKILL.md` and merge intended local changes. Maintain these manual copies separately.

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
