from livekit import api
from livekit.protocol.agent_dispatch import RoomAgentDispatch

res = await lkapi.connector.connect_twilio_call(
    api.ConnectTwilioCallRequest(
        twilio_call_direction=api.ConnectTwilioCallRequest.TWILIO_CALL_DIRECTION_OUTBOUND,
        destination_country="US",
        room_name="twilio-connector-test",
        participant_identity="test",
        participant_name="test",
        agents=[RoomAgentDispatch(agent_name="my-agent")],
    )
)

# Use res.connect_url to configure a Twilio Media Stream

