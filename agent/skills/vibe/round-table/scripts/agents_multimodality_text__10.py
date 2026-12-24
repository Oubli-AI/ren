from livekit.agents import AgentSession, text_transforms

session = AgentSession(
    stt="assemblyai/assemblyai-stt-3-7-realtime-agent",
    llm="google/gemma-4-31b-it",
    tts="cartesia/sonic-3",
    tts_text_transforms=[
        "filter_emoji",
        "filter_markdown",
        text_transforms.replace({
            "LiveKit": "<<ˈ|l|aɪ|v>> <<ˈ|k|ɪ|t>>",
            "API": "A P I",
            "RTMP": "R T M P",
        }),
    ],
)

