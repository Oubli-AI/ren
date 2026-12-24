from livekit.agents import AgentSession, text_transforms

session = AgentSession(
    # ... stt, llm, tts, etc.
    tts_text_transforms=[
        "filter_emoji",
        "filter_markdown",
        text_transforms.replace({
            "LiveKit": "Live Kit",
            "API": "A P I",
            "SQL": "sequel",
            "kubectl": "kube control",
            "nginx": "engine x",
        }),
    ],
)

