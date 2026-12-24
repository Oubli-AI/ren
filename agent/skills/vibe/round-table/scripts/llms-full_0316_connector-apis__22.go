res, err := api.Connector().AcceptWhatsAppCall(ctx, &livekit.AcceptWhatsAppCallRequest{
    WhatsappPhoneNumberId:   os.Getenv("WHATSAPP_PHONE_NUMBER_ID"),
    WhatsappApiKey:          os.Getenv("WHATSAPP_API_KEY"),
    WhatsappCloudApiVersion: "27.0",
    WhatsappCallId:          callId, // from the Meta webhook
    Sdp: &livekit.SessionDescription{
        Type: "offer",
        Sdp:  sdpFromWebhook,
    },
    RoomName: "my-room",
    Agents: []*livekit.RoomAgentDispatch{
        {AgentName: "my-agent"},
    },
})

