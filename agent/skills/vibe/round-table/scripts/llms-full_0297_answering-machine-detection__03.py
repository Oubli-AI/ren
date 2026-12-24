import asyncio
from xml.sax.saxutils import quoteattr

from livekit import api, rtc
from livekit.agents import AMD, AgentSession, utils

session = AgentSession(
    # ... your STT, LLM, and TTS
    aec_warmup_duration=None,
)
await session.start(agent=MyAgent(), room=ctx.room)

connect = await ctx.api.connector.connect_twilio_call(
    api.ConnectTwilioCallRequest(
        twilio_call_direction=api.ConnectTwilioCallRequest.TwilioCallDirection.TWILIO_CALL_DIRECTION_OUTBOUND,
        room_name=ctx.room.name,
        participant_identity=participant_identity,
    )
)
twiml = f"<Response><Connect><Stream url={quoteattr(connect.connect_url)}/></Connect></Response>"
# Place the call through the Twilio Calls API with this TwiML.
await place_twilio_call(to=phone_number, from_=twilio_number, twiml=twiml)

try:
    await asyncio.wait_for(
        utils.wait_for_track_publication(
            ctx.room, identity=participant_identity, kind=rtc.TrackKind.KIND_AUDIO
        ),
        timeout=45,
    )
except asyncio.TimeoutError:
    ctx.shutdown("call not answered")
    return

async with AMD(session, participant_identity=participant_identity) as detector:
    result = await detector.execute()

