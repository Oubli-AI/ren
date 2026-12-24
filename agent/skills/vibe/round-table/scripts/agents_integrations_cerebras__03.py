from livekit.plugins import cerebras

# ...

# in your entrypoint function
session = AgentSession(
    llm=cerebras.LLM(
        model="llama-3.3-70b",
    ),
)

