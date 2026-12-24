dialRes, err := api.Connector().DialWhatsAppCall(ctx, &livekit.DialWhatsAppCallRequest{
    WhatsappPhoneNumberId:   os.Getenv("WHATSAPP_PHONE_NUMBER_ID"),
    WhatsappToPhoneNumber:   os.Getenv("WHATSAPP_TO_PHONE_NUMBER"),
    WhatsappCloudApiVersion: "27.0",
    WhatsappApiKey:          os.Getenv("WHATSAPP_API_KEY"),
    DestinationCountry:      "US",
    RoomName:                "whatsapp-connector-test",
    ParticipantIdentity:     "test-identity",
    ParticipantName:         "test-user",
    Agents: []*livekit.RoomAgentDispatch{
        {AgentName: "my-agent"},
    },
})

