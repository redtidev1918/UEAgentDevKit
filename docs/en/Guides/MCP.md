# Probe an MCP service

Start an HTTP MCP provider in Unreal and use its current port in the example.

```powershell
uv tool install 'ueagentdevkit[mcp]'
$endpoint = 'http://127.0.0.1:8765/mcp'
ueagent doctor --project .\MyGame.uproject --mcp-url $endpoint
```

`mcp_endpoint` reports the server name, first page of tool names and `more_tools`. The result establishes endpoint-only evidence. For project, process and listener attribution or client registration, use [Unreal Editor MCP](https://redtidev1918.github.io/unreal-editor-mcp/en/). This DevKit entry accepts HTTP loopback URLs with an explicit port.
