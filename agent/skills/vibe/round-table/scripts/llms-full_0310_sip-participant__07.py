# Add this import to the top of your file
from livekit import rtc

participant = await ctx.wait_for_participant()
stt_model = "deepgram/nova-2-general"

# Check if the participant is a SIP participant
if participant.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP:
    # Use a Deepgram model better suited for phone calls
    stt_model = "deepgram/nova-2-phonecall"

    if participant.attributes['sip.phoneNumber'] == '+15105550100':
        logger.info("Caller phone number is +1-510-555-0100")
        # Add other logic here to modify the agent based on the caller's phone number
 

session = AgentSession(
    stt=stt_model,
    # ... llm, vad, tts, etc.
)

# ... rest of your entrypoint, including `await session.start(...)`

