val disconnectResponse = api.connector.disconnectWhatsAppCall(
    whatsappCallId = dialResponse.body()!!.whatsappCallId,
    whatsappApiKey = System.getenv("WHATSAPP_API_KEY"),
).execute()

