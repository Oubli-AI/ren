from livekit import api

lkapi = api.LiveKitAPI()
res = await lkapi.connector.connect_twilio_call(
    api.ConnectTwilioCallRequest(
        twilio_call_direction=api.ConnectTwilioCallRequest.TWILIO_CALL_DIRECTION_OUTBOUND,
        destination_country="US",  # optional
        room_name="twilio-connector-test",
        participant_identity="test",  # optional
        participant_name="test",  # optional
        agents=[api.RoomAgentDispatch(agent_name="my-agent")],
    )
)

