from livekit.agents import AgentSession


session = AgentSession(
    # ... stt, llm, tts, etc.
    tool_handling={
        "async_options": {
            "update_template": (
                "Background tool `{function_name}` reports: {message}. "
                "Acknowledge briefly. Don't summarize results that aren't in the message."
            ),
        },
    },
)

