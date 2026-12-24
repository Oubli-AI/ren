_, err = api.Connector().DisconnectWhatsAppCall(ctx, &livekit.DisconnectWhatsAppCallRequest{
    WhatsappCallId: dialRes.WhatsappCallId,
    WhatsappApiKey: os.Getenv("WHATSAPP_API_KEY"),
})

