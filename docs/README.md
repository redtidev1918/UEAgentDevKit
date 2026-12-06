---
layout: home
pageClass: command-home-page
landing:
  name: UEAgentDevKit
  title: "面向 AI Agent 的 Unreal Engine 开发工具包。"
  description: "从实际使用的 Gameplay 类或编辑器资产入手，把一次改动验证为可以重放、可以交接的结果。"
  start: "在自己的工程开始"
  startUrl: "/QUICKSTART.html"
  repository: "https://github.com/redtidev1918/UEAgentDevKit"
  copy: "复制安装命令"
  copied: "已复制"
  copyCommand: "python -m pip install ueagentdevkit"
  terminal:
    - command: python -m pip install ueagentdevkit
    - command: 'ueagent doctor --project MyGame.uproject'
  commands:
    - name: "识别工程与编辑器"
      description: "确认工程、引擎及实际读回所需的 Provider。"
      command: "ueagent doctor"
      link: "/Guides/MCP.html"
    - name: "运行一次定向测试"
      description: "检查一个具名 UE 测试的真实结果。"
      command: "ueagent run --native"
      link: "/Tutorials/FIRST_AUTOMATION.html"
    - name: "重放游戏输入"
      description: "在 PIE 中按项目步骤重放并执行断言。"
      command: "ueagent scenario"
      link: "/Reference/PROJECT_PROFILE.html"
    - name: "诊断可复现问题"
      description: "从线程耗时、渲染帧或联机角色日志定位异常。"
      command: "Unreal Insights / RenderDoc"
      link: "/Guides/DIAGNOSTICS.html"
    - name: "对照两段画面"
      description: "选择同一事件，比较改动前后的动作与画面。"
      command: "ueagent media compare-video"
      link: "/Guides/MEDIA.html"
    - name: "保护工程与产物"
      description: "大任务前检查输出卷，清理前验证恢复。"
      command: "ueagent hygiene preflight"
      link: "/Guides/HYGIENE.html"
  demoAlt: "同一测试地图、同一段 W 输入，蓝图修改前后的实际画面对照"
  demoCaption: "蓝图试玩对照 · 修改前移动 0 米，修改后移动 16 米。查看实测数据。"
  platform: "Windows x64 · macOS Apple Silicon · Python 3.11+ · MIT"
  support: { name: "当前支持范围", link: /Reference/COMPATIBILITY.html }
  related: { name: "Unreal Editor MCP", link: "https://redtidev1918.github.io/unreal-editor-mcp/" }
---

<CommandHome />
