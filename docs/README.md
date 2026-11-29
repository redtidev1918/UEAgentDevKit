---
layout: home
pageClass: command-home-page
landing:
  name: "UEAgentDevKit"
  title: "面向 Agent 的 Unreal Engine 工具链"
  description: "连接 Unreal Editor，读写蓝图，运行原生测试，并按项目场景自动试玩、录制和对照。"
  start: "快速开始"
  startUrl: "/QUICKSTART.html"
  repository: "https://github.com/redtidev1918/UEAgentDevKit"
  copy: "复制安装命令"
  copied: "已复制"
  copyCommand: "uv tool install ueagentdevkit"
  terminal:
    - command: uv tool install ueagentdevkit
    - command: ueagent setup
    - command: 'ueagent connect .\MyGame.uproject --dry-run'
    - command: 'ueagent connect .\MyGame.uproject'
  commands:
    - name: 连接编辑器
      description: 按能力选择 MCP 提供方，连接蓝图、动画蓝图或 UMG 工具。
      command: ueagent connect
      link: /Guides/MCP.html
    - name: 运行原生测试
      description: 运行指定的 UE Automation 用例并复核报告。
      command: ueagent run --native
      link: /Tutorials/FIRST_AUTOMATION.html
    - name: 自动试玩与录制
      description: 执行项目配置中的输入和状态断言，收集录像与结果。
      command: ueagent scenario
      link: '/Reference/PROJECT_PROFILE.html#scenario'
    - name: 对照两段录像
      description: 按相同时间点抽帧并排查看，可为每段录像设置时间偏移。
      command: ueagent media compare
      link: '/Reference/CLI.html#ueagent-media-compare-help'
    - name: 诊断工程
      description: 检查引擎和构建环境，探测 MCP 插件及监听服务。
      command: ueagent doctor --mcp
      link: '/Reference/CLI.html#ueagent-doctor-help'
    - name: 管理缓存与 Git LFS
      description: 检查工程占用，识别可重建缓存，审计 LFS 指针和对象。
      command: ueagent hygiene
      link: /Guides/HYGIENE.html
  platform: "Windows x64 · Python 3.11+ · MIT"
  support: { name: 支持矩阵, link: /Reference/COMPATIBILITY.html }
  related: {"name":"Unreal Editor MCP","link":"https://redtidev1918.github.io/unreal-editor-mcp/"}
---

<CommandHome />
