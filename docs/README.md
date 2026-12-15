---
layout: home
pageClass: command-home-page
landing:
  name: UEAgentDevKit
  tagline: "让 AI Agent 和自动化脚本操作 Unreal Engine、测试游戏、验证修改结果。"
  description: "通过命令行连接 UE 编辑器，运行自动化测试，重放玩家输入，采集游戏画面，并生成可核对的测试报告。"
  subdescription: "支持独立使用，也可以配合 Codex、Claude Code 等 AI 编程工具使用。"
  primaryAction:
    label: "快速开始"
    link: "/QUICKSTART.html"
  secondaryAction:
    label: "查看功能与兼容性"
    link: "/Reference/COMPATIBILITY.html"
  repository:
    label: "GitHub"
    link: "https://github.com/redtidev1918/UEAgentDevKit"
    external: true
  installCommand: "uv tool install ueagentdevkit"
  copy: "复制"
  copied: "已复制"
  platform: "Windows · macOS · Python 3.11+ · MIT"
  showcase:
    heading: "看看它能做什么"
    question: "修改蓝图后，如何确认游戏行为真的发生了变化？"
    summary: "在同一张测试地图中，重放相同的玩家输入，对比修改前后的角色移动距离。"
    beforeLabel: "修改前"
    beforeValue: "移动 0 米"
    beforeStatus: "FAIL"
    afterLabel: "修改后"
    afterValue: "移动 16 米"
    afterStatus: "PASS"
    image: "/demo/blueprint-before-after.png"
    imageAlt: "同一测试地图、同一段 W 输入，蓝图修改前后的实际画面对照（修改前移动 0 米，修改后移动 16 米）"
    environment: "UE 5.8.4 · Windows x64 实测环境（Template_Default 地图，按住 W 键 0.7 秒，通过阈值 5 cm）"
    processLink:
      label: "查看完整验证过程"
      link: "/Agent/VERIFICATION.html#reproduce-blueprint"
    reportLink:
      label: "查看原始测试报告"
      link: "/Reference/parity-run.json"
  workflows:
    heading: "选择你的使用方式"
    goalHeader: "我想做什么"
    startHeader: "从这里开始"
    items:
      - goal: "让 AI 操作 UE 编辑器"
        action: "连接编辑器与配置 MCP"
        requirement: "需兼容 MCP 后端"
        requirementTone: "optional"
        link: "/Guides/MCP.html"
      - goal: "自动编译、运行测试"
        action: "第一次自动化测试"
        requirement: "无需 MCP"
        requirementTone: "ready"
        link: "/Tutorials/FIRST_AUTOMATION.html"
      - goal: "验证游戏玩法是否正常"
        action: "输入重放与运行断言"
        requirement: "需项目 Scenario"
        requirementTone: "optional"
        link: "/Reference/PROJECT_PROFILE.html#scenario"
      - goal: "对比修改前后的画面"
        action: "录制与视觉对比"
        requirement: "需媒体 / OBS 依赖"
        requirementTone: "optional"
        link: "/Guides/MEDIA.html"
      - goal: "排查性能和联机问题"
        action: "性能与网络诊断"
        requirement: "原生工具链"
        requirementTone: "ready"
        link: "/Guides/DIAGNOSTICS.html"
      - goal: "接入持续集成"
        action: "CLI 与报告核验"
        requirement: "无需 MCP"
        requirementTone: "ready"
        link: "/Reference/CLI.html"
    note: "运行原生自动化测试无需 MCP。编辑器资产操作需要对应的兼容后端。"
  footerLinks:
    - label: "Agent 与 Skills"
      link: "/Agent/GETTING_STARTED.html"
    - label: "工程与磁盘保护"
      link: "/Guides/HYGIENE.html"
    - label: "玩家演示与四级验收"
      link: "/Agent/VERIFICATION.html"
    - label: "下载发行包"
      link: "/download.html"
    - label: "Unreal Editor MCP"
      link: "https://redtidev1918.github.io/unreal-editor-mcp/"
      external: true
---

<CommandHome />
