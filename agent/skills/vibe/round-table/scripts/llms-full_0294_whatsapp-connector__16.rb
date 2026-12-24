lkapi.connector.disconnect_whatsapp_call(
  LiveKit::Proto::DisconnectWhatsAppCallRequest.new(
    whatsapp_call_id: 'call-id-from-meta',
    whatsapp_api_key: 'your-meta-access-token',
    disconnect_reason: LiveKit::Proto::DisconnectWhatsAppCallRequest::DisconnectReason::BUSINESS_INITIATED,
  ),
)

