res = lkapi.connector.connect_twilio_call(
  LiveKit::Proto::ConnectTwilioCallRequest.new(
    twilio_call_direction: LiveKit::Proto::ConnectTwilioCallRequest::TwilioCallDirection::TWILIO_CALL_DIRECTION_OUTBOUND,
    destination_country: "US",
    room_name: "twilio-connector-test",
    participant_identity: "test",
    participant_name: "test",
    agents: [LiveKit::Proto::RoomAgentDispatch.new(agent_name: "my-agent")],
  ),
)

# Use res.connect_url to configure a Twilio Media Stream

