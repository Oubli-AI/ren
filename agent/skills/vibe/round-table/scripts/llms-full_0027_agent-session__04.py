import asyncio
from livekit.agents import (
    Agent, AgentSession, JobContext, UserStateChangedEvent, inference,
)

# ctx is the JobContext from the entrypoint function
session = AgentSession(
    stt=inference.STT("assemblyai/assemblyai-stt-3-7-realtime-agent"),
    llm=inference.LLM("openai/gpt-6-sol"),
    tts=inference.TTS("fishaudio/s3-pro", voice="fa4c9eb3dccc4806b382b40d61c6b10a"),
    user_away_timeout=12.5,  # seconds of silence before "away"
)

inactivity_task: asyncio.Task | None = None

async def check_if_user_present():
    # Prompt the user a few times, then end the session
    for _ in range(3):
        await session.generate_reply(
            instructions="The user has been inactive. Politely check if the user is still present."
        )
        await asyncio.sleep(10)
    session.shutdown()

@session.on("user_state_changed")
def on_user_state_changed(ev: UserStateChangedEvent):
    global inactivity_task
    if ev.new_state == "away":
        inactivity_task = asyncio.create_task(check_if_user_present())
        return

    # User came back (speaking, listening, etc.) — cancel the check-in
    if inactivity_task is not None:
        inactivity_task.cancel()
        inactivity_task = None

await session.start(
    agent=Agent(instructions="You are a helpful assistant."),
    room=ctx.room,
)

