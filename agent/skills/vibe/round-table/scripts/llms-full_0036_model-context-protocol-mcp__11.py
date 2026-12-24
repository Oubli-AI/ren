from livekit.agents import AgentSession, mcp

mcp_server = mcp.MCPServerHTTP(
    "https://your-mcp-server.com/mcp",
    headers={"Authorization": f"Bearer {access_token}"},
)

session = AgentSession(
    # ... other arguments ...
    tools=[mcp.MCPToolset(id="my-api", mcp_server=mcp_server)],
)

# When your token provider issues a new token, replace the headers
mcp_server.headers = {"Authorization": f"Bearer {new_access_token}"}

