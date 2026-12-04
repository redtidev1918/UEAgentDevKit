# Agent guide

Read the project's instructions and last handoff. Identify its .uproject, revision, map or class that owns the behavior, and the observation that will establish success. Use `ueagent doctor --project MyGame.uproject` if project or engine identity is unknown.

| When the task needs… | Load this Skill | Stop when… |
| --- | --- | --- |
| Implementing a change | ue-development-workflow | The real consumer exhibits the expected change. |
| An editor asset read or edit | ue-editor-connection | Project, PID, provider and requested readback match. |
| A test or reproduction | ue-automation-evidence | The named report or observed game state answers the question. |
| A large build, recording or cleanup | ue-project-hygiene | The destination budget and required recovery check pass. |

Install using `ueagent setup --skills-dir "YOUR_CLIENT_SKILLS_DIRECTORY"` and reload your client. Existing custom Skills are preserved. On conflict, install to a temporary directory, compare the differing files and merge intentional local changes.

Use a native tool when it already has the required interface. The [diagnostics](../Guides/DIAGNOSTICS.md), [media](../Guides/MEDIA.md), [editor](../Guides/MCP.md) and [hygiene](../Guides/HYGIENE.md) guides contain the low-frequency procedures. Selected guides ship under `share/ueagentdevkit/manual` in the distribution. With the package's Python interpreter, locate installed copies as follows.

~~~powershell
python -c "from importlib.metadata import distribution; d=distribution('ueagentdevkit'); print(*(d.locate_file(p) for p in d.files if '/manual/' in str(p)), sep='\n')"
~~~

For a uv tool installation, use the Python executable under `(uv tool dir)/ueagentdevkit/Scripts`. Development, Diagnosis and Release determine verification depth. Record the actual result, evidence location, revision and next unresolved question in the game's handoff. [Verification modes](VERIFICATION.md)
