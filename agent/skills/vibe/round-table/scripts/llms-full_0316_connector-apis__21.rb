res = lkapi.connector.accept_whatsapp_call(
  LiveKit::Proto::AcceptWhatsAppCallRequest.new(
    whatsapp_phone_number_id: ENV["WHATSAPP_PHONE_NUMBER_ID"],
    whatsapp_api_key: ENV["WHATSAPP_API_KEY"],
    whatsapp_cloud_api_version: "27.0",
    whatsapp_call_id: call_id, # from the Meta webhook
    sdp: LiveKit::Proto::SessionDescription.new(
      type: "offer",
      sdp: sdp_from_webhook,
    ),
    room_name: "my-room",
    agents: [LiveKit::Proto::RoomAgentDispatch.new(agent_name: "my-agent")],
  ),
)

