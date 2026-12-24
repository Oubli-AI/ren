from livekit.plugins import aws

# Use default model (Amazon Nova 2 Lite)
session = AgentSession(
    llm=aws.LLM(),
    # ... tts, stt, vad, turn_handling, etc.
)

# Or specify a different model
session = AgentSession(
    llm=aws.LLM(
        model="anthropic.claude-3-5-sonnet-20240620-v1:0",
        temperature=0.8,
    ),
    # ... tts, stt, vad, turn_handling, etc.
)

