# Agent workflow and Skills

Start with the active project, target build and the behavior to verify. For project indexing, profiling, multiplayer, asset inspection and video comparison, select one path in [Runtime diagnostics](../Guides/DIAGNOSTICS.md). Record the observed result and a reproducible command before switching tasks.

Run `ueagent setup --skills-dir "your client's skills directory"` and reload the client. The source tree, wheel and source distribution include the four skills below.

Run setup again after upgrading to add missing skills. If an existing skill differs, install to a temporary directory first, compare the files, and merge local customizations before reloading the client.

Routine work defaults to **Development** mode: run only the build, targeted test, or lightweight PIE check needed for the current change, and never treat all available tools as mandatory.

- `ue-development-workflow` helps choose the next feature, verify it through its real gameplay entry, and record where to resume. Favor suitable Unreal features and one source for each setting. The project's `AGENTS.md` defines its gates. Module replacement and Learning First are opt-in, and Multiplayer First applies to explicitly multiplayer projects.
- `ue-automation-evidence`: pick targeted tests, decoupled Scenarios, or on-demand capture by Development / Diagnosis / Release mode; see [modes and verification](/en/Agent/VERIFICATION.md) and the [native test workflow](/en/Tutorials/FIRST_AUTOMATION.md).
- `ue-editor-connection`: reuse live Editor connections and `--endpoint` when the environment has not changed, passing `--capability` and `--no-install`; see the [MCP docs](https://redtidev1918.github.io/unreal-editor-mcp/en/).
- `ue-project-hygiene`: run preflight space checks before large builds, copies, or recordings, and read-only audits at milestones or before cleanup.
