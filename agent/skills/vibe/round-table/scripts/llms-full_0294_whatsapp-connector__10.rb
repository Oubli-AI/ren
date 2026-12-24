res = lkapi.connector.connect_whatsapp_call(
  LiveKit::Proto::ConnectWhatsAppCallRequest.new(
    whatsapp_call_id: call.id,
    sdp: LiveKit::Proto::SessionDescription.new(type: 'answer', sdp: call.session.sdp),
  ),
)

