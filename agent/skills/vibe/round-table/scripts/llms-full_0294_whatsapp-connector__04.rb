require 'livekit'

lkapi = LiveKit::LiveKitAPI.new

res = lkapi.connector.dial_whatsapp_call(
  LiveKit::Proto::DialWhatsAppCallRequest.new(
    whatsapp_phone_number_id: 'whatsapp-business-phone-number-id',
    whatsapp_to_phone_number: 'user-number-to-dial',
    whatsapp_cloud_api_version: '27.0',
    whatsapp_api_key: 'your-meta-access-token',
    destination_country: 'US', # optional
    room_name: 'whatsapp-connector-test', # optional
    participant_identity: 'test-identity', # optional
    participant_name: 'test-user', # optional
    agents: [LiveKit::Proto::RoomAgentDispatch.new(agent_name: 'my-agent')],
  ),
)

