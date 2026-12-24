from livekit import agents
from livekit.agents import AgentServer, AgentSession
from livekit.plugins import protoface

server = AgentServer()

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: agents.JobContext):
    session = AgentSession(
        # ... stt, llm, tts, etc.
    )

    avatar = protoface.AvatarSession(
        avatar_id="av_stock_001",  # ID of the Protoface avatar to use
    )

    # Start the avatar and wait for it to join
    await avatar.start(session, room=ctx.room)

    # Start your agent session with the user
    await session.start(
        # ... room, agent, room_options, etc.
    )

