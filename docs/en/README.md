---
layout: home
pageClass: command-home-page
landing:
  name: UEAgentDevKit
  tagline: "Automation toolkit for Unreal Engine"
  description: "Run native Unreal Engine tests, verify reports, replay player input, and capture gameplay from the command line. Use a compatible MCP backend to read and edit assets such as Blueprints, Niagara systems, and UMG widgets."
  subdescription: "Use it on its own or with AI coding tools such as Codex and Claude Code."
  primaryAction:
    label: "Quickstart"
    link: "/en/QUICKSTART.html"
  secondaryAction:
    label: "Features & compatibility"
    link: "/en/Reference/COMPATIBILITY.html"
  repository:
    label: "GitHub"
    link: "https://github.com/redtidev1918/UEAgentDevKit"
    external: true
  installCommand: "uv tool install ueagentdevkit"
  copy: "Copy"
  copied: "Copied"
  platform: "Windows x64 · macOS arm64 · Python 3.11+ · MIT"
  workflows:
    heading: "Features and documentation"
    goalHeader: "What I want to do"
    startHeader: "Start here"
    items:
      - goal: "Editor connection and asset editing"
        action: "Connect editor & configure MCP"
        requirement: "Needs compatible MCP"
        requirementTone: "optional"
        link: "/en/Guides/MCP.html"
      - goal: "Native automation tests"
        action: "Run your own cases"
        requirement: "No MCP needed"
        requirementTone: "ready"
        link: "/en/Tutorials/FIRST_AUTOMATION.html#own-project"
      - goal: "Gameplay replay and assertions"
        action: "Input replay & runtime assertions"
        requirement: "Project Scenario"
        requirementTone: "optional"
        link: "/en/Reference/PROJECT_PROFILE.html#scenario"
      - goal: "Recording and visual comparison"
        action: "Recording & visual comparison"
        requirement: "Media / OBS extra"
        requirementTone: "optional"
        link: "/en/Guides/MEDIA.html"
      - goal: "Performance and multiplayer diagnostics"
        action: "Performance & network diagnostics"
        requirement: "Native toolchain"
        requirementTone: "ready"
        link: "/en/Guides/DIAGNOSTICS.html"
      - goal: "Continuous integration"
        action: "CLI & report verification"
        requirement: "No MCP needed"
        requirementTone: "ready"
        link: "/en/Reference/CLI.html"
    note: "Native automation tests do not require MCP. See the compatibility matrix for tested configurations."
  footerLinks:
    - label: "Agent & Skills"
      link: "/en/Agent/GETTING_STARTED.html"
    - label: "Storage & Git hygiene"
      link: "/en/Guides/HYGIENE.html"
    - label: "Verification examples"
      link: "/en/Agent/VERIFICATION.html"
    - label: "Downloads"
      link: "/en/download.html"
    - label: "Unreal Editor MCP"
      link: "https://redtidev1918.github.io/unreal-editor-mcp/en/"
      external: true
---

<CommandHome />
