res, err := api.Connector().ConnectWhatsAppCall(ctx, &livekit.ConnectWhatsAppCallRequest{
    WhatsappCallId: callId, // from the Meta webhook
    Sdp: &livekit.SessionDescription{
        Type: "answer",
        Sdp:  sdpFromWebhook,
    },
})

