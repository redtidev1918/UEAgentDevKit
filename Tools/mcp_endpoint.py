"""Read-only discovery for an explicitly selected loopback MCP endpoint."""

import asyncio
import sys
from urllib.parse import urlsplit


def probe(url):
    address = urlsplit(url)
    if (
        address.scheme != "http"
        or address.hostname not in {"127.0.0.1", "::1"}
        or address.port is None
        or address.username is not None
        or address.password is not None
        or address.query
        or address.fragment
    ):
        raise ValueError("Supply an HTTP loopback MCP endpoint with an explicit port")
    try:
        import httpx
        from mcp import ClientSession
        from mcp.client.streamable_http import streamablehttp_client
    except ImportError as error:
        raise ValueError("Install the optional ueagentdevkit[mcp] dependency") from error

    async def discover():
        async with asyncio.timeout(10):
            options = {}
            if sys.platform == "darwin" and address.hostname in {"127.0.0.1", "localhost", "::1"}:
                options["httpx_client_factory"] = lambda **kwargs: httpx.AsyncClient(trust_env=False, **kwargs)
            async with streamablehttp_client(url, **options) as streams, ClientSession(*streams[:2]) as session:
                initialized = await session.initialize()
                reply = await session.list_tools()
                return {
                    "server": initialized.serverInfo.name,
                    "tools": [tool.name for tool in reply.tools],
                    "more_tools": reply.nextCursor is not None,
                    "identity_scope": "endpoint only; editor project and PID are not verified",
                }

    try:
        return asyncio.run(discover())
    except (ExceptionGroup, TimeoutError) as error:
        raise ValueError(f"MCP discovery failed: {type(error).__name__}") from error
