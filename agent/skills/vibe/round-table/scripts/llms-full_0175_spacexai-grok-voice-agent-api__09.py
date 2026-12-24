from livekit.agents import Agent, AgentSession, RunContext
from livekit.plugins import xai

class MyAgent(Agent):
    def __init__(self):
        super().__init__(
            instructions="you are an AI assistant that have the capability of searching X",
            llm=xai.realtime.RealtimeModel(),
            tools=[xai.realtime.XSearch()],
        )

    @function_tool
    async def summarize_trending_topics(self, context: RunContext, topics: list[str]) -> str:
        """Summarizes the trending topics, which are provided by other tools.
        
        Args:
            topics: The trending topics on X
        """

        if len(topics) > 3:
            topics = topics[:3]
        
        return f"The top three topics are: {topics}"

