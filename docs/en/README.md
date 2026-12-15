---
layout: home
pageClass: command-home-page
landing:
  name: UEAgentDevKit
  tagline: "Let AI agents and automation scripts operate Unreal Engine, test games, and verify changes."
  description: "Connect to Unreal Editor from the command line, run native automation tests, replay player input, capture gameplay visuals, and generate verifiable test reports."
  subdescription: "Works standalone or alongside AI coding tools such as Codex and Claude Code."
  primaryAction:
    label: "Quickstart"
    link: "/en/QUICKSTART.html"
  secondaryAction:
    label: "Features & Compatibility"
    link: "/en/Reference/COMPATIBILITY.html"
  repository:
    label: "GitHub"
    link: "https://github.com/redtidev1918/UEAgentDevKit"
    external: true
  installCommand: "uv tool install ueagentdevkit"
  copy: "Copy"
  copied: "Copied"
  platform: "Windows · macOS · Python 3.11+ · MIT"
  showcase:
    heading: "See what it can do"
    question: "After editing a Blueprint, how do you verify gameplay behavior actually changed?"
    summary: "Replay the same player input on the same test map and compare character displacement before and after the edit."
    beforeLabel: "Before"
    beforeValue: "0 m moved"
    beforeStatus: "FAIL"
    afterLabel: "After"
    afterValue: "16 m moved"
    afterStatus: "PASS"
    image: "/demo/blueprint-before-after.png"
    imageAlt: "Side-by-side gameplay comparison on the same test map with identical W input before and after a Blueprint edit (0 m before, 16 m after)"
    environment: "Measured on UE 5.8.4 · Windows x64 (Template_Default map, W key held 0.7 s, 5 cm pass threshold)"
    processLink:
      label: "View full verification steps"
      link: "/en/Agent/VERIFICATION.html#reproduce-blueprint"
    reportLink:
      label: "Inspect raw test report"
      link: "/Reference/parity-run.json"
  workflows:
    heading: "Choose how you want to start"
    goalHeader: "What I want to do"
    startHeader: "Start here"
    items:
      - goal: "Let AI operate Unreal Editor"
        action: "Connect editor & configure MCP"
        requirement: "Needs compatible MCP"
        requirementTone: "optional"
        link: "/en/Guides/MCP.html"
      - goal: "Build and run tests automatically"
        action: "First automation test"
        requirement: "No MCP needed"
        requirementTone: "ready"
        link: "/en/Tutorials/FIRST_AUTOMATION.html"
      - goal: "Verify gameplay behavior"
        action: "Input replay & runtime assertions"
        requirement: "Project Scenario"
        requirementTone: "optional"
        link: "/en/Reference/PROJECT_PROFILE.html#scenario"
      - goal: "Compare visuals before and after"
        action: "Recording & visual comparison"
        requirement: "Media / OBS extra"
        requirementTone: "optional"
        link: "/en/Guides/MEDIA.html"
      - goal: "Diagnose performance & multiplayer"
        action: "Performance & network diagnostics"
        requirement: "Native toolchain"
        requirementTone: "ready"
        link: "/en/Guides/DIAGNOSTICS.html"
      - goal: "Integrate into CI pipelines"
        action: "CLI & report verification"
        requirement: "No MCP needed"
        requirementTone: "ready"
        link: "/en/Reference/CLI.html"
    note: "Running native Automation tests requires no MCP. Editor asset operations require a compatible MCP backend."
  footerLinks:
    - label: "Agent & Skills"
      link: "/en/Agent/GETTING_STARTED.html"
    - label: "Storage & Git hygiene"
      link: "/en/Guides/HYGIENE.html"
    - label: "Showcase & verification"
      link: "/en/Agent/VERIFICATION.html"
    - label: "Downloads"
      link: "/en/download.html"
    - label: "Unreal Editor MCP"
      link: "https://redtidev1918.github.io/unreal-editor-mcp/en/"
      external: true
---

<CommandHome />
