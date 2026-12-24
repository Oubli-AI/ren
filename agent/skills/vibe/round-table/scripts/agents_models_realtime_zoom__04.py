from livekit.agents import AgentSession
from livekit.plugins import zoom_ai

session = AgentSession(
    llm=zoom_ai.realtime.RealtimeModel(
        llm_provider="openai",
        model="<provider-model-id>",
        provider_headers={"X-Api-Key": "<your-openai-key>"},
        provider_metadata={"context_window": 1000000, "max_output_tokens": 128000},
    ),
)

