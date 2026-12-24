from livekit import api

lkapi = api.LiveKitAPI()

# In your webhook handler
async def handle_incoming_call(from_number: str, call_sid: str) -> str:
    response = await lkapi.connector.connect_twilio_call(
        api.ConnectTwilioCallRequest(
            twilio_call_direction=api.ConnectTwilioCallRequest.TWILIO_CALL_DIRECTION_INBOUND,
            room_name=f"call-{call_sid}",
            participant_identity=from_number,
            participant_name=from_number,
            agents=[api.RoomAgentDispatch(agent_name="support-agent")],
        )
    )

    # Return TwiML with the WebSocket URL
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say>This is LiveKit Twilio Connector.</Say>
    <Connect>
        <Stream url="{response.connect_url}" />
    </Connect>
</Response>"""

