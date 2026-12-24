@ctx.room.local_participant.register_rpc_method("start_turn")
async def start_turn(data: rtc.RpcInvocationData):
    session.interrupt()
    session.clear_user_turn()
    # Listen to the participant who started the turn.
    session.room_io.set_participant(data.caller_identity)
    session.input.set_audio_enabled(True)

