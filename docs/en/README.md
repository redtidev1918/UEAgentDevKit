---
layout: home
pageClass: command-home-page
landing:
  name: "UEAgentDevKit"
  title: "Unreal Engine development tools"
  description: "Connect the editor, edit Blueprints, run tests, and record project-defined playtests."
  start: "Quick start"
  startUrl: "/en/QUICKSTART.html"
  repository: "https://github.com/redtidev1918/UEAgentDevKit"
  copy: "Copy install command"
  copied: "Copied"
  copyCommand: "uv tool install ueagentdevkit"
  terminal: [{"command":"uv tool install ueagentdevkit"},{"command":"ueagent --help","output":"Win64 UE project inspection, isolated Automation, and offline report validation."}]
  commands: [{"name":"Connect","description":"Connect to an MCP provider for the requested editor capability.","command":"ueagent connect","link":"/en/Guides/MCP.html"},{"name":"Test","description":"Run a named Unreal Automation test.","command":"ueagent run --native","link":"/en/Tutorials/FIRST_AUTOMATION.html"},{"name":"Play and record","description":"Replay project inputs and assertions and collect a recording.","command":"ueagent scenario","link":"/en/Reference/PROJECT_PROFILE.html#scenario"}]
  platform: "Windows x64 · Python 3.11+ · MIT"
  related: {"name":"Unreal Editor MCP","link":"https://redtidev1918.github.io/unreal-editor-mcp/en/"}
---

<CommandHome />
