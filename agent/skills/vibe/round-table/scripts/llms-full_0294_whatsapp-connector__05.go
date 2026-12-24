api, err := lksdk.NewLiveKitAPI()
if err != nil {
    // Handle error
}

res, err := api.Connector().DialWhatsAppCall(ctx, &livekit.DialWhatsAppCallRequest{
    WhatsappPhoneNumberId:   "whatsapp-business-phone-number-id",
    WhatsappToPhoneNumber:   "user-number-to-dial",
    WhatsappCloudApiVersion: "27.0",
    WhatsappApiKey:          "your-meta-access-token",
    DestinationCountry:      "US", // optional
    RoomName:                "whatsapp-connector-test", // optional
    ParticipantIdentity:     "test-identity", // optional
    ParticipantName:         "test-user", // optional
    Agents: []*livekit.RoomAgentDispatch{
        {
            AgentName: "my-agent",
        },
    },
})

