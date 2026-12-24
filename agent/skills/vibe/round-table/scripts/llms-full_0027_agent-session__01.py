from livekit.agents import AgentSession, Agent, inference, room_io, TurnHandlingOptions
from livekit.plugins import ai_coustics

session = AgentSession(
    stt="assemblyai/assemblyai-stt-3-7-realtime-agent",
    llm="google/gemma-4-31b-it",
    tts="fishaudio/s3-pro:fa4c9eb3dccc4806b382b40d61c6b10a",
    turn_handling=TurnHandlingOptions(
        turn_detection=inference.TurnDetector(),
    ),
)

await session.start(
    room=ctx.room,
    agent=Agent(instructions="You are a helpful voice AI assistant."),
    room_options=room_io.RoomOptions(
        audio_input=room_io.AudioInputOptions(
            noise_cancellation=ai_coustics.audio_enhancement(model=ai_coustics.EnhancerModel.QUAIL_VF_S),
        ),
    ),
)

