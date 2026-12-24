from livekit.agents import AgentSession
from livekit.plugins import openai

session = AgentSession(
    llm=openai.realtime.GPTLiveModel(
        voice="marin",
        # backend Responses model that handles the reasoning and the tool calls
        responses_options={
            "model": "gpt-5.6-luna",
            "instructions": "Use tools when current information is required.",
        },
    ),
)

