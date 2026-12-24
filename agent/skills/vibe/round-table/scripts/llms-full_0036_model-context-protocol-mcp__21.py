from livekit.agents import AgentSession, mcp
from livekit.agents.llm import ToolFlag

session = AgentSession(
    # ... other arguments ...
    tools=[
        mcp.MCPToolset(
            id="mcp",
            mcp_server=mcp.MCPServerHTTP(
                "https://your-mcp-server.com/mcp",
                # book_flight runs longer than the default per-request timeout.
                client_session_timeout_seconds=120,
            ),
            tool_options={
                "book_flight": mcp.MCPToolOptions(
                    flags=ToolFlag.CANCELLABLE,
                    on_duplicate="confirm",
                    report_progress=True,
                ),
            },
        )
    ],
)

