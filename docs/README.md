---
layout: home
pageClass: command-home-page
landing:
  name: UEAgentDevKit
  title: "面向 AI Agent 的 Unreal Engine 开发工具包。"
  description: "编辑 Unreal 工程后，运行 Automation 测试，在 PIE 中重放玩家输入，再对照改动前后的结果。"
  start: "在自己的工程开始"
  startUrl: "/QUICKSTART.html"
  repository: "https://github.com/redtidev1918/UEAgentDevKit"
  copy: "复制安装命令"
  copied: "已复制"
  copyCommand: "uv tool install ueagentdevkit"
  terminal:
    - command: uv tool install ueagentdevkit
    - command: 'ueagent doctor --project MyGame.uproject'
  commands:
    - name: "识别工程与编辑器"
      description: "检查工程、引擎路径以及缺失的工具或资产。"
      command: "ueagent doctor"
      link: "/Guides/ENVIRONMENT.html"
    - name: "运行一次定向测试"
      description: "运行指定的 UE Automation 测试并导出报告。"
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
  preview: { name: "Win64 UE 5.9 蓝图预览", link: "/Guides/MCP.html#win64-ue-59-隔离预览" }
  evidence: { name: "玩家演示与验收", link: "/Agent/VERIFICATION.html" }
  support: { name: "当前支持范围", link: /Reference/COMPATIBILITY.html }
  related: { name: "Unreal Editor MCP", link: "https://redtidev1918.github.io/unreal-editor-mcp/" }
---

<CommandHome />
