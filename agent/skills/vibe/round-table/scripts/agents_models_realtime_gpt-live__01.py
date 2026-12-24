from livekit.agents import AgentSession, inference

session = AgentSession(
    llm=inference.DuplexModel(
        model="openai/gpt-live-1",
        voice="marin",
        extra_kwargs={
            # backend Responses model that handles the reasoning and the tool calls
            "responses_options": {
                "model": "gpt-5.6-luna",
                "instructions": "Use tools when current information is required.",
            },
        },
    ),
)

