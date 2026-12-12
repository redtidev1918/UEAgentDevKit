---
layout: home
pageClass: command-home-page
landing:
  name: UEAgentDevKit
  title: "Unreal Engine tools for developers, CI and AI agents."
  description: "Read a live camera position, run tests and check reports. To try the command, open a level in UE 5.8.4 or 5.9.0 on Windows with Epic MCP and EditorToolset enabled. Replace MyGame.uproject with your project file."
  start: "Try a built-in test without MCP"
  startUrl: "/en/Tutorials/FIRST_AUTOMATION.html"
  repository: "https://github.com/redtidev1918/UEAgentDevKit"
  copy: "Copy install command"
  copied: "Copied"
  copyCommand: "uv tool install ueagentdevkit"
  terminal:
    - command: uv tool install ueagentdevkit
    - command: '$view = ueagent connect MyGame.uproject --capability editor --provider epic-mcp --no-install --no-register --verbose | ConvertFrom-Json'
    - command: '$view.viewport.transform.location'
      output: 'Example location (rounded)  x 75202   y 85553   z 44621'
  commands:
    - name: "Read the viewport camera"
      description: "Start Epic MCP and verify your camera coordinates."
      command: "ueagent connect"
      link: "/en/QUICKSTART.html#viewport"
    - name: "Run a focused test"
      description: "Run a named UE Automation test and export its report."
      command: "ueagent run --native"
      link: "/en/Tutorials/FIRST_AUTOMATION.html"
    - name: "Replay gameplay input"
      description: "Exercise project-owned inputs and assertions in PIE."
      command: "ueagent scenario"
      link: "/en/Reference/PROJECT_PROFILE.html"
    - name: "Diagnose a reproducible problem"
      description: "Inspect thread timings, a rendering frame or per-role network logs."
      command: "Unreal Insights / RenderDoc"
      link: "/en/Guides/DIAGNOSTICS.html"
    - name: "Compare two recordings"
      description: "Align both clips to the same event before comparing behavior."
      command: "ueagent media compare-video"
      link: "/en/Guides/MEDIA.html"
    - name: "Protect project artifacts"
      description: "Check the output volume before a large run and verify recovery before cleanup."
      command: "ueagent hygiene preflight"
      link: "/en/Guides/HYGIENE.html"
  demoAlt: "Same W input before and after a Blueprint change in the test map"
  demoCaption: "Blueprint playtest · Before 0 m / after 16 m. View run data."
  platform: "Windows x64 · macOS Apple Silicon · Python 3.11+ · MIT"
  preview: { name: "Win64 UE 5.9 connections", link: "/en/Guides/MCP.html#win64-ue-59-preview" }
  evidence: { name: "Showcase and verification", link: "/en/Agent/VERIFICATION.html" }
  support: { name: "Current support", link: /en/Reference/COMPATIBILITY.html }
  related: { name: "Unreal Editor MCP", link: "https://redtidev1918.github.io/unreal-editor-mcp/en/" }
---

<CommandHome />
