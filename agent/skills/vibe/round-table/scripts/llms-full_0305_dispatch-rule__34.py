@server.rtc_session(agent_name="inbound-agent")
async def my_agent(ctx: JobContext):
    # The room name matches the unique ID set in the SIP `To` header
    call_id = ctx.room.name

    # Define a function named load_call_context that loads
    # per-call context that your application controls
    context = await load_call_context(call_id)

