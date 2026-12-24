dial_res = lkapi.connector.dial_whatsapp_call(
  LiveKit::Proto::DialWhatsAppCallRequest.new(
    whatsapp_phone_number_id: ENV["WHATSAPP_PHONE_NUMBER_ID"],
    whatsapp_to_phone_number: ENV["WHATSAPP_TO_PHONE_NUMBER"],
    whatsapp_cloud_api_version: "27.0",
    whatsapp_api_key: ENV["WHATSAPP_API_KEY"],
    destination_country: "US",
    room_name: "whatsapp-connector-test",
    participant_identity: "test-identity",
    participant_name: "test-user",
    agents: [LiveKit::Proto::RoomAgentDispatch.new(agent_name: "my-agent")],
  ),
)

