lkapi.connector.disconnect_whatsapp_call(
  LiveKit::Proto::DisconnectWhatsAppCallRequest.new(
    whatsapp_call_id: dial_res.whatsapp_call_id,
    whatsapp_api_key: ENV["WHATSAPP_API_KEY"],
  ),
)

