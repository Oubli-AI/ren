# add a tool
await agent.update_tools(agent.tools + [tool_a])

# remove a tool
await agent.update_tools([t for t in agent.tools if t.id != tool_a.id])

# replace all tools
await agent.update_tools([tool_a, tool_b])

