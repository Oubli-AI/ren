from livekit import agents
from livekit.agents import AgentServer, AgentSession
from livekit.plugins import keyframe

server = AgentServer()

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: agents.JobContext):
    session = AgentSession(
        # ... stt, llm, tts, etc.
    )

    avatar = keyframe.AvatarSession(
        persona_slug="public:lyra_persona-2.0-live",  # or use persona_id. See "Persona setup" for details.
    )

    # Start the avatar and wait for it to join
    await avatar.start(session, room=ctx.room)

    # Start your agent session with the user
    await session.start(
        # ... room, agent, room_options, etc.
    )

