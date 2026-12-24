from livekit import agents
from livekit.agents import AgentServer, AgentSession
from livekit.plugins import runway

server = AgentServer()

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: agents.JobContext):
    session = AgentSession(
        # ... stt, llm, tts, etc.
    )

    avatar = runway.AvatarSession(
        avatar_id="...",  # ID of the custom Runway character to use
    )

    # Start the avatar and wait for it to join
    await avatar.start(session, room=ctx.room)

    # Start your agent session with the user
    await session.start(
        # ... room, agent, room_options, etc....
    )

