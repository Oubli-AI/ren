import json
from livekit.agents import mcp

MAX_CHARS = 4000

async def truncating_resolver(ctx: mcp.MCPToolResultContext) -> str:
    """Truncate large MCP tool results to avoid excessive LLM context usage."""
    if len(ctx.result.content) == 1:
        text = str(ctx.result.content[0].model_dump_json(by_alias=True))
    elif len(ctx.result.content) > 1:
        text = json.dumps(
            [item.model_dump(by_alias=True) for item in ctx.result.content],
            ensure_ascii=False,
        )
    else:
        return "Tool returned no content."

    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + "\n... [truncated]"
    return text

session = AgentSession(
    # ... other arguments ...
    tools=[
        mcp.MCPToolset(
            id="my-api",
            mcp_server=mcp.MCPServerHTTP(
                "https://your-mcp-server.com/mcp",
                tool_result_resolver=truncating_resolver,
            ),
        )
    ],
)

