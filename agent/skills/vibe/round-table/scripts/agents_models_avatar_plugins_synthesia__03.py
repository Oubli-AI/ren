from livekit import agents
from livekit.agents import AgentServer, AgentSession
from livekit.plugins import synthesia

server = AgentServer()

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: agents.JobContext):
    session = AgentSession(
        # ... stt, llm, tts, etc.
    )

    avatar = synthesia.AvatarSession(
        synthesia.AvatarConfig(
            # IDs of the Synthesia avatars to use. See "Avatar setup" for details.
            avatar_ids=[
                "03cee7ec-ac90-45ec-8c20-74a399cf3dc4",
                "2d1e1b5f-8ce0-4c3f-b0d3-9c4a1a6e5f77",
            ],
        ),
    )

    # Start the avatar and wait for it to join
    await avatar.start(session, room=ctx.room)

    # Start your agent session with the user
    await session.start(
        # ... room, agent, room_options, etc.
    )

