require 'livekit'

lkapi = LiveKit::LiveKitAPI.new

# In your webhook handler
def handle_incoming_call(from, call_sid)
  response = lkapi.connector.connect_twilio_call(
    LiveKit::Proto::ConnectTwilioCallRequest.new(
      twilio_call_direction: LiveKit::Proto::ConnectTwilioCallRequest::TwilioCallDirection::TWILIO_CALL_DIRECTION_INBOUND,
      room_name: "call-#{call_sid}",
      participant_identity: from,
      participant_name: from,
      agents: [LiveKit::Proto::RoomAgentDispatch.new(agent_name: 'support-agent')],
    ),
  )

  # Return TwiML with the WebSocket URL
  <<~XML
    <?xml version="1.0" encoding="UTF-8"?>
    <Response>
        <Say>This is LiveKit Twilio Connector.</Say>
        <Connect>
            <Stream url="#{response.connect_url}" />
        </Connect>
    </Response>
  XML
end

