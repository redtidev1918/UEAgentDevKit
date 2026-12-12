---
layout: home
pageClass: command-home-page
landing:
  name: UEAgentDevKit
  title: "面向开发者、CI 和 AI Agent 的 Unreal Engine 工具包"
  description: "读取编辑器状态、跑测试、核对报告。先在 Windows 的 UE 5.8.4 或 5.9.0 中启用 Epic MCP 和 EditorToolset，打开关卡。把 MyGame.uproject 换成工程文件名，读出相机坐标。"
  start: "没有 MCP？跑一次引擎自带测试"
  startUrl: "/Tutorials/FIRST_AUTOMATION.html"
  repository: "https://github.com/redtidev1918/UEAgentDevKit"
  copy: "复制安装命令"
  copied: "已复制"
  copyCommand: "uv tool install ueagentdevkit"
  terminal:
    - command: uv tool install ueagentdevkit
    - command: '$view = ueagent connect MyGame.uproject --capability editor --provider epic-mcp --no-install --no-register --verbose | ConvertFrom-Json'
    - command: '$view.viewport.transform.location'
      output: '相机坐标示例（取整）  x 75202   y 85553   z 44621'
  commands:
    - name: "读出视口相机坐标"
      description: "启动 Epic MCP，核对相机位置和朝向。"
      command: "ueagent connect"
      link: "/QUICKSTART.html#viewport"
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
  preview: { name: "Win64 UE 5.9 默认连接", link: "/Guides/MCP.html#win64-ue-59-隔离预览" }
  evidence: { name: "玩家演示与验收", link: "/Agent/VERIFICATION.html" }
  support: { name: "当前支持范围", link: /Reference/COMPATIBILITY.html }
  related: { name: "Unreal Editor MCP", link: "https://redtidev1918.github.io/unreal-editor-mcp/" }
---

<CommandHome />
