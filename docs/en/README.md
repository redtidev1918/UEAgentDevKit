---
layout: home
pageClass: command-home-page
landing:
  name: "UEAgentDevKit"
  title: "Unreal Engine tools for coding agents"
  description: "Connect to Unreal Editor, read and edit Blueprints, run native tests, and record and compare scripted playtests."
  start: "Quick start"
  startUrl: "/en/QUICKSTART.html"
  repository: "https://github.com/redtidev1918/UEAgentDevKit"
  copy: "Copy install command"
  copied: "Copied"
  copyCommand: "uv tool install ueagentdevkit"
  terminal:
    - command: uv tool install ueagentdevkit
    - command: ueagent setup
    - command: 'ueagent connect .\MyGame.uproject --dry-run'
    - command: 'ueagent connect .\MyGame.uproject'
  commands:
    - name: Connect to the editor
      description: Choose an MCP provider for Blueprint, Animation Blueprint, or UMG tools.
      command: ueagent connect
      link: /en/Guides/MCP.html
    - name: Run native tests
      description: Run a named UE Automation test and verify its report.
      command: ueagent run --native
      link: /en/Tutorials/FIRST_AUTOMATION.html
    - name: Playtest and record
      description: Replay project inputs, check state assertions, and collect the recording and results.
      command: ueagent scenario
      link: '/en/Reference/PROJECT_PROFILE.html#scenario'
    - name: Compare two recordings
      description: Align two views at a test event and export a labelled MP4 with elapsed time and optional slow motion.
      command: ueagent media compare-video
      link: /en/Guides/DIAGNOSTICS.html
    - name: Diagnose a project
      description: Check the engine, build tools, MCP plugins, and running endpoints.
      command: ueagent doctor --mcp
      link: '/en/Reference/CLI.html#ueagent-doctor-help'
    - name: Manage caches and Git LFS
      description: Inspect disk use, find rebuildable caches, and audit Git LFS pointers and objects.
      command: ueagent hygiene
      link: /en/Guides/HYGIENE.html
  platform: "Windows x64 · Python 3.11+ · MIT"
  support: { name: Support matrix, link: /en/Reference/COMPATIBILITY.html }
  related: {"name":"Unreal Editor MCP","link":"https://redtidev1918.github.io/unreal-editor-mcp/en/"}
---

<CommandHome />
