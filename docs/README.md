---
layout: home
pageClass: command-home-page
landing:
  name: UEAgentDevKit
  tagline: "跑一次 Unreal 测试，再看报告里究竟通过了什么。"
  description: "准备一个 UE 工程和一个用例，用命令行跑一次。拿到这次的报告，再去测玩法或接入编辑器。"
  subdescription: "第一次测试不用 MCP。"
  primaryAction:
    label: "跑第一次测试"
    link: "/QUICKSTART.html"
  secondaryAction:
    label: "用两文件示例"
    link: "/Tutorials/FIRST_AUTOMATION.html"
  repository:
    label: "GitHub"
    link: "https://github.com/redtidev1918/UEAgentDevKit"
    external: true
  installCommand: "uv tool install ueagentdevkit"
  copy: "复制"
  copied: "已复制"
  platform: "Windows · macOS · Python 3.11+ · MIT"
  journey:
    heading: "先走这三步"
    steps:
      - label: "安装并检查工程"
        detail: "安装命令行工具，确认工具找对了引擎。"
        link: "/QUICKSTART.html"
      - label: "运行原生测试"
        detail: "先跑引擎自带的用例，保留输出目录。"
        link: "/QUICKSTART.html#run-native-test"
      - label: "读懂这次报告"
        detail: "确认指定用例有没有跑，以及结果能证明什么。"
        link: "/Agent/VERIFICATION.html#read-a-run"
  showcase:
    heading: "用一次测试核对蓝图改动"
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
    heading: "跑通之后，你要做什么？"
    goalHeader: "我想做什么"
    startHeader: "从这里开始"
    items:
      - goal: "让 AI 操作 UE 编辑器"
        action: "连接编辑器与配置 MCP"
        requirement: "需兼容 MCP 后端"
        requirementTone: "optional"
        link: "/Guides/MCP.html"
      - goal: "跑自己工程的测试"
        action: "按名称选择并核对用例"
        requirement: "无需 MCP"
        requirementTone: "ready"
        link: "/Tutorials/FIRST_AUTOMATION.html#own-project"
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
