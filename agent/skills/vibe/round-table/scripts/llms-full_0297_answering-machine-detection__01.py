import asyncio

from livekit import api
from livekit.agents import AMD, AMDCategory, AMDReason

await session.start(agent=MyAgent(), room=ctx.room)

async with AMD(session, participant_identity=participant_identity) as detector:
    try:
        await ctx.api.sip.create_sip_participant(
            api.CreateSIPParticipantRequest(
                room_name=ctx.room.name,
                sip_trunk_id=outbound_trunk_id,
                sip_call_to=phone_number,
                participant_identity=participant_identity,
                wait_until_answered=True,
            ),
            timeout=45,
        )
    except (api.SipCallError, asyncio.TimeoutError):
        ctx.shutdown("call not answered")
        return
    # The call may end just before wait_until_answered returns.
    if participant_identity not in ctx.room.remote_participants:
        ctx.shutdown("participant missing")
        return

    result = await detector.execute()

logger.info("amd completed", extra={"category": result.category, "reason": result.reason})

if result.is_error or result.reason == AMDReason.PARTICIPANT_DISCONNECTED:
    ctx.shutdown(result.reason.value)
elif result.voicemail_message_played and result.category != AMDCategory.HUMAN:
    ctx.shutdown("voicemail completed")
elif result.category == AMDCategory.MACHINE_UNAVAILABLE:
    ctx.shutdown("machine unavailable")

