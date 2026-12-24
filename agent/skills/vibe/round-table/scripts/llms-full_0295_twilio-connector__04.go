api, err := lksdk.NewLiveKitAPI()
if err != nil {
    // handle error
}

res, err := api.Connector().ConnectTwilioCall(ctx, &livekit.ConnectTwilioCallRequest{
    TwilioCallDirection: livekit.ConnectTwilioCallRequest_TWILIO_CALL_DIRECTION_OUTBOUND,
    DestinationCountry:  "US", // optional
    RoomName:            "twilio-connector-test",
    ParticipantIdentity: "test", // optional
    ParticipantName:     "test", // optional
    Agents: []*livekit.RoomAgentDispatch{
        {
            AgentName: "my-agent",
        },
    },
})

