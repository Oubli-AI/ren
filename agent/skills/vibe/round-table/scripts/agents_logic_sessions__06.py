from livekit.agents import (
    Agent, AgentSession, JobContext, UserTranscriptionTimeoutEvent, inference,
)
from livekit.plugins import silero

# ctx is the JobContext from the entrypoint function
session = AgentSession(
    vad=silero.VAD.load(),
    stt=inference.STT("deepgram/nova-3"),
    llm=inference.LLM("openai/gpt-6-sol"),
    tts=inference.TTS("fishaudio/s3-pro"),
    transcription_timeout=5.0,  # seconds to wait for a transcript after speech ends
)

@session.on("user_transcription_timeout")
def on_user_transcription_timeout(ev: UserTranscriptionTimeoutEvent):
    # Ignore short sounds that VAD picks up as speech
    if ev.speech_duration < 0.7:
        return

    session.generate_reply(
        instructions="Tell the user you didn't catch that and ask them to repeat it."
    )

await session.start(
    agent=Agent(instructions="You are a helpful assistant."),
    room=ctx.room,
)

