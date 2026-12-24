import asyncio

from livekit.agents import AgentSession, JobContext, ToolExecutionUpdatedEvent
from livekit.agents.utils import aio

async def entrypoint(ctx: JobContext):
    session = AgentSession(
        # ... stt, llm, tts, etc.
    )

    status_ch = aio.Chan[ToolExecutionUpdatedEvent]()

    @session.on("tool_execution_updated")
    def on_tool_execution_updated(ev: ToolExecutionUpdatedEvent):
        status_ch.send_nowait(ev)

    async def publish_status():
        async for ev in status_ch:
            await ctx.room.local_participant.publish_data(
                ev.model_dump_json(), topic="tool_status"
            )

    publish_task = asyncio.create_task(publish_status())

    async def close_status():
        status_ch.close()
        await aio.cancel_and_wait(publish_task)

    ctx.add_shutdown_callback(close_status)

    # ... session.start(...)

