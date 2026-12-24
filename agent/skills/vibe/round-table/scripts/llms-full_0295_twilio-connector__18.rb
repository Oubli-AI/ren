response = lkapi.connector.connect_twilio_call(
  LiveKit::Proto::ConnectTwilioCallRequest.new(
    twilio_call_direction: LiveKit::Proto::ConnectTwilioCallRequest::TwilioCallDirection::TWILIO_CALL_DIRECTION_OUTBOUND,
    room_name: 'support-room',
    participant_identity: 'caller-123',
    agents: [
      LiveKit::Proto::RoomAgentDispatch.new(
        agent_name: 'customer-support-bot',
        metadata: '{"language": "en", "queue": "technical"}',
      ),
    ],
  ),
)

