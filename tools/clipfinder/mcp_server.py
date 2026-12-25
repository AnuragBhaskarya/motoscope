"""MCP server over stdio. Preview images are sent with the result, so the agent sees them directly."""
import base64
import json
from pathlib import Path

import anyio
import mcp.types as types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

from . import __version__, guide
from .tools import IMAGES, schemas


def build(clips):
    turns = anyio.CapacityLimiter(2)  # YouTube slows down or refuses more than this

    async def list_tools(ctx, params):
        return types.ListToolsResult(tools=[
            types.Tool(name=t["name"], description=t["description"], inputSchema=t["input_schema"])
            for t in schemas()])

    async def call_tool(ctx, params):
        result = await anyio.to_thread.run_sync(clips.call, params.name, params.arguments, limiter=turns)
        content = [types.TextContent(type="text", text=json.dumps(result, ensure_ascii=False,
                                                                  separators=(",", ":")))]
        for key in IMAGES:
            if result.get(key):
                data = base64.b64encode(Path(result[key]).read_bytes()).decode()
                content.append(types.ImageContent(type="image", data=data, mimeType="image/jpeg"))
        return types.CallToolResult(content=content, isError=not result["ok"])

    return Server("clipfinder", version=__version__, instructions=guide(),
                  on_list_tools=list_tools, on_call_tool=call_tool)


def serve(clips):
    async def run():
        server = build(clips)
        async with stdio_server() as (read, write):
            await server.run(read, write, server.create_initialization_options())

    anyio.run(run)
