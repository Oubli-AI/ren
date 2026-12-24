from livekit import api

@server.rtc_session(agent_name="my-telephony-agent")
async def my_agent(ctx: JobContext):
    try:
        res = await ctx.api.room.list_participants(
            api.ListParticipantsRequest(room=ctx.job.room.name)
        )
        caller_present = any(
            p.kind == api.ParticipantInfo.Kind.SIP for p in res.participants
        )
    except api.ServerError as e:
        if e.code != api.ServerErrorCode.NOT_FOUND:
            raise
        # The room no longer exists.
        caller_present = False

    if not caller_present:
        ctx.shutdown(reason="caller left before the agent joined")
        return

    await ctx.connect()
    # Start your AgentSession here...

