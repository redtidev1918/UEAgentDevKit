---
layout: home
pageClass: command-home-page
landing:
  name: UEAgentDevKit
  title: "An Unreal Engine development toolkit for AI agents."
  description: "Run Unreal Automation tests, replay player input in PIE, and compare the results after an edit."
  start: "Start in your project"
  startUrl: "/en/QUICKSTART.html"
  repository: "https://github.com/redtidev1918/UEAgentDevKit"
  copy: "Copy install command"
  copied: "Copied"
  copyCommand: "uv tool install ueagentdevkit"
  terminal:
    - command: uv tool install ueagentdevkit
    - command: 'ueagent doctor --project MyGame.uproject'
  commands:
    - name: "Inspect the project and editor"
      description: "Check the project, engine path, and missing tools or assets."
      command: "ueagent doctor"
      link: "/en/Guides/ENVIRONMENT.html"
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
  preview: { name: "Win64 UE 5.9 Blueprint preview", link: "/en/Guides/MCP.html#win64-ue-59-preview" }
  evidence: { name: "Showcase and verification", link: "/en/Agent/VERIFICATION.html" }
  support: { name: "Current support", link: /en/Reference/COMPATIBILITY.html }
  related: { name: "Unreal Editor MCP", link: "https://redtidev1918.github.io/unreal-editor-mcp/en/" }
---

<CommandHome />
