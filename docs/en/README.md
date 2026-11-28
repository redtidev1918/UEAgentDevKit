---
layout: home
pageClass: command-home-page
landing:
  name: "UEAgentDevKit"
  status: "Public Preview / v0.2.0"
  title: "Unreal Engine development tools"
  description: "Inspect projects, run native tests, and audit project storage from the terminal."
  start: "Quick start"
  startUrl: "/en/QUICKSTART.html"
  repository: "https://github.com/redtidev1918/UEAgentDevKit"
  copy: "Copy install command"
  copied: "Copied"
  copyCommand: "uv tool install ueagentdevkit"
  terminal: [{"command":"uv tool install ueagentdevkit"},{"command":"ueagent --help","output":"Win64 UE project inspection, isolated Automation, and offline report validation."}]
  commands: [{"name":"Inspect","description":"Check the engine, project, and toolchain.","command":"ueagent doctor","link":"/en/Guides/ENVIRONMENT.html"},{"name":"Test","description":"Run a named Unreal Automation test.","command":"ueagent run --native","link":"/en/Tutorials/FIRST_AUTOMATION.html"},{"name":"Audit","description":"Review disk usage, caches, and Git LFS.","command":"ueagent hygiene audit","link":"/en/Guides/HYGIENE.html"}]
  platform: "Windows x64 · Python 3.11+ · MIT"
  related: {"name":"Unreal Editor MCP","link":"https://redtidev1918.github.io/unreal-editor-mcp/en/"}
---

<CommandHome />
