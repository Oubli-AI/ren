from livekit.agents import room_io


@server.rtc_session(agent_name="my-telephony-agent")
async def my_agent(ctx: JobContext) -> None:
    await ctx.connect()

    sim = ctx.simulation_context()
    phone_number = resolve_dial_info(ctx).get("phone_number")

    if sim is None and phone_number is not None:
        # Production only: place the call and wait for the callee to pick up.
        await ctx.api.sip.create_sip_participant(...)
        participant = await ctx.wait_for_participant(identity=phone_number)
    else:
        # The simulated user is already in the room, playing the callee.
        participant = await ctx.wait_for_participant()

    session = AgentSession(...)
    await session.start(
        agent=Assistant(),
        room=ctx.room,
        room_options=room_io.RoomOptions(participant_identity=participant.identity),
    )

