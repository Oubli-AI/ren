from livekit.agents import inference

stt = inference.STT(
    model="assemblyai/assemblyai-stt-3-7-realtime-agent",
    extra_kwargs={
        "agent_context": "Hi! Thanks for calling Acme. How can I help today?",
        "previous_context_n_turns": 3,
    },
)

