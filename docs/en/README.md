---
layout: home
pageClass: command-home-page
landing:
  name: UEAgentDevKit
  tagline: "Run an Unreal test and check what passed."
  description: "Start with the CLI, a UE project, and one test. Keep that run’s report before moving on to gameplay or editor automation."
  subdescription: "You do not need MCP for the first test."
  primaryAction:
    label: "Run a first test"
    link: "/en/QUICKSTART.html"
  secondaryAction:
    label: "Use the two-file sample"
    link: "/en/Tutorials/FIRST_AUTOMATION.html"
  repository:
    label: "GitHub"
    link: "https://github.com/redtidev1918/UEAgentDevKit"
    external: true
  installCommand: "uv tool install ueagentdevkit"
  copy: "Copy"
  copied: "Copied"
  platform: "Windows · macOS · Python 3.11+ · MIT"
  journey:
    heading: "Start here"
    steps:
      - label: "Install and check your project"
        detail: "Run the CLI and confirm it found the right engine."
        link: "/en/QUICKSTART.html"
      - label: "Run a native test"
        detail: "Use a built-in case first. Keep the output directory."
        link: "/en/QUICKSTART.html#run-native-test"
      - label: "Read the report"
        detail: "Check the named case and decide what the result proves."
        link: "/en/Agent/VERIFICATION.html#read-a-run"
  showcase:
    heading: "Check a Blueprint change with a test"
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
    heading: "What to do after the first test"
    goalHeader: "What I want to do"
    startHeader: "Start here"
    items:
      - goal: "Let AI operate Unreal Editor"
        action: "Connect editor & configure MCP"
        requirement: "Needs compatible MCP"
        requirementTone: "optional"
        link: "/en/Guides/MCP.html"
      - goal: "Run a project test suite"
        action: "Run your own cases"
        requirement: "No MCP needed"
        requirementTone: "ready"
        link: "/en/Tutorials/FIRST_AUTOMATION.html#own-project"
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
