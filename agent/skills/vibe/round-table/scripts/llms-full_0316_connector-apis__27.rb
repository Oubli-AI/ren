lkapi.connector.connect_whatsapp_call(
  LiveKit::Proto::ConnectWhatsAppCallRequest.new(
    whatsapp_call_id: call_id, # from the Meta webhook
    sdp: LiveKit::Proto::SessionDescription.new(
      type: "answer",
      sdp: sdp_from_webhook,
    ),
  ),
)

