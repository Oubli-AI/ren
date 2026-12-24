import os

from livekit import rtc
from livekit.agents import JobContext, AgentSession

@server.rtc_session(agent_name="my-agent")
async def entrypoint(ctx: JobContext):
    # Connect with E2EE before starting the session
    await ctx.connect(
        encryption=rtc.E2EEOptions(
            key_provider_options=rtc.KeyProviderOptions(
                shared_key=os.environ["LIVEKIT_E2EE_KEY"].encode(),
            ),
        ),
    )

    session = AgentSession(
        # ... configure your session ...
    )
    await session.start(agent=MyAgent(), room=ctx.room)

