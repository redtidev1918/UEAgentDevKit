---
layout: home
pageClass: command-home-page
landing:
  name: "UEAgentDevKit"
  title: "Unreal Engine 开发工具链"
  description: "连接编辑器、读写蓝图、运行测试，并按项目场景自动试玩和录制。"
  start: "快速开始"
  startUrl: "/QUICKSTART.html"
  repository: "https://github.com/redtidev1918/UEAgentDevKit"
  copy: "复制安装命令"
  copied: "已复制"
  copyCommand: "uv tool install ueagentdevkit"
  terminal: [{"command":"uv tool install ueagentdevkit"},{"command":"ueagent --help","output":"Win64 UE project inspection, isolated Automation, and offline report validation."}]
  commands: [{"name":"编辑器连接","description":"按能力连接合适的 MCP 提供方。","command":"ueagent connect","link":"/Guides/MCP.html"},{"name":"原生测试","description":"运行指定的 UE Automation 用例。","command":"ueagent run --native","link":"/Tutorials/FIRST_AUTOMATION.html"},{"name":"试玩与录制","description":"执行项目输入与断言，保存录像和证据。","command":"ueagent scenario","link":"/Reference/PROJECT_PROFILE.html#scenario"}]
  platform: "Windows x64 · Python 3.11+ · MIT"
  related: {"name":"Unreal Editor MCP","link":"https://redtidev1918.github.io/unreal-editor-mcp/"}
---

<CommandHome />
