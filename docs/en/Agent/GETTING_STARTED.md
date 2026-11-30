# Agent workflow and Skills

Run `ueagent setup --skills-dir "your client's skills directory"` and reload the client. The wheel includes editor connection, automation evidence and project hygiene skills.

Routine work defaults to **Development** mode: run only the build, targeted test, or lightweight PIE check needed for the current change, and never treat all available tools as mandatory.

- `ue-automation-evidence`: pick targeted tests, decoupled Scenarios, or on-demand capture by Development / Diagnosis / Release mode; see [modes and verification](/en/Agent/VERIFICATION.md) and the [native test workflow](/en/Tutorials/FIRST_AUTOMATION.md).
- `ue-editor-connection`: reuse live Editor connections and `--endpoint` when the environment has not changed, passing `--capability` and `--no-install`; see the [MCP docs](https://redtidev1918.github.io/unreal-editor-mcp/en/).
- `ue-project-hygiene`: run preflight space checks before large builds, copies, or recordings, and read-only audits at milestones or before cleanup.
