import os
import asyncio
from typing import List
import logging

logger = logging.getLogger(__name__)
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8001")

async def get_mcp_tools() -> List:
    """Load tools from MCP server. Returns empty list if server unavailable."""
    try:
        from mcp.client.sse import sse_client
        from mcp import ClientSession
        from langchain_mcp_adapters.tools import load_mcp_tools
        sse_endpoint = MCP_SERVER_URL.rstrip('/') + "/sse"
        async with sse_client(sse_endpoint) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                tools = await load_mcp_tools(session)
                logger.info(f"Loaded {len(tools)} MCP tools")
                return tools
    except Exception as e:
        logger.warning(f"MCP server unavailable: {e}. Continuing without MCP tools.")
        return []

def get_mcp_tools_sync() -> List:
    """Synchronous wrapper for get_mcp_tools."""
    try:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(asyncio.run, get_mcp_tools())
                return future.result(timeout=5)
        return asyncio.run(get_mcp_tools())
    except Exception as e:
        logger.warning(f"Could not load MCP tools: {e}")
        return []
