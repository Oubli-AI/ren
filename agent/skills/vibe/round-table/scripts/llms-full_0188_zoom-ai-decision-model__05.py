from livekit import agents
from livekit.agents import AgentServer, AgentSession
from livekit.plugins import anam

server = AgentServer()

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: agents.JobContext):
   session = AgentSession(
      # ... stt, llm, tts, etc.
   )

   avatar = anam.AvatarSession(
      persona_config=anam.PersonaConfig(
         name="...",  # Name of the avatar to use.
         avatarId="...",  # ID of the avatar to use.
      ),
   )

   # Start the avatar
   await avatar.start(session, room=ctx.room)

   # Wait for the avatar to join and publish its video track
   await avatar.wait_for_join()

   # Start your agent session with the user
   await session.start(
      # ... room, agent, room_options, etc....
   )

