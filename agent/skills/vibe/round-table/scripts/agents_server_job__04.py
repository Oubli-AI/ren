@server.rtc_session()
async def entrypoint(ctx: JobContext):
    async def greet_participant(ctx: JobContext, p: rtc.RemoteParticipant):
        # Access participant identity, attributes, and metadata
        logger.info(f"participant joined: {p.identity}")

        # Filter out participants you don't need to handle
        if p.identity == "some-service-bot":
            return

        # Run participant-scoped work
        await ctx.room.local_participant.send_text(
            f"Hello, {p.identity}!", topic="greeting"
        )

    async def track_participant_audio(ctx: JobContext, p: rtc.RemoteParticipant):
        # Multiple entrypoints run concurrently for each participant
        logger.info(f"tracking audio for {p.identity}")
        await asyncio.sleep(60)

    # Register entrypoints before connecting
    ctx.add_participant_entrypoint(entrypoint_fnc=greet_participant)
    ctx.add_participant_entrypoint(entrypoint_fnc=track_participant_audio)

    await ctx.connect(auto_subscribe=AutoSubscribe.SUBSCRIBE_ALL)

