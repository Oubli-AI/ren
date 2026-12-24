from livekit.agents import AgentSession, text_transforms

session = AgentSession(
    tts="fishaudio/s3-pro:b347db033a6549378b48d00acb0d06cd",
    # Setting tts_text_transforms replaces the defaults, so list them explicitly.
    tts_text_transforms=[
        "filter_emoji",
        "filter_markdown",
        text_transforms.replace({
            "LiveKit": "<|phoneme_start|>L AY V<|phoneme_end|> <|phoneme_start|>K IH T<|phoneme_end|>",
            "Kubernetes": "<|phoneme_start|>K UW2 B ER0 N EH1 T IY0 Z<|phoneme_end|>",
        }),
    ],
    # ... llm, stt, vad, turn_handling, etc.
)

