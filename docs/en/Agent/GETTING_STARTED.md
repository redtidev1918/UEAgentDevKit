# Agent workflow and Skills

With the candidate, run `ueagent setup --skills-dir "your client's skills directory"` and reload the client. The wheel includes editor connection, automation evidence and project hygiene skills. For the published 0.2.0 release, copy the desired directories from the [public source](https://github.com/redtidev1918/UEAgentDevKit/tree/main/Skills).

Use `ue-automation-evidence` for a known test and report validation. Identify the exact project path, target, test and acceptance condition, then run `doctor` and follow the [native test workflow](/en/Tutorials/FIRST_AUTOMATION.md). Use `ue-project-hygiene` for space checks and read-only audits. For Blueprint or UMG editor operations, identify and verify a provider via the [MCP docs](https://redtidev1918.github.io/unreal-editor-mcp/en/).
