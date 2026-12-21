"""MCP stdio client with a fresh, correctly-scoped session per operation."""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parent.parent
SERVER_TOOLS = frozenset({"search_docs", "query_sales", "web_research"})
MCP_TIMEOUT_SECONDS = 35


class MCPClientError(RuntimeError):
    """Safe error for failed local MCP initialization, listing, or tool calls."""


def _server_parameters() -> StdioServerParameters:
    # Inherit runtime configuration for the real LLM/SerpAPI-backed tools; values
    # are passed only to the child process and never included in protocol output.
    import os

    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "src.mcp_server"],
        cwd=ROOT,
        env=dict(os.environ),
    )


async def _list_tools() -> list[dict[str, str]]:
    try:
        async with stdio_client(_server_parameters()) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await asyncio.wait_for(session.initialize(), MCP_TIMEOUT_SECONDS)
                response = await asyncio.wait_for(session.list_tools(), MCP_TIMEOUT_SECONDS)
                return [{"name": tool.name, "description": tool.description or ""}
                        for tool in response.tools]
    except Exception as exc:
        raise MCPClientError(f"MCP server tool listing failed ({type(exc).__name__}).") from None


async def _call_tool(name: str, arguments: dict[str, Any]) -> Any:
    try:
        async with stdio_client(_server_parameters()) as (read_stream, write_stream):
            async with ClientSession(read_stream, write_stream) as session:
                await asyncio.wait_for(session.initialize(), MCP_TIMEOUT_SECONDS)
                listed = await asyncio.wait_for(session.list_tools(), MCP_TIMEOUT_SECONDS)
                if name not in {tool.name for tool in listed.tools}:
                    raise MCPClientError(f"MCP tool is not registered: {name}")
                result = await asyncio.wait_for(
                    session.call_tool(name, arguments), MCP_TIMEOUT_SECONDS)
                if result.isError:
                    messages = [item.text for item in result.content if hasattr(item, "text")]
                    detail = " ".join(messages)[:300] or "MCP tool returned an error."
                    raise MCPClientError(detail)
                structured = result.structuredContent
                if structured is not None:
                    if (isinstance(structured, dict) and isinstance(structured.get("result"), str)):
                        try:
                            return json.loads(structured["result"])
                        except json.JSONDecodeError:
                            pass
                    return structured
                for item in result.content:
                    if hasattr(item, "text"):
                        try:
                            return json.loads(item.text)
                        except json.JSONDecodeError:
                            return {"text": item.text}
                return {}
    except MCPClientError:
        raise
    except Exception as exc:
        raise MCPClientError(f"MCP tool call failed ({type(exc).__name__}).") from None


def list_tools() -> list[dict[str, str]]:
    """Connect, initialize, list actual server tools, and close the stdio session."""
    return anyio.run(_list_tools)


def call_tool(name: str, arguments: dict[str, Any]) -> Any:
    """Invoke a registered MCP tool through the protocol and close the session."""
    if not isinstance(arguments, dict):
        raise TypeError("MCP tool arguments must be a dictionary")
    return anyio.run(_call_tool, name, arguments)
