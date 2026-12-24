from livekit.agents.beta.toolsets.tool_search import KeywordSearchStrategy

toolset = ToolProxyToolset(
    id="my_tools",
    tools=[...],
    search_strategy=KeywordSearchStrategy(),
)

