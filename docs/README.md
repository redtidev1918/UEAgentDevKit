---
layout: home
pageClass: command-home-page
landing:
  name: UEAgentDevKit
  tagline: "Unreal Engine 自动化工具包"
  description: "通过命令行运行 Unreal Engine 原生测试、核验测试报告、重放玩家输入并采集游戏画面。通过兼容的 MCP 后端，可读取和修改蓝图、Niagara、UMG 等编辑器资产。"
  subdescription: "可独立使用，也可配合 Codex、Claude Code 等 AI 编程工具。"
  primaryAction:
    label: "快速开始"
    link: "/QUICKSTART.html"
  secondaryAction:
    label: "功能与兼容性"
    link: "/Reference/COMPATIBILITY.html"
  repository:
    label: "GitHub"
    link: "https://github.com/redtidev1918/UEAgentDevKit"
    external: true
  installCommand: "uv tool install ueagentdevkit"
  copy: "复制"
  copied: "已复制"
  platform: "Windows x64 · macOS arm64 · Python 3.11+ · MIT"
  workflows:
    heading: "功能与文档"
    goalHeader: "我想做什么"
    startHeader: "从这里开始"
    items:
      - goal: "编辑器连接与资产操作"
        action: "连接编辑器与配置 MCP"
        requirement: "需兼容 MCP 后端"
        requirementTone: "optional"
        link: "/Guides/MCP.html"
      - goal: "原生自动化测试"
        action: "按名称选择并核对用例"
        requirement: "无需 MCP"
        requirementTone: "ready"
        link: "/Tutorials/FIRST_AUTOMATION.html#own-project"
      - goal: "玩法回放与断言"
        action: "输入重放与运行断言"
        requirement: "需项目 Scenario"
        requirementTone: "optional"
        link: "/Reference/PROJECT_PROFILE.html#scenario"
      - goal: "画面录制与对比"
        action: "录制与视觉对比"
        requirement: "需媒体 / OBS 依赖"
        requirementTone: "optional"
        link: "/Guides/MEDIA.html"
      - goal: "性能与联机诊断"
        action: "性能与网络诊断"
        requirement: "原生工具链"
        requirementTone: "ready"
        link: "/Guides/DIAGNOSTICS.html"
      - goal: "持续集成"
        action: "CLI 与报告核验"
        requirement: "无需 MCP"
        requirementTone: "ready"
        link: "/Reference/CLI.html"
    note: "原生自动化测试无需 MCP。各功能的实测范围见兼容性矩阵。"
  footerLinks:
    - label: "Agent 与 Skills"
      link: "/Agent/GETTING_STARTED.html"
    - label: "工程与磁盘保护"
      link: "/Guides/HYGIENE.html"
    - label: "验证案例"
      link: "/Agent/VERIFICATION.html"
    - label: "下载发行包"
      link: "/download.html"
    - label: "Unreal Editor MCP"
      link: "https://redtidev1918.github.io/unreal-editor-mcp/"
      external: true
---

<CommandHome />
