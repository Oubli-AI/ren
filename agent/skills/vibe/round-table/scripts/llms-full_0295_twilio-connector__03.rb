require 'livekit'

lkapi = LiveKit::LiveKitAPI.new

res = lkapi.connector.connect_twilio_call(
  LiveKit::Proto::ConnectTwilioCallRequest.new(
    twilio_call_direction: LiveKit::Proto::ConnectTwilioCallRequest::TwilioCallDirection::TWILIO_CALL_DIRECTION_OUTBOUND,
    room_name: 'twilio-connector-test',
    destination_country: 'US', # optional
    participant_identity: 'test', # optional
    participant_name: 'test', # optional
    agents: [LiveKit::Proto::RoomAgentDispatch.new(agent_name: 'my-agent')],
  ),
)

