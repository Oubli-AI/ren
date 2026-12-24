import json

@server.rtc_session(agent_name="inbound-agent")
async def my_agent(ctx: JobContext):
    metadata = json.loads(ctx.job.metadata)
    store_id = metadata.get("store_id")
    # Route to the correct store based on dispatch metadata

