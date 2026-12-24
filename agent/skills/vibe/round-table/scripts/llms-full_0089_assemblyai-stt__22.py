from livekit.plugins import assemblyai

stt = assemblyai.STT(
    model="assemblyai-stt-3-7-realtime-agent",
    agent_context="Hi! Thanks for calling Acme. How can I help today?",
    previous_context_n_turns=3,
)

# After each agent reply, update the context for the next user turn.
stt.update_options(agent_context="Sure, what's the email on the account?")

