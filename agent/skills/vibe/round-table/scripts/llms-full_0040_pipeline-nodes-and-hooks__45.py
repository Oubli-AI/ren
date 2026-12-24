@ctx.room.local_participant.register_rpc_method("end_turn")
async def end_turn(data: rtc.RpcInvocationData):
    session.input.set_audio_enabled(False)  # Stop listening
    transcript = await session.commit_user_turn(
        # How long to wait for the final transcript after committing the turn.
        # Increase this value if your STT is slow to return final results.
        transcript_timeout=5.0,
        # Silence appended to the STT stream to flush the buffer and force a final transcript.
        stt_flush_duration=2.0,
    )
    logger.info(f"user said: {transcript}")

