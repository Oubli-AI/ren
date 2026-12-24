func handleIncomingCall(w http.ResponseWriter, r *http.Request) {
    // Parse Twilio webhook parameters
    from := r.FormValue("From")
    callSid := r.FormValue("CallSid")

    // Connect to LiveKit
    response, err := api.Connector().ConnectTwilioCall(context.Background(), &livekit.ConnectTwilioCallRequest{
        TwilioCallDirection: livekit.ConnectTwilioCallRequest_TWILIO_CALL_DIRECTION_INBOUND,
        RoomName:            fmt.Sprintf("call-%s", callSid),
        ParticipantIdentity: from,
        ParticipantName:     from,
        Agents: []*livekit.RoomAgentDispatch{
            {
                AgentName: "support-agent",
            },
        },
    })

    if err != nil {
        http.Error(w, "Failed to connect call", http.StatusInternalServerError)
        return
    }

    // Return TwiML with the WebSocket URL
    twiml := fmt.Sprintf(`<?xml version="1.0" encoding="UTF-8"?>
<Response>
    <Say>This is LiveKit Twilio Connector.</Say>
    <Connect>
        <Stream url="%s" />
    </Connect>
</Response>`, response.ConnectUrl)

    w.Header().Set("Content-Type", "application/xml")
    w.Write([]byte(twiml))
}

