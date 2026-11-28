# 探测 MCP 服务

准备由 UE 提供方启动的本地 HTTP MCP 服务，再把示例端口替换为实时端口。

```powershell
uv tool install 'ueagentdevkit[mcp]'
$endpoint = 'http://127.0.0.1:8765/mcp'
ueagent doctor --project .\MyGame.uproject --mcp-url $endpoint
```

`mcp_endpoint` 提供服务器名、首页工具名称和 `more_tools`。探测只建立端点范围的证据。需要绑定工程、进程和监听端口或为客户端登记时，使用 [Unreal Editor MCP](https://redtidev1918.github.io/unreal-editor-mcp/)。该入口仅接受带显式端口的 HTTP 回环地址。
