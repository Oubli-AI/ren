response, err := api.Connector().ConnectTwilioCall(context.Background(), &livekit.ConnectTwilioCallRequest{
    TwilioCallDirection: livekit.ConnectTwilioCallRequest_TWILIO_CALL_DIRECTION_OUTBOUND,
    RoomName:            "support-room",
    ParticipantIdentity: "caller-123",
    Agents: []*livekit.RoomAgentDispatch{
        {
            AgentName: "customer-support-bot",
            Metadata:  `{"language": "en", "queue": "technical"}`,
        },
    },
})

