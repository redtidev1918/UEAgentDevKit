---
layout: home
pageClass: command-home-page
landing:
  name: "UEAgentDevKit"
  status: "公开预览版 / v0.2.0"
  title: "Unreal Engine 开发工具链"
  description: "在终端中检查工程、运行原生测试和管理磁盘占用。"
  start: "快速开始"
  startUrl: "/QUICKSTART.html"
  repository: "https://github.com/redtidev1918/UEAgentDevKit"
  copy: "复制安装命令"
  copied: "已复制"
  copyCommand: "uv tool install ueagentdevkit"
  terminal: [{"command":"uv tool install ueagentdevkit"},{"command":"ueagent --help","output":"Win64 UE project inspection, isolated Automation, and offline report validation."}]
  commands: [{"name":"工程诊断","description":"检查引擎、工程和编译工具。","command":"ueagent doctor","link":"/Guides/ENVIRONMENT.html"},{"name":"原生测试","description":"运行指定的 UE Automation 用例。","command":"ueagent run --native","link":"/Tutorials/FIRST_AUTOMATION.html"},{"name":"工程存储","description":"查看磁盘占用、缓存和 Git LFS。","command":"ueagent hygiene audit","link":"/Guides/HYGIENE.html"}]
  platform: "Windows x64 · Python 3.11+ · MIT"
  related: {"name":"Unreal Editor MCP","link":"https://redtidev1918.github.io/unreal-editor-mcp/"}
---

<CommandHome />
