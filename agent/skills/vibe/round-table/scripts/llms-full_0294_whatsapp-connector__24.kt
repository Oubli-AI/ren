import livekit.LivekitConnectorWhatsapp.DisconnectWhatsAppCallRequest.DisconnectReason
      
val response = api.connector.disconnectWhatsAppCall(
    whatsappCallId = "call-id-from-meta",
    whatsappApiKey = "",
    disconnectReason = DisconnectReason.USER_INITIATED,
).execute()

