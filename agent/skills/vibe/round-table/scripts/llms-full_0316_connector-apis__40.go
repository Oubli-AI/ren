res, err := api.Connector().ConnectTwilioCall(ctx, &livekit.ConnectTwilioCallRequest{
    TwilioCallDirection: livekit.ConnectTwilioCallRequest_TWILIO_CALL_DIRECTION_OUTBOUND,
    DestinationCountry:  "US",
    RoomName:            "twilio-connector-test",
    ParticipantIdentity: "test",
    ParticipantName:     "test",
    Agents: []*livekit.RoomAgentDispatch{
        {AgentName: "my-agent"},
    },
})

// Use res.ConnectUrl to configure a Twilio Media Stream

