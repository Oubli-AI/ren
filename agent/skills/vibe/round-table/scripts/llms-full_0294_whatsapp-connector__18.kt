import livekit.LivekitConnectorWhatsapp.DisconnectWhatsAppCallRequest.DisconnectReason
      
val response = api.connector.disconnectWhatsAppCall(
    whatsappCallId = "call-id-from-meta",
    whatsappApiKey = "your-meta-access-token",
    disconnectReason = DisconnectReason.BUSINESS_INITIATED,
).execute()

